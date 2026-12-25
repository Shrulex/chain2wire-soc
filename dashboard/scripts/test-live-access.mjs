import assert from "node:assert/strict";
import {
  isAllowedLiveApiBase,
  isLiveUiSecretConfigured,
  matchesLiveUiBearer,
} from "../lib/live-auth.ts";

const token = "x".repeat(64);
assert.equal(isLiveUiSecretConfigured(token), true);
assert.equal(isLiveUiSecretConfigured("short"), false);
assert.equal(isLiveUiSecretConfigured(" " + token), false);
assert.equal(matchesLiveUiBearer("Bearer " + token, token), true);
assert.equal(matchesLiveUiBearer("bearer " + token, token), true);
assert.equal(matchesLiveUiBearer(token, token), false);
assert.equal(matchesLiveUiBearer("Bearer " + token, "y".repeat(64)), false);
assert.equal(matchesLiveUiBearer("Bearer " + token, undefined), false);
assert.equal(isAllowedLiveApiBase("https://soc-api.example.test"), true);
assert.equal(isAllowedLiveApiBase("http://127.0.0.1:8010"), true);
assert.equal(isAllowedLiveApiBase("http://live-api:8010"), true);
assert.equal(isAllowedLiveApiBase("http://chain2wire-live-api:8010"), true);
assert.equal(isAllowedLiveApiBase("http://soc-api.example.test"), false);
assert.equal(isAllowedLiveApiBase("http://chain2wire-live-api.evil:8010"), false);
assert.equal(isAllowedLiveApiBase("ftp://live-api:8010"), false);
assert.equal(isAllowedLiveApiBase("http://user:pass@live-api:8010"), false);
assert.equal(isAllowedLiveApiBase("http://live-api:8010/internal"), false);
assert.equal(isAllowedLiveApiBase("http://live-api:8010?token=secret"), false);
assert.equal(isAllowedLiveApiBase(" http://live-api:8010"), false);
console.log("LIVE dashboard access checks passed");
