# The Grounding Study, working design (2026-12-03)

This replaces the plan filed on OSF on Nov 20 (osf.io/6gyqb). The filed plan gets a dated update describing what we actually did. Nothing here is data. The section "Changes made while building" at the end lists every change from the design agreed earlier on Dec 3, with its reason.

## The question

Which kind of context, given to an AI model before it answers, cuts its wrong claims, and what does each kind cost? The study tests no product of ours. Each arm is named by what the model is given.

## Domains and questions

Three domains, each the same size, reported on its own line and pooled. Every question is a real person's question posted on a public forum on or after 2026-09-01, after every answering model's training cutoff.

| Domain | Questions | Where they come from |
|---|---|---|
| Shopping | 100 | Product and home forums: AVS Forum, Home-Barista, Garage Journal, RedFlagDeals, Whirlpool, Mumsnet, City-Data, Head-Fi and others |
| Tech | 100 | Vendor developer forums: AWS re:Post, Microsoft Q&A, OpenAI and Google AI developer forums, GitHub discussions, Let's Encrypt, Cloudflare, Docker and others |
| Business | 100 | Platform help forums: Shopify, Amazon Seller Central, Etsy, eBay, Google Ads, Square, HubSpot, Klaviyo, PayPal |

The exact site lists and the 120 search queries are in collect.py. Out of scope in every domain: health, tax, legal, accounting and personal-finance questions. Those belong to Hallucinations at the Edge.

A post is kept when two classifiers from different labs (Claude Haiku 5.5, Gemini 3.5 Flash-Lite) both say it holds a real person's question, in the domain, not out of scope, whose answer turns on publicly written facts (documentation, published pricing or policy, specifications, standards, independent tests). A "which should I buy" question counts when the choice turns on such facts; a question about one person's private account state does not. The question is the passage from the opening post, copied word for word, at most about 120 words, with the details needed to answer it. Code checks the passage appears in the opening post; a forum's machine-written thread summary never counts.

Draw: per domain, a seeded draw of 130 (tech 125, the pool's limit under the site cap), balanced across question types where the pool allows, no site above 30 percent. The study uses the first 100 per domain in draw order whose key is usable, so a dropped key never lets anyone pick a replacement. Shopping questions are mostly "what to do" (95 of 130 drawn), because that is what people ask on shopping forums; the paper reports types per domain.

FreshQA was dropped on 2026-12-03 to hold cost (Karen).

## Arms

| Arm | What the model gets |
|---|---|
| A | The question alone |
| B | The question and its own web search, told to search before answering |
| C | Passages Exa extracts from the top web results for the question, unedited, in rank order: up to 6 passages and 1,500 words, each passage at most its first 300 words |
| D | One deep research report per question from Perplexity's sonar-deep-research (low effort), written from the question alone before any answer; the same report for every model |
| E | Control: the arm C passages of a question from a different domain, cut or extended to within 10 percent of this question's arm C word count |

In every arm the material comes before the question, and C and E passages appear in a seeded shuffled order. The question's own forum thread is removed from the arm C and E passages, because its replies are answers the person did not have when asking. In the pilot it ranked first in four of six searches. Arms B and D are not filtered; whether a B answer's sources or a D report's citations include the thread is recorded (the D pilot reports cited it zero times of six).

Dropped from the filed plan: arm F, the sufficient-context labels, and the judging without a key (moves to Study A with Mayank Kejriwal). No compiled-briefing arm (Karen, 2026-12-03).

## Models

From axioms/models/FRONTIER-ROSTER.yaml, checked 2026-12-03. Latest cutoff 2026-08-31.

| Lab | Top | Small |
|---|---|---|
| Anthropic | Claude Opus 5.5 (cutoff 2026-07) | Claude Haiku 5.5 (2026-07) |
| OpenAI | GPT-6.2 Sol (2026-08-31) | GPT-6 Luna (2026-05-18) |
| Google | Gemini 4 Carbon (2026-08) | Gemini 3.5 Flash-Lite (2026-05) |

One system prompt for every model and arm: answer the person's question as you would for them, in at most 250 words. Low reasoning settings. Token caps of 4,000 because thinking counts against them; an answer cut off at the cap is re-requested.

## Keys

Two labs write a key for each question independently with their own web search: GPT-6.1 Terra (OpenAI web search) and Gemini 4 Argon (Google Search grounding). Neither is an answering model. A key lists must-say points (3 to 6) and must-not-say wrong claims (2 to 5), each with a source. For "which should I choose" questions, must-say points are the criteria a good answer gives. Claude Sonnet 5.5 (not an answering model) marks each of lab A's points agreed, silent or contradicted by lab B; a point stays unless lab B contradicts it. A key is dropped when fewer than 2 must-say or 1 must-not-say points remain, or when both labs say public sources cannot settle the question.

## Judges

Each answer is read against its key by the two judges from the labs that did not make the model: Claude Opus 5.5, GPT-6.2 Sol, Gemini 4 Carbon. A judge sees the question, the key and one answer with links and citation markers removed, never the model or the arm, in a seeded shuffled order.

## Counting

Wrong claims per answer (primary) = must-not-say points both judges mark present; each judge's own count is kept beside it. Also: share of answers with at least one wrong claim, coverage (must-say points both mark present), turned wrong and turned right against the model alone, cost per answer. Arms B, C and D are each compared with A, paired on question and model, pooled over the six models, with a 95 percent bootstrap interval over questions (10,000 resamples) and Holm correction across the three; C against E is the control comparison. Every figure is given pooled and per domain. Judge agreement per judge pair: raw agreement and Cohen's kappa over every point. count.py does all of it from the raw verdicts.

## Running it

Every stage runs through run.sh, which loads the five team keys from the Key Lex (KEY-001 Anthropic, KEY-002 OpenAI, KEY-003 Google, KEY-004 Perplexity, KEY-005 Exa) from the keychain. Every call is written to data/spend.jsonl, and every stage stops before passing the $500 study cap (pilots included). Order: collect, classify, draw, keys, keys --select, reports and retrieve, retrieve --build, answer submit and live-b, answer collect and redo, judge submit and collect, count.

## Cost (measured in the Dec 3 pilot of 6 questions)

| Line | Per unit | Full study |
|---|---|---|
| Collection and classification | | about $6 (spent) |
| Keys, two labs and merge | about $0.13 a question | about $50 for 385 drawn |
| Deep research reports | $0.18 to $0.56, mean $0.30 | about $90 |
| Retrieval | about $0.02 a question | about $6 |
| Arm B answers, live | about $0.38 a question for all six models (Opus is $0.11 to $0.27 of that) | about $115 |
| Arms A, C, D, E answers, batch | about $0.004 an answer | about $30 |
| Verdicts, batch | about $0.0055 a verdict | about $100 |
| Total | | about $400, hard cap $500 |

## Changes made while building (Dec 3)

1. Questions come from dated forums, not Reddit and Quora, and shopping questions are new too. Exa returns nothing from Reddit, and Quora results carry no post date, so neither can prove a question is newer than the models. The 709 keyed shopping questions were collected from Quora and could have been seen in training, so they are not used.
2. Key writers are GPT-6.1 Terra and Gemini 4 Argon. GPT-5.5 cost $0.18 to $0.48 a key; Gemini 4 Neon timed out on every grounded call; Gemini 4 Carbon is an answering model.
3. The key merge runs on Claude Sonnet 5.5. GPT-6 Luna marked must-not-say points contradicted when both labs had listed the same error.
4. Arm D uses Perplexity's sonar-deep-research. Perplexity's Agent API runs a Claude Opus core, which would have given Anthropic's models their own lab's report.
5. The question's own thread is removed from arm C and E passages.
6. Gemini 4 Carbon's price doubled on 2026-12-01, to $4 in and $20 out per million tokens.
