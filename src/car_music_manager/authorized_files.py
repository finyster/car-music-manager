"""Import a creator-provided, explicitly authorized direct audio file.

This module does not extract audio from video pages, streaming manifests, or YouTube.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Callable
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .constants import SUPPORTED_EXTENSIONS
from .files import ensure_writable_directory, unique_output_path

_MAX_BYTES = 1024 * 1024 * 1024  # 1 GiB per file
_BLOCKED_HOSTS = ("youtube.com", "youtu.be", "youtube-nocookie.com", "googlevideo.com")


def direct_audio_name(url: str) -> Path:
    """Validate an HTTPS link to a downloadable audio file, not a video webpage."""
    try:
        parsed = urlsplit(url.strip())
        host = (parsed.hostname or "").lower().rstrip(".")
    except ValueError as error:
        raise ValueError("無效的音檔網址。") from error
    if parsed.scheme != "https" or not host or parsed.username or parsed.password:
        raise ValueError("請使用不包含帳號密碼的 HTTPS 音檔直連。")
    if any(host == blocked or host.endswith("." + blocked) for blocked in _BLOCKED_HOSTS):
        raise ValueError("YouTube 與影音串流網址僅支援資訊查詢。請提供創作者授權的音檔直連。")
    name = Path(unquote(parsed.path.rsplit("/", 1)[-1]).replace("\\", "/")).name
    if not name or Path(name).suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("請貼上直接指向 MP3、M4A、AAC、FLAC、WAV 或 OGG 音檔的網址。")
    return Path(name)


class _AudioRedirectHandler(HTTPRedirectHandler):
    """Validate each redirect before following it."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        direct_audio_name(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _check_audio_header(path: Path) -> None:
    """Reject HTML, playlists and other non-audio payloads before invoking FFmpeg."""
    with path.open("rb") as stream:
        prefix = stream.read(16)
    known = (
        prefix.startswith((b"ID3", b"fLaC", b"OggS", b"ADIF"))
        or (len(prefix) >= 2 and prefix[0] == 0xFF and prefix[1] & 0xE0 == 0xE0)
        or (prefix.startswith((b"RIFF", b"RF64")) and prefix[8:12] == b"WAVE")
        or (prefix[4:8] == b"ftyp")
    )
    if not known:
        raise ValueError("下載內容不是受支援的音檔；不接受網頁或串流播放清單。")


def download_authorized_file(
    url: str,
    directory: Path,
    *,
    authorized: bool,
    validate_audio: Callable[[Path], None],
    progress: Callable[[int, int | None], None] = lambda *_: None,
) -> Path:
    """Download, validate and publish one authorized direct file without overwriting."""
    if not authorized:
        raise PermissionError("請先確認你擁有音檔下載及轉換的授權。")
    name = direct_audio_name(url)
    directory = ensure_writable_directory(directory)
    opener = build_opener(_AudioRedirectHandler())
    request = Request(url.strip(), headers={"User-Agent": "CarMusicManager/1.1"})
    with tempfile.TemporaryDirectory(prefix=".car-music-import-", dir=directory) as temp:
        staging = Path(temp) / ("audio" + name.suffix.lower())
        with opener.open(request, timeout=30) as response:
            direct_audio_name(response.geturl())
            content_type = response.headers.get_content_type().lower()
            if not content_type.startswith("audio/") and content_type not in {"application/octet-stream", "application/ogg"}:
                raise ValueError("網址回傳的不是音檔；請使用官方音檔下載直連。")
            raw_length = response.headers.get("Content-Length")
            try:
                expected = int(raw_length) if raw_length is not None else None
            except ValueError as error:
                raise ValueError("音檔大小資訊無效。") from error
            if expected is not None and not 0 <= expected <= _MAX_BYTES:
                raise ValueError("單一音檔不得超過 1 GiB。")
            length = 0
            with staging.open("wb") as output:
                while chunk := response.read(256 * 1024):
                    length += len(chunk)
                    if length > _MAX_BYTES:
                        raise ValueError("單一音檔不得超過 1 GiB。")
                    output.write(chunk)
                    progress(length, expected)
            if not length or (expected is not None and length != expected):
                raise ValueError("音檔下載不完整。")
        _check_audio_header(staging)
        validate_audio(staging)
        # Publish exclusively so existing originals cannot be overwritten.
        while True:
            target = unique_output_path(directory, name.stem, name.suffix.lower())
            try:
                destination = target.open("xb")
            except FileExistsError:
                continue
            break
        try:
            with destination, staging.open("rb") as source:
                shutil.copyfileobj(source, destination)
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        return target
