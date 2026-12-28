# decision-distill-data

Private distillation data for a TypeSafe/Jev-style decision model:
input = state + typed questions (`choice` / `noul` yes-no / `score`),
output = calibrated probabilities / score, not free text.

## Mix (mirrors AA Decision Index v2.1 weights)
- document decisions/extraction 30% — procedural invoices/contracts/tickets/emails/policies, known fields
- workplace judgement 15% — teacher-elicited probabilities, rubric-checked argmax
- tool calling 10% — procedural call/no-call rules
- omniscience/decline 15% — known facts vs fabricated entities (decline)
- HLE-style reasoning/decline 15% — generated math/logic/probability with known answers
- symmetry 15% — deterministic option-reorder / negation transforms of other cases, probs permuted/flipped exactly, linked by `symmetry_group`

## Schema
`data/train.jsonl`, `data/holdout.jsonl` (~15%): each case
`{id,state,questions:[{id,type,instructions,options|scale,target_probs|target_score,category,source,verified}],category,source,verified,symmetry_group}`

## Calibration
Verified crisp cases target 0.88–0.98 on the correct option (never pure
one-hot); ambiguous/decline cases are softer. Knowledge-unknown cases put
mass on the decline option.

## Teacher
TokenRouter free `deepseek/deepseek-v4.1-flash-1214-free`; key read at
runtime from SpaceDive config or `$TOKENROUTER_API_KEY`, never stored here.
Teacher only labels workplace probabilities; everything else is procedural
ground truth or deterministic transforms.

## Run
`python3 decision_distill.py --target 800 --seed 42` (fresh seed = fresh pool)

## Honest scale note
This pilot (hundreds of cases) trains/evaluates the interface and
calibration behaviour; it does NOT by itself reach top AA Decision Index
scores (~80). Plausibly approaching that needs: a strong pretrained base
(7B+ instruction model, or a dedicated classification head on a large
encoder/LLM), 100k–1M+ diverse verified cases across document/workplace/
tool/knowledge domains, real document corpora, symmetry augmentation of
every case, and probability calibration (temperature/isotonic) on holdout.
