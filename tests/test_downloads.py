import socket
import threading

import pytest

from codefable_export.services.downloads import allowed, estimate_sizes, metadata, validate_url
from codefable_export.services.library import reference


@pytest.mark.parametrize(
    "url,platform",
    [
        ("https://youtube.com/shorts/abcdefghijk", "YouTube"),
        ("https://www.instagram.com/reel/ABCDE_f12/?igsh=abc", "Instagram"),
        ("https://instagram.com/p/ABCDEF/?test=1", "Instagram"),
        ("https://www.tiktok.com/@canal/video/1234567890123456789?foo=x", "TikTok"),
        ("https://vm.tiktok.com/ABC1234/", "TikTok"),
        ("https://www.tiktok.com/t/abc1234/", "TikTok"),
        ("https://soundcloud.com/example/track", "SoundCloud"),
    ],
)
def test_platform(url, platform):
    item = reference(url)
    assert item.online and item.checked and item.platform == platform
    assert "?" not in item.ref
    stop = threading.Event()
    stop.set()
    with pytest.raises(InterruptedError):
        metadata(item.ref, stop, "best")


@pytest.mark.parametrize(
    "url",
    [
        "https://instagram.com.evil/reel/ABCDE12/",
        "https://tiktok.com@evil.com/@channel/video/1234567890123",
        "https://soundcloud.com/a/../b",
        "file:///x",
    ],
)
def test_untrusted(url):
    with pytest.raises(ValueError):
        reference(url)


def test_cdn(monkeypatch):
    with pytest.raises(ValueError):
        validate_url("https://foo.googlevideo.com.bad/videoplayback")
    with pytest.raises(ValueError):
        validate_url("http://foo.googlevideo.com/videoplayback")
    monkeypatch.setattr(
        socket, "getaddrinfo", lambda *a, **kw: [(None, None, None, None, ("127.0.0.1", 443))]
    )
    with pytest.raises(ValueError):
        validate_url("https://foo.googlevideo.com/videoplayback")


def test_rights():
    data = {"id": "abcdefghijk", "protocol": "https"}
    for flag in [
        {"has_drm": True},
        {"is_live": True},
    ]:
        with pytest.raises(ValueError):
            allowed(data | flag, "v:abcdefghijk")
    for music in [
        {"track": "music"},
        {"artist": "artist"},
        {"album": "album"},
        {"categories": ["Music"]},
    ]:
        assert allowed(data | music, "v:abcdefghijk")
    assert allowed(data, "sc:author/name")


def test_estimate_sizes():
    info = {
        "duration": 600,
        "formats": [
            {"vcodec": "avc1.640028", "acodec": "none", "height": 1080, "filesize": 500_000_000},
            {"vcodec": "avc1.4d401f", "acodec": "none", "height": 720, "filesize": 200_000_000},
            {"vcodec": "none", "acodec": "mp4a.40.2", "abr": 128, "filesize": 10_000_000},
        ],
    }
    est = estimate_sizes(info)
    assert est["MP4|Original"] == 510_000_000
    assert est["MP4|720p"] == 210_000_000
    assert est["MP3|192 kbps"] == int(192 * 1000 / 8 * 600)
