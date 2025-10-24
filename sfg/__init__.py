import os

# Shim so that `import sfg` works while implementation lives under `scripts/sfg`
_repo_root = os.path.dirname(os.path.dirname(__file__))
_alt = os.path.join(_repo_root, "scripts", "sfg")
if os.path.isdir(_alt) and _alt not in __path__:
    __path__.insert(0, _alt)
