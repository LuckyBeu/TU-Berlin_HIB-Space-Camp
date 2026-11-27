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


def test_mp3_uses_mpg123(tmp_path):
    path = tmp_path / "welcome.MP3"
    path.write_bytes(b"ID3")
    player = AudioPlayer({"intro": str(path)})
    with mock.patch("audio.audio_player.subprocess.run") as run:
        player.play("intro")
    run.assert_called_once_with(["mpg123", "-q", "-o", "alsa", str(path)])


def test_unsupported_format_raises(tmp_path):
    path = tmp_path / "intro.ogg"
    path.write_bytes(b"OggS")
    with pytest.raises(ValueError):
        AudioPlayer({"intro": str(path)}).play("intro")


def test_configured_tracks_exist_and_are_supported():
    """Every track in settings must exist and have a supported format."""
    import os
    from audio.audio_player import PLAYERS
    from config.settings import AUDIO_TRACKS
    for name, path in AUDIO_TRACKS.items():
        assert os.path.splitext(path)[1].lower() in PLAYERS, name
        assert os.path.exists(path), "{} -> {}".format(name, path)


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


def test_set_volume_db_calls_amixer():
    done = mock.Mock(returncode=0, stderr="")
    with mock.patch("audio.audio_player.subprocess.run", return_value=done) as run:
        assert AudioPlayer.set_volume_db(-3, "Headphones", "PCM") is True
    run.assert_called_once()
    assert run.call_args[0][0] == [
        "amixer", "-q", "-c", "Headphones", "sset", "PCM", "--", "-3.00dB"]


def test_set_volume_db_failure_does_not_crash():
    failed = mock.Mock(returncode=1, stderr="Invalid card")
    with mock.patch("audio.audio_player.subprocess.run", return_value=failed):
        assert AudioPlayer.set_volume_db(-3, "Nope", "PCM") is False
    with mock.patch("audio.audio_player.subprocess.run", side_effect=FileNotFoundError):
        assert AudioPlayer.set_volume_db(-3, "Headphones", "PCM") is False
