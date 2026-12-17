"""Assemble existing Artifact Tool slides in reading order, preserving native media.

Run with --test for a read-only smoke test against the prior verified files.
Default output is full.pptx (33 slides) and section.pptx (printed 4 through 33).
The 29-slide input uses the team's original physical slide indices.
"""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
from posixpath import basename, dirname, join, normpath, relpath
from zipfile import ZipFile, ZIP_DEFLATED
import argparse
import re
from lxml import etree as ET

BASE = Path(__file__).resolve().parent
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
SLIDE = R + "/slide"
RID = "{" + R + "}id"
CT = "[Content_Types].xml"
PRES = "ppt/presentation.xml"
PRESRELS = "ppt/_rels/presentation.xml.rels"
ORDER = [1, 2, 3, "literature", 4, 5, "terms", 6, "states", 7, 8, "master", *range(9, 30)]
assert len(ORDER) == 33

def only(directory):
    match, = sorted(p for p in (BASE.parent / directory).glob("*.pptx") if not p.name.startswith("~$"))
    return match

def xml(node):
    return ET.tostring(node, encoding="UTF-8", xml_declaration=True, standalone=True)

def unpack(path):
    with ZipFile(path) as package:
        return {p: package.read(p) for p in package.namelist()}

def part(i, notes=False):
    return f"ppt/notesSlides/notesSlide{i}.xml" if notes else f"ppt/slides/slide{i}.xml"

def relationships(path):
    return join(dirname(path), "_rels", basename(path) + ".rels")

def absolute(path, target):
    return normpath(join(dirname(path), target)).lstrip("/")

def get_number(slide):
    """Identify the right footer by coordinates, never by matching body numbers."""
    found = []
    for box in slide.findall(".//{*}spTree/{*}sp"):
        xy = box.find("{*}spPr/{*}xfrm/{*}off")
        if xy is None or int(xy.get("x")) < 1150 * 9525 or int(xy.get("y")) < 640 * 9525:
            continue
        texts = box.findall(".//{*}t")
        if len(texts) == 1 and re.fullmatch(r"\s*\d+[A-Za-z]?\s*", texts[0].text or ""):
            found.append(box)
    assert len(found) <= 1
    return found[0] if found else None

def number_slide(slide, old, printed, prototype):
    box = get_number(slide)
    if box is None:
        box = deepcopy(prototype)
        identity = box.find(".//{*}cNvPr")
        identity.set("name", "Slide number")
        identity.set("id", str(1 + max(int(n.get("id")) for n in slide.findall(".//{*}cNvPr"))))
        slide.find(".//{*}spTree").append(box)
    box.find(".//{*}t").text = str(printed)
    # These pages have light backgrounds instead of the dark-purple footer.
    if old in (1, 5, 21, 23, 26):
        for color in box.findall(".//{*}solidFill/{*}srgbClr"):
            color.set("val", "501487")

def assemble(packages, first=1):
    base = packages["base"]
    files = {p: b for p, b in base.items() if not p.startswith(("ppt/slides/", "ppt/notesSlides/"))}
    pres = ET.fromstring(base[PRES])
    ids = pres.find("{*}sldIdLst")
    relations = ET.fromstring(base[PRESRELS])
    prior = {r.get("Id"): r for r in relations if r.get("Type") == SLIDE}
    # Verify original physical numbering so notes and media stay paired.
    assert [absolute(PRES, prior[t.get(RID)].get("Target")) for t in ids] == [part(i) for i in range(1,30)]
    for node in list(ids):
        ids.remove(node)
    for edge in prior.values():
        relations.remove(edge)
    types = ET.fromstring(base[CT])
    overrides = {}
    for rule in list(types):
        if rule.get("PartName", "").startswith(("/ppt/slides/", "/ppt/notesSlides/")):
            overrides[rule.get("PartName")[1:]] = rule
            types.remove(rule)
    prototype = get_number(ET.fromstring(base[part(2)]))
    assert prototype is not None
    media = {data: path for path, data in files.items() if path.startswith("ppt/media/")}
    for idx, old in enumerate(ORDER[first - 1:], 1):
        printed = idx + first - 1
        src, origin = (base, old) if isinstance(old, int) else (packages[old], 1)
        slide_rel = "rIdClassSlide" + str(idx)
        ET.SubElement(ids, ids.tag.replace("sldIdLst","sldId"), id=str(255 + idx), attrib={RID: slide_rel})
        ET.SubElement(relations, relations.tag.replace("Relationships", "Relationship"),
                      Id=slide_rel, Type=SLIDE, Target=relpath(part(idx), "ppt"))
        for notes in (False, True):
            old_part, new_part = part(origin, notes), part(idx, notes)
            rule = deepcopy(overrides[part(1, notes)])
            rule.set("PartName", "/" + new_part)
            types.append(rule)
            if notes:
                files[new_part] = src[old_part]
            else:
                slide = ET.fromstring(src[old_part])
                number_slide(slide, old, printed, prototype)
                files[new_part] = xml(slide)
            edges = ET.fromstring(src[relationships(old_part)])
            if notes and not any(r.get("Type") == SLIDE for r in edges):
                ET.SubElement(edges, edges.tag.replace("Relationships","Relationship"),
                              Id="rIdOwningSlide", Type=SLIDE, Target="../slides/slide1.xml")
            for edge in edges:
                if edge.get("TargetMode") == "External":
                    continue
                target = absolute(old_part, edge.get("Target"))
                kind = edge.get("Type").rsplit("/",1)[-1]
                if kind == "notesSlide":
                    target = part(idx, True)
                elif kind == "slide":
                    assert notes, "Check cross-slide link on " + str(old)
                    target = part(idx)
                elif src is not base and kind == "image":
                    data = src[target]
                    if data not in media:
                        path = f"ppt/media/{old}-{basename(target)}"
                        assert path not in files
                        files[path] = data
                        media[data] = path
                    target = media[data]
                elif src is not base:
                    assert kind in ("notesMaster", "slideLayout"), (old, kind, target)
                edge.set("Target", relpath(target, dirname(new_part)))
            files[relationships(new_part)] = xml(edges)
    files[CT], files[PRES], files[PRESRELS] = xml(types), xml(pres), xml(relations)
    validate(files, packages, first)
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as writer:
        for k, data in files.items():
            writer.writestr(k, data)
    return output.getvalue()

def validate(files, packages, first):
    """Check every internal relationship, video target, slide position and notes body."""
    count = len(ORDER) + 1 - first
    assert len(ET.fromstring(files[PRES]).find("{*}sldIdLst")) == count
    assert sum(bool(re.fullmatch("ppt/slides/slide[0-9]+[.]xml", n)) for n in files) == count
    for path, data in files.items():
        if not path.endswith(".rels"):
            continue
        parent = dirname(dirname(path))
        seen = set()
        for edge in ET.fromstring(data):
            assert edge.get("Id") not in seen, (path, edge.get("Id"))
            seen.add(edge.get("Id"))
            if edge.get("TargetMode") == "External":
                continue
            target = normpath(join(parent,edge.get("Target"))).lstrip("/")
            assert target in files, (path, target)
    for idx, old in enumerate(ORDER[first - 1:], 1):
        src, origin = (packages["base"], old) if isinstance(old,int) else (packages[old],1)
        slide = ET.fromstring(files[part(idx)])
        assert get_number(slide).find(".//{*}t").text == str(idx + first - 1)
        assert files[part(idx,True)] == src[part(origin, True)]
        r = ET.fromstring(files[relationships(part(idx))])
        targets = {e.get("Id"): e for e in r}
        for node in slide.iter():
            for name, rid in node.attrib.items():
                if name.startswith("{" + R + "}") and rid:
                    assert rid in targets, (idx, rid)
        for e in ET.fromstring(src[relationships(part(origin))]):
            copied = targets[e.get("Id")]
            if e.get("TargetMode") == "External":
                assert copied.get("Target") == e.get("Target")
            elif e.get("Type").endswith(("/image", "/chart")):
                assert src[absolute(part(origin), e.get("Target"))] == files[absolute(part(idx),copied.get("Target"))]

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--test", action="store_true", help="validate sample assemblies in memory only")
    cli.add_argument("--start", type=int, default=4, choices=range(1,34), metavar="N", help="first printed slide in section.pptx")
    args = cli.parse_args()
    lit = unpack(only("litready"))
    sources = dict(base=unpack(only("ready") if args.test else BASE / "candidate.pptx"),
                   literature=lit, master=unpack(only("finalref")),
                   terms=lit if args.test else unpack(BASE / "terms.pptx"),
                   states=lit if args.test else unpack(BASE / "states.pptx"))
    output = {"full.pptx": assemble(sources), "section.pptx": assemble(sources, args.start)}
    for name, data in output.items():
        with ZipFile(BytesIO(data)) as package:
            assert package.testzip() is None
            count = len(ET.fromstring(package.read(PRES)).find("{*}sldIdLst"))
        if not args.test:
            (BASE / name).write_bytes(data)
        print("Sample in memory:" if args.test else "Wrote", name, count, "slides,", len(data), "bytes")

if __name__ == "__main__":
    main()
