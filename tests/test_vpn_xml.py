# SPDX-License-Identifier: GPL-3.0-or-later
import pytest

from open40vpn.profiles.transfer import ProfileTransferError
from open40vpn.profiles.vpn_xml import load_vpn_xml


def connection(name="Example"):
    return f"""<connection><name>{name}</name>
    <ike_settings><version>2</version><authentication_method>Preshared Key</authentication_method>
    <sso_enabled>1</sso_enabled><mode_config>1</mode_config><server>vpn.example.org</server>
    <localid>example</localid><ike_saml_port>1001</ike_saml_port><nat_traversal>1</nat_traversal>
    <dpd>1</dpd><key_life>86400</key_life><dhgroup>20,21</dhgroup>
    <auth_data><preshared_key>synthetic-not-a-secret</preshared_key></auth_data>
    <proposals><proposal>AES256|SHA256</proposal></proposals></ike_settings>
    <ipsec_settings><pfs>0</pfs><dhgroup>14</dhgroup><key_life_seconds>43200</key_life_seconds>
    <replay_detection>1</replay_detection><proposals><proposal>AES128|SHA1</proposal></proposals>
    </ipsec_settings></connection>"""


def write_xml(tmp_path, body, *, options=""):
    path = tmp_path / "profiles.xml"
    path.write_text(
        "<forticlient_configuration><vpn><ipsecvpn>"
        + options
        + "<connections>"
        + body
        + "</connections></ipsecvpn></vpn></forticlient_configuration>",
        encoding="utf-8",
    )
    return path


def test_bulk_import(tmp_path):
    path = write_xml(tmp_path, "".join(connection(f"Example {i}") for i in range(10)))
    records = load_vpn_xml(path)
    assert len(records) == 10
    profile = records[0]["profile"]
    assert profile["gateway"] == "vpn.example.org"
    assert profile["ipsec"]["ike_dh_groups"] == [20, 21]
    assert profile["ipsec"]["pfs"] is False
    assert profile["port"] == 500
    assert profile["ipsec"]["saml_port"] == 1001
    assert profile["ipsec"]["ike_fragmentation"] is True
    assert profile["ipsec"]["ike_fragment_size"] == 1280
    assert profile["ipsec"]["route_mtu"] == 0
    assert "synthetic-not-a-secret" not in repr(records)


def test_reject_unsupported_version(tmp_path):
    path = write_xml(tmp_path, connection().replace("<version>2", "<version>1"))
    with pytest.raises(ProfileTransferError):
        load_vpn_xml(path)


def test_reject_dtd(tmp_path):
    path = tmp_path / "evil.xml"
    path.write_text('<!DOCTYPE vpn [<!ENTITY x "test">]><vpn>&x;</vpn>')
    with pytest.raises(ProfileTransferError):
        load_vpn_xml(path)


def test_reject_unsupported_proposal(tmp_path):
    path = write_xml(tmp_path, connection().replace("AES256|SHA256", "UNKNOWN|SHA256"))
    with pytest.raises(ProfileTransferError):
        load_vpn_xml(path)


def test_reject_invalid_batch(tmp_path):
    path = write_xml(tmp_path, connection() + connection().replace("<version>2", "<version>1"))
    with pytest.raises(ProfileTransferError):
        load_vpn_xml(path)


def test_import_transport_settings(tmp_path):
    enabled = connection("Enabled").replace(
        "</ike_settings>", "<enable_ike_fragmentation>1</enable_ike_fragmentation></ike_settings>"
    )
    disabled = connection("Disabled").replace(
        "</ike_settings>", "<enable_ike_fragmentation>0</enable_ike_fragmentation></ike_settings>"
    )
    path = write_xml(
        tmp_path, enabled + disabled, options="<options><mtu_size>1400</mtu_size></options>"
    )
    records = load_vpn_xml(path)
    assert [record["profile"]["ipsec"]["ike_fragmentation"] for record in records] == [True, False]
    for record in records:
        settings = record["profile"]["ipsec"]
        assert settings["ike_fragment_size"] == 1280
        assert settings["route_mtu"] == 1400


@pytest.mark.parametrize("mtu", ["575", "9001", "-1", "wrong"])
def test_reject_invalid_xml_mtu(tmp_path, mtu):
    path = write_xml(
        tmp_path, connection(), options=f"<options><mtu_size>{mtu}</mtu_size></options>"
    )
    with pytest.raises(ProfileTransferError):
        load_vpn_xml(path)


def test_reject_invalid_xml_fragmentation(tmp_path):
    path = write_xml(
        tmp_path,
        connection().replace(
            "</ike_settings>",
            "<enable_ike_fragmentation>2</enable_ike_fragmentation></ike_settings>",
        ),
    )
    with pytest.raises(ProfileTransferError):
        load_vpn_xml(path)
