import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def load_publish_module():
    path = os.path.join(ROOT, "site", "publish.py")
    spec = importlib.util.spec_from_file_location("keystone_site_publish", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["keystone_site_publish"] = module
    spec.loader.exec_module(module)
    return module
