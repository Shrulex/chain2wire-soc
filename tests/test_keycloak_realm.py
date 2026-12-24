import json
from pathlib import Path


def test_keycloak_test_realm_maps_tenant_role_and_audience_claims():
    path = Path(__file__).resolve().parents[1] / "config/keycloak/chain2wire-realm.json"
    realm = json.loads(path.read_text(encoding="utf-8"))
    assert realm["realm"] == "chain2wire"
    assert realm["accessTokenLifespan"] <= 3600
    profile = realm["userProfile"]
    assert profile["unmanagedAttributePolicy"] == "DISABLED"
    profile_attributes = {item["name"]: item for item in profile["attributes"]}
    assert set(profile_attributes) == {"tenant_id", "soc_role"}
    assert all(item["permissions"] == {"view": ["admin"], "edit": ["admin"]} for item in profile_attributes.values())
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
