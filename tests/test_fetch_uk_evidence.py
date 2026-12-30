import httpx
import pytest

from atlas import uk
from scripts import fetch_uk_evidence as fetch


@pytest.mark.parametrize(
    "status,headers,payload",
    [
        (302, {"Location": "https://example.invalid"}, b""),
        (200, {"Content-Length": "32769"}, b"x"),
        (200, {"Content-Encoding": "gzip"}, b"x"),
        (200, {}, b"x" * 32769),
        (200, {}, b"<unreviewed/>"),
    ],
)
def test_rejected_download_never_writes(tmp_path, monkeypatch, status, headers, payload):
    monkeypatch.setattr(uk, "DATA", tmp_path)
    key = next(iter(fetch.URLS))

    def handle(request):
        assert str(request.url) == fetch.URLS[key]
        return httpx.Response(status, headers=headers, stream=httpx.ByteStream(payload))

    with httpx.Client(transport=httpx.MockTransport(handle)) as client, pytest.raises(ValueError):
        fetch.install(client, key)
    assert not list(tmp_path.iterdir())


def test_existing_invalid_file_not_replaced(tmp_path, monkeypatch):
    monkeypatch.setattr(uk, "DATA", tmp_path)
    key = next(iter(fetch.URLS))
    path = tmp_path / (key + ".xml")
    path.write_bytes(b"invalid existing evidence")

    def unexpected(*args):
        pytest.fail("Existing evidence must never trigger a fetch")

    with httpx.Client(transport=httpx.MockTransport(unexpected)) as client, pytest.raises(ValueError):
        fetch.install(client, key)
    assert path.read_bytes() == b"invalid existing evidence"
