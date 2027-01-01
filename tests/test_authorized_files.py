"""No network: exercise the explicitly authorized direct-file importer."""

from email.message import Message
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch
import wave

import pytest

from car_music_manager.authorized_files import direct_audio_name, download_authorized_file


def _wav() -> bytes:
    output = BytesIO()
    with wave.open(output, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(8000)
        stream.writeframes(b"\x00\x00" * 800)
    return output.getvalue()


class Response(BytesIO):
    def __init__(self, data: bytes, content_type: str = "audio/wav", length: int | None = None,
                 url: str = "https://example.test/authorized.wav") -> None:
        super().__init__(data)
        self.headers = Message()
        self.headers["Content-Type"] = content_type
        self.headers["Content-Length"] = str(len(data) if length is None else length)
        self.url = url

    def geturl(self):
        return self.url


def _mock_open(response):
    opener = Mock()
    opener.open.return_value = response
    return patch("car_music_manager.authorized_files.build_opener", return_value=opener)


def test_direct_url_requires_https_audio_file() -> None:
    assert direct_audio_name("https://example.test/授權音檔.mp3?token=example").name == "授權音檔.mp3"
    for url in (
        "http://example.test/a.mp3", "https://example.test/watch", "file:///x.wav",
        "https://example.test/list.m3u8", "https://youtube.com/a.mp3",
        "https://youtu.be/a.mp3", "https://rr.googlevideo.com/a.mp3",
        "https://user:pass@example.test/a.mp3",
    ):
        with pytest.raises(ValueError):
            direct_audio_name(url)


def test_import_denies_before_network_without_authorization(tmp_path: Path) -> None:
    with patch("car_music_manager.authorized_files.build_opener") as network:
        with pytest.raises(PermissionError):
            download_authorized_file("https://example.test/authorized.wav", tmp_path,
                                     authorized=False, validate_audio=Mock())
        network.assert_not_called()


def test_import_verified_file_and_preserves_existing_original(tmp_path: Path) -> None:
    (tmp_path / "authorized.wav").write_bytes(b"existing")
    audio = _wav()
    validate = Mock()
    callbacks = []
    with _mock_open(Response(audio)):
        output = download_authorized_file("https://example.test/authorized.wav", tmp_path,
                                          authorized=True, validate_audio=validate,
                                          progress=lambda done, total: callbacks.append((done, total)))
    assert output.name == "authorized (2).wav"
    assert output.read_bytes() == audio
    assert (tmp_path / "authorized.wav").read_bytes() == b"existing"
    validate.assert_called_once()
    assert callbacks[-1] == (len(audio), len(audio))
    assert set(tmp_path.iterdir()) == {tmp_path / "authorized.wav", output}


@pytest.mark.parametrize("data, content_type, length, redirected_url", [
    (b"<html>not audio</html>", "text/html", None, "https://example.test/authorized.wav"),
    (b"#EXTM3U\nhttps://example.test/stream", "audio/wav", None, "https://example.test/authorized.wav"),
    (_wav(), "audio/wav", 999999, "https://example.test/authorized.wav"),
    (_wav(), "audio/wav", None, "https://youtube.com/authorized.wav"),
])
def test_import_rejects_bad_responses_without_publishing(tmp_path, data, content_type, length, redirected_url):
    with _mock_open(Response(data, content_type, length, redirected_url)):
        with pytest.raises(ValueError):
            download_authorized_file("https://example.test/authorized.wav", tmp_path,
                                     authorized=True, validate_audio=Mock())
    assert not list(tmp_path.iterdir())


def test_failed_validation_does_not_publish(tmp_path: Path) -> None:
    with _mock_open(Response(_wav())):
        with pytest.raises(ValueError, match="invalid"):
            download_authorized_file("https://example.test/authorized.wav", tmp_path,
                                     authorized=True, validate_audio=Mock(side_effect=ValueError("invalid")))
    assert not list(tmp_path.iterdir())
