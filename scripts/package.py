"""Build a local source ZIP from an allowlist and check its clean first launch."""

import hashlib
import json
import os
import subprocess
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts" / "civitas-atlas-42-v0.2.0.zip"
FILES = [
    ".gitignore",
    "README.md",
    "CHANGELOG.md",
    "run.sh",
    "pyproject.toml",
    "requirements.txt",
    "package.json",
    "package-lock.json",
    "uv.lock",
    "artifacts/studio.png",
    "artifacts/scatter.png",
    "artifacts/mix.png",
    "artifacts/patterns.png",
    "artifacts/law.png",
    "artifacts/mobile.png",
    "artifacts/map.png",
]
PATTERNS = [
    "atlas/*.py",
    "data/registry.json",
    "data/eurostat/*.json",
    "data/law/*.json",
    "data/law/ukpga-2008-27-s1.xml",
    "data/law/ukpga-2008-27-s4.xml",
    "data/indicators/*.json",
    "data/indicators/*.zip",
    "tests/*.py",
    "docs/*.md",
    "scripts/*.py",
    "scripts/*.cjs",
    "scripts/*.sh",
    "web/*.js",
    "web/*.svg",
    "web/*.css",
    "web/*.html",
    "web/vendor/*",
]


def pack():
    files = [ROOT / name for name in FILES]
    for pattern in PATTERNS:
        files.extend(ROOT.glob(pattern))
    with zipfile.ZipFile(OUT, "w") as archive:
        for path in sorted(set(files)):
            if (
                not path.is_file()
                or path.is_symlink()
                or ROOT not in path.resolve().parents
            ):
                raise ValueError(f"Unexpected package entry {path.name}")
            info = zipfile.ZipInfo("civitas-atlas/" + path.relative_to(ROOT).as_posix())
            info.external_attr = (0o100755 if path.suffix == ".sh" else 0o100644) << 16
            archive.writestr(
                info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED
            )
    checksum = hashlib.sha256(OUT.read_bytes()).hexdigest()
    OUT.with_suffix(".zip.sha256").write_text(f"{checksum}  {OUT.name}\n")
    print(OUT.name, OUT.stat().st_size, checksum, flush=True)


def smoke():
    os.environ["NO_PROXY"] = "127.0.0.1,localhost"
    base = "http://127.0.0.1:8977"
    cache = ROOT / ".atlas"
    cache.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        with zipfile.ZipFile(OUT) as archive:
            assert archive.testzip() is None
            archive.extractall(tmp)
        target = Path(tmp) / "civitas-atlas"
        assert not (target / ".atlas").exists()
        server = subprocess.Popen(
            ["bash", "run.sh"], cwd=target, env={**os.environ, "PORT": "8977"}
        )
        try:
            for _ in range(480):
                if server.poll() is not None:
                    raise RuntimeError(
                        "Launcher exited before the catalogue was ready."
                    )
                try:
                    with urllib.request.urlopen(
                        base + "/api/v1/catalog", timeout=10
                    ) as response:
                        catalog = json.load(response)
                    break
                except OSError:
                    time.sleep(0.25)
            else:
                raise RuntimeError("Fresh start timed out.")
            assert catalog["count"] == 7525 and catalog["missing"] == 518
            for route in [
                "/",
                "/assets/main.js",
                "/assets/vendor/world.json",
                "/openapi.json",
            ]:
                with urllib.request.urlopen(base + route) as response:
                    assert response.status == 200
            plan = {
                "x": "NY.GDP.PCAP.KD",
                "y": "SI.POV.GINI",
                "countries": ["CAN", "AUS", "USA"],
                "start": 2000,
                "end": 2024,
            }
            request = urllib.request.Request(
                base + "/api/v1/analyze",
                json.dumps({"plan": plan}).encode(),
                {"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=15) as response:
                result = json.load(response)
            assert result["result"]["summary"]["n"] == 57
            print("Clean launch passed · run", result["id"])
        finally:
            if server.poll() is None:
                server.terminate()
                server.wait(timeout=10)


if __name__ == "__main__":
    pack()
    smoke()
