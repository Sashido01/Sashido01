# Engineering case studies

[Русский](CASES.md) · **English**

[Portfolio overview](README.en.md) · [Full portfolio](PORTFOLIO.en.md) · [Engineering activity](ACTIVITY.en.md) · [Ecosystem](ECOSYSTEM.en.md) · [Demos](SHOWCASE.en.md)

Three examples of engineering decisions: problem, approach, observed outcome, and evidence boundaries. Documentation links are pinned to specific commits; results apply to the stated checks, not automatically to current versions.

## TESSERA — reproducible delivery of AI-agent skills

**Problem.** Automated agents need controlled task scope; installing a skill does not demonstrate its actual use. The delivered catalog must be independently verifiable outside the agent environment.

**Approach.** PR verification is separated from a dedicated signing build on an annotated tag. The version, main ancestry, and repeatable ZIP build are checked; OIDC and attestation permissions are restricted to the signing job. Following a Python cache incident, bytecode writes were disabled and a post-test rebuild was added without weakening the gate.

**Outcome.** The signing build for tag `v0.0.21` succeeded on 24 November 2026. The report records independent SHA-256 verification of the 105,849-byte ZIP and verification of 17 manifest files; the owner confirmed attestation verification through GitHub CLI. Separately, the TD17 Windows Codex CLI pilot was accepted with positive and negative Stop protocol observations.

**Limits.** An attested build of a specific tag is not a product release. Full automatic skill activation, mandatory execution across clients, and Project Cleanup have not been accepted. Stop evidence applies to gate 0.0.9; the changed gate requires targeted verification.

[Trusted build architecture and report](https://github.com/Sashido01/TESSERA/blob/6ca0673fe7929b58ee33fdb2b2502db8169edf66/docs/TRUSTED_BUILD.md) · [Actual CI](https://github.com/Sashido01/TESSERA/actions/runs/45348928593) · [Pilot record](https://github.com/Sashido01/TESSERA/blob/6ca0673fe7929b58ee33fdb2b2502db8169edf66/docs/AGENT_PILOT.md)

## YAPLIX — verifiable game generation and storage

**Problem.** LLM-assisted HTML5 game generation requires more than a working interface: results must be checked safely, versions retained, and standalone export supported.

**Approach.** A TypeScript/Node.js backend separates generation, HTML checks, and isolated browser execution. It uses CSP, a sandboxed iframe, Chromium, and transactional SQLite storage. On failed verification, the original version is retained. My role in the team project is lead developer and integrator; team attribution is recorded in AUTHORS.

**Outcome.** The README documents live game generation through Ollama Cloud. A separate candidate check with authored Canvas 2D HTML passed at 320, 390, and 844 px; reopening SQLite and exporting HTML returned the original bytes, and SQLite integrity was confirmed. The report records 32/32 targeted tests and 19/19 Python tests in an independent checkout.

**Limits.** The authored HTML used in the storage check is not a live inference result. Positive WebGL scenarios exceeded the time limit; compatibility across all models, devices, and WebGL remains unverified. Candidate checks do not automatically apply to the earlier installed package.

[Architecture](https://github.com/Sashido01/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/docs/architecture.md) · [Verification report](https://github.com/Sashido01/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/docs/submission-verification.md) · [Generation demonstration](https://github.com/Sashido01/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/README.md) · [Attribution](https://github.com/Sashido01/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/AUTHORS.md)

## tinvest-devkit — safe financial API client

**Problem.** Financial data requires exact arithmetic, brokerage account isolation, and bounded requests. A wrong account identifier or unbounded pagination must not silently return incorrect results.

**Approach.** The Python client implements a read-only contract, `Decimal`, account-scope validation, and bounded pagination. Repeated cursors or exceeded bounds raise errors rather than returning incomplete results. CLI commands `doctor` and `new` simplify diagnostics and scaffolding; scaffolding does not create a real .env or copy tokens.

**Outcome.** CI for commit `61ceddf` on 2 November 2026 confirmed unit tests, dependency consistency, and wheel builds on Windows and Ubuntu (Python 3.11). Client tests include negative cases for account-scope mismatch and repeated cursors.

**Limits.** These checks are not live brokerage account, trading, or investment return tests. The tooling is intended for data reads.

[Tooling overview](https://github.com/Sashido01/tinvest-devkit/blob/61ceddfcadca58aa9cd246694efac42b4b000ee7/README.md) · [Security boundaries](https://github.com/Sashido01/tinvest-devkit/blob/61ceddfcadca58aa9cd246694efac42b4b000ee7/docs/SECURITY.md) · [Client tests](https://github.com/Sashido01/tinvest-devkit/blob/61ceddfcadca58aa9cd246694efac42b4b000ee7/tests/test_client.py) · [Actual CI](https://github.com/Sashido01/tinvest-devkit/actions/runs/41541475722)

[Portfolio overview](README.en.md)
