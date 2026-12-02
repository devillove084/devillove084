"""Render a compact GitHub-flavored Markdown profile and local activity SVGs."""

import calendar
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from textwrap import wrap
from xml.sax.saxutils import escape

from .validator import boundaries
from .writer import canonical, input_id

MEMO = re.compile(r"^<!-- profile-copy (\{.*\}) -->\r?$", re.MULTILINE)
DASHBOARD_PALETTE = {
    "light": ("#f8fbff", "#f7f1ff", "#c9ccde", "#202844", "#4f5970", "#117d77", "#874dab"),
    "dark": ("#141f32", "#251d36", "#4a4f69", "#eff2ff", "#adb7cd", "#78e4d1", "#d0a6ff"),
}


def picture(asset, description):
    alt = escape(description, {'"': "&quot;"})
    return f"""  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/{asset}-dark.svg">
    <img src="./assets/{asset}-light.svg" alt="{alt}" width="350">
  </picture>"""


def dashboard(activity_description, languages):
    language_summary = ", ".join(f"{name} {count}" for name, count in languages)
    language_alt = f"Touched files in sampled public changes. {language_summary}." if languages else "No language data in the sample."
    return f"""<p align="center">
{picture("activity", activity_description)}
{picture("languages", language_alt)}
</p>

<sub>Activity covers six calendar months, including the current month in progress. Language counts are file touches from sampled public diffs.</sub>"""


def inline(text):
    return re.sub(r"([\\`*_[\]<>|])", r"\\\1", " ".join(text.split()))


def dated(value):
    year, month, _ = value.split("-")
    return f"{calendar.month_abbr[int(month)]} {year}"


def read_memo(document, key=None):
    marker = MEMO.search(document, *boundaries(document)["CURRENT_FOCUS"])
    if marker:
        try:
            result = json.loads(marker[1])
            if isinstance(result, dict) and (key is None or result.get("key") == key):
                return result
        except ValueError:
            pass
    return {}


def memo_line(memo):
    encoded = canonical(memo).replace("--", r"\u002d\u002d")
    return f"\n\n<!-- profile-copy {encoded} -->"


def replace_regions(document, regions):
    spans = boundaries(document)
    for name in regions:
        if name not in spans or "<!-- PROFILE:" in regions[name]:
            raise ValueError(f"Invalid managed region {name}")
    newline = "\r\n" if "\r\n" in document else "\n"
    for name in sorted(regions, key=lambda key: spans[key][0], reverse=True):
        start, end = spans[name]
        content = regions[name].strip().replace("\n", newline)
        document = document[:start] + newline + newline + content + newline + newline + document[end:]
    boundaries(document)
    return document


def build(root, document, analysis, config, choices, defaults, inputs, selected):
    topics = {row["id"]: row for row in analysis["focus"]}
    focus = [topics[key] for key in choices["focus"]]
    focus_alt = focus_description(focus)
    alt_attr = escape(focus_alt, {'"': "&quot;"})
    focus_line = f'<p align="center"><img src="./assets/focus.svg" width="720" alt="{alt_attr}"></p>'
    if choices != defaults:
        focus_line += memo_line(dict(key=input_id(inputs), selection=choices))

    active = []
    for project in analysis["projects"]:
        if "Currently Active" not in project["categories"]:
            continue
        role = "Personal project" if project["owner"] else "Upstream contribution"
        active.append(
            f"- **[{inline(project['label'])}](https://github.com/{project['name']})**"
            f" · {role} · {dated(project['latest']['day'])}"
        )
    months = analysis["months"]
    alt = "Monthly public activity. " + ". ".join(
        f"{calendar.month_abbr[int(row['month'][5:])]}, "
        f"{row['repositories']} code {'repository' if row['repositories'] == 1 else 'repositories'}, "
        f"{row['merged']} merged {'PR' if row['merged'] == 1 else 'PRs'}"
        for row in months
    ) + "."
    languages = top_languages(analysis["languages"])
    regions = {
        "CURRENT_FOCUS": focus_line,
        "ACTIVE_PROJECTS": "\n".join(active[:config["display"]["active_limit"]]) or "No recent substantial public project activity.",
        "ACTIVITY_OVERVIEW": dashboard(alt, languages),
    }
    files = {root / "README.md": replace_regions(document, {name: regions[name] for name in selected})}
    if "CURRENT_FOCUS" in selected:
        files[root / "assets" / "focus.svg"] = render_focus(focus, focus_alt)
    if "ACTIVITY_OVERVIEW" in selected:
        for theme in ("light", "dark"):
            files[root / "assets" / f"activity-{theme}.svg"] = render_activity(months, theme)
            files[root / "assets" / f"languages-{theme}.svg"] = render_languages(languages, theme)
    return files


def focus_description(focus):
    if not focus:
        return "Current engineering focus will appear after substantial public work."
    parts = []
    for item in focus:
        projects = ", ".join(source["label"] for source in item["sources"])
        parts.append(f"{item['label']} from work in {projects}")
    return "Current engineering focus. " + ". ".join(parts) + "."


def render_focus(focus, description):
    projects = {source["name"]: source["label"] for topic in focus for source in topic["sources"]}
    height = 54 + 56 * max(1, len(focus), len(projects))
    colors = ("#86efce", "#a9c5ff", "#deb7f6", "#ffc58b")
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 {height}" role="img" aria-labelledby="title description">',
        '<title id="title">Engineering focus and public projects</title>',
        f'<desc id="description">{escape(description)}</desc>',
        '<defs>',
        '<linearGradient id="panel" x2="1" y2="1">',
        '<stop stop-color="#101c27"/><stop offset=".55" stop-color="#15232f"/><stop offset="1" stop-color="#211d33"/>',
        '</linearGradient>',
        '<pattern id="grid" width="12" height="12" patternUnits="userSpaceOnUse">',
        '<circle cx="2" cy="2" r=".7" fill="#badcf2" opacity=".25"/>',
        '</pattern>',
        '</defs>',
        f'<rect x=".5" y=".5" width="719" height="{height - 1}" rx="12" fill="url(#panel)" stroke="#46556b"/>',
        f'<rect x="328" y="24" width="177" height="{height - 48}" fill="url(#grid)"/>',
        '<g font-family="system-ui, sans-serif">',
    ]
    if not focus:
        lines.append(f'<text x="28" y="60" fill="#c9d6e3" font-size="19">{escape(description)}</text>')
    else:
        lines.extend([
            '<g fill="#a4b7cb" font-family="ui-monospace, Menlo, monospace" font-size="15" letter-spacing="1">',
            '<text x="25" y="30">WORK AREAS</text>',
            '<text x="528" y="30">PUBLIC PROJECTS</text>',
            '</g>',
        ])
        project_positions = {
            name: row_center(index, len(projects), height) for index, name in enumerate(projects)
        }
        for index, item in enumerate(focus):
            y = row_center(index, len(focus), height)
            color = colors[index % len(colors)]
            start_x = 301
            for source in item["sources"]:
                target_y = project_positions[source["name"]]
                path = f"M{start_x} {y}C383 {y} 431 {target_y} 516 {target_y}"
                lines.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="8" opacity=".09"/>')
                lines.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="1.8" opacity=".82"/>')
            lines.append(f'<rect x="25" y="{y - 23}" width="276" height="46" rx="8" fill="#172736" stroke="#3d5165"/>')
            lines.append(f'<circle cx="43" cy="{y}" r="4" fill="{color}"/>')
            label = wrap(item["label"], width=24, max_lines=2, placeholder="…")
            for line_number, text in enumerate(label):
                baseline = y + 6 if len(label) == 1 else y - 3 + line_number * 19
                lines.append(f'<text x="57" y="{baseline}" fill="#f2f6ff" font-size="19" font-weight="650">{escape(text)}</text>')
        for name, y in project_positions.items():
            label = projects[name].rsplit("/", 1)[-1]
            if len(label) > 16:
                label = label[:15] + "…"
            lines.append(f'<circle cx="516" cy="{y}" r="4" fill="#d0d9f0"/>')
            lines.append(f'<rect x="528" y="{y - 19}" width="167" height="38" rx="8" fill="#20293b" stroke="#4f5872"/>')
            lines.append(f'<text x="541" y="{y + 6}" fill="#eef3ff" font-size="18" font-weight="650">{escape(label)}</text>')
    return "\n".join([*lines, "</g>", "</svg>"]) + "\n"


def row_center(index, count, height):
    return 43 + (2 * index + 1) * (height - 52) // (2 * count)


def top_languages(counts):
    # The .h extension does not reliably distinguish C from C++.
    eligible = ((name, count) for name, count in counts.items() if count > 0 and name != "C/C++")
    return sorted(eligible, key=lambda entry: (-entry[1], entry[0]))[:4]


def dashboard_frame(title, description, theme):
    top, bottom, border, ink, _, _, _ = DASHBOARD_PALETTE[theme]
    return [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -4 350 218" role="img" aria-labelledby="title description">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="description">{escape(description)}</desc>',
        '<defs><linearGradient id="panel" x2="1" y2="1">'
        f'<stop stop-color="{top}"/><stop offset="1" stop-color="{bottom}"/></linearGradient></defs>',
        f'<rect x="0.5" y="0.5" width="349" height="209" rx="12" fill="url(#panel)" stroke="{border}"/>',
        f'<g font-family="system-ui, sans-serif" fill="{ink}">',
        f'<text x="17" y="31" font-size="18" font-weight="700">{escape(title)}</text>',
    ]


def render_activity(months, theme):
    _, _, border, _, muted, aqua, plum = DASHBOARD_PALETTE[theme]
    scale = max((max(row["repositories"], row["merged"]) for row in months), default=1) or 1
    lines = dashboard_frame("Public activity", "Monthly code repositories and authored merged pull requests.", theme)
    lines.extend([
        f'<circle cx="21" cy="53" r="3.5" fill="{aqua}"/><text x="31" y="57" font-size="12">Code repositories</text>',
        f'<circle cx="152" cy="53" r="3.5" fill="{plum}"/><text x="162" y="57" font-size="12">Merged PRs</text>',
    ])
    for y in (95, 122, 149, 177):
        lines.append(f'<line x1="17" y1="{y}" x2="333" y2="{y}" stroke="{border}" opacity=".65"/>')
    for index, row in enumerate(months):
        x = 42 + index * 53
        for bar_x, val, color in ((x - 13, row["repositories"], aqua), (x + 2, row["merged"], plum)):
            if val:
                height = max(2, round(val / scale * 87))
                lines.append(f'<rect x="{bar_x}" y="{177 - height}" width="11" height="{height}" rx="2" fill="{color}"/>')
                lines.append(f'<text x="{bar_x + 5.5}" y="{171 - height}" text-anchor="middle" font-size="11">{val}</text>')
        label = escape(calendar.month_abbr[int(row["month"][5:])])
        lines.append(f'<text x="{x}" y="195" text-anchor="middle" font-size="12" fill="{muted}">{label}</text>')
    lines.extend(("</g>", "</svg>"))
    return "\n".join(lines) + "\n"


def render_languages(languages, theme):
    _, _, border, _, muted, aqua, plum = DASHBOARD_PALETTE[theme]
    lines = dashboard_frame("Languages used", "File touches by language across sampled public source and test diffs.", theme)
    lines.append(f'<text x="17" y="52" font-size="12" fill="{muted}">Top languages by file touches</text>')
    scale = max((count for _, count in languages), default=1)
    if not languages:
        lines.append(f'<text x="17" y="88" font-size="13" fill="{muted}">No language data in the sample.</text>')
    colors = (aqua, plum, aqua, plum)
    for index, (name, count) in enumerate(languages):
        y = 77 + index * 34
        width = max(2, round(count / scale * 316))
        lines.extend([
            f'<text x="17" y="{y}" font-size="13" font-weight="650">{escape(name)}</text>',
            f'<text x="333" y="{y}" text-anchor="end" font-size="12" fill="{muted}">{count:,}</text>',
            f'<rect x="17" y="{y + 6}" width="316" height="7" rx="3.5" fill="{border}" opacity=".55"/>',
            f'<rect x="17" y="{y + 6}" width="{width}" height="7" rx="3.5" fill="{colors[index]}"/>',
        ])
    lines.extend(("</g>", "</svg>"))
    return "\n".join(lines) + "\n"


def write_outputs(files, original):
    # The README is written last so a new link always has a complete asset.
    readme = next(path for path in files if path.name == "README.md")
    if readme.read_bytes() != original.encode():
        raise ValueError("README changed during rendering. Re-run the update on the new version.")
    for file, content in sorted(files.items(), key=lambda entry: entry[0].name == "README.md"):
        if file == readme and readme.read_bytes() != original.encode():
            raise ValueError("README changed during rendering. Re-run the update on the new version.")
        if file.is_file() and file.read_bytes() == content.encode():
            continue
        file.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=file.parent, delete=False) as pending:
            pending.write(content.encode())
        Path(pending.name).replace(file)
