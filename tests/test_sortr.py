import pytest

from sortr import config, matcher
from sortr.cli import main


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Every test gets its own config folder and School folder."""
    monkeypatch.setenv("SORTR_HOME", str(tmp_path / "cfg"))
    monkeypatch.setattr(config, "DEFAULT_ROOT", tmp_path / "School")
    return tmp_path


# ---------- keyword validation ----------

@pytest.mark.parametrize("raw, expected", [
    ("DSC190", "DSC190"),
    ("dsc190", "DSC190"),
    ("Dsc 190", "DSC190"),
    ("dsc-190", "DSC190"),
    ("cse_151a", "CSE151A"),
    ("MATH20C", "MATH20C"),
])
def test_canonical_valid(raw, expected):
    assert config.canonical(raw) == expected


@pytest.mark.parametrize("raw", ["190DSC", "DSC", "190", "DSC190AB", "D-S-C-190", "DSC  190"])
def test_canonical_invalid(raw):
    with pytest.raises(ValueError):
        config.canonical(raw)


# ---------- matching rules (the spec tables) ----------

@pytest.mark.parametrize("name, should_match", [
    ("DSC190", True),
    ("dsc190", True),
    ("DSC 190", True),
    ("DSC-190", True),
    ("DSC_190", True),
    ("DSC190_hw3.pdf", True),
    ("notes-dsc 190.txt", True),
    ("D-S-C-190", False),
    ("DSC 1 90", False),
    ("DSC  190", False),
    ("DSC1900_data.csv", False),
    ("ADSC190.pdf", False),
    ("DSC190A.pdf", False),
    ("DSC190hw3.pdf", False),
    ("190DSC.pdf", False),
])
def test_match_dsc190(name, should_match):
    assert (matcher.match_keywords(name, ["DSC190"]) == ["DSC190"]) == should_match


def test_shorter_keyword_does_not_grab_suffix_course():
    assert matcher.match_keywords("CSE151A_hw.pdf", ["CSE151"]) == []


def test_conflict_returns_both():
    hits = matcher.match_keywords("DSC190_CSE151A_notes.pdf", ["DSC190", "CSE151A"])
    assert sorted(hits) == ["CSE151A", "DSC190"]


# ---------- add / remove ----------

def test_add_remove_case_insensitive():
    main(["add", "cse151a"])
    assert list(config.load()["keywords"]) == ["CSE151A"]
    main(["add", "CSE 151A"])          # duplicate, ignored
    assert len(config.load()["keywords"]) == 1
    main(["remove", "Cse-151a"])
    assert config.load()["keywords"] == {}


def test_new_quarter_swap():
    main(["add", "CSE151A"])
    main(["remove", "CSE151A"])
    main(["add", "CSE152A"])
    assert list(config.load()["keywords"]) == ["CSE152A"]


# ---------- run / dry-run / undo ----------

def make_inbox(tmp_path, names):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    for n in names:
        (inbox / n).write_text(n)
    return inbox


def test_run_moves_skips_and_flags(isolated):
    inbox = make_inbox(isolated, [
        "DSC190_a.pdf", "cse 151a b.txt", "DSC190_CSE151A.pdf", "other.jpg", ".hidden",
    ])
    main(["add", "DSC190", "CSE151A"])
    main(["run", str(inbox)])

    school = isolated / "School"
    assert (school / "DSC190" / "DSC190_a.pdf").exists()
    assert (school / "CSE151A" / "cse 151a b.txt").exists()
    assert (inbox / "DSC190_CSE151A.pdf").exists()   # conflict: stays
    assert (inbox / "other.jpg").exists()            # no match: stays
    assert (inbox / ".hidden").exists()              # hidden: stays


def test_conflict_message(isolated, capsys):
    inbox = make_inbox(isolated, ["DSC190_CSE151A.pdf"])
    main(["add", "DSC190", "CSE151A"])
    main(["run", str(inbox)])
    assert "two conflicting keys in one file name" in capsys.readouterr().out


def test_dry_run_moves_nothing(isolated):
    inbox = make_inbox(isolated, ["DSC190_a.pdf"])
    main(["add", "DSC190"])
    main(["run", str(inbox), "--dry-run"])
    assert (inbox / "DSC190_a.pdf").exists()
    assert not (isolated / "School").exists()


def test_undo_restores(isolated):
    inbox = make_inbox(isolated, ["DSC190_a.pdf", "cse 151a b.txt"])
    main(["add", "DSC190", "CSE151A"])
    main(["run", str(inbox)])
    main(["undo"])
    assert (inbox / "DSC190_a.pdf").exists()
    assert (inbox / "cse 151a b.txt").exists()


def test_never_overwrites(isolated):
    inbox = make_inbox(isolated, ["DSC190_a.pdf"])
    main(["add", "DSC190"])
    dest = isolated / "School" / "DSC190"
    dest.mkdir(parents=True)
    (dest / "DSC190_a.pdf").write_text("old")
    main(["run", str(inbox)])
    assert (dest / "DSC190_a.pdf").read_text() == "old"
    assert (dest / "DSC190_a (1).pdf").read_text() == "DSC190_a.pdf"
