# SPDX-License-Identifier: GPL-3.0-or-later
"""Terminal argv selection for supported Linux desktop environments."""

from open40vpn.updates.terminal import update_terminal_command


def test_supported_native_terminals_use_separate_argv(monkeypatch) -> None:
    command = ["/usr/bin/python3", "-I", "/usr/libexec/open40vpn/update.py", "--version", "2.7.2"]
    expected_terminals = (
        ("x-terminal-emulator", ("-e",)),
        ("ptyxis", ("--",)),
        ("gnome-terminal", ("--window", "--")),
        ("konsole", ("-e",)),
        ("xterm", ("-e",)),
    )
    for name, options in expected_terminals:
        monkeypatch.setattr(
            "open40vpn.updates.terminal.shutil.which",
            lambda candidate, chosen=name: f"/usr/bin/{chosen}" if candidate == chosen else None,
        )
        assert update_terminal_command(command) == [f"/usr/bin/{name}", *options, *command]


def test_no_terminal_returns_none(monkeypatch) -> None:
    monkeypatch.setattr("open40vpn.updates.terminal.shutil.which", lambda _name: None)
    assert update_terminal_command(["/usr/bin/python3"]) is None
