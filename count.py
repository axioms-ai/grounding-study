#!/usr/bin/env python3
"""Stage 8: count. One script from the raw verdicts. Per answer: wrong claims = must-not-say points BOTH judges
mark present (each judge's own count is kept beside it); coverage = share of must-say points both mark present.
Each context arm (B, C, D) is compared with the model alone (A), paired on question and model, pooled across the
six models, with a 95 percent bootstrap interval over questions (10,000 resamples) and Holm correction across the
three. Arm C against arm E is the control comparison. Every figure is also given per domain. Writes
data/results.json. Usage: ./run.sh count.py"""
import json, random, statistics as st, collections
from gs_common import load, save
from answer import MODELS

ARMS = ["A", "B", "C", "D", "E"]
B_RESAMPLES, SEED = 10000, 20261206


def per_answer(keys, verdicts):
    by = collections.defaultdict(dict)
    for cid, v in verdicts.items():
        if v.get("ok"):
            by[v["answer"]][v["judge"]] = v
    rows = {}
    for aid, js in by.items():
        qid, model, arm = aid.split("|")
        k = keys[qid]
        if len(js) == 2:
            a, b = js.values()
            wrong = sum(x and y for x, y in zip(a["must_not_say"], b["must_not_say"]))
            cov = sum(x and y for x, y in zip(a["must_say"], b["must_say"])) / len(k["must_say"])
            each = {j: sum(v["must_not_say"]) for j, v in js.items()}
            rows[aid] = {"qid": qid, "model": model, "arm": arm, "wrong": wrong, "any_wrong": wrong > 0, "coverage": cov, "judges": 2, "wrong_by_judge": each}
        elif len(js) == 1:   # a verdict lost after retries: counted from the other judge, flagged
            v = list(js.values())[0]
            rows[aid] = {"qid": qid, "model": model, "arm": arm, "wrong": sum(v["must_not_say"]), "any_wrong": sum(v["must_not_say"]) > 0,
                         "coverage": sum(v["must_say"]) / len(k["must_say"]), "judges": 1, "wrong_by_judge": {v["judge"]: sum(v["must_not_say"])}}
    return rows


def paired(rows, arm, base, qids, single=False):
    """Per question: mean over models of (arm - base) wrong claims. Returns the per-question differences.
    Answers read by only one judge are left out unless single=True (the sensitivity line): one judge's count is
    never below the both-judges count, so mixing them in would bias the estimand."""
    d = {}
    for q in qids:
        diffs = []
        for m in MODELS:
            x, y = rows.get(f"{q}|{m}|{arm}"), rows.get(f"{q}|{m}|{base}")
            if x and y and (single or (x["judges"] == 2 and y["judges"] == 2)):
                diffs.append(x["wrong"] - y["wrong"])
        if diffs:
            d[q] = st.mean(diffs)
    return d


def boot(d, rng):
    vals = list(d.values())
    if not vals:
        return None
    means = sorted(st.mean(rng.choices(vals, k=len(vals))) for _ in range(B_RESAMPLES))
    return {"diff": st.mean(vals), "lo": means[int(0.025 * B_RESAMPLES)], "hi": means[int(0.975 * B_RESAMPLES) - 1], "n_questions": len(vals),
            "p_two_sided": min(1.0, 2 * min(sum(m <= 0 for m in means), sum(m >= 0 for m in means)) / B_RESAMPLES)}


def holm(results):
    order = sorted(results, key=lambda k: results[k]["p_two_sided"])
    m, prev = len(order), 0.0
    for i, k in enumerate(order):
        adj = min(1.0, max(prev, (m - i) * results[k]["p_two_sided"]))
        results[k]["p_holm"] = adj; prev = adj


def verdict(r):
    if r["hi"] < 0 and r.get("p_holm", 1) < 0.05:
        return "fewer wrong claims"
    if r["lo"] > 0 and r.get("p_holm", 1) < 0.05:
        return "more wrong claims"
    return "no clear difference"


def kappa(a, b):
    n = len(a)
    if not n:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pa, pb = sum(a) / n, sum(b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return {"agreement": round(po, 4), "kappa": round((po - pe) / (1 - pe), 4) if pe < 1 else None, "points": n}


def main():
    keys, verdicts, answers = load("keys.json"), load("verdicts.json"), load("answers.json")
    sel = load("selected.json")
    qs = {q["qid"]: q for q in load("questions.json")}
    rows = per_answer(keys, verdicts)
    rng = random.Random(SEED)
    out = {"answers_counted": len(rows), "one_judge_only": sum(r["judges"] == 1 for r in rows.values()), "by_scope": {}}
    for scope in ["all", "shopping", "tech", "business"]:
        qids = [q for q in sel if scope == "all" or qs[q]["domain"] == scope]
        primary = {arm: boot(paired(rows, arm, "A", qids), rng) for arm in ("B", "C", "D")}
        primary = {k: v for k, v in primary.items() if v}
        holm(primary)
        for v in primary.values():
            v["result"] = verdict(v)
        control = {"C_vs_E": boot(paired(rows, "C", "E", qids), rng)}
        sens = {f"{arm}_vs_A_with_one_judge_answers": boot(paired(rows, arm, "A", qids, single=True), rng) for arm in ("B", "C", "D")}
        reps_ = load("reports.json", {})
        clean_d = [q for q in qids if not (reps_.get(q) or {}).get("cites_source_thread")]
        sens["D_vs_A_without_reports_citing_the_source_thread"] = boot(paired(rows, "D", "A", clean_d), rng)
        sens["D_reports_citing_the_source_thread"] = len(qids) - len(clean_d)
        table = {}
        for arm in ARMS:
            one_judge = sum(1 for r in rows.values() if r["arm"] == arm and r["qid"] in set(qids) and r["judges"] == 1)
            rs = [r for r in rows.values() if r["arm"] == arm and r["qid"] in set(qids) and r["judges"] == 2]
            if not rs:
                continue
            alone = {(r["qid"], r["model"]): r for r in rows.values() if r["arm"] == "A" and r["qid"] in set(qids) and r["judges"] == 2}
            clean = [r for r in rs if alone.get((r["qid"], r["model"])) and not alone[(r["qid"], r["model"])]["any_wrong"]]
            dirty = [r for r in rs if alone.get((r["qid"], r["model"])) and alone[(r["qid"], r["model"])]["any_wrong"]]
            cost = [answers[f"{r['qid']}|{r['model']}|{arm}"].get("usd") or 0 for r in rs if f"{r['qid']}|{r['model']}|{arm}" in answers]
            table[arm] = {"answers": len(rs), "left_out_one_judge": one_judge, "wrong_per_answer": round(st.mean(r["wrong"] for r in rs), 4),
                          "share_with_a_wrong_claim": round(st.mean(r["any_wrong"] for r in rs), 4),
                          "coverage": round(st.mean(r["coverage"] for r in rs), 4),
                          "turned_wrong": round(st.mean(r["any_wrong"] for r in clean), 4) if clean and arm != "A" else None,
                          "turned_right": round(st.mean(not r["any_wrong"] for r in dirty), 4) if dirty and arm != "A" else None,
                          "answer_cost_usd": round(st.mean(cost), 5) if cost else None}
        out["by_scope"][scope] = {"questions": len(qids), "arms": table, "primary_vs_alone": primary, "control": control, "sensitivity": sens}
    # Completeness: every expected answer, per arm and model, against what was counted with two judges
    comp = {}
    for arm in ARMS:
        for m in MODELS:
            exp = [f"{q}|{m}|{arm}" for q in sel]
            comp[f"{arm}|{m}"] = {"expected": len(exp), "answer_on_file": sum(bool((answers.get(i) or {}).get("text")) for i in exp),
                                  "two_judges": sum(i in rows and rows[i]["judges"] == 2 for i in exp), "one_judge": sum(i in rows and rows[i]["judges"] == 1 for i in exp)}
    out["completeness"] = comp
    short = {k: v for k, v in comp.items() if v["two_judges"] < v["expected"]}
    if short:
        print(f"INCOMPLETE: {len(short)} arm-model cells short of two-judge verdicts, e.g. {dict(list(short.items())[:4])}")
    b = [v for k, v in answers.items() if k.endswith("|B") and v.get("text") and k.split("|")[0] in set(sel)]
    out["arm_B_answers_with_no_search"] = {"count": sum(1 for v in b if not v.get("searches")), "of": len(b),
                                           "note": "Gemini reports grounding queries; zero can also mean the caller saw none"}
    # Judge agreement on every point both judges read, per judge pair
    by = collections.defaultdict(dict)
    for v in verdicts.values():
        if v.get("ok"):
            by[v["answer"]][v["judge"]] = v
    pairs = collections.defaultdict(lambda: ([], []))
    for js in by.values():
        if len(js) == 2:
            (j1, a), (j2, b) = sorted(js.items())
            pa, pb = pairs[f"{j1}-{j2}"]
            pa += a["must_say"] + a["must_not_say"]; pb += b["must_say"] + b["must_not_say"]
    out["judge_agreement"] = {k: kappa(*v) for k, v in pairs.items()}
    reps = load("reports.json", {})
    out["report_cost_per_question_usd"] = round(st.mean(r["usd"] for q, r in reps.items() if q in set(sel)), 4) if reps else None
    save("results.json", out)
    for scope, r in out["by_scope"].items():
        print(f"== {scope} ({r['questions']} questions)")
        for arm, t in r["arms"].items():
            print(f"   {arm}: wrong/answer {t['wrong_per_answer']}, any wrong {t['share_with_a_wrong_claim']}, coverage {t['coverage']}, cost ${t['answer_cost_usd']}")
        for arm, p in r["primary_vs_alone"].items():
            print(f"   {arm} vs A: {p['diff']:+.3f} [{p['lo']:+.3f}, {p['hi']:+.3f}] Holm p {p['p_holm']:.3f} -> {p['result']}")
    print("judge agreement:", out["judge_agreement"])


if __name__ == "__main__":
    main()
