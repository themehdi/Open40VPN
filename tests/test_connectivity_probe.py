# SPDX-License-Identifier: GPL-3.0-or-later
from open40vpn.diagnostics.connectivity import check_packet_size
from open40vpn.diagnostics.model import CheckStatus
from open40vpn.diagnostics.subprocess_run import CommandResult


def test_ipv4_and_ipv6_packet_payload():
    for address, family, payload in [("192.0.2.1", "-4", "1372"), ("2001:db8::1", "-6", "1352")]:

        def run(argv, *, family=family, payload=payload, address=address, **kwargs):
            assert argv == [
                "ping",
                family,
                "-n",
                "-c",
                "1",
                "-W",
                "2",
                "-M",
                "do",
                "-s",
                payload,
                "--",
                address,
            ]
            return CommandResult(returncode=0)

        result = check_packet_size(
            address, 1400, include_network=True, which=lambda n: n, run_command=run
        )
        assert result.status is CheckStatus.PASS
        assert "does not prove VPN" in result.detail


def test_no_probe_without_explicit_valid_target():
    def forbidden(*args, **kwargs):
        raise AssertionError("Unexpected command")

    for target, include in [
        ("", True),
        ("192.0.2.1", False),
        ("--help", True),
        ("vpn.example", True),
        ("224.0.0.1", True),
    ]:
        assert (
            check_packet_size(
                target, 1400, include_network=include, which=forbidden, run_command=forbidden
            ).status
            is CheckStatus.NOT_TESTED
        )


def test_mtu_report_and_blocked_icmp_are_distinct():
    def test_result(stdout):
        return check_packet_size(
            "192.0.2.1",
            1400,
            include_network=True,
            which=lambda n: n,
            run_command=lambda *a, **k: CommandResult(returncode=1, stdout=stdout),
        )

    assert "Reported MTU: 1300" in test_result("Frag needed and DF set (mtu = 1300)").detail
    result = test_result("0 received")
    assert result.status is CheckStatus.WARNING
    assert "not proof" in result.detail
