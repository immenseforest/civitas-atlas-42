"""Offline assembly and byte-for-byte verification of the public web edition."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
DIST = ROOT.parent / "civitas-atlas-42-public" / "dist"
APP_FILES = (
    "public.js",
    "publicmath.js",
    "style.css",
    "context.css",
    "common.js",
    "context.js",
    "workbench.js",
    "charts.js",
    "help.js",
)

# Review all public data and licences again before accepting a new release.
WDI_DIGEST = "2f3c3377c7fba9c0b077a8c021701a75540cf50dff7f1fe0957afec1d237bcdc"
ASSETS = {
    "echarts.min.js": "b66b25aeb4df84e33199dc21694014d336d222cbd9deb0e5a7c14bd6aa0d0fd0",
    "lucide.min.js": "a8f75b9b5ef0a841c96d71fb911d4bc25030b7d722fee562966278a4d4fd9ba2",
    "manrope.woff2": "8f0d4877beac82c6ff9ebc3ea7192e5e711aec7dd6dce36fb82f1461544c4a46",
    "echarts-LICENSE.txt": "634293835b43a6dd2094fa39182a3d9a6b9ca43b7fdb9ac354e8037af2a3093a",
    "echarts-NOTICE.txt": "d491d358344f842685c1b1585970999db65fe30ecf7ef3867af8814f4016c016",
    "lucide-LICENSE.txt": "b495047bd93a9b06913511076f504daba17d5bbeb3e0650f3bb53a4220329c57",
    "manrope-LICENSE.txt": "58172e0c0fac2cda8a37b348164bb55e44b0e69051e557e92b1d3f6910141f7b",
    "zrender-LICENSE.txt": "a681e9d183c72b4af4856935893805eb48c08f0f5a3f260203db7444c20fb98a",
}
HELP_KEYS = frozenset(
    [
        "help-mode",
        "close",
        "measure",
        "setx",
        "sety",
        "source",
        "swap",
        "countries",
        "dates",
        "stats",
        "group",
        "applycountries",
        "applydates",
        "inspect",
        "chart",
        "chart:trend",
        "chart:scatter",
        "chart:heat",
        "chart:bars",
        "chart:table",
        "axis",
        "legend",
        "growth",
        "brush",
        "lineage",
        "focus",
        "compare",
        "patterns",
        "mix",
        "remove-country",
        "scan",
        "use-split",
        "peer",
        "candidate",
        "rank",
        "matrix",
        "lag",
        "stability",
        "coverage",
        "CI",
        "pearson",
        "spearman",
        "evidence",
        "missing",
        "contrast",
        "pickfocus",
        "single",
        "recipe",
        "custom-fields",
        "apply-fields",
        "lead",
        "close-study",
        "study-undo",
    ]
)


def _help(js):
    # Only the public controls' short descriptions, never the full local help index.
    _, boundary, tail = js.partition("Object.freeze({")
    entries, stop, body = tail.partition("});")
    if not boundary or not stop:
        raise ValueError("Review changed help format.")
    pairs = re.findall(
        r'^\s*"?([\w:-]+)"?\s*:\s*("(?:\\.|[^"\\])*")', entries, re.MULTILINE
    )
    allowed = {k: json.loads(v) for k, v in pairs if k in HELP_KEYS}
    if (
        not {"help-mode", "coverage", "measure", "patterns", "rank", "focus"}
        <= allowed.keys()
    ):
        raise ValueError("Missing public help entries.")
    allowed.update(
        {
            "reset": "Restore the original indicators, countries and years.",
            "about": "Learn how to explore the pinned indicators and check source terms.",
            "retry": "Reload the browser edition.",
            "close-study": "Return to the chart and the selection you started from.",
        }
    )
    return (
        "export const HELP = Object.freeze("
        + json.dumps(allowed, ensure_ascii=False, indent=2)
        + ");"
        + body
    )


def _public_source(name):
    path = WEB / name
    if path.is_symlink() or path.resolve().parent != WEB:
        raise ValueError("Only regular web source files can enter the release.")
    text = path.read_text(encoding="utf-8")
    if name == "help.js":
        text = _help(text)
    elif name == "charts.js":
        # Static charts never request a geographic layer.
        text = re.sub(
            r'if\s*\(s\.chart\s*===\s*["\']map["\']\)\s*\{.*?(?=\bconst categories\s*=)',
            "",
            text,
            flags=re.DOTALL,
        )
    elif name == "context.js":
        text = re.sub(
            r"const save\s*=\s*s\.public\s*\?.*?;",
            'const save = "";',
            text,
            flags=re.DOTALL,
        )
        text = re.sub(
            r"\$\{!isStory\s*&&\s*s\.response\.manifest\.origin[^}]*\}",
            "Pinned release",
            text,
        )
    elif name == "workbench.js":
        text = text.replace(" Canada CPI is national only.", "")
    return text.encode()


def review(files):
    for name, blob in files.items():
        if name.startswith("vendor/"):
            if hashlib.sha256(blob).hexdigest() != ASSETS.get(name[7:]):
                raise ValueError(f"Review changed dependency or licence: {name}")
            continue
        if name == "data.json":
            if hashlib.sha256(blob).hexdigest() != WDI_DIGEST:
                raise ValueError(
                    "Review changed indicator data or attribution before release."
                )
            continue
        text = blob.decode()
        denied = r"(?i)(?:/api/v\d|/assets/|/workspace/|/home/|/users/|\b[a-z]:\\|localhost|127\.0\.0\.1|file://|@[\w.-]+\.[a-z]{2,}\b|mark\.svg|favicon|<link[^>]+rel=.icon|copilot|prompt|transcript|api[_ -]?key|bearer |localStorage|sessionStorage|indexedDB|XMLHttpRequest|WebSocket|sendBeacon|supremecourt|govinfo|statcan|SCOTUS|\.sqlite|\b(?:shiny|llama|private|account|server|inference endpoint)\b)"
        match = re.search(denied, text)
        if match:
            raise ValueError(f"Unexpected content in {name}: {match[0]}")
        calls = re.findall(r"\bfetch\s*\(\s*([^,\n)]+)", text)
        if calls != (['"./data.json"'] if name == "public.js" else []):
            raise ValueError(f"Review network behavior of {name}")


def release():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from scripts import public_data

    files = {name: _public_source(name) for name in APP_FILES}
    files["index.html"] = _public_source("public.html")
    files["data.json"] = public_data.encode(public_data.build())
    for name in ASSETS:
        asset = WEB / "vendor" / name
        if asset.is_symlink() or asset.resolve().parent != WEB / "vendor":
            raise ValueError(f"Unexpected asset path {name}")
        files["vendor/" + name] = asset.read_bytes()
    review(files)
    return files


def _inventory(folder):
    if folder.is_symlink() or folder.parent.is_symlink():
        raise ValueError("Output must be an ordinary directory.")
    found = set()
    for p in folder.rglob("*"):
        if p.is_symlink() or (p.is_dir() and p != folder / "vendor"):
            raise ValueError("Unexpected directory or symlink in web build.")
        if p.is_file():
            found.add(p.relative_to(folder).as_posix())
    return found


def verify(folder=DIST, expected=None):
    expected = expected or release()
    if _inventory(folder) != set(expected):
        raise ValueError("Static file list differs from approved build.")
    for name, blob in expected.items():
        if (folder / name).read_bytes() != blob:
            raise ValueError(f"Static file changed: {name}")
    return len(expected)


def build():
    files = release()
    if _inventory(DIST) - set(files):
        raise ValueError("Unexpected files in dist. Inspect them before rebuilding.")
    DIST.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=DIST.parent) as tmp:
        stage = Path(tmp)
        (stage / "vendor").mkdir()
        for name, blob in files.items():
            (stage / name).write_bytes(blob)
        verify(stage, files)
        (DIST / "vendor").mkdir(exist_ok=True)
        for name in files:
            (stage / name).replace(DIST / name)
    return verify(DIST, files)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the existing folder without rebuilding.",
    )
    count = verify() if parser.parse_args().check else build()
    print(
        f"Verified {count} static files, 25 reviewed WDI indicators, 7,500 annual rows."
    )
