# SPDX-License-Identifier: GPL-3.0-or-later
from dataclasses import replace

from open40vpn.vpn.models import ConnectionState, VpnErrorCode, VpnSnapshot
from open40vpn.vpn.progress import ConnectionProgress, failure_guidance


def test_progress_tracks_observed_stages_and_resets_at_attempt_boundary():
    progress = ConnectionProgress()
    snapshot = VpnSnapshot(ConnectionState.STARTING, "a", "A", None, None, None, attempt_id=1)
    assert "Starting helper" in progress.observe(snapshot)
    waiting = replace(snapshot, state=ConnectionState.WAITING_FOR_AUTH)
    assert "Starting helper → Waiting for SSO" in progress.observe(waiting)
    assert progress.observe(waiting).count("Waiting for SSO") == 1
    failed = replace(
        snapshot, state=ConnectionState.FAILED, error_code=VpnErrorCode.IKE_AUTH_TIMEOUT
    )
    text = progress.observe(failed)
    assert "Failed" in text and "ike_auth_timeout" in text
    assert "credentials" in text
    next_attempt = replace(snapshot, attempt_id=2)
    assert "Waiting for SSO" not in progress.observe(next_attempt)
    assert progress.observe(replace(snapshot, state=ConnectionState.DISCONNECTED)) == ""


def test_cert_guidance_never_recommends_accepting_unverified_cert():
    assert "trusted administrator" in failure_guidance(VpnErrorCode.CERTIFICATE_CHANGED)


def test_connecting_does_not_claim_success_before_backend_reports_it():
    progress = ConnectionProgress()
    snapshot = VpnSnapshot(
        ConnectionState.CONNECTING, "a", "A", None, None, None, vpn_backend="ipsec"
    )
    assert "Awaiting IPsec negotiation" in progress.observe(snapshot)
    assert "Connected" not in progress.observe(snapshot)


def test_gui_progress_shows_classified_failure(qapp, profile_manager):
    from PySide6.QtWidgets import QLabel

    from open40vpn.gui.connection_page import ConnectionPage
    from tests.vpn_fakes import VpnHarness

    page = ConnectionPage(profile_manager, VpnHarness().backend, locator=lambda: "/usr/bin/false")
    page.apply_snapshot(
        VpnSnapshot(ConnectionState.FAILED, "a", "A", VpnErrorCode.ROUTE_FAILED, "Failure", None)
    )
    label = page.findChild(QLabel, "connectionProgress")
    assert label is not None and not label.isHidden()
    assert "route_failed" in label.text()
