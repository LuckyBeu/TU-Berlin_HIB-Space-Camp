from unittest import mock

import pytest

from audio.audio_player import AudioPlayer


@pytest.fixture
def track(tmp_path):
    path = tmp_path / "intro.wav"
    path.write_bytes(b"RIFF")
    return str(path)


def test_play_calls_aplay(track):
    player = AudioPlayer({"intro": track})
    with mock.patch("audio.audio_player.subprocess.run") as run:
        player.play("intro")
    run.assert_called_once_with(["aplay", "-q", track])


def test_unknown_track_raises():
    with pytest.raises(ValueError):
        AudioPlayer({}).play("nope")


def test_missing_file_raises(tmp_path):
    player = AudioPlayer({"intro": str(tmp_path / "missing.wav")})
    with pytest.raises(FileNotFoundError):
        player.play("intro")


def test_loop_start_and_stop(track):
    player = AudioPlayer({"bg": track})
    proc = mock.Mock()
    proc.poll.return_value = None
    with mock.patch("audio.audio_player.subprocess.Popen", return_value=proc) as popen:
        player.start_loop("bg")
        player.stop_loop()
    popen.assert_called_with(["aplay", "-q", track])
    assert player._loop_thread is None
