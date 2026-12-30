import hashlib
import math

import pytest

from atlas import law, uk
from scripts import legal_eval as bench


@pytest.fixture
def reviewed_xml():
    if not all((uk.DATA / (key + ".xml")).is_file() for key in uk.PINS):
        pytest.skip("Install reviewed UK evidence with scripts/fetch_uk_evidence.py")


def test_official_xml_exact_citations(reviewed_xml):
    for key, section, anchor, phrase in [
        (
            bench.ONE,
            "1(1)",
            "section-1-1",
            "at least 80% lower than the 1990 baseline.",
        ),
        (bench.FOUR, "4(1)(a)", "section-4-1-a", "period of five years"),
    ]:
        item, raw = uk.load(key)
        assert hashlib.sha256(raw).hexdigest() == item["sha256"]
        assert item["citation"] == "2008 c. 27, s. " + section
        assert (
            item["url"]
            == f"https://www.legislation.gov.uk/ukpga/2008/27/section/{section[0]}/enacted#{anchor}"
        )
        assert item["license"] == uk.LICENSE and item["effective_date"] is None
        assert item["date"] == "2008-11-26" and item["date_kind"] == "Enactment"
        assert (
            phrase in item["quote"]
            and ("<Text>" + item["quote"] + "</Text>").encode() in raw
        )
        assert item["country"] == "GBR" and "Crown" in item["rights"]


def test_fail_closed_before_parsing(monkeypatch, reviewed_xml):
    raw = uk.load(bench.ONE)[1]
    monkeypatch.setattr(uk.ET, "fromstring", lambda *_: pytest.fail("Parser reached"))
    for payload, licence in [
        (b"<broken", uk.LICENSE),
        (raw, ""),
        (raw, "unknown"),
        (b"x" * 32769, uk.LICENSE),
        (raw + b" ", uk.LICENSE),
        (uk.DATA.joinpath(bench.FOUR + ".xml").read_bytes(), uk.LICENSE),
    ]:
        with pytest.raises(ValueError):
            uk.parse(bench.ONE, payload, licence)


def test_scoring_and_limited_diagnostic(reviewed_xml):
    assert bench.scores(["a", "b"], ["c", "b", "d", "a"]) == pytest.approx(
        [0.5, 0.5, 1 / (1 + math.log2(3))]
    )
    assert bench.scores(["a"], []) == [0, 0, 0]
    original = bench.evaluate(baseline=True)
    result = bench.evaluate()
    assert result["macro"] == pytest.approx([12 / 14] * 3)
    assert result["macro"][0] == original["macro"][0]
    assert result["macro"][1] > original["macro"][1]
    assert result["macro"][2] > original["macro"][2]
    assert result["correct_empty"] == result["absent"] == 4
    assert not law.search("section 4(2)", "GBR")
    assert not law.search("noSuchTerm OR carbon", "GBR")
    assert [r["id"] for r in law.search("s. 4(1)(a)", "GBR")] == [bench.FOUR]
