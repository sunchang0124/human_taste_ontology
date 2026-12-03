#!/usr/bin/env python3
"""Add the TasteO idspace line to tasteo.obo.

ROBOT writes a term outside the OBO PURL base as `tasteo:TASTEO_0000111`
(the last path segment of the namespace, then the local name). This step
restores the short form `TASTEO:0000111` and adds the `idspace` header that tells
a reader the ids expand to https://w3id.org/tasteo/TASTEO_."""
import pathlib, re, sys

NAMESPACE = "https://w3id.org/tasteo/"
SEGMENT = NAMESPACE.rstrip("/").rsplit("/", 1)[1]
LINE = f"idspace: TASTEO {NAMESPACE}TASTEO_ \"Human Taste Ontology\""
DESCRIPTOR_REMARK = "remark: Taste descriptors are released as quality terms here. OWL retains their named-individual declarations."


def add(path: pathlib.Path) -> None:
    # The OBO writer shortens a non-OBO IRI to <last path segment>:<local name>.
    lines = re.sub(rf"\b{SEGMENT}:TASTEO_(\d{{7}})\b", r"TASTEO:\1", path.read_text()).split("\n")
    if not any(l.startswith("idspace: TASTEO ") for l in lines):
        at = max((i for i, l in enumerate(lines) if l.startswith("idspace: ")), default=0)
        lines.insert(at + 1, LINE)
    if DESCRIPTOR_REMARK not in lines:
        at = lines.index("") if "" in lines else len(lines)
        lines.insert(at, DESCRIPTOR_REMARK)
    path.write_text("\n".join(lines))


if __name__ == "__main__":
    add(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "tasteo.obo"))
