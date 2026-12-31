"""Convert trophy rank glyphs into SVG paths without changing other markup."""
import argparse
import re
from pathlib import Path
from xml.etree import ElementTree as ET

SVG = "{http://www.w3.org/2000/svg}"
PATHS = {
    "A": "M5.8 8.5 8 3.3l2.2 5.2M6.7 6.6h2.6",
    "B": "M6.1 8.5V3.4h2.1c2.4 0 2.4 2.4 0 2.4H6.1m2.1 0c2.6 0 2.6 2.7 0 2.7H6.1",
    "C": "M10 4.2C8.6 2.5 5.8 3.3 5.8 6c0 2.7 2.8 3.5 4.2 1.8",
    "S": "M10 4.1C8.7 2.7 6 3.2 6 4.7c0 1.7 4 1 4 2.6 0 1.6-2.8 2-4.2.6",
    "?": "M6.3 4.6c0-1.9 3.8-1.9 3.8 0 0 1.4-2.1 1.1-2.1 2.2M8 8.4v.1",
}
TAGS = set("svg path text rect stop circle defs linearGradient style metadata g".split())
ATTRS = set("""cx cy d fill fill-opacity fill-rule font-family font-size font-weight
gradientTransform height id offset opacity preserveAspectRatio r rx stop-color
stroke stroke-opacity text-anchor transform viewBox width x y version
aria-label stroke-width stroke-linecap stroke-linejoin""".split())
TITLES = set("Repositories Commits Followers PullRequest Experience Stars Issues Reviews".split())
TEXT = re.compile(r"<text\b([^>]*)>([^<]*)</text>", re.DOTALL)
ATTRIBUTE = re.compile(r"""([\w:-]+)\s*=\s*(["'])(.*?)\2""", re.DOTALL)


def is_rank(attrs):
    return re.sub(r"\s+", "", attrs.get("font-family", "")).lower() == "courier,monospace"


def validate(source):
    # Reject active or external content before publishing third-party SVG.
    if len(source) > 500_000 or re.search(r"<!\s*(?:DOCTYPE|ENTITY)|<\?(?!xml\s)", source, re.I):
        raise ValueError("Unexpected XML declaration, entity, or oversized SVG")
    root = ET.fromstring(source)
    if root.tag != SVG + "svg" or not root.get("viewBox"):
        raise ValueError("Expected a trophy SVG with a viewBox")
    labels = set()
    for element in root.iter():
        if not isinstance(element.tag, str) or not element.tag.startswith(SVG) or element.tag[len(SVG):] not in TAGS:
            raise ValueError(f"Unexpected SVG element: {element.tag}")
        for name, value in element.attrib.items():
            if name not in ATTRS:
                raise ValueError(f"Unexpected SVG attribute: {name}")
            if "url(" in value.lower() and not re.fullmatch(r"url\(#[\w?-]+\)", value):
                raise ValueError("External SVG reference")
        if element.tag == SVG + "style":
            # The original widget uses only per-card progress bar animations.
            css = element.text or ""
            if re.search(r"[@]import|url\s*\(|expression\s*\(|\\", css, re.I):
                raise ValueError("Unexpected SVG CSS")
        if element.tag == SVG + "text":
            labels.add(element.text or "")
    if not TITLES <= labels:
        raise ValueError("Incomplete trophy SVG; keeping previous successful image")
    return root


def patch(source):
    root = validate(source)
    expected = sum(is_rank(element.attrib) for element in root.iter(SVG + "text"))
    count = 0

    def replace(match):
        nonlocal count
        attrs = {key: val for key, _, val in ATTRIBUTE.findall(match.group(1))}
        if not is_rank(attrs):
            return match.group(0)
        label = match.group(2).strip()
        fill = attrs.get("fill", "")
        if label not in PATHS or not re.fullmatch(r"#[0-9a-fA-F]{6}", fill):
            raise ValueError(f"Unexpected rank glyph or color: {label!r}")
        if attrs.get("x") != "6" or attrs.get("y") != "8" or attrs.get("font-size") != "7":
            raise ValueError("Rank geometry changed; review SVG before replacing")
        count += 1
        return (f'<path aria-label="{label}" d="{PATHS[label]}" fill="none" '
                f'stroke="{fill}" stroke-width=".8" stroke-linecap="round" '
                'stroke-linejoin="round"/>')

    result = TEXT.sub(replace, source)
    if count < 8 or count != expected:
        raise ValueError(f"Expected all rank glyphs to be patched, got {count}/{expected}")

    validate(result)
    return result, count


def arrange(source):
    """Center the nine 110px trophy tiles in two rows."""
    tile = re.compile(r'<svg\s+x="\d+"\s+y="\d+"(?=\s+width="110"\s+height="110")')
    if source.count('viewBox="0 0 880 220"') != 1 or len(tile.findall(source)) != 9:
        return source
    positions = iter([(110*i, 0) for i in range(5)] +
                     [(55+110*i, 110) for i in range(4)])

    def move(match):
        x, y = next(positions)
        return f'<svg x="{x}" y="{y}"'

    return tile.sub(move, source.replace('width="880"', 'width="550"', 1)
                    .replace('viewBox="0 0 880 220"', 'viewBox="0 0 550 220"', 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result, count = patch(args.input.read_text(encoding="utf-8"))
    palette = {"#e1e4e8":"#685597","#1a1b27":"#251c4b","#bf91f3":"#fff0cc","#70a5fd":"#ff83a6","#38bdae":"#83deff","#6272a4":"#a091ef","#5c75c3":"#ffc36e"}
    for old, new in palette.items():
        result = result.replace(old, new)
    result = result.replace('rx="4.5"', 'rx="0"')
    result = arrange(result)
    validate(result)
    args.output.write_text(result, encoding="utf-8")
    print(f"Converted {count} rank glyphs; applied the pixel palette.")


if __name__ == "__main__":
    main()

