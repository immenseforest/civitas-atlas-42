import httpx
import pytest

from atlas import copilot
from scripts.planner_eval import BASE, run


def test_gold(monkeypatch):
    monkeypatch.setattr(
        copilot.httpx, "Client", lambda **kw: pytest.fail("unexpected inference")
    )
    # The original gold patch conflicts with the base lag. Keep the raw miss.
    misses = [r for r in run()["cases"] if not r["ok"]]
    assert [(r["text"], r["actual"]) for r in misses] == [("South Korea 2017", None)]
    with pytest.raises(ValueError, match="room for the lag"):
        copilot.propose(copilot.Prompt(base=BASE, text="South Korea 2017"))
    assert copilot.propose(copilot.Prompt(base=BASE, text="South Korea 2017 lag 0"))[
        "plan"
    ] == misses[0]["expected"] | {"lag": 0}


def test_timeout(monkeypatch):
    monkeypatch.setattr(copilot, "MODEL_ON", True)
    monkeypatch.setattr(copilot, "MODEL_REV", "mock@" + "a" * 40)

    def timeout(self, url, **kw):
        assert url == copilot.LOCAL
        raise httpx.ReadTimeout("mock")

    monkeypatch.setattr(httpx.Client, "post", timeout)
    with pytest.raises(httpx.ReadTimeout):
        copilot.propose(copilot.Prompt(base=BASE, text="Canada", local=True))


@pytest.mark.parametrize(
    "text,countries",
    [
        ("show us Canada", ["CAN"]),
        ("US", ["USA"]),
        ("show US Canada", ["USA", "CAN"]),
        ("show us USA and CAN", ["USA", "CAN"]),
        ("U.S.", ["USA"]),
        ("show us GDP", BASE["countries"]),
        ("AUS, CAN and US", ["AUS", "CAN", "USA"]),
        *[(code, [code]) for code in copilot.sources.COUNTRIES],
    ],
)
def test_explicit_country(text, countries):
    plan = copilot.rules(copilot.Prompt(text=text, base=BASE))
    assert plan.countries == countries


@pytest.mark.parametrize("text", ["us", "show us", "can", "GDP in us"])
def test_ambiguous_country(text):
    with pytest.raises(ValueError, match="Unsupported"):
        copilot.rules(copilot.Prompt(text=text, base=BASE))
