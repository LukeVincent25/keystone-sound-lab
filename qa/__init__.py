"""Automated producer audit gate for Keystone rave masters."""

__all__ = ["analyze_track", "audit_paths"]


def __getattr__(name):
    if name in __all__:
        from qa import audit as _audit
        return getattr(_audit, name)
    raise AttributeError(name)
