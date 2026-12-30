"""Build the public static data file from reviewed WDI snapshots, without networking."""

import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

from atlas import sources

OUTPUT = (
    Path(__file__).resolve().parents[2]
    / "civitas-atlas-42-public"
    / "dist"
    / "data.json"
)
# Allowlist reviewed against each WDI series metadata License_Type on 2026-12-30.
APPROVED = frozenset(
    [
        "NY.GDP.PCAP.KD",
        "SI.POV.GINI",
        "SP.POP.TOTL",
        "SE.XPD.TOTL.GD.ZS",
        "SE.TER.ENRR",
        "SP.DYN.LE00.IN",
        "NY.GDP.MKTP.KD",
        "SP.POP.65UP.TO.ZS",
        "SH.XPD.CHEX.GD.ZS",
        "SL.UEM.1524.ZS",
        "SL.UEM.NEET.ZS",
        "IT.NET.USER.ZS",
        "EG.FEC.RNEW.ZS",
        "GB.XPD.RSDV.GD.ZS",
        "EN.ATM.PM25.MC.M3",
        "NV.IND.MANF.ZS",
        "TM.VAL.FOOD.ZS.UN",
        "SG.GEN.PARL.ZS",
        "ER.H2O.FWST.ZS",
        "IT.NET.BBND.P2",
        "EN.GHG.ALL.PC.CE.AR5",
        "SM.POP.NETM",
        "FS.AST.PRVT.GD.ZS",
        "SH.H2O.SMDW.ZS",
        "SL.TLF.CACT.FE.ZS",
    ]
)
ROW = ("country", "series", "year", "value", "unit", "status")
SOURCE = (
    "source",
    "series",
    "unit",
    "url",
    "metadata_url",
    "sha256",
    "metadata_sha256",
    "retrieved",
    "license",
    "attribution",
)
SERIES = (
    "id",
    "label",
    "unit",
    "native_label",
    "note",
    "domain",
    "license_type",
    "source",
    "license",
    "url",
    "countries",
)


def encode(value) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False,
        separators=(",", ":"),
    ).encode()


def build() -> dict:
    measures = [
        {key: item[key] for key in SERIES}
        for item in sources.series()
        if item["id"] in APPROVED
        and item["source"] == "World Bank WDI"
        and item["license_type"] == "CC BY-4.0"
    ]
    if {m["id"] for m in measures} != APPROVED or len(measures) != 25:
        raise ValueError("Public WDI approvals require review.")
    rows, citations, seen = [], {}, set()
    for r in sources.bundled():
        code = r["series"]
        if code not in APPROVED:
            continue
        if r["country"] not in sources.COUNTRIES or not 2000 <= r["year"] <= 2024:
            continue
        key = code, r["country"], r["year"]
        if (
            key in seen
            or r["source"] != "World Bank WDI"
            or r["license"] != sources.WB_LICENSE
        ):
            raise ValueError("Unexpected WDI source or duplicate observation.")
        seen.add(key)
        rows.append({k: r[k] for k in ROW})
        ref = {k: r[k] for k in SOURCE}
        for field in ["url", "metadata_url"]:
            parsed = urlsplit(ref[field])
            if parsed.scheme != "https" or parsed.netloc != "api.worldbank.org":
                raise ValueError("Unexpected public API reference.")
        ref["attribution"] = (
            "The World Bank, World Development Indicators. Selected countries and years, reformatted. "
            "CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ and World Bank terms "
            + sources.WB_LICENSE
        )
        if citations.setdefault(code, ref) != ref:
            raise ValueError("Mixed series revisions.")
    if (
        len(rows) != 7500
        or len(sources.COUNTRIES) != 12
        or citations.keys() != APPROVED
    ):
        raise ValueError("Unexpected coverage in public pack.")
    rows.sort(key=lambda row: (row["series"], row["country"], row["year"]))
    catalog = {
        "series": measures,
        "countries": sources.COUNTRIES,
        "start": 2000,
        "end": 2024,
        "count": len(rows),
        "snapshot": hashlib.sha256(encode(rows)).hexdigest(),
    }
    return {"catalog": catalog, "rows": rows, "sources": list(citations.values())}


if __name__ == "__main__":
    data = build()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(encode(data))
    print(
        f"WDI, {len(data['rows'])} rows, {len(data['sources'])} sources, SHA-256 {data['catalog']['snapshot']}"
    )
