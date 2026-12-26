import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bench
import prepare
import review


class Test(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p = Path(t.name)
        self.src = self.p / "sample"
        self.out = self.p / "output"
        r = {
            "tatbestand": ["Die Parteien streiten um Miete. " * 15],
            "tenor": ["Die Klage wird abgewiesen."],
            "entscheidungsgründe": ["GEHEIM"],
            "date": "2010-01-01",
            "id": "1",
        }
        data = [
            r,
            dict(r, id="2"),
            dict(r, id="3", tatbestand=["Die Klage wird abgewiesen. " * 20]),
            dict(r, id="4", tenor=[]),
        ]
        raw = self.p / "raw"
        raw.write_text("".join(bench.dump(x) + "\n" for x in data))
        db = self.p / "db"
        self.stats = prepare.prepare(raw, db)
        bench.sample(db, 10, "seed", self.src)
        self.row = next(bench.read(self.src))
        self.answer = {
            "p": 0.25,
            "begruendung": "Recht",
            "gegenargument": "Frist",
            "unsicherheit": "Belege",
            "normen": ["§ 1 BGB"],
            "entscheidungen": [],
        }

    def test_filter(self):
        self.assertEqual(
            self.stats,
            {
                "records": 4,
                "candidate": 1,
                "duplicate": 1,
                "leak_risk": 1,
                "missing": 1,
            },
        )
        self.assertIsNone(
            prepare.classify("Die Klage wird abgewiesen. Widerklage erfolgt.")
        )
        self.assertEqual(
            prepare.classify("Auf die Berufung wird das Urteil abgeändert.")[1],
            "Änderung",
        )
        self.assertNotIn("GEHEIM", bench.prompt(self.row))
        self.assertNotIn(self.row["tenor"], bench.prompt(self.row))

    def test_offline(self):
        for _ in range(2):
            bench.run(self.src, self.out, "baseline", None, 1, 2000, False)
        s = bench.score(self.src, self.out)
        self.assertEqual(s["attempted"], 1)
        self.assertEqual(s["groups"]["overall"]["brier"], 0.25)
        with self.assertRaises(ValueError):
            bench.run(self.src, self.out, "baseline", None, 1, 100, False)

    def test_gate(self):
        for live in (True, False):
            with self.assertRaises(ValueError):
                bench.run(self.src, self.out, "google", "model", 1, 2000, live)

    def test_parse(self):
        for d in [None, True, 2, -1, float("nan"), "0.5"]:
            self.assertIsNone(bench.parse(json.dumps(dict(self.answer, p=d))))
        self.assertIsNone(bench.parse("broken"))
        self.assertEqual(bench.parse(json.dumps(self.answer)), self.answer)

    def test_providers(self):
        self.src.write_text(bench.dump(dict(self.row, approved=1)))
        for name, (_, key) in bench.providers.items():
            t = self.p / name
            raw = bench.dump(self.answer)
            obj = {
                "output": [{"content": [{"text": raw}]}],
                "content": [{"text": raw}],
                "choices": [{"message": {"content": raw}}],
            }
            with (
                patch.dict(os.environ, {key: "test"}),
                patch("urllib.request.urlopen") as mock,
            ):
                mock.return_value.__enter__.return_value.read.return_value = bench.dump(
                    obj
                ).encode()
                bench.run(self.src, t, name, "model", 1, 2000, True)
                self.assertNotIn(b"GEHEIM", mock.call_args.args[0].data)
                self.assertEqual(
                    bench.score(self.src, t)["groups"]["overall"]["brier"], 0.0625
                )
        prefix = str(self.p / "blind")
        review.packets(self.src, [t], prefix)
        p = Path(prefix + ".jsonl")
        item = next(bench.read(p))
        self.assertNotIn("model", item)
        item["checks"][0].update(status="misused", evidence="Test")
        item["reasoning_0_to_2"] = 1
        p.write_text(bench.dump(item))
        self.assertEqual(review.report(prefix + ".key", p)["model"]["misused"], 1)

    def test_comparison_preserves_invalid(self):
        from compare import compare

        bench.run(self.src, self.out, "baseline", None, 1, 2000, False)
        self.assertEqual(next(iter(compare(self.src, [self.out])))[3], 1)
        item = next(bench.read(self.out))
        item["answer"] = None
        self.out.write_text(bench.dump(item))
        self.assertEqual(bench.score(self.src, self.out)["invalid"], 1)
        with self.assertRaises(ValueError):
            list(compare(self.src, [self.out]))

    def test_prompt_change_detected(self):
        bench.run(self.src, self.out, "baseline", None, 1, 2000, False)
        self.src.write_text(bench.dump(dict(self.row, facts="Changed")))
        with self.assertRaises(ValueError):
            bench.score(self.src, self.out)

    def test_calibration(self):
        perfect = bench.metrics([(0, 0), (1, 1)])
        self.assertEqual(perfect["ece10"], 0)
        self.assertEqual(perfect["brier"], 0)
        self.assertEqual(bench.metrics([(1, 0), (0, 1)])["brier"], 1)

    def test_imbalance(self):
        result = bench.metrics([(0.5, 0)] * 9 + [(0.5, 1)])
        self.assertEqual(result["accuracy"], 0.9)
        self.assertEqual(result["balanced_accuracy"], 0.5)
        self.assertIsNone(bench.metrics([(0, 0)])["balanced_accuracy"])
