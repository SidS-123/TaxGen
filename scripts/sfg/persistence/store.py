import os
import json
import pandas as pd
from typing import Any

class Store:
    def __init__(self, base_dir: str = "data"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)
        self.meta_file = os.path.join(self.base_dir, "metadata.json")
        if not os.path.exists(self.meta_file):
            with open(self.meta_file, "w") as f:
                json.dump({}, f)

    def save_profile(self, profile: Any, filename: str = None) -> str:
        # Accept either a dataclass/object with to_dict() or a plain dict
        if hasattr(profile, "to_dict") and callable(getattr(profile, "to_dict")):
            data = profile.to_dict()
            seed = getattr(profile, "seed", None)
        elif isinstance(profile, dict):
            data = profile
            seed = data.get("seed")
        else:
            # Fallback: try to serialize via json.dumps
            try:
                data = json.loads(json.dumps(profile))
                seed = data.get("seed") if isinstance(data, dict) else None
            except Exception:
                data = {"repr": repr(profile)}
                seed = None

        fname = filename or f"profile_{seed or 'na'}.json"
        path = os.path.join(self.base_dir, fname)
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
        self._register(path)
        return path

    def save_dataframe(self, df: pd.DataFrame, filename: str) -> str:
        path = os.path.join(self.base_dir, filename)
        df.to_csv(path, index=False)
        self._register(path)
        return path

    def _register(self, path: str):
        try:
            with open(self.meta_file, "r+") as f:
                data = json.load(f)
                data[path] = True
                f.seek(0)
                json.dump(data, f, indent=2)
                f.truncate()
        except Exception:
            pass

    def list_items(self):
        """Return a list of stored item metadata (simple list of paths)."""
        try:
            with open(self.meta_file, "r") as f:
                data = json.load(f)
            # return as list of dicts for convenient DataFrame construction
            return [{"path": p} for p in sorted(data.keys())]
        except Exception:
            return []

    def register_pdf(self, path: str):
        """Convenience to register an exported PDF path in metadata."""
        self._register(path)
        return path
