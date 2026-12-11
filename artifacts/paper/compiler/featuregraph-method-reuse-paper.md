# Reusing Approved Analysis Methods in Model-Assisted Time-Series Research

Nazia Habib  
Working manuscript · 11 December 2026 · Draft 0.1

**Evidence status.** This draft develops the five-page Cohere continuation-grant proposal dated December 2026 into a research paper. The low-cycle pilot results below are reported in that proposal; their underlying receipts have not been independently audited for this draft. The three domain studies are planned evaluations, not completed experiments. Their methods are written prospectively. This manuscript is not ready for submission.

## Abstract

Model-assisted scientific analysis often requires a researcher to correct decisions about cohorts, denominators, signal quality, and aggregation. Saving an approved procedure could reduce the need to reconstruct those decisions on each new dataset, but retrieval also consumes tokens and can transfer assumptions that no longer apply. We introduce an evaluation of approved-method reuse in FeatureGraph, where a language model searches a method catalog and proposes an analysis for execution by deterministic tools. An initial paired Command A workspace trial applied a researcher-defined low-cycle procedure to CapnoBase recordings. Both arms returned the same verified 25 of 38 recordings; access to the saved method reduced reported input-plus-output tokens from 4,048 to 2,756 and eliminated one correction. Three earlier command-line pairs on the same question reported an aggregate reduction of 46.3%. These observations motivate a broader evaluation across respiration and ECG, wearable heart-rate protocols, and simulated industrial pressure excursions. The proposed design uses 18 paired trials with frozen data, methods, model versions, and independent checks. It measures verified completion, correction burden, and total model tokens, while accounting separately for method creation and verification. The central question is whether explicit, reusable analysis decisions reduce repeated model work without compromising the validity of the resulting measurements.

## 1. Introduction

A time-series question can be easy to state and difficult to specify. A recording with fewer detected breaths may contain slower breathing, less usable signal, or more missed detections. A group heart-rate estimate can change when participants contribute different amounts of data. Two pressure traces can have identical excursion counts while spending very different amounts of time above a threshold. Each analysis depends on decisions that must remain visible when the question is repeated.

An approved procedure records those decisions. It can specify the eligible cohort, measurement definitions, boundary conventions, aggregation unit, and checks required before reporting a result. When new data arrive, a model can retrieve the procedure, determine whether it applies, bind it to the new records, and propose a query. A deterministic executor can then calculate the measurements and preserve their provenance.

The value of this arrangement is an empirical question. Retrieving a method adds context. Checking applicability takes work. A procedure may be irrelevant, incomplete, or unsafe to transfer without revision. Savings arise only if those costs are outweighed by reduced planning, correction, or reporting effort, and only if the resulting analysis remains correct.

This paper develops a study of that tradeoff in FeatureGraph using Cohere Command A. We begin with a small pilot involving a respiratory cohort rule and specify three evaluations that require increasingly detailed decisions about time, quality, and aggregation. Each study produces a researcher-facing report whose numerical claims and source tables can be checked independently. The evaluation follows the complete analysis attempt, including failed proposals and human corrections.

The intended contributions are an explicit protocol for measuring approved-method reuse, three auditable time-series workflows, and an accounting of where reuse saves or adds model work. The current manuscript establishes the pilot and evaluation design. Cross-study effectiveness remains to be measured.

## 2. Analysis workflow and reusable methods

FeatureGraph exposes a catalog of measurements, a search interface for prior methods, and an executor for approved queries. Command A selects or revises a plan. A researcher can inspect the plan, the records it refers to, and the resulting measurements. Deterministic execution itself need not invoke a model, although planning, execution support, and report writing may do so.

For this evaluation, each saved method should include its scientific purpose, required inputs, applicability conditions, parameter definitions, cohort and exclusion rules, temporal conventions, aggregation unit, and verification requirements. The frozen record should also identify its author, version, development data, and approval history. This is a proposed evaluation contract; the final paper must document which fields the implemented system actually enforces.

A reuse attempt succeeds when the retrieved procedure applies to the new request and the resulting outputs pass the independent checks. A changed request may require a parameter update, a new phase mapping, or a request for clarification. Preserving an inappropriate setting is a failure even if execution completes. Asking for a necessary clarification is recorded as an intervention and judged against the request’s prespecified acceptance criteria.

## 3. Pilot: transferring a low-cycle cohort procedure

The proposal reports two fresh Command A workspace sessions answering which CapnoBase recordings belonged in the lab’s “low-cycle group.” Both searched for the same phrase. In the saved-method arm, search returned a BIDMC procedure. The model cited that procedure, selected detector-confident CapnoBase recordings, and requested recomputation of the mean on the selected cohort. The comparison arm initially proposed a fixed cutoff of 16 cycles and required correction.

| Measure | Without relevant saved method | With relevant saved method |
| --- | ---: | ---: |
| Verified recordings returned | 25 of 38 | 25 of 38 |
| Model calls | 3 | 2 |
| Revisions | 1 | 0 |
| Input plus output tokens | 4,048 | 2,756 |

The reported reduction was 1,292 tokens, or 31.9%. The ledger locates the difference: method search cost 1,042 tokens in both arms; proposing from the search result cost 1,453 without the method and 1,714 with it; correction cost a further 1,553 in the comparison arm. The larger retrieved context therefore added 261 tokens at proposal time, while avoiding a correction saved 1,553 tokens. Execution and verification used PostgreSQL and deterministic code and incurred no model tokens in this ledger.

Three earlier command-line pairs on the same question reportedly saved 7,134 tokens in aggregate, a 46.3% reduction. These repeats concern one researcher-defined procedure. They do not establish a general benefit across studies, and the workspace and command-line results should remain separate because their interaction settings differ.

The proposal identifies model `command-a-03-2025`, method `respiratory-low-cycle-cohort.v1`, workspace snapshot `6e39b7aff1ca`, and report `command-a-low-cycle-20261210T190808Z.jsonl`. Before submission, the underlying prompts, method definition, usage receipts, correction text, and verification output must be archived and checked against these totals. The complete rule must be reproduced from that artifact rather than inferred from the phrase “low-cycle.”

## 4. Three-study evaluation

### 4.1 Breathing variability and ECG timing

This study asks why complete-breath counts differ across BIDMC recordings and whether within-recording heartbeat intervals vary with respiratory phase. The proposal describes 53 eight-minute recordings with synchronized impedance respiration and ECG and annotations from two readers. An existing analysis reported 37 detector-confident recordings and 5,377 complete cycles, including 195 cycles in recording 32 and 105 in recording 33. These are starting checks, not new findings from the proposed study.

The workflow will first produce one row per recording containing usable duration, detector confidence, complete-cycle count, and exclusion reason. Counts will be normalized by usable minutes and inspected in 60-second windows. A frozen boundary convention will determine how breaths crossing window edges contribute. Linked waveform views will expose detected boundaries and both readers’ annotations.

Detection checks will use a prespecified one-to-one matching rule and timing tolerance. Matched, missed, and extra detections will be reported separately against each reader, alongside reader-to-reader agreement. ECG analysis will identify R peaks, flag unreliable intervals, and assign each retained R–R interval the respiratory phase at its midpoint. Within-recording fits will include sine and cosine phase terms; sensitivity analyses will vary declared timing and quality decisions.

The reuse evaluation will freeze these procedures on development recordings and apply them to held-out recordings, followed by a changed-tolerance request. A separate CapnoBase replay will evaluate transfer of the respiratory count procedure only. It will not be treated as evidence that the ECG analysis transfers.

Independent checks will compare cohort membership, event matches, beat-to-phase assignments, and every chart’s source table. Physiological conclusions will be deferred until the real-data analysis and quality checks are complete.

### 4.2 Heart-rate response across wearable protocols

This study asks how observed heart rate changes from each participant’s baseline during structured cycling and how far it returns during recovery. It also asks whether unequal observation time or changing participant composition alters the group estimate. The proposal specifies the PhysioNet Wearable Device Dataset, version 1.0.1, and notes that the original aerobic baseline includes unloaded pedaling.

The analysis will join participant, session, protocol version, and stage timestamps to heart-rate samples. Baseline, exercise, and recovery stages will be defined for each protocol version before evaluation. Eligibility will depend on a frozen coverage rule. Each eligible session will yield exercise-minus-baseline and recovery-minus-baseline mean heart-rate differences.

Repeated eligible sessions will be combined within participant before calculating an equally weighted participant-level group estimate. The report will include individual changes, a participant-level bootstrap interval, exclusions caused by paired coverage, and sensitivity to sample weighting. Stage timelines and coverage maps will let a researcher inspect the data behind each comparison.

The held-out requests will test reuse on new participants and recovery under a protocol version with different timing. The model must use the documented phase mapping or request the missing mapping. An independent pandas calculation will verify eligible pairs, phase means, within-participant aggregation, and group weights.

### 4.3 Reactor-pressure excursions

This study asks which simulated Tennessee Eastman Process fault conditions produce the greatest high-pressure burden and whether that burden reflects frequent brief excursions or sustained episodes. Run identifiers and fault labels will remain distinct throughout aggregation.

A threshold will be chosen using development fault-free runs. The method will freeze the observation window, units, threshold comparison, permitted gap, minimum duration, and edge conventions. Within each run, above-threshold samples will be grouped into events, with only permitted gaps bridged. Event records will distinguish true time above threshold from bridged time and flag events touching a window edge.

Each run will contribute qualifying episodes per observed hour and the fraction of usable time above threshold. Zero-event runs will remain in the denominator. Conditions will be ranked using a prespecified measure with explicit treatment of ties. The report will include linked pressure traces and event views so boundary decisions can be inspected.

Held-out requests will first reuse the frozen method and then change one setting, such as disallowing gap bridging. The checks will establish which events split, which ranks change, and whether all unaffected settings remain fixed. An independent raw-sample scan will verify event boundaries, censoring, durations, and ranks. The proposal’s current synthetic demonstrations are development fixtures; results on published simulator runs remain pending.

## 5. Paired evaluation and accounting

The initial design contains two held-out requests per study and three paired repeats per request: 18 pairs in total. Each arm will begin in a fresh session. Data snapshots, model and executor versions, prompts, tool limits, available catalogs, distractor methods, feedback rules, and independent checks will be frozen before evaluation. The intended treatment is access to the relevant saved procedure. Arm order will alternate.

Human feedback requires an explicit protocol because it can affect both correctness and token cost. The final implementation should specify when feedback is allowed, what evidence triggers it, how its content is standardized, and when an attempt ends. All interventions and retries will remain in the record.

For pair i, let T_without,i and T_with,i be total provider-reported input-plus-output tokens across the complete attempts. The paired saving is S_i = T_without,i − T_with,i. Positive values indicate fewer tokens with reuse. Percentage savings will state their denominator; aggregate savings will use the summed comparison-arm tokens rather than an unweighted average of percentages.

Every call will be assigned to cohort selection, method search, planning, correction, execution support, or reporting. Input and output tokens will also be retained separately. Missing usage will be marked unknown. Elapsed time and executor time will be reported independently of tokens.

Correctness will be assessed before efficiency is interpreted. We will report verified completions in each arm, pairs in which both arms complete, failures and their causes, and total tokens across all attempts. Token savings among jointly verified pairs will be shown with their denominator; they will not replace the full-attempt accounting. Acceptance will cover source tables, numerical claims, cohort and event identity, and the scientific conventions specified for each task.

One-time method creation and verification will be accounted for separately. If average verified reuse savings are positive, a break-even calculation will divide the method’s creation-and-verification token cost by the average token saving per reuse and round up to a whole reuse. Human effort and compute costs will be reported separately rather than converted into model tokens. Model-derived methods, if introduced later, will have distinct provenance and evaluation records.

The 18 pairs are a small, structured evaluation. Repeats within a request are not independent scientific problems. Results will therefore be displayed by request and study, with individual paired outcomes visible. Broad claims about other domains or models will require additional evidence.

## 6. Results status and planned presentation

The only completed comparative evidence included here is the proposal-reported low-cycle pilot. No three-study completion rates, token savings, physiological effects, wearable group differences, or fault rankings are available in this draft.

The completed paper should present: (1) a workflow figure tracing a request through method retrieval, approval, execution, and verification; (2) one auditable analysis figure per study; (3) paired correctness, intervention, and token results for every held-out request; and (4) a cost breakdown showing retrieval overhead, avoided corrections, unsuccessful attempts, and one-time method preparation. The source tables and transcripts should accompany the figures.

## 7. Discussion

The pilot illustrates a specific possible mechanism: a saved procedure supplied a decision that otherwise had to be corrected. Its benefit was visible in the correction ledger. The three-study evaluation will test whether that mechanism persists when a complete report requires multiple decisions, some of which have no suitable saved method.

The central risk is inappropriate transfer. A cohort rule must recompute quantities on the correct population. A wearable procedure must respect protocol-specific phases. An excursion method must preserve the meaning of time above threshold when gaps are bridged. Deterministic execution makes a plan repeatable, but it does not establish that the plan is scientifically appropriate. Independent checks and visible applicability decisions are therefore essential to the evaluation.

The planned design has several limits. It examines one model family, a small number of requests, and researcher-authored methods selected for these domains. Development choices may favor reuse. Independent implementations may share assumptions unless their specifications and checks are reviewed. The cost of creating and maintaining approved methods may outweigh savings when reuse is infrequent. Finally, fewer model tokens do not necessarily imply shorter elapsed time, lower total cost, or less researcher effort; those outcomes must be measured separately.

The resulting paper should identify the conditions under which reuse helps: which decisions recur, which assumptions transfer, how much verification remains necessary, and where retrieval adds work. Claims of general efficiency should wait for the completed paired evidence.

## 8. Reproducibility and remaining work

Before running the held-out evaluation, freeze the dataset versions and splits, task requests, method records, feedback policy, model settings, call limits, numerical tolerances, failure rules, and usage collection. Archive independent reference implementations and task-specific checks. Keep test records out of method development and document any later changes.

Before submission, audit the pilot receipts; complete the three workflows and 18 paired trials; replace the results-status section with measured outcomes; verify all figures against their source tables; and add a researched related-work section and complete dataset/software references. In particular, the paper needs a careful account of its relationship to scientific workflow reuse, case-based planning, tool-using language models, and execution provenance. No novelty claim is made here pending that review.

## Source record

This draft is based on [FeatureGraph-Cohere-Grant-Proposal.pdf](https://chatgpt.com/library?file_id=libfile_ba7d93697f3c81918d13990f83b2afe5&account_id=personal), December 2026, five pages. Page 1 supplies the pilot and framing; pages 2–4 describe the proposed studies; page 5 supplies the paired design and accounting. Dataset citations named in the proposal—PhysioNet BIDMC, the PhysioNet Wearable Device Dataset v1.0.1, and Rieth et al.’s Tennessee Eastman Process data in Harvard Dataverse—require bibliographic verification before submission.
