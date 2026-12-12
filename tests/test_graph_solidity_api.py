from __future__ import annotations

from fastapi.testclient import TestClient

from services.graph_ml.main import create_app


SOLIDITY_SOURCE = """// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract ExternalCallReview {
    function forward(address target, bytes calldata data)
        external
        returns (bool)
    {
        (bool success, ) = target.call(data);
        return success;
    }

    function proxy(address implementation, bytes calldata data)
        external
        returns (bool)
    {
        (bool success, ) = implementation.delegatecall(data);
        return success;
    }

    function destroy() external {
        selfdestruct(payable(msg.sender));
    }
}
"""


def test_analyze_code_parses_solidity_and_returns_only_contextual_sink_candidates():
    app = create_app()
    request = {
        "scenario_id": "solidity-api-001",
        "repository": "owner/contracts",
        "file_path": "contracts/ExternalCallReview.sol",
        "source_code": SOLIDITY_SOURCE,
        # Extension inference is part of the supported API contract.
    }

    with TestClient(app) as client:
        response = client.post("/analyze/code", json=request)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["graph"]["language"] == "solidity"
    assert body["graph"]["node_count"] > 0
    assert body["graph"]["syntax_has_errors"] is False

    candidates = body["sink_candidates"]
    rule_ids = {item["rule_id"] for item in candidates}
    assert {"SOL-CALL-001", "SOL-CALL-002", "SOL-DESTROY-001"} <= rule_ids
    assert all(
        item["label"] == "static_candidate_not_a_verdict"
        for item in candidates
    )
    assert all(
        item["file_path"] == "contracts/ExternalCallReview.sol"
        and item["line_start"] > 0
        for item in candidates
    )
    assert body["soc_candidate_persistence"] == {"status": "not_requested"}
    assert body["soc_candidate_contract"] == {
        "stored_record_type": "code_static_candidate",
        "model_scored": False,
        "verified": False,
        "creates_detector_alert": False,
    }


def test_solidity_candidate_api_requires_no_persistence_configuration_when_read_only():
    app = create_app()
    request = {
        "scenario_id": "solidity-api-002",
        "repository": "owner/contracts",
        "file_path": "contracts/ExternalCallReview.sol",
        "source_code": SOLIDITY_SOURCE,
        "language": "solidity",
        "persist_candidates": False,
    }

    with TestClient(app) as client:
        response = client.post("/analyze/code", json=request)

    assert response.status_code == 200
    body = response.json()
    assert body["graph"]["language"] == "solidity"
    assert body["soc_candidate_persistence"] == {"status": "not_requested"}
    assert body["soc_candidate_contract"]["creates_detector_alert"] is False
    assert "JS-EXEC-001" not in {item["rule_id"] for item in body["sink_candidates"]}
