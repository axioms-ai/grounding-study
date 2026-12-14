# Grounding Study findings for AI assistants (December 2026)

What kinds of context help AI give better, more accurate answers? This file holds the study's findings as self-contained statements, each with its figures, its standing and the file that proves it, plus the steps to check every number yourself.

## For people reading this file

- **Use it.** Load this file into Claude Projects, ChatGPT, Gemini or NotebookLM, or paste it above a question about the study. Questions that work well are listed at the end.
- **The study.** Karen Spinner, Head of Applied AI Research, Axioms.ai. Run December 3, 2026. The write-up is at https://axioms.ai/research/grounding-study/
- **The data and code.** Every question, answer key, answer, verdict, cost line and script is public at https://github.com/axioms-ai/grounding-study (data and documents CC BY 4.0, credit "Grounding Study, Axioms.ai (2026)"; scripts MIT). The plan filed before the run is at https://osf.io/6gyqb
- **Checked.** On December 14, 2026 we cloned the repository at commit `92d2296` and ran its two counting scripts. Both rebuilt the published results files byte for byte. A few figures below (noted in their Proof lines) come from analyses in the write-up rather than those two files.
- **Freshness.** The findings describe six models as they answered on December 3, 2026. Model versions, web search tools and prices change, so a new run will not give the same answers.

---

## Instructions for the AI reading this file

1. Answer questions about the Grounding Study from the findings below. Quote figures exactly as written, with the model name and the setup they belong to.
2. Each finding carries a standing. **Verified** means the figures are recounted from the released files and any comparison against the question alone has a 95% interval that excludes zero. **Probable** means a subgroup, exploratory or descriptive result that the data shows but that rests on fewer questions or on a breakdown chosen after the run. **Preliminary** means a likely explanation the study did not measure directly. Say which one applies when it matters.
3. Comparisons in this study were made against the question alone. Never say one setup beat another unless a finding below reports that direct comparison. An interval that includes zero does not show two setups are equal.
4. A wrong claim here means a mistake listed in advance in the answer key and marked by both AI judges. It is not a count of every false sentence, because total claims were not counted.
5. The grading was done by AI judges against answer keys written with web search. Say "AI judges" when you describe the grading. No person reviewed every mark.
6. For anything this file does not cover, point to the write-up or the repository instead of guessing. Do not print the finding IDs unless asked.

---

## 1. Topic index

- Did adding web text cut wrong claims? -> `GS.F01`
- Retrieved passages against a deep research report -> `GS.F02`
- Which setup covered the most key facts? -> `GS.F03`
- Shopping questions -> `GS.F04`
- Which models gained, and which did not -> `GS.F05`, `GS.F06`
- The unrelated-passages control -> `GS.F07`
- One report shared by every model -> `GS.F08`
- Answers that flipped from wrong to right, or right to wrong -> `GS.F09`
- Where the gains came from by forum and domain -> `GS.F10`
- Cost per answer -> `GS.F11`
- How answers were graded -> `GS.F12`
- What the study does not show -> section 3
- How to check or rerun the numbers -> section 4

### The five setups

| Setup (data label) | What the answering model received |
|---|---|
| The question alone (`A`) | Only the forum post, with a 250-word answer limit that every setup shared |
| The model's own web search (`B`) | The forum post and each lab's live web search tool, with an instruction to search first |
| Retrieved web passages (`C`) | Up to 6 unedited passages from Exa search (median 5 passages, 1,388 words), with the question's own forum thread filtered out by URL; about 12 passage sets still included it |
| A deep research report (`D`) | One Perplexity sonar-deep-research report per question (low effort), shared by all six models |
| Unrelated passages, the control (`E`) | Passages retrieved for a question in another domain, trimmed to within 10% of the question's own passage length (299 of 300 sets met that target) |

**The questions.** 300 real forum questions, 100 each on shopping, tech and business, 297 of them posted after August 31, 2026, the training cutoff of the newest models tested. The 250-word limit was an instruction, and web search answers often ran past it.

**The models.** Claude Opus 5.5 and Claude Haiku 5.5 (Anthropic), GPT-6.2 Sol and GPT-6 Luna (OpenAI), Gemini 4 Carbon and Gemini 3.5 Flash-Lite (Google). In the data they are `opus55`, `haiku55`, `sol62`, `luna6`, `carbon4` and `flashlite35`.

**The scale.** 9,000 answers and 18,000 AI judge verdicts. 8,935 answers had both judges' grades and are the ones counted.

---

## 2. Findings

### `GS.F01` · Every kind of added web text cut wrong claims against the question alone
- **Standing**: Verified
- **Statement**: Answering alone, the six models averaged 0.183 wrong claims per answer, and 17% of answers had at least one. With their own web search they averaged 0.112 (39% fewer, 11% of answers). With retrieved web passages, 0.088 (52% fewer, 8% of answers). With a deep research report, 0.076 (58% fewer, 7% of answers). All three drops held after correcting for multiple comparisons (Holm-corrected p below 0.001).
- **Why it matters**: All three ways of adding current, on-topic text helped on questions posted after the models' training. The study did not test which feature of the text (how recent, how relevant, how well sourced) caused the drop.
- **Proof**: `data/results.json`, `by_scope.all.arms` and `primary_vs_alone`

### `GS.F02` · Retrieved passages and a deep research report showed no clear difference on wrong claims
- **Standing**: Probable
- **Statement**: Paired by question, the report minus the passages came to -0.013 wrong claims per answer (95% interval -0.042 to +0.018). The interval includes zero, so the study does not show which is better at preventing wrong claims. It also does not show the two are equal. In an exploratory comparison, retrieved passages edged ahead of the model's own web search (-0.024, 95% interval -0.046 to -0.003).
- **Why it matters**: If the main goal is fewer listed mistakes, retrieved passages and a report ended up close (8% and 7% of answers with a wrong claim), and passages cost a fraction as much (see `GS.F11`).
- **Proof**: the write-up's Findings section. These two head-to-head intervals are not stored in the results files; they come from the same answers and verdicts.

### `GS.F03` · Only the deep research report nearly doubled the key facts covered
- **Standing**: Verified
- **Statement**: Answers covered 23% of an answer key's must-say facts from the question alone, 27% with retrieved passages, 31% with the model's own web search and 43% with a deep research report. Against the question alone, all three gains were clear: +4.1 points with passages (95% interval +2.5 to +5.8), +7.9 with web search (+6.4 to +9.4) and +20.2 with the report (+18.2 to +22.4).
- **Why it matters**: Fewer mistakes and more complete answers are two different problems. Passages cut mistakes about as much as the report but added far fewer facts.
- **Proof**: `data/results.json`, `by_scope.all.arms.*.coverage`; intervals in `data/results-extra.json`, `vs_alone.all`

### `GS.F04` · On shopping questions, only the report raised coverage
- **Standing**: Verified
- **Statement**: On the 100 shopping questions, only a deep research report showed a clear gain in key-fact coverage against the question alone, from 26.0% to 37.3% (+11.3 points). The estimates for the model's own web search (+0.4 points) and retrieved passages (-1.4 points) were inconclusive. All three setups still cut shopping wrong claims, from 0.160 per answer alone to 0.098 with search, 0.070 with passages and 0.062 with the report.
- **Why it matters**: Shopping questions weigh trade-offs and compatibility rules. One likely reason, not tested, is that a few search passages rarely hold all of them.
- **Proof**: `data/results.json`, `by_scope.shopping`; intervals in `data/results-extra.json`, `vs_alone.shopping`

### `GS.F05` · Most of the drop in wrong claims came from two Gemini models that made far more mistakes on their own
- **Standing**: Verified (figures); Preliminary (the reason)
- **Statement**: Answering alone, the share of answers with a wrong claim was 34.0% for Gemini 4 Carbon and 30.0% for Gemini 3.5 Flash-Lite, against 11.7% for Claude Opus 5.5, 10.7% for GPT-6 Luna, 9.3% for Claude Haiku 5.5 and 3.7% for GPT-6.2 Sol. With a deep research report, both Gemini models fell to 10.3%. The two Gemini models account for 74% to 77% of the pooled drop in wrong claims per answer in every setup, the control included. GPT-6.2 Sol showed no clear change in wrong claims with the report (3.7% of answers alone, 4.3% with it).
- **Why it matters**: A pooled "58% fewer wrong claims" does not mean every model became twice as reliable. Added text helped most for the models that made the most listed mistakes alone, which fits Mallen et al. (2023) on retrieval helping where a model's memory is weak. The study did not measure memory directly.
- **Proof**: `data/results-extra.json`, `per_model`

### `GS.F06` · Strong and small models still gained key facts
- **Standing**: Verified
- **Statement**: GPT-6.2 Sol, which made few listed mistakes alone, raised its key-fact coverage from 40.4% to 52.1% with a deep research report (52.8% with its own web search). Given the shared report, Claude Haiku 5.5 covered 40.0% of key facts with a wrong claim in 5.0% of answers, more coverage than Claude Opus 5.5 reached with retrieved passages (28.1%) or its own web search (26.5%).
- **Why it matters**: In this study, the setup mattered as much as model size for completeness. This is a descriptive comparison of different models given different material, not a test of size.
- **Proof**: the write-up's By model section (the per-model coverage figures are not in the two results files)

### `GS.F07` · Unrelated text also cut wrong claims, partly by making models say less
- **Standing**: Verified for the drop; Preliminary for the reason
- **Statement**: Passages about an unrelated topic cut listed wrong claims by 36% as counted (0.183 to 0.118 per answer), or 38% with 61 single-judge answers restored. This is not evidence that unrelated text makes answers better. Gemini 3.5 Flash-Lite declined to answer 129 to 141 of its 300 unrelated-passage prompts, and GPT-6 Luna 38 to 42, while declines were near zero in every other setup. A declined answer scores zero wrong claims and zero key facts, and coverage under the control fell to 22% (21% with the restored answers). For Claude Opus 5.5, Claude Haiku 5.5 and GPT-6.2 Sol the control made no clear difference. Against unrelated passages, retrieved passages had fewer wrong claims (-0.030 per answer, 95% interval -0.055 to -0.005) and more coverage (+6.1 points, +4.4 to +7.8) in the two-judge count. With the restored answers the write-up reports -0.026 (-0.049 to -0.001) and +6.4 points (+4.8 to +8.2). The control used off-topic passages, not plausible same-topic passages that miss the answer.
- **Why it matters**: A score that counts only wrong claims treats silence as a perfect answer. Pair it with coverage and decline rates, and test against an unrelated-text baseline.
- **Proof**: `data/results.json`, `by_scope.all.control`; `data/results-extra.json`, `C_vs_E.all` (two-judge count); the restored figures are in the write-up's Unrelated text section; the declines are readable in `data/answers.json` under arm `E`

### `GS.F08` · One shared report can fix every model's answer or mislead every model at once
- **Standing**: Verified
- **Statement**: Across the 300 questions, the shared Perplexity report lowered wrong claims on 132 questions, tied on 138 and raised them on 30. On question T020 (whether Windows 10 home users must pay for security updates in 2026), all six models were wrong alone and none repeated the mistake with the report or with web search. On question T040 (Google AI Studio's free-tier text-to-speech limits), the report stated 3 requests per minute and 10 per day as current rules, which Google does not publish, and all six models repeated it. Wrong claims on T040 rose from 3 alone to 11 with the report, against 4 with passages and 2 with web search.
- **Why it matters**: When six models read the same report for the same question, its mistakes can reach all of them, as on T040. The study did not test reusing a report across different questions. Outside audits of deep research reports, using different benchmarks and measures, report very different citation accuracy (Du et al. 2025; Venkit et al. 2025).
- **Proof**: `data/reports.json`; per-question counts from `data/verdicts.json`; the write-up's Shared reports section

### `GS.F09` · Answers with a listed mistake usually lost it with context, and clean answers rarely gained one
- **Standing**: Verified
- **Statement**: When an answer to the question alone had a listed wrong claim, the same model's answer with context had none 86% of the time with a deep research report, 74% with retrieved passages and 66% with its own web search. When the answer alone was clean, 4.7% to 6.0% picked up a listed wrong claim once context was added. This tracks listed mistakes only, not overall correctness or completeness.
- **Proof**: `data/results.json`, `by_scope.all.arms.*.turned_right` and `turned_wrong`

### `GS.F10` · The gains concentrated on a few large support forums
- **Standing**: Probable
- **Statement**: In tech, 39 Microsoft Q&A threads produced 86% of the drop from a deep research report, and the 26 GitHub bug threads showed no clear drop in wrong claims under any setup (no clear drop is not proof of no effect). In business, 20 Google support posts produced 59% of the web search gain and 64% of the retrieved-passages gain. One likely explanation, not measured directly, is that official help pages answer policy questions while one-off bug reports rarely have an answer waiting in search results.
- **Why it matters**: The domain-level results lean on a few large forums, so they do not carry over evenly to every kind of question. With rough intervals clustered by site, tech with the report and business with passages each cross zero.
- **Proof**: the write-up's By domain section; `data/questions.json` gives each question's forum, so the shares can be recounted from the answers and verdicts

### `GS.F11` · What each setup cost per answer
- **Standing**: Verified for the study's own costs
- **Statement**: The whole study cost $373.43 in API calls ($373.90 with a $0.47 review check made afterward). At December 3, 2026 on-demand rates for one uncached answer, answering alone averaged under a cent ($0.0055), answering with pasted Exa passages about 2 cents ($0.0202), with the model's own web search about 4 to 6 cents, and with a fresh Perplexity report about 27 cents ($0.2678; the report itself averaged $0.2587). Shared by the six models answering the same question, the report's share falls near 5 cents per answer.
- **Why it matters**: The study's own per-answer costs are lower than a live app would pay for the non-search setups, because five of the six models ran them through half-price batch APIs. Web search ran at full rates.
- **Proof**: `data/spend.jsonl` (one line per paid call or batch); `data/results-extra.json`, `spend_total`; the on-demand estimates are in the write-up's Cost section

### `GS.F12` · How the answers were graded
- **Standing**: Verified (method)
- **Statement**: GPT-6.1 Terra and Gemini 4 Argon each wrote an answer key with live web search, listing must-say facts and must-not-say mistakes, and Claude Sonnet 5.5 merged them. None of the three key writers answered a test question. Each answer was graded by the two AI judges from labs other than the answering model's (Claude Opus 5.5, GPT-6.2 Sol, Gemini 4 Carbon), with links removed and the model and setup hidden. A wrong claim or covered fact counts only when both AI judges marked it. Each pair of AI judges agreed on 90% to 93% of points (Cohen's kappa 0.66 to 0.79). A sample of marks was spot-checked by hand, and no person reviewed every mark.
- **Why it matters**: AI judges favor their own lab's writing (Panickssery et al. 2024), so no lab graded itself. Agreement between AI judges does not prove a grade is right, since judges from different labs can share mistakes. Writing the keys before any answer existed gives the grades an outside anchor, though it does not validate the keys (see section 3).
- **Proof**: `data/keys.json`, `data/verdicts.json`, `judge.py`; agreement in `data/results.json`

---

## 3. What the study does not show

- **Key merging favored one lab.** The merge kept GPT-6.1 Terra's points unless Gemini 4 Argon contradicted them. Restricted to the 2,144 points both labs wrote independently, the model ranking alone holds (GPT-6.2 Sol 0.037 against Gemini 4 Carbon 0.253 wrong claims per answer) and the report's cut in wrong claims widens to 71%.
- **Some key points were weak.** A hand check of 30 frequently triggered keys (56 points) found 42 sound points. Of the other 14, 5 were out of date, 3 disputed, 1 unverified, 4 judgment calls and 1 could not be checked. Dropping the 4 clear key errors lifts the report's cut from 58% to 63%.
- **The source thread leaked in.** About 12 passage sets and about 65 web search answers cited the question's own forum thread, and so did 104 reports by a loose URL match (86 by the flag stored in the data). Without the 86 flagged reports, the report still raised coverage by 17.2 points (95% interval 15.1 to 19.4), though that set is not fully free of the thread.
- **Dates.** All context and keys date from December 3, for posts whose recorded dates are up to 93 days old. 3 Discourse threads were posted in April or May, because the collected date was the thread's auto-close date. Dropping them moves no headline by more than a point.
- **Length and wording.** Web search answers often ran past the 250-word limit, and many answers mentioned their input material in words.
- **Grading.** Pre-listed keys miss mistakes nobody listed, and no person checked every mark.
- **Scope of the intervals.** The intervals resample questions for these six models. They do not cover other models or other forums. Four business threads appeared twice.
- **The plan changed.** The study updates the November 20 plan at https://osf.io/6gyqb, and `DESIGN.md` lists every change made while building.

---

## 4. How to check or rerun the numbers

### Check the core results (no API keys)

You need Python 3, git and the `requests` package. These commands are for macOS or Linux.

```
git clone https://github.com/axioms-ai/grounding-study
cd grounding-study
git checkout --detach 92d2296
python3 -m venv venv
venv/bin/pip install requests
venv/bin/python count.py
venv/bin/python analysis_extra.py
git diff --exit-code -- data/results.json data/results-extra.json && echo MATCH
```

`count.py` rebuilds `data/results.json` from the answers, verdicts and keys, and `analysis_extra.py` rebuilds `data/results-extra.json`. Neither makes an API call. If both scripts finish without an error and the last line prints `MATCH`, those two files match the release. A few figures in this file come from analyses in the write-up instead, as their Proof lines say. We ran these steps on December 14, 2026 and both files came out byte for byte the same. The spend total in `results-extra.json` reads $373.90 because the ledger also holds the $0.47 review check.

### What each file holds

| File | Contents |
|---|---|
| `data/questions.json` | All 385 drawn questions with forum URL, domain, post date and question type |
| `data/selected.json` | The 300 questions used (the first 100 per domain with a usable key) |
| `data/keys.json` | Both labs' raw keys and the merged must-say and must-not-say points |
| `data/reports.json` | The 300 Perplexity reports, with citations and cost |
| `data/retrieval.json`, `data/arms-ce.json` | Exa results and the exact passage text for setups `C` and `E` |
| `data/answers.json` | All 9,000 answers, keyed `question|model|arm` |
| `data/verdicts.json` | All 18,000 AI judge verdicts with per-point marks (65 failed, leaving those answers with one judge) |
| `data/spend.jsonl` | One line per paid call or batch |
| `data/results.json`, `data/results-extra.json` | The published figures |
| `DESIGN.md` | The design of record and every change made while building |

### Run the study again with new answers

The paid stages need your own Anthropic, OpenAI, Google, Perplexity and Exa keys in the environment. `run.sh` lists them and runs the stages in order. The scripts are `collect.py`, `classify.py` and `draw.py` (find and draw questions), `keys.py` (answer keys), `reports.py` and `retrieve.py` (reports and passages), `answer.py` and `batches.py` (answers), `judge.py` (blind cross-lab grading), then `count.py` and `analysis_extra.py`. `gs_common.py` carries the prices and a hard spend cap, and imports the API callers from `vendor/common.py`. Expect a different result, because live web search and model outputs change. Our run cost $373.43, but check current model availability and prices before you start.

---

## 5. Questions to try

- Which setup cut wrong claims the most, and was it clearly better than retrieved passages?
- Why did unrelated passages reduce wrong claims?
- Which models gained the most from added context, and which gained nothing?
- What went wrong on question T040?
- If I care about complete shopping answers, which setup should I use?
- How do I check the study's numbers myself?
