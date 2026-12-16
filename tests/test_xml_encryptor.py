# SPDX-License-Identifier: GPL-3.0-or-later
import xml.etree.ElementTree as ET

import pytest

from open40vpn.profiles.forticlient_xml import load_xml_import
from open40vpn.profiles.xml_encryptor import encrypt_xml_file
from open40vpn.profiles.xml_psk import XmlPskError, decrypt_psk
from test_forticlient_xml import connection, write_xml


@pytest.mark.parametrize("password", [None, "example-test-password"])
def test_encrypt_whole_xml(tmp_path, password):
    source = write_xml(tmp_path, connection("North") + connection("West"))
    original = source.read_bytes()
    output = tmp_path / "output.xml"
    assert encrypt_xml_file(source, output, password) == 2
    assert source.read_bytes() == original
    assert b"synthetic-not-a-secret" not in output.read_bytes()
    records, encrypted = load_xml_import(output)
    assert records == load_xml_import(source)[0]
    assert encrypted[0] != encrypted[1]
    for value in encrypted:
        assert decrypt_psk(value, password) == "synthetic-not-a-secret"
        if password:
            for wrong in (None, "incorrect"):
                with pytest.raises(XmlPskError):
                    decrypt_psk(value, wrong)
    assert ET.parse(output).getroot().tag == "forticlient_configuration"


@pytest.mark.parametrize(
    "body",
    [
        connection().replace("synthetic-not-a-secret", "EncX fake"),
        connection().replace("synthetic-not-a-secret", "ENC40:v1:nopass:fake"),
        connection().replace("synthetic-not-a-secret", ""),
        connection().replace("<version>2", "<version>1"),
        connection() + "<preshared_key>unhandled-test</preshared_key>",
        connection().replace(
            "</auth_data>", "<preshared_key>duplicate-test</preshared_key></auth_data>"
        ),
    ],
)
def test_reject_invalid_input_without_output(tmp_path, body):
    source = write_xml(tmp_path, body)
    original = source.read_bytes()
    output = tmp_path / "output.xml"
    with pytest.raises(XmlPskError):
        encrypt_xml_file(source, output)
    assert not output.exists()
    assert source.read_bytes() == original


def test_does_not_overwrite(tmp_path):
    source = write_xml(tmp_path, connection())
    original = source.read_bytes()
    with pytest.raises(FileExistsError):
        encrypt_xml_file(source, source)
    assert source.read_bytes() == original
