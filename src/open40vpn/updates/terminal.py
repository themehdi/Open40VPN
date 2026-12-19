# SPDX-License-Identifier: GPL-3.0-or-later
# Open40VPN project source (2026).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Resolve a supported terminal without a shell or user-supplied command strings."""

from __future__ import annotations

import shutil

# Native GNOME/KDE launchers use argv after the option separator. EL9 and
# Fedora do not necessarily provide the Debian x-terminal-emulator name.
TERMINALS = (
    ("x-terminal-emulator", ("-e",)),
    # A custom command already opens a window; --new-window can also open
    # an empty shell when Ptyxis is started from a closed state.
    ("ptyxis", ("--",)),
    ("gnome-terminal", ("--window", "--")),
    ("konsole", ("-e",)),
    ("xterm", ("-e",)),
)


def update_terminal_command(command: list[str]) -> list[str] | None:
    for name, options in TERMINALS:
        terminal = shutil.which(name)
        if terminal:
            return [terminal, *options, *command]
    return None
