# RechtBench

**German court outcomes, calibrated probabilities and citation quality** · Research pilot v0.1

How much confidence should a reader place in a model that sounds convincing about German law? RechtBench asks public frontier models to predict a historical decision from the court's account of the facts. Reviewers then check the legal authorities behind the answer.

[Study protocol](PROTOCOL.md) · [Corpus audit](audit.json) · [Offline tests](test_bench.py)

## What has been measured

The pinned release contains **423,760 decisions**. Automated filters identified **88,017 candidates** for expert review. Missing facts or operative text excluded 155,718 records, the length filter excluded 10,491, target rules excluded 162,065, outcome hints flagged 7,221 and exact deduplication removed 248.

| Procedure | Dismissed or rejected | Performance ordered or ruling changed | Total |
| --- | ---: | ---: | ---: |
| Klage | 38,179 | 3,886 | 42,065 |
| Berufung | 17,005 | 5,742 | 22,747 |
| Beschwerde | 8,425 | 2,565 | 10,990 |
| Revision | 5,614 | 6,601 | 12,215 |

**Why accuracy alone misleads.** In the deterministic 1,000-case offline pilot, always choosing the negative class scored 80.9% accuracy and only 50% balanced accuracy. A constant 0.5 probability scored 0.25 Brier loss. These are software checks against provisional labels. No frontier model has been evaluated.

The pilot prompts totalled **2,127,664 input tokens** under o200k_base, with a 95th percentile of 5,287 per prompt. Provider tokenization, request overhead, output and reasoning costs vary. The default 2,000-token output setting is per request.

The audit measures data availability. It does not measure model performance. The source summaries were written after judgment and may contain hints. Publication bias, prior training exposure and selective filtering limit what the results can establish.

## Reproduce locally

Python 3.12. Tests, extraction, scoring and the baseline use the standard library. The optional tokenizer downloads its vocabulary on first use.

~~~sh
python3 -m unittest -bv
python3 -m pip install -r requirements.txt
~~~

The example uses the [sectioned German Open Legal Data corpus](https://huggingface.co/datasets/harshildarji/openlegaldata) by Darji et al. See the [segmentation paper](https://arxiv.org/abs/2601.01449) and [original Open Legal Data project](https://openlegaldata.io/). The source collection carries ODbL 1.0 terms. This repository distributes no case text. Review source conditions and withdrawals before use. The pinned derivative is distinct from the current official release.

~~~sh
curl -fL --retry 3 -o cases.jsonl.gz https://huggingface.co/datasets/harshildarji/openlegaldata/resolve/2560e68ef22bb478770884d2b92e5cf9c6d4fde9/data/cases.jsonl.gz
echo '14f75f2f4ff5b620a11e1e99ad867e951bc5472ab6540f7fb076ae41fdb636af  cases.jsonl.gz' | sha256sum -c -
python3 prepare.py cases.jsonl.gz cases.db
python3 bench.py sample pilot.jsonl --db cases.db -n 1000
python3 bench.py plan pilot.jsonl
python3 audit.py cases.jsonl.gz cases.db pilot.jsonl > local-audit.json
diff audit.json local-audit.json
python3 bench.py run pilot.jsonl baseline.jsonl --limit 1000
python3 bench.py score pilot.jsonl baseline.jsonl
~~~

Allow several GB for the archive and database. Start with new filenames for extraction and sampling. The baseline outputs 0.5 for every case. Scoring includes accuracy, Wilson intervals, Brier score and calibration error by procedure, court jurisdiction, state and year.

## Run a reviewed experiment

Read the protocol first. Work from a copy named reviewed.jsonl. Inspect each case and mark approved as the integer 1 only after checking the facts, privacy, target and permission for transfer. Omit rejected records. The gate is a human attestation, not automatic anonymization. Do not use confidential files.

| Provider | Credential environment variable | Endpoint |
| --- | --- | --- |
| openai | OPENAI_API_KEY | Responses |
| anthropic | ANTHROPIC_API_KEY | Messages |
| google | GEMINI_API_KEY | Gemini OpenAI compatibility |

Set MODEL to an exact publicly available model ID for the chosen provider. The next command **sends data and may incur charges**. Only the prompt with date, task and facts goes to the API. Start with a single reviewed case. Calls are synchronous. There is no built-in credit balance check. Set provider spending controls first.

~~~sh
python3 bench.py run reviewed.jsonl smoke.jsonl --provider openai --model "$MODEL" --limit 1 --cap 2000 --live
~~~

Use a new output file for every configuration. Resume interrupted runs with the exact same arguments. A transport failure stops the run. Check billing before retrying an ambiguous timeout. The response log stores raw text, usage, model ID, UTC time and prompt hash. Provider adapters have been tested with simulated responses only.

After producing complete runs for the same reviewed cohort, compare them and create blind review packets.

~~~sh
python3 compare.py reviewed.jsonl openai.jsonl anthropic.jsonl google.jsonl > comparison.csv
python3 review.py blind reviewed.jsonl panel openai.jsonl anthropic.jsonl google.jsonl
# Reviewers independently annotate copies of panel.jsonl using PROTOCOL.md
python3 review.py report panel.key adjudicated.jsonl
~~~

The model key, sample, answers and review packets belong in protected local storage. Never publish them by default. Share aggregate statistics and code. No API credentials, institutional sponsorship or model endorsements are implied.
