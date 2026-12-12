import assert from "node:assert/strict";
import test from "node:test";
import {
  isCandidateAccessSecretConfigured,
  matchesCandidateAccessBearer
} from "../lib/candidate-access.ts";

const token = "candidate-dashboard-test-token-0123456789abcdef";

test("candidate dashboard secrets require at least 32 UTF-8 bytes", () => {
  assert.equal(isCandidateAccessSecretConfigured(token), true);
  assert.equal(isCandidateAccessSecretConfigured("short"), false);
  assert.equal(isCandidateAccessSecretConfigured("x".repeat(513)), false);
  assert.equal(isCandidateAccessSecretConfigured(" " + token), false);
  assert.equal(isCandidateAccessSecretConfigured(token + " "), false);
  assert.equal(isCandidateAccessSecretConfigured(undefined), false);
});

test("candidate dashboard authorization accepts only an exact bearer token", () => {
  assert.equal(matchesCandidateAccessBearer(`Bearer ${token}`, token), true);
  assert.equal(matchesCandidateAccessBearer(`bearer ${token}`, token), true);
  assert.equal(matchesCandidateAccessBearer(null, token), false);
  assert.equal(matchesCandidateAccessBearer("", token), false);
  assert.equal(matchesCandidateAccessBearer("Basic abc", token), false);
  assert.equal(matchesCandidateAccessBearer(`Bearer ${token}x`, token), false);
  assert.equal(matchesCandidateAccessBearer(`Bearer ${token}`, "short"), false);
  assert.equal(matchesCandidateAccessBearer(`Bearer ${token}`, undefined), false);
});
