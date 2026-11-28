# tokenizer-cost-benchmark

> `chars / 4` is right about the average and wrong in 4 rows out of 10.

A measurement of how badly the common `chars / 4` token estimate fails on real prompts,
and which content types fail in which direction.

**Online version:** https://aisubtools.xyz/tokenizer-benchmark/
**Try it on your own prompts:** https://aisubtools.xyz/llm-token-counter/ (exact BPE counts for GPT-5, GPT-4o and o-series)
**Raw dataset:** [`data/token-bench-10k.csv`](data/token-bench-10k.csv) (10,000 rows, 305 KB)
**Published dataset:** [Kaggle](https://www.kaggle.com/datasets/enquanzhang/chars4-token-estimate-benchmark-10000-prompts) · [Hugging Face](https://huggingface.co/datasets/enquanCC/chars4-token-estimate-benchmark) (same CSV + summary files, with documentation)

---

## What was measured

| | |
|---|---|
| Corpus | 10,000 real prompts scraped from dev.to article bodies |
| Tokenizer | `cl100k_base` (GPT-4 / GPT-3.5 family) |
| Estimate under test | `ceil(chars / 4)` |
| Error definition | `(est - actual) / actual × 100` |
| Total volume | 2,715,542 chars → 646,092 tokens |

## Results — main experiment (n = 10,000, cl100k_base)

| group | n | median cpt | p5 | p95 | median abs err | rows off >20% | over-est. >20% | under-est. >20% |
|---|---|---|---|---|---|---|---|---|
| **all** | 10,000 | 4.469 | 3.043 | 5.871 | 16.27% | **40.5%** | 33.3% | 7.2% |
| prose | 7,055 | 4.577 | 3.153 | 5.939 | 17.28% | 43.5% | 38.1% | 5.4% |
| code | 2,669 | 4.156 | 2.924 | 5.694 | 14.29% | 34.3% | 23.6% | 10.7% |
| structured | 275 | 3.778 | 2.739 | 4.618 | 9.50% | 24.4% | **3.3%** | **21.1%** |

`cpt` = characters per token. Batch-level error of `chars/4` over the whole corpus: **+5.08%**.

---

## The three sample sizes — do not mix them

This is the part most write-ups get wrong, including our own earlier ones.

| experiment | n | tokenizer(s) | what it can support |
|---|---|---|---|
| main | **10,000** | cl100k_base | anything about English prose / code / JSON |
| revision compare | **555** (English prose only) | cl100k vs o200k | "a tokenizer revision barely moves English prose" |
| language contrast | **1** (a single 472-char Chinese paragraph) | cl100k vs o200k | **a case study. NOT a statistic.** |

Concretely: the widely-quoted "31% difference between cl100k and o200k on Chinese" comes from
**one paragraph**. It is a real measurement of that paragraph. It is not a population estimate,
and this dataset cannot currently make one — the `cjk` group in the main experiment has `n = 1`.

If you repeat this benchmark, keep those three tables separate. Merging them is how a
single-sample anecdote turns into a false claim.

---

## Findings

### 1. The batch mean hides the rows

5.08% aggregate error. 40.5% of individual rows wrong by more than a fifth, spanning
p5 = −23.9% to p95 = +46.8%. The aggregate earned a passing grade while four rows in ten
were not usable for a cost estimate.

Any tool that reports "average error 5%" without a per-item distribution is reporting the
one number that cannot be acted on.

### 2. The error direction flips by content type

- **prose** — over-estimates (38.1% over vs 5.4% under). You budget too high.
- **code** — over-estimates, but less lopsided (23.6% vs 10.7%).
- **structured / JSON** — **under-estimates** (3.3% over vs 21.1% under), median error −5.56%.

So `chars/4` is not "slightly conservative everywhere". On JSON it is optimistic, and that is
the direction that produces a surprise bill.

### 3. Tokenizer revision is nearly free for English prose — and that says nothing about Chinese

555 English prose samples, cl100k → o200k: median per-sample change **−0.54%**, batch **−0.97%**.

The single Chinese paragraph in the contrast set moved **490 → 339 tokens, −31%**, text unchanged.
Both numbers are correct. They answer different questions, and only the first is a population
statistic.

### 4. "Write config files instead of prose" is not a reliable saving

Five hand-paired cases, same intent expressed as structured config vs English prose:

| pair | config cpt | prose cpt | token change |
|---|---|---|---|
| Makefile | 2.76 | 5.22 | **−18.0%** |
| nginx location | 2.84 | 4.93 | **−11.6%** |
| systemd unit | 3.60 | 5.02 | +2.1% |
| crontab | 2.69 | 5.08 | +8.3% |
| JSON log line | 2.52 | 3.89 | +25.7% |

Two of five save tokens. Three of five cost more. The intuition that "structured is always
denser" fails on short configs, where key names and punctuation dominate.

---

## Method

1. Corpus: article bodies from dev.to, split into prompt-sized chunks, classified
   `prose` / `code` / `structured` / `cjk` by content shape.
2. Each chunk tokenized with `tiktoken` under `cl100k_base`; char count taken on the raw string.
3. `est = ceil(chars / 4)`; `err = (est - actual) / actual × 100`.
4. Percentiles computed by linear interpolation; median absolute error reported separately
   from median signed error — the first measures size, the second measures direction.
5. The revision comparison re-tokenized the same strings under `o200k_base` and reports
   per-sample deltas, not just the batch delta.

## Reproduce

No dependencies for the main tables — `stats.py` is stdlib only and reads the shipped CSV:

```bash
python scripts/stats.py          # full table
python scripts/stats.py --json   # machine-readable
```

To measure `chars/4` error on **your own** text (this part needs `tiktoken`):

```bash
pip install tiktoken
python scripts/tokenize_file.py path/to/prompt.txt
python scripts/tokenize_file.py --encoding o200k_base path/to/prompt.txt
```

The scraper that produced the corpus is not included — the corpus itself is (every row, with
its `kind`, `chars`, `tokens`, and error), so every number above can be recomputed from
`data/token-bench-10k.csv` alone.

## Limitations

- **English-dominant.** 99.99% of the main corpus is English. No claim about any other
  language can be made from it.
- **One tokenizer family.** `cl100k_base` throughout the main run; `o200k_base` only on the
  555-sample and single-sample comparisons.
- **Text-only classification.** `kind` is assigned by shape heuristics, not by a human rater.
  The `structured` group is small (n = 275) and its direction finding deserves a bigger sample.
- **Corpus bias.** dev.to article bodies are not representative of chat, tickets, logs, or
  long documents. Prompts from those sources will land differently.
- **Round numbers.** `chars/4` was tested as written, including the `ceil`. A different
  rounding rule changes the tail slightly.

## Files

```
data/token-bench-10k.csv      main dataset (kind, chars, tokens, chars_per_token, est_tokens, err_pct)
data/token-bench-summary.json precomputed per-group aggregates
data/token-500chars.json      the 4-item contrast set (~500 chars x 4 content types, cl100k + o200k)
data/o200k-compare.json       555-sample cl100k vs o200k revision comparison (English prose)
data/quick-pairs.json         5 config-vs-prose token-cost pairs
scripts/stats.py              reproduction script (stdlib only)
scripts/tokenize_file.py      measure chars/4 error on your own file (needs tiktoken)
```

## Citing

If you use these numbers, link the dataset and keep the sample sizes attached to them:

> Tokenizer Cost Benchmark v1 (2026). 10,000-prompt measurement of `chars/4` estimation error.
> https://github.com/enquannacc/tokenizer-cost-benchmark

## License

MIT for the code and the dataset. See [LICENSE](LICENSE).
