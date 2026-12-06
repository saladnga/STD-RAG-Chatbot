# Symptom table for the triage classifier: published evidence

**What this is:** the published evidence behind every number in the synthetic training-data table for the Troy HealthLink symptom-to-condition classifier.
**Outcomes:** Chlamydia (CT), Gonorrhea (GC), Genital herpes (HSV), Bacterial vaginosis (BV), Uncomplicated cystitis (UTI), Healthy.
**Inputs:** is_asymptomatic, dysuria, discharge_thin, discharge_thick, discharge_yellow_green, spotting, itching, abdominal_pain, ulcers_painful, ulcer_painless, odor_fishy, urinary_frequency, urinary_urgency, fever.
**Research date / sources accessed:** 2026-12-06.
**Spot-checked against the full sources (2026-12-06):** Koumans2007 (84% of women with BV reported no symptoms), Sherrard1996 (10.2% asymptomatic; discharge 81.9%, dysuria 52.8%), and Little2006 Table 4 (dysuria 179/254 vs 66/154, daytime frequency 185/254 vs 94/154, urgency 158/254 vs 77/154). All matched.

How to read the labels:

- **[Key]**: a number taken from, or directly computed from, a cited source. Section 5 lists the keys.
- **ESTIMATE**: no source gives this number. It is a judgement, and the reasoning is in the cell or the notes.
- **Quoted:** verbatim text from the source.
- **Inference:** my own derivation from quoted numbers.
- **Recommendation:** what I suggest the generator should use.

---

## 1. Summary: the proposed table

### 1.1 Two quantities the generator needs (and a trap)

1. **P(asymptomatic | infected)**. This depends heavily on **setting**:
   - In community or screening samples, most CT and GC infections are silent.
   - In people who come to a sexual health clinic, far fewer are.
   - A chatbot that people open because they are worried sits between these two. Its users are self-selected towards having symptoms, but many come only "because my partner tested positive".
2. **P(symptom | condition, symptomatic)**. Most papers report **P(symptom | infected)** over everyone infected, both symptomatic and not. To get the "given symptomatic" figure, I divided by (1 − asymptomatic share) **from the same study**. Each cell says when I did this.

**The trap:** symptom frequencies in "test-negative" people depend almost entirely on who was tested.
- Among women who **present with suspected UTI**, about 43% of those *without* UTI still report moderately-severe dysuria [Little2006].
- In the general community the figure is a few percent.

So the Healthy row below has two versions, community and symptomatic presenter. Section 3 explains how to mix them.

### 1.2 P(asymptomatic | infected)

| Condition | Women | Men | Recommended blended value | Evidence range and setting |
|---|---|---|---|---|
| Chlamydia | **0.75** | **0.65** | **0.70** | Women, UK sexual health clinic: 47% had none of the listed STI-type symptoms [Schoeman2012].<br>Women, Swedish clinic, contacts of cases: 50% [Berntsson2013].<br>US community, ages 18–29, both sexes: 77% never symptomatic [Farley2003].<br>Rural Uganda model: 94% (women) and 89% (men) never symptomatic [Korenromp2002].<br>Five-country cohort: 31.2–100% across countries [Detels2011].<br>Men, clinic: about 50% have urethral symptoms [BASHH-CT2026d]. |
| Gonorrhea | **0.55** | **0.10** | **0.30** (only if sex cannot be modelled; see 1.5) | Men, Melbourne clinic: 6.0% [MartinSanchez2020].<br>Men, London clinic: 10.2% [Sherrard1996].<br>Men, clinic: "over 90%" have discharge and/or dysuria [BASHH-GC2025].<br>Women: discharge in "about 50%" [BASHH-GC2025]; "Most women … do not have any symptoms" [CDC-GCfs].<br>US community, both sexes: 45% never symptomatic [Farley2003].<br>Uganda model: 86% (women) and 55% (men) [Korenromp2002].<br>Five-country cohort: 66.7–100% [Detels2011]. |
| Genital herpes | 0.80 | 0.85 | **0.80** (prevalent infection) | HSV-2 seropositive people who report a history of genital herpes: fewer than 10% [Fleming1997]; 10–25% [Beauman2005].<br>New HSV-2 infections: 63% have no symptoms; women are more often symptomatic [Langenberg1999]. |
| BV | **0.60** | n/a | 0.60 (female only) | National US sample (NHANES): 84% asymptomatic [Koumans2007].<br>US health-department clinic: 42% reported none of odour, discharge or wetness in the past 6 months [Klebanoff2004].<br>UK patient information (NHS): about half. |
| UTI (cystitis) | **0** by definition | (see note) | 0 | Asymptomatic bacteriuria is a different, non-treated entity. Uncomplicated cystitis is a symptomatic diagnosis [Bent2002, UKHSA2024]. |
| Healthy | see §1.4 | see §1.4 | see §1.4 | Depends on the population (§3) |

### 1.3 P(symptom | condition, symptomatic)

Women and men are shown separately where the evidence differs. The "Blend" column is what I'd use if the model has no sex input.

#### Chlamydia (symptomatic)

| Symptom | Women | Men | Blend | Basis |
|---|---|---|---|---|
| dysuria | **0.42** [Berntsson2013, derived] | 0.65 ESTIMATE | 0.50 | Women: 11/52 had dysuria and 26/52 had any symptom, so 11/26 = 0.42.<br>Men: BASHH lists dysuria and urethral discomfort as the main symptoms. Ong2017 found severe dysuria in 0% of chlamydial urethritis, so the dysuria is mostly mild. |
| discharge_thin | 0.50 ESTIMATE | 0.55 ESTIMATE | 0.50 | Any discharge in women: 22/26 = 0.85 [Berntsson2013, derived].<br>Men: urethral discharge on exam in 69% [Ong2017].<br>No source splits discharge by consistency. Chlamydia discharge is usually described as cloudy or mucoid, not purulent [BASHH-CT2026d: "A cloudy urethral discharge"]. |
| discharge_thick | 0.30 ESTIMATE | 0.20 ESTIMATE | 0.25 | Mucopurulent cervical discharge on exam: 30.2% of CT+ women vs 10.9% of CT− [Berntsson2013]. This is clinician-observed, not self-reported. |
| discharge_yellow_green | 0.25 ESTIMATE | 0.15 ESTIMATE | 0.20 | On exam, yellow or whitish-yellow discharge: 66.7% (CT+) vs 43.9% (CT−) [Nayher1991]. This is a clinician sign; self-reported colour is likely lower (compare GC women, 8.7%) [Kelly2026]. |
| spotting | 0.30 ESTIMATE | n/a (0) | 0.20 | Women: listed as a symptom [BASHH-CT2015].<br>Postcoital bleeding was independently associated with CT (AOR 2.7), but present "in only a minority" of infected women [Chen2005]. |
| itching | 0.15 ESTIMATE | 0.30 ESTIMATE | 0.20 | Men: "urethral irritation" is listed [BASHH-CT2026d].<br>Women: no specific figure. Itching is more typical of candida and trichomonas than of CT. |
| abdominal_pain | 0.30 ESTIMATE | 0.05 ESTIMATE | 0.20 | Women: lower abdominal pain is listed [BASHH-CT2015], but did not discriminate CT+ from CT− (P = 0.2) [Chen2005]. |
| ulcers_painful | 0.01 | 0.01 | 0.01 | Not a CT feature. LGV is out of scope. |
| ulcer_painless | 0.01 | 0.01 | 0.01 | Same as above. |
| odor_fishy | 0.10 ESTIMATE | 0.01 | 0.07 | Co-existing BV is common in clinic women; BV co-infection was 14.9% in GC cases [Kelly2026]. |
| urinary_frequency | 0.15 ESTIMATE | 0.10 ESTIMATE | 0.12 | The RCGP/TARGET guide lists "frequency/dysuria with negative MSU" as a CT sign in women. |
| urinary_urgency | 0.10 ESTIMATE | 0.10 ESTIMATE | 0.10 | Same as above. |
| fever | 0.03 ESTIMATE | 0.02 ESTIMATE | 0.03 | Fever belongs to complicated disease (PID or epididymitis), not uncomplicated infection. |

#### Gonorrhea (symptomatic)

| Symptom | Women | Men | Blend* | Basis |
|---|---|---|---|---|
| dysuria | 0.30 ESTIMATE | **0.59** [Sherrard1996, derived] | 0.50 | Men: dysuria in 52.8% of all urethral infections; 89.8% were symptomatic; 52.8/89.8 = 0.59.<br>Women: "Urethral infection may present with dysuria without urinary frequency" [BASHH-GC2025]. |
| discharge_thin | 0.45 ESTIMATE | **0.15** [MartinSanchez2020, derived] | 0.25 | Men: "atypical symptoms" (dysuria, discomfort or non-purulent discharge) in 16 of 109 symptomatic men = 0.15.<br>Women: any discharge 59.5% [Kelly2026], almost all of it not purulent. |
| discharge_thick | 0.15 ESTIMATE | **0.85** [MartinSanchez2020, derived] | 0.60 | Men: purulent discharge in 93 of 109 symptomatic men = 0.85. Any discharge: 81.9/89.8 = 0.91 [Sherrard1996]. |
| discharge_yellow_green | **0.09** [Kelly2026] | **0.85** [MartinSanchez2020] | 0.60 | The Melbourne studies define "typical" discharge as "yellow, green or pus-like". Women: 8.7% of symptomatic. Men: 85% of symptomatic. |
| spotting | 0.10 ESTIMATE | n/a | 0.05 | "Gonorrhoea rarely causes intermenstrual bleeding and menorrhagia" [BASHH-GC2025]. |
| itching | 0.15 ESTIMATE | 0.20 ESTIMATE | 0.20 | No source gives a figure. |
| abdominal_pain | **0.45** [BASHH-GC2025, derived] | 0.02 ESTIMATE | 0.15 | Women: lower abdominal pain in "about a quarter" of all endocervical infections. If about 55% are asymptomatic, that is about 0.25/0.45 ≈ 0.5 of symptomatic women; I used 0.45. |
| ulcers_painful / ulcer_painless | 0.01 / 0.01 | 0.01 / 0.01 | 0.01 | Not a GC feature. |
| odor_fishy | 0.12 ESTIMATE | 0.01 | 0.05 | BV co-infection in 14.9% of women with GC [Kelly2026]. |
| urinary_frequency | 0.10 ESTIMATE | 0.10 ESTIMATE | 0.10 | BASHH says dysuria *without* frequency. |
| urinary_urgency | 0.10 ESTIMATE | 0.10 ESTIMATE | 0.10 | |
| fever | 0.03 ESTIMATE | 0.02 ESTIMATE | 0.02 | Fever belongs to PID or disseminated infection (DGI). |

\*The GC blend leans towards men. This is because symptomatic GC is mostly a male presentation: ~0.9 symptomatic in men vs ~0.45 in women.

#### Genital herpes (symptomatic, first episodes and recurrences mixed)

| Symptom | Women | Men | Blend | Basis |
|---|---|---|---|---|
| ulcers_painful | 0.85 ESTIMATE | 0.85 ESTIMATE | **0.85** | "local pain and itching (98%)" in primary first episodes [Corey1983].<br>"The blisters break and leave painful sores" [CDC-HSVfs].<br>Lowered for atypical and recurrent lesions. |
| ulcer_painless | 0.10 ESTIMATE | 0.10 ESTIMATE | 0.10 | "painful, and vesicular or ulcerative lesions … are absent in many infected persons" [CDC-HSV].<br>Mild lesions are "mistaken for … a pimple or ingrown hair" [CDC-HSVfs]. |
| itching | 0.65 ESTIMATE | 0.55 ESTIMATE | 0.60 | Corey's 98% combines pain *and* itching, so itching alone must be lower. |
| dysuria | 0.55 ESTIMATE | 0.35 ESTIMATE | **0.45** | Dysuria in 63% of primary first episodes, lower in recurrences; "more severe in women" [Corey1983].<br>Men with HSV urethritis were more likely than men with CT urethritis to have severe dysuria (20% vs 0%) [Ong2017]. |
| fever | 0.30 ESTIMATE | 0.15 ESTIMATE | **0.25** | Systemic symptoms in 67% of primary first episodes; "Systemic symptoms were uncommon" in recurrences [Corey1983].<br>"women have more severe disease, constitutional symptoms" [Beauman2005]. |
| discharge_thin | 0.25 ESTIMATE | 0.30 ESTIMATE | 0.25 | Urethral discharge in 32% of men with HSV urethritis [Ong2017]. HSV was isolated from the cervix in 88% of women with primary infection [Corey1983], which implies cervicitis. |
| discharge_thick / yellow_green | 0.05 / 0.05 | 0.05 / 0.05 | 0.05 | ESTIMATE |
| spotting | 0.05 ESTIMATE | n/a | 0.03 | |
| abdominal_pain | 0.10 ESTIMATE | 0.05 ESTIMATE | 0.08 | |
| odor_fishy | 0.03 | 0.01 | 0.02 | ESTIMATE |
| urinary_frequency / urgency | 0.10 / 0.10 | 0.05 / 0.05 | 0.08 | ESTIMATE; urinary retention can occur [Beauman2005]. |

#### Bacterial vaginosis (symptomatic; women only)

Unless marked otherwise, these values come from Klebanoff2004 (6-month recall), dividing by the 58% who reported odour, discharge or wetness. That makes them upper bounds where the symptom could occur on its own.

| Symptom | Value | Basis |
|---|---|---|
| discharge_thin | **0.65** | Any discharge 42%/0.58 = 0.72; nearly all of it thin. CDC Amsel criterion: "Homogeneous, thin discharge (milklike consistency)". The CDC fact sheet says "thin white or gray". |
| discharge_thick | 0.05 ESTIMATE | |
| discharge_yellow_green | 0.05 ESTIMATE | |
| odor_fishy | **0.45** | Any vaginal odour 25%/0.58 = 0.43. CDC: "A strong fish-like odor, especially after sex". Klebanoff asked about odour in general, not fishy odour specifically. |
| itching | **0.20** | 12%/0.58 = 0.21. NHS: BV "does not usually cause any soreness or itching". |
| dysuria | **0.07** | 4%/0.58 = 0.07 |
| spotting | 0.05 ESTIMATE | |
| abdominal_pain | 0.05 ESTIMATE | |
| ulcers_painful / ulcer_painless | 0.01 / 0.01 | |
| urinary_frequency / urgency | 0.05 / 0.05 ESTIMATE | |
| fever | 0.01 ESTIMATE | |

#### UTI, uncomplicated cystitis (women)

Sources: Little2006 is UK general practice, women with suspected UTI, culture-confirmed, symptoms rated "moderately severe". Bent2002 is a meta-analysis.

| Symptom | P(symptom given UTI) | P(symptom given suspected-UTI but culture-negative) | Basis |
|---|---|---|---|
| dysuria | **0.70** (Bent-derived: 0.75) | 0.43 (Bent-derived: 0.50) | Little2006 Table 4: 179/254 vs 66/154.<br>Bent2002: LR+ 1.5 and LR− 0.5 solve to sensitivity 0.75 and specificity 0.50. |
| urinary_frequency | **0.72** | 0.61 | Little2006 Table 4, row "moderately-severe daytime [frequency]": 185/254 vs 94/154. Bent2002: LR+ 1.8. |
| urinary_urgency | **0.62** | 0.50 | Little2006: 158/254 vs 77/154. Medina2011: pooled LR+ 1.18. |
| abdominal_pain (suprapubic) | 0.40 ESTIMATE | ≈0.45 ESTIMATE | Medina2011: suprapubic pain pooled LR+ 0.81, so it is slightly *more* common without UTI. Little2006: "not significant". |
| discharge (any type) | 0.08 ESTIMATE | ≈0.25 ESTIMATE | Bent2002: history of vaginal discharge LR 0.3. Medina2011: LR+ 0.63. UKHSA2024: "vaginal discharge: 80% do not have UTI". |
| itching | 0.05 ESTIMATE | ≈0.20 ESTIMATE | Bent2002: vaginal irritation LR 0.2 |
| fever | 0.05 ESTIMATE | 0.07 | Fever, or temperature ≥ 37.9 °C, points to pyelonephritis or sepsis rather than cystitis [UKHSA2024]. Medina2011: fever LR+ 0.69. |
| spotting | 0.05 ESTIMATE | | Moderately-severe haematuria (patient-reported) in 23% vs 12% [Little2006 Table 4]. **Users may report blood in urine as "spotting"**; see §4. |
| odor_fishy | 0.05 ESTIMATE | | "Urine has offensive smell on examination" (a clinician finding, not self-report) in 24% vs 10% [Little2006 Table 4]. This is a *urine* smell, not a vaginal fishy odour; see §4. |
| ulcers | 0.01 | | |

Men: uncomplicated cystitis is essentially a female diagnosis (all of these sources study women). **Recommendation:** generate UTI only for women, or give it a very low prior for men.

### 1.4 Healthy (no infection): background rates

These are unconditional P(symptom | Healthy). Use them directly; do not apply an asymptomatic share on top.

| Symptom | Community, women | Community, men | Symptomatic test-negative, women (clinic or GP) | Symptomatic test-negative, men (clinic) | Basis |
|---|---|---|---|---|---|
| is_asymptomatic | 0.85 ESTIMATE | 0.92 ESTIMATE | 0.0–0.59 | ≈0.5 | Swedish clinic contacts, CT−: 58.7% had no symptoms [Berntsson2013].<br>UK clinic women, CT−: 41% had STI-type symptoms [Schoeman2012].<br>German clinic women, CT−: 53.7% reported dysuria, discharge or burning/itching [Nayher1991]. |
| dysuria | 0.03 ESTIMATE | 0.02 ESTIMATE | 0.11 (STI clinic), 0.43 (suspected UTI) | 0.4 (discharge and/or dysuria) | BV-negative clinic women: 6% in the past 6 months [Klebanoff2004].<br>CT− contacts: 10.9% [Berntsson2013].<br>Culture-negative suspected UTI: 43% [Little2006].<br>Men: 31/75 test-negative men presented with discharge and/or dysuria [AlMuharrmi2022]; very small study. |
| discharge_thin | 0.10 ESTIMATE | 0.01 ESTIMATE | 0.33 | 43% of BV− women reported discharge in the past 6 months [Klebanoff2004]. That covers physiological discharge, and current-week prevalence will be lower.<br>CT− contacts: 32.6% [Berntsson2013]. |
| discharge_thick | 0.02 ESTIMATE | 0.005 ESTIMATE | 0.10 | Mucopurulent cervical discharge on exam in 10.9% of CT− [Berntsson2013]. |
| discharge_yellow_green | 0.02 ESTIMATE | 0.005 ESTIMATE | 0.10 ESTIMATE | Yellow discharge on exam in 43.9% of CT− [Nayher1991]. This is a clinician sign, so it overstates self-report. |
| spotting | 0.04 | n/a | 0.10 | Point prevalence of postcoital bleeding in the community: 0.7–9% [Shapley2006].<br>Intermenstrual bleeding: 2-year cumulative incidence 24% in women aged 40–54 [Shapley2013]. That age group is not students.<br>"Abnormal vaginal bleeding" was the main complaint in 9.6% of test-negative women [AlMuharrmi2022]. |
| itching | 0.05 ESTIMATE | 0.02 ESTIMATE | 0.15 | 15% of BV− women in the past 6 months [Klebanoff2004]. Candida is the main cause in real life, and the model has no candida class; see §4. |
| abdominal_pain | 0.05 ESTIMATE | 0.02 ESTIMATE | 0.13 | Lower abdominal pain was the main complaint in 12.6% of test-negative women [AlMuharrmi2022]. |
| ulcers_painful | 0.01 ESTIMATE | 0.01 ESTIMATE | 0.03 ESTIMATE | Ingrown hairs, folliculitis and trauma. The HSV fact sheet notes HSV is mistaken for these. |
| ulcer_painless | 0.005 ESTIMATE | 0.005 ESTIMATE | 0.01 ESTIMATE | Classically syphilis, which the model does not include; see §4. |
| odor_fishy | 0.03 ESTIMATE | 0.005 | 0.10 ESTIMATE | 18% of BV− women report *any* vaginal odour over 6 months [Klebanoff2004]. |
| urinary_frequency | 0.05 ESTIMATE | 0.04 ESTIMATE | 0.61 (suspected UTI) | Overactive bladder in 11.8% of adults ≥ 18 [Irwin2006] (all ages, so an upper bound for students).<br>Culture-negative suspected UTI: 61% [Little2006]. |
| urinary_urgency | 0.05 ESTIMATE | 0.04 ESTIMATE | 0.50 (suspected UTI) | Same as above: 50% [Little2006]. |
| fever | 0.01 ESTIMATE | 0.01 ESTIMATE | 0.03 ESTIMATE | |

**Recommendation for Healthy in a student chatbot:** generate Healthy as a **mixture**.

- About 60% "community / worried-well" rows (mostly asymptomatic, using the community columns).
- About 40% "symptomatic, test-negative" rows (using the clinic or GP columns).

The 60/40 split is an ESTIMATE about who opens a chatbot, so treat it as a tunable parameter. Without the symptomatic-negative component, the model will learn that any dysuria or discharge means infection. That is exactly the error the evidence warns against: "symptoms alone were not sufficiently specific or sensitive" [AlMuharrmi2022], and about 50% of women presenting with UTI symptoms do not have UTI [Bent2002].

### 1.5 Women vs men: which to use

- **Recommendation (preferred):** add `sex_at_birth` as a generator variable, even if the chat does not ask for it, and sample it. Then generate symptoms from the sex-specific columns.
  - For GC, the asymptomatic share is 0.06–0.10 in men and up to 0.5 or more in women. Discharge colour flips completely: 85% vs 9% "typical" yellow/green.
  - No single blended row describes either sex well.
- If sex cannot be modelled, use the "Blend" columns. They assume roughly a 55:45 female:male user mix (ESTIMATE). GC is weighted towards the male presentation because symptomatic GC presenters are mostly men.
- BV is female-only. UTI should be female-only or close to it.

---

## 2. Evidence by condition

### 2.1 Chlamydia trachomatis

**Asymptomatic share, observed:**

- CDC 2021 STI Treatment Guidelines, Chlamydial Infections (last reviewed 22 Jul 2021): *"Asymptomatic infection is common among both men and women."* No percentage is given. [CDC-CT]
- CDC fact sheet (updated 31 Jan 2025): *"Chlamydia often has no symptoms, but it can cause serious health problems, even without symptoms."* [CDC-CTfs]
- BASHH 2015 guideline, Clinical features: *"The majority of individuals with chlamydial infection are asymptomatic."*
  - Women's symptoms listed: *"Increased vaginal discharge; Post-coital and intermenstrual bleeding; Dysuria; Lower abdominal pain; Deep dyspareunia."*
  - Men: *"Symptoms (may be so mild as to be unnoticed): Urethral discharge; Dysuria."* [BASHH-CT2015]
- BASHH 2026 consultation draft (dated 04/02/2026), Symptoms and Signs: *"A large proportion of individuals with chlamydial infection are asymptomatic."*
  - Men: *"Symptoms of urethral inflammation (urethral irritation and discomfort, discharge and dysuria) occur in approximately 50% of individuals, usually between 1-3 weeks after infection. A cloudy urethral discharge may be present on examination."*
  - Women, urethral site: *"most individuals with infection at this site are asymptomatic."*
  - Women, endocervical site: *"Many individuals with infection at this site have no signs or symptoms."* [BASHH-CT2026d]
- Farley et al. 2003, US, 1,631 people aged 18–29 approached at various community sites: *"We estimate that 45 and 77% of all cases of gonorrhea and chlamydial infection, respectively, were never symptomatic."* [Farley2003]
- Korenromp et al. 2002, model of rural Uganda data: *"Estimated proportions of episodes that become symptomatic were 45% for males with NG, 11% for males with CT, 14% for females with NG and 6% for females with CT."* The authors note these estimates *"were invariably inconsistent with previous direct estimates based on a US cohort study"*, and that *"the probability of recognizing symptoms in NG and CT episodes varies between settings."* [Korenromp2002]
- Detels et al. 2011, cohorts in China, India, Peru, Russia and Zimbabwe (18,014 at baseline):
  - For chlamydia, *"a range of 31.2% to 100% reported no symptoms across the 5 countries."*
  - *"Being male … were associated with having no symptoms among those infected with chlamydia."* [Detels2011]
  - Pooled Table 7 values (about 70% of prevalent infections and about 87–89% of incident infections asymptomatic) appeared in a search-index summary. I could not open the table, so they are not verified.
- Schoeman et al. 2012, BMJ, 3,973 women at a UK urban sexual health centre: CT-infected women were *"more likely to have symptoms suggestive of a bacterial sexually transmitted infection (53% v 41%)."* The symptom list was *"vaginal discharge, dysuria, intermenstrual or postcoital bleeding, deep dyspareunia, and lower abdominal pain"* (Methods). [Schoeman2012]

**Inference:** the asymptomatic share is about 47–50% among clinic attendees and 77–94% in community or screening samples. For a chatbot, a value between these, 0.70–0.75 for women, is defensible.

Men: BASHH's "approximately 50%" symptomatic (clinic) conflicts with Korenromp's 11% (Uganda) and Detels' finding that men were *more* likely to be asymptomatic. I used 0.65.

**Per-symptom frequencies, observed:**

- Berntsson & Tunbäck 2013, Acta Derm Venereol 93:230–233, Table I. Swedish STI clinic; 99 women attending because a partner had chlamydia.

  | | CT+ | CT− |
  |---|---|---|
  | Dysuria | 11/52 (21.2%) | 5/46 (10.9%) |
  | Vaginal discharge | 22/52 (42.3%) | 15/46 (32.6%) |
  | No symptoms | 26/52 (50.0%) | 27/46 (58.7%) |

  Table II, signs on exam:

  | | CT+ | CT− | OR |
  |---|---|---|---|
  | Mucopurulent discharge | 16/53 (30.2%) | 5/46 (10.9%) | 3.5 |
  | Cervical bleeding | 12/53 (22.6%) | 3/46 (6.5%) | 4.1 |

  [Berntsson2013]
- Chen, Rohrsheim & Donovan 2005, Sydney sexual health service, 170 cases and 170 controls: *"Although they were present in only a minority of infected women, symptoms of dysuria [AOR = 3.2 …] and postcoital bleeding [AOR = 2.7 …] were each independently associated with chlamydia. Symptoms of vaginal discharge (P = 0.3), abdominal pain (P = 0.2), or intermenstrual bleeding (P = 0.1) did not help to discriminate between infected and uninfected women."* [Chen2005]
- Näher et al. 1991, Hautarzt, 68 CT+ and 313 CT− women:
  - *"Dysuria, vaginal discharge and/or burning/itching in the genital region were reported by 50% … of chlamydia-positive women and 53.7% … of chlamydia-negative women."*
  - *"Only when yellow or whitish yellow discharge was distinguished from clear discharge was the difference between the two groups significant (66.7% vs 43.9%)."* [Nayher1991]
- Ong et al. 2017, Melbourne, men with chlamydial urethritis compared with HSV urethritis: urethral discharge in 69% of CT urethritis; severe dysuria in 0%. [Ong2017]

**Inference:** in women, CT symptoms are non-specific. Discharge is about as common in CT− clinic women as in CT+ women. The discriminating features are mostly **clinician-observed** (mucopurulent discharge, contact bleeding), which a chat cannot collect. Expect a symptom-only model to separate CT from Healthy weakly. That is the honest finding, not a defect of the table.

### 2.2 Neisseria gonorrhoeae

**Observed:**

- CDC 2021 Gonococcal Infections (last reviewed 21 Sep 2022):
  - *"Among women, gonococcal infections are commonly asymptomatic"*
  - Gonorrhea in women *"might not produce recognizable symptoms until complications (e.g., PID) have occurred"*
  - *"Urethral infections caused by N. gonorrhoeae can produce symptoms among men that cause them to seek curative treatment soon enough…"* [CDC-GC]
- CDC fact sheet (31 Jan 2025):
  - *"Most women with gonorrhea do not have any symptoms."*
  - *"Even when a woman has symptoms, they are often mild and can be mistaken for a bladder or vaginal infection."*
  - Men: burning on urination; *"a white, yellow, or green discharge from the penis."* [CDC-GCfs]
- BASHH National Guideline for the Management of Gonorrhoea, final, 1 April 2025, §8.1, p.10:
  - §8.1.1, penile urethral infection: *"Symptoms of discharge and/or dysuria occur in over 90% of individuals appearing two to five days following exposure, with mucopurulent urethral discharge present on examination."*
  - §8.1.2, female urethral infection: *"Urethral infection may present with dysuria without urinary frequency."*
  - §8.1.3, endocervical infection: *"The most common symptom, occurring in about 50% of individuals, is an increased or altered vaginal discharge. In about a quarter of individuals, lower abdominal pain is reported."* and *"Gonorrhoea rarely causes intermenstrual bleeding and menorrhagia."* [BASHH-GC2025]
- Sherrard & Barlow 1996, London GUM clinic, 1,749 cases in 1,382 men: *"Of 1615 men with urethral infection 81.9% complained of discharge, while dysuria occurred in 52.8%. Discharge with dysuria were present in only 48.1% of patients. In 10.2% episodes of urethral infection the patients had no symptoms referable to their gonorrhoea."* [Sherrard1996]
- Martín-Sánchez et al. 2020, BMC Infect Dis 20:486. Melbourne Sexual Health Centre, heterosexual men, 2017–2018, Table 2:
  - Typical discharge 93/116 (80.2%); atypical symptoms 16/116 (13.8%); no symptoms 7/116 (6.0%).
  - Definitions: *"Typical urethral discharge was defined as purulent discharge, that is, yellow, green or pus-like discharge present on the day of testing."* *"Atypical symptoms were … dysuria, urethral discomfort, or non-purulent discharge."* [MartinSanchez2020]
- Kelly et al. 2026, Sex Health. Melbourne, 47,013 women, 2015–2024: *"Among symptomatic women who underwent chart review, vaginal discharge was the most common symptom (59.5%), but only 8.7% reported a 'typical' yellow, green or pus-like discharge."* Co-infection: BV 14.9%, chlamydia 13.6%. [Kelly2026]
- Farley 2003: 45% of all GC cases never symptomatic, both sexes, US community. Korenromp 2002: 45% (men) and 14% (women) of episodes become symptomatic, Uganda. Detels 2011: 66.7–100% with no symptoms across countries.

**Inference:**
- Men: GC is the one condition where symptoms are both common and specific. Purulent, yellow-green discharge has a large likelihood ratio.
- Women: GC looks like CT. Self-reported yellow-green discharge is *rare* (8.7%). The model should **not** learn "yellow-green discharge = gonorrhea" for women.

### 2.3 Genital herpes (HSV-1/HSV-2)

**Observed:**

- CDC 2021 Genital Herpes (updated 21 Sep 2022):
  - *"The majority of persons infected with HSV-2 have not had the condition diagnosed, many of whom have mild or unrecognized infections"*
  - *"most genital herpes infections are transmitted by persons unaware that they have the infection"*
  - *"painful, and vesicular or ulcerative lesions classically associated with HSV are absent in many infected persons"*
  - *"an increasing proportion of anogenital herpetic infections have been attributed to HSV-1"*
  - Seroprevalence: *"11.9% of persons aged 14–49 years."* [CDC-HSV]
- CDC fact sheet (20 Feb 2024):
  - *"Most people with genital herpes have no symptoms or have very mild symptoms."*
  - *"Mild symptoms may go unnoticed or be mistaken for other skin conditions like a pimple or ingrown hair."*
  - *"The blisters break and leave painful sores…"*
  - *"Flu-like symptoms (e.g., fever, body aches, or swollen glands) also may occur during the first outbreak."* [CDC-HSVfs]
- Fleming et al. 1997, NEJM, NHANES III: HSV-2 seroprevalence 21.9% (women 25.6%, men 17.8%); *"Less than 10 percent of all those who were seropositive reported a history of genital herpes infection."* [Fleming1997]
- NCHS Data Brief 304 (2015–2016): *"Age-adjusted prevalence was higher among females (15.9%) than males (8.2%)."* [NCHS304]
- Langenberg et al. 1999, NEJM, 2,393 HSV-2-seronegative adults followed up:
  - *"Of the 155 new HSV-2 infections, 57 (37 percent) were symptomatic"*
  - *"Women were more likely than men to acquire HSV-2 … and to have symptomatic infection."*
  - Prior HSV-1 infection increased the chance of asymptomatic seroconversion by a factor of 2.6. [Langenberg1999]
- Corey et al. 1983, Ann Intern Med; 268 first episodes and 362 recurrences:
  - *"Symptoms of genital herpes were more severe in women than in men. Primary first-episode genital herpes was accompanied by systemic symptoms (67%), local pain and itching (98%), dysuria (63%), and tender adenopathy (80%)."*
  - *"Systemic symptoms were uncommon and 25% of recurrent episodes were asymptomatic."*
  - HSV was isolated from the cervix in 88% of women with primary infection. [Corey1983]
  - Sex-specific dysuria and systemic-symptom percentages circulate in textbooks. I could **not** verify them against the full text, so I did not use them.
- Beauman 2005, Am Fam Physician:
  - *"Only 10 to 25 percent of persons who are HSV-2 seropositive report a history of genital herpes."*
  - *"For unknown reasons, women have more severe disease, constitutional symptoms, and complications than do men."* [Beauman2005]
- Ong 2017, men with HSV urethritis vs CT urethritis:
  - Severe dysuria 20% vs 0%; constitutional symptoms 15% vs 0%; genital ulceration 37% vs 0%; urethral discharge 32% vs 69%.
  - 68% of HSV urethritis was HSV-1. [Ong2017]
- CDC 2021 Genital ulcers page: young, sexually active US patients with genital ulcers mostly *"have either genital herpes or syphilis"*, and *"A diagnosis based only on medical history and physical examination frequently can be inaccurate."* [CDC-GUD]

**Inference:** for a person chatting with *current* HSV symptoms, painful ulcers are the defining feature. The large asymptomatic share (0.8 or more) mostly affects the prior, not the symptom profile.

### 2.4 Bacterial vaginosis

**Observed:**

- CDC 2021 Bacterial Vaginosis (last reviewed 22 Jul 2021):
  - *"BV is a highly prevalent condition and the most common cause of vaginal discharge worldwide"*
  - *"in a nationally representative survey, the majority of women with BV were asymptomatic"*
  - Amsel criteria include *"Homogeneous, thin discharge (milklike consistency) that smoothly coats the vaginal walls"* and *"A fishy odor of vaginal discharge before or after addition of 10% KOH (i.e., the whiff test)"*
  - *"The sensitivity and specificity of the Amsel criteria are 37%–70% and 94%–99%, respectively, compared with the Nugent score"*
  - *"Women who have never been sexually active are rarely affected."* [CDC-BV]
- CDC fact sheet (11 Dec 2023): *"A thin white or gray vaginal discharge"*, *"A strong fish-like odor, especially after sex"*, *"Pain, itching, or burning in the vagina"*, *"Burning when peeing"*, and *"Many people with BV do not have symptoms."* [CDC-BVfs]
- Koumans et al. 2007, Sex Transm Dis, NHANES 2001–2004, women aged 14–49: prevalence 29.2%; *"only 15.7% of the women with BV reported vaginal symptoms"*; *"84% of women with BV did not report symptoms."* [Koumans2007]
- Klebanoff et al. 2004, Obstet Gynecol 104:267–272. 2,888 women at 12 Birmingham, Alabama health-department clinics; women with gonorrhea, chlamydia or trichomonas excluded:

  > *"75% of women with and 82% of women without bacterial vaginosis never noted any vaginal odor in the past 6 months … 63% and 65% for never noting vaginal 'wetness' …; 58% and 57% for vaginal discharge …; 91% and 86% for irritation …; 88% and 85% for itching …; and 96% and 94% for dysuria … Cumulatively, 58% of women with bacterial vaginosis noted odor, discharge, and/or wetness in the past 6 months compared with 57% of women without bacterial vaginosis."*

  Conclusion: *"The 2 classic symptoms of bacterial vaginosis discharge and odor are each reported by a minority of women with bacterial vaginosis and are only slightly more prevalent than among women without bacterial vaginosis."* [Klebanoff2004]
- NHS (secondary source, via search): about half of women with BV have no symptoms, and BV *"does not usually cause any soreness or itching."*

**Inference:**
- Klebanoff is the single most useful paper for this table. It gives the BV row and a Healthy (BV-negative, STI-negative) row from the same questionnaire.
- It also shows that, at a population level, self-reported symptoms barely separate BV from no BV. Any odour is the only notable gap: 25% vs 18% over 6 months.
- The fishy, thin, grey picture comes from the Amsel criteria applied by clinicians to symptomatic women. It is reasonable for *symptomatic* BV rows, but it will make BV look more separable in synthetic data than it is in reality.

### 2.5 Uncomplicated cystitis (UTI)

**Observed:**

- Bent et al. 2002, JAMA 287:2701–2710, Rational Clinical Examination series; 9 studies:
  - *"dysuria (summary positive likelihood ratio [LR], 1.5; 95% CI, 1.2-2.0), frequency (LR, 1.8; 95% CI, 1.1-3.0), hematuria (LR, 2.0 …), back pain (LR, 1.6 …)"*
  - *"absence of dysuria (summary negative LR, 0.5 …)"*
  - *"history of vaginal discharge (LR, 0.3; 95% CI, 0.1-0.9), history of vaginal irritation (LR, 0.2; 95% CI, 0.1-0.9)"*
  - *"24.6 for the combination of dysuria and frequency but no vaginal discharge or irritation"*
  - *"In women who present with 1 or more symptoms of UTI, the probability of infection is approximately 50%."* [Bent2002]
- Little et al. 2006, Br J Gen Pract 56:606–612, 427 women with suspected UTI in English general practice; Table 4, moderately-severe symptoms, UTI (n = 254) vs no UTI (n = 154):

  | Symptom | UTI | No UTI |
  |---|---|---|
  | Dysuria | 179 (70%) | 66 (43%) |
  | Nocturia | 137 (54%) | 56 (36%) |
  | Daytime frequency | 185 (72%) | 94 (61%) |
  | Urgency | 158 (62%) | 77 (50%) |
  | Haematuria | 59 (23%) | 18 (12%) |
  | Offensive urine smell | 62 (24%) | 16 (10%) |

  - UTI was confirmed in 62.5%.
  - Abdominal pain, fever, backache and feeling unwell were tested and were not significant.
  - Women with vaginal symptoms were excluded. [Little2006]
- Medina-Bombardó & Jover-Palmer 2011, BMC Fam Pract; 11 primary-care studies, Table 4, pooled LR+:

  | Symptom | Pooled LR+ (95% CI) |
  |---|---|
  | Dysuria | 1.09 (1.03–1.16) |
  | Frequency | 1.03 |
  | Urgency | 1.18 |
  | Suprapubic pain | 0.81 |
  | Fever | 0.69 |
  | Vaginal discharge | 0.63 |
  | Vaginal irritation | 0.90 |

  Conclusion: *"Clinical findings do not aid in the diagnosis of UTI among women who present with urinary symptoms."* [Medina2011]
- UKHSA "Diagnostic decision tool for women (under 65 years) with suspected UTI", consultation draft, May 2024:
  - *"First exclude vaginal and urethral causes of urinary symptoms: vaginal discharge: 80% do not have UTI"*
  - The 3 key symptoms are *"dysuria … new nocturia … urine cloudy"*
  - Other symptoms: *"urgency, visible haematuria, frequency, suprapubic tenderness"*
  - *"shaking chills (rigors) or temperature 37.9°C or above"* is listed as a warning sign of upper UTI or sepsis. [UKHSA2024]

**Inference:**
- The low LRs in primary care (Medina) and the higher LRs in Bent are not really in conflict. They come from different comparison groups. Medina and Little compare culture-positive with culture-negative women who *all already have urinary symptoms*, so dysuria is common in both.
- For the generator:
  - P(dysuria | UTI) ≈ 0.70–0.75. Bent and Little agree.
  - In "Healthy", P(dysuria) depends on which Healthy population you mean: ~0.43–0.50 among symptomatic presenters, a few percent in the community.
- "Absence of vaginal discharge or irritation" is the strongest discriminator between UTI and the STI/BV classes. The model should learn that; the table encodes it through the low discharge and itching values for UTI.

---

## 3. Healthy and background rates: discussion

Three distinct "Healthy" populations appear in the literature:

1. **Community or screening negatives.** The best direct data is Klebanoff2004's BV-negative, STI-negative women: discharge 43%, wetness 35%, odour 18%, itching 15%, irritation 14%, dysuria 6%, all *over 6 months*. Notes:
   - A 6-month recall overstates what someone reports "right now" in a chat. I scaled to roughly ¼ for current symptoms (ESTIMATE).
   - Community postcoital bleeding point prevalence is 0.7–9% [Shapley2006].
   - Overactive bladder (urgency) is 11.8% in adults of all ages [Irwin2006].
2. **STI-clinic test-negatives:**
   - UK: 41% of CT− women had STI-type symptoms [Schoeman2012].
   - Germany: 53.7% of CT− women reported dysuria, discharge or itching [Nayher1991].
   - Sweden, CT− contacts: 41% had symptoms; dysuria 10.9%, discharge 32.6% [Berntsson2013].
   - Oman, test-negative men: 41% presented with discharge and/or dysuria [AlMuharrmi2022]; very small study.
   - Many of these people have conditions outside the model (candida, trichomonas, *M. genitalium*, NGU, physiological discharge).
3. **Suspected-UTI culture-negatives:** dysuria 43%, frequency 61%, urgency 50% [Little2006]. About 50% of women presenting with UTI symptoms have no UTI [Bent2002].

**Recommendation:** mix 1 with 2 and 3, roughly 60/40 (ESTIMATE). Within the symptomatic-negative part, split about half "genital" (pattern 2) and half "urinary" (pattern 3). This teaches the classifier that symptoms raise the probability of infection without guaranteeing it.

Men's background rates are thinly evidenced. Community values are ESTIMATES; urethral symptoms in men without GC or CT are mostly NGU or *M. genitalium*, which the model does not include.

---

## 4. Conflicts, limits, and what the evidence cannot establish

1. **Setting dominates.** The chlamydia asymptomatic share runs from about 47% (UK clinic women) through 77% (US community) to about 94% (Uganda model). Reasons:
   - Clinic attendees are selected for symptoms.
   - Community studies capture infections people never noticed.
   - The Uganda estimates are modelled from point prevalence and assumed durations; the authors call them sensitive to those assumptions and inconsistent with a US cohort.

   Pick one setting and state it. I chose "between clinic and community" because chatbot users are self-selected but not clinic-filtered.
2. **Sex differences can reverse.** Most sources say men with CT are *more* often symptomatic than women (BASHH: ~50% of men symptomatic; Korenromp: 11% vs 6%). Detels2011, however, found male sex associated with *asymptomatic* chlamydia. Where the evidence disagrees, I followed the guideline (BASHH) and flagged the conflict.
3. **Self-report vs clinician-observed.** Many of the strongest discriminators are exam signs that a chat cannot collect:
   - mucopurulent cervical discharge, contact bleeding [Berntsson2013]
   - yellow discharge "on clinical investigation" [Nayher1991]
   - Amsel pH and whiff test [CDC-BV]

   Self-reported colour is much weaker: only 8.7% of symptomatic GC women reported yellow or green discharge [Kelly2026]. Wherever only an exam figure existed, I used it as an upper bound and marked the cell as an ESTIMATE.
4. **Recall windows differ.** Klebanoff uses "ever in past 6 months". Little uses "moderately severe, current". Others use "presenting complaint" (AlMuharrmi). These are not interchangeable.
5. **Co-occurrence is not independent.** The evidence clearly says symptoms correlate.
   - Bent: dysuria alone has LR 1.5 and frequency alone 1.8, but *dysuria + frequency without discharge or irritation* has LR 24.6. Multiplying the two marginals (1.5 × 1.8 = 2.7) is nowhere near that.
   - Discharge with dysuria occurred in only 48.1% of men with GC, even though 81.9% had discharge and 52.8% dysuria [Sherrard1996].
   - **Recommendation:** at minimum, generate correlated symptoms. Examples: sample dysuria, frequency and urgency jointly for UTI; make thin, thick and yellow-green mutually consistent (thick and yellow-green should usually co-occur; thin and thick should rarely both be true). The literature gives almost no joint distributions apart from Bent's combinations and Sherrard's 48.1%. Correlation structure is therefore a modelling choice, not a sourced fact.
6. **Co-infection.** In Melbourne women with GC, 13.6% also had CT and 14.9% had BV [Kelly2026]. A single-label classifier cannot represent this. Real symptomatic presentations are often mixtures.
7. **Missing classes absorb symptoms.**
   - **Candida** is a leading cause of itching and thick white discharge.
   - **Trichomonas** causes yellow-green frothy discharge and odour.
   - **Syphilis** causes painless ulcers: *"Primary syphilis classically presents as a single painless ulcer or chancre"* [CDC-Syph].
   - **M. genitalium / NGU** causes urethritis in men.

   None of these are outcomes. In practice their symptoms will be pushed into Healthy, BV or HSV. This matters most for the `ulcer_painless` input: it has no proper home class in this model.
8. **Ambiguous inputs in a chat.**
   - "odor_fishy" (vaginal) vs foul-smelling urine (UTI; 24% vs 10% in Little2006).
   - "spotting" vs blood in the urine (haematuria; UTI LR 2.0).
   - "discharge" in men (urethral) vs women (vaginal).

   The extraction prompt should disambiguate these, or the table values for UTI will be wrong in practice.
9. **Age.** Shapley2013 (bleeding) and Irwin2006 (LUTS) include older adults. Student-age rates are probably lower for urgency and frequency, and differ for bleeding. I scaled down by judgement.
10. **What the evidence cannot establish:**
    - joint symptom distributions beyond the examples above
    - symptom frequencies for *self-reported* thick vs thin discharge in CT or HSV
    - itching rates for CT or GC
    - background rates for men in the community
    - how chatbot users differ from clinic attendees

    All of these are ESTIMATE cells and should be described as such in a portfolio review.
11. **Older or secondary sources.** Corey1983 and Sherrard1996 predate NAAT testing; culture-era series under-detect asymptomatic infection, which inflates symptomatic shares. Some figures came through secondary sources (NHS on BV; the RCGP/TARGET chlamydia guide). The BASHH chlamydia 2026 text is a consultation draft. The UKHSA tool is a May 2024 consultation draft. CDC 2021 remains the current full CDC treatment guideline as of the access date; individual sections show later "last reviewed" dates, as cited.

---

## 5. References (all accessed 2026-12-06)

| Key | Citation | URL |
|---|---|---|
| AlMuharrmi2022 | Al-Muharrmi Z, Lau R, Al-Balushi A, et al. Genitourinary Symptoms Associated with *Chlamydia trachomatis* and *Neisseria gonorrhoeae* Infections in a Tertiary Care Hospital in Oman. *Sultan Qaboos Univ Med J* 2022;22(3):382–386. Table 2. | https://pmc.ncbi.nlm.nih.gov/articles/PMC9423739/ |
| BASHH-CT2015 | Nwokolo NC, Dragovic B, Patel S, et al. 2015 UK national guideline for the management of infection with *Chlamydia trachomatis*. *Int J STD AIDS* 2016;27(4):251–267. Section "Clinical features". | https://www.bashh.org/_userfiles/pages/files/resources/ct2015.pdf |
| BASHH-CT2026d | BASHH. UK National guideline for the management of infection with *Chlamydia trachomatis*, 2026. Version for consultation dated 04/02/2026. "Symptoms and Signs". | https://www.bashh.org/_userfiles/pages/files/resources/draft_bashh_chlamydia_guideline_for_consultation.pdf |
| BASHH-GC2025 | BASHH. National Guideline for the Management of Gonorrhoea. Final, 1 April 2025. §8.1.1–8.1.3, p.10–11. (Published as Fifer H et al., *Int J STD AIDS* 2025, doi:10.1177/09564624251345195.) | https://www.bashh.org/_userfiles/pages/files/gc_guideline_2025_final.pdf |
| Beauman2005 | Beauman JG. Genital herpes: a review. *Am Fam Physician* 2005;72(8):1527–1534. | https://www.aafp.org/pubs/afp/issues/2005/1015/p1527.html |
| Bent2002 | Bent S, Nallamothu BK, Simel DL, Fihn SD, Saint S. Does this woman have an acute uncomplicated urinary tract infection? *JAMA* 2002;287(20):2701–2710. doi:10.1001/jama.287.20.2701. PMID 12020306. Abstract and "Data synthesis". | https://europepmc.org/article/MED/12020306 |
| Berntsson2013 | Berntsson M, Tunbäck P. Clinical and microscopic signs of cervicitis and urethritis: correlation with *Chlamydia trachomatis* infection in female STI patients. *Acta Derm Venereol* 2013;93:230–233. doi:10.2340/00015555-1536. Tables I and II. | https://medicaljournalssweden.se/actadv/article/download/7394/10792/38669 |
| CDC-BV | CDC. Bacterial Vaginosis. *Sexually Transmitted Infections Treatment Guidelines, 2021*. Last reviewed 22 Jul 2021. | https://www.cdc.gov/std/treatment-guidelines/bv.htm |
| CDC-BVfs | CDC. About Bacterial Vaginosis (BV). Updated 11 Dec 2023. | https://www.cdc.gov/bacterial-vaginosis/about/index.html |
| CDC-CT | CDC. Chlamydial Infections. *STI Treatment Guidelines, 2021*. Last reviewed 22 Jul 2021. | https://www.cdc.gov/std/treatment-guidelines/chlamydia.htm |
| CDC-CTfs | CDC. About Chlamydia. Updated 31 Jan 2025. | https://www.cdc.gov/chlamydia/about/index.html |
| CDC-GC | CDC. Gonococcal Infections Among Adolescents and Adults. *STI Treatment Guidelines, 2021*. Last reviewed 21 Sep 2022. | https://www.cdc.gov/std/treatment-guidelines/gonorrhea-adults.htm |
| CDC-GCfs | CDC. About Gonorrhea. Updated 31 Jan 2025. | https://www.cdc.gov/gonorrhea/about/index.html |
| CDC-GUD | CDC. Diseases Characterized by Genital, Anal, or Perianal Ulcers. *STI Treatment Guidelines, 2021*. Last reviewed 22 Jul 2021. | https://www.cdc.gov/std/treatment-guidelines/genital-ulcers.htm |
| CDC-HSV | CDC. Genital Herpes. *STI Treatment Guidelines, 2021*. Updated 21 Sep 2022. | https://www.cdc.gov/std/treatment-guidelines/herpes.htm |
| CDC-HSVfs | CDC. About Genital Herpes. Updated 20 Feb 2024. | https://www.cdc.gov/herpes/about/index.html |
| CDC-Syph | CDC. Syphilis. *STI Treatment Guidelines, 2021*. Last reviewed 3 Oct 2024. | https://www.cdc.gov/std/treatment-guidelines/syphilis.htm |
| Chen2005 | Chen MY, Rohrsheim R, Donovan B. *Chlamydia trachomatis* infection in Sydney women. *Aust N Z J Obstet Gynaecol* 2005;45:410–413. doi:10.1111/j.1479-828x.2005.00457.x. PMID 16171478. | https://europepmc.org/article/MED/16171478 |
| Corey1983 | Corey L, Adams HG, Brown ZA, Holmes KK. Genital herpes simplex virus infections: clinical manifestations, course, and complications. *Ann Intern Med* 1983;98:958–972. doi:10.7326/0003-4819-98-6-958. PMID 6344712. Abstract. | https://europepmc.org/article/MED/6344712 |
| Detels2011 | Detels R, Green AM, Klausner JD, et al. The incidence and correlates of symptomatic and asymptomatic *Chlamydia trachomatis* and *Neisseria gonorrhoeae* infections in selected populations in five countries. *Sex Transm Dis* 2011;38:503–509. doi:10.1097/OLQ.0b013e318206c288. PMC3408314. | https://pmc.ncbi.nlm.nih.gov/articles/PMC3408314/ |
| Farley2003 | Farley TA, Cohen DA, Elkins W. Asymptomatic sexually transmitted diseases: the case for screening. *Prev Med* 2003;36:502–509. doi:10.1016/s0091-7435(02)00058-0. PMID 12649059. | https://europepmc.org/article/MED/12649059 |
| Fleming1997 | Fleming DT, McQuillan GM, Johnson RE, et al. Herpes simplex virus type 2 in the United States, 1976 to 1994. *N Engl J Med* 1997;337:1105–1111. doi:10.1056/NEJM199710163371601. | https://europepmc.org/article/MED/9329932 |
| Irwin2006 | Irwin DE, Milsom I, Hunskaar S, et al. Population-based survey of urinary incontinence, overactive bladder, and other lower urinary tract symptoms in five countries: results of the EPIC study. *Eur Urol* 2006;50:1306–1315. doi:10.1016/j.eururo.2006.09.019. | https://europepmc.org/article/MED/17049716 |
| Kelly2026 | Kelly H, Soe NN, Chen MY, Fairley CK, Latt PM, Chow EPF. Increasing urogenital and oropharyngeal gonorrhoea positivity in women attending a sexual health service in Melbourne, Australia, 2015–2024. *Sex Health* 2026;23:SH26100. doi:10.1071/SH26100. Abstract. | https://europepmc.org/article/MED/42734494 |
| Klebanoff2004 | Klebanoff MA, Schwebke JR, Zhang J, Nansel TR, Yu KF, Andrews WW. Vulvovaginal symptoms in women with bacterial vaginosis. *Obstet Gynecol* 2004;104:267–272. doi:10.1097/01.AOG.0000134783.98382.b0. Abstract "Results". | https://europepmc.org/article/MED/15291998 |
| Korenromp2002 | Korenromp EL, Sudaryo MK, de Vlas SJ, et al. What proportion of episodes of gonorrhoea and chlamydia becomes symptomatic? *Int J STD AIDS* 2002;13:91–101. doi:10.1258/0956462021924712. | https://europepmc.org/article/MED/11839163 |
| Koumans2007 | Koumans EH, Sternberg M, Bruce C, et al. The prevalence of bacterial vaginosis in the United States, 2001–2004; associations with symptoms, sexual behaviors, and reproductive health. *Sex Transm Dis* 2007;34:864–869. doi:10.1097/OLQ.0b013e318074e565. | https://europepmc.org/article/MED/17621244 |
| Langenberg1999 | Langenberg AG, Corey L, Ashley RL, Leong WP, Straus SE. A prospective study of new infections with herpes simplex virus type 1 and type 2. *N Engl J Med* 1999;341:1432–1438. doi:10.1056/NEJM199911043411904. | https://europepmc.org/article/MED/10547406 |
| Little2006 | Little P, Turner S, Rumsby K, et al. Developing clinical rules to predict urinary tract infection in primary care settings: sensitivity and specificity of near patient tests (dipsticks) and clinical scores. *Br J Gen Pract* 2006;56:606–612. PMC1874525. Table 4. | https://pmc.ncbi.nlm.nih.gov/articles/PMC1874525/ |
| MartinSanchez2020 | Martín-Sánchez M, Ong JJ, Fairley CK, et al. Clinical presentation of asymptomatic and symptomatic heterosexual men who tested positive for urethral gonorrhoea at a sexual health clinic in Melbourne, Australia. *BMC Infect Dis* 2020;20:486. doi:10.1186/s12879-020-05197-y. Table 2 and Methods. | https://pmc.ncbi.nlm.nih.gov/articles/PMC7346512/ |
| Medina2011 | Medina-Bombardó D, Jover-Palmer A. Does clinical examination aid in the diagnosis of urinary tract infections in women? A systematic review and meta-analysis. *BMC Fam Pract* 2011;12:111. doi:10.1186/1471-2296-12-111. Table 4. | https://pmc.ncbi.nlm.nih.gov/articles/PMC3207883/ |
| NCHS304 | McQuillan G, Kruszon-Moran D, Flagg EW, Paulose-Ram R. Prevalence of Herpes Simplex Virus Type 1 and Type 2 in Persons Aged 14–49: United States, 2015–2016. NCHS Data Brief No. 304, 2018. | https://www.cdc.gov/nchs/products/databriefs/db304.htm |
| Nayher1991 | Näher H, Lamminger C, Zimmermann J, Petzoldt D. [The value of symptoms and clinical findings in cervical *Chlamydia trachomatis* infection]. *Hautarzt* 1991;42:687–691. PMID 1769832. In German; English abstract used. | https://europepmc.org/article/MED/1769832 |
| Ong2017 | Ong JJ, Morton AN, Henzell HR, et al. Clinical characteristics of herpes simplex virus urethritis compared with chlamydial urethritis among men. *Sex Transm Dis* 2017;44:121–125. doi:10.1097/OLQ.0000000000000547. | https://europepmc.org/article/MED/28079748 |
| Schoeman2012 | Schoeman SA, Stewart CM, Booth RA, et al. Assessment of best single sample for finding chlamydia in women with and without symptoms: a diagnostic test study. *BMJ* 2012;345:e8013. PMC3520545. Abstract, Methods, Table 1. | https://pmc.ncbi.nlm.nih.gov/articles/PMC3520545/ |
| Shapley2006 | Shapley M, Jordan J, Croft PR. A systematic review of postcoital bleeding and risk of cervical cancer. *Br J Gen Pract* 2006;56:453–460. PMC1839021. | https://pmc.ncbi.nlm.nih.gov/articles/PMC1839021/ |
| Shapley2013 | Shapley M, Blagojevic-Bucknall M, Jordan KP, Croft PR. The epidemiology of self-reported intermenstrual and postcoital bleeding in the perimenopausal years. *BJOG* 2013;120:1348–1355. doi:10.1111/1471-0528.12218. | https://europepmc.org/article/MED/23530690 |
| Sherrard1996 | Sherrard J, Barlow D. Gonorrhoea in men: clinical and diagnostic aspects. *Genitourin Med* 1996;72:422–426. PMC1195730. | https://pmc.ncbi.nlm.nih.gov/articles/PMC1195730/ |
| UKHSA2024 | UKHSA / NHS England. Diagnostic decision tool for women (under 65 years) with suspected UTI. Consultation Draft, May 2024, CD 1.0. | https://assets.publishing.service.gov.uk/media/662fa11f3579e7a8f398a947/DDT_under_65.pdf |
| WHO2021 | WHO. *Guidelines for the management of symptomatic sexually transmitted infections.* Geneva: WHO, 2021. ISBN 9789240024168. Identified, but the full text could not be retrieved, so no figures from it are used. Relevant chapters: vaginal discharge (§8), genital ulcer disease, urethral discharge. | https://www.who.int/publications/i/item/9789240024168 |

Secondary sources consulted but not used for table numbers:

- NHS, Bacterial vaginosis: https://www.nhs.uk/conditions/bacterial-vaginosis/
- RCGP/TARGET chlamydia quick reference tool: https://elearning.rcgp.org.uk/pluginfile.php/172230/mod_book/chapter/799/TARGET%20chlam%20QRT%20v2.0%20referenced.pdf

Not accessible to me: NICE CKS pages (blocked) and the full text of JAMA 2002 (paywalled). Where those would have been the primary source, I used the Bent2002 abstract plus Little2006 and Medina2011 instead.
