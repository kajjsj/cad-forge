"""Shared stage description: model + camera + lights as plain data.

Every renderer and the browser viewer consume this same JSON contract.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import List, Optional


@dataclass
class CameraSpec:
    position: List[float]
    target: List[float]
    fov_deg: float = 45.0
    near: float = 0.1
    far: float = 500.0


@dataclass
class SunSpec:
    direction: List[float]          # unit vector pointing FROM the sun TO the scene
    color: str = "#fff4e0"
    intensity: float = 3.0
    cast_shadows: bool = True


@dataclass
class SceneDescription:
    name: str = "scene"
    camera: CameraSpec = field(default_factory=lambda: CameraSpec(position=[12, 8, 14], target=[0, 2, 0]))
    sun: SunSpec = field(default_factory=SunSpec)
    background: str = "#cfe4f0"
    ground_shadow: bool = True      # shadow-catcher ground plane under the model
    env_intensity: float = 0.9      # HDRI-style ambient environment strength
    ssao: bool = True
    tone_mapping: str = "aces"      # "aces" | "neutral" | "none"
    exposure: float = 1.0

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)

    @staticmethod
    def from_dict(data: dict) -> "SceneDescription":
        camera = CameraSpec(**data.pop("camera"))
        sun = SunSpec(**data.pop("sun"))
        return SceneDescription(camera=camera, sun=sun, **data)

    @staticmethod
    def load(path: Path) -> "SceneDescription":
        return SceneDescription.from_dict(json.loads(Path(path).read_text()))

    def save(self, path: Path) -> None:
        Path(path).write_text(self.to_json())
