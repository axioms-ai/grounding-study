#!/usr/bin/env python3
"""Stage 3: draw the questions. From data/candidates.json, per domain, a seeded draw in a fixed order: balanced
across the three question types where the pool allows, at most 30 percent from any one site. The draw takes
130 per domain in order; keys are built for them, and the study uses the first 100 per domain, in draw order,
whose key is usable (so a dropped key never lets anyone pick a replacement). Writes data/questions.json.
Usage: ./run.sh draw.py [--per 130]"""
import argparse, random, collections
from gs_common import load, save

SEED = 20261203
TYPES = ["number_or_limit", "rule_or_policy", "what_to_do"]


def qtype(c):
    t = c.get("type") or ""
    return t if t in TYPES else t.split("|")[0] if t.split("|")[0] in TYPES else "what_to_do"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--per", type=int, default=130)
    a = ap.parse_args()
    if load("keys.json"):
        raise SystemExit("keys.json exists: a new draw would renumber questions under their keys. Move data/keys.json aside first.")
    cands = sorted(load("candidates.json"), key=lambda c: c["url"])   # fixed order before the seeded shuffle (classify writes in completion order)
    rng = random.Random(SEED)
    out = []
    for dom in ("shopping", "tech", "business"):
        pool = [c for c in cands if c["domain"] == dom]
        rng.shuffle(pool)
        by_type = {t: [c for c in pool if qtype(c) == t] for t in TYPES}
        host_cap = max(1, int(0.30 * a.per))
        hosts, picked = collections.Counter(), []
        while len(picked) < a.per and any(by_type.values()):
            for t in TYPES:   # round robin over types keeps the balance until a type runs out
                while by_type[t]:
                    c = by_type[t].pop(0)
                    h = c["url"].split("/")[2]
                    if hosts[h] < host_cap:
                        hosts[h] += 1; picked.append({**c, "type": t}); break
                if len(picked) >= a.per:
                    break
        prefix = {"shopping": "S", "tech": "T", "business": "B"}[dom]
        for i, c in enumerate(picked):
            out.append({"qid": f"{prefix}{i+1:03d}", "draw_order": i + 1, **c})
        print(f"{dom}: pool {len(pool)}, drew {len(picked)}, types {dict(collections.Counter(c['type'] for c in picked))}, top sites {hosts.most_common(3)}")
    save("questions.json", out)


if __name__ == "__main__":
    main()
