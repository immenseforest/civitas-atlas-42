"""Two reviewed CLML provision responses. No live network or generic XML ingestion."""

import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data/law"
LICENSE = "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
BASE = "http://www.legislation.gov.uk/ukpga/2008/27"
NS = {
    "l": "http://www.legislation.gov.uk/namespaces/legislation",
    "m": "http://www.legislation.gov.uk/namespaces/metadata",
    "dc": "http://purl.org/dc/elements/1.1/",
}
PINS = {
    "ukpga-2008-27-s1": (
        "1",
        "29bd58c74a9698e1cb05025c9fad6a3b8dd60afbb837d1d4b6921bdf13aa01bc",
        "2026-12-30T16:16:11Z",
    ),
    "ukpga-2008-27-s4": (
        "4",
        "f96bdcf79b0b0b64ff4192976d186a659600bf6c364c4b511f0d3d3b384a80a9",
        "2026-12-30T16:16:38Z",
    ),
}


def parse(key, raw, licence):
    # The two XML entities carry no licence field. The external OGL review
    # covers only these entity digests. Reject any other payload before XML parsing.
    if key not in PINS or licence != LICENSE or not 0 < len(raw) <= 32768:
        raise ValueError("Unapproved provision, licence or size.")
    section, digest, retrieved = PINS[key]
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Unreviewed UK evidence. Verify the version and rights.")
    root = ET.fromstring(raw)
    uri = f"{BASE}/section/{section}/enacted"
    part = root.find(".//l:P1", NS)
    path = "/1" if section == "1" else "/1/a"
    tag = "P2" if section == "1" else "P3"
    anchor = f"section-{section}" + path.replace("/", "-")
    element = part.find(f".//l:{tag}[@id='{anchor}']", NS)
    if (
        root.get("DocumentURI") != BASE + "/enacted"
        or root.findtext("m:Metadata/dc:identifier", namespaces=NS) != uri
        or root.findtext("m:Metadata/dc:title", namespaces=NS)
        != "Climate Change Act 2008"
        or root.find(".//m:EnactmentDate", NS).get("Date") != "2008-11-26"
        or part.get("DocumentURI") != uri
        or part.findtext("l:Pnumber", namespaces=NS) != section
        or element.get("DocumentURI") != uri.replace("/enacted", path + "/enacted")
    ):
        raise ValueError("Unexpected section identity.")
    quote = element.findtext(f"l:{tag}para/l:Text", namespaces=NS)
    if not quote:
        raise ValueError("No provision text.")
    heading = root.findtext(".//l:P1group/l:Title", namespaces=NS)
    cite = "1(1)" if section == "1" else "4(1)(a)"
    url = uri.replace("http:", "https:")
    return {
        "id": key,
        "country": "GBR",
        "source": "legislation.gov.uk",
        "type": "UK Act",
        "authority": "UK Parliament",
        "date_kind": "Enactment",
        "date": "2008-11-26",
        "effective_date": None,
        "version": "Original as enacted · historical text",
        "section": "Section " + cite,
        "citation": "2008 c. 27, s. " + cite,
        "docket": "ukpga/2008/27",
        "title": f"Climate Change Act 2008 · Section {section} · {heading}",
        "note": "Original text only. Later amendments and commencement are outside this record. Check the current version separately.",
        "quote": quote,
        "anchor": anchor,
        "url": url + "#" + anchor,
        "xml_url": url + "/data.xml",
        "sha256": digest,
        "retrieved": retrieved,
        "license": LICENSE,
        "rights": "© Crown copyright and database right. Contains public sector information licensed under the Open Government Licence v3.0. Source: legislation.gov.uk.",
    }


def load(key):
    if key not in PINS:
        raise ValueError("Unknown UK provision.")
    try:
        with (DATA / (key + ".xml")).open("rb") as stream:
            raw = stream.read(32769)
    except FileNotFoundError as exc:
        raise ValueError(
            "UK evidence is not installed. Run python scripts/fetch_uk_evidence.py "
            "from the project folder, or restore the exact reviewed XML files."
        ) from exc
    return parse(key, raw, LICENSE), raw
