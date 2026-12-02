"""Render a compact GitHub-flavored Markdown profile and local activity SVGs."""

import calendar
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from textwrap import wrap
from xml.sax.saxutils import escape

from . import sketch
from .validator import boundaries
from .writer import canonical, input_id

MEMO = re.compile(r"^<!-- profile-copy (\{.*\}) -->\r?$", re.MULTILINE)
def picture(asset, description, width=350, light=None):
    alt = escape(description, {'"': "&quot;"})
    light = light or f"{asset}-light"
    return f"""  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/{asset}-dark.svg">
    <img src="./assets/{light}.svg" alt="{alt}" width="{width}">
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
    focus_line = f'<p align="center">\n{picture("focus", focus_alt, width=720, light="focus")}\n</p>'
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
        files[root / "assets" / "focus-dark.svg"] = render_focus(focus, focus_alt, "dark")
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


def render_focus(focus, description, theme="light"):
    projects = {source["name"]: source["label"] for topic in focus for source in topic["sources"]}
    height = 54 + 56 * max(1, len(focus), len(projects))
    palette = sketch.COLORS[theme]
    colors = (palette["blue"], palette["red"], palette["quiet"])
    lines = sketch.paper(720, height, "Engineering focus and public projects", description, theme)
    if not focus:
        lines.append(sketch.letter(28, 60, description, 19, palette["quiet"]))
    else:
        lines.extend([
            sketch.letter(29, 32, "What I work on", 19, palette["quiet"]),
            sketch.letter(524, 32, "Where", 19, palette["quiet"]),
            sketch.stroke(29, 40, 178, 40, palette["guide"], width=0.85, variant=3),
            sketch.stroke(524, 40, 586, 40, palette["guide"], width=0.85, variant=3),
        ])
        project_positions = {
            name: row_center(index, len(projects), height) for index, name in enumerate(projects)
        }
        for index, item in enumerate(focus):
            y = row_center(index, len(focus), height)
            color = colors[index % len(colors)]
            for source in item["sources"]:
                target_y = project_positions[source["name"]]
                lines.extend(sketch.arrow(301, y, 501, target_y, color, variant=index))
            lines.append(sketch.ink_mark(33, y - 1, color, scale=0.72))
            label = wrap(item["label"], width=23, max_lines=2, placeholder="…")
            for line_number, text in enumerate(label):
                baseline = y + 6 if len(label) == 1 else y - 3 + line_number * 19
                lines.append(sketch.letter(49, baseline, text, 21))
        for name, y in project_positions.items():
            label = projects[name].rsplit("/", 1)[-1]
            if len(label) > 16:
                label = label[:15] + "…"
            lines.append(sketch.letter(524, y + 5, label, 22))
            lines.append(sketch.stroke(524, y + 12, 524 + min(156, 11 * len(label)), y + 12,
                                       palette["guide"], width=0.8, variant=3))
    return sketch.finish(lines)


def row_center(index, count, height):
    return 43 + (2 * index + 1) * (height - 52) // (2 * count)


def top_languages(counts):
    # The .h extension does not reliably distinguish C from C++.
    eligible = ((name, count) for name, count in counts.items() if count > 0 and name != "C/C++")
    return sorted(eligible, key=lambda entry: (-entry[1], entry[0]))[:4]


def render_activity(months, theme):
    palette = sketch.COLORS[theme]
    blue, red = palette["blue"], palette["red"]
    scale = max((max(row["repositories"], row["merged"]) for row in months), default=1) or 1
    lines = sketch.paper(350, 218, "Public activity", "Monthly code repositories and authored merged pull requests.", theme)
    lines.extend([
        sketch.letter(18, 31, "Public activity", 22),
        sketch.ink_mark(23, 52, blue, scale=0.65),
        sketch.letter(34, 57, "Code repositories", 13),
        sketch.ink_mark(153, 52, red, scale=0.65),
        sketch.letter(164, 57, "Merged PRs", 13),
        sketch.stroke(16, 177, 332, 177, palette["guide"], width=1.15, variant=3),
    ])
    for index, row in enumerate(months):
        x = 42 + index * 53
        for bar_x, val, color in ((x - 8, row["repositories"], blue), (x + 8, row["merged"], red)):
            if val:
                y = 177 - max(5, round(val / scale * 85))
                lines.append(sketch.stroke(bar_x, 177, bar_x, y, color, width=1.5, variant=index))
                lines.append(sketch.ink_mark(bar_x, y, color, scale=0.77))
                lines.append(sketch.letter(bar_x, y - 9, str(val), 13, color, anchor="middle"))
        label = calendar.month_abbr[int(row["month"][5:])]
        lines.append(sketch.letter(x, 201, label, 14, palette["quiet"], anchor="middle"))
    return sketch.finish(lines)


def render_languages(languages, theme):
    palette = sketch.COLORS[theme]
    lines = sketch.paper(350, 218, "Languages used", "File touches by language across sampled public source and test diffs.", theme)
    lines.append(sketch.letter(18, 31, "Languages used", 22))
    lines.append(sketch.letter(18, 53, "Top languages by file touches", 14, palette["quiet"]))
    scale = max((count for _, count in languages), default=1)
    if not languages:
        lines.append(sketch.letter(18, 89, "No language data in the sample.", 15, palette["quiet"]))
    colors = (palette["blue"], palette["red"])
    for index, (name, count) in enumerate(languages):
        y = 77 + index * 34
        width = max(2, round(count / scale * 316))
        lines.extend([
            sketch.letter(18, y, name, 15),
            sketch.letter(330, y, f"{count:,}", 14, palette["quiet"], anchor="end"),
            sketch.stroke(18, y + 9, 18 + width, y + 9, colors[index % 2], width=2.5, variant=3),
        ])
    return sketch.finish(lines)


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
