"""Render a compact GitHub-flavored Markdown profile and local activity SVGs."""

import calendar
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from xml.sax.saxutils import escape

from .validator import boundaries, evidence_url
from .writer import canonical, input_id

MEMO = re.compile(r"^<!-- profile-copy (\{.*\}) -->\r?$", re.MULTILINE)
ACTIVITY = """<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/activity-dark.svg">
  <img src="./assets/activity-light.svg" alt="{alt}" width="720">
</picture>

<sub>Six calendar months of public work. Repositories are counted from sampled diffs and merged PRs. The current month is in progress.</sub>"""
STATE_LABEL = {"merged": "Merged PR", "open": "Open PR", "closed": "Closed PR"}
QUALITY_LABEL = {"implementation": "Implementation changes", "test": "Test changes", "build": "Build changes"}


def inline(text):
    return re.sub(r"([\\`*_[\]<>|])", r"\\\1", " ".join(text.split()))


def dated(value):
    year, month, _ = value.split("-")
    return f"{calendar.month_abbr[int(month)]} {year}"


def read_memo(document, key=None):
    spans = boundaries(document)
    for region in ("CURRENT_FOCUS", "RECENT_CONTRIBUTIONS"):
        marker = MEMO.search(document, *spans[region])
        if not marker:
            continue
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
    focus = {row["id"]: row for row in analysis["focus"]}
    focus_line = " · ".join(f"[{inline(focus[key]['label'])}]({evidence_url(focus[key]['url'])})" for key in choices["focus"])
    memo = dict(key=input_id(inputs), selection=choices)
    if choices["focus"] != defaults["focus"]:
        focus_line += memo_line(memo)

    active = []
    for project in analysis["projects"]:
        if "Currently Active" not in project["categories"]:
            continue
        event = project["latest"]
        label = {"commit": "Code", "release": "Release"}.get(event["kind"])
        if event["kind"] == "pr":
            label = STATE_LABEL[event["state"]]
        role = "Personal project" if project["owner"] else "Upstream contribution"
        active.append(
            f"- **[{inline(project['label'])}](https://github.com/{project['name']})**"
            f" · {role} · [{label}, {dated(event['day'])}]({evidence_url(event['url'])})"
        )
    contributions = {event["url"]: event for event in analysis["contributions"]}
    contributions_lines = []
    for key in choices["contributions"]:
        entry = contributions[key]
        text = inline(entry["text"]) if entry["text"] else QUALITY_LABEL[entry["quality"]] + "."
        contributions_lines.append(
            f"- **{inline(entry['label'])}** · {text} "
            f"[{STATE_LABEL[entry['state']]} #{entry['url'].rsplit('/', 1)[1]}]({evidence_url(entry['url'])})"
        )
    contribution_text = "\n".join(contributions_lines) or "No substantial upstream pull requests in the current window."
    if choices["contributions"] != defaults["contributions"]:
        contribution_text += memo_line(memo)
    months = analysis["months"]
    alt = "Monthly public activity. " + ". ".join(
        f"{calendar.month_abbr[int(row['month'][5:])]}, "
        f"{row['repositories']} code {'repository' if row['repositories'] == 1 else 'repositories'}, "
        f"{row['merged']} merged {'PR' if row['merged'] == 1 else 'PRs'}"
        for row in months
    ) + "."
    regions = {
        "CURRENT_FOCUS": focus_line or "Current focus is updated from public code activity.",
        "ACTIVE_PROJECTS": "\n".join(active[:config["display"]["active_limit"]]) or "No recent substantial public project activity.",
        "RECENT_CONTRIBUTIONS": contribution_text,
        "ACTIVITY_OVERVIEW": ACTIVITY.format(alt=alt),
    }
    files = {root / "README.md": replace_regions(document, {name: regions[name] for name in selected})}
    if "ACTIVITY_OVERVIEW" in selected:
        for theme in ("light", "dark"):
            files[root / "assets" / f"activity-{theme}.svg"] = render_activity(months, theme)
    return files


def render_activity(months, theme):
    palette = {
        "light": ("#ffffff", "#d0d7de", "#24292f", "#4c5867", "#116c67", "#7c49a5"),
        "dark": ("#0d1117", "#30363d", "#e6edf3", "#9ba8b6", "#4dd4c5", "#c49cf0"),
    }
    bg, border, fg, muted, aqua, plum = palette[theme]
    # Two measures share the same scale. Counts are also printed above each bar.
    scale = max(1, *(max(row["repositories"], row["merged"]) for row in months))
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 190" role="img" aria-labelledby="title description">',
        '<title id="title">Public engineering activity</title>',
        '<desc id="description">Monthly code repositories and authored merged pull requests.</desc>',
        f'<rect x="0.5" y="0.5" width="719" height="189" rx="12" fill="{bg}" stroke="{border}"/>',
        f'<g font-family="ui-monospace, Menlo, Consolas, monospace" fill="{fg}">',
        f'<text x="20" y="29" font-size="17" font-weight="700">Public engineering activity</text>',
        f'<circle cx="25" cy="52" r="4.5" fill="{aqua}"/><text x="37" y="57" font-size="13">Code repositories</text>',
        f'<circle cx="207" cy="52" r="4.5" fill="{plum}"/><text x="219" y="57" font-size="13">Merged PRs</text>',
        f'<line x1="20" y1="153" x2="700" y2="153" stroke="{border}"/>',
    ]
    for index, row in enumerate(months):
        x = 75 + index * 114
        for bar_x, val, color in ((x - 22, row["repositories"], aqua), (x + 3, row["merged"], plum)):
            height = round(val / scale * 66)
            if height:
                lines.append(f'<rect x="{bar_x}" y="{153 - height}" width="19" height="{height}" rx="2" fill="{color}"/>')
            lines.append(f'<text x="{bar_x + 9.5}" y="{147 - height}" text-anchor="middle" font-size="13">{val}</text>')
        label = escape(calendar.month_abbr[int(row["month"][5:])])
        lines.append(f'<text x="{x}" y="175" text-anchor="middle" font-size="14" fill="{muted}">{label}</text>')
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
