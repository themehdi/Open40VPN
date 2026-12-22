# SPDX-License-Identifier: GPL-3.0-or-later
"""Present observed connection stages and actionable, non-secret failure guidance."""

from __future__ import annotations

from dataclasses import dataclass, field

from open40vpn.vpn.models import ConnectionState, VpnErrorCode, VpnSnapshot

_STAGE = {
    ConnectionState.STARTING: ("Starting helper", "Awaiting VPN helper startup and authorization."),
    ConnectionState.CONNECTING: ("Negotiating tunnel", "Awaiting authentication and tunnel setup."),
    ConnectionState.WAITING_FOR_AUTH: ("Waiting for SSO", "Complete sign-in in the browser."),
    ConnectionState.WAITING_FOR_CERTIFICATE_TRUST: (
        "Certificate review",
        "Verify the gateway certificate fingerprint before accepting.",
    ),
    ConnectionState.CONNECTED: ("Connected", "The backend reports that the tunnel is up."),
    ConnectionState.DISCONNECTING: ("Disconnecting", "Awaiting tunnel cleanup."),
    ConnectionState.CLOSING: ("Closing", "Awaiting cleanup before exit."),
    ConnectionState.FAILED: ("Failed", "See the failure guidance and Diagnostics."),
}

_FAILURE_GROUPS = (
    (
        {
            VpnErrorCode.IKE_SA_INIT_TIMEOUT,
            VpnErrorCode.IKE_NEGOTIATION_TIMEOUT,
            VpnErrorCode.GATEWAY_UNREACHABLE,
        },
        "Check gateway reachability, UDP 500/4500 for IPsec, and gateway-side logs.",
    ),
    (
        {VpnErrorCode.IPSEC_PROPOSAL_MISMATCH, VpnErrorCode.IPSEC_CHILD_SA_FAILED},
        "Compare the IKE/ESP proposals, DH/PFS groups and selectors with the gateway.",
    ),
    (
        {
            VpnErrorCode.AUTH_FAILURE,
            VpnErrorCode.IPSEC_PSK_FAILURE,
            VpnErrorCode.IPSEC_XAUTH_FAILURE,
            VpnErrorCode.IPSEC_EAP_FAILURE,
            VpnErrorCode.IKE_AUTH_TIMEOUT,
        },
        "Verify the configured authentication method, credentials and gateway authentication logs.",
    ),
    (
        {
            VpnErrorCode.SAML_TIMEOUT,
            VpnErrorCode.SAML_FAILED,
            VpnErrorCode.BROWSER_FAILED,
            VpnErrorCode.IPSEC_SAML_HTTP_REJECTED,
            VpnErrorCode.IPSEC_SAML_CONNECT_FAILED,
            VpnErrorCode.IPSEC_SAML_HTTP_UNKNOWN,
        },
        "Check the sign-in browser, SAML service port and identity provider response.",
    ),
    (
        {
            VpnErrorCode.CERTIFICATE_CHANGED,
            VpnErrorCode.CERTIFICATE_UNTRUSTED,
            VpnErrorCode.INVALID_AUTH_URL,
        },
        "Verify the gateway identity through a trusted administrator before retrying.",
    ),
    (
        {
            VpnErrorCode.ROUTE_FAILED,
            VpnErrorCode.DNS_FAILED,
            VpnErrorCode.DNS_RESOLUTION_FAILED,
            VpnErrorCode.PPP_FAILED,
            VpnErrorCode.IPSEC_VIP_FAILED,
        },
        "Run Diagnostics and inspect the tunnel interface, routes and DNS settings.",
    ),
    (
        {VpnErrorCode.PRIVILEGE_DENIED},
        "Approve the desktop polkit administrator prompt. In XRDP/VNC, ensure a "
        "polkit authentication agent is running in this session; contact your administrator "
        "if the action is denied. Do not launch Open40VPN with sudo.",
    ),
    (
        {
            VpnErrorCode.HELPER_NOT_AVAILABLE,
            VpnErrorCode.HELPER_VERSION_MISMATCH,
            VpnErrorCode.HELPER_CAPABILITY_MISMATCH,
            VpnErrorCode.HELPER_STARTUP_FAILED,
            VpnErrorCode.POLKIT_UNAVAILABLE,
            VpnErrorCode.IPSEC_BACKEND_MISSING,
            VpnErrorCode.IPSEC_DAEMON_START_FAILED,
            VpnErrorCode.OPENFORTIVPN_MISSING,
        },
        "Check the VPN components, installed helper version and authorization in Diagnostics.",
    ),
)


def failure_guidance(code: VpnErrorCode | None) -> str:
    for codes, guidance in _FAILURE_GROUPS:
        if code in codes:
            return guidance
    return "Review the redacted Logs and run Diagnostics before retrying."


@dataclass
class ConnectionProgress:
    """Bounded stage history for the currently observed connection attempt."""

    attempt: tuple[str | None, int | None] | None = None
    steps: list[str] = field(default_factory=list)

    def observe(self, snapshot: VpnSnapshot) -> str:
        key = (snapshot.profile_id, snapshot.attempt_id)
        if key != self.attempt:
            self.attempt = key
            self.steps.clear()
        if snapshot.state is ConnectionState.DISCONNECTED and not snapshot.reconnect_pending:
            self.steps.clear()
            return ""
        if snapshot.reconnect_pending:
            stage = "Retry scheduled"
            description = (
                f"Automatic retry {snapshot.reconnect_attempt} of {snapshot.reconnect_limit} "
                f"after {snapshot.reconnect_delay_seconds:g} seconds."
            )
        elif snapshot.state in _STAGE:
            stage, description = _STAGE[snapshot.state]
            if snapshot.state is ConnectionState.CONNECTING and snapshot.vpn_backend == "ipsec":
                description = "Awaiting IPsec negotiation and tunnel installation."
            if snapshot.state is ConnectionState.FAILED:
                code = snapshot.error_code
                if code is not None:
                    description = f"Error: {code.value}. {failure_guidance(code)}"
                else:
                    description = failure_guidance(None)
        else:
            return ""
        if not self.steps or self.steps[-1] != stage:
            self.steps.append(stage)
            self.steps[:] = self.steps[-8:]
        return f"Observed stages: {' → '.join(self.steps)}\n{description}"
