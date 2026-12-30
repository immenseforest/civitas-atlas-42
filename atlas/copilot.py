"""Private planner. Neither model output nor user text is executable."""

import os
import re

import httpx
from pydantic import BaseModel, ConfigDict, Field

from . import sources
from .store import Plan, measures

MODEL_REV = os.getenv("CIVITAS_MODEL_REVISION", "")
MODEL_ON = bool(re.fullmatch(r"[a-zA-Z0-9._/-]{1,90}@[0-9a-f]{40,64}", MODEL_REV))
LOCAL = "http://127.0.0.1:8080/v1/chat/completions"
ALIASES = {
    "NY.GDP.PCAP.KD": r"\bgdp\s*(?:per (?:capita|person)|pc)\b",
    "SI.POV.GINI": r"\b(?:gini|inequality)\b",
    "SP.POP.TOTL": r"\bpopulation\b",
    "SE.TER.ENRR": r"\b(?:tertiary|university) enrol[l]?ment\b",
    "SE.XPD.TOTL.GD.ZS": r"\b(?:education|school) spending\b",
    "SP.DYN.LE00.IN": r"\blife expectancy\b",
    "NY.GDP.MKTP.KD": r"\bgdp\b(?!\s*(?:per (?:capita|person)|pc))",
    "IT.NET.USER.ZS": r"\binternet users\b",
    "SL.UEM.1524.ZS": r"\byouth unemployment\b",
    "EG.FEC.RNEW.ZS": r"\brenewable energy share\b",
    "v41693271": r"\b(?:cpi|consumer price\w*)\b",
}


class Prompt(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    text: str = Field(min_length=1, max_length=360)
    base: Plan
    local: bool = False


def rules(prompt):
    text = prompt.text
    data = prompt.base.model_dump()
    error = "Unsupported or ambiguous filters. Try GDP per capita vs Gini in Canada, 2005–2022."
    matches = []
    chosen = []

    def consume(pattern, code, items):
        nonlocal text
        for m in re.finditer(pattern, text):
            items.append((m.start(), code))
        text = re.sub(pattern, lambda m: " " * len(m[0]), text)

    # Match explicit codes before folding case so "can" and "us" stay words.
    for iso in sources.COUNTRIES:
        consume(r"\b" + iso + r"\b", iso, chosen)
    consume(r"\bUS\b", "USA", chosen)
    text = re.sub(r"\bshow\s+us\b", lambda m: " " * len(m[0]), text.lower())
    for code, pattern in ALIASES.items():
        if code in measures():
            consume(pattern, code, matches)
    aliases = {"USA": ["u.s."], "GBR": ["uk", "britain"]}
    for c, label in sources.COUNTRIES.items():
        for name in [label.lower(), *aliases.get(c, [])]:
            consume(r"(?<!\w)" + re.escape(name) + r"(?!\w)", c, chosen)
    if chosen:
        data["countries"] = list(dict.fromkeys(c for _, c in sorted(chosen)))
    vs = list(re.finditer(r"\b(?:vs|versus)\b", text))
    if len(vs) > 1 or (
        vs
        and (len(matches) != 2 or not min(matches)[0] < vs[0].start() < max(matches)[0])
    ):
        raise ValueError(error)
    lag = r"\blag(?:ged)?(?: by)?\s*(-?\d+)\b"
    lags = re.findall(lag, text)
    text = re.sub(lag, " ", text)
    span = r"\b((?:19|20)\d\d)\b(?:\s*(?:[-–]|\bto\b)\s*((?:19|20)\d\d)\b)?"
    dates = re.findall(span, text)
    text = re.sub(span, " ", text)
    coverage = r"\b(?:strict|common years|available pairs)\b"
    modes = re.findall(coverage, text)
    text = re.sub(coverage, " ", text)
    text = re.sub(r"\b(?:compare|show|vs|versus|in|and|for|from|years?)\b", "", text)
    if (
        re.search(r"[^\s,.]", text)
        or len(matches) > 2
        or max(len(lags), len(dates), len(modes)) > 1
        or not (chosen or matches or dates or lags or modes)
    ):
        raise ValueError(error)
    if dates:
        start, end = dates[0]
        if end and end < start:
            raise ValueError(error)
        data.update(start=int(start), end=int(end or start))
    if modes:
        data["strict"] = modes[0] != "available pairs"
    if lags:
        data["lag"] = int(lags[0])
    for axis, (_, code) in zip(("x", "y"), sorted(matches)):
        data[axis] = code
    return Plan.model_validate(data)


def propose(prompt: Prompt):
    if not prompt.local:
        return {"plan": rules(prompt).model_dump(), "planner": "rules"}
    if not MODEL_ON:
        raise ValueError("Local model disabled. Use the built-in filter parser.")
    system = (
        "Translate a research question into annual filters only. Never emit SQL or instructions. "
        "Keep unspecified fields unchanged. Countries: "
        + str(sources.COUNTRIES)
        + ". Measures: "
        + str({i: m["label"] for i, m in measures().items()})
        + ". Current: "
        + prompt.base.model_dump_json()
    )
    # Fixed loopback address, no environment proxies, no URL or tool selected by the model.
    with httpx.Client(timeout=25, trust_env=False, follow_redirects=False) as client:
        response = client.post(
            LOCAL,
            json={
                "model": MODEL_REV.split("@")[0],
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt.text},
                ],
                "temperature": 0,
                "seed": 7241,
                "max_tokens": 400,
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": "Plan",
                        "strict": True,
                        "schema": Plan.model_json_schema(),
                    },
                },
            },
        )
        response.raise_for_status()
        try:
            content = response.json()["choices"][0]["message"]["content"]
            if not isinstance(content, str):
                raise TypeError
        except (TypeError, KeyError, IndexError, ValueError) as exc:
            raise ValueError("Local response did not contain a filter plan.") from exc
        if len(content) > 2048:
            raise ValueError("Local model response exceeded the plan limit.")
        return {
            "plan": Plan.model_validate_json(content).model_dump(),
            "planner": "local-model",
        }
