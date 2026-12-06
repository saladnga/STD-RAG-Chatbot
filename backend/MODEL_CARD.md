# Model card: symptom → condition

The model behind the chat's risk card. When the chat model has heard enough, it calls the
`assess_risk` tool with 14 yes/no/unknown answers. This model turns those answers into a
likelihood for each of six outcomes.

**It is not a diagnosis.** It is trained on simulated people, built from published symptom rates.
The app always says that only a test can tell.

## What it predicts

| | |
|---|---|
| **Outcomes** | BV, Chlamydia, Gonorrhea, Herpes, UTI, Healthy |
| **Inputs** | 14 yes/no flags: 13 symptoms plus "no symptoms at all". "Unknown" counts as no. |
| **Model** | XGBoost (300 trees, depth 4) |
| **Trained with** | `cd backend/app && python -m triage.train` (about 5 seconds, same result every run) |
| **Not shown when** | The user reports no symptoms. The chat gives testing advice instead (see "The ceiling"). |

## Where the training data comes from

There is no real patient data. `triage/train.py` simulates people from a table of published
symptom rates. Every number in it is traced in
[docs/research/symptom-table-sources.md](../docs/research/symptom-table-sources.md):
40 sources, accessed 2026-12-06, with quotes and pages. A number is either cited there or marked
**ESTIMATE** with the reasoning.

**How one simulated person is drawn:**
1. **Pick the condition.** All six are equally likely. No source says how common each one is
   among people who use this chat.
2. **Pick their sex.** 55% female, an estimate. BV and UTI are female only.
   - Sex changes the symptoms a lot. For gonorrhea, men have no symptoms 6–10% of the time and
     women about 55%. Yellow-green discharge appears in 85% of men with symptoms but only 9% of
     women.
   - Sex is **not** a model input, because the chat doesn't ask for it. The model learns the
     realistic mix.
3. **Decide whether they have any symptoms**, using that condition's silent share.
4. **Draw each symptom** at its published rate.

**Main sources:**

| Condition | Share with no symptoms | Main sources |
|---|---|---|
| Chlamydia | women 75%, men 65% | Berntsson 2013, Schoeman 2012, Farley 2003, BASHH |
| Gonorrhea | women 55%, men 10% | Sherrard 1996, Martín-Sánchez 2020, Kelly 2026, BASHH 2025, CDC |
| Herpes | women 80%, men 85% | Fleming 1997, Langenberg 1999, Corey 1983, CDC 2021 |
| BV | 60% | Klebanoff 2004, Koumans 2007 (84% reported no symptoms) |
| UTI | 0% (cystitis is diagnosed by its symptoms) | Little 2006 Table 4, Bent 2002 (JAMA) |
| Healthy | — | see below |

**Healthy is a mix, on purpose.** A healthy person isn't someone who never has symptoms:
- 43% of women who see a GP for a suspected UTI but test negative still report pain when peeing (Little 2006).
- 43% of BV-negative women report discharge over 6 months (Klebanoff 2004).

So Healthy is 60% worried-well people with few symptoms, and 40% people **with** symptoms who
test negative (from STI clinics and from GP UTI tests). The 60/40 split is an estimate. Without
the second group, the model would learn that any burning or discharge means infection, which the
evidence contradicts.

## Results

**Test set:** 24,000 fresh simulated people.
**Eval cases:** the 20 conversations in `evals/cases/triage.jsonl`, scored here on their
*expected* symptoms. The chat eval scores the real extraction on top of this.

| | Accuracy | Log loss (lower is better) | Calibration error | Eval cases with symptoms |
|---|---|---|---|---|
| Old model (18 inputs, made-up data) | 0.353 | 2.151 | 0.252 | — |
| Naive Bayes | 0.445 | 1.351 | 0.080 | — |
| **XGBoost (shipped)** | **0.476** | **1.204** | **0.005** | **14 / 17** |
| Best possible (the table itself) | 0.478 | 1.199 | — | 15 / 17 |

- **The accuracy looks low, but it is the right number.** About half of simulated people have
  no symptoms. Some of those with symptoms test negative, as real ones do. "Best possible" uses
  the table's own probabilities, so no model can beat it. XGBoost is within 0.002 of it.
- **Calibration error 0.005.** When the model says 70%, it is right about 70% of the time on
  data like its training data.
- **Naive Bayes loses** because it assumes symptoms are independent. "No symptoms at all" and
  the sex mix both break that assumption.
- **The old model** was trained on made-up rates, and used age, partner count and condom use,
  which were random in training and always 0 in the chat. On realistic data it is badly
  calibrated: its percentages are off by 25 points on average (0.252).

## The ceiling: no symptoms tells you nothing

With symptoms, the best possible model is right **70%** of the time. Without any, it is right only
**27%** of the time:
- Most chlamydia, herpes and BV infections are silent.
- A silent infection gives exactly the same answers as being healthy.

So when `assess_risk` reports no symptoms, the chat **skips the model and shows no risk card**.
It says symptoms can't tell, and recommends a test (`ws.py`, `NO_SYMPTOMS_REPLY`). Three eval
cases are like this, including "my partner tested positive but I feel fine". The triage eval
scores them as "test advised" and leaves them out of the accuracy average.

## Where the evidence disagrees with the eval cases

The eval cases were written from textbook pictures before this research. For three cases with
symptoms, the evidence-based model disagrees. The cases are kept as written, not edited to
match the model:

| Case | Expected | Model | Why |
|---|---|---|---|
| tri-006: thick yellow discharge, burning, spotting | Gonorrhea | Chlamydia 93% | Spotting implies a woman, and only 9% of women with symptomatic gonorrhea report yellow-green discharge (Kelly 2026). The "classic" picture is male. |
| tri-018: yellow discharge, burning, peeing often | Gonorrhea | UTI 41%, Gonorrhea 36% | Peeing often is a strong UTI sign (72% vs 61%, Little 2006). Genuinely ambiguous. |
| tri-007: spotting, belly pain, thin discharge | Chlamydia | Gonorrhea 44%, Chlamydia 40% | A near tie. Both conditions fit. |

## Example outputs

| Reported | Model says |
|---|---|
| burning when peeing, alone | Healthy 38%, UTI 26%, Chlamydia 19% |
| burning + peeing often + urgency | UTI 96% |
| thin discharge + fishy smell | BV 92% |
| burning + thin discharge | Chlamydia 51%, Healthy 20%, Gonorrhea 15% |
| thick yellow-green discharge + burning | Gonorrhea 99% |
| one painful sore | Herpes 54%, Healthy 41% |
| itching, alone | Healthy 45%, BV 24% |
| nothing | not shown: testing advice instead |

## Limits

- **Many rates are estimates.** Studies tabulate only a few symptoms per condition. The research
  doc marks every estimated cell.
- **Symptoms are drawn independently** within each group of people. Real symptoms cluster
  (e.g. burning together with peeing often), and few sources give joint rates.
- **Six outcomes only.** Candida, trichomonas, syphilis, *M. genitalium* and others aren't
  predicted, so their symptoms land on the nearest class. A painless sore is classically
  syphilis. The chat's safety rules and documents cover these.
- **Self-report vs examination.** The best clues (pus-like cervical discharge, Amsel tests) need
  an exam. Self-reported discharge colour is weak. "Spotting" can be confused with blood in the
  urine, and a fishy smell with smelly urine.
- **Priors are equal.** Real prevalence among users is unknown. Percentages answer "which
  condition do these symptoms fit best", not "how likely is it in my population".
- **Upgrade path:** consented, de-identified symptom-and-test-result data from a student clinic
  would replace every estimate.
