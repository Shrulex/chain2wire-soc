import json
from pathlib import Path


def test_keycloak_test_realm_maps_tenant_role_and_audience_claims():
    path = Path(__file__).resolve().parents[1] / "config/keycloak/chain2wire-realm.json"
    realm = json.loads(path.read_text(encoding="utf-8"))
    assert realm["realm"] == "chain2wire"
    assert realm["accessTokenLifespan"] <= 3600
    client = next(item for item in realm["clients"] if item["clientId"] == "chain2wire-live")
    assert client["directAccessGrantsEnabled"] is True
    mappers = {item["name"]: item for item in client["protocolMappers"]}
    assert mappers["soc-role"]["config"]["claim.name"] == "role"
    assert mappers["soc-tenant"]["config"]["claim.name"] == "tenant_id"
    assert mappers["chain2wire-audience"]["config"]["included.client.audience"] == "chain2wire-live"


def test_keycloak_test_users_cover_admin_analyst_and_foreign_tenant():
    path = Path(__file__).resolve().parents[1] / "config/keycloak/chain2wire-realm.json"
    realm = json.loads(path.read_text(encoding="utf-8"))
    users = {item["username"]: item for item in realm["users"]}
    assert users["soc-admin"]["attributes"] == {"tenant_id": ["LIVE"], "soc_role": ["Admin"]}
    assert users["soc-analyst"]["attributes"] == {"tenant_id": ["LIVE"], "soc_role": ["Analyst"]}
    assert users["soc-foreign-tenant"]["attributes"]["tenant_id"] == ["DEMO"]
    assert all(user["credentials"][0]["temporary"] is False for user in users.values())



def test_keycloak_lifecycle_configures_managed_soc_attributes_via_admin_profile_api():
    script = Path(__file__).resolve().parents[1] / "eval/run_keycloak_lifecycle_integration.py"
    source = script.read_text(encoding="utf-8")
    assert "/users/profile" in source
    assert 'profile["unmanagedAttributePolicy"] = "ADMIN_EDIT"' in source
    assert '"tenant_id", "soc_role"' in source
    assert '"view": ["admin"], "edit": ["admin"]' in source
