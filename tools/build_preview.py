"""Build the split Core, HMI and Android compatibility kit from a signed baseline."""
import argparse
import os
from pathlib import Path
import tempfile

import release
import system_packages
from build_companion import signing_key


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="directory with signed manifest and components.zip")
    parser.add_argument("previous", type=release.validate_version)
    parser.add_argument("version", type=release.validate_version)
    parser.add_argument("--sdk", type=Path, default=Path(os.environ.get("QNX_BASE", "C:/QNX650")))
    parser.add_argument("--stable", action="store_true")
    args = parser.parse_args()
    if release.number(args.version) <= release.number(args.previous):
        parser.error("Choose a newer compatibility kit version")
    key = signing_key()
    public = key.public_key()
    prior = release.prior_components(args.baseline, args.previous, public)
    out = release.ROOT / "dist" / ("v" + args.version)
    out.parent.mkdir(exist_ok=True)
    if out.exists():
        parser.error("Output already exists")
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        assets = Path(temp) / "app/src/main/assets"
        release.build(assets, args.sdk.resolve(), prior, stable=args.stable)
        staged = Path(temp) / "release"
        release.make_bundle(assets, staged, args.version, key)
        release.verify_bundle(staged, args.version, public)
        system_packages.export(assets, staged, key)
        for group in ("store", "companion"):
            (assets / group).rename(staged / group)
        staged.rename(out)
    print(out)


if __name__ == "__main__":
    main()
