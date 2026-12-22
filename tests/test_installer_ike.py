# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the installer's real IKE check with simulated service state."""

import os
import pty
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = (
    (ROOT / "install.sh")
    .read_text(encoding="utf-8")
    .split("# BEGIN IKE SERVICE CHECK", 1)[1]
    .split("# END IKE SERVICE CHECK", 1)[0]
)

# Never invoke a real sudo or service manager. Files carry mock state between
# subshells, just as systemctl and ss would observe external process state.
MOCKS = r"""
systemctl() {
  [[ "$*" == "is-active --quiet strongswan-starter.service" ]]
}
sudo() {
  case "$1" in
    ss)
      [[ "$SCENARIO" != ss_error ]] || return 1
      [[ "$SCENARIO" != free ]] || return 0
      if [[ -e "$STATE/stopped" && "$SCENARIO" != persistent ]]; then return 0; fi
      if [[ "$SCENARIO" == unknown ]]; then
        echo 'UNCONN 0 0 0.0.0.0:500 0.0.0.0:*'
      elif [[ "$SCENARIO" == mixed ||
              ( "$SCENARIO" == ownership_changed && -e "$STATE/checked" ) ]]; then
        echo 'UNCONN 0 0 0.0.0.0:500 0.0.0.0:*' \
          'users:(("charon",pid=123,fd=14),("other",pid=789,fd=15))'
      else
        echo 'UNCONN 0 0 0.0.0.0:500 0.0.0.0:* users:(("charon",pid=123,fd=14))'
        echo 'UNCONN 0 0 0.0.0.0:4500 0.0.0.0:* users:(("charon",pid=123,fd=15))'
      fi
      ;;
    grep)
      [[ "$*" == *"/proc/123/cgroup" ]]
      ;;
    env)
      case "$3 $4" in
        'ipsec statusall')
          [[ "$SCENARIO" != status_error ]] || return 1
          echo 'Connections:'
          if [[ "$SCENARIO" == configured ||
                  ( "$SCENARIO" == state_changed && -e "$STATE/checked" ) ]]; then
            echo '  corporate: my-system-vpn'
          fi
          if [[ "$SCENARIO" == active ]]; then
            echo 'Security Associations (1 up, 0 connecting):'
          elif [[ "$SCENARIO" == connecting ]]; then
            echo 'Security Associations (0 up, 1 connecting):'
          else
            echo 'Security Associations (0 up, 0 connecting):'
            echo '  none'
          fi
          touch "$STATE/checked"
          ;;
        'swanctl --list-conns')
          [[ "$SCENARIO" != vici_error ]] || return 1
          if [[ "$SCENARIO" == vici_configured ]]; then echo 'managed-connection'; fi
          ;;
        'swanctl --list-sas')
          if [[ "$SCENARIO" == vici_active ]]; then echo 'managed-tunnel'; fi
          ;;
        *) return 99 ;;
      esac
      ;;
    systemctl)
      [[ "$*" == "systemctl disable --now strongswan-starter.service" ]] || return 99
      [[ "$SCENARIO" != disable_error ]] || return 1
      touch "$STATE/stopped"
      ;;
    *) return 99 ;;
  esac
}
"""


def exercise(scenario, *, answer=None, allow=False, check_only=False):
    with tempfile.TemporaryDirectory() as directory:
        env = {
            **os.environ,
            "SCENARIO": scenario,
            "STATE": directory,
            "ALLOW_DISABLE": str(int(allow)),
            "CHECK_IKE_ONLY": str(int(check_only)),
        }
        argv = ["bash", "-euo", "pipefail", "-c", CHECK + MOCKS + "\ncheck_ike_ports\n"]
        if answer is None:
            result = subprocess.run(
                argv, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10
            )
        else:
            master, slave = pty.openpty()
            try:
                os.write(master, answer.encode() + b"\n")
                result = subprocess.run(
                    argv, env=env, stdin=slave, capture_output=True, text=True, timeout=10
                )
            finally:
                os.close(master)
                os.close(slave)
        return (
            result.returncode,
            result.stdout + result.stderr,
            (Path(directory) / "stopped").exists(),
        )


class InstallerIKETests(unittest.TestCase):
    def test_free_ports(self):
        code, output, stopped = exercise("free")
        self.assertEqual(code, 0)
        self.assertFalse(stopped)
        self.assertIn("available", output)

    def test_interactive_consent(self):
        code, output, stopped = exercise("idle", answer="y")
        self.assertEqual(code, 0)
        self.assertTrue(stopped)
        self.assertIn("Type y", output)
        self.assertIn("sudo systemctl enable --now strongswan-starter.service", output)

    def test_decline_or_default_is_explained(self):
        for answer in ("n", "", None):
            with self.subTest(answer=answer):
                code, output, stopped = exercise("idle", answer=answer)
                self.assertEqual(code, 2)
                self.assertFalse(stopped)
                self.assertIn("No rebuild or reinstall is needed", output)
                self.assertIn("--check-ike", output)

    def test_explicit_unattended_consent(self):
        code, _, stopped = exercise("idle", allow=True)
        self.assertEqual(code, 0)
        self.assertTrue(stopped)

    def test_recovery_only_does_not_claim_installation(self):
        code, output, stopped = exercise("idle", check_only=True, answer="n")
        self.assertEqual(code, 2)
        self.assertFalse(stopped)
        self.assertNotIn("have been installed", output)
        code, _, stopped = exercise("idle", check_only=True, answer="y")
        self.assertEqual(code, 0)
        self.assertTrue(stopped)

    def test_configured_active_unknown_or_unverifiable_daemons_are_protected(self):
        for scenario in (
            "configured",
            "active",
            "connecting",
            "vici_configured",
            "vici_active",
            "vici_error",
            "status_error",
            "unknown",
            "mixed",
        ):
            with self.subTest(scenario=scenario):
                code, output, stopped = exercise(scenario, allow=True)
                self.assertEqual(code, 2)
                self.assertFalse(stopped)
                self.assertIn("No VPN service will be stopped", output)

    def test_service_and_ownership_rechecked(self):
        for scenario in ("state_changed", "ownership_changed"):
            with self.subTest(scenario=scenario):
                code, output, stopped = exercise(scenario, answer="y")
                self.assertEqual(code, 2)
                self.assertFalse(stopped)
                self.assertIn("changed; leaving all services running", output)

    def test_ports_still_occupied_after_disable(self):
        code, output, stopped = exercise("persistent", allow=True)
        self.assertEqual(code, 2)
        self.assertTrue(stopped)
        self.assertIn("still occupied", output)

    def test_service_manager_failure(self):
        code, output, stopped = exercise("disable_error", allow=True)
        self.assertEqual(code, 2)
        self.assertFalse(stopped)
        self.assertIn("Could not disable", output)

    def test_socket_inspection_failure(self):
        code, output, stopped = exercise("ss_error", allow=True)
        self.assertEqual(code, 1)
        self.assertFalse(stopped)
        self.assertIn("Unable to verify", output)
