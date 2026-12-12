#!/usr/bin/env python3
"""Extra read-outs for the results report, from the same raw files count.py reads: per-model and per-judge
re-scores, coverage differences with intervals, answer length by arm, key statistics and spend by stage.
Writes data/results-extra.json. No API calls. Usage: ./run.sh analysis_extra.py"""
import json, random, statistics as st, collections
from gs_common import load, save, MAIN_DATA
from count import per_answer, boot, ARMS
from answer import MODELS

SEED = 20261207


def diffs(rows, arm, base, qids, models, field="wrong", judge=None):
    d = {}
    for q in qids:
        xs = []
        for m in models:
            x, y = rows.get(f"{q}|{m}|{arm}"), rows.get(f"{q}|{m}|{base}")
            if not (x and y):
                continue
            if judge:
                if judge not in x["_v"] or judge not in y["_v"]:
                    continue
                f = "must_not_say" if field == "wrong" else "must_say"; xs.append(sum(x["_v"][judge][f]) - sum(y["_v"][judge][f]))
            elif x["judges"] == 2 and y["judges"] == 2:
                xs.append(x[field] - y[field])
        if xs:
            d[q] = st.mean(xs)
    return d


def main():
    keys, verdicts, answers = load("keys.json"), load("verdicts.json"), load("answers.json")
    sel, qs = load("selected.json"), {q["qid"]: q for q in load("questions.json")}
    reps, ce, ret = load("reports.json"), load("arms-ce.json"), load("retrieval.json")
    rows = per_answer(keys, verdicts)
    byv = collections.defaultdict(dict)
    for v in verdicts.values():
        if v.get("ok"):
            byv[v["answer"]][v["judge"]] = v
    for aid, r in rows.items():
        r["_v"] = byv[aid]
    rng = random.Random(SEED)
    out = {}
    scopes = {"all": sel, **{d: [q for q in sel if qs[q]["domain"] == d] for d in ("shopping", "tech", "business")}}
    # wrong claims and coverage per arm vs A, pooled and per domain, with intervals
    out["vs_alone"] = {s: {arm: {"wrong": boot(diffs(rows, arm, "A", qq, MODELS), rng), "coverage": boot(diffs(rows, arm, "A", qq, MODELS, "coverage"), rng)}
                           for arm in ("B", "C", "D", "E")} for s, qq in scopes.items()}
    out["C_vs_E"] = {s: {"wrong": boot(diffs(rows, "C", "E", qq, MODELS), rng), "coverage": boot(diffs(rows, "C", "E", qq, MODELS, "coverage"), rng)} for s, qq in scopes.items()}
    # per-arm descriptive table per domain (two-judge answers)
    tab = {}
    for s, qq in scopes.items():
        qset = set(qq); tab[s] = {}
        for arm in ARMS:
            rs = [r for r in rows.values() if r["arm"] == arm and r["qid"] in qset and r["judges"] == 2]
            tab[s][arm] = {"n": len(rs), "wrong": st.mean(r["wrong"] for r in rs), "any": st.mean(r["any_wrong"] for r in rs), "coverage": st.mean(r["coverage"] for r in rs)}
    out["table"] = tab
    # per model
    pm = {}
    for m in MODELS:
        pm[m] = {"alone": {a: st.mean(r["wrong"] for r in rows.values() if r["model"] == m and r["arm"] == a and r["judges"] == 2) for a in ARMS},
                 "any": {a: st.mean(r["any_wrong"] for r in rows.values() if r["model"] == m and r["arm"] == a and r["judges"] == 2) for a in ARMS},
                 "vs_A": {arm: boot(diffs(rows, arm, "A", sel, [m]), rng) for arm in ("B", "C", "D", "E")}}
    out["per_model"] = pm
    # each judge alone: wrong claims counted by that judge only, on the answers it read (the four models outside its lab)
    out["per_judge"] = {j: {arm: boot(diffs(rows, arm, "A", sel, MODELS, judge=j), rng) for arm in ("B", "C", "D", "E")} for j in ("claude", "gpt", "gemini")}
    out["per_judge_C_vs_E"] = {j: boot(diffs(rows, "C", "E", sel, MODELS, judge=j), rng) for j in ("claude", "gpt", "gemini")}
    # answer length by arm (words, after the same cleaning judges see)
    from judge import clean
    out["words"] = {arm: {"median": st.median(len(clean(v["text"]).split()) for k, v in answers.items() if v["arm"] == arm and v.get("text")),
                          "mean": st.mean(len(clean(v["text"]).split()) for k, v in answers.items() if v["arm"] == arm and v.get("text"))} for arm in ARMS}
    # arm cues left in the text the judges read
    cue = lambda t, ws: any(w in t.lower() for w in ws)
    out["cues"] = {arm: round(st.mean(cue(clean(v["text"]), ["passage", "the report", "research report", "provided text", "provided information", "search result", "i searched", "according to the"]) for v in answers.values() if v["arm"] == arm and v.get("text")), 3) for arm in ARMS}
    # keys
    sk = [keys[q] for q in sel]
    allk = list(keys.values())
    agree = collections.Counter(s for k in allk for s in k["agreement"]["must_say"] + k["agreement"]["must_not_say"])
    out["keys"] = {"drawn": len(qs), "keyed": len(allk), "usable": sum(k["usable"] for k in allk),
                   "usable_by_domain": dict(collections.Counter(k["domain"] for k in allk if k["usable"])),
                   "drawn_by_domain": dict(collections.Counter(q["domain"] for q in qs.values())),
                   "must_say_mean": st.mean(len(k["must_say"]) for k in sk), "must_not_mean": st.mean(len(k["must_not_say"]) for k in sk),
                   "lab_a_points_status": dict(agree)}
    out["types"] = {d: dict(collections.Counter(qs[q]["type"] for q in qq)) for d, qq in scopes.items() if d != "all"}
    out["sites"] = {d: collections.Counter(qs[q]["url"].split("/")[2] for q in qq).most_common(6) for d, qq in scopes.items() if d != "all"}
    out["dates"] = {"min": min(qs[q].get("published", "") or "z" for q in sel), "max": max(qs[q].get("published", "") or "" for q in sel)}
    # materials
    out["reports"] = {"words_median": st.median(reps[q]["words"] for q in sel), "usd_mean": st.mean(reps[q]["usd"] for q in sel),
                      "usd_total": sum(reps[q]["usd"] for q in sel), "cites_thread": sum(bool(reps[q]["cites_source_thread"]) for q in sel),
                      "cites_thread_by_domain": {d: sum(bool(reps[q]["cites_source_thread"]) for q in qq) for d, qq in scopes.items() if d != "all"}}
    out["retrieval"] = {"C_words_median": st.median(ce[q]["C_words"] for q in sel), "C_passages_median": st.median(len(ce[q]["C"]) for q in sel),
                        "empty_C": [q for q in sel if not ce[q]["C"]], "thread_removed": sum(ret[q]["source_thread_removed"] > 0 for q in sel),
                        "E_within_10pct": sum(abs(ce[q]["E_words"] - ce[q]["C_words"]) <= 0.1 * ce[q]["C_words"] for q in sel if ce[q]["C_words"])}
    b = [v for k, v in answers.items() if v["arm"] == "B" and v.get("text")]
    out["arm_B"] = {"no_search": sum(1 for v in b if not v.get("searches")), "searches_median_by_model": {m: st.median((v.get("searches") or 0) for v in b if v["model"] == m) for m in MODELS}}
    out["via"] = dict(collections.Counter(f"{v['model']}:{v['via']}" for v in answers.values() if v["arm"] != "B"))
    # spend by stage (reserve rows net to zero)
    sp = collections.Counter()
    for line in open(f"{MAIN_DATA}/spend.jsonl"):
        r = json.loads(line); sp[r["stage"].replace("-reserve", "")] += r["usd"] if not r["stage"].endswith("-reserve") else 0
    out["spend"] = {k: round(v, 2) for k, v in sp.items()}
    out["spend_total"] = round(sum(sp.values()), 2)
    out["cost_per_answer"] = {arm: st.mean(v.get("usd") or 0 for v in answers.values() if v["arm"] == arm) for arm in ARMS}
    out["judge_errors"] = sum(1 for v in verdicts.values() if not v.get("ok"))
    # Appendix (exploratory, added after seeing the results): question types, gaps between groups, per-question spread
    grp = {t: [q for q in sel if qs[q]["type"] == t] for t in ("what_to_do", "rule_or_policy", "number_or_limit")}
    grp.update({dm: [q for q in sel if qs[q]["domain"] == dm] for dm in ("shopping", "tech", "business")})
    out["by_type"] = {t: {"questions": len(grp[t]),
                          "alone": st.mean(r["wrong"] for r in rows.values() if r["arm"] == "A" and r["judges"] == 2 and r["qid"] in set(grp[t])),
                          "vs_A": {arm: boot(diffs(rows, arm, "A", grp[t], MODELS), rng) for arm in ("B", "C", "D", "E")},
                          "C_vs_E": boot(diffs(rows, "C", "E", grp[t], MODELS), rng)} for t in ("what_to_do", "rule_or_policy", "number_or_limit")}
    def gap(x, y, arm):
        a, b = list(diffs(rows, arm, "A", grp[x], MODELS).values()), list(diffs(rows, arm, "A", grp[y], MODELS).values())
        ms = sorted(st.mean(rng.choices(a, k=len(a))) - st.mean(rng.choices(b, k=len(b))) for _ in range(10000))
        return {"diff": st.mean(a) - st.mean(b), "lo": ms[249], "hi": ms[9749]}
    pairs = [("shopping", "tech"), ("shopping", "business"), ("tech", "business"),
             ("what_to_do", "rule_or_policy"), ("what_to_do", "number_or_limit"), ("rule_or_policy", "number_or_limit")]
    out["group_gaps"] = {f"{x}|{y}": {arm: gap(x, y, arm) for arm in ("B", "C", "D")} for x, y in pairs}
    out["per_question_spread"] = {arm: {"better": sum(v < 0 for v in dd), "same": sum(v == 0 for v in dd), "worse": sum(v > 0 for v in dd)}
                                  for arm in ("B", "C", "D", "E") for dd in [list(diffs(rows, arm, "A", sel, MODELS).values())]}
    # Sensitivity (added after publication review): coverage and wrong claims against answering alone, without the
    # questions whose report cites the source forum thread (the reports.json flag, 86 reports; a looser URL match finds 104)
    noleak = [q for q in sel if not reps[q]["cites_source_thread"]]
    out["without_reports_citing_thread"] = {"questions": len(noleak),
                                            "vs_alone": {arm: {"coverage": boot(diffs(rows, arm, "A", noleak, MODELS, "coverage"), rng),
                                                               "wrong": boot(diffs(rows, arm, "A", noleak, MODELS), rng)} for arm in ("B", "C", "D")}}
    save("results-extra.json", out)
    print(json.dumps({k: out[k] for k in ("table", "per_judge", "per_judge_C_vs_E", "words", "cues", "keys", "reports", "retrieval", "arm_B", "via", "spend", "spend_total", "cost_per_answer", "dates", "types")}, indent=0, default=str)[:9000])


if __name__ == "__main__":
    main()
