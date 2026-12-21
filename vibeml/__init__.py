"""VibeML SDK — the branded facade over the ``vsptrainagents`` engine.

The import name is ``vibeml`` even though the PyPI distribution is
``vibeml-studio`` (the bare ``vibeml`` dist name belongs to an unrelated
placeholder package).  Everything heavy is imported lazily, mirroring
``vsptrainagents``: importing this package never pulls in torch.
"""

from __future__ import annotations

import importlib

__version__ = "0.1.10"
__author__ = "Vishnu Suresh Perumbavoor"

_LAZY: dict[str, str] = {
    "audit_jsonl": "vsptrainagents.datasets.audit",
    "audit_samples": "vsptrainagents.datasets.audit",
    "find_group_overlap": "vsptrainagents.datasets.audit",
    "split_jsonl": "vsptrainagents.datasets.audit",
    "split_samples": "vsptrainagents.datasets.audit",
    "clean_jsonl": "vsptrainagents.datasets.clean",
    "clean_samples": "vsptrainagents.datasets.clean",
    "mask_pii": "vsptrainagents.datasets.pii",
    "TrainingSpec": "vsptrainagents.trainers.planner",
    "plan_training": "vsptrainagents.trainers.planner",
    "validate_spec": "vsptrainagents.trainers.planner",
    "train_persona": "vsptrainagents.trainers.persona",
}

__all__ = [*_LAZY, "__version__"]


def __getattr__(name: str):
    """Resolve SDK exports from the engine package on first use."""
    module_name = _LAZY.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return getattr(importlib.import_module(module_name), name)
