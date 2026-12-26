"""Stream the sectioned German Open Legal Data JSONL release into a local pilot."""

import collections
import gzip
import hashlib
import json
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def clean(s):
    if isinstance(s, list):
        s = " ".join(s)
    return " ".join((s or "").split())


def classify(t):
    t = re.sub(r"^(?:[IVX]+|\d+)[.)]?\s+", "", t, flags=re.IGNORECASE)
    if re.search(
        r"widerklage|anschlussberufung|teilweise|im übrigen|weitergehend|restliche|anderweitig",
        t,
        re.IGNORECASE,
    ):
        return
    if re.match(
        r"Die Klage wird (?:als (?:unzulässig|unbegründet) )?abgewiesen[.]",
        t,
        re.IGNORECASE,
    ):
        return "Klage", "abgewiesen"
    if re.match(
        r"Die Beklagte[n]? (?:wird|werden) verurteilt,|Der Beklagte wird verurteilt,",
        t,
        re.IGNORECASE,
    ):
        return "Klage", "verurteilt"
    for k in ["Berufung", "Revision", "Beschwerde"]:
        if re.match(
            "Die "
            + k
            + r"\b.{0,400}? wird (?:als (?:unzulässig|unbegründet) )?(?:zurückgewiesen|verworfen)[.]",
            t,
            re.IGNORECASE,
        ):
            return k, "erfolglos"
        if re.match(
            "Auf die " + k + r"\b.{0,500}?\b(?:aufgehoben|abgeändert)\b",
            t,
            re.IGNORECASE,
        ):
            return k, "Änderung"


def prepare(source, db):
    stats = collections.Counter()
    if Path(db).exists():
        raise FileExistsError(db)
    with closing(sqlite3.connect(db)) as c:
        c.execute(
            "create table cases(id text primary key, hash text unique, day text, court text, state text, area text, task text, label text, facts text, tenor text, reasons text, approved integer default 0)"
        )
        with (gzip.open if str(source).endswith(".gz") else open)(
            source, "rt", encoding="utf8"
        ) as f:
            for line in f:
                r = json.loads(line)
                stats["records"] += 1
                facts, t = (clean(r.get(k)) for k in ("tatbestand", "tenor"))
                if not facts or not t:
                    stats["missing"] += 1
                    continue
                if not 300 <= len(facts) <= 30000:
                    stats["length"] += 1
                    continue
                outcome = classify(t)
                if not outcome:
                    stats["ambiguous_or_other"] += 1
                    continue
                if t[:65].lower() in facts.lower() or re.search(
                    r"Entscheidungsgründe|Rechtsmittelbelehrung|ECLI:|die (klage|berufung|revision|beschwerde) (ist (?:un)?begründet|hat (?:keinen )?erfolg|wird (?:abgewiesen|zurückgewiesen))",
                    facts,
                    re.IGNORECASE,
                ):
                    stats["leak_risk"] += 1
                    continue
                court = r.get("court") or {}
                row = (
                    str(r["id"]),
                    digest(facts.casefold()),
                    r["date"],
                    court.get("name"),
                    court.get("state"),
                    court.get("jurisdiction"),
                    *outcome,
                    facts,
                    t,
                    clean(r.get("entscheidungsgründe")),
                )
                n = c.execute(
                    "insert or ignore into cases values(?,?,?,?,?,?,?,?,?,?,?,0)", row
                ).rowcount
                stats["candidate" if n else "duplicate"] += 1
        c.execute("create table audit(data text)")
        c.execute("insert into audit values(?)", (json.dumps(stats),))
        c.commit()
        print(stats)
        print(
            c.execute("select task,label,count(*) from cases group by 1,2").fetchall()
        )
    return stats


if __name__ == "__main__":
    prepare(*sys.argv[1:])
