"""Command-line entry point for the staged refresh."""

import argparse
import difflib
import json
import sys
import tomllib
from datetime import date, datetime, timezone
from pathlib import Path

from .analyzer import analyze
from .collector import Collector
from .github import GitHub, GitHubError, auth_token, save
from .renderer import build, read_memo, write_outputs
from .validator import REGIONS, boundaries, links, online_links
from .writer import choose, draft, input_id


def options(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("collect", "analyze", "render", "update", "check", "preview"):
        sub = commands.add_parser(command)
        if command in {"collect", "update"}:
            sub.add_argument("--as-of", type=date.fromisoformat, help="UTC snapshot date (default: today)")
            sub.add_argument("--anonymous", action="store_true", help="Use unauthenticated REST and its lower rate limit")
        if command == "update":
            sub.add_argument("--offline", action="store_true", help="Reuse the last collected snapshot")
        if command in {"render", "update"}:
            sub.add_argument("--dry-run", action="store_true", help="Show the diff without writing README or assets")
            sub.add_argument("--writer", choices=("off", "codex", "api", "auto"), default="off")
            sub.add_argument("--region", choices=REGIONS, action="append", help="Refresh only the selected region(s)")
        if command in {"check", "render", "update"}:
            sub.add_argument("--online", action="store_true", help="Check HTTP status of external Markdown links")
        if command == "preview":
            sub.add_argument("--theme", choices=("auto", "light", "dark"), default="auto")
    return parser.parse_args(argv)


def collect(args, config, cache):
    as_of = args.as_of or datetime.now(timezone.utc).date()
    token = None if args.anonymous else auth_token()
    if not token and not args.anonymous:
        raise ValueError("Run gh auth login or set GH_TOKEN. Use --anonymous for limited public REST.")
    api = GitHub(cache / "http", token)
    snapshot = Collector(api, config, as_of).collect()
    save(cache / "activity.json", snapshot)
    print(f"Collected {len(snapshot['events'])} public evidence records.", file=sys.stderr)


def load_activity(config, cache):
    snapshot = json.loads((cache / "activity.json").read_text())
    if snapshot["version"] != 1 or snapshot["login"].lower() != config["profile"]["login"].lower():
        raise ValueError("The activity snapshot does not match profile.toml. Run profile collect.")
    return snapshot


def validate(document, root, pending, check_online=False):
    boundaries(document)
    urls = links(document, root, pending)
    if check_online:
        online_links(urls)


def print_diff(root, outputs):
    for path, replacement in outputs.items():
        old = path.read_bytes().decode() if path.is_file() else ""
        if old != replacement:
            relative = path.relative_to(root)
            diff = difflib.unified_diff(old.splitlines(keepends=True), replacement.splitlines(keepends=True),
                                       fromfile=f"a/{relative}", tofile=f"b/{relative}")
            sys.stdout.writelines(diff)


def main(argv=None):
    args = options(argv)
    root = Path.cwd()
    cache = root / ".profile-cache"
    try:
        if args.command == "preview":
            from .preview import preview

            print(preview(root, cache, args.theme))
            return 0
        if args.command == "check":
            validate((root / "README.md").read_bytes().decode(), root, {}, args.online)
            print("README markers, links and SVG assets passed validation.")
            return 0
        with (root / "profile.toml").open("rb") as source:
            config = tomllib.load(source)
        if args.command == "collect" or (args.command == "update" and not args.offline):
            collect(args, config, cache)
        if args.command == "collect":
            return 0
        analysis = analyze(load_activity(config, cache), config)
        save(cache / "analysis.json", analysis)
        if args.command == "analyze":
            print(json.dumps(analysis["windows"], indent=2))
            print(cache / "analysis.json")
            return 0
        document = (root / "README.md").read_bytes().decode()
        selected = set(args.region or REGIONS)
        inputs, defaults = draft(analysis, config)
        chosen = choose(args.writer, inputs, defaults, read_memo(document, input_id(inputs)))
        outputs = build(root, document, analysis, config, chosen, defaults, inputs, selected)
        validate(outputs[root / "README.md"], root, outputs, args.online)
        if args.dry_run:
            print_diff(root, outputs)
        else:
            write_outputs(outputs, document)
    except (GitHubError, OSError, ValueError, KeyError) as exc:
        print(f"profile: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
