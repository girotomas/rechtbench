"""Produce a shareable aggregate audit from the pinned input and pilot."""

import hashlib
import json
import sqlite3
import sys

import tiktoken

from bench import prompt, read


def audit(raw, db, sample):
    with open(raw, "rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest()
    with sqlite3.connect(db) as c:
        stats = json.loads(c.execute("select data from audit").fetchone()[0])
        tasks = c.execute(
            "select task,label,count(*) from cases group by 1,2 order by 1,2"
        ).fetchall()
        assert sum(x[-1] for x in tasks) == stats["candidate"]
        assert sum(stats.values()) == 2 * stats["records"]
    enc = tiktoken.get_encoding("o200k_base")
    counts = sorted(len(enc.encode_ordinary(prompt(r))) for r in read(sample))
    print(
        json.dumps(
            {
                "sha256": sha,
                "flow": stats,
                "candidates_by_task_and_label": tasks,
                "pilot": {
                    "n": len(counts),
                    "input_tokens_o200k_base": sum(counts),
                    "p95": counts[(95 * len(counts) - 1) // 100],
                },
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    audit(*sys.argv[1:])
