#!/usr/bin/env python3
"""Point a built .pak at YOUR container registry (stdlib only; run it anywhere).

  python3 finalize_pak.py RedfishBmc_1.0.0.pak --registry harbor.corp.local[:port] \
        --repository redfish/redfish-bmc --digest sha256:<digest printed by docker push>

Writes <name>_final.pak next to the input. The .pak only stores REGISTRY / REPOSITORY / DIGEST; the
Cloud Proxy pulls the image from there, so the image must already be pushed to that registry.
"""
import argparse, io, re, sys, zipfile

ap = argparse.ArgumentParser()
ap.add_argument("pak"); ap.add_argument("--registry", required=True)
ap.add_argument("--repository", required=True); ap.add_argument("--digest", required=True)
a = ap.parse_args()
if not re.fullmatch(r"sha256:[0-9a-f]{64}", a.digest): sys.exit("digest must look like sha256:<64 hex>")

def patch_conf(text):
    for k, v in (("REGISTRY", a.registry), ("REPOSITORY", "/" + a.repository.strip("/")), ("DIGEST", a.digest)):
        text, n = re.subn(rf"^{k}=.*$", f"{k}={v}", text, flags=re.M)
        if n != 1: sys.exit(f"expected exactly one {k}= line, found {n}")
    return text

src = zipfile.ZipFile(a.pak)
inner = zipfile.ZipFile(io.BytesIO(src.read("adapter.zip")))
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as out:
    for i in inner.infolist():
        data = inner.read(i.filename)
        if i.filename.endswith(".conf") and b"REGISTRY=" in data:
            data = patch_conf(data.decode()).encode()
        out.writestr(i, data)
dst = a.pak[:-4] + "_final.pak"
with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as out:
    for i in src.infolist():
        out.writestr(i, buf.getvalue() if i.filename == "adapter.zip" else src.read(i.filename))
print("wrote", dst)
