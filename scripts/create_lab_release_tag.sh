#!/usr/bin/env bash
set -Eeuo pipefail

TARGET_SHA="${1:?usage: create_lab_release_tag.sh <main-sha> [explicit-tag-for-tests]}"
TAG_NAME="${2:-}"
EXPECTED_BRANCH="${EXPECTED_BRANCH:-main}"
GITHUB_OUTPUT="${GITHUB_OUTPUT:-/dev/null}"

if [[ ! "$TARGET_SHA" =~ ^[0-9a-f]{40}$ ]]; then
  echo "Refusing invalid commit SHA: $TARGET_SHA" >&2
  exit 2
fi
if [[ "$EXPECTED_BRANCH" != "main" ]]; then
  echo "Refusing to tag a non-main branch: $EXPECTED_BRANCH" >&2
  exit 2
fi
if [[ -n "$TAG_NAME" && ! "$TAG_NAME" =~ ^v1\\.0\\.0-rc\\.[0-9]+$ ]]; then
  echo "Refusing invalid lab release-candidate tag: $TAG_NAME" >&2
  exit 2
fi

required_workflows=(
  "Chain2Wire-SOC CI"
  "Live CISA KEV feed compatibility"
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
  "Kubernetes LIVE manifest validation"
  "Chain2Wire-SOC optional GNN model tests"
)

main_sha="$(git ls-remote origin refs/heads/main | awk 'NR==1 {print $1}')"
if [[ "$main_sha" != "$TARGET_SHA" ]]; then
  echo "Refusing to tag stale main commit $TARGET_SHA: WAITING; current main is $main_sha"
  echo "ready=false" >> "$GITHUB_OUTPUT"
  exit 0
fi

runs_json="$(gh api "repos/${GITHUB_REPOSITORY:?}/actions/runs?head_sha=$TARGET_SHA&per_page=100")"
for workflow in "${required_workflows[@]}"; do
  latest_run="$(jq -c --arg name "$workflow" --arg sha "$TARGET_SHA" '
    [.workflow_runs[]
      | select(.name == $name and .head_sha == $sha and .head_branch == "main" and .event == "push")]
    | sort_by([.run_number, .run_attempt])
    | last // empty
  ' <<<"$runs_json")"

  if [[ -z "$latest_run" ]]; then
    echo "WAITING: $workflow has no push run for exact main commit $TARGET_SHA"
    echo "ready=false" >> "$GITHUB_OUTPUT"
    exit 0
  fi

  latest_status="$(jq -r '.status' <<<"$latest_run")"
  latest_conclusion="$(jq -r '.conclusion // ""' <<<"$latest_run")"
  latest_run_id="$(jq -r '.id' <<<"$latest_run")"

  if [[ "$latest_status" != "completed" ]]; then
    echo "WAITING: $workflow run $latest_run_id is $latest_status"
    echo "ready=false" >> "$GITHUB_OUTPUT"
    exit 0
  fi
  if [[ "$latest_conclusion" != "success" ]]; then
    echo "BLOCKED: latest $workflow run $latest_run_id concluded $latest_conclusion; no tag will be created"
    echo "ready=false" >> "$GITHUB_OUTPUT"
    exit 0
  fi

  echo "PASS: $workflow run $latest_run_id"
done

# The 15 named gates above are mandatory. Require all other exact-main
# push-triggered workflows to be complete and non-failing as well.
latest_push_runs="$(jq -c --arg sha "$TARGET_SHA" '
  [.workflow_runs[]
    | select(.head_sha == $sha and .head_branch == "main" and .event == "push")]
  | group_by(.name)
  | map(sort_by([.run_number, .run_attempt]) | last)
' <<<"$runs_json")"
incomplete_runs="$(jq -r '[.[] | select(.status != "completed") | .name + " (#" + (.id|tostring) + ")"] | join(", ")' <<<"$latest_push_runs")"
if [[ -n "$incomplete_runs" ]]; then
  echo "WAITING: exact-main push workflows still running: $incomplete_runs"
  echo "ready=false" >> "$GITHUB_OUTPUT"
  exit 0
fi
failed_runs="$(jq -r '[.[] | select(.conclusion != "success" and .conclusion != "skipped" and .conclusion != "neutral") | .name + " (#" + (.id|tostring) + "): " + (.conclusion // "unknown")] | join(", ")' <<<"$latest_push_runs")"
if [[ -n "$failed_runs" ]]; then
  echo "BLOCKED: exact-main workflow failures remain: $failed_runs"
  echo "ready=false" >> "$GITHUB_OUTPUT"
  exit 0
fi

open_prs="$(gh api "repos/$GITHUB_REPOSITORY/pulls?state=open&per_page=100" --jq 'length')"
if [[ "$open_prs" != "0" ]]; then
  echo "WAITING: $open_prs open pull request(s) remain; no tag will be created"
  echo "ready=false" >> "$GITHUB_OUTPUT"
  exit 0
fi

# When a completed workflow_run event is replayed, reuse a candidate tag
# that already points to this exact target. Otherwise choose the next
# numeric candidate (rc.9 -> rc.10), independent of lexical sort order.
if [[ -z "$TAG_NAME" ]]; then
  while IFS= read -r candidate; do
    [[ "$candidate" =~ ^v1\\.0\\.0-rc\\.[0-9]+$ ]] || continue
    candidate_target="$(git rev-parse --verify "$candidate^{commit}" 2>/dev/null || true)"
    if [[ "$candidate_target" == "$TARGET_SHA" ]]; then
      TAG_NAME="$candidate"
      break
    fi
  done < <(git tag --list "v1.0.0-rc.*")
fi
if [[ -z "$TAG_NAME" ]]; then
  TAG_NAME="$(python scripts/next_lab_release_tag.py)"
fi

if git ls-remote --exit-code --tags origin "refs/tags/$TAG_NAME" >/dev/null 2>&1; then
  existing="$(git ls-remote origin "refs/tags/$TAG_NAME^{}" | awk 'NR==1 {print $1}')"
  if [[ -z "$existing" ]]; then
    existing="$(git ls-remote origin "refs/tags/$TAG_NAME" | awk 'NR==1 {print $1}')"
  fi
  if [[ "$existing" != "$TARGET_SHA" ]]; then
    echo "Refusing to move existing tag $TAG_NAME from $existing to $TARGET_SHA; BLOCKED"
    echo "ready=false" >> "$GITHUB_OUTPUT"
    exit 0
  fi
  echo "Tag $TAG_NAME already points to $TARGET_SHA; preserving the existing tag"
  echo "tag=$TAG_NAME" >> "$GITHUB_OUTPUT"
  echo "ready=true" >> "$GITHUB_OUTPUT"
  exit 0
fi

git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git tag -a "$TAG_NAME" "$TARGET_SHA" -m "Chain2Wire-SOC $TAG_NAME research/lab candidate

R1: SynthChain lineage admission and paired graph/tabular experiment remain externally blocked.
R2: independent verifier ground truth remains an external research blocker.
R3: ICJ underperformed TF-IDF and abstained on all evaluated findings.
R4: TTA showed no detection lift and pseudo-label poisoning risk.

This annotated tag identifies a research/lab candidate only. It is not a production certification and does not establish the central research hypothesis."
git push origin "refs/tags/$TAG_NAME"
echo "Created annotated tag $TAG_NAME at $TARGET_SHA"
echo "tag=$TAG_NAME" >> "$GITHUB_OUTPUT"
echo "ready=true" >> "$GITHUB_OUTPUT"
