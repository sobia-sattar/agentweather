"""Model registry: versioned local store with one champion per target, mirrored to Hopsworks."""
from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path

import joblib

from .config import state_dir
from .features import FEATURE_VERSION
from .store import hopsworks_project
from .util import read_json, write_json

log = logging.getLogger(__name__)
KEEP_VERSIONS = 3


class ModelRegistry:
    def __init__(self):
        self.dir = state_dir() / "models"
        self.dir.mkdir(exist_ok=True)
        self.pointer = self.dir / "champions.json"

    def champions(self) -> dict:
        return json.loads(self.pointer.read_text()) if self.pointer.exists() else {}

    def meta(self, target: str) -> dict | None:
        version = self.champions().get(target)
        if version is None:
            return None
        return json.loads((self.dir / target / f"v{version}" / "meta.json").read_text())

    def load(self, target: str):
        """Champion model, or None. Restores from Hopsworks on a machine with no local copy."""
        if target not in self.champions():
            self._pull(target)
        version = self.champions().get(target)
        if not version or not self.usable(target):
            return None
        return joblib.load(self.dir / target / f"v{version}" / "model.joblib")

    def usable(self, target: str) -> bool:
        """False without a champion, or when it was trained on an older feature set."""
        meta = self.meta(target)
        return bool(meta) and meta.get("feature_version") == FEATURE_VERSION

    def _versions(self, target: str) -> list[int]:
        return sorted(int(p.name[1:]) for p in (self.dir / target).glob("v*"))

    def register(self, target: str, model, meta: dict) -> dict:
        """Store a model and make it champion."""
        version = max(self._versions(target), default=0) + 1
        path = self.dir / target / f"v{version}"
        path.mkdir(parents=True)
        joblib.dump(model, path / "model.joblib", compress=3)
        meta = {**meta, "feature_version": FEATURE_VERSION, "target": target, "version": version, "model": model.name, "family": model.family}
        (path / "meta.json").write_text(json.dumps(meta, indent=1))
        self._point(target, version)
        for old in self._versions(target)[:-KEEP_VERSIONS]:
            shutil.rmtree(self.dir / target / f"v{old}")
        self._push(target, path, meta)
        return meta

    def sync(self) -> dict[str, bool]:
        """Push every champion that Hopsworks does not have yet, such as those trained before the key was set."""
        sent = read_json(state_dir() / "hopsworks_sync.json", {})
        return {t: sent.get(f"model:{t}") == v or self._push(t, self.dir / t / f"v{v}", self.meta(t))
                for t, v in self.champions().items()}

    def _point(self, target, version):
        tmp = self.pointer.with_suffix(".tmp")
        tmp.write_text(json.dumps({**self.champions(), target: version}, indent=1))
        tmp.replace(self.pointer)

    # -- Hopsworks ---------------------------------------------------------
    def _push(self, target: str, path: Path, meta: dict) -> bool:
        try:
            project = hopsworks_project()
            if project is None:
                return False
            metrics = {k: float(v) for k, v in meta.get("gate", {}).items() if isinstance(v, (int, float))}
            project.get_model_registry().python.create_model(
                name=f"agentweather_{target}", metrics=metrics,
                description=f"{meta['family']} ({meta['model']}), trained to {meta['trained_to']}").save(
                str(path), keep_original_files=True)
            mark_file = state_dir() / "hopsworks_sync.json"
            write_json(mark_file, {**read_json(mark_file, {}), f"model:{target}": meta["version"]})
            return True
        except Exception as exc:
            log.warning("Hopsworks registry push of %s failed: %s", target, exc)
            return False

    def _pull(self, target: str) -> None:
        """Only promoted models are ever pushed, so the newest version is the champion."""
        try:
            project = hopsworks_project()
            if project is None:
                return
            found = project.get_model_registry().get_models(f"agentweather_{target}")
            if not found:
                return
            source = Path(max(found, key=lambda m: m.version).download())
            meta = json.loads(next(source.rglob("meta.json")).read_text())
            path = self.dir / target / f"v{meta['version']}"
            shutil.copytree(next(source.rglob("meta.json")).parent, path, dirs_exist_ok=True)
            self._point(target, meta["version"])
        except Exception as exc:
            log.warning("Hopsworks registry pull of %s failed: %s", target, exc)
