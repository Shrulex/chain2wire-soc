# Reproducible CI dependency lock

- Lock: `ci-py311-linux.lock`
- Platform: Ubuntu Linux x86_64, CPython 3.11, CPU-only PyTorch.
- Source snapshot: clean-clone workflow run #51571563424, artifact #17761174169.
- SHA-256: `f54b16a3d3e7bdd96c517267eb4cc29e117d88b084fa28e38816e8c1e0a9acee`.
- The lock includes all dependencies resolved by the clean-clone workflow, plus the security-audited setuptools 84.1.0 and pinned wheel 0.46.1 for non-isolated project installation.
- The PyTorch CPU wheel index is declared in the requirements file. This is a CI/Linux lock, not a universal Windows developer lock.

Reproduce the CI environment from a clean checkout:

```bash
python -m pip install -r requirements/ci-py311-linux.lock
python -m pip install --no-deps --no-build-isolation -e .
python -m pip check
```

When updating the lock, use a fresh Ubuntu/CPython 3.11 runner, run the full dependency audit first, review every package change, record the new lock SHA-256 and clean-clone artifact, then rerun the clean-clone suite using the updated lock. Do not update the lock from an unreviewed developer workstation.
