"""Load the publisher without colliding with Python's stdlib `site` module."""

from __future__ import annotations

import importlib.util
import os
import sys

_PUBLISH_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "publish.py")


def load_publish_module():
    spec = importlib.util.spec_from_file_location("keystone_site_publish", _PUBLISH_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["keystone_site_publish"] = module
    spec.loader.exec_module(module)
    return module


def main(argv=None) -> int:
    return load_publish_module().main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
