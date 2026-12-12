from __future__ import annotations

import socket
import threading
import time
from contextlib import contextmanager
from typing import Iterator

import httpx
import uvicorn
from fastapi.testclient import TestClient

from services.graph_ml.main import create_app as create_graph_app
from services.soc.main import create_app as create_soc_app


@contextmanager
def _serve_soc_on_loopback(app) -> Iterator[str]:
    """Run the real SOC ASGI app on an ephemeral loopback TCP port."""
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("127.0.0.1", 0))
    listener.listen(128)
    port = listener.getsockname()[1]

    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host="127.0.0.1",
            port=port,
            log_level="critical",
            access_log=False,
            lifespan="on",
        )
    )
    thread = threading.Thread(
        target=server.run,
        kwargs={"sockets": [listener]},
        daemon=True,
        name="chain2wire-soc-http-integration",
    )
    thread.start()
    deadline = time.monotonic() + 8.0
    try:
        while not server.started:
            if not thread.is_alive():
                raise RuntimeError("SOC Uvicorn server exited before startup")
            if time.monotonic() >= deadline:
                raise TimeoutError("SOC Uvicorn server did not start within 8 seconds")
            time.sleep(0.01)
        yield f"http://127.0.0.1:{port}"
    finally:
        server.should_exit = True
        thread.join(timeout=8.0)
        listener.close()
        if thread.is_alive():
            raise RuntimeError("SOC Uvicorn server did not stop cleanly")


def _analysis_payload(build_id: str = "build-1") -> dict:
    return {
        "scenario_id": "http-candidate-integration-001",
        "repository": "owner/repo",
        "file_path": "packages/demo/worker.py",
        "source_code": (
            "import subprocess\n"
            "def run_user_command(value):\n"
            "    subprocess.run(value, shell=True)\n"
        ),
        "language": "python",
        "pr_id": "PR-117",
        "commit_sha": "a" * 40,
        "build_id": build_id,
        "container_id": "container-1",
        "persist_candidates": True,
    }


def test_graph_publisher_persists_candidates_over_real_loopback_http():
    """Exercise graph -> urllib publisher -> real SOC HTTP route -> SQLite -> private read."""
    writer_token = "integration-candidate-writer-secret"
    graph_token = "integration-graph-api-secret"
    reader_token = "integration-soc-reader-secret"

    soc_app = create_soc_app(
        database_path=":memory:",
        read_only=False,
        seed_demo=False,
        api_token="",
        read_api_token=reader_token,
        candidate_write_token=writer_token,
        enable_write_rate_limit=False,
    )

    with _serve_soc_on_loopback(soc_app) as soc_url:
        graph_app = create_graph_app(
            soc_api_url=soc_url,
            soc_candidate_write_token=writer_token,
            api_token=graph_token,
        )
        with TestClient(graph_app) as graph_client:
            headers = {"Authorization": f"Bearer {graph_token}"}

            first = graph_client.post(
                "/analyze/code",
                json=_analysis_payload(),
                headers=headers,
            )
            assert first.status_code == 200, first.text
            first_body = first.json()
            assert first_body["sink_candidates"], "test source must trigger a static sink candidate"
            assert first_body["soc_candidate_persistence"] == {
                "status": "persisted",
                "inserted": 1,
                "duplicates": 0,
                "total": 1,
                "alerts_created": 0,
                "candidate_status": "static_candidate_not_a_verdict",
            }

            retry = graph_client.post(
                "/analyze/code",
                json=_analysis_payload(),
                headers=headers,
            )
            assert retry.status_code == 200, retry.text
            assert retry.json()["soc_candidate_persistence"]["inserted"] == 0
            assert retry.json()["soc_candidate_persistence"]["duplicates"] == 1

            changed_build = graph_client.post(
                "/analyze/code",
                json=_analysis_payload(build_id="build-2"),
                headers=headers,
            )
            assert changed_build.status_code == 200, changed_build.text
            assert changed_build.json()["soc_candidate_persistence"]["inserted"] == 1

        read = httpx.get(
            f"{soc_url}/api/v1/code-candidates",
            headers={"Authorization": f"Bearer {reader_token}"},
            timeout=5.0,
        )
        assert read.status_code == 200, read.text
        body = read.json()
        assert body["record_count"] == 2
        assert body["alerts_created"] == 0
        event_ids = [item["record_id"] for item in body["records"]]
        assert len(set(event_ids)) == 2
        for item in body["records"]:
            details = item["details"]
            assert details["candidate_status"] == "static_candidate_not_a_verdict"
            assert details["verified"] is False
            assert details["model_scored"] is False
            assert "alert_id" not in details
            assert "source_code" not in details
            assert "sliced_code" not in details
            assert "evidence" not in details
