"""Score evidence and pick public display candidates."""

import math
import re
from collections import Counter, defaultdict
from datetime import date

from .validator import evidence_url

CODE = {"implementation", "test", "build"}
PR_STATE = {"merged": 8, "open": 4, "closed": 1.5}
QUALITY = {"implementation": 1, "test": 0.75, "build": 0.55, "docs": 0.15, "other": 0.1, "unknown": 0.25}


def substantive(event):
    return (event["kind"] in {"pr", "commit"} and event.get("quality") in CODE
            and event.get("state") != "closed")


def strength(event):
    kind, state = event["kind"], event.get("state")
    if kind == "pr":
        return PR_STATE[state] * QUALITY[event["quality"]]
    if kind == "commit":
        return 1.5 * QUALITY[event["quality"]] if event["quality"] in CODE else 0
    if kind == "release":
        return 3 if state == "published" else 1.5
    if kind == "review":
        return 0.9 if state in {"approved", "changes_requested"} else 0.4 if state == "commented" else 0
    return 0.45


def window_counts(events, days):
    counts = Counter()
    for event in events:
        if days is not None and event["age"] >= days:
            continue
        key = {"pr": "pull_requests", "commit": "inspected_commits", "issue": "issues",
               "review": "reviews", "release": "releases"}[event["kind"]]
        counts[key] += 1
        if event["kind"] == "pr":
            counts[event["state"] + "_pull_requests"] += 1
        if substantive(event):
            counts["substantive_changes"] += 1
    return dict(sorted(counts.items()))


def analyze(snapshot, config):
    as_of = date.fromisoformat(snapshot["as_of"])
    login = config["profile"]["login"].lower()
    configured = {name.lower(): project for name, project in config.get("project", {}).items()}
    highlights = {entry["url"]: entry["text"] for entry in config.get("highlight", [])}
    topics = {topic["id"]: topic for topic in config.get("topic", [])}
    evidence_by_repo = defaultdict(list)
    for item in snapshot["events"]:
        age = (as_of - date.fromisoformat(item["day"])).days
        if age < 0:
            continue
        evidence_by_repo[item["repo"]].append(dict(item, age=age))

    projects, languages, recent_topics = [], Counter(), Counter()
    focus_evidence = {}
    for name, repo in snapshot["repositories"].items():
        events = evidence_by_repo[name]
        if not events:
            continue
        project = configured.get(name.lower(), {})
        owner = repo["owner"].lower() == login
        fork = repo["fork"]
        limits = Counter()
        components = Counter()
        useful = [event for event in events if substantive(event) or event["kind"] == "release"]
        latest = max(useful, key=lambda event: (event["day"], strength(event), event["url"]), default=None)
        historical = [event for event in events if event["kind"] == "pr" and event["state"] == "merged"
                      and event["quality"] in CODE]
        project_topics = set(project.get("topics", []))
        for event in sorted(events, key=lambda event: (event["day"], strength(event), event["url"]), reverse=True):
            event_kind, age = event["kind"], event["age"]
            # Repeated low-signal actions cannot crowd out substantial PRs.
            bucket = event_kind, age // 30
            limit = {"pr": 6, "commit": 4, "release": 2, "review": 4, "issue": 3}[event_kind]
            if limits[bucket] < limit and strength(event):
                limits[bucket] += 1
                components[event_kind] += strength(event) * math.exp2(-age / 75)
            if not substantive(event) or fork:
                continue
            if age < 365:
                languages.update(event.get("languages", {}))
            haystack = f"{name} {event.get('subject', '')}".lower().replace("-", " ")
            event_topics = set(project.get("topics", []))
            for topic_id, topic in topics.items():
                if any(re.search(r"(?<!\w)" + re.escape(term.lower().replace("-", " ")) + r"(?!\w)", haystack)
                       for term in topic["keywords"]):
                    event_topics.add(topic_id)
            project_topics.update(event_topics)
            if age >= 90 or repo["archived"] or project.get("exploring"):
                continue
            for topic_id in event_topics:
                # Count the strongest evidence per project and topic.
                rank = (strength(event) * math.exp2(-age / 45), event["day"], event["url"])
                key = (name, topic_id)
                if key not in focus_evidence or rank > focus_evidence[key][0]:
                    focus_evidence[key] = rank, event

        priority = min(3, max(0, project.get("priority", 0))) if useful or historical else 0
        relevance = 1.0 if project_topics & {"inference", "training", "collectives", "gpu"} and useful else 0
        legacy = min(2, len(historical) * 0.35)
        total = (sum(components.values()) + relevance + legacy + priority) * (0.35 if fork else 1)
        categories = []
        if latest and latest["age"] < 90 and total >= 2.5 and not repo["archived"] and not fork and not project.get("exploring"):
            categories.append("Currently Active")
        if owner and not fork and not repo["archived"] and not project.get("exploring") and (
            (priority >= 2 and len(useful) >= 2) or (sum(components.values()) >= 12 and len(useful) >= 4)
        ):
            categories.append("Core Projects")
        if not owner and historical:
            categories.append("Selected Open Source Contributions")
        if repo["archived"] or (latest and latest["age"] >= 365) or (events and min(event["age"] for event in events) >= 365):
            categories.append("Historical Projects")
        if (fork and useful) or (project.get("exploring") and useful) or (useful and not categories and total < 2.5):
            categories.append("Exploring")
        projects.append(dict(name=name, label=project.get("name", name.split("/", 1)[1] if owner else name),
                             owner=owner, score=round(total, 3), components={key: round(value, 3) for key, value in components.items()},
                             prior={"priority": priority, "relevance": relevance, "history": legacy, "fork_multiplier": 0.35 if fork else 1},
                             categories=categories, latest=latest, topics=sorted(project_topics),
                             windows={label: window_counts(events, days)
                                      for label, days in (("30", 30), ("90", 90), ("365", 365), ("history", None))}))
    projects.sort(key=lambda project: (-project["score"], project["name"].lower()))
    project_index = {project["name"]: project for project in projects}
    focus_sources = defaultdict(list)
    for (_, topic_id), (rank, event) in sorted(focus_evidence.items()):
        recent_topics[topic_id] += rank[0]
        focus_sources[topic_id].append((rank, event))
    focus = []
    for topic_id, _ in sorted(recent_topics.items(), key=lambda entry: (-entry[1], entry[0])):
        sources = []
        for _, event in sorted(focus_sources[topic_id], key=lambda entry: entry[0], reverse=True)[:2]:
            repo = event["repo"]
            sources.append(dict(name=repo, label=project_index[repo]["label"], url=evidence_url(event["url"])))
        focus.append(dict(id=topic_id, label=topics[topic_id]["label"], sources=sources))

    all_events = [event for events in evidence_by_repo.values() for event in events]
    candidates = []
    for event in all_events:
        project = project_index[event["repo"]]
        if (project["owner"] or event["kind"] != "pr" or event["state"] == "closed" or event["age"] >= 365
                or not substantive(event)):
            continue
        candidates.append(dict(
            event, label=project["label"], text=highlights.get(event["url"]),
            topics=project["topics"],
        ))
    candidates.sort(key=lambda event: (event["text"] is not None, event["state"] == "merged",
                                       event["day"], strength(event), event["url"]), reverse=True)
    return dict(as_of=snapshot["as_of"], coverage=snapshot["coverage"], focus=focus,
                projects=projects, contributions=candidates, months=month_counts(as_of, all_events, snapshot),
                languages=dict(sorted(languages.items(), key=lambda entry: (-entry[1], entry[0]))),
                windows={label: window_counts(all_events, days)
                         for label, days in (("30", 30), ("90", 90), ("365", 365), ("history", None))})


def month_counts(as_of, events, snapshot):
    months = {}
    index = as_of.year * 12 + as_of.month - 1
    for number in range(index - 5, index + 1):
        year, month = divmod(number, 12)
        months[f"{year}-{month + 1:02}"] = (set(), [])
    for event in events:
        month = event["day"][:7]
        if month not in months or snapshot["repositories"][event["repo"]]["fork"]:
            continue
        code, merged = months[month]
        if substantive(event) and (event["kind"] == "commit" or event["state"] == "merged"):
            code.add(event["repo"])
        if event["kind"] == "pr" and event["state"] == "merged" and substantive(event):
            merged.append(event["url"])
    return [dict(month=month, repositories=len(code), merged=len(merged)) for month, (code, merged) in months.items()]
