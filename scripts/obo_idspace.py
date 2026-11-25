#!/usr/bin/env python3
"""Add the HTO idspace line to hto.obo.

ROBOT writes a term outside the OBO PURL base as `hto:HTO_0000111`. This step
restores the short form `HTO:0000111` and adds the `idspace` header that tells
a reader the ids expand to https://w3id.org/hto/HTO_."""
import pathlib, re, sys

LINE = "idspace: HTO https://w3id.org/hto/HTO_ \"Human Taste Ontology\""


def add(path: pathlib.Path) -> None:
    # The OBO writer shortens a non-OBO IRI to <last path segment>:<local name>.
    lines = re.sub(r"\bhto:HTO_(\d{7})\b", r"HTO:\1", path.read_text()).split("\n")
    path.write_text("\n".join(lines))
    if any(l.startswith("idspace: HTO ") for l in lines):
        return
    at = max((i for i, l in enumerate(lines) if l.startswith("idspace: ")), default=0)
    lines.insert(at + 1, LINE)
    path.write_text("\n".join(lines))


if __name__ == "__main__":
    add(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "hto.obo"))
