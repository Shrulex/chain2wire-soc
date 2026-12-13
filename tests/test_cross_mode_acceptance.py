from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_demo_runtime_acceptance_checks_privileges_and_fixed_tenant_rls():
    source = read("eval/verify_demo_postgres_runtime.py")
    assert "has_table_privilege" in source
    assert "FORCE RLS" in source or "relforcerowsecurity" in source
    assert "'DEMO'" in source
    assert "app.soc_tenant" in source
    assert "spoofed-LIVE tenant insert" in source
    assert "DEMO runtime role unexpectedly succeeded" in source
    assert "live schema" in source.lower()


def test_object_acl_verifier_checks_both_tenant_prefixes_and_live_immutability():
    source = read("eval/verify_object_store_acl.py")
    for token in (
        "raw/sha256", "evidence/sha256", "DEMO", "LIVE",
        "opposite-tenant raw prefix write", "opposite-tenant evidence prefix read",
        "LIVE immutable object delete", "AccessDenied",
    ):
        assert token in source


def test_kafka_acl_verifier_uses_api_certificates_and_requires_explicit_authorization_errors():
    source = read("eval/verify_kafka_cross_mode_acls.py")
    assert "chain2wire-demo-api.crt" in source
    assert "chain2wire-live-api.crt" in source
    assert "chain2wire.live.events.v1" in source
    assert "chain2wire.demo.events.v1" in source
    assert "TopicAuthorizationFailedError" in source
    assert "GroupAuthorizationFailedError" in source
    assert "unexpectedly wrote" in source


def test_acl_config_keeps_demo_and_live_principals_on_their_own_topics():
    source = read("scripts/configure_local_kafka_acls.sh")
    assert 'CN=chain2wire-live-api" "write,describe" "chain2wire.live.events.v1' in source
    assert 'CN=chain2wire-live-worker" "read,describe" "chain2wire.live.events.v1' in source
    assert 'CN=chain2wire-demo-api" "write,describe" "chain2wire.demo.events.v1' in source
    assert 'CN=chain2wire-demo-worker" "read,describe" "chain2wire.demo.events.v1' in source
    assert "CN=chain2wire-demo-api" not in source.split('chain2wire.live.events.v1')[1]


def test_object_store_policies_have_tenant_scoped_object_prefixes():
    demo = read("config/demo-s3-policy.json")
    live = read("config/live-s3-policy.json")
    assert "DEMO/raw/sha256/*" in demo
    assert "DEMO/evidence/sha256/*" in demo
    assert "LIVE/raw/sha256/*" in live
    assert "LIVE/evidence/sha256/*" in live
    assert "s3:DeleteObject" in demo
    assert "s3:DeleteObject" not in live
