#!/usr/bin/env bash
set -Eeuo pipefail

TARGET_SHA="${1:?usage: create_lab_release_tag.sh <main-sha>}"
TAG_NAME="${2:-v0.1.0-lab-rc.1}"
EXPECTED_BRANCH="${EXPECTED_BRANCH:-main}"

if [[ ! "$TARGET_SHA" =~ ^[0-9a-f]{40}$ ]]; then
  echo "Refusing invalid commit SHA: $TARGET_SHA" >&2
  exit 2
fi
if [[ "$EXPECTED_BRANCH" != "main" ]]; then
  echo "Refusing to tag a non-main branch: $EXPECTED_BRANCH" >&2
  exit 2
fi

required_workflows=(
  "Chain2Wire-SOC CI"
  "Chain2Wire-SOC Dependency Security Audit"
  "Dual-runtime Compose integration"
  "TQH-C2 held-out flow interaction GraphSAGE evaluation"
  "TQH-C2 held-out encrypted-flow TTA evaluation"
  "Bastet real-data text-only vs ICJ triage evaluation"
  "Three-broker Redpanda HA and failover acceptance"
  "Off-host encrypted PostgreSQL backup and cross-runner restore"
  "Clean-clone release reproducibility"
  "Local LIVE TLS reverse-proxy acceptance"
  "Keycloak OIDC identity lifecycle and RBAC integration"
  "Deterministic verification provenance ablation"
)

main_sha="$(git ls-remote origin refs/heads/main | awk 'NR==1 {print $1}')"
if [[ "$main_sha" != "$TARGET_SHA" ]]; then
  echo "Refusing to tag stale main commit $TARGET_SHA; current main is $main_sha" >&2
  exit 1
fi

runs_json="$(gh api "repos/${GITHUB_REPOSITORY:?}/actions/runs?head_sha=$TARGET_SHA&per_page=100")"
for workflow in "${required_workflows[@]}"; do
  success_count="$(jq --arg name "$workflow" --arg sha "$TARGET_SHA" '
    [.workflow_runs[] | select(.name == $name and .head_sha == $sha and .head_branch == "main" and .event == "push" and .status == "completed" and .conclusion == "success")] | length
  ' <<<"$runs_json")"
  if [[ "$success_count" -gt 0 ]]; then
    echo "PASS: $workflow"
    continue
  fi

  failure_count="$(jq --arg name "$workflow" --arg sha "$TARGET_SHA" '
    [.workflow_runs[] | select(.name == $name and .head_sha == $sha and .head_branch == "main" and .event == "push" and .status == "completed" and (.conclusion == "failure" or .conclusion == "cancelled" or .conclusion == "timed_out"))] | length
  ' <<<"$runs_json")"
  if [[ "$failure_count" -gt 0 ]]; then
    echo "BLOCKED: $workflow completed unsuccessfully for $TARGET_SHA" >&2
    exit 1
  fi
  echo "WAITING: $workflow has not completed successfully on main $TARGET_SHA"
  exit 0
done

open_prs="$(gh api "repos/$GITHUB_REPOSITORY/pulls?state=open&per_page=100" --jq 'length')"
if [[ "$open_prs" != "0" ]]; then
  echo "BLOCKED: $open_prs open pull request(s) remain" >&2
  exit 1
fi

if git ls-remote --exit-code --tags origin "refs/tags/$TAG_NAME" >/dev/null 2>&1; then
  existing="$(git ls-remote origin "refs/tags/$TAG_NAME^{}" | awk 'NR==1 {print $1}')"
  if [[ -z "$existing" ]]; then
    existing="$(git ls-remote origin "refs/tags/$TAG_NAME" | awk 'NR==1 {print $1}')"
  fi
  if [[ "$existing" != "$TARGET_SHA" ]]; then
    echo "Refusing to move existing tag $TAG_NAME from $existing to $TARGET_SHA" >&2
    exit 1
  fi
  echo "Tag $TAG_NAME already points to $TARGET_SHA"
  exit 0
fi

git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git tag -a "$TAG_NAME" "$TARGET_SHA" -m "Chain2Wire-SOC reproducible research/lab release candidate

R1: scoped flow-edge GraphSAGE benchmark; independent benign transfer limitation.
R2: independent verifier ground truth remains an external research blocker.
R3: ICJ underperformed TF-IDF; Judge label collapse retained.
R4: TTA showed no detection lift and pseudo-label poisoning risk.

This tag identifies the lab/research candidate only. It is not production certification and does not prove the central research hypothesis."
git push origin "refs/tags/$TAG_NAME"
echo "Created annotated tag $TAG_NAME at $TARGET_SHA"
