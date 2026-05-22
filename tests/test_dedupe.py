from recruit.core.db.repository import make_dedupe_hash, normalize_text


def test_normalize_text():
    assert normalize_text("  Hello   World  ") == "hello world"


def test_dedupe_hash_stable():
    h1 = make_dedupe_hash("Acme Corp", "Engineer", "Delhi")
    h2 = make_dedupe_hash("acme corp", "engineer", "delhi")
    assert h1 == h2


def test_dedupe_hash_different_jobs():
    h1 = make_dedupe_hash("Acme", "Engineer", "Delhi")
    h2 = make_dedupe_hash("Beta", "Engineer", "Delhi")
    assert h1 != h2
