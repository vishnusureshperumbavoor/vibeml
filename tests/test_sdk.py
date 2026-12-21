"""SDK facade: re-exports resolve lazily without importing torch."""

from __future__ import annotations

import sys

import vibeml


def test_version_is_reported() -> None:
    assert vibeml.__version__ == "0.1.10"


def test_importing_vibeml_does_not_pull_in_torch() -> None:
    assert "torch" not in sys.modules


def test_engine_api_is_reexported() -> None:
    for name in (
        "audit_jsonl",
        "audit_samples",
        "find_group_overlap",
        "split_jsonl",
        "split_samples",
        "clean_jsonl",
        "clean_samples",
        "mask_pii",
        "TrainingSpec",
        "plan_training",
        "validate_spec",
        "train_persona",
    ):
        assert callable(getattr(vibeml, name)), name


def test_split_and_plan_work_through_the_facade(tmp_path) -> None:
    rows = [
        {
            "patient_id": f"p{i // 4}",
            "messages": [
                {"role": "user", "content": f"q{i}"},
                {"role": "assistant", "content": f"a{i}"},
            ],
        }
        for i in range(20)
    ]

    train, test, report = vibeml.split_samples(rows, group_key="patient_id")

    assert report["group_overlap"] == 0
    assert len(train) + len(test) == 20

    dataset = tmp_path / "train.jsonl"
    dataset.write_text(
        '{"messages": [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]}\n',
        encoding="utf-8",
    )
    spec = vibeml.TrainingSpec(name="run", dataset=str(dataset))
    assert vibeml.validate_spec(spec) == []
    assert vibeml.plan_training(spec).cost_inr > 0
