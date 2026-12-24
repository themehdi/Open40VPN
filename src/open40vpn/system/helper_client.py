# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""GUI-side helper client: in-process (tests) and polkit-backed (production)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from open40vpn.diagnostics.sanitization import sanitize_diagnostic_text
from open40vpn.helper.handshake import is_valid_helper_version, parse_helper_hello_output
from open40vpn.helper.ike_ports import free_ike_port_report
from open40vpn.helper.protocol import (
    HELPER_CAPABILITIES,
    HELPER_VERSION,
    INSTALLED_HELPER_PATH,
    PROTOCOL_VERSION,
    ConnectRequest,
    HelperError,
    HelperEvent,
    HelperEventKind,
    HelperProbe,
    event_from_payload,
    helper_has_capabilities,
)
from open40vpn.helper.service import HelperService, SwanctlCommandResult
from open40vpn.helper.validation import (
    connect_request_from_fields,
    required_helper_capabilities_for_request,
)
from open40vpn.vpn.capabilities import OpenfortivpnCapabilities
from open40vpn.vpn.ipsec.detect import IpsecBackendCapabilities
from open40vpn.vpn.process import ProcessFactory, default_process_factory

HelperListener = Callable[[HelperEvent], None]
Selector = Callable[[bool], OpenfortivpnCapabilities | None]
Which = Callable[[str], str | None]
PathExists = Callable[[str], bool]
PopenFactory = Callable[..., subprocess.Popen[str]]
_DENIED = "Authorization for privileged VPN access was denied."
_VERSION_MISMATCH = "Privileged helper version does not match the GUI."
_CAPABILITY_MISMATCH = (
    "The installed privileged helper does not support this connection. "
    "From this checkout run: sudo ./scripts/install-dev-helper.sh"
)
_STARTUP_FAILED = "The privileged VPN helper failed to start."
_DETAIL_LIMIT = 400
_AUTHORIZATION_TIMEOUT = 120.0


class HelperClient(Protocol):
    """Unprivileged client used by VpnBackend."""

    def probe(self) -> HelperProbe: ...

    def connect(
        self,
        request: ConnectRequest,
        listener: HelperListener,
        credentials: object | None = None,
    ) -> None: ...

    def disconnect(self, *, wait: bool = True, grace_seconds: float | None = None) -> None: ...

    def request_traffic(self, request_id: str) -> None: ...

    def close(self) -> None: ...

    def is_running(self) -> bool: ...

    def pid(self) -> int | None: ...

    def argv(self) -> tuple[str, ...]: ...

    @property
    def process(self) -> object | None: ...


class InProcessHelperClient:
    """Test/dev client that uses HelperService in-process. Never calls pkexec."""

    def __init__(
        self,
        *,
        process_factory: ProcessFactory = default_process_factory,
        selector: Selector | None = None,
        installed: bool = True,
        helper_version: str = HELPER_VERSION,
        polkit_available: bool = True,
        denied: bool = False,
        version_mismatch: bool = False,
        capabilities: tuple[str, ...] | None = None,
        grace_seconds: float = 5.0,
        ipsec_discover=None,
        swanctl_runner=None,
        vici_wait=None,
        runtime_dir_factory=None,
        ike_port_probe=None,
        openconnect_factory=None,
    ) -> None:
        self._probe_installed = installed
        self._probe_version = helper_version
        self._polkit_available = polkit_available
        self._denied = denied
        self._version_mismatch = version_mismatch
        self._capabilities = HELPER_CAPABILITIES if capabilities is None else capabilities
        self._service = HelperService(
            process_factory=process_factory,
            selector=selector,
            grace_seconds=grace_seconds,
            ipsec_discover=ipsec_discover or _unavailable_ipsec,
            swanctl_runner=swanctl_runner or _noop_swanctl,
            vici_wait=vici_wait or (lambda path, timeout: True),
            runtime_dir_factory=runtime_dir_factory,
            ike_port_probe=ike_port_probe or free_ike_port_report,
            **({"openconnect_factory": openconnect_factory} if openconnect_factory else {}),
        )
        self._listener: HelperListener | None = None

    @property
    def process(self) -> object | None:
        return self._service.process

    def probe(self) -> HelperProbe:
        if not self._probe_installed:
            return HelperProbe(
                installed=False,
                helper_path=None,
                helper_version=None,
                polkit_available=self._polkit_available,
                authorization_mechanism="polkit",
                status="missing",
            )
        path = resolve_helper_path()
        if not self._polkit_available:
            return HelperProbe(
                installed=True,
                helper_path=path,
                helper_version=self._probe_version,
                polkit_available=False,
                authorization_mechanism="polkit",
                status="polkit_unavailable",
                capabilities=self._capabilities,
            )
        if self._version_mismatch:
            return HelperProbe(
                installed=True,
                helper_path=path,
                helper_version=self._probe_version,
                polkit_available=True,
                authorization_mechanism="polkit",
                status="version_mismatch",
                version_mismatch=True,
                capabilities=self._capabilities,
            )
        return HelperProbe(
            installed=True,
            helper_path=path,
            helper_version=self._probe_version,
            polkit_available=True,
            authorization_mechanism="polkit",
            status="ready",
            capabilities=self._capabilities,
        )

    def connect(
        self,
        request: ConnectRequest,
        listener: HelperListener,
        credentials: object | None = None,
    ) -> None:
        probe = self.probe()
        if probe.status == "missing":
            raise HelperError("HELPER_NOT_AVAILABLE", "The privileged VPN helper is not installed.")
        if probe.status == "polkit_unavailable":
            raise HelperError("POLKIT_UNAVAILABLE", "polkit (pkexec) is not available.")
        if probe.version_mismatch:
            raise HelperError("HELPER_VERSION_MISMATCH", _VERSION_MISMATCH)
        if probe.status == "startup_failed":
            raise HelperError("HELPER_STARTUP_FAILED", _STARTUP_FAILED)
        if self._denied:
            raise HelperError("PRIVILEGE_DENIED", _DENIED)
        validated = connect_request_from_fields(
            gateway=request.gateway,
            port=request.port,
            auth_mode=request.auth_mode,
            trusted_certificate_fingerprint=request.trusted_certificate_fingerprint,
            request_id=request.request_id,
            backend=request.backend,
            ipsec=request.ipsec,
            dns=None if request.dns is None else request.dns.to_json(),
        )
        _ensure_ipsec_capabilities(probe, validated)
        self._listener = listener
        self._service.set_listener(listener)
        listener(
            HelperEvent(
                kind=HelperEventKind.HELLO,
                helper_version=HELPER_VERSION,
                protocol_version=PROTOCOL_VERSION,
                capabilities=self._capabilities,
            )
        )
        self._service.connect(validated, credentials=credentials)

    def disconnect(self, *, wait: bool = True, grace_seconds: float | None = None) -> None:
        self._service.disconnect(wait=wait, grace_seconds=grace_seconds)

    def request_traffic(self, request_id: str) -> None:
        self._service.status(request_id=request_id)

    def close(self) -> None:
        self.disconnect(wait=True)

    def is_running(self) -> bool:
        return self._service.is_running()

    def pid(self) -> int | None:
        return self._service.pid()

    def argv(self) -> tuple[str, ...]:
        return self._service.argv()

    def wait_for_ipsec_setup(self, timeout: float = 2.0) -> None:
        self._service.wait_for_ipsec_setup(timeout=timeout)


@dataclass
class _HelperSession:
    proc: subprocess.Popen[str]
    listener: HelperListener
    payload: dict[str, object]
    required: frozenset[str]
    credentials: object | None = field(repr=False)
    authorized: bool = False
    stopping: bool = False
    finished: bool = False
    stderr: str = field(default="", repr=False)
    stderr_done: threading.Event = field(default_factory=threading.Event)
    done: threading.Event = field(default_factory=threading.Event)
    timeout: threading.Timer | None = None


class PolkitHelperClient:
    """Launch the installed helper through pkexec. Never uses sudo."""

    def __init__(
        self,
        *,
        helper_path: str | None = None,
        pkexec_name: str = "pkexec",
        which: Which = shutil.which,
        path_exists: PathExists = os.path.exists,
        popen: PopenFactory = subprocess.Popen,
        expected_version: str = HELPER_VERSION,
        expected_protocol: int = PROTOCOL_VERSION,
        version_runner: Callable[[list[str]], subprocess.CompletedProcess[str]] | None = None,
        authorization_timeout: float = _AUTHORIZATION_TIMEOUT,
    ) -> None:
        self._helper_path = resolve_helper_path(helper_path)
        self._pkexec_name = pkexec_name
        self._which = which
        self._path_exists = path_exists
        self._popen = popen
        self._expected_version = expected_version
        self._expected_protocol = expected_protocol
        self._version_runner = version_runner or _run_version
        self._session: _HelperSession | None = None
        self._authorization_timeout = authorization_timeout
        self._lock = threading.Lock()
        self._running = False
        self._pid: int | None = None
        self._argv: tuple[str, ...] = ()

    @property
    def process(self) -> object | None:
        return None

    def probe(self) -> HelperProbe:
        installed = bool(self._helper_path) and self._path_exists(self._helper_path)
        pkexec = self._which(self._pkexec_name)
        version = None
        mismatch = False
        handshake_failed = False
        detail: str | None = None
        capabilities: tuple[str, ...] = ()
        if installed:
            hello = self._read_helper_hello()
            detail = _safe_startup_detail(hello.detail)
            if hello.status == "ok" and hello.helper_version:
                version = hello.helper_version
                mismatch = version != self._expected_version or (
                    hello.protocol_version is not None
                    and hello.protocol_version != self._expected_protocol
                )
                capabilities = hello.capabilities
            else:
                handshake_failed = True
        if not installed:
            status = "missing"
        elif handshake_failed:
            status = "startup_failed"
        elif pkexec is None:
            status = "polkit_unavailable"
        elif mismatch:
            status = "version_mismatch"
        else:
            status = "ready"
        return HelperProbe(
            installed=installed,
            helper_path=self._helper_path if installed else None,
            helper_version=version,
            polkit_available=pkexec is not None,
            authorization_mechanism="polkit",
            status=status,
            version_mismatch=mismatch,
            startup_detail=detail,
            capabilities=capabilities,
        )

    def connect(
        self,
        request: ConnectRequest,
        listener: HelperListener,
        credentials: object | None = None,
    ) -> None:
        try:
            self._connect(request, listener, credentials)
        except Exception:
            _wipe_credentials(credentials)
            raise

    def _connect(
        self,
        request: ConnectRequest,
        listener: HelperListener,
        credentials: object | None,
    ) -> None:
        probe = self.probe()
        if probe.status == "missing":
            raise HelperError("HELPER_NOT_AVAILABLE", "The privileged VPN helper is not installed.")
        if probe.status == "polkit_unavailable":
            raise HelperError(
                "POLKIT_UNAVAILABLE",
                "polkit (pkexec) is not available. Install polkit and retry.",
            )
        if probe.version_mismatch:
            raise HelperError("HELPER_VERSION_MISMATCH", _VERSION_MISMATCH)
        if probe.status == "startup_failed":
            detail = f" {probe.startup_detail}" if probe.startup_detail else ""
            raise HelperError("HELPER_STARTUP_FAILED", _STARTUP_FAILED + detail)
        validated = connect_request_from_fields(
            gateway=request.gateway,
            port=request.port,
            auth_mode=request.auth_mode,
            trusted_certificate_fingerprint=request.trusted_certificate_fingerprint,
            request_id=request.request_id,
            backend=request.backend,
            ipsec=request.ipsec,
            dns=None if request.dns is None else request.dns.to_json(),
        )
        _ensure_ipsec_capabilities(probe, validated)
        payload: dict[str, object] = {
            "id": validated.request_id or "connect",
            "operation": "connect",
            "gateway": validated.gateway,
            "port": validated.port,
            "auth_mode": validated.auth_mode,
            "trusted_certificate_fingerprint": validated.trusted_certificate_fingerprint,
            "backend": validated.backend,
        }
        if validated.ipsec is not None:
            payload["ipsec"] = validated.ipsec
        if validated.dns is not None and validated.dns.is_split():
            payload["dns"] = validated.dns.to_json()
        self._start_session(
            listener, payload, required_helper_capabilities_for_request(validated), credentials
        )

    def disconnect(self, *, wait: bool = True, grace_seconds: float | None = None) -> None:
        with self._lock:
            session = self._session
            if session is None or session.finished:
                return
            session.stopping = True
            pending = not session.authorized
            if not pending:
                try:
                    self._write(session, {"operation": "disconnect"})
                except (OSError, ValueError):
                    pass
                # EOF also requests helper cleanup; no privileged signal is needed.
                self._close_input(session)
        if pending:
            # Cancel authorization without ever sending a connect request or secrets.
            self._finish(session, HelperEvent(kind=HelperEventKind.EXIT, exit_code=0), abort=True)
        elif wait:
            try:
                session.proc.wait(timeout=8 if grace_seconds is None else max(1, grace_seconds))
                session.done.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                # The child may already be root. Closing stdin is the safe cleanup path.
                self._close_input(session)

    def request_traffic(self, request_id: str) -> None:
        with self._lock:
            session = self._session
            if (
                session is not None
                and session.authorized
                and not session.stopping
                and self._running
            ):
                try:
                    self._write(session, {"operation": "status", "id": request_id})
                except (OSError, ValueError):
                    pass  # The reader reports the process exit.

    def close(self) -> None:
        self.disconnect(wait=True)

    def is_running(self) -> bool:
        # A pending authorization must also be cancellable by disconnect/shutdown.
        session = self._session
        return session is not None and not session.finished

    def pid(self) -> int | None:
        return self._pid

    def argv(self) -> tuple[str, ...]:
        return self._argv

    def _read_helper_hello(self):
        try:
            completed = self._version_runner([self._helper_path, "--version"])
        except (OSError, subprocess.TimeoutExpired):
            return parse_helper_hello_output(stdout="", stderr="", returncode=1)
        stdout = getattr(completed, "stdout", "") or ""
        stderr = getattr(completed, "stderr", "") or ""
        returncode = getattr(completed, "returncode", 0)
        if returncode is None:
            returncode = 0
        return parse_helper_hello_output(stdout=stdout, stderr=stderr, returncode=returncode)

    def _start_session(
        self,
        listener: HelperListener,
        payload: dict[str, object],
        required: frozenset[str],
        credentials: object | None,
    ) -> None:
        pkexec = self._which(self._pkexec_name)
        if pkexec is None:
            raise HelperError("POLKIT_UNAVAILABLE", "polkit (pkexec) is not available.")
        helper = self._helper_path
        if not helper or not self._path_exists(helper):
            raise HelperError("HELPER_NOT_AVAILABLE", "The privileged VPN helper is not installed.")
        with self._lock:
            if self.is_running():
                raise HelperError("ALREADY_CONNECTED", "The privileged VPN helper is busy.")
            try:
                proc = self._popen(
                    [pkexec, helper],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                    shell=False,
                )
            except OSError as exc:
                raise HelperError("HELPER_NOT_AVAILABLE", _STARTUP_FAILED) from exc
            if proc.poll() is not None:
                stderr = proc.stderr.read(4096) if proc.stderr is not None else ""
                _close_pipes(proc)
                raise _startup_error(proc.returncode, stderr)
            session = _HelperSession(proc, listener, payload, required, credentials)
            self._session = session
            session.timeout = threading.Timer(
                self._authorization_timeout, self._authorization_expired, args=(session,)
            )
            session.timeout.daemon = True
            session.timeout.start()
        threading.Thread(
            target=self._drain_stderr, args=(session,), name="vpn-helper-stderr", daemon=True
        ).start()
        threading.Thread(
            target=self._read_stdout, args=(session,), name="vpn-helper-ipc", daemon=True
        ).start()

    def _authorization_expired(self, session: _HelperSession) -> None:
        self._finish(
            session,
            HelperEvent(
                kind=HelperEventKind.ERROR,
                code="PRIVILEGE_DENIED",
                message="VPN helper authorization timed out. Check your desktop polkit agent.",
            ),
            abort=True,
            only_pending=True,
        )

    def _write(self, session: _HelperSession, payload: dict[str, object]) -> None:
        if session.proc.stdin is None or session.proc.poll() is not None:
            raise BrokenPipeError("Helper is not running.")
        session.proc.stdin.write(json.dumps(payload) + "\n")
        session.proc.stdin.flush()

    @staticmethod
    def _close_input(session: _HelperSession) -> None:
        try:
            if session.proc.stdin is not None:
                session.proc.stdin.close()
        except (OSError, ValueError):
            pass

    def _drain_stderr(self, session: _HelperSession) -> None:
        # Drain continuously to prevent pipe deadlock. Retain only bounded pre-auth
        # output; helper stderr after credentials are sent is never exported.
        try:
            if session.proc.stderr is not None:
                while chunk := session.proc.stderr.read(1024):
                    with self._lock:
                        if not session.authorized:
                            session.stderr = (session.stderr + chunk)[:4096]
        except (OSError, ValueError):
            pass
        finally:
            try:
                if session.proc.stderr is not None:
                    session.proc.stderr.close()
            except (OSError, ValueError):
                pass
            finally:
                session.stderr_done.set()

    def _accept_hello(self, session: _HelperSession, event: HelperEvent) -> None:
        if event.kind is not HelperEventKind.HELLO or event.message == "unprivileged":
            raise HelperError("HELPER_STARTUP_FAILED", "No privileged helper hello was received.")
        if (
            not is_valid_helper_version(event.helper_version)
            or event.helper_version != self._expected_version
            or event.protocol_version != self._expected_protocol
        ):
            raise HelperError("HELPER_VERSION_MISMATCH", _VERSION_MISMATCH)
        if not helper_has_capabilities(event.capabilities, session.required):
            raise HelperError("HELPER_CAPABILITY_MISMATCH", _CAPABILITY_MISMATCH)
        with self._lock:
            if session.finished or session.stopping or self._session is not session:
                return
            session.authorized = True
            if session.timeout is not None:
                session.timeout.cancel()
            try:
                self._write(session, session.payload)
                if session.credentials is not None:
                    credentials = session.credentials
                    self._write(
                        session,
                        {
                            "operation": "credentials",
                            "psk": getattr(credentials, "psk", ""),
                            "username": getattr(credentials, "username", ""),
                            "password": getattr(credentials, "password", ""),
                        },
                    )
            except (OSError, ValueError) as exc:
                raise HelperError("HELPER_STARTUP_FAILED", _STARTUP_FAILED) from exc
            finally:
                _wipe_credentials(session.credentials)
                session.credentials = None
        if not session.finished and not session.stopping:
            session.listener(event)

    def _read_stdout(self, session: _HelperSession) -> None:
        proc = session.proc
        try:
            if proc.stdout is not None:
                for raw in proc.stdout:
                    if session.finished:
                        break
                    try:
                        payload = json.loads(raw)
                        if not isinstance(payload, dict):
                            continue
                        event = event_from_payload(payload)
                    except (ValueError, HelperError):
                        continue
                    if not session.authorized:
                        self._accept_hello(session, event)
                        continue
                    if event.kind is HelperEventKind.HELLO:
                        continue
                    if event.kind is HelperEventKind.EXIT:
                        self._finish(session, event)
                        break
                    with self._lock:
                        if session.finished or self._session is not session:
                            break
                        if event.kind is HelperEventKind.STARTED:
                            self._running = True
                            self._pid = event.pid
                            self._argv = event.argv
                    session.listener(event)
            if session.finished:
                return
            # EOF can precede waitpid by a short interval; do not lose the status.
            try:
                code = proc.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                code = proc.poll()
            session.stderr_done.wait(timeout=1)
            if session.stopping:
                self._finish(session, HelperEvent(kind=HelperEventKind.EXIT, exit_code=0))
            elif not session.authorized:
                error = _startup_error(code, session.stderr)
                self._finish(
                    session,
                    HelperEvent(kind=HelperEventKind.ERROR, code=error.code, message=error.message),
                    abort=True,
                )
            else:
                # Once hello succeeded, 126/127 belongs to the helper, not pkexec.
                self._finish(
                    session, HelperEvent(kind=HelperEventKind.EXIT, exit_code=code or 1), abort=True
                )
        except HelperError as exc:
            self._finish(
                session,
                HelperEvent(kind=HelperEventKind.ERROR, code=exc.code, message=exc.message),
                abort=True,
            )
        except (OSError, ValueError):
            self._finish(
                session,
                HelperEvent(
                    kind=HelperEventKind.ERROR,
                    code="HELPER_STARTUP_FAILED",
                    message=_STARTUP_FAILED,
                ),
                abort=True,
            )
        finally:
            self._close_input(session)
            try:
                proc.wait(timeout=2)
            except (OSError, subprocess.TimeoutExpired):
                pass
            if proc.stdout is not None:
                proc.stdout.close()

    def _finish(
        self,
        session: _HelperSession,
        event: HelperEvent,
        *,
        abort: bool = False,
        only_pending: bool = False,
    ) -> None:
        with self._lock:
            if session.finished or (only_pending and (session.authorized or session.stopping)):
                return
            session.finished = True
            session.done.set()
            session.stopping = True
            if session.timeout is not None:
                session.timeout.cancel()
            _wipe_credentials(session.credentials)
            session.credentials = None
            self._close_input(session)
            if abort and not session.authorized:
                try:
                    session.proc.terminate()
                except OSError:
                    pass  # pkexec may already have exec'd the root helper; EOF is sufficient.
            if self._session is not session:
                return
            self._running = False
            self._pid = None
            self._argv = ()
        session.listener(event)


def _wipe_credentials(credentials: object | None) -> None:
    wipe = getattr(credentials, "wipe", None)
    if callable(wipe):
        wipe()


def _close_pipes(proc: subprocess.Popen[str]) -> None:
    for stream in (proc.stdin, proc.stdout, proc.stderr):
        try:
            if stream is not None:
                stream.close()
        except (OSError, ValueError):
            pass


def _startup_error(code: int | None, stderr: str) -> HelperError:
    detail = _safe_startup_detail(stderr.strip())
    suffix = f" (pkexec/helper exit code: {code if code is not None else 'unknown'})."
    if detail:
        suffix += f" {detail}"
    if code == 126:
        return HelperError("PRIVILEGE_DENIED", "VPN authorization was cancelled." + suffix)
    denied = any(
        marker in stderr.lower()
        for marker in ("not authorized", "authorization", "authentication", "permission denied")
    )
    if code == 127 and denied and "traceback" not in stderr.lower():
        return HelperError("PRIVILEGE_DENIED", _DENIED + suffix)
    return HelperError("HELPER_STARTUP_FAILED", _STARTUP_FAILED + suffix)


def _ensure_ipsec_capabilities(probe: HelperProbe, request: ConnectRequest) -> None:
    needed = required_helper_capabilities_for_request(request)
    if needed and not helper_has_capabilities(probe.capabilities, needed):
        raise HelperError("HELPER_CAPABILITY_MISMATCH", _CAPABILITY_MISMATCH)


def _safe_startup_detail(text: str) -> str | None:
    if not text:
        return None
    return sanitize_diagnostic_text(text, limit=_DETAIL_LIMIT)


def _run_version(argv: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 — list argv, shell=False
        argv,
        check=False,
        capture_output=True,
        text=True,
        timeout=3,
        shell=False,
    )


def resolve_helper_path(explicit: str | None = None) -> str:
    """Return the helper binary the GUI will ask pkexec to start."""
    if explicit:
        return explicit
    return os.environ.get("FORTIGATE_VPN_HELPER") or INSTALLED_HELPER_PATH


def default_helper_client() -> PolkitHelperClient:
    """Production client: pkexec + installed helper path."""
    return PolkitHelperClient()


def helper_path_from_source_tree() -> str | None:
    """Return a source-tree helper path for documented development installs."""
    here = Path(__file__).resolve()
    candidate = here.parents[3] / "packaging" / "libexec" / "vpn-helper"
    if candidate.is_file():
        return str(candidate)
    return None


def _unavailable_ipsec() -> IpsecBackendCapabilities:
    return IpsecBackendCapabilities(
        charon_path=None,
        swanctl_path=None,
        available=False,
        source="missing",
    )


def _noop_swanctl(argv: list[str], timeout: float) -> SwanctlCommandResult:
    del argv, timeout
    return SwanctlCommandResult(returncode=0)


__all__ = [
    "HelperClient",
    "InProcessHelperClient",
    "PolkitHelperClient",
    "default_helper_client",
    "resolve_helper_path",
]
