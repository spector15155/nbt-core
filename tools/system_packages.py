"""Sign independent system packages from QNX build assets. Run from nbt-core."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import zipfile

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

DOMAIN = b"NBT-SYSTEM-PACKAGE-1\n"


def archive(entries):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_STORED) as out:
        for name, body in entries:
            out.writestr(zipfile.ZipInfo(name), body)
    return data.getvalue()


def package(role, version, entries, key):
    payload = archive(entries)
    meta = dict(format="nbt-system-1", id=role, version=version,
                sha256=hashlib.sha256(payload).hexdigest())
    manifest = json.dumps(meta, sort_keys=True, separators=(",", ":")).encode("ascii")
    sig = key.sign(DOMAIN + manifest, padding.PKCS1v15(), hashes.SHA256())
    key.public_key().verify(sig, DOMAIN + manifest, padding.PKCS1v15(), hashes.SHA256())
    return archive([("manifest.json", manifest), ("signature.rsa", sig), ("payload.zip", payload)])


def export_component(assets, dest, key, name):
    """Only read the chosen component. Never require the other component's files."""
    from release import FILES, properties, digest, metadata, HELPERS
    if name not in ("nbt-core", "nbt-store-hmi"):
        raise ValueError("Unknown system component")
    core = name == "nbt-core"
    entries = [(p, (assets / p).read_bytes()) for p in FILES if p.startswith("companion/") == core]
    data = dict(entries)
    info = properties(assets / ("companion/metadata.properties" if core else "store/metadata.properties"))
    for stem in (["companion/agent"] if core else HELPERS):
        body = data[stem + ".bin"]
        meta = properties(assets / metadata(stem))
        if digest(body) != meta["sha256"] or len(body) != int(meta["size"]):
            raise ValueError("Unexpected binary for " + stem)
    if core:
        message = ("NBT-AGENT-1\n" + info["version"] + "\n" + info["sha256"] + "\n").encode()
        key.public_key().verify(data["companion/agent.sig"], message, padding.PKCS1v15(), hashes.SHA256())
        # Older Bluetooth receivers require the -dev suffix on the wire.
        if not info["version"].endswith("-dev"):
            legacy = ("NBT-AGENT-1\n"+info["version"]+"-dev\n"+info["sha256"]+"\n").encode()
            entries.append(("companion/legacy.sig",key.sign(legacy,padding.PKCS1v15(),hashes.SHA256())))
    else:
        pin = data["store-install/kit.sha256"].decode().strip()
        with zipfile.ZipFile(io.BytesIO(data["store/manager.zip"])) as store:
            if (digest(data["store/manager.zip"]) != info["archive.sha256"] or
                    digest(store.read("bootstrap.npm")) != pin or pin != info["manifest.sha256"] or
                    pin.encode() not in data["store-install/installer.bin"]):
                raise ValueError("Store and installer differ")
    content = package(name, info["version"], entries, key)
    path = dest / (name + ".nbtpkg")
    path.write_bytes(content)
    print(path.name, len(content), digest(content))


def export(assets, dest, key):
    for name in ("nbt-core", "nbt-store-hmi"):
        export_component(assets, dest, key, name)


if __name__ == "__main__":
    import sys
    from build_companion import signing_key
    import release
    key = signing_key()
    if len(sys.argv) == 4:
        target = Path(sys.argv[3])
        target.mkdir(parents=True, exist_ok=True)
        export_component(Path(sys.argv[2]), target, key, sys.argv[1])
        sys.exit(0)
    folder = Path(sys.argv[1])
    release.verify_bundle(folder, folder.name.removeprefix("v"), key.public_key())
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(folder / "components.zip") as source:
            for name in release.FILES:
                source.extract(name, tmp)
        export(Path(tmp), folder, key)
