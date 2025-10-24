from typing import Any


def get_field(obj: Any, name: str, default=None):
    """Return attribute or mapping value for `name` from obj.

    Works with dataclass-like objects (hasattr/getattr) and mapping-like objects (dict).
    """
    if obj is None:
        return default
    if hasattr(obj, name):
        return getattr(obj, name)
    try:
        return obj.get(name, default)  # type: ignore
    except Exception:
        return default
