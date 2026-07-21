import importlib
import pkgutil
import sys

import pipeline


def test_normal_pipeline_imports_do_not_load_bpy():
    sys.modules.pop("bpy", None)

    for module in pkgutil.walk_packages(pipeline.__path__, prefix="pipeline."):
        importlib.import_module(module.name)

    assert "bpy" not in sys.modules
