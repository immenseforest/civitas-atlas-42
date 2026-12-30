"""Curated public annual series. No automatic network traffic or arbitrary URLs."""

from __future__ import annotations

import csv
import hashlib
import html
import io
import json
import math
import re
import threading
import time
import uuid
import zipfile
from collections import OrderedDict
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlencode

import httpx

DATA = Path(__file__).resolve().parents[1] / "data" / "indicators"
WDI = "https://api.worldbank.org/v2"
WDS = "https://www150.statcan.gc.ca/t1/wds/rest"
CKAN = "https://open.canada.ca/data/api/3/action/package_search"
WB_LICENSE = "https://data.worldbank.org/summary-terms-of-use"
CA_LICENSE = "https://www.statcan.gc.ca/en/terms-conditions/open-licence"
CPI = "v41693271"
COORD = "2.2.0.0.0.0.0.0.0.0"
COUNTRIES = {
    "CAN": "Canada",
    "AUS": "Australia",
    "USA": "United States",
    "GBR": "United Kingdom",
    "NZL": "New Zealand",
    "FRA": "France",
    "DEU": "Germany",
    "JPN": "Japan",
    "SWE": "Sweden",
    "NOR": "Norway",
    "NLD": "Netherlands",
    "KOR": "South Korea",
}

# Short display name, unit, expected native name (fail closed on a rebasing), caveat.
_FIELDS = {
    "NY.GDP.PCAP.KD": (
        "GDP per capita",
        "constant 2015 US$",
        "GDP per capita (constant 2015 US$)",
        "Real GDP per resident, not PPP adjusted. A national average hides distribution.",
    ),
    "SI.POV.GINI": (
        "Gini index",
        "0–100",
        "Gini index",
        "0 means equality. Check income vs consumption, taxes, transfers and survey design. Gaps are not zero.",
    ),
    "SP.POP.TOTL": (
        "Population",
        "people",
        "Population, total",
        "Midyear population estimates. Historical figures may be revised.",
    ),
    "SE.XPD.TOTL.GD.ZS": (
        "Education spending",
        "% of GDP",
        "Government expenditure on education, total (% of GDP)",
        "Government expenditure relative to GDP. This measures spending, not attainment or quality.",
    ),
    "SE.TER.ENRR": (
        "Tertiary enrollment",
        "% gross",
        "School enrollment, tertiary (% gross)",
        "All ages enrolled relative to the official age group. Gross rates may exceed 100%.",
    ),
    "SP.DYN.LE00.IN": (
        "Life expectancy",
        "years",
        "Life expectancy at birth, total (years)",
        "Period life expectancy at birth if prevailing mortality rates persist.",
    ),
    "NY.GDP.MKTP.KD": (
        "Real GDP",
        "constant 2015 US$",
        "GDP (constant 2015 US$)",
        "Whole economy, not per capita. Constant prices, not PPP adjusted.",
    ),
    CPI: (
        "Canada CPI",
        "2002 = 100",
        "Canada;All-items",
        "Canada only. Annual average all-items index level, not inflation. Statistics Canada table 18-10-0005-01.",
    ),
    "SP.POP.65UP.TO.ZS": (
        "Population aged 65+",
        "% of population",
        "Population ages 65 and above (% of total population)",
        "Share of all residents aged 65 or older. Age structure alone does not measure economic dependency.",
    ),
    "SH.XPD.CHEX.GD.ZS": (
        "Health spending",
        "% of GDP",
        "Current health expenditure (% of GDP)",
        "Current consumption of health goods and services excludes capital investment. GDP changes can move the ratio.",
    ),
    "SL.UEM.1524.ZS": (
        "Youth unemployment",
        "% of labour force, 15–24",
        "Unemployment, youth total (% of total labor force ages 15-24) (modeled ILO estimate)",
        "Modeled ILO estimates. The denominator covers youth in the labour force. Students outside the labour force are excluded.",
    ),
    "SL.UEM.NEET.ZS": (
        "Youth outside work and education",
        "% of youth",
        "Share of youth not in education, employment or training, total (% of youth population)",
        "Youth neither employed nor in education or training (NEET). Includes economically inactive youth. Check national survey definitions.",
    ),
    "IT.NET.USER.ZS": (
        "Internet use",
        "% of population",
        "Individuals using the Internet (% of population)",
        "Use from any location during the last three months. Access, speed and affordability are separate measures.",
    ),
    "EG.FEC.RNEW.ZS": (
        "Renewable energy share",
        "% of final energy",
        "Renewable energy consumption (% of total final energy consumption)",
        "Covers renewable sources in total final energy use across sectors. This is broader than electricity generation.",
    ),
    "GB.XPD.RSDV.GD.ZS": (
        "R&D spending",
        "% of GDP",
        "Research and development expenditure (% of GDP)",
        "Domestic research and development expenditure includes capital and current costs across sectors. Funding and outcomes can differ.",
    ),
    "EN.ATM.PM25.MC.M3": (
        "PM2.5 exposure",
        "µg/m³",
        "PM2.5 air pollution, mean annual exposure (micrograms per cubic meter)",
        "Annual mean population-weighted ambient exposure. National estimates can hide local pollution hotspots.",
    ),
    "NV.IND.MANF.ZS": (
        "Manufacturing value added",
        "% of GDP",
        "Manufacturing, value added (% of GDP)",
        "Manufacturing output less intermediate inputs as a share of GDP. Check industry classifications across releases.",
    ),
    "TM.VAL.FOOD.ZS.UN": (
        "Food imports",
        "% of merchandise imports",
        "Food imports (% of merchandise imports)",
        "Measures the share of merchandise import value classified as food. Price changes can affect the share independently of volume.",
    ),
    "SG.GEN.PARL.ZS": (
        "Women in parliament",
        "% of seats",
        "Proportion of seats held by women in national parliaments (%)",
        "Seats held by women in the single or lower chamber. Electoral timing and chamber design affect comparisons.",
    ),
    "ER.H2O.FWST.ZS": (
        "Water stress",
        "% of available freshwater",
        "Level of water stress: freshwater withdrawal as a proportion of available freshwater resources",
        "Freshwater withdrawals relative to renewable water after environmental flow needs. Values may exceed 100%. National averages hide regional stress.",
    ),
    "IT.NET.BBND.P2": (
        "Fixed broadband",
        "subscriptions per 100 people",
        "Fixed broadband subscriptions (per 100 people)",
        "Counts subscriptions, including shared or business connections. This is distinct from the share of households connected.",
    ),
    "EN.GHG.ALL.PC.CE.AR5": (
        "GHG emissions per capita",
        "t CO₂e per person",
        "Total greenhouse gas emissions excluding LULUCF per capita (t CO2e/capita)",
        "Excludes land use, land-use change and forestry. Uses AR5 global warming potentials. Avoid comparisons across accounting conventions.",
    ),
    "SM.POP.NETM": (
        "Net migration",
        "people",
        "Net migration",
        "Immigrants less emigrants over the period. Negative values indicate net outflow. Percentage changes near zero can be misleading.",
    ),
    "FS.AST.PRVT.GD.ZS": (
        "Private sector credit",
        "% of GDP",
        "Domestic credit to private sector (% of GDP)",
        "Credit supplied by financial corporations. Institutional coverage differs by country and can include some public enterprises.",
    ),
    "SH.H2O.SMDW.ZS": (
        "Safely managed drinking water",
        "% of population",
        "People using safely managed drinking water services (% of population)",
        "Improved source on premises, available when needed and free from specified contamination. Estimates can mask local gaps.",
    ),
    "SL.TLF.CACT.FE.ZS": (
        "Female labour participation",
        "% of women aged 15+",
        "Labor force participation rate, female (% of female population ages 15+) (modeled ILO estimate)",
        "Modeled ILO estimate of labour force participation, including those seeking work. Unpaid work can be undercounted.",
    ),
}

_DOMAINS = {
    "NY.GDP.PCAP.KD": "Economy",
    "SI.POV.GINI": "Inequality",
    "SP.POP.TOTL": "Demography",
    "SE.XPD.TOTL.GD.ZS": "Education",
    "SE.TER.ENRR": "Education",
    "SP.DYN.LE00.IN": "Health",
    "NY.GDP.MKTP.KD": "Economy",
    "v41693271": "Prices",
    "SP.POP.65UP.TO.ZS": "Demography",
    "SH.XPD.CHEX.GD.ZS": "Health",
    "SL.UEM.1524.ZS": "Employment",
    "SL.UEM.NEET.ZS": "Employment",
    "IT.NET.USER.ZS": "Digital access",
    "EG.FEC.RNEW.ZS": "Energy",
    "GB.XPD.RSDV.GD.ZS": "Innovation",
    "EN.ATM.PM25.MC.M3": "Environment",
    "NV.IND.MANF.ZS": "Economy",
    "TM.VAL.FOOD.ZS.UN": "Trade",
    "SG.GEN.PARL.ZS": "Representation",
    "ER.H2O.FWST.ZS": "Environment",
    "IT.NET.BBND.P2": "Digital access",
    "EN.GHG.ALL.PC.CE.AR5": "Climate",
    "SM.POP.NETM": "Demography",
    "FS.AST.PRVT.GD.ZS": "Finance",
    "SH.H2O.SMDW.ZS": "Infrastructure",
    "SL.TLF.CACT.FE.ZS": "Employment",
}
_BULK = frozenset(
    [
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


def series() -> list[dict]:
    return [
        {
            "id": code,
            "label": label,
            "domain": _DOMAINS[code],
            "license_type": "Statistics Canada Open Licence"
            if code == CPI
            else "CC BY-4.0",
            "unit": unit,
            "native_label": native,
            "note": note,
            "source": "Statistics Canada" if code == CPI else "World Bank WDI",
            "license": CA_LICENSE if code == CPI else WB_LICENSE,
            "url": (
                "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000501"
                if code == CPI
                else "https://data.worldbank.org/indicator/" + code
            ),
            "countries": ["CAN"] if code == CPI else list(COUNTRIES),
        }
        for code, (label, unit, native, note) in _FIELDS.items()
    ]


_catalog = {s["id"]: s for s in series()}
_lock = threading.Lock()
_cache: OrderedDict[str, tuple[dict, bytes]] = OrderedDict()
_last_request = 0.0


def _pace():
    """Single-user process budget, at most five new requests/s across providers."""
    global _last_request
    with _lock:
        time.sleep(max(0.0, _last_request + 0.2 - time.monotonic()))
        _last_request = time.monotonic()


def _retry_delay(value: str | None) -> float:
    if not value:
        return 0.6
    try:
        wait = (
            float(value)
            if value.isdigit()
            else parsedate_to_datetime(value).timestamp() - time.time()
        )
    except (ValueError, TypeError, OverflowError):
        raise ValueError("Source requested a later retry.") from None
    if wait > 4:
        raise ValueError("Source busy. Retry later, following its published limits.")
    return max(0.6, wait)


def _fetch(url: str, *, vector_info=False, remember=True) -> tuple[dict, bytes]:
    """Bounded, conditional read. Never persist CKAN search terms in this cache."""
    with _lock:
        old = _cache.get(url)
    headers = {
        "Accept": "application/zip"
        if url.endswith("downloadformat=csv")
        else "application/json",
        "User-Agent": "Civitas-Atlas/1.0 (public indicators)",
    }
    if old:
        for field, header in (
            ("etag", "If-None-Match"),
            ("last_modified", "If-Modified-Since"),
        ):
            if old[0].get(field):
                headers[header] = old[0][field]
    kwargs = {"json": [{"vectorId": 41693271}]} if vector_info else {}
    with httpx.Client(
        timeout=httpx.Timeout(15.0, connect=6.0), follow_redirects=False
    ) as client:
        for attempt in range(2):
            _pace()
            try:
                with client.stream(
                    "POST" if vector_info else "GET", url, headers=headers, **kwargs
                ) as r:
                    if r.status_code == 304 and old:
                        return old
                    if r.status_code in {429, 502, 503, 504} and not attempt:
                        time.sleep(_retry_delay(r.headers.get("retry-after")))
                        continue
                    if r.status_code != 200:
                        raise ValueError(
                            f"Official source returned HTTP {r.status_code}. Try later."
                        )
                    buf = bytearray()
                    for chunk in r.iter_bytes(65536):
                        if len(buf) + len(chunk) > 1_000_000:
                            raise ValueError(
                                "Source exceeded the one MB response limit."
                            )
                        buf.extend(chunk)
                    raw = bytes(buf)
                    break
            except httpx.TransportError:
                if attempt:
                    raise ValueError(
                        "Network error reaching the official source. Try later."
                    ) from None
                time.sleep(0.6)
    metadata = {
        "url": url,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "retrieved": datetime.now(UTC).isoformat(timespec="seconds"),
        "etag": r.headers.get("etag"),
        "last_modified": r.headers.get("last-modified"),
    }
    if vector_info:
        metadata.update(method="POST", body=kwargs["json"])
    if remember:
        with _lock:
            _cache[url] = (metadata, raw)
            _cache.move_to_end(url)
            if len(_cache) > 48:
                _cache.popitem(last=False)
    return metadata, raw


def evidence(sha256: str) -> bytes:
    """Read official entity bytes by digest, never by a user-controlled path."""
    if not re.fullmatch(r"[0-9a-f]{64}", sha256):
        raise ValueError("Invalid evidence hash.")
    with _lock:
        for meta, raw in _cache.values():
            if meta["sha256"] == sha256:
                return raw
    path = DATA / (sha256 + ".json")
    raw = (path if path.exists() else path.with_suffix(".zip")).read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha256:
        raise ValueError("Snapshot integrity check failed.")
    return raw


def _url(code, countries, start, end):
    if code in _BULK:
        return f"{WDI}/en/indicator/{code}?downloadformat=csv"
    if code == CPI:
        return (
            f"{WDS}/getDataFromVectorByReferencePeriodRange?vectorIds=41693271"
            f"&startRefPeriod={start}-01-01&endReferencePeriod={end}-12-31"
        )
    return (
        f"{WDI}/country/{';'.join(countries)}/indicator/{code}"
        f"?format=json&date={start}:{end}&source=2&per_page=1000"
    )


def _metadata_url(code):
    if code == CPI:
        return WDS + "/getSeriesInfoFromVector"
    return f"{WDI}/indicator/{code}?source=2&format=json"


def _validate_info(code, raw):
    response = json.loads(raw)
    if code == CPI:
        item = response[0]["object"]
        if (
            response[0]["status"] != "SUCCESS"
            or item["responseStatusCode"] != 0
            or item["vectorId"] != 41693271
            or item["productId"] != 18100005
            or item["coordinate"] != COORD
            or item["frequencyCode"] != 12
            or item["scalarFactorCode"] != 0
            or item["memberUomCode"] != 17
            or item["terminated"] != 0
            or item["SeriesTitleEn"] != _FIELDS[code][2]
        ):
            raise ValueError(
                "Statistics Canada CPI definition changed. Review the series before use."
            )
    else:
        item = response[1][0]
        if (
            item["id"] != code
            or item["name"] != _FIELDS[code][2]
            or str(item["source"]["id"]) != "2"
        ):
            raise ValueError("WDI definition changed. Review the series before use.")


def _collect(code, countries, start, end):
    definition, info = _fetch(_metadata_url(code), vector_info=(code == CPI))
    _validate_info(code, info)
    query, raw = _fetch(_url(code, countries, start, end))
    return {"series": code, "metadata": definition, "data": query}, info, raw


def _wdi_points(code, response):
    header, rows = response
    if (
        str(header["sourceid"]) != "2"
        or header["page"] != 1
        or header["pages"] != 1
        or int(header["total"]) != len(rows)
    ):
        raise ValueError("Expected one complete WDI response page.")
    for point in rows:
        indicator = point["indicator"]
        if (
            indicator["id"] != code
            or indicator["value"] != _FIELDS[code][2]
            or not re.fullmatch("[0-9]{4}", point["date"])
        ):
            raise ValueError("Unexpected WDI series, unit, or frequency.")
        yield (
            point["countryiso3code"],
            int(point["date"]),
            point["value"],
            header["lastupdated"],
            str(point["obs_status"]),
            "",
        )


def _canada_points(response):
    [record] = response
    item = record["object"]
    if (
        record["status"] != "SUCCESS"
        or item["responseStatusCode"] != 0
        or item["vectorId"] != 41693271
        or item["productId"] != 18100005
        or item["coordinate"] != COORD
    ):
        raise ValueError("Statistics Canada returned a different vector or an error.")
    for point in item["vectorDataPoint"]:
        if (
            point["frequencyCode"] != 12
            or point["scalarFactorCode"] != 0
            or not re.fullmatch("[0-9]{4}-01-01", point["refPer"])
            or point["refPer2"]
        ):
            raise ValueError("Unexpected CPI scale or period.")
        security, quality, symbol = (
            point["securityLevelCode"],
            point["statusCode"],
            point["symbolCode"],
        )
        status = ""
        if security != 0:
            if point["value"] is not None:
                raise ValueError("Unexpected value in a restricted record.")
            status = "suppressed"
        elif quality not in {0, 3, 4, 5, 6, 7}:
            status = "withheld"
        native = f"security={security}, status={quality}, symbol={symbol}"
        yield (
            "CAN",
            int(point["refPer"][:4]),
            None if status else point["value"],
            point["releaseTime"],
            native,
            status,
        )


def _bulk_points(code, raw, countries, start, end):
    """Read one bounded WDI CSV directly from the publisher ZIP, never extract to disk."""
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            [member] = [
                m
                for m in archive.infolist()
                if m.filename.startswith("API_") and m.filename.endswith(".csv")
            ]
            if member.file_size > 2_000_000:
                raise ValueError("WDI CSV exceeds the supported size.")
            with archive.open(member) as handle:
                content = handle.read(2_000_001)
    except (zipfile.BadZipFile, RuntimeError, ValueError):
        raise ValueError(
            "Unrecognized WDI archive. Check the source release."
        ) from None
    if len(content) > 2_000_000:
        raise ValueError("WDI CSV exceeds the supported size.")
    stream = io.StringIO(content.decode("utf-8-sig"), newline="")
    reader = csv.reader(stream)
    heading = [next(reader, []) for _ in range(4)]
    if (
        heading[0][:2] != ["Data Source", "World Development Indicators"]
        or heading[2][:1] != ["Last Updated Date"]
        or len(heading[2]) < 2
    ):
        raise ValueError("Unexpected WDI dataset or release metadata.")
    release = heading[2][1]
    datetime.strptime(release, "%Y-%m-%d")
    table = csv.DictReader(stream)
    fields = table.fieldnames or []
    if fields[:4] != [
        "Country Name",
        "Country Code",
        "Indicator Name",
        "Indicator Code",
    ]:
        raise ValueError("Unexpected WDI columns.")
    years = [y for y in fields[4:] if y]
    if len(set(years)) != len(years) or any(
        not re.fullmatch("[0-9]{4}", y) for y in years
    ):
        raise ValueError("Unexpected or duplicate WDI annual period.")
    selected = [y for y in years if start <= int(y) <= end]
    found = set()
    for row in table:
        iso = row["Country Code"]
        if iso not in countries:
            continue
        if (
            iso in found
            or row["Indicator Code"] != code
            or row["Indicator Name"] != _FIELDS[code][2]
        ):
            raise ValueError("Duplicate country or unexpected WDI definition.")
        found.add(iso)
        for year in selected:
            cell = row[year]
            if cell is None:
                raise ValueError("Incomplete WDI row.")
            value = float(cell) if cell != "" else None
            yield iso, int(year), value, release, "", ""
    if found != set(countries):
        raise ValueError("Incomplete country coverage in WDI archive.")


def _parse(entry, info, raw, countries, start, end):
    code, batch, definition = entry["series"], entry["data"], entry["metadata"]
    if (
        batch["url"] != _url(code, countries, start, end)
        or definition["url"] != _metadata_url(code)
        or hashlib.sha256(raw).hexdigest() != batch["sha256"]
        or hashlib.sha256(info).hexdigest() != definition["sha256"]
    ):
        raise ValueError("Data or metadata provenance mismatch.")
    _validate_info(code, info)
    spec = _catalog[code]
    gdp = code in {"NY.GDP.MKTP.KD", "NY.GDP.PCAP.KD"}
    if code == CPI:
        points = _canada_points(json.loads(raw))
    elif code in _BULK:
        points = _bulk_points(code, raw, countries, start, end)
    else:
        points = _wdi_points(code, json.loads(raw))
    result, seen = [], set()
    for country, year, value, release, native, flag in points:
        if (
            country not in countries
            or not start <= year <= end
            or (country, year) in seen
        ):
            raise ValueError("Duplicate or out-of-scope observation.")
        seen.add((country, year))
        if value is not None and (
            type(value) not in (int, float) or not math.isfinite(value)
        ):
            raise ValueError("Non-numeric or non-finite observation.")
        if code == "SI.POV.GINI" and value is not None and not 0 <= value <= 100:
            raise ValueError("Unexpected Gini scale.")
        attribution = (
            f"Adapted from Statistics Canada, Consumer Price Index, annual average, "
            f"not seasonally adjusted, {year}. This does not constitute an endorsement "
            "by Statistics Canada of this product."
            if code == CPI
            else f"The World Bank: World Development Indicators. {WB_LICENSE}"
        )
        result.append(
            dict(
                country=country,
                year=year,
                series=code,
                value=value,
                original_value=value,
                release=release,
                frequency="annual",
                unit=spec["unit"],
                source=spec["source"],
                status=flag or ("missing" if value is None else "observed"),
                status_native=native,
                base="2015" if gdp else "2002" if code == CPI else None,
                scale=1,
                currency="USD" if gdp else None,
                geo_vintage="as reported",
                dimensions="Canada;All-items;DGUID=2021A000011124"
                if code == CPI
                else "national",
                license=spec["license"],
                attribution=attribution,
                metadata_url=definition["url"],
                metadata_sha256=definition["sha256"],
                metadata_retrieved=definition["retrieved"],
                **batch,
            )
        )
    if not result:
        raise ValueError("No observations returned by source.")
    return result


def bundled() -> list[dict]:
    """Validate and decode the offline release locally, without fetching anything."""
    manifest = json.loads((DATA / "manifest.json").read_bytes())
    if [item["series"] for item in manifest] != list(_FIELDS):
        raise ValueError("Unexpected release contents.")
    rows = []
    for entry in manifest:
        info = evidence(entry["metadata"]["sha256"])
        raw = evidence(entry["data"]["sha256"])
        rows.extend(_parse(entry, info, raw, list(COUNTRIES), 2000, 2024))
    return rows


def live(series_id: str, countries: list[str], start: int, end: int) -> list[dict]:
    """Fetch a single complete, bounded panel. Coverage gaps are never imputed."""
    if (
        series_id not in _FIELDS
        or not countries
        or not set(countries) <= COUNTRIES.keys()
    ):
        raise ValueError("Unsupported indicator or geography.")
    if len(countries) != len(set(countries)):
        raise ValueError("Duplicate geography.")
    if (
        type(start) is not int
        or type(end) is not int
        or not 1900 <= start <= end <= 2100
        or end - start > 80
    ):
        raise ValueError("Choose up to 81 years within 1900–2100.")
    if series_id == CPI and "CAN" not in countries:
        raise ValueError("The Statistics Canada CPI series covers only Canada.")
    try:
        entry, info, raw = _collect(series_id, countries, start, end)
        return _parse(entry, info, raw, countries, start, end)
    except (KeyError, IndexError, TypeError, AttributeError, json.JSONDecodeError):
        raise ValueError(
            "Unexpected response from official source. Refresh cancelled."
        ) from None


def _plain(value, limit):
    if not isinstance(value, str):
        return ""
    clean = re.sub(r"<[^>]*>", " ", html.unescape(value[:4000]))
    return " ".join(clean.split())[:limit]


def discover(query: str, cursor: int = 0) -> list[dict]:
    """Search public CKAN metadata. The caller must render these strings as text."""
    query = " ".join(query.split())
    if not 1 <= len(query) <= 120 or type(cursor) is not int or not 0 <= cursor <= 1000:
        raise ValueError("Use 1–120 search characters and a valid catalog offset.")
    params = urlencode({"q": query, "rows": 10, "start": cursor})
    _, raw = _fetch(CKAN + "?" + params, remember=False)
    try:
        payload = json.loads(raw)
        if payload["success"] is not True:
            raise ValueError("Catalog search failed.")
        hits = []
        for item in payload["result"]["results"][:10]:
            if item.get("private"):
                continue
            identifier = str(uuid.UUID(item["id"]))
            title = (item.get("title_translated") or {}).get("en") or item.get("title")
            note = (item.get("notes_translated") or {}).get("en") or item.get("notes")
            hits.append(
                {
                    "title": _plain(title, 200) or identifier,
                    "description": _plain(note, 480),
                    "url": f"https://open.canada.ca/data/en/dataset/{identifier}",
                }
            )
        return hits
    except (KeyError, TypeError, AttributeError, json.JSONDecodeError):
        raise ValueError("Unexpected government catalog response.") from None


def rebuild(destination: Path):
    """Capture a new release in a new directory without replacing any prior release."""
    if destination.exists():
        raise FileExistsError("Choose a new, empty destination path.")
    records, files = [], {}
    for code in _FIELDS:
        entry, info, raw = _collect(code, list(COUNTRIES), 2000, 2024)
        _parse(entry, info, raw, list(COUNTRIES), 2000, 2024)
        records.append(entry)
        files[entry["metadata"]["sha256"]] = info
        files[entry["data"]["sha256"]] = raw
    destination.mkdir(parents=True)
    for sha, content in files.items():
        suffix = ".zip" if content.startswith(b"PK") else ".json"
        (destination / (sha + suffix)).write_bytes(content)
    (destination / "manifest.json").write_text(
        json.dumps(records, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Verify bundled data or collect a new release."
    )
    parser.add_argument("--rebuild", type=Path, metavar="NEW_DIRECTORY")
    args = parser.parse_args()
    if args.rebuild:
        rebuild(args.rebuild)
        print(
            f"Candidate saved at {args.rebuild}. Review any release and license changes before use."
        )
    else:
        observations = bundled()
        print(
            len(observations),
            "records,",
            sum(r["value"] is not None for r in observations),
            "non-missing values.",
        )
