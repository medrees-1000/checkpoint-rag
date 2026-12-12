from pathlib import Path

from src import transcribe


def test_reviewed_transcript_is_not_overwritten(tmp_path, monkeypatch):
    monkeypatch.setattr(transcribe, "transcribe_page", lambda pdf: "new text")
    transcribe.save_transcripts(Path("corpus"), tmp_path)
    reviewed = tmp_path / "runbooks/customer-ops/vip-escalation.md"
    reviewed.write_text("reviewed")

    transcribe.save_transcripts(Path("corpus"), tmp_path)

    assert reviewed.read_text() == "reviewed"
    assert len(list(tmp_path.rglob("*.md"))) == 5
