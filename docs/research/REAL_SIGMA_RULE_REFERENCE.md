# Pinned public Sigma rule reference

This source is used to verify parser compatibility only. It is not a dataset, label source, attack replay, or detection-performance benchmark.

| Field | Value |
|---|---|
| Repository | SigmaHQ/sigma |
| Immutable commit | 97a340da810a1dc0a0f937caf462c912a9923528 |
| Path | rules/windows/builtin/security/win_security_susp_failed_logon_reasons.yml |
| Git blob id | f9f0a753dc59c8fb3f4fdc9147e3a1beb3b52651 |
| Rule id | 9eb99343-d336-4020-a3cd-67f3819e68ee |
| Title | Account Tampering - Suspicious Failed Logon Reasons |

The official rule exercises Windows Security logsource metadata, selections with arrays, lists of alternative maps, all-of wildcard selection logic and a not-filter condition. It is downloaded from the immutable upstream commit in CI. The workflow checks the Git object identity before compiling it with the production evaluator and retains only an aggregate compatibility report.

The rule includes a false-positive warning that legitimate use of disabled accounts may trigger it. This project does not label matches as malicious and does not automatically create incidents or trigger response.

Source: https://github.com/SigmaHQ/sigma/tree/97a340da810a1dc0a0f937caf462c912a9923528/rules/windows/builtin/security
Raw rule: https://raw.githubusercontent.com/SigmaHQ/sigma/97a340da810a1dc0a0f937caf462c912a9923528/rules/windows/builtin/security/win_security_susp_failed_logon_reasons.yml
