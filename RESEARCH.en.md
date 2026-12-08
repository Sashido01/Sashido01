# Engineering Research — technical experiments

[Русский](RESEARCH.md) · **English**

[Full portfolio](PORTFOLIO.en.md) · [Engineering case studies](CASES.en.md)

Technical experiments from public projects: measurements, testable hypotheses, and negative results. This is a review of previously documented work, not new runs or academic publications. Dates and versions refer to the original experiments; current product status may differ.

## 01 / TESSERA — CI critical path

**Question.** Can mandatory checks finish sooner without reducing coverage or weakening the release gate?

**Method.** Measure group durations, separate independent host/container checks, retain exact SHA, history, pinned tools, and required success of every mandatory job. Compare comparable real runs; account separately for queue time and runner-minutes.

| Observation or calculation | Value | Status |
| --- | --- | --- |
| Baseline main, run 45568501762 | 943 s, including history 488 s | Reported measurement |
| T19.02: ideal critical path | max(488, 943 − 488) = 488 s | Calculation without overhead |
| Main v0.0.69, run 45584865396 | 625 s to validate; catalog 621 s, history 401 s | Reported measurement |
| T19.03: four source/path steps | 111 + 66 + 25 + 25 = 227 s | Sum of measured steps |
| T19.03: ideal critical path | max(621 − 227, 401, 227) = 401 s | Calculation without overhead |

**Negative control.** The two-group local gate was checked against all 16 combinations of success/failure/cancelled/skipped: only success/success was accepted; two missing variables were rejected. This tests gate logic, not GitHub scheduling. On 8 December 2026 run 48145038014 recorded HISTORY_TIMEOUT at 480 s. The report proposes 660 + 660 s history budgets within a 1500 s job, leaving 180 s reserve.

**Conclusion.** Separating independent checks yields a testable critical-path hypothesis, not a proven speedup. Comparable p50/p95 runs and total runner-minutes must be compared. Increasing a timeout does not itself speed up CI. Final speedup and the changed budget outcome are not established by these data.

[Report and method](https://github.com/Sashido01/TESSERA/blob/5e416257c1ae477da1ea6e0b701ad577b4b4fd17/docs/CI_PERFORMANCE.md) · [Baseline CI](https://github.com/Sashido01/TESSERA/actions/runs/45568501762) · [CI v0.0.69](https://github.com/Sashido01/TESSERA/actions/runs/45584865396) · [Recorded failure](https://github.com/Sashido01/TESSERA/actions/runs/48145038014)

## 02 / YAPLIX — browser isolation and reproducibility

**Question.** Can generated HTML be accepted without weakening browser isolation, while preserving the accepted version?

**Method.** The 26 October 2026 report describes checks of a local Ubuntu candidate: pinned Chromium headless-shell revision 1248, chromiumSandbox, CSP, offline opaque iframe. An authored Canvas 2D fixture was tested at widths 320, 390 and 844 px. After validateDocument/browserCheck, it was stored in an isolated SQLite database, closed, reopened, and compared byte-for-byte with API output and export.

**Observations.** The authored fixture passed three viewport profiles; rereading and HTML export returned the original bytes, SQLite integrity passed. An independent checkout confirmed 32/32 targeted tests and 19/19 Python tests. Two other offline games were rejected by the strict gate for their DOM UI. Two positive WebGL scenarios exceeded the 18-second limit twice; one scenario also exceeded it on unchanged CORE-001 code. Negative WebGL checks passed.

**Conclusion.** Separating validation, version acceptance and export enables reproducible checks of a specific artifact. A timeout does not prove a WebGL defect or justify disabling the sandbox. Positive WebGL scenarios remain NOT_VERIFIED in the cited report.

**Limits.** The fixture is not live inference. The exact local candidate SHA is in an unpublished report and is not established here; the link pins the public report, not the local candidate source. Physical phones, Windows installer, an independent computer and hosted Actions for this candidate were not tested.

[Report of 26 October 2026](https://github.com/Sashido01/YAPLIX/blob/bfacc2a3ca8b032935ad5b5b1f8786f8afc4ad71/docs/submission-verification.md)

## 03 / 21% — network volume and browser latency

**Question.** How can transfer volume be reduced without removing functionality, while separating resource changes from loading-time variability?

**Method.** Preserve the initial baseline; paired measurements on the same runner/browser, five loads per variant and cache mode. Network transferSize is checked separately from static/encoded/decoded bytes. Optimizations: one inert MATRIX form template instead of seven copies; compact home CSS while retaining full CSS for other routes.

| Version or baseline | Median uncached transfer |
| --- | --- |
| Initial baseline | 189,599 B |
| v0.0.89 | 205,572 B |
| v0.0.90 | 202,427 B |
| v0.0.91 | 196,953 B |

**Result.** v0.0.89 → v0.0.91: 205,572 − 196,953 = 8,619 B, or 4.19% of v0.0.89. The remaining difference from the original baseline is +7,354 B (+3.88%). v0.0.91 main confirmed the same transfer median; PR CI recorded 88 JS + 45 Python tests and 64 screenshots. Latency measurements vary between runners; phase intervals do not equal exclusive CPU/JS/layout time.

**Conclusion.** Transfer reduction is verified for specific versions; eliminating latency is not. A later v0.0.101 report records 196,958 B versus 189,599 B, four warnings and zero errors. Do not mix these data with another route or claim final optimization. Remaining phase diagnostics were deferred beyond release 0.1.0.

[Public experiment record](https://github.com/Sashido01/21percent/issues/92) · [Release 0.1.0 readiness record](https://github.com/Sashido01/21percent/blob/ef0974d1294e12f98a28fc7c06a74da91107ae3e/docs/RELEASE_010.md)

## 04 / Reproducibility principles

- Record the baseline, experiment scope, metric and success criterion first.
- Preserve versions, commands, environment parameters, exact sources and negative results.
- Distinguish measurements, calculated models, observations and hypotheses; do not compare incompatible runs.
- Do not weaken checks for a successful status; bound the experiment and record unverified aspects.
- Publish new research only after actual execution and verification of primary evidence.

[Full portfolio](PORTFOLIO.en.md)
