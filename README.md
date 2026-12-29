---
license: mit
task_categories:
  - text-classification
language:
  - en
tags:
  - decision-model
  - distillation
  - calibration
  - synthetic
size_categories:
  - 10K<n<100K
configs:
  - config_name: default
    data_files:
      - split: train
        path: data/train.jsonl
      - split: validation
        path: data/holdout.jsonl
---

# decision-distill-data

Distillation data for a TypeSafe/Jev-style decision model:
input = state + typed questions (`choice` / `noul` yes-no / `score`),
output = calibrated probabilities / score, not free text.

**10,454 cases** (9,448 train / 1,006 holdout), **22,306 typed questions**
(11,732 choice / 7,641 noul / 2,933 score), 100% verified labels,
239 templates, split by symmetry group so variants never leak across splits.

## Mix (mirrors AA Decision Index v2.1 weights)
- document decisions/extraction 30% (3,150) — 14 kinds: invoices, receipts, resumes,
  research abstracts, contracts, tickets, emails, policies, logs, tables,
  meeting notes, shipping, bank statements, product specs; known fields
- workplace judgement 15% (1,575) — 40 rubric archetypes across ethics/safety/hiring/
  customer/data/finance/security/etc; subset teacher-calibrated, rubric-checked
- tool calling 10% (1,050) — 44 scenarios, 24 tools, call / no-call / clarify-user
- omniscience/decline 15% (1,575) — capitals/elements/science facts vs fabricated
  entities and unknowable questions (decline)
- HLE-style reasoning/decline 15% (1,575) — arithmetic, algebra, percent, probability,
  sequences, syllogisms, ordering, code tracing, geometry, units,
  combinatorics, averages, speed, boolean, ratios; known answers
- symmetry 15% (1,529) — deterministic option-reorder / negation / reword transforms,
  probs permuted/flipped exactly, linked by `symmetry_group`

## Schema
`data/train.jsonl`, `data/holdout.jsonl` (~10%): each case
`{id,state,questions:[{id,type,instructions,options|scale,target_probs|target_score,category,source,verified}],category,source,verified,symmetry_group,meta}`

## Calibration
Verified crisp cases target ~0.85–0.97 on the correct option (never pure
one-hot); judgement/ambiguous/decline cases are softer (0.55–0.9).
Knowledge-unknown cases put mass on the decline option.
See `data/stats.json` for the max-probability histogram.

## Teacher
TokenRouter free `deepseek/deepseek-v4.1-flash-1214-free`; key read at
runtime from SpaceDive config or `$TOKENROUTER_API_KEY`, never stored here.
Teacher only calibrates probabilities for a workplace subset (300 cases,
rubric argmax must match, else procedural probs are kept); everything else
is procedural ground truth or deterministic transforms. 429s fall back to procedural.

## Run
`python3 decision_distill.py --target 10500` (fresh seed = fresh pool;
`--no-teacher` for procedural-only)

## Limitations
Synthetic, template-generated data (239 templates; largest template 4.6% of
cases). It trains/evaluates the interface and calibration behaviour; it does
NOT by itself reach top AA Decision Index scores (~80). Plausibly approaching
that needs: a strong pretrained base (7B+ instruction model, or a dedicated
classification head on a large encoder/LLM), 100k–1M+ diverse verified cases,
real document corpora, symmetry augmentation of every case, and probability
calibration (temperature/isotonic) on holdout. All entities/numbers are
synthetic; no real personal data.

## License
MIT — see `LICENSE`.
