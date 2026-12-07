# Beyond Happiness: Reproducibility Materials

Shannon L. Walsh · ORCID: https://orcid.org/0009-0009-7755-0223

**Analytical version 1.1.0** (December 2026). Repository: https://github.com/ShannonLWalsh/afghanistan-beyond-happiness.

Companion to the working paper *Beyond Happiness: Gender Differences in Reported Happiness and Fear of Civic Participation in Afghanistan, 2014–2019, and the Limits of Cross-Survey Comparisons After 2021*. The work is exploratory. The initial aiXiv version received automated review; no independent human peer review or external microdata replication has been established.

## What this repository contains

The publication manuscript and editable publication sources are maintained separately. `Beyond_Happiness_Supplement.pdf` is a fixed December 2026 companion supplement for analytical version 1.1.0; it is retained for convenient scholarly reference, not as a live document requiring synchronization with cosmetic revisions. This package is designed to reproduce the **scientific analyses, tables and figures**, not the typography or latest editorial version of the paper. `METHODS_SNAPSHOT.md` is a fixed, self-contained record of the technical methods and their source references. Section/table identifiers in the claim register refer to the December 2026 revised editorial baseline; later cosmetic pagination or citation changes need not change the analysis release. If scientific results or methods change, issue a new version with a clear change log.

- `Beyond_Happiness_Supplement.pdf`: fixed publication supplement with complete methods, supplementary tables, figures and references. The executable methods snapshot and numerical results remain the reproducibility basis.
- `inputs/`: 70 full-precision aggregate numerical inputs and results. Some earlier exploratory tables intentionally remain frozen. `table_historical.csv`, `province_all.csv`, `paired_metrics.csv`, `paired_metrics_annual.csv` and `paired_threshold_period.csv` are the current expanded tables. `paired_summary.csv`, `paired_annual.csv`, `paired_holm16.csv`, and older overlap/model/multiplicity tables retain the earlier scope. `external_benchmarks.csv` transcribes published aggregates; the disputed 2021 public-office sex-specific values are withheld.
- `critique_check/`: full-precision all-context paired and annual estimates, base-rate arithmetic (equal PR and equal OR), denominator and period sensitivities, executable scripts, and the archived singleton-stratum input.
- `table_*_display.csv`: rounded tables used in the paper and supplement; `figures/`: six principal and four supplementary figures in PNG, vector PDF and SVG.
- `CLAIM_TRACEABILITY.csv`: 180 evidence entries with exact aggregate selectors, transformations or source locators, and manuscript section labels. `PRIOR_CLAIM_TRACEABILITY.csv` preserves the old evidence register; `trace_revision.py` rebuilds the current register and numerical checks.
- `ITEM_CODING.csv`, `questionnaire_audit.csv`, `SOURCE_LOCATORS.md`, `METHODS_SNAPSHOT.md`: definitions, wording checks, documentary locators, methods and source-access limits.
- `archives/`: immutable reconciliation archive (which contains the complete integrated pipeline, six earlier analytical archives and Stutzman audit) and the final adversarial audit. These preserve analytical lineage rather than duplicating old full manuscript packages. Historical archives may contain superseded values, notably the disputed 2021 office-fear benchmark. Current inputs and the methods snapshot take precedence. No separate current or prior publication manuscript is stored in this repository.
- `requirements.txt`: tested software versions. `REANALYSIS_VALIDATION.json`, `REVISION_VALIDATION.json`, `RELEASE_VERIFICATION.json`: validation and packaging checks. `SHA256SUMS.txt`: file checksums, excluding the manifest itself. `CITATION.cff`: citation metadata.

## Reproduction

Tested with CPython 3.13.5. Install the versions in `requirements.txt` in an isolated environment. Earlier analytical archives document any different dependencies in their own READMEs.

Obtain the original ARDA cumulative SAP Stata file separately from its provider, subject to applicable access terms: https://www.thearda.com/data-archive?fid=AFGHAN&tab=1 . Use the cumulative 2006–2019 Stata file named `Survey of the Afghan People, 2006-2019.dta` (129,834 archived records). Expected SHA-256: `5de8a677451708c4870c0c653b0d49bf09e86b9838436af7f6e7168d4b28132f`. The original dataset and third-party synthetic or licensed respondent-level datasets are not included. Do not upload them to this repository.

From the extracted repository root, verify the released files **before** rebuilding (`sha256sum -c SHA256SUMS.txt` on systems with GNU coreutils). The manifest is a checksum list, not a signature. Then execute:

```bash
python -m pip install -r requirements.txt
python extend_office.py '/path/to/Survey of the Afghan People, 2006-2019.dta'
python reanalysis.py '/path/to/Survey of the Afghan People, 2006-2019.dta'
python stress_test.py '/path/to/Survey of the Afghan People, 2006-2019.dta' .
python civic_battery.py '/path/to/Survey of the Afghan People, 2006-2019.dta' .
python targeted_checks.py '/path/to/Survey of the Afghan People, 2006-2019.dta'
python critique_check/check.py '/path/to/Survey of the Afghan People, 2006-2019.dta' .
python critique_check/equal_odds.py
python measurement_robustness.py '/path/to/Survey of the Afghan People, 2006-2019.dta'
python build.py
python trace_revision.py
```

The first command reconstructs archived-cluster X26D marginal estimates; the second computes province- and archived-cluster paired estimates and other revision analyses; the third and fourth calculate scope/threshold/common-target sensitivities and the 20-test Holm diagnostic. `design_reference.py` supplies earlier estimators and definitions. The targeted checks regenerate the 48-test paired analysis, annual signs, equal-PR benchmarks and historical period/denominator diagnostics, checking all 20 earlier paired estimates and standard errors. Its prior design-sensitivity input is extracted from the earlier immutable design audit (see `SOURCE_LOCATORS.md`). `equal_odds.py` regenerates the equal-OR benchmark. The scripts use frozen earlier aggregate inputs for verification and published inputs for external calculations. For a full rebuild of earlier analytical components follow the archived READMEs inside `archives/Afghanistan_full_text_novelty_reconciliation.zip` (including `archives/Afghanistan_integrated_manuscript_evidence_audit.zip`). The current release does not claim that every earlier model was rerun for every editorial revision.

### Rebuild displays without respondent-level data

Run `python measurement_robustness.py --aggregate-only`, `python build.py` then `python trace_revision.py` to regenerate the tables, figures, evidence register and validation checks from supplied aggregate outputs. `python build.py --reuse-figures` regenerates the display tables while leaving the supplied figure files intact. Neither command needs manuscript sources or renders publication documents. The optional `--documents` flag is for the author only, when both separately maintained Markdown sources are present in the repository root. Document generation is not needed to reproduce the analytical outputs. Figure-rendering metadata and fonts may differ between platforms; verify the released bytes against the manifest and compare numerical displays after rebuilding rather than expecting independently generated PDF/SVG metadata to be byte-identical.

## New post-review analyses (v1.1.0)

`measurement_robustness.py` reads the verified original source and produces aggregate components, 18 annual sharp missing-item completion regions and three period summaries; no respondent-level records are exported. Direct record-level bounds, response-pattern enumeration and a missing-mass decomposition are cross-checked. The script also produces hypothetical signed reporting-bias shifts, point/lower-endpoint tipping values and a feasible four-prevalence balanced shift, plus original Holm-family counts. `--aggregate-only` recreates summaries and checks from the released aggregate components without the Stata file; it cannot independently verify the microdata extraction. New display tables correspond to main Tables 4–5 and supplement Tables S10–S11. The script does not identify DIF, validate translations, repair survey variance or address missing respondents. The fixed companion supplement and methods snapshot now correspond to v1.1.0.

## Interpretation and limitations

The 15 selected outcomes and paired context family are retrospective. The earlier five-context family (20 tests) and the expanded 12-context family (48 tests) are both retained. All three political-participation fear items are included. Province deletion across waves is coarse geographical sensitivity, not recovered design variance and not guaranteed conservative. Both Holm20 and Holm48 are targeted exploratory families conditional on the same province-block standard errors; neither adjusts for every investigation. 2021 SAP and 2022 selected-sample benchmarks are not pooled with the primary waves. The contemporary comparison is instrument-, sample- and assumption-specific; no causal or common-welfare interpretation is established. The prior 2014 male-happiness discrepancy, missing design information, unverified measurement equivalence, lack of 2021 and other contemporary microdata, and limited full-text source access remain disclosed. The 2021 office-fear sex estimates are missing in the active table because the original report contradicts itself; `inputs/sap2021_office_conflict.csv` preserves both label assignments and the appendix aggregate.

## Versioning and citation

Cite the working paper and identify the analytical release/tag or commit used. Use a fixed release tag `v1.1.0` for this post-review analytical release. Preserve `v1.0.0` if it already exists; do not move earlier tags. The initial working-paper DOI, if registered, identifies that earlier edition; this release has no newly assigned paper DOI. Correcting a typo, an ORCID or DOI line, citation formatting, or adding a link to this repository in the paper is an editorial change; it does not change the analysis release. Update `CITATION.cff` or this README if a paper URL/DOI becomes available, without regenerating the numerical materials. Any revised methods, inputs, analytical results or numerical displays should receive a new version. Publication files can be posted alongside the paper, with the analytical release linked from its data availability section. The repository supplement is an immutable reference snapshot; routine editorial changes to the main paper do not require replacing it. The checksum manifest is refreshed for the substantive v1.1.0 addition. The previously released input tables, critique-check files and figures remain unchanged.

## Access and permissions

This package does not confer redistribution rights to underlying datasets, publications or external replication materials. Confirm applicable permissions for aggregate outputs, archived materials and original code before public deposit. No license for third-party data or code is asserted. The author reports that the repository is complete; its remote contents were not independently verified in preparing this documentation update. No external reproduction is claimed. Internal computational checks establish consistency, not verified survey design, representativeness or independent peer review.
