# VibeML

**SDK and CLI for fine-tuning models you own — audit, split, plan, train, gate, quantize, publish.**

`vibeml` is the branded facade over the [`vsptrainagents`](https://github.com/vishnusureshperumbavoor/vsptrainagent)
engine: same importable functions, same commands, plus the Vibe-ML-Studio launcher.
Importing `vibeml` never pulls in torch (the thin-host rule is inherited).

> **Naming note:** the PyPI distribution is `vibeml-studio` because the bare
> `vibeml` name on PyPI belongs to an unrelated placeholder package. The
> import name and CLI command are still `vibeml` (the same dist/import
> split as `scikit-learn` → `sklearn`).

## Install

```bash
pip install vibeml-studio            # once published to PyPI
pip install "vibeml-studio[jarvis]"  # + JarvisLabs SDK for remote GPU training
pip install "vibeml-studio[dev]"     # tests/lint
curl -fsSL https://github.com/vishnusureshperumbavoor/vibeml/releases/latest/download/install.sh | sh
```

Requires `vsptrainagents>=1.0.0` (pulled in automatically). Training extras
(torch/peft) come from the engine's own extras: `pip install "vsptrainagents[train]"`.

## SDK

```python
import vibeml

report = vibeml.audit_jsonl("clean.jsonl", label_key="label")
train, test, split_report = vibeml.split_samples(
    rows, group_key="patient_id", test_fraction=0.2,
)  # group-disjoint: no leakage across the split

spec = vibeml.TrainingSpec(
    name="persona-qwen",
    dataset="train.jsonl",
    eval_dataset="eval.jsonl",   # gate: tuned must beat baseline held-out loss
    group_key="patient_id",
)
plan = vibeml.plan_training(spec)   # GPU + INR estimate before spending
```

## CLI

```bash
vibeml --version
vibeml dataset audit -i clean.jsonl --label-key label
vibeml dataset split -i clean.jsonl --train-out train.jsonl --test-out eval.jsonl
vibeml train --dataset train.jsonl --eval-dataset eval.jsonl --plan
vibeml gpu doctor
vibeml publish --dir ./vsp_model_output/merged --repo you/model --name persona
vibeml studio   # launch Vibe-ML-Studio (server + MCP + frontend)
```

Engine commands are delegated unchanged to `vsptrainagents`; `vibeml` adds
`--version` and `studio`. The Studio is located via `--dir`,
`$VIBEML_STUDIO_DIR`, a sibling `Vibe-ML-Studio` checkout, or the current
directory.

New users: see **[GUIDE.md](GUIDE.md)** for the step-by-step workflow.

## Development

```bash
pip install -e ../model-train-agent   # engine, not on PyPI yet
pip install -e ".[dev]"
ruff check .
python -m pytest
```

## Publish order

1. Make the `vsptrainagent` repo public and publish `vsptrainagents` to PyPI.
2. Publish `vibeml-studio` to PyPI; tag `v0.1.0` and attach `install.sh` to the GitHub release.

## License

MIT © Vishnu Suresh Perumbavoor
