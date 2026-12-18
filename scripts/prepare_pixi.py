"""Prepare the same self-hosted ESM build for Docker, local play and the study."""
import hashlib
import io
import tarfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = "pixi.js-8.23.0.tgz"
SHA256 = "e0f016f60872f81449940b00bd359017c4de1a7071cdc2a6272325d9aa48689a"


def prepare():
    cache = ROOT / "state/pixi" / ARCHIVE
    if cache.exists():
        data = cache.read_bytes()
    else:
        with urlopen(f"https://registry.npmjs.org/pixi.js/-/{ARCHIVE}", timeout=60) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"Unexpected checksum for {ARCHIVE}")
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(data)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        license_text = archive.extractfile("package/LICENSE").read()
        module = archive.extractfile("package/dist/pixi.min.mjs").read()
    # Keep the MIT license with the bundle. The sourcemap isn't served.
    target = ROOT / "web/pixi.min.mjs"
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(b"/*!\n" + license_text + b"*/\n" + module.split(b"//# sourceMappingURL=")[0])
    print(f"Prepared {target.name} from {ARCHIVE}")


if __name__ == "__main__":
    prepare()
