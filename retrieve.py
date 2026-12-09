#!/usr/bin/env python3
"""Stage 5b: arms C and E material. Arm C is standard retrieval: Exa web search on the question text, the
query-relevant passages Exa extracts from the top pages, unedited, in rank order, up to 6 passages and 1,500
words. Arm E is the control: the arm C passages of a different question from a different domain (a seeded
random donor; one donor can serve more than one question), cut or extended from that question's further-ranked passages so its word count is within 10
percent of this question's arm C. No passage is written or reworded; a passage longer than 300 words keeps its
first 300. The question's own forum thread is removed from the results (its replies are answers the asker did not
have when asking). Usage: ./run.sh retrieve.py [--limit N] then --build"""
import argparse, json, os, random, re, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from gs_common import load, save, record, check_cap, CapReached

MAX_PASSAGES, MAX_WORDS, POOL, PASSAGE_WORDS = 6, 1500, 14, 300
SEED = 20261204


def search(q):
    body = {"query": q["question"], "type": "auto", "numResults": POOL,
            "contents": {"highlights": {"numSentences": 6, "highlightsPerUrl": 1, "query": q["question"]}}}
    for attempt in range(4):
        r = requests.post("https://api.exa.ai/search", headers={"x-api-key": os.environ["EXA_API_KEY"]}, json=body, timeout=90)
        if r.status_code == 200:
            return r.json()
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"exa HTTP {r.status_code}: {r.text[:200]}")


def thread_key(u):
    u = re.sub(r"[?#].*$", "", u or "").rstrip("/")
    return re.sub(r"/\d+$", "", u).lower()   # Discourse page suffix: /t/slug/123/2 is the same thread as /t/slug/123


def same_thread(a, b):
    a, b = thread_key(a), thread_key(b)
    return bool(a and b) and (a.startswith(b) or b.startswith(a))


def one(q):
    check_cap(0.1)
    d = search(q)
    usd = float((d.get("costDollars") or {}).get("total") or 0)
    record("retrieve", "exa", usd, qid=q["qid"])
    ranked, dropped = [], 0
    for x in d.get("results", []):
        if same_thread(x.get("url"), q["url"]):
            dropped += 1   # the question's own thread holds replies the asker did not have yet
            continue
        for h in x.get("highlights") or []:
            w = re.sub(r"\s+", " ", h).strip().split()
            if len(w) >= 20:
                ranked.append({"url": x.get("url"), "title": x.get("title"), "published": x.get("publishedDate"),
                               "text": " ".join(w[:PASSAGE_WORDS]), "cut": len(w) > PASSAGE_WORDS})
    return {"qid": q["qid"], "ranked": ranked, "usd": usd, "source_thread_removed": dropped}


def take(ranked, max_words, max_n=None):
    out, n = [], 0
    for p in ranked:
        if max_n and len(out) >= max_n:
            break
        w = len(p["text"].split())
        if n + w > max_words:
            break
        out.append(p); n += w
    return out, n


def fit(ranked, target):
    """Passages in rank order until the count is within 10 percent of target; the last one is cut at a word."""
    lo, hi = int(0.9 * target), int(1.1 * target)
    out, n = [], 0
    for p in ranked:
        w = p["text"].split()
        if n + len(w) <= hi:
            out.append(p); n += len(w)
        else:
            keep = hi - n
            if keep > 0 and n < lo:
                out.append({**p, "text": " ".join(w[:keep]), "cut": True}); n += keep
            break
        if n >= lo:
            break
    return out, n


def build():
    qs = {q["qid"]: q for q in load("questions.json")}
    sel = load("selected.json") or list(qs)
    ret = load("retrieval.json", {})
    arms = {}
    for qid in sel:
        c, n = take(ret[qid]["ranked"], MAX_WORDS, MAX_PASSAGES)
        arms[qid] = {"C": c, "C_words": n}
    rng = random.Random(SEED)
    for qid in sel:
        donors = [d for d in sel if qs[d]["domain"] != qs[qid]["domain"]]
        rng.shuffle(donors)
        for d in donors:
            e, n = fit(ret[d]["ranked"], arms[qid]["C_words"])
            if arms[qid]["C_words"] == 0 or abs(n - arms[qid]["C_words"]) <= 0.1 * arms[qid]["C_words"]:
                arms[qid].update({"E": e, "E_words": n, "E_donor": d}); break
        else:
            arms[qid].update({"E": [], "E_words": 0, "E_donor": None, "E_shortfall": True})
    order = random.Random(SEED + 1)
    for v in arms.values():   # passages are shown in a seeded shuffled order
        for k in ("C", "E"):
            order.shuffle(v[k])
    save("arms-ce.json", arms)
    short = [q for q, v in arms.items() if v.get("E_shortfall") or v["C_words"] == 0]
    print(f"arms C and E built for {len(arms)} questions; empty C or no E match: {short}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--build", action="store_true")
    a = ap.parse_args()
    if a.build:
        return build()
    qs = load("questions.json")
    sel = load("selected.json")
    if sel:
        qs = [q for q in qs if q["qid"] in set(sel)]
    have = load("retrieval.json", {})
    todo = [q for q in qs if q["qid"] not in have][: a.limit or None]
    print(f"{len(todo)} retrievals to run", flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(one, q): q["qid"] for q in todo}
        for f in as_completed(futs):
            try:
                r = f.result()
            except CapReached as e:
                print("STOP", e, flush=True); break
            except Exception as e:  # noqa
                print("  ERR", futs[f], str(e)[:160], flush=True); continue
            have[r["qid"]] = r; save("retrieval.json", have)
    print(f"retrievals on file {len(have)}", flush=True)


if __name__ == "__main__":
    main()
