"""Cross-check the static edition against the Python engine, without a browser."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from atlas import discovery, sources

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(
    not NODE, reason="Node required for static edition checks"
)
RUNNER = """
import { readFileSync } from 'node:fs'
import { analyzeDiscovery } from './web/publicmath.js'
const {rows, plan} = JSON.parse(readFileSync(0, 'utf8'))
process.stdout.write(JSON.stringify(analyzeDiscovery(rows,plan)))
"""
PLAN = {
    "mode": "patterns",
    "a": "CAN",
    "b": "AUS",
    "x": "NY.GDP.PCAP.KD",
    "y": "SI.POV.GINI",
    "countries": ["CAN", "AUS", "USA"],
    "fields": ["NY.GDP.PCAP.KD", "SI.POV.GINI", "SP.POP.TOTL"],
    "start": 2000,
    "end": 2024,
    "lag": 0,
    "strict": False,
}


def compare(js, py, path="root"):
    if isinstance(py, dict):
        assert js.keys() == py.keys(), path
        for key in py:
            compare(js[key], py[key], f"{path}.{key}")
    elif isinstance(py, list):
        assert len(js) == len(py), path
        for i, (a, b) in enumerate(zip(js, py, strict=True)):
            compare(a, b, f"{path}[{i}]")
    elif isinstance(py, float):
        assert js == pytest.approx(py, abs=1e-10, rel=1e-12), path
    else:
        assert js == py, path


def verify(rows, plan):
    slim = [
        {k: r.get(k) for k in ("series", "country", "year", "unit", "value", "status")}
        for r in rows
    ]
    result = subprocess.run(
        [NODE, "--input-type=module", "-e", RUNNER],
        input=json.dumps({"rows": slim, "plan": plan}),
        encoding="utf-8",
        capture_output=True,
        timeout=30,
        check=True,
        cwd=ROOT,
    )
    compare(json.loads(result.stdout), discovery.run(rows, plan))


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"strict": True, "lag": 1},
        {"mode": "mix", "y": "NY.GDP.PCAP.KD", "lag": -2},
        {
            "countries": list(sources.COUNTRIES),
            "fields": [
                "NY.GDP.PCAP.KD",
                "SI.POV.GINI",
                "SP.POP.TOTL",
                "SE.XPD.TOTL.GD.ZS",
                "SE.TER.ENRR",
                "SP.DYN.LE00.IN",
            ],
        },
    ],
)
def test_static_real_parity(change):
    verify(sources.bundled(), PLAN | change)


def test_static_zero_constants_and_suppression():
    rows = []
    for i in range(12):
        for c in PLAN["countries"]:
            for f in PLAN["fields"]:
                value = i if f == PLAN["x"] else (0 if c == "USA" else 12 - i)
                status = "suppressed" if i == 5 and c == "AUS" else "observed"
                rows.append(
                    {
                        "country": c,
                        "series": f,
                        "year": 2000 + i,
                        "unit": f,
                        "value": value,
                        "status": status,
                    }
                )
    verify(rows, PLAN | {"end": 2011})


@pytest.mark.parametrize("value", [-1, 0, 100, 150, None])
def test_gini_bounds_match_across_engines(value):
    from atlas import analysis

    row = {
        "country": "CAN",
        "year": 2000,
        "series": PLAN["y"],
        "unit": "index",
        "value": value,
    }
    if value in (-1, 150):
        reason = "World Bank Gini observations must be on the 0–100 scale."
        with pytest.raises(ValueError, match="0–100") as exc:
            analysis._observation(row)
        assert str(exc.value) == reason
        with pytest.raises(ValueError, match="0–100"):
            discovery.run([row], PLAN)
        with pytest.raises(subprocess.CalledProcessError) as js:
            verify([row], PLAN)
        assert reason in js.value.stderr
    else:
        assert analysis._observation(row) == discovery._value(row)
        verify([row], PLAN)
