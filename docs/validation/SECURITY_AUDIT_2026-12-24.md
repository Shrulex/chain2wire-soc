# Automated security audit evidence — 24 December 2026

**Merged implementation:** PR #276, merge commit  `d28a7abda5eeece21c973049f0409f354f2a9ba1`.  
**Workflow:** [Dependency Security Audit run #51512537090](https://github.com/Shrulex/chain2wire-soc/actions/runs/51512537090).  
**Artifact:** `secret-and-infrastructure-security-reports`, SHA-256 `38496bc99d6894448db4223074f15cfccf78bc77e203ff97e918286bfc93bd30`.

## Results

| Control | Result | Evidence |
|---|---:|---|
| Gitleaks full Git-history scan | 0 findings | `gitleaks.json` |
| Trivy Docker/Compose/Render/CI configuration scan | 0 HIGH/CRITICAL failing misconfigurations | `trivy-config.json` |
| Trivy source dependency scan | 0 HIGH/CRITICAL vulnerabilities | `trivy-fs.json` |
| Syft CycloneDX SBOM | 126 components | `source-sbom.cdx.json` |
| Existing Python dependency/Bandit and dashboard npm audits | Passed | Same workflow run |

The first scan pass found 50 generic-api-key false positives in checked-in environment templates, deterministic test values, UUIDs, service identifiers and example deployment references. These were inspected against commit-pinned source. A narrow `.gitleaks.toml` rule allowlist suppresses only the `generic-api-key` rule for those exact paths; all other Gitleaks rules remain active. The final full-history scan reported zero findings.

Trivy initially flagged `docker/object-store-init.Dockerfile` for running as root (DS002). The image now creates a dedicated `objinit` user, prepares and owns its home/config directory and runs `mc` as non-root. The final Trivy configuration scan reports zero HIGH/CRITICAL failures.

## Scope and limitations

These are automated repository, dependency, secret-history and infrastructure-configuration checks. They are not an independent penetration test, external security certification, live-tenant threat model review or production security sign-off. The generated SBOM is a source-tree inventory and should be retained with release provenance; it does not by itself prove every runtime image or externally provisioned dependency is covered.
