# Corrected OpTC release — label, rights and feasibility gate

**Audit date:** 14 December 2026  
**Preferred research candidate:** Corrected version of the DARPA OpTC dataset, Version 1.0  
**Decision:** **not admitted** for Chain2Wire training or detection-performance evaluation. This release supersedes the original DARPA archive as the preferred starting point, but its labels, custom terms, file inventory and resource requirements still need review.

## 1. Authoritative source and version

The official project page, [A New Hope for DARPA OpTC](https://correctedoptc.inria.fr/), states that the original OpTC release contains mismatched unique identifiers and imprecise labels. The authors report correcting identified errors and providing host- and network-level labels. The associated dataset is hosted by Recherche Data Gouv:

- **Dataset:** [Corrected version of the DARPA OpTC dataset](https://doi.org/10.57745/UXCWOC)
- **Version:** 1.0
- **Publication date:** 28 January 2026
- **Authors:** Frédéric Majorczyk, Barbara Pilastre and Fanny Dijoud
- **Producers:** INRIA, DGA and AMIAD
- **Dataset page's rights field:** **Custom Dataset Terms**. Do not infer CC BY or blanket public-domain reuse rights from the original DARPA release or from individual files being marked publicly accessible.
- **Method paper:** Majorczyk, Pilastre and Dijoud, “A New Hope for DARPA OpTC,” 18th Cyber Security Experimentation and Test Workshop / ACSAC 2025 Workshops, DOI [10.1109/ACSACW69556.2025.00064](https://doi.org/10.1109/ACSACW69556.2025.00064), [IEEE record](https://ieeexplore.ieee.org/abstract/document/11417997). The publicly readable [CSET presentation](https://www.acsac.org/2025/workshops/cset/proceedings/Majorczyk-ANewHopeForDARPAOpTC-2025-12-08.pdf) is a slide deck, not a substitute for verifying the publisher paper or the data terms.
- **Correction/label scripts:** [Inria GitLab project](https://gitlab.inria.fr/fmajorcz/a_new_hope_for_darpa_optc). Its project site is currently access-protected in this review; the script source was not audited.

The original [Five Directions release](https://github.com/FiveDirections/OpTC-data) remains the upstream provenance and reference for its red-team ground-truth PDF, original eCAR/BRO files and published errata. Keep original and corrected versions as distinct source versions; never silently overwrite the original lineage.

## 2. Scale and acquisition boundary

The Data Gouv record lists one small README and ten daily TAR archives. The smallest listed archive is 12.5 GB (16 September 2019); examples of other daily archives are 63.1 GB, 64.9 GB, 87.2 GB and 104.3 GB. The deposit itself warns that it is too large to download as one dataset.

Consequences for this project:

- No archive has been downloaded, no user-side storage has been consumed, and no external terms have been accepted.
- Do not download the archives to the constrained laptop or stage them in CI merely to discover their contents.
- The current `eval.optc_profiler` accepts bounded extracted JSONL/NDJSON (plain or gzip); it does **not** read the corrected TAR release directly. It must not be described as having profiled corrected OpTC.
- First review the exact Custom Dataset Terms and permitted-use/redistribution conditions. Do not accept a click-through agreement, submit a guestbook, or agree to new conditions on the user's behalf.
- Obtain an immutable file inventory (file ID, date, bytes, publisher checksum, format and archive/member layout) before any sample design. A TAR member's hash is not a substitute for the archive's hash; record both.
- The 16 September archive is the smallest listed, but it is not automatically a valid attack sample. The authors' presentation describes three APT scenarios in the final three days of the exercise. A smaller early-day archive may serve schema/background feasibility only, not positive detection evaluation.

The original DARPA README describes roughly 1 TB compressed and says that 500 of the 1,000 planned hosts were collected. The authors' presentation describes nine days (16–25 September 2019) and refers to 1,000 Windows clients plus servers. Treat this as a source-description discrepancy to resolve from the actual corrected release metadata and files; do not silently choose one host count or time window.

## 3. What the correction and labels do—and do not—establish

The authors' public presentation reports an iterative correction process for actor-ID mismatches. It shows three correction passes reducing the reported proportion of erroneous events from 4.22% in the original to 1.60% after the third pass; the proportion of processes with errors remained 28.24% after that pass. The authors state that the three passes took one month. These are **the authors' reported correction statistics**, not measurements by Chain2Wire and not proof that the corrected data are error-free.

The published label methodology needs to be preserved as source-specific evidence:

**Network labels**
- The authors use C2 information, compromised-client descriptions and contextual details such as browsing and RDP activity to filter Zeek logs.
- They manually verify selected records and extend the analysis to other clients.
- The presentation identifies extra clients whose C2 connection patterns resemble documented attack clients; those connections are labelled malicious even though eCAR records are not provided for those clients.
- Therefore, a network-only positive can be a legitimate source-native label but cannot be forced into a host/network joined incident if the host-side evidence is absent.

**Host labels**
- The authors use known malware-agent PIDs and contextual evidence such as RDP connections and process injection to reconstruct process trees.
- Their described propagation rule labels activities of descendant processes malicious when the parent is malicious.
- This is a documented heuristic/lineage rule, not independent per-event human adjudication. It can propagate labels beyond directly observed malicious actions and needs sensitivity analysis.

**Label comparison**
- The authors compare their labels with labels from Nikulshin and Tahli and with Flash labels, using three critical clients (051, 201 and 501) and three IDS approaches (Kairos, Flash and a graph auto-encoder).
- Their presentation says label choice changes measured IDS results and that their labels converge with Nikulshin/Tahli for some results; it is not a universal agreement guarantee or Chain2Wire result.
- The authors list as future work merging label sources and introducing at least three categories: malicious, related to malicious activity and benign. This signals that binary labels do not fully represent evidence strength or causal proximity.

**Chain2Wire label policy:** preserve every upstream label and its source/method separately. Do not convert unlabeled records into benign. For internal experiments, use distinct states such as `MALICIOUS`, `RELATED_TO_MALICIOUS`, `BENIGN_REVIEWED` and `UNKNOWN` only when the source evidence supports the mapping. Preserve network-only labels and orphan host events. Do not use label-construction inputs (known malware PID, C2 destination, documented compromised-client list or the derived process-tree propagation) as ordinary predictor features without a leakage-controlled ablation.

## 4. Required experiment design

The corrected release is now the first candidate to evaluate for H1, but the admission gate remains closed until these checks pass:

1. Review the exact Custom Dataset Terms, permitted use, redistribution, retention and attribution conditions; record the terms version/hash and approval reference. No terms have been accepted in this review.
2. Pin DOI/version, all ten archive file IDs, exact sizes/checksums, archive format, member inventory and timestamps. Resolve the 500-versus-1,000 host-description discrepancy.
3. Audit the correction scripts and map each correction pass to fields/IDs altered. Verify actor-ID cardinality, source-to-source relationships, duplicate handling and any residual error classes on a complete selected subset.
4. Audit the original and corrected host/network schemas side by side. Quantify missingness, duplicated objects, orphan records, time-zone/clock behaviour and host coverage.
5. Freeze the host and network label provenance separately: documented activity, evidence used, manual verification rule, PID/process-tree propagation, C2 matching rules, clients without eCAR and unknown intervals.
6. Select one documented attack scenario and matched benign background only if a complete, legally usable slice can be staged within available free resources. Do not assume the 16 September 12.5 GB file contains an attack. Do not cherry-pick event fragments after inspecting model scores.
7. Before fitting, map source-native labels to a versioned label table and preserve unknowns. Have a second reviewer reproduce the mapping; record disagreements and confidence/coverage.
8. Compare exact actor/process/flow/evidence identifiers with weaker endpoint/time-window and time/IP baselines. Report edge precision/recall, false-link rate, orphan/coverage, attack-step coverage, benign false-link rate and missing-ID sensitivity.
9. Split by host, campaign/scenario and process lineage, with a chronological holdout. Keep original/corrected copies and derivative records in the same split group. Use the corrected/original comparison as a correction ablation, not as independent extra samples.
10. Keep label construction features out of predictors, or report a separate leakage ablation. Report source-native label agreement separately from any independently adjudicated incident metric.

If a complete attack/background slice cannot be legally and technically staged without paid resources, record a negative feasibility result. Do not weaken the gate or fabricate a joined dataset from unrelated sources.

## 5. Current decision

**Preferred candidate:** corrected OpTC Version 1.0.  
**Admission:** not admitted.  
**Acquisition:** none.  
**Ground-truth mapping:** none completed by Chain2Wire.  
**Model training/metrics:** none.  
**Profiler validation on corrected release:** none; current profiler has not been run on a corrected archive.

This release improves the project's options, but it does not yet justify an OpTC detection claim. H1 remains unconfirmed until source terms, corrections, event/label lineage, complete-slice feasibility and independent review are established.


## 6. Bounded TAR metadata inventory utility

The repository includes `eval.optc_tar_inventory` to inventory a locally available **uncompressed TAR** without extracting it or inspecting member payloads. It hashes the complete archive, reads TAR headers/member metadata, and reports file/directory/link types, declared sizes, path-traversal or absolute-link concerns, duplicate/case-colliding names, and member names that appear to be JSONL candidates.

Example for a locally acquired archive, **only after the Custom Dataset Terms and permitted use are reviewed**:

```bash
python -m eval.optc_tar_inventory /path/to/2021-09-16.tar \
  --max-archive-bytes 17179869184 \
  --max-members 50000 \
  --output artifacts/optc-tar-inventory.json
```

The default archive-size cap is 16 GiB (enough for the smallest 12.5 GB archive listed in the deposit, subject to its exact byte size); the default member cap is 50,000. If the cap is reached, the report is explicitly marked incomplete. Raise a limit only after confirming local disk, memory and time capacity. The tool supports uncompressed TAR only; compressed TAR/TGZ is rejected. A full-file SHA-256 pass reads the archive bytes, including payload regions, as opaque bytes. The separate inventory pass parses TAR headers and seeks over member payloads without interpreting them. The report records this distinction: archive bytes are hashed, while member payloads are not interpreted or parsed. It does not extract, execute, decompress, parse JSONL, map ground truth or validate labels. Candidate JSONL flags are based on member filename suffixes only.

This utility is **not** evidence that any OpTC data has been downloaded or admitted. No archive was acquired or tested by Chain2Wire in this project session. After legal approval and a bounded local acquisition, the metadata report can inform the next data-ingestion plan; the existing `eval.optc_profiler` remains a separate tool for an explicitly prepared JSONL/NDJSON subset.
