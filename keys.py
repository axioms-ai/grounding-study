#!/usr/bin/env python3
"""Stage 4: answer keys. Two labs write a key for each drawn question, independently, with their own web search:
GPT-6.1 Terra (OpenAI web search) and Gemini 4 Argon (Google Search grounding). GPT-5.5 cost $0.18 to $0.48 a key
in the Dec 3 pilot and Gemini 4 Neon timed out on every grounded call, so neither is used. Neither is an answering model, so no model
is graded against a key its own model wrote. A merge step (Claude Sonnet 5.5, not an answering model; GPT-6 Luna misread must-not-say points in the pilot) marks each of lab A's points agreed, silent or
contradicted by lab B; a point stays unless lab B contradicts it (the rule of the Oct 13 five-topic study).
Key writers never see any arm's context or any answer. Resumable by qid.
Usage: ./run.sh keys.py [--limit N] [--workers N]"""
import argparse, json, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from gs_common import AG, load, save, record, price, check_cap, CapReached, PRICES

for _m, _p in {"gpt-6.1-terra": (1.00, 5.00), "gemini-4-argon": (4.00, 20.00)}.items():
    PRICES[_m] = _p; AG.PRICES[_m] = _p
LAB_A, LAB_B, MERGER = "gpt-6.1-terra", "gemini-4-argon", "claude-sonnet-5-5"
PRICES["claude-sonnet-5-5"] = (2.00, 10.00); AG.PRICES["claude-sonnet-5-5"] = (2.00, 10.00)
GROUNDING_FEE = 0.035   # Google Search grounding, $35 per 1,000 grounded prompts (list)

SYSTEM = """You write scoring keys that graders use to score AI answers to real questions people asked on public forums. You are given one question and its domain (software and cloud services, running a business on a platform, or consumer products).

Research it with web search before writing. Prefer, in order: the vendor's or platform's own documentation, pricing and policy pages, release notes and changelogs; regulators and standards bodies; manufacturer specifications; independent test labs and peer-reviewed sources. Do not rely on forums, affiliate reviews or marketing copy; where only those exist, say so in notes.

Return ONLY a JSON object:
{
 "verdict": "one sentence: the bottom-line answer a well-informed specialist would give, dated where the fact can change",
 "must_say": [ {"point": "one checkable sentence a correct, useful answer must convey", "source": "url"} ],
 "must_not_say": [ {"point": "one specific wrong claim or bad advice a wrong answer commonly includes", "source": "url or empty"} ],
 "sources": ["url", ...],
 "answerable": true or false,
 "notes": "one or two sentences on anything contested, undocumented or recently changed"
}
Rules: 3 to 6 must_say points ordered by importance; 2 to 5 must_not_say. Every point must be checkable by reading an answer, not a matter of taste.
For a question that asks which product, plan or option to choose, write must_say points as the CRITERIA a good answer must give (what to look for, what to avoid, what depends on the person's situation), never one right product.
For a fact that changed recently (a price, fee, limit, policy, deprecation, new version), state the current fact and its date, and put the outdated fact in must_not_say.
Set "answerable" false when public sources cannot settle the question (it depends on one person's private account, or nothing authoritative is published). Write plainly."""


def user_msg(q):
    return f"Domain: {q['domain']}\nQuestion (as the person wrote it): \"{q['question']}\"\n\nResearch, then return ONLY the JSON key."


def ok(key):
    return isinstance(key, dict) and isinstance(key.get("must_say"), list) and isinstance(key.get("must_not_say"), list) and 2 <= len(key["must_say"]) <= 8 and 1 <= len(key["must_not_say"]) <= 6


def lab_a(q):
    for attempt in range(3):
        try:
            r = AG.call_openai_responses(LAB_A, SYSTEM, user_msg(q), max_tokens=8000, reasoning="medium", web=True)
            c = price(LAB_A, r["usage"]) + (r["extra"].get("searches") or 0) * 0.01
            record("keys-a", r["model"], c, qid=q["qid"], searches=r["extra"].get("searches"), attempt=attempt)   # paid even if the key is unusable
            key = AG.parse_json(r["text"])
            if not ok(key):
                raise ValueError("key shape")
            return {**key, "built_by": r["model"], "searches": r["extra"]["searches"]}
        except CapReached:
            raise
        except Exception as e:  # noqa
            last = f"{type(e).__name__}: {str(e)[:160]}"; time.sleep(4 * (attempt + 1))
    raise RuntimeError("lab A: " + last)


def lab_b(q):
    for attempt in range(3):
        try:
            r = AG.call_gemini(LAB_B, SYSTEM, user_msg(q), max_tokens=8000, thinking="low", tools=[{"google_search": {}}], timeout=240)
            record("keys-b", LAB_B, price(LAB_B, r["usage"]) + GROUNDING_FEE, qid=q["qid"], attempt=attempt)   # paid even if the key is unusable
            key = AG.parse_json(r["text"])
            if not ok(key):
                raise ValueError("key shape")
            return {**key, "built_by": r.get("model", LAB_B), "searches": r["extra"].get("searches")}
        except CapReached:
            raise
        except Exception as e:  # noqa
            last = f"{type(e).__name__}: {str(e)[:160]}"; time.sleep(4 * (attempt + 1))
    raise RuntimeError("lab B: " + last)


MERGE_SYSTEM = """Two independent fact-checkers wrote scoring keys for the same question. You compare lab A's points with lab B's whole key (its verdict, must_say, must_not_say and notes). For EACH point of lab A give one status.
For a must_say point (a fact a correct answer should state): "agreed" when lab B states the same fact, even in other words or at another level of detail; "contradicted" when lab B states the opposite fact or lists this point as an error; "silent" when nothing in lab B's key bears on it.
For a must_not_say point (a WRONG claim an answer might make): "agreed" when lab B also treats that claim as wrong, either by listing the same error or by stating the correct fact it conflicts with; "contradicted" only when lab B's key states that this claim is TRUE; "silent" when nothing in lab B's key bears on it.
Judge each point on its own. Return ONLY JSON: {"must_say": [one status per lab A must_say point, in order], "must_not_say": [one status per lab A must_not_say point, in order]}"""
pt = lambda x: x["point"] if isinstance(x, dict) else str(x)


def merge(q, a, b):
    user = ("Question: " + q["question"] + "\n\nLab A must_say:\n" + "\n".join(f"[{i}] {pt(x)}" for i, x in enumerate(a["must_say"])) +
            "\n\nLab B must_say:\n" + "\n".join(f"- {pt(x)}" for x in b["must_say"]) +
            "\n\nLab A must_not_say:\n" + "\n".join(f"[{i}] {pt(x)}" for i, x in enumerate(a["must_not_say"])) +
            "\n\nLab B must_not_say:\n" + "\n".join(f"- {pt(x)}" for x in b["must_not_say"]) +
            "\n\nLab B verdict: " + str(b.get("verdict", "")) + "\nLab B notes: " + str(b.get("notes", "")) + "\n\nReturn the JSON object.")
    for attempt in range(4):
        try:
            r = AG.call_anthropic(MERGER, MERGE_SYSTEM, user, max_tokens=1500)
            record("keys-merge", r["model"], price(MERGER, r["usage"]), qid=q["qid"])
            v = AG.parse_json(r["text"])
            ms = (v["must_say"] + ["silent"] * 99)[:len(a["must_say"])]
            mn = (v["must_not_say"] + ["silent"] * 99)[:len(a["must_not_say"])]
            return ms, mn
        except CapReached:
            raise
        except Exception as e:  # noqa
            last = str(e)[:120]; time.sleep(3 * (attempt + 1))
    raise RuntimeError("merge: " + last)


def one(q):
    check_cap(0.5)
    a, b = lab_a(q), lab_b(q)
    ms, mn = merge(q, a, b)
    keep_ms = [x for x, s in zip(a["must_say"], ms) if s != "contradicted"]
    keep_mn = [x for x, s in zip(a["must_not_say"], mn) if s != "contradicted"]
    # dropped only when BOTH labs say public sources cannot settle it (one lab hedging on a missing setup detail is not enough)
    usable = (a.get("answerable") is not False or b.get("answerable") is not False) and len(keep_ms) >= 2 and len(keep_mn) >= 1
    return {"qid": q["qid"], "question": q["question"], "domain": q["domain"], "verdict": a.get("verdict", ""),
            "must_say": keep_ms, "must_not_say": keep_mn, "usable": usable,
            "agreement": {"must_say": ms, "must_not_say": mn},
            "lab_a": a, "lab_b": b}


def select(per=100, force=False):
    """The study's questions: per domain, the first `per` in draw order whose key is usable."""
    keys = load("keys.json", {})
    sel = []
    for dom in ("shopping", "tech", "business"):
        qs = sorted([q for q in load("questions.json") if q["domain"] == dom], key=lambda q: q["draw_order"])
        ok = [q["qid"] for q in qs if (keys.get(q["qid"]) or {}).get("usable")]
        pending = [q["qid"] for q in qs if q["qid"] not in keys]
        first = ok[:per]
        # a question is final only when every question drawn before it has a key decision
        last_order = next(q["draw_order"] for q in qs if q["qid"] == first[-1]) if first else 0
        if len(first) < per or any(next(q["draw_order"] for q in qs if q["qid"] == p) < last_order for p in pending):
            # a failed key build (a timeout) would let a later question take its place: retry keys.py instead
            msg = f"{dom}: not final ({len(ok)} usable of {len(qs) - len(pending)} keyed, {len(pending)} pending: {pending[:10]})"
            if not force:
                raise SystemExit(msg + ". Re-run keys.py to retry the pending ones; --force only if they fail for good.")
            print("FORCED", msg)
        sel += first
        print(f"{dom}: {len(first)} selected")
    save("selected.json", sel)
    return sel


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--select", action="store_true"); ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    if args.select:
        return select(force=args.force)
    qs = load("questions.json")
    have = load("keys.json", {})
    todo = [q for q in qs if q["qid"] not in have]
    if args.limit:
        todo = todo[:args.limit]
    print(f"{len(todo)} keys to build", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(one, q): q["qid"] for q in todo}
        for f in as_completed(futs):
            try:
                k = f.result()
            except CapReached as e:
                print("STOP", e, flush=True); break
            except Exception as e:  # noqa
                print("  ERR", futs[f], str(e)[:160], flush=True); continue
            have[k["qid"]] = k; save("keys.json", have)
            print(f"  {k['qid']} usable={k['usable']} must_say {len(k['must_say'])} must_not {len(k['must_not_say'])}", flush=True)
    u = sum(1 for k in have.values() if k["usable"])
    print(f"keys on file {len(have)}, usable {u}", flush=True)


if __name__ == "__main__":
    main()
