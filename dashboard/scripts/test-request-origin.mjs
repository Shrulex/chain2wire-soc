import assert from "node:assert/strict";
import { isSameOriginMutation } from "../lib/request-origin.ts";

const target = "https://soc.example.test/api/ingest";

function req(headers) {
  return new Request(target, { method: "POST", headers });
}

assert.equal(
  isSameOriginMutation(req({
    origin: "https://soc.example.test",
    "sec-fetch-site": "same-origin"
  })),
  true,
  "same-origin browser mutations are allowed"
);

for (const fetchSite of ["cross-site", "same-site", "none", "SAME-SITE"]) {
  assert.equal(
    isSameOriginMutation(req({
      origin: "https://soc.example.test",
      "sec-fetch-site": fetchSite
    })),
    false,
    `${fetchSite} Fetch Metadata is rejected`
  );
}

assert.equal(
  isSameOriginMutation(req({
    origin: "https://evil.example",
    "sec-fetch-site": "same-origin"
  })),
  false,
  "mismatched Origin is rejected even with a forged Fetch Metadata header"
);

assert.equal(
  isSameOriginMutation(req({
    origin: "null",
    "sec-fetch-site": "same-origin"
  })),
  false,
  "opaque origins are rejected"
);

assert.equal(
  isSameOriginMutation(req({ "sec-fetch-site": "same-origin" })),
  false,
  "missing Origin is rejected"
);

assert.equal(
  isSameOriginMutation(req({})),
  false,
  "origin-less non-browser mutations are rejected"
);

console.log("dashboard request-origin checks passed");


assert.equal(
  isSameOriginMutation(req({ origin: "https://soc.example.test" })),
  true,
  "matching Origin is sufficient when Fetch Metadata is not supplied"
);

assert.equal(
  isSameOriginMutation(req({ origin: "not-an-origin" })),
  false,
  "malformed Origin is rejected"
);
