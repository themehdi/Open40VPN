# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the reversible migration without editing a live package."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/enable-development-channel-2.7.4.py"
spec = importlib.util.spec_from_file_location("development_migration", SCRIPT)
assert spec is not None and spec.loader is not None
migration = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migration)


def test_migration_is_exact_idempotent_and_reversible() -> None:
    before = b'branch = "main"\n'
    after = b'branch = "development"\n'
    patch = ("test.py", migration.digest(before), migration.digest(after), b"main", b"development")
    assert migration.prepare_patch(before, patch) == after
    assert migration.prepare_patch(after, patch) == after
    assert migration.prepare_patch(after, patch, undo=True) == before
    assert migration.prepare_patch(before, patch, undo=True) == before
    with pytest.raises(RuntimeError, match="does not match"):
        migration.prepare_patch(before + b"# modified\n", patch)


def test_replace_preserves_file_permissions(tmp_path) -> None:
    nested = tmp_path / "migration"
    nested.mkdir()
    path = nested / "checker.py"
    path.write_bytes(b"old")
    path.chmod(0o640)
    migration.atomic_replace(path, b"new")
    assert path.read_bytes() == b"new"
    assert path.stat().st_mode & 0o777 == 0o640
    assert sorted(p.name for p in nested.iterdir()) == ["checker.py"]
