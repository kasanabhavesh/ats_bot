from pathlib import Path

from recruit.core.profile.import_resume import import_profile

RESUME_PATH = Path(__file__).resolve().parents[2].parent / "resume" / "data" / "resume.ts"
# fallback: portfolio sibling
ALT_RESUME = Path.home() / "portfolio" / "resume" / "data" / "resume.ts"


def test_import_resume_ts(tmp_path):
    src = RESUME_PATH if RESUME_PATH.exists() else ALT_RESUME
    if not src.exists():
        return  # skip if resume repo not present
    out = tmp_path / "master.json"
    master = import_profile(src, out)
    assert master["basics"]["name"] == "Bhavesh Kasana"
    assert len(master["experience"]) >= 1
    assert out.exists()
