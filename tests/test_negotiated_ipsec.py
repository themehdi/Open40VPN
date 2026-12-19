# SPDX-License-Identifier: GPL-3.0-or-later
from open40vpn.helper.protocol import HelperEvent, HelperEventKind, encode_event, event_from_payload
from open40vpn.helper.traffic import parse_negotiated_suites

_OUTPUT = """fortigate: #1, ESTABLISHED, IKEv2, 0123_i 4567_r
  local 'synthetic-user' @ 192.0.2.10
  remote 'synthetic-peer' @ 203.0.113.7
  AES_CBC-256/HMAC_SHA2_256_128/PRF_HMAC_SHA2_256/MODP_2048
  established 12s ago
  fortigate: #1, reqid 1, INSTALLED, TUNNEL, ESP:AES_GCM_16-256
    in  abc, 1024 bytes, 2 packets
    out def, 512 bytes, 1 packets
other: #2, ESTABLISHED, IKEv2, 0123_i 4567_r
  AES_CBC-128/HMAC_SHA1_96
"""


def test_negotiated_suites_do_not_forward_peer_identity_or_unowned_sa():
    assert parse_negotiated_suites(_OUTPUT) == (
        "IKEv2: AES_CBC-256/HMAC_SHA2_256_128/PRF_HMAC_SHA2_256/MODP_2048",
        "ESP: AES_GCM_16-256",
    )


def test_protocol_ignores_unsafe_or_unrecognized_metadata():
    payload = {"type": "status", "ipsec_suites": ["ESP: AES_CBC-128", "PSK: secret", "ESP: BAD"]}
    result = event_from_payload(payload)
    assert result.ipsec_suites == ("ESP: AES_CBC-128",)
    event = HelperEvent(HelperEventKind.STATUS, ipsec_suites=parse_negotiated_suites(_OUTPUT))
    assert event_from_payload(encode_event(event)) == event
