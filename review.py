"""Generate shuffled reviewer packets. Keep the key away from reviewers."""

import argparse
import collections
import random
import secrets

from bench import dump, read, score


def packets(sample, outputs, prefix):
    gold = {r["id"]: r for r in read(sample)}
    jobs = []
    key = {}
    for path in outputs:
        score(sample, path)
        for x in read(path):
            if x["provider"] == "baseline" or not x["answer"]:
                continue
            a = x["answer"]
            token = secrets.token_hex(12)
            key[token] = [x["model"], x["id"]]
            r = gold[x["id"]]
            checks = [
                {"source": s, "status": "pending", "evidence": ""}
                for s in a["normen"] + a["entscheidungen"]
            ]
            jobs.append(
                {
                    "token": token,
                    "day": r["day"],
                    "facts": r["facts"],
                    "tenor": r["tenor"],
                    "reasons": r["reasons"],
                    "answer": a,
                    "checks": checks,
                    "reasoning_0_to_2": None,
                }
            )
    random.SystemRandom().shuffle(jobs)
    with open(prefix + ".key", "x") as f, open(prefix + ".jsonl", "x") as out:
        print(dump(key), file=f)
        for row in jobs:
            print(dump(row), file=out)


def report(keypath, review):
    key = next(read(keypath))
    bymodel = collections.defaultdict(collections.Counter)
    for r in read(review):
        m, _ = key.pop(r["token"])
        c = bymodel[m]
        c["answers"] += 1
        if r["reasoning_0_to_2"] not in (0, 1, 2):
            raise ValueError("Missing reasoning grade")
        c["points"] += r["reasoning_0_to_2"]
        if not r["checks"]:
            c["uncited"] += 1
        if [t["source"] for t in r["checks"]] != r["answer"]["normen"] + r["answer"][
            "entscheidungen"
        ]:
            raise ValueError("Citation mismatch")
        for t in r["checks"]:
            if (
                t["status"] not in ("supported", "misused", "nonexistent", "unresolved")
                or not t["evidence"].strip()
            ):
                raise ValueError("Missing citation assessment")
            c[t["status"]] += 1
    if key:
        raise ValueError("Incomplete review")
    return bymodel


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["blind", "report"])
    p.add_argument("first")
    p.add_argument("second")
    p.add_argument("outputs", nargs="*")
    args = p.parse_args()
    if args.action == "blind":
        packets(args.first, args.outputs, args.second)
    else:
        print(dump(report(args.first, args.second)))
