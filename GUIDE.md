# VibeML User Guide

VibeML fine-tunes a small language model on **your** dataset and hands back a
model you own: merged weights + a GGUF file for local inference, optionally
published to Hugging Face. You never need a GPU locally — training can run on
a rented JarvisLabs GPU that the CLI provisions, trains on, and pauses.

## 1. Install

```bash
curl -fsSL https://github.com/vishnusureshperumbavoor/vibeml/releases/latest/download/install.sh | sh
# or, once published:
pip install "vibeml-studio[jarvis]"
uv tool install vibeml-studio
```

`vibeml` and `vibeml-studio` are the same command (aliases). Check it works:

```bash
vibeml --version
vibeml gpu doctor
```

## 2. Set your tokens (environment only — never commit them)

```bash
export JARVIS_LABS_API_TOKEN=...   # only if you train on remote GPUs
export HF_TOKEN=...                # only if you publish to Hugging Face
```

## 3. Prepare your dataset

Formats: ChatML JSONL (one conversation per line), a JSON array of rows, or
CSV/TSV with text + label columns. ChatML rows look like:

```json
{"messages": [{"role": "user", "content": "…"}, {"role": "assistant", "content": "…"}], "label": "toxic", "patient_id": "p-123"}
```

Convert flat rows explicitly when you want control (`--text-col`,
`--label-col`, `--instruction-col`); `train` also accepts `.json`/`.csv`/`.tsv`
directly and converts internally:

```bash
vibeml dataset convert -i data.csv -o data.chatml.jsonl
```

```bash
# Clean + mask private info (phones/emails)
vibeml dataset clean -i raw.jsonl -o clean.jsonl --mask-pii

# Audit: duplicates, leakage groups, label balance, metric advice
vibeml dataset audit -i clean.jsonl --label-key label --group-key patient_id
```

If labels are imbalanced the audit recommends macro-F1 over raw accuracy —
an always-majority model can score 99% accuracy while learning nothing.

## 4. Make a leakage-safe train/eval split

```bash
vibeml dataset split -i clean.jsonl \
  --train-out train.jsonl --test-out eval.jsonl \
  --group-key patient_id --label-key label --report split-report.json
```

All rows sharing a group (same prompt, or the same `patient_id`, …) land on
one side only, so the eval score can't be inflated by memorization.

## 5. Plan, then train

```bash
# Dry run: validates everything and prints GPU + INR cost estimate
vibeml train --dataset train.jsonl --eval-dataset eval.jsonl \
  --group-key patient_id --name my-model --plan

# Remote training on JarvisLabs (no local GPU needed)
vibeml train --dataset train.jsonl --eval-dataset eval.jsonl \
  --name my-model --base-model Qwen/Qwen2.5-0.5B-Instruct \
  --backend jarvis --gpu auto --epochs 2 \
  --quantize q4_k_m --download

# Training on your own machine instead
vibeml train --dataset train.jsonl --backend local \
  --eval-dataset eval.jsonl --name my-model
```

Useful flags: `--base-model` (any Hugging Face model id), `--epochs`,
`--lr`, `--max-seq-len`, `--no-quantize`, `--push-to-hf org/name` (publish
when done), `--download` (fetch artifacts after a remote run).

**The eval gate:** with `--eval-dataset`, VibeML scores the untuned base
model first, then the tuned one, on your held-out set. If tuning made
held-out loss *worse*, it refuses to merge/publish the tuned model (the
untuned baseline is what you keep) and writes the numbers to `metrics.json`.
Add `--allow-eval-regression` only if you want the artifact anyway.

A newly created GPU instance is auto-paused when the run ends. An instance
you adopted/resumed yourself is **not** auto-paused — run
`vibeml gpu pause` when you're done.

## 6. What you get

- `vsp_model_output/merged/` — full model weights (load with transformers)
- `vsp_model_output/merged/model-q4_k_m.gguf` — quantized file for
  llama.cpp / Ollama
- `vsp_model_output/metrics.json` — baseline vs tuned eval receipt
- Optional: a Hugging Face repo with a generated model card

Publish an existing folder later with:

```bash
vibeml publish --dir ./vsp_model_output/merged --repo you/my-model \
  --name my-model --base-model Qwen/Qwen2.5-0.5B-Instruct \
  --metrics-json ./vsp_model_output/metrics.json
```

## 7. VibeML Studio (visual workflow)

```bash
vibeml studio                       # finds a sibling Vibe-ML-Studio checkout
vibeml studio --dir /path/to/Vibe-ML-Studio
VIBEML_STUDIO_DIR=/path/to/Vibe-ML-Studio vibeml studio
```

## 8. Python SDK

```python
import vibeml

report = vibeml.audit_jsonl("clean.jsonl", label_key="label")
train, test, split_report = vibeml.split_samples(rows, group_key="patient_id")

spec = vibeml.TrainingSpec(name="m", dataset="train.jsonl", eval_dataset="eval.jsonl")
plan = vibeml.plan_training(spec)   # GPU + cost estimate, no GPU touched

result = vibeml.train_persona(
    dataset_path="train.jsonl",
    eval_dataset="eval.jsonl",
    repo_id="you/my-model",
)
print(result["merged_dir"], result["metrics"])
```

## Troubleshooting

| Symptom | Fix |
| :--- | :--- |
| `JarvisLabs SDK is not initialized` | Install the extra: `pip install "vibeml-studio[jarvis]"` (the curl installer already does) |
| SSH connect timeouts to a fresh instance | Normal for the first 1–2 minutes — retries are built in; if your network blocks port 22 entirely, adopt with Jupyter credentials (below) |
| Port 22 blocked (cloud/agent environments) | Get the instance's Jupyter URL + password from the JarvisLabs dashboard, then: `JARVIS_JUPYTER_PASSWORD=... vibeml gpu adopt <host> --id <id> --jupyter-url <url>` — exec/upload/download then use HTTPS |
| `eval gate failed` | The tuned model was worse than baseline on held-out data; inspect `metrics.json`, adjust data/epochs/LR, or re-run with `--allow-eval-regression` |
| Train/eval overlap error | Your split leaks groups across train/eval; re-make it with `vibeml dataset split` |
| Cost surprises | Always run with `--plan` first; instance auto-pause only applies to instances the run created |

## Safety defaults

- Tokens come from the environment only; remote publish tokens are uploaded
  as a mode-600 file and deleted after the run, and are redacted from all output.
- Nothing is provisioned before the spec (including train/eval overlap)
  validates; `--plan` spends nothing.
- Datasets up to 20 GiB; larger sets should be published to the Hub instead
  of uploaded.
