"""Verify final candidates with Python 3.12 from the handover folder."""
from hashlib import sha256
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

root = Path(__file__).resolve().parents[1]
msix = root / "Package/VeilCast_1.0.0.0_x64.msix"
portable = root / "Package/VeilCast-portable-x64.zip"
with ZipFile(msix) as package, ZipFile(portable) as zipfile:
    assert package.testzip() is None and zipfile.testzip() is None
    manifest = ET.fromstring(package.read("AppxManifest.xml"))
    ns = "{http://schemas.microsoft.com/appx/manifest/foundation/windows10}"
    identity = manifest.find(ns + "Identity").attrib
    assert identity == dict(Name="Jotech.VeilCast", Publisher="CN=73B709AB-BF94-4318-AE43-BAAA136F59D9",
                            Version="1.0.0.0", ProcessorArchitecture="x64")
    assert manifest.findtext(ns + "Properties/" + ns + "PublisherDisplayName") == "Jotech"
    payload = {n for n in package.namelist() if n.startswith("VeilCast/") and not n.endswith("/")}
    assert payload == {n for n in zipfile.namelist() if not n.endswith("/")}
    for name in payload:
        assert package.read(name) == zipfile.read(name), name
with ZipFile(root / "VeilCast-source.zip") as archive:
    assert archive.testzip() is None
    assert not any({".venv", "__pycache__", "build", "dist"} & set(Path(n).parts) for n in archive.namelist())
print(json.dumps(dict(identity=identity, identical_payload_files=len(payload),
                      msix_sha256=sha256(msix.read_bytes()).hexdigest(),
                      portable_sha256=sha256(portable.read_bytes()).hexdigest()), indent=2))
