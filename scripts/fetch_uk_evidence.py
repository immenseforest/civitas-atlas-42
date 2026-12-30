"""Explicitly acquire only the reviewed UK original-section XML evidence."""

import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from atlas import uk

URLS = {
    "ukpga-2008-27-s1": "https://www.legislation.gov.uk/ukpga/2008/27/section/1/enacted/data.xml",
    "ukpga-2008-27-s4": "https://www.legislation.gov.uk/ukpga/2008/27/section/4/enacted/data.xml",
}
LIMIT = 32768
RECOVERY = (
    "The reviewed evidence was not installed or changed at the provider. "
    "Restore the exact original XMLs from a trusted copy of the reviewed release "
    "into data/law, then retry. Do not edit the pins."
)


def acquire(client, key):
    if key not in URLS:
        raise ValueError("Unknown approved provision.")
    deadline = time.monotonic() + 15
    with client.stream("GET", URLS[key], follow_redirects=False) as response:
        if response.status_code != 200:
            raise ValueError(f"Expected HTTP 200, received {response.status_code}.")
        if response.headers.get("Content-Encoding", "identity").lower() != "identity":
            raise ValueError("Expected identity-encoded XML evidence.")
        length = response.headers.get("Content-Length")
        if length is not None and (
            not length.isdecimal() or not 0 < int(length) <= LIMIT
        ):
            raise ValueError("Evidence exceeds approved size or has invalid length.")
        raw = bytearray()
        for chunk in response.iter_raw():
            if time.monotonic() > deadline:
                raise ValueError("Evidence download exceeded the time limit.")
            if len(raw) + len(chunk) > LIMIT:
                raise ValueError("Evidence exceeds approved size.")
            raw.extend(chunk)
    if time.monotonic() > deadline:
        raise ValueError("Evidence download exceeded the time limit.")
    # This checks the exact approved key, SHA-256, external OGL review, and XML identity.
    uk.parse(key, bytes(raw), uk.LICENSE)
    return bytes(raw)


def install(client, key):
    if key not in URLS:
        raise ValueError("Unknown approved provision.")
    target = uk.DATA / (key + ".xml")
    if target.exists():
        uk.load(key)
        return "Already verified"
    raw = acquire(client, key)
    # Exclusive creation: never replace an existing file.
    with target.open("xb") as stream:
        stream.write(raw)
    return "Installed and verified"


def main():
    try:
        with httpx.Client(
            timeout=httpx.Timeout(5.0),
            trust_env=False,
            follow_redirects=False,
            headers={
                "User-Agent": "CivitasAtlas/1.0",
                "Accept": "application/xml",
                "Accept-Encoding": "identity",
            },
        ) as client:
            for key in URLS:
                print(f"{key}: {install(client, key)}")
    except (OSError, ValueError, httpx.HTTPError) as exc:
        print(f"UK evidence setup failed: {exc}", file=sys.stderr)
        print(RECOVERY, file=sys.stderr)
        return 1
    print("UK evidence is ready. Reopen the Law Library or choose United Kingdom.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
