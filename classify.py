#!/usr/bin/env python3
"""Stage 2: keep real questions. Two classifiers from different labs (Claude Haiku 5.5, Gemini 3.5 Flash-Lite)
read each collected post. A post is kept when BOTH say: a real person asks a question, it is in the domain, it is
not a health, tax, legal, accounting or personal-finance question, and a correct answer can be checked against
public written sources. The question text is copied from the post word for word: a span is accepted only when it
appears in the post (whitespace-normalized); no model writes a question. Writes data/candidates.json.
Resumable by URL. Usage: ./run.sh classify.py [--limit N] [--workers N]"""
import argparse, json, re, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from gs_common import AG, load, save, record, price, check_cap, CapReached

CLASSIFIERS = {"claude": ("anthropic", "claude-haiku-5-5"), "gemini": ("google", "gemini-3.5-flash-lite")}
DOMAIN_DEF = {
    "tech": "software, developer tools, cloud services, APIs, operating systems, or IT administration",
    "business": "running a business on a platform or tool: payment processors, marketplaces, e-commerce platforms, ad platforms, business software plans, fees, payouts, platform policies",
    "shopping": "choosing, buying, using or caring for a consumer product",
}
SYSTEM = """You screen forum posts for a research study that needs real questions people asked. You get one post (title and text) and a domain. Return ONLY a JSON object:
{
 "is_question": true if a real person in this post asks a question they want answered. false for announcements, news, guides, articles, reviews, deal listings, product pages, job posts, or polls,
 "question": the question passage copied from the OPENING post CHARACTER FOR CHARACTER: consecutive sentences, at most about 120 words, that state the question together with the details a reader needs to answer it (the plan, product, figures or setup the person describes). It must make sense to someone who sees only this passage. "" if none,
 "in_domain": true if the question is about the domain given,
 "excluded_topic": true if the question is about health, medicine, supplements, taxes, law or legal rights, accounting, or personal finance and investing,
 "checkable": true if the facts a good answer depends on are publicly written down (official documentation, published pricing or policy pages, manufacturer specifications, standards, independent test results). A "which should I buy or choose" question counts as checkable when the right choice turns on such facts. false if the answer is purely a matter of taste, or depends on the state of the person's own account, order or device that nobody outside can see (troubleshooting one account, a late payout, a stuck order),
 "type": "number_or_limit" (a price, fee, limit, size, date or other figure), "rule_or_policy" (what is allowed, required, supported or included), or "what_to_do" (which option to choose or how to proceed)
}
Copy the question exactly as written, typos included. Never rephrase or summarize it. Some pages begin with a "Topic Summary" or text marked "Summarized with AI": that text was written by a machine, so never copy a question from it, and never treat it as the person's post."""

norm = lambda t: re.sub(r"\s+", " ", (t or "")).strip().lower()


def ask(which, post, domain):
    vendor, model = CLASSIFIERS[which]
    user = (f"Domain: {domain} ({DOMAIN_DEF[domain]})\n\nTitle: {post.get('title') or ''}\n\nPost text:\n\"\"\"\n{(post.get('text') or '')[:2500]}\n\"\"\"\n\nReturn the JSON object.")
    last = None
    for attempt in range(3):
        try:
            kw = {"max_tokens": 1500}
            if vendor == "google":
                kw["thinking"] = "low"
            r = AG.call(vendor, model, SYSTEM, user, **kw)
            v = AG.parse_json(r["text"])
            if not isinstance(v, dict) or "is_question" not in v:
                raise ValueError("shape")
            return v, price(model, r["usage"]), r["usage"]
        except Exception as e:  # noqa
            last = f"{type(e).__name__}: {str(e)[:120]}"
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(last)


def opening_post(post):
    """Title plus the opening post only: forum pages often begin with a machine-written topic summary and end
    with replies; neither is the asker's words. Threads marked '## post by' (Discourse forums) are cut to the
    first post; other pages keep their text minus any block marked 'Summarized with AI'."""
    text = post.get("text") or ""
    parts = re.split(r"\n#+\s*post by ", text, flags=re.I)
    if len(parts) >= 2:
        text = parts[1]
    elif re.search(r"summarized with ai", text, re.I):
        return None   # summary present but no post boundary: cannot tell the asker's words from the machine's
    return (post.get("title") or "") + " \n " + text


def verbatim(span, post):
    hay = opening_post(post)
    if hay is None:
        return False
    s = norm(span)
    return bool(s) and len(s) >= 15 and s in norm(hay)


def one(url, post, domain):
    out = {}
    cost = 0.0
    for w in CLASSIFIERS:
        v, c, u = ask(w, post, domain)
        out[w] = v
        cost += c
        record("classify", CLASSIFIERS[w][1], c)
    a, b = out["claude"], out["gemini"]
    agree = all([a.get("is_question") is True, b.get("is_question") is True, a.get("in_domain") is True, b.get("in_domain") is True,
                 a.get("excluded_topic") is False, b.get("excluded_topic") is False, a.get("checkable") is True, b.get("checkable") is True])
    q = None
    for w in ("claude", "gemini"):
        if verbatim(out[w].get("question", ""), post):
            q = re.sub(r"\s+", " ", out[w]["question"]).strip()
            src = w
            break
    keep = agree and q is not None
    why = None if keep else ("no verbatim question span" if agree else "classifiers did not both pass it")
    row = {"url": url, "domain": domain, "published": post.get("published"), "title": post.get("title"), "classifiers": out,
           "keep": keep, "why_dropped": why}
    if keep:
        row.update({"question": q, "question_from": src,
                    "type": a.get("type") if a.get("type") == b.get("type") else (a.get("type") + "|" + str(b.get("type")))})
    return row, cost


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    raw = load("raw-exa.json")
    posts = {}
    for v in raw["queries"].values():
        for h in v["kept"]:
            posts.setdefault(h["url"], (h, v["domain"]))
    done = load("classified.json", {})
    todo = [(u, p, d) for u, (p, d) in posts.items() if u not in done]
    if a.limit:   # a test run draws its posts at random across all three domains
        import random
        todo = random.Random(7).sample(todo, min(a.limit, len(todo)))
    print(f"{len(posts)} posts, {len(done)} classified, {len(todo)} to classify", flush=True)
    tot = 0.0
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(one, u, p, d): u for u, p, d in todo}
        n = 0
        for f in as_completed(futs):
            try:
                row, c = f.result()
            except CapReached as e:
                print("STOP", e, flush=True); break
            except Exception as e:  # noqa
                print("  ERR", futs[f][:70], str(e)[:120], flush=True); continue
            tot += c; done[row["url"]] = row; n += 1
            if n % 50 == 0:
                save("classified.json", done); check_cap(0.5)
                print(f"  {n} done, ${tot:.2f}", flush=True)
    save("classified.json", done)
    # Candidate pool: kept rows, one per distinct question text, per domain.
    seen, cands = set(), []
    for r in done.values():
        if r["keep"] and norm(r["question"]) not in seen:
            seen.add(norm(r["question"])); cands.append({k: r[k] for k in ("url", "domain", "published", "title", "question", "type", "question_from")})
    save("candidates.json", cands)
    by = {}
    for c in cands:
        by[c["domain"]] = by.get(c["domain"], 0) + 1
    drops = {}
    for r in done.values():
        if not r["keep"]:
            drops[r["why_dropped"]] = drops.get(r["why_dropped"], 0) + 1
    print(f"candidates by domain: {by}; dropped: {drops}; this run ${tot:.2f}", flush=True)


if __name__ == "__main__":
    main()
