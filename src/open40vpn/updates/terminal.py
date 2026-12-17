# SPDX-License-Identifier: GPL-3.0-or-later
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
