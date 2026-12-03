"""Release identity: citation, Zenodo metadata, w3id redirect rules, sustainability."""
import json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPO = "sunchang0124/human_taste_ontology"
HTACCESS = ROOT / "docs" / "release" / "w3id" / ".htaccess"


def test_citation_cff_is_valid_and_names_version_and_licences():
    text = (ROOT / "CITATION.cff").read_text()
    for needle in ("cff-version: 1.2.0", 'version: "2.0.0"', 'date-released: "2026-12-01"',
                   "CC-BY-4.0", "MIT ", "CC-BY-SA-4.0", "orcid: \"https://orcid.org/0000-0001-8325-8848\"",
                   f"repository-code: \"https://github.com/{REPO}\"", "url: \"https://w3id.org/tasteo/\""):
        assert needle in text, needle
    assert not re.search(r"^\t", text, re.M), "tabs are not valid YAML indentation"
    assert text.startswith("# ") or text.startswith("cff-version")


def test_zenodo_json_lists_every_released_file_licence():
    z = json.loads((ROOT / ".zenodo.json").read_text())
    assert z["version"] == "2.0.0" and z["publication_date"] == "2026-12-01"
    assert z["license"] == "cc-by-4.0" and z["upload_type"] == "dataset"
    assert z["creators"][0]["orcid"] == "0000-0001-8325-8848"
    notes = z["notes"]
    for f in sorted((ROOT / "kg").glob("*.ttl")):
        assert f"kg/{f.name}" in notes, f.name
    for needle in ("tasteo.owl", "CC BY 4.0", "CC BY-SA 4.0", "ODbL", "MIT"):
        assert needle in notes, needle
    assert {"identifier": "10.5281/zenodo.15051366", "relation": "isDerivedFrom"}.items() <= z["related_identifiers"][0].items()


def _rules():
    rules = []
    for line in HTACCESS.read_text().splitlines():
        m = re.match(r"\s*RewriteRule\s+(\S+)\s+(\S+)", line)
        if m:
            rules.append((m.group(1), m.group(2)))
    return rules


def _local_path(target: str):
    target = target.split("#")[0]
    target = re.sub(r"\$\d", "", target)
    m = re.match(rf"https://raw\.githubusercontent\.com/{REPO}/[^/]+/(.*)$", target)
    if m:
        return ROOT / m.group(1)
    m = re.match(r"https://sunchang0124\.github\.io/human_taste_ontology/(.*)$", target)
    if m:
        return ROOT / "docs" / (m.group(1) or "index.html")
    m = re.match(rf"https://github\.com/{REPO}/(?:blob|tree)/[^/]+/(.*)$", target)
    if m:
        return ROOT / m.group(1)
    return None


def test_every_htaccess_target_exists():
    rules = _rules()
    assert len(rules) >= 8
    for pattern, target in rules:
        path = _local_path(target)
        assert path is not None, f"unrecognised redirect target {target}"
        assert path.exists(), f"{pattern} -> {target}: {path.relative_to(ROOT)} is not in the repository"
    targets = " ".join(t for _, t in rules)
    for f in ("tasteo.owl", "tasteo.obo", "tasteo.json", "kg/perception.ttl", "kg/tastant-chemtastes.ttl",
              "kg/tastant-receptors.ttl", "kg/void.ttl", "widoco/index-en.html"):
        assert f in targets, f


def test_htaccess_sends_browsers_to_documentation_and_rdf_clients_to_files():
    text = HTACCESS.read_text()
    term = [l for l in text.splitlines() if "TASTEO_" in l and l.strip().startswith("RewriteRule")]
    assert len(term) == 2
    assert "widoco/index-en.html#$1 " in term[0] and "NE" in term[0]
    assert term[1].split()[2].endswith("tasteo.owl")
    before_first = text[:text.index(term[0])].rstrip().splitlines()[-1]
    assert "HTTP_ACCEPT" in before_first and "text/html" in before_first
    assert "^2\\.0\\.0$" in text and "v2.0.0" in text


def test_sustainability_names_maintainer_cadence_and_issue_policy():
    text = (ROOT / "SUSTAINABILITY.md").read_text()
    for needle in ("Maintainer", "Chang Sun", "Maastricht University", "Release cadence",
                   "Issue policy", "obsolete", "never deleted", "Zenodo", "w3id.org"):
        assert needle in text, needle


def test_instance_iris_of_each_graph_redirect_to_the_file_that_holds_them():
    """Review finding I5: only data/study/ reached a graph file."""
    import re as _re
    rules = [(_re.compile(p.replace("\\d", "[0-9]")), t) for p, t in _rules()]
    def target(path):
        for pattern, t in rules:
            if pattern.search(path):
                return t
    samples = {}
    for f in sorted((ROOT / "kg").glob("*.ttl")):
        if f.name == "void.ttl":
            continue
        kinds = set(_re.findall(r"<https://w3id\.org/tasteo/(data/[a-z]+/[a-z0-9]+[^>\s]*)>", f.read_text()))
        seen = {}
        for k in sorted(kinds):
            seen.setdefault("/".join(k.split("/")[:2]) + "/" + _re.match(r"[a-z]+", k.split("/")[2]).group(0), k)
        samples[f.name] = list(seen.values())
    assert sum(len(v) for v in samples.values()) >= 8
    shared = set(samples["tastant-chemtastes.ttl"]) & set(samples["tastant-receptors.ttl"])
    for name, paths in samples.items():
        for path in paths:
            if path in shared:
                continue
            assert target(path).endswith("kg/" + name), (path, target(path))
    assert target("shapes/TasteClaimShape").endswith("shapes/claims.shacl.ttl")


def test_citation_cff_states_one_licence_for_the_work():
    """Review finding I4: a CFF licence list means 'any of these'."""
    text = (ROOT / "CITATION.cff").read_text()
    assert "\nlicense: CC-BY-4.0\n" in text and "\nlicense:\n" not in text
