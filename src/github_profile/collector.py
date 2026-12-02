"""Normalize public evidence. Keep repository prose and patches out of snapshots."""

import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import PurePosixPath
from urllib.parse import quote

from .github import GitHubError

HOUR = 3600
DAY = 24 * HOUR
FULL_NAME = re.compile(r"[\w.-]+/[\w.-]+", re.ASCII)
SHA = re.compile(r"[0-9a-f]{40}")
LANGUAGE = {
    ".rs": "Rust", ".py": "Python", ".cu": "CUDA", ".cuh": "CUDA", ".c": "C",
    ".cc": "C++", ".cpp": "C++", ".h": "C/C++", ".hpp": "C++", ".cxx": "C++",
    ".go": "Go", ".java": "Java", ".kt": "Kotlin", ".swift": "Swift",
    ".js": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript", ".jsx": "JavaScript",
    ".zig": "Zig", ".sh": "Shell", ".tla": "TLA+", ".rb": "Ruby", ".sol": "Solidity",
    ".proto": "Protocol Buffers", ".cuh.in": "CUDA", ".triton": "Triton",
}
REVIEW_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!, $after: String) {
  user(login: $login) { contributionsCollection(from: $from, to: $to) {
    commitContributionsByRepository(maxRepositories: 100) {
      repository { nameWithOwner visibility }
    }
    pullRequestReviewContributions(first: 100, after: $after) {
      pageInfo { hasNextPage endCursor }
      nodes {
        pullRequestReview { url state submittedAt author { login } }
        pullRequest { url author { login } repository { nameWithOwner visibility } }
      }
    }
  } }
}
"""


def utc_day(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc).date()


def file_quality(files):
    counts = defaultdict(int)
    impact = set()
    for item in files:
        path = PurePosixPath(item["filename"].lower())
        if any(part in {"vendor", "third_party", "third-party", "node_modules", "external"} for part in path.parts):
            continue
        changes = item.get("changes", 0)
        if not changes:
            continue
        language = LANGUAGE.get(path.suffix)
        if path.name in {"cargo.lock", "uv.lock", "package-lock.json", "pnpm-lock.yaml"}:
            continue
        if (path.name in {"cmakelists.txt", "cargo.toml", "makefile", "dockerfile", "pyproject.toml", "build", "build.bazel"}
                or path.suffix in {".cmake", ".bzl"} or path.parts[:2] == (".github", "workflows")):
            impact.add("build")
        elif (any(part in {"test", "tests", "testdata", "fixtures", "bench", "benches", "benchmarks"} for part in path.parts)
              or path.stem.startswith("test_") or path.stem.endswith(("_test", "_tests", ".test", ".spec"))):
            impact.add("test")
            if language:
                counts[language] += 1
        elif language and path.parts[0] not in {"docs", "examples", "practice"}:
            impact.add("implementation")
            counts[language] += 1
        elif path.suffix in {".md", ".rst", ".adoc"}:
            impact.add("docs")
    quality = next((kind for kind in ("implementation", "test", "build", "docs") if kind in impact), "other")
    return quality, dict(sorted(counts.items()))


def authored(item, login):
    return (item or {}).get("login", "").lower() == login.lower()


def emit(repo, kind, stamp, href, **details):
    return dict(repo=repo, kind=kind, day=utc_day(stamp).isoformat(), url=href, **details)


def ignored_commit(subject):
    return re.match(r"(?i)^(merge\b|revert\b|backup\b|docs?(?:\b|\()|bump\b|"
                    r"update (?:the )?(?:readme|profile)\b|refresh (?:the )?(?:public )?profile\b)", subject)


class Collector:
    def __init__(self, api, config, as_of):
        self.api = api
        self.config = config
        self.login = config["profile"]["login"]
        self.as_of = as_of
        self.start = as_of - timedelta(days=364)
        self.history = date.fromisoformat(config["profile"]["history_start"])
        self.exclude = {name.lower() for name in config["profile"].get("exclude", [])}
        self.meta = {}
        self.unavailable = set()
        self.events = {}
        self.coverage = {"reviews": "rest"}
        self.pr_commits = set()

    def repo(self, name):
        key = name.lower()
        if key in self.exclude or key in self.unavailable or not FULL_NAME.fullmatch(name):
            return None
        if key not in self.meta:
            try:
                item = self.api.get("/repos/" + name)
            except GitHubError as exc:
                if exc.status not in (404, 451):
                    raise
                self.unavailable.add(key)
                return None
            self.register(item, alias=key)
        return self.meta.get(key)

    def register(self, item, alias=None):
        name = item["full_name"]
        key = name.lower()
        if item.get("visibility") != "public" or item["private"] or key in self.exclude:
            self.unavailable.add(alias or key)
            return
        repo = dict(name=name, owner=item["owner"]["login"], fork=item["fork"], archived=item["archived"],
                    language=item.get("language"), pushed_at=item.get("pushed_at"))
        self.meta[key] = repo
        if alias:
            self.meta[alias] = repo

    def record(self, repo, kind, stamp, href, **details):
        obj = emit(repo["name"], kind, stamp, href, **details)
        if obj["day"] > self.as_of.isoformat() or not href.startswith("https://github.com/" + repo["name"] + "/"):
            return
        self.events[href] = obj

    def graphql_reviews(self):
        if not self.api.token:
            return False
        cursor = None
        seen = set()
        found = []
        try:
            while True:
                data = self.api.graphql(
                    REVIEW_QUERY, login=self.login, after=cursor,
                    **{"from": f"{self.start}T00:00:00Z", "to": f"{self.as_of}T23:59:59Z"},
                )["user"]["contributionsCollection"]
                connection = data["pullRequestReviewContributions"]
                found.extend(connection["nodes"])
                if not connection["pageInfo"]["hasNextPage"]:
                    break
                cursor = connection["pageInfo"]["endCursor"]
                if not cursor or cursor in seen:
                    raise GitHubError("GitHub GraphQL review cursor did not advance")
                seen.add(cursor)
        except GitHubError as exc:
            if exc.status not in (401, 403):
                raise
            print("GraphQL unavailable with this token; using public REST reviews.", file=sys.stderr)
            return False
        public_repos = [item["repository"]["nameWithOwner"] for item in data["commitContributionsByRepository"]
                        if item["repository"]["visibility"] == "PUBLIC"]
        self.coverage["graphql_commit_repositories"] = sorted(set(public_repos) - self.exclude)
        for node in found:
            pr = node["pullRequest"]
            review = node["pullRequestReview"]
            if (not review or not review["submittedAt"] or not authored(review["author"], self.login)
                    or authored(pr["author"], self.login) or pr["repository"]["visibility"] != "PUBLIC"):
                continue
            repo = self.repo(pr["repository"]["nameWithOwner"])
            if repo:
                self.record(repo, "review", review["submittedAt"], review["url"], state=review["state"].lower())
        self.coverage["reviews"] = "graphql+rest"
        return True

    def public_events(self):
        releases = set()
        for page in self.api.pages(f"/users/{self.login}/events/public", ttl=HOUR):
            for event in page:
                if event["public"] and event["type"] == "ReleaseEvent" and authored(event["actor"], self.login):
                    releases.add(event["repo"]["name"])
        return releases

    def work_items(self):
        pr_query = f"author:{self.login} is:pr is:public"
        pr_search = self.api.search("issues", pr_query, start=self.history, end=self.as_of, ttl=HOUR)
        merge_search = self.api.search("issues", pr_query + " is:merged", start=self.start, end=self.as_of,
                                       field="merged", ttl=HOUR)
        pulls = {item["html_url"]: item for item in pr_search}
        pulls.update({item["html_url"]: item for item in merge_search})
        reviewed = {entry["url"] for entry in self.config.get("highlight", [])}
        for item in sorted(pulls.values(), key=lambda item: item["created_at"], reverse=True):
            repo = self.repo(item["repository_url"].split("/repos/", 1)[1])
            if not repo or not authored(item["user"], self.login):
                continue
            merged = item["pull_request"].get("merged_at")
            stamp = merged or item["created_at"]
            if utc_day(item["created_at"]) > self.as_of:
                continue
            state = "merged" if merged and utc_day(merged) <= self.as_of else item["state"]
            if merged and utc_day(merged) > self.as_of:
                stamp, state = item["created_at"], "open"
            if item.get("closed_at") and utc_day(item["closed_at"]) > self.as_of:
                state = "open"
            detail_path = f"/repos/{repo['name']}/pulls/{item['number']}"
            href = f"https://github.com/{repo['name']}/pull/{item['number']}"
            quality, languages = "unknown", {}
            if utc_day(stamp) >= self.start or state == "merged" or href in reviewed:
                quality, languages = file_quality(
                    file for page in self.api.pages(detail_path + "/files", ttl=6 * HOUR) for file in page
                )
            if state == "merged" and utc_day(stamp) >= self.start:
                pr = self.api.get(detail_path, ttl=DAY)
                if pr.get("merge_commit_sha"):
                    self.pr_commits.add(pr["merge_commit_sha"])
                for page in self.api.pages(detail_path + "/commits", ttl=DAY):
                    self.pr_commits.update(commit["sha"] for commit in page)
            self.record(repo, "pr", stamp, href, state=state, quality=quality, languages=languages,
                        subject=item["title"][:300])

        query = f"author:{self.login} is:issue is:public"
        for item in self.api.search("issues", query, start=self.history, end=self.as_of, ttl=6 * HOUR):
            repo = self.repo(item["repository_url"].split("/repos/", 1)[1])
            if repo and authored(item["user"], self.login):
                href = f"https://github.com/{repo['name']}/issues/{item['number']}"
                self.record(repo, "issue", item["created_at"], href, state=item["state"])

        # GraphQL contribution edges can collapse multiple reviews of the same PR.
        # REST provides historical discovery and the submitted reviews on candidate PRs.
        query = f"reviewed-by:{self.login} is:pr is:public -author:{self.login}"
        for item in self.api.search("issues", query, start=self.history, end=self.as_of, ttl=6 * HOUR):
            repo = self.repo(item["repository_url"].split("/repos/", 1)[1])
            if not repo or authored(item["user"], self.login):
                continue
            for page in self.api.pages(f"/repos/{repo['name']}/pulls/{item['number']}/reviews", ttl=6 * HOUR):
                for review in page:
                    if authored(review["user"], self.login) and review.get("submitted_at"):
                        self.record(repo, "review", review["submitted_at"], review["html_url"], state=review["state"].lower())

    def commits(self):
        query = f"author:{self.login} is:public"
        found = {}
        for item in self.api.search("commits", query, start=self.start, end=self.as_of, field="author-date", ttl=HOUR):
            repo = item["repository"]
            author = item["commit"]["author"]
            stamp = author["date"]
            subject = item["commit"]["message"].split("\n", 1)[0]
            if (not authored(item["author"], self.login) or item["sha"] in self.pr_commits
                    or repo["private"] or repo["full_name"].lower() in self.exclude
                    or ignored_commit(subject) or utc_day(stamp) > self.as_of):
                continue
            # A commit shared by a fork and upstream is one contribution.
            key = (repo["fork"], repo["full_name"].lower())
            previous = found.get(item["sha"])
            if previous is None or key < previous[0]:
                found[item["sha"]] = key, repo["full_name"], stamp, subject[:300]
        sampled = defaultdict(int)
        retained = 0
        limit = self.config["collection"]["commit_samples_per_repo_month"]
        for sha, (_, name, stamp, subject) in sorted(found.items(), key=lambda entry: (entry[1][2], entry[0]), reverse=True):
            repo = self.repo(name)
            if not repo:
                continue
            retained += 1
            key = repo["name"].lower(), utc_day(stamp).isoformat()[:7]
            if sampled[key] >= limit or not SHA.fullmatch(sha):
                continue
            sampled[key] += 1
            path = f"/repos/{repo['name']}/commits/{sha}"
            try:
                pages = self.api.pages(path, ttl=30 * DAY)
                first = next(pages)
                if len(first["parents"]) > 1:
                    continue
                more_files = (file for page in pages for file in page["files"])
                quality, languages = file_quality([*first["files"], *more_files])
            except GitHubError as exc:
                if exc.status in (404, 409, 422):
                    continue
                raise
            self.record(repo, "commit", stamp, f"https://github.com/{repo['name']}/commit/{sha}",
                        quality=quality, languages=languages, subject=subject)
        self.coverage["distinct_commit_candidates"] = retained

    def older_owned_commits(self):
        cutoff = self.start - timedelta(days=1)
        for repo in sorted(self.meta.values(), key=lambda item: item["name"].lower()):
            if (repo["owner"].lower() != self.login.lower() or repo["fork"] or not repo["pushed_at"]
                    or not self.history <= utc_day(repo["pushed_at"]) <= cutoff or not repo["language"]):
                continue
            path = f"/repos/{repo['name']}/commits"
            try:
                commits = self.api.get(path, ttl=7 * DAY, author=self.login, per_page=5, until=f"{cutoff}T23:59:59Z")
                for item in commits:
                    stamp = item["commit"]["author"]["date"]
                    subject = item["commit"]["message"].split("\n", 1)[0]
                    if (not authored(item["author"], self.login) or ignored_commit(subject)
                            or not self.history <= utc_day(stamp) <= cutoff or not SHA.fullmatch(item["sha"])):
                        continue
                    detail = self.api.get(path + "/" + item["sha"], ttl=30 * DAY)
                    if len(detail["parents"]) > 1:
                        continue
                    quality, languages = file_quality(detail["files"])
                    if quality in {"implementation", "test", "build"}:
                        self.record(repo, "commit", stamp, f"https://github.com/{repo['name']}/commit/{item['sha']}",
                                    quality=quality, languages=languages, subject=subject[:300])
                        break
            except GitHubError as exc:
                if exc.status not in (404, 409, 422):
                    raise

    def releases(self, names):
        for name in sorted(names, key=str.lower):
            repo = self.repo(name)
            if not repo:
                continue
            for page in self.api.pages(f"/repos/{repo['name']}/releases", ttl=6 * HOUR):
                for item in page:
                    if not item["draft"] and item["published_at"] and authored(item["author"], self.login):
                        tag = quote(item["tag_name"], safe="/")
                        self.record(repo, "release", item["published_at"],
                                    f"https://github.com/{repo['name']}/releases/tag/{tag}",
                                    state="prerelease" if item["prerelease"] else "published")

    def collect(self):
        for page in self.api.pages(f"/users/{self.login}/repos", type="owner"):
            for repo in page:
                self.register(repo)
        self.graphql_reviews()
        release_repos = self.public_events()
        release_repos.update(repo["name"] for repo in self.meta.values() if not repo["fork"]
                             and repo["pushed_at"] and utc_day(repo["pushed_at"]) >= self.start
                             and repo["owner"].lower() == self.login.lower())
        self.work_items()
        self.commits()
        self.older_owned_commits()
        self.releases(release_repos)
        repositories = {repo["name"]: {key: value for key, value in repo.items() if key != "pushed_at"}
                        for repo in self.meta.values()}
        return dict(version=1, login=self.login, as_of=self.as_of.isoformat(), coverage=self.coverage,
                    repositories=repositories, events=sorted(self.events.values(), key=lambda item: (item["day"], item["url"])))
