"""The paper's numbers are tied to generated files."""
import pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "paper"))
import check_numbers as cn

HEAD = "key\tvalue\tsource_file\tpattern\n"


def setup(tmp_path, rows, tex):
    (tmp_path / "m.md").write_text("| TasteO classes (active) | 113 |\n| compounds | 4699 |\n")
    (tmp_path / "q").mkdir(); [(tmp_path / "q" / f"cq{i}.rq").write_text("") for i in range(3)]
    n = tmp_path / "numbers.tsv"; n.write_text(HEAD + rows)
    t = tmp_path / "a.tex"; t.write_text(tex)
    return n, [t]


def test_a_number_that_drifted_is_named_with_expected_and_found(tmp_path):
    n, t = setup(tmp_path, "classes\t112\tm.md\tTasteO classes \\(active\\) \\| (\\d+)\n", "We define \\num{classes} classes.")
    errors = cn.check(n, t, tmp_path)
    assert errors == ["classes: expected 112, found 113 in m.md"]


def test_a_matching_sheet_passes_and_counts_files(tmp_path):
    n, t = setup(tmp_path, "classes\t113\tm.md\tTasteO classes \\(active\\) \\| (\\d+)\ncqs\t3\tglob:q/cq*.rq\tcount\n",
                 "\\num{classes} classes, \\num{cqs} questions.")
    assert cn.check(n, t, tmp_path) == []


def test_a_number_used_in_the_text_without_a_row_is_an_error(tmp_path):
    n, t = setup(tmp_path, "classes\t113\tm.md\tTasteO classes \\(active\\) \\| (\\d+)\n", "x\n\\num{claims} claims\n% \\num{ignored}")
    assert cn.check(n, t, tmp_path) == ["a.tex:2: \\num{claims} has no row in numbers.tsv"]


def test_a_missing_pattern_or_file_is_an_error(tmp_path):
    n, t = setup(tmp_path, "a\t1\tm.md\tnothing (\\d+)\nb\t1\tgone.md\t(\\d+)\n", "")
    errors = cn.check(n, t, tmp_path)
    assert "a: expected 1, pattern not found in m.md" in errors and "b: source file gone.md does not exist" in errors


def test_macros_group_thousands_and_escape_percent(tmp_path):
    n, _ = setup(tmp_path, "compounds\t4699\tm.md\tcompounds \\| (\\d+)\nshare\t76.6%\tm.md\tx\n", "")
    text = cn.macros(n)
    assert "\\@namedef{htonum@compounds}{4{,}699}" in text and "\\@namedef{htonum@share}{76.6\\%}" in text


def test_the_paper_itself_has_no_mismatch():
    tex = sorted((ROOT / "paper").glob("*.tex")) + sorted((ROOT / "paper" / "sections").glob("*.tex"))
    tex = [f for f in tex if f.name != "numbers.tex"]
    assert tex, "paper sources missing"
    assert cn.check(ROOT / "paper" / "numbers.tsv", tex, ROOT) == []
