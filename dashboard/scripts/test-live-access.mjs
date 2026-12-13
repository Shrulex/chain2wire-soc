import assert from "node:assert/strict";
import {
  isLiveUiSecretConfigured,
  matchesLiveUiBearer,
} from "../lib/live-access.ts";

const token = "x".repeat(64);
assert.equal(isLiveUiSecretConfigured(token), true);
assert.equal(isLiveUiSecretConfigured("short"), false);
assert.equal(isLiveUiSecretConfigured(" " + token), false);
assert.equal(matchesLiveUiBearer("Bearer " + token, token), true);
assert.equal(matchesLiveUiBearer("bearer " + token, token), true);
assert.equal(matchesLiveUiBearer(token, token), false);
assert.equal(matchesLiveUiBearer("Bearer " + token, "y".repeat(64)), false);
assert.equal(matchesLiveUiBearer("Bearer " + token, undefined), false);
console.log("LIVE dashboard access checks passed");
