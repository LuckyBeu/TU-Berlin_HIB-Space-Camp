from game.stations import create_stations, generate_button_sequence

BUTTONS = ["button1", "button2", "button3", "button4"]


def test_sequence_length_and_buttons():
    seq = generate_button_sequence(BUTTONS, length=10)
    assert len(seq) == 10
    assert set(seq) <= set(BUTTONS)


def test_sequence_never_exceeds_max_repeat():
    for _ in range(500):
        seq = generate_button_sequence(BUTTONS, length=10, max_repeat=2)
        for i in range(2, len(seq)):
            assert not (seq[i] == seq[i - 1] == seq[i - 2])


def test_finger_yoga_never_repeats_a_finger():
    for _ in range(500):
        seq = create_stations(BUTTONS)[0].sequence
        assert all(a != b for a, b in zip(seq, seq[1:]))


def test_create_stations_order_and_modes():
    stations = create_stations(BUTTONS)
    assert [s.mode for s in stations] == ["finger_yoga", "kabelsalat", "docking"]
    assert [s.audio_track for s in stations] == ["exercise_1", "exercise_2", "exercise_3"]
    assert [s.win_track for s in stations] == ["exercise_1_win", "exercise_2_win", None]
    assert len(stations[0].sequence) == 10
    assert stations[2].duration == 60


def test_win_tracks_are_configured():
    from config.settings import AUDIO_TRACKS
    for s in create_stations(BUTTONS):
        for track in (s.audio_track, s.win_track):
            assert track is None or track in AUDIO_TRACKS, track
