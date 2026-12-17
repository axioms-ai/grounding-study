# Grounding Study: data, scripts and the design

What kinds of context help AI give better, more accurate answers? We gave six AI models 300 real shopping, tech and business questions, posted on public forums, 297 of them after the models' training cutoffs, and had each model answer every question five ways. This repository holds every file behind that study, so anyone can check every number and run the same method again.

- **The write-up:** https://axioms.ai/research/grounding-study/
- **Author:** Karen Spinner, Head of Applied AI Research, Axioms.ai
- **Run date:** December 3, 2026 (questions posted September 1 to December 3, 2026)
- **Summary for AI assistants:** `grounding-study-for-ai.md`, every finding with its figures, caveats and source file. Paste it into an AI chat or give an agent its link before asking about the study.
- **Design of record:** `DESIGN.md`, which also lists every change made while building. It updates the plan filed on November 20 at https://osf.io/6gyqb.

## What we tested

| Setup | What the answering model received |
|---|---|
| The question alone (closed-book) | Only the forum question and a 250-word answer limit |
| Native web search (each lab's built-in search tool) | The question and each lab's web search tool and an instruction to search before answering; the model chose its own queries |
| RAG (Exa-retrieved passages in the prompt) | Up to 6 unedited passages (at most 1,500 words) that Exa extracted from the top web results, with the question's own forum thread filtered out by URL (about 12 passage sets still included it) |
| Deep research report in the prompt | One Perplexity sonar-deep-research report per question (low effort), written from the question alone; every model got the same report |
| Off-topic RAG control | The retrieved passages of a question from a different domain, trimmed to within 10 percent of this question's passage length |

The six answering models are Claude Opus 5.5 and Claude Haiku 5.5 (Anthropic), GPT-6.2 Sol and GPT-6 Luna (OpenAI), and Gemini 4 Carbon and Gemini 3.5 Flash-Lite (Google). In the data files they appear as `opus55`, `haiku55`, `sol62`, `luna6`, `carbon4` and `flashlite35`. The setups appear as arms `A` to `E`, in the order of the table above.

GPT-6.1 Terra and Gemini 4 Argon each wrote an answer key with live web search, and Claude Sonnet 5.5 merged the two keys. A key lists must-say points (facts a good answer states) and must-not-say points (wrong claims). Each answer was judged against its key by the two judges from the labs that did not make the answering model (Claude Opus 5.5, GPT-6.2 Sol, Gemini 4 Carbon), with links removed and the model and setup hidden. A wrong claim or a covered fact counts only when both judges mark it.

## Files

| Path | What it holds |
|---|---|
| `data/questions.json` | All 385 drawn questions: id, draw order, forum URL, domain, post date, thread title, the question text copied from the opening post, and the question type from two classifiers |
| `data/selected.json` | The ids of the 300 questions used (the first 100 per domain in draw order with a usable key) |
| `data/keys.json` | Both labs' raw keys (`lab_a`, `lab_b`), the merged must-say and must-not-say points with agreement tags, and whether the key was usable, for all 385 drawn questions |
| `data/reports.json` | The 300 Perplexity reports, with word counts, citations, cost, and whether a report cited the question's own forum thread |
| `data/retrieval.json` | The ranked Exa results for each question and which result was the question's own thread (removed) |
| `data/arms-ce.json` | The exact passage text given in the RAG and off-topic RAG control setups, with word counts and the donor question for each off-topic set |
| `data/answers.json` | All 9,000 answers, keyed `question|model|arm`, with token usage, cost, searches made, and stop reason |
| `data/verdicts.json` | All 18,000 judge verdicts, keyed `question|model|arm|judge`, with the per-point marks and the judge's note. Verdicts with an error are the single-judge exclusions |
| `data/spend.jsonl` | One line per paid call or batch, for every stage of the study |
| `data/results.json`, `data/results-extra.json` | The core figures: each setup's results and its comparison with answering alone, built by `count.py` and `analysis_extra.py` |
| `data/literature.json` | Our notes on the published studies the write-up compares with |
| `grounding-study-for-ai.md` | The findings written for AI assistants, with their standings, limits and the steps to check them |
| `DESIGN.md` | The design of record and the list of changes made while building |
| `collect.py`, `classify.py`, `draw.py` | Finding forum questions, classifying them, and the seeded draw |
| `keys.py` | Writing and merging the answer keys |
| `reports.py`, `retrieve.py` | The deep research reports and the RAG and off-topic control passages |
| `answer.py`, `batches.py` | Getting the answers (live calls and batch APIs) |
| `judge.py` | The blind cross-lab judging |
| `count.py`, `analysis_extra.py` | All counting and statistics. These make no API calls |
| `gs_common.py`, `vendor/common.py` | Shared prices, the spend cap and the API callers |

## Check the numbers

`count.py` and `analysis_extra.py` need Python 3 with `requests` installed, and no API keys.

```
python3 count.py
python3 analysis_extra.py
```

`count.py` rebuilds `data/results.json` byte for byte from the answers, verdicts and keys. `analysis_extra.py` rebuilds `data/results-extra.json`. Its spend total reads the whole ledger, which includes a $0.47 review check made after the study ran, so it shows $373.90 against the study's $373.43.

Running the paid stages again needs your own Anthropic, OpenAI, Google, Perplexity and Exa keys in the environment (see `run.sh`), and new answers will differ from ours because native web search results and model outputs change.

## Notes

- The question text is copied word for word from public forum posts, and each question links to its thread. The passages and reports quote public web pages.
- Some passages, reports and answers contain example tokens and email addresses copied from public documentation pages. None is ours, and none is a working credential.
- `reports.json` flags 86 reports with `cites_source_thread`, and `results.json` repeats that count. A later check that matched thread URLs more loosely found 104 reports citing the question's own forum thread, and the write-up uses 104. The flag in the data is left as the study recorded it.
- `results-extra.json` key `without_reports_citing_thread` repeats the coverage and wrong-claim comparisons against answering alone on the 214 questions whose report does not carry that flag. It was added after a review of the write-up, from the same files, with no new API calls.
- `verdicts.json` holds 18,000 verdicts. 65 failed because the judge returned a must-not-say list of the wrong length (`ok` is false), so those 65 answers have one judge and are left out of the two-judge counts.
- `vendor/common.py` is the API helper shared with our earlier Agent Grounding Study, copied unchanged. In this copy `gs_common.py` imports it from `vendor/`.

## License

Data and documents are CC BY 4.0, credit "Grounding Study, Axioms.ai (2026)". Scripts are MIT. See `LICENSE`.
