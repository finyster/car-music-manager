"""GUI-independent tests for desktop processing orchestration."""

from pathlib import Path
from unittest.mock import patch

from car_music_manager.gui import process_local
from car_music_manager.models import ItemResult


def test_gui_reports_progress_and_preserves_inputs(tmp_path: Path) -> None:
    source = tmp_path / "song.wav"
    source.write_bytes(b"original")
    output = tmp_path / "out"
    events = []
    with patch("car_music_manager.gui.find_tools", return_value=("ffmpeg", "ffprobe")), patch(
        "car_music_manager.gui.process_paths",
        return_value=[ItemResult(source, "completed", output / "song.mp3")],
    ):
        result = process_local([source], output, lambda kind, value: events.append((kind, value)))
    assert result[0].status == "completed"
    assert source.read_bytes() == b"original"
    assert ("progress", (1, 1)) in events


def test_gui_avoids_same_input_output_path(tmp_path: Path) -> None:
    source = tmp_path / "song.mp3"
    source.write_bytes(b"original")
    with patch("car_music_manager.gui.find_tools", return_value=("ffmpeg", "ffprobe")), patch(
        "car_music_manager.gui.process_paths"
    ) as process:
        result = process_local([source], tmp_path, lambda *_: None)
    assert result[0].status == "skipped"
    assert source.read_bytes() == b"original"
    process.assert_not_called()


def test_gui_verifies_without_encoding(tmp_path: Path) -> None:
    source = tmp_path / "song.mp3"
    with patch("car_music_manager.gui.find_tools", return_value=("ffmpeg", "ffprobe")), patch(
        "car_music_manager.gui.verify_decodable"
    ) as verify:
        result = process_local([source], tmp_path, lambda *_: None, verify_only=True)
    verify.assert_called_once_with(source, "ffmpeg")
    assert result[0].status == "verified"


def test_desktop_settings_preserve_paths(tmp_path: Path) -> None:
    from car_music_manager.gui import read_settings, write_settings

    with patch.dict("os.environ", {"LOCALAPPDATA": str(tmp_path)}):
        values = {"output": "D:/Music 轉換", "download_folder": "D:/音檔"}
        write_settings(values)
        assert read_settings() == values
        # A new instance can read the same settings without the previous working directory.
        assert (tmp_path / "CarMusicManager" / "settings.json").is_file()
