"""Validate managed boundaries, URLs and embedded SVG assets."""

import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import PurePosixPath
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree

REGIONS = ("CURRENT_FOCUS", "ACTIVE_PROJECTS", "ACTIVITY_OVERVIEW")
MARKER = re.compile(r"^<!-- PROFILE:([A-Z_]+):(START|END) -->(?=\r?$)", re.MULTILINE)
EVIDENCE = re.compile(
    r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/"
    r"(?:pull/[0-9]+(?:#pullrequestreview-[0-9]+)?|issues/[0-9]+|commit/[a-f0-9]{40}|releases/tag/[A-Za-z0-9_.%/+~-]+)"
)
LINK = re.compile(r"\[[^\n]*?\]\(([^\s()]+)\)|\b(?:src|srcset|href)=\"([^\s\"]+)\"")
SVG_NS = "{http://www.w3.org/2000/svg}"
SVG_TAGS = {"svg", "title", "desc", "g", "path", "rect", "line", "circle", "text", "tspan",
            "defs", "linearGradient", "radialGradient", "stop", "polyline", "pattern", "clipPath", "animate"}
SVG_ANIMATIONS = {
    "stop-color": ("stop", re.compile(r"#[a-fA-F0-9]{6}")),
    "cx": ("radialGradient", re.compile(r"0?\.\d+|[01]")),
    "cy": ("radialGradient", re.compile(r"0?\.\d+|[01]")),
    "x": ("rect", re.compile(r"-?\d+(?:\.\d+)?")),
}


def boundaries(document):
    marks = list(MARKER.finditer(document))
    if document.count("<!-- PROFILE:") != len(marks):
        raise ValueError("Malformed profile marker")
    pairs = {}
    for start, end in zip(marks[::2], marks[1::2]):
        name, opening = start.groups()
        if name not in REGIONS or name in pairs or opening != "START" or end.groups() != (name, "END"):
            raise ValueError("Profile markers overlap, repeat, or do not match")
        pairs[name] = start.end(), end.start()
    if len(marks) != 2 * len(REGIONS) or set(pairs) != set(REGIONS):
        raise ValueError("README must contain one start/end pair for each profile region")
    return pairs


def evidence_url(url):
    if not EVIDENCE.fullmatch(url):
        raise ValueError("Invalid GitHub evidence URL")
    return url


def validate_svg(content):
    if "<!" in content or "<?" in content:
        raise ValueError("SVG declarations and entities are disallowed")
    root = ElementTree.fromstring(content)
    if root.tag != SVG_NS + "svg" or "viewBox" not in root.attrib or root.find(SVG_NS + "title") is None:
        raise ValueError("SVG requires a responsive viewBox and title")
    allowed = {SVG_NS + tag for tag in SVG_TAGS}
    for element in root.iter():
        if element.tag not in allowed:
            raise ValueError("Unexpected SVG tag")
        if any(key.lower().startswith("on") or key.endswith("href") or key == "style" for key in element.attrib):
            raise ValueError("SVG contains an executable or external reference")
        if any("url(" in val and not re.fullmatch(r"url\(#[A-Za-z0-9_-]+\)", val) for val in element.attrib.values()):
            raise ValueError("SVG contains an external reference")
        for animation in element.findall(SVG_NS + "animate"):
            validate_animation(element, animation)


def validate_animation(parent, element):
    attrs = element.attrib
    target = SVG_ANIMATIONS.get(attrs.get("attributeName"))
    if (target is None or parent.tag != SVG_NS + target[0]
            or set(attrs) != {"attributeName", "values", "dur", "repeatCount"}
            or not re.fullmatch(r"[1-9]\d?s", attrs["dur"])
            or attrs["repeatCount"] != "indefinite"):
        raise ValueError("Unsupported SVG animation")
    values = attrs["values"].split(";")
    if len(values) < 2 or any(not value or not target[1].fullmatch(value) for value in values):
        raise ValueError("Invalid SVG animation values")


def links(document, root, pending):
    urls = set()
    targets = {match[0] or match[1] for match in LINK.findall(document)}
    for target in sorted(targets):
        url = urlsplit(target)
        if url.scheme == "https" and url.hostname and not url.username and not url.password:
            urls.add(target)
        elif url.scheme == "mailto" and "@" in url.path:
            continue
        elif target.startswith("#"):
            continue
        elif not url.scheme and not url.netloc:
            path = PurePosixPath(unquote(url.path))
            if path.is_absolute() or ".." in path.parts:
                raise ValueError(f"Invalid local path {target}")
            file = root / path
            if file not in pending and not file.is_file():
                raise ValueError(f"Missing local file {target}")
            if file.suffix == ".svg":
                validate_svg(pending[file] if file in pending else file.read_text())
        else:
            raise ValueError(f"Unsupported link {target}")
    return urls


def online_links(urls):
    def status(url):
        try:
            with urlopen(Request(url, method="HEAD", headers={"User-Agent": "github-profile-link-check"}), timeout=15):
                return None
        except HTTPError as exc:
            if exc.code == 405:
                try:
                    with urlopen(Request(url, headers={"User-Agent": "github-profile-link-check"}), timeout=15):
                        return None
                except OSError:
                    pass
            return f"{url} (HTTP {exc.code})"
        except OSError:
            return f"{url} (connection failed)"

    with ThreadPoolExecutor(max_workers=4) as pool:
        failed = [error for error in pool.map(status, sorted(urls)) if error]
    if failed:
        raise ValueError("Link check failed for " + ", ".join(failed))
