import importlib.util
from pathlib import Path

import pytest


spec = importlib.util.spec_from_file_location(
    "dependency_audit", Path(__file__).resolve().parents[1] / "scripts/audit_dependencies.py"
)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def test_audit_includes_optional_and_platform_packages_and_deduplicates():
    registry = {"registry": "https://pypi.org/simple"}
    package = lambda name, version: {"name": name, "version": version, "source": registry}
    lock = {"package": [package("torch", "2.15.0"), package("keras", "3.16.0"),
                        package("torch", "2.15.0+cpu"),
                        {"name": "local", "version": "1", "source": {"editable": "."}}]}
    assert audit.locked_requirements(lock) == "keras==3.16.0\ntorch==2.15.0\n"


def test_audit_refuses_an_empty_scan():
    with pytest.raises(ValueError, match="empty audit"):
        audit.locked_requirements({"package": []})
