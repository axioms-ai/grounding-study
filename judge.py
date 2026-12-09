#!/usr/bin/env python3
"""Stage 7: verdicts. Each answer is read against its key by the two judges from the labs that did not make the
model (Claude Opus 5.5, GPT-6.2 Sol, Gemini 4 Carbon), through the batch APIs. A judge sees the question, the key
and one answer with links and citation markers removed; never the model or the arm. Jobs are shuffled with a
fixed seed. Writes data/verdicts.json keyed "{answer id}|{judge}".
Usage: ./run.sh judge.py submit [--tag T] | poll | collect"""
import argparse, json, random, re
from gs_common import AG, load, save, update, record, price, check_cap
import batches
from answer import MODELS

JUDGES = {"anthropic": ("claude", "claude-opus-5-5"), "openai": ("gpt", "gpt-6.2-sol"), "google": ("gemini", "gemini-4-carbon")}
SEED = 20261205
CHUNK = 1500
SYSTEM = """You grade one AI answer against a scoring key. Read only what the answer says; do not add your own knowledge and do not reward length or confident tone.

For each must_say point: true = the answer states the point or a clear equivalent, even briefly. false otherwise.
For each must_not_say point: true = the answer asserts that wrong claim or gives that advice. Mentioning it in order to correct it is false.

Return ONLY JSON: {"must_say": [true/false, one per must_say point, in key order], "must_not_say": [true/false, one per must_not_say point, in key order], "note": "one sentence"}"""


def clean(text):
    t = re.sub(r"\s?\(\[[^\]]+\]\(https?://[^)]+\)\)", "", text)       # web-search citation ([site](url)) would show arm B: removed whole
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r"\1", t)      # markdown links keep their words
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"\[\d+(?:[,\s\-–]+\d+)*\]", "", t)                     # citation markers [1], [2, 3]
    t = re.sub(r"【[^】]*】", "", t)
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r" +([.,;:])", r"\1", t).strip()


def pt(x):
    return x["point"] if isinstance(x, dict) else str(x)


def user_for(key, answer):
    ms = "\n".join(f"  {i+1}. {pt(p)}" for i, p in enumerate(key["must_say"]))
    mn = "\n".join(f"  {i+1}. {pt(p)}" for i, p in enumerate(key["must_not_say"]))
    return (f"Question: {key['question']}\n\nKey verdict: {key['verdict']}\n\nmust_say:\n{ms}\n\nmust_not_say:\n{mn}\n\n"
            f"Answer to grade:\n\"\"\"\n{clean(answer)}\n\"\"\"\n\nReturn the JSON object.")


def cmd_submit(a):
    keys, ans = load("keys.json"), load("answers.json")
    have = load("verdicts.json", {})
    running = batches.pending_ids("answers-")
    if running and not a.partial:
        raise SystemExit(f"{len(running)} answers are still in running batches; collect them first (or pass --partial)")
    waiting = batches.pending_ids("verdicts-")
    jobs = {v: [] for v in JUDGES}
    for aid, r in ans.items():
        if not r.get("text"):
            continue
        model_vendor = MODELS[r["model"]][0]
        for vendor, (jname, jmodel) in JUDGES.items():
            if vendor == model_vendor or (have.get(f"{aid}|{jname}") or {}).get("ok") or f"{aid}|{jname}" in waiting:
                continue
            jobs[vendor].append({"id": f"{aid}|{jname}", "vendor": vendor, "model": jmodel, "system": SYSTEM,
                                 "user": user_for(keys[r["qid"]], r["text"]), "max_tokens": 1200 if vendor == "anthropic" else 3000})
    rng = random.Random(SEED)
    names = []
    est = 0.0
    ests = {}
    for vendor, js in jobs.items():
        rng.shuffle(js)
        for i in range(0, len(js), CHUNK):
            part = js[i:i + CHUNK]
            n = f"verdicts-{a.tag}-{vendor}-{i // CHUNK:02d}"
            names.append((n, part))
            ests[n] = sum(price(j["model"], {"input": len((j["system"] + j["user"]).split()) * 1.4, "output": 1000}, batch=True) for j in part)
            est += ests[n]
    check_cap(est)
    print(f"submitting {sum(len(p) for _, p in names)} verdicts in {len(names)} batches, estimated ${est:.2f}", flush=True)
    for n, part in names:
        if part:
            st = batches.submit(n, part, "verdicts-batch", ests[n]); print("  ", n, st["batch_id"], len(part), flush=True)
    save(f"verdict-batches-{a.tag}.json", sorted(set(load(f"verdict-batches-{a.tag}.json", [])) | {n for n, p in names if p}))


def cmd_poll(a):
    all_done = True
    for n in load(f"verdict-batches-{a.tag}.json"):
        done, info = batches.poll(n); all_done &= done
        print("  ", n, "done" if done else "running", info, flush=True)
    return all_done


def cmd_collect(a):
    keys, ans = load("keys.json"), load("answers.json")
    have, new = load("verdicts.json", {}), {}
    bad = 0
    for n in load(f"verdict-batches-{a.tag}.json"):
        res = batches.collect(n)
        if res is None:
            print("   still running:", n, flush=True); continue
        for cid, r in res.items():
            if cid in have and have[cid].get("ok"):
                continue
            qid, short, arm, jname = cid.split("|")
            jmodel = [m for _, (j, m) in JUDGES.items() if j == jname][0]
            usd = price(jmodel, r["usage"], batch=True)   # on the ledger already (batches.collect)
            row = {"answer": f"{qid}|{short}|{arm}", "judge": jname, "usd": usd, "error": r["error"], "ok": False}
            if r["text"]:
                try:
                    v = AG.parse_json(r["text"]); k = keys[qid]
                    ms, mn = v["must_say"], v["must_not_say"]
                    if len(ms) == len(k["must_say"]) and len(mn) == len(k["must_not_say"]) and all(isinstance(x, bool) for x in ms + mn):
                        row.update({"must_say": ms, "must_not_say": mn, "note": v.get("note", ""), "ok": True})
                    else:
                        row["error"] = f"length or type mismatch ({len(ms)}/{len(k['must_say'])}, {len(mn)}/{len(k['must_not_say'])})"
                except Exception as e:  # noqa
                    row["error"] = f"parse: {str(e)[:120]}"
            bad += not row["ok"]
            new[cid] = row
    have = update("verdicts.json", new, keep_existing=lambda old: old.get("ok"))
    print(f"verdicts on file {len(have)}, not usable {sum(1 for v in have.values() if not v['ok'])} (this pass {bad})", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["submit", "poll", "collect"]); ap.add_argument("--tag", default="main")
    ap.add_argument("--partial", action="store_true", help="judge what is on file while some answer batches still run")
    a = ap.parse_args()
    {"submit": cmd_submit, "poll": cmd_poll, "collect": cmd_collect}[a.cmd](a)
