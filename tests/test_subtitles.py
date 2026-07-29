from pathlib import Path

from youtube_chinese.subtitles import parse_vtt


def test_parse_vtt_normalizes_text_and_preserves_overlapping_cues():
    segments = parse_vtt(Path(__file__).parent / "fixtures" / "sample.en.vtt")

    assert [(item.id, item.start, item.end, item.text) for item in segments] == [
        ("seg-0001", 0.0, 1.5, "Hello"),
        ("seg-0002", 1.4, 3.0, "world & everyone"),
        ("seg-0003", 4.0, 5.25, "Final line"),
    ]
