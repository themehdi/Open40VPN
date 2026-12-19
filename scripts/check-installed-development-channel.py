#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify installed update-channel isolation without network or VPN access."""

import base64
import os
import sys

from open40vpn import __version__
from open40vpn.updates.checker import (
    GITHUB_API_LATEST,
    GITHUB_API_ROOT,
    check_development_update,
    check_for_update,
)


def main():
    assert os.geteuid() != 0
    assert __version__ == sys.argv[1]
    seen = []
    revision = "a" * 40

    def fake(url):
        seen.append(url)
        if url == GITHUB_API_LATEST:
            return {
                "tag_name": f"v{__version__}",
                "html_url": f"https://github.com/themehdi/Open40VPN/releases/tag/v{__version__}",
                "draft": False,
                "prerelease": False,
            }
        if url == f"{GITHUB_API_ROOT}/commits/development":
            return {"sha": revision}
        if url == f"{GITHUB_API_ROOT}/contents/pyproject.toml?ref={revision}":
            return {
                "encoding": "base64",
                "content": base64.b64encode(b'version = "99.0.0"\n').decode(),
            }
        raise AssertionError(f"Unexpected update endpoint: {url}")

    stable = check_for_update(__version__, fetcher=fake)
    assert stable.status == "up_to_date" and stable.latest == __version__
    development = check_development_update(__version__, fetcher=fake)
    assert development.status == "update_available" and development.latest == "99.0.0"
    assert development.channel == "development" and development.revision == revision
    assert seen == [
        GITHUB_API_LATEST,
        f"{GITHUB_API_ROOT}/commits/development",
        f"{GITHUB_API_ROOT}/contents/pyproject.toml?ref={revision}",
    ]
    print(f"Installed v{__version__}: stable and development channels are isolated.")


if __name__ == "__main__":
    main()
