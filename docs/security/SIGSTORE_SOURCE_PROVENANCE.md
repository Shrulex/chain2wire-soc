# Sigstore source provenance (private repository)

## What this provides

The workflow archives the exact Git commit on main, generates an in-toto Statement v1 with the SLSA provenance v1 predicate, records the source archive SHA-256, repository commit, workflow path and GitHub Actions run identity, and stores a private workflow artifact for review.

The optional signing job uses GitHub Actions OIDC with Sigstore Cosign keyless signing. It does not store a long-lived signing key or require an API key. The job signs the provenance statement, verifies the bundle against the exact workflow identity and GitHub Actions OIDC issuer, then uploads a second workflow artifact.

This is self-generated source-build provenance, not a claim of SLSA Build Level 3, independent builder isolation, binary/container image provenance or attestation that the source is safe.

## Why signing is explicitly gated

GitHub's native artifact attestations are restricted for private repositories on GitHub Free/Pro/Team; private/internal repository support requires GitHub Enterprise Cloud. This project stays private and free-only.

Sigstore keyless signing uses the public Fulcio/Rekor trust infrastructure. Rekor is a public transparency log. A signed statement reveals the private repository name, commit SHA, workflow path, signer identity and Actions run metadata. It does not upload source code, but it does publish this metadata. Therefore the manual workflow_dispatch input publish_to_public_rekor defaults to false. The signing job runs only when an operator explicitly changes it to true. A normal push to main only creates a private, unsigned preparation artifact.

## Run

1. Open Actions → Sigstore source provenance → Run workflow on main.
2. Inspect the warning on public transparency-log disclosure.
3. Keep publish_to_public_rekor false to create only the private preparation artifact.
4. Set it to true only when public disclosure of the repository/commit/workflow metadata is acceptable. The workflow uses OIDC; no API key or stored signing key is required.

## Verify a signed artifact

Download and extract the artifact named chain2wire-source-provenance-sigstore. Install Cosign 3.x or later, then run:

    cosign verify-blob \
      --bundle chain2wire-source.intoto.sigstore.json \
      --certificate-identity "https://github.com/Shrulex/chain2wire-soc/.github/workflows/sigstore-source-provenance.yml@refs/heads/main" \
      --certificate-oidc-issuer "https://token.actions.githubusercontent.com" \
      chain2wire-source.intoto.jsonl

Then verify the statement subject digest and repository/commit binding:

    python eval/verify_slsa_provenance.py \
      --statement chain2wire-source.intoto.jsonl \
      --archive chain2wire-source.tar.gz \
      --repository Shrulex/chain2wire-soc \
      --commit FULL_COMMIT_SHA \
      --workflow-path .github/workflows/sigstore-source-provenance.yml

The Python verifier checks statement type, predicate type, archive SHA-256, exact repository/workflow identity and resolved Git commit. Cosign verifies the signature, Fulcio certificate identity and issuer, and Sigstore bundle proof.

## Limits

- No signed OCI image is produced because the current Render deployment builds from source and no immutable release image is published by this project.
- No deploy-environment attestation, SBOM attachment to a signed release or independent build runner isolation is claimed.
- Public Rekor publication is intentionally not automatic for this private repository.
