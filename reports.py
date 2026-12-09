#!/usr/bin/env python3
"""Stage 5a: arm D material. One deep research report per question from Perplexity's sonar-deep-research, a
Perplexity model (the Perplexity Agent API runs a Claude Opus core, which would hand Anthropic's lab its own
report, so it is not used). The report is written from the question alone, before any answer exists, and the
same report goes to every model. Whether the question's own forum thread is among the report's sources is
recorded. Resumable by qid. Usage: ./run.sh reports.py [--limit N] [--effort low|medium|high]"""
import argparse, json, os, time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from gs_common import load, save, record, check_cap, CapReached

MODEL = "sonar-deep-research"
# Perplexity list prices (research engine price table): $2/M input, $8/M output, $2/M citation tokens,
# $3/M reasoning tokens, $5 per 1,000 searches. Used only when the response carries no cost of its own.
P_IN, P_OUT, P_CIT, P_REA, P_SEARCH = 2.0, 8.0, 2.0, 3.0, 5.0
PROMPT = ("Write a research report that answers the question below for the person who asked it. Cover the facts the "
          "answer depends on, with dates where they can change, and cite your sources.\n\nQuestion: {q}")


def cost_of(d):
    u = d.get("usage") or {}
    c = (u.get("cost") or {}).get("total_cost")
    if c is not None:
        return float(c), "reported"
    est = (u.get("prompt_tokens", 0) * P_IN + u.get("completion_tokens", 0) * P_OUT + u.get("citation_tokens", 0) * P_CIT +
           u.get("reasoning_tokens", 0) * P_REA) / 1e6 + u.get("num_search_queries", 0) * P_SEARCH / 1000
    return est, "estimated"


def one(q, effort):
    check_cap(3.0)
    body = {"model": MODEL, "messages": [{"role": "user", "content": PROMPT.format(q=q["question"])}], "reasoning_effort": effort}
    last = None
    for attempt in range(3):
        t0 = time.time()
        r = requests.post("https://api.perplexity.ai/chat/completions", headers={"Authorization": "Bearer " + os.environ["PERPLEXITY_API_KEY"]},
                          json=body, timeout=900)
        if r.status_code == 200:
            d = r.json()
            usd, basis = cost_of(d)
            record("reports", MODEL, usd, qid=q["qid"], basis=basis, attempt=attempt)   # paid even if the report is thin
            text = d["choices"][0]["message"]["content"] or ""
            if "</think>" in text:   # the model's visible reasoning block is not part of the report
                text = text.split("</think>", 1)[1].strip()
            if len(text.split()) < 300:
                last = f"thin report ({len(text.split())} words)"; time.sleep(10); continue
            cites = d.get("citations") or [x.get("url") for x in (d.get("search_results") or [])]
            return {"qid": q["qid"], "report": text, "words": len(text.split()), "citations": cites,
                    "cites_source_thread": any(q["url"].split("?")[0].rstrip("/") in (c or "") for c in cites),
                    "usd": usd, "usd_basis": basis, "secs": round(time.time() - t0, 1), "effort": effort, "usage": d.get("usage")}
        last = f"HTTP {r.status_code}: {r.text[:200]}"
        time.sleep(20 * (attempt + 1))
    raise RuntimeError(last)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--effort", default="low", choices=["low", "medium", "high"]); ap.add_argument("--all-drawn", action="store_true", help="also build reports for drawn questions not in the study")
    a = ap.parse_args()
    qs = load("questions.json")
    if not a.all_drawn:   # default: only the study's questions (selected.json from keys.py --select)
        sel = load("selected.json")
        if sel is None:
            raise SystemExit("no selected.json yet: run keys.py --select first")
        sel = set(sel)
        qs = [q for q in qs if q["qid"] in sel]
    have = load("reports.json", {})
    todo = [q for q in qs if q["qid"] not in have]
    if a.limit:
        todo = todo[:a.limit]
    print(f"{len(todo)} reports to build ({a.effort})", flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = {ex.submit(one, q, a.effort): q["qid"] for q in todo}
        for f in as_completed(futs):
            try:
                rep = f.result()
            except CapReached as e:
                print("STOP", e, flush=True); break
            except Exception as e:  # noqa
                print("  ERR", futs[f], str(e)[:160], flush=True); continue
            have[rep["qid"]] = rep; save("reports.json", have)
            print(f"  {rep['qid']} {rep['words']} words, {len(rep['citations'])} sources, ${rep['usd']:.3f} ({rep['usd_basis']}), {rep['secs']}s", flush=True)
    print(f"reports on file {len(have)}", flush=True)


if __name__ == "__main__":
    main()
