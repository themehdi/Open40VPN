# SPDX-License-Identifier: GPL-3.0-or-later
from dataclasses import replace

from open40vpn.diagnostics.checks import InterfaceInfo
from open40vpn.diagnostics.model import CheckStatus
from open40vpn.diagnostics.routing import inspect_routes, inspect_split_dns
from open40vpn.diagnostics.subprocess_run import CommandResult
from open40vpn.profiles.model import build_profile
from open40vpn.vpn.models import ConnectionState, VpnSnapshot


def _active(vpn_type="ssl"):
    profile = build_profile(name="Test", gateway="vpn.example.com", vpn_type=vpn_type)
    snapshot = VpnSnapshot(ConnectionState.CONNECTED, profile.id, profile.name, None, None, None)
    return snapshot, profile


def test_ssl_routes_show_default_ipv6_and_mtu():
    snapshot, profile = _active()
    calls = []

    def run(argv, **kwargs):
        calls.append(argv)
        if "-4" in argv:
            return CommandResult(
                returncode=0,
                stdout='[{"dst":"default","dev":"ppp2","mtu":1350,"private":"secret"}]',
            )
        return CommandResult(returncode=0, stdout='[{"dst":"2001:db8::/32","dev":"ppp2"}]')

    result = inspect_routes(
        snapshot,
        profile,
        InterfaceInfo("ppp2"),
        include_network=True,
        which=lambda name: name,
        run_command=run,
    )
    assert result.status is CheckStatus.INFO
    assert "2 observed routes" in result.summary
    assert "0.0.0.0/0 dev ppp2 mtu 1350" in result.detail
    assert "2001:db8::/32" in result.detail
    assert "secret" not in result.detail
    assert all(call[-2:] == ["dev", "ppp2"] for call in calls)


def test_ipsec_routes_without_tunnel_interface_and_partial_result():
    snapshot, profile = _active("ipsec")

    def run(argv, **kwargs):
        assert argv[-2:] == ["table", "220"]
        if "-6" in argv:
            return CommandResult(returncode=2, stderr="sensitive error")
        return CommandResult(returncode=0, stdout='[{"dst":"10.0.0.0/8","mtu":1280}]')

    result = inspect_routes(
        snapshot,
        profile,
        None,
        include_network=True,
        which=lambda name: name,
        run_command=run,
    )
    assert "table 220 (system-wide)" in result.summary
    assert "IPv6 unavailable" in result.summary
    assert "10.0.0.0/8 mtu 1280" in result.detail
    assert "sensitive error" not in result.detail


def test_split_dns_per_link_and_partial_results():
    snapshot, profile = _active()
    outputs = {
        "dns": "Global: 192.0.2.53\nLink 8 (ppp2): 10.2.3.4 2001:db8::53 password=secret",
        "domain": "Link 8 (ppp2): ~corp.example ~.\nLink 2 (eth0): local.example",
    }

    def run(argv, **kwargs):
        if argv[-1] == "default-route":
            return CommandResult(timed_out=True)
        return CommandResult(returncode=0, stdout=outputs[argv[-1]])

    result = inspect_split_dns(
        snapshot,
        profile,
        include_network=True,
        which=lambda name: name,
        run_command=run,
    )
    assert result.status is CheckStatus.INFO
    assert "Partial result" in result.summary
    assert "Link 8 (ppp2); DNS=10.2.3.4, 2001:db8::53; domains=~corp.example, ~." in result.detail
    assert "default=?" in result.detail
    assert "secret" not in result.detail


def test_checks_do_not_probe_disconnected_wrong_profile_or_local_refresh():
    snapshot, profile = _active()

    def forbidden(*args, **kwargs):
        raise AssertionError("Unexpected command")

    for state, active, include in (
        (replace(snapshot, state=ConnectionState.DISCONNECTED), profile, True),
        (replace(snapshot, profile_id="different"), profile, True),
        (snapshot, profile, False),
    ):
        results = (
            inspect_routes(state, active, None, include_network=include, which=forbidden),
            inspect_split_dns(state, active, include_network=include, which=forbidden),
        )
        assert all(result.status is CheckStatus.NOT_TESTED for result in results)
