"""GitHub transport. Credentials are used only for api.github.com."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = "https://api.github.com"


class GitHubError(RuntimeError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class SameHostRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith(BASE + "/"):
            raise GitHubError("GitHub redirected outside api.github.com")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def save(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as tmp:
        json.dump(data, tmp, ensure_ascii=False, indent=2, sort_keys=True)
        tmp.write("\n")
    Path(tmp.name).replace(path)


def auth_token():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token or not shutil.which("gh"):
        return token
    result = subprocess.run(
        ["gh", "auth", "token", "--hostname", "github.com"],
        capture_output=True, text=True, timeout=10, check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else None


class GitHub:
    def __init__(self, cache: Path, token=None, wait=60):
        self.cache = cache
        self.token = token
        self.wait = wait
        self.opener = build_opener(SameHostRedirect())

    def request(self, url, payload=None, *, ttl=0):
        if not url.startswith(BASE + "/"):
            raise GitHubError("Invalid GitHub API URL")
        method = "POST" if payload else "GET"
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "github-profile"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        key = hashlib.sha256(url.encode()).hexdigest()
        path = self.cache / (key + ".json")
        cached = None
        if method == "GET":
            if path.is_file():
                try:
                    cached = json.loads(path.read_text())
                except (OSError, ValueError):
                    pass
            if cached and time.time() - cached["at"] < ttl:
                return cached["data"], cached["link"]
            if cached and cached["etag"]:
                headers["If-None-Match"] = cached["etag"]
        else:
            headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode() if payload else None
        path_label = urlsplit(url).path
        for attempt in range(4):
            try:
                req = Request(url, data=data, headers=headers, method=method)
                with self.opener.open(req, timeout=25) as response:
                    result = json.load(response)
                    link = response.headers.get("Link", "")
                    record = dict(data=result, link=link, etag=response.headers.get("ETag"), at=time.time())
                    if method == "GET" and not (isinstance(result, dict) and (
                            result.get("incomplete_results") or result.get("private")
                            or result.get("visibility", "public") != "public")):
                        save(path, record)
                    return result, link
            except HTTPError as exc:
                if exc.code == 304 and cached:
                    save(path, dict(cached, at=time.time()))
                    return cached["data"], cached["link"]
                retry_after = exc.headers.get("Retry-After")
                exhausted = exc.headers.get("X-RateLimit-Remaining") == "0"
                secondary = exc.code == 403 and b"secondary rate limit" in exc.read(2048).lower()
                if exc.code == 429 or (exc.code == 403 and (exhausted or retry_after or secondary)):
                    reset = float(exc.headers.get("X-RateLimit-Reset", 0)) - time.time() + 1
                    delay = float(retry_after) if retry_after else (max(1, reset) if exhausted else 60)
                elif exc.code in (500, 502, 503, 504):
                    delay = 2 ** attempt
                else:
                    raise GitHubError(f"GitHub returned HTTP {exc.code} for {path_label}", exc.code) from None
                if delay > self.wait or attempt == 3:
                    raise GitHubError(f"GitHub HTTP {exc.code} for {path_label}, retry in {delay:.0f}s", exc.code) from None
            except (URLError, TimeoutError):
                if attempt == 3:
                    raise GitHubError(f"GitHub connection failed for {path_label}") from None
                delay = 2 ** attempt
            time.sleep(delay)
        raise AssertionError("Unreachable retry state")

    def get(self, path, *, ttl=0, **params):
        query = "?" + urlencode(params) if params else ""
        return self.request(BASE + path + query, ttl=ttl)[0]

    def pages(self, path, *, ttl=0, **params):
        url = BASE + path + "?" + urlencode(dict(per_page=100, **params))
        visited = set()
        while url:
            if url in visited:
                raise GitHubError("GitHub returned a repeated pagination link")
            visited.add(url)
            data, link = self.request(url, ttl=ttl)
            yield data
            match = re.search(r'<([^>]+)>;\s*rel="next"', link)
            url = match[1] if match else ""

    def search(self, resource, query, *, start=None, end=None, field="created", ttl=0):
        qualifier = f" {field}:{start}..{end}" if start else ""
        for attempt in range(3):
            sort = field if field in {"created", "updated", "comments", "author-date", "committer-date"} else "created"
            pages = self.pages("/search/" + resource, ttl=ttl, q=query + qualifier, sort=sort, order="desc")
            first = next(pages)
            if not first.get("incomplete_results"):
                break
            time.sleep(2 ** attempt)
        else:
            raise GitHubError("GitHub Search reported incomplete results")
        if first["total_count"] > 1000:
            if not start or start >= end:
                raise GitHubError("GitHub Search hit its 1,000-result limit within one day")
            from datetime import timedelta

            split = start + (end - start) // 2
            yield from self.search(resource, query, start=start, end=split, field=field, ttl=ttl)
            yield from self.search(resource, query, start=split + timedelta(days=1), end=end, field=field, ttl=ttl)
            return
        yield from first["items"]
        for page in pages:
            if page.get("incomplete_results"):
                raise GitHubError("GitHub Search returned an incomplete page")
            yield from page["items"]

    def graphql(self, query, **variables):
        data, _ = self.request(BASE + "/graphql", dict(query=query, variables=variables))
        if data.get("errors"):
            types = {error.get("type") for error in data["errors"]}
            unavailable = bool(types) and types <= {"FORBIDDEN", "INSUFFICIENT_SCOPES", "NOT_FOUND"}
            raise GitHubError("GitHub GraphQL returned errors", 403 if unavailable else None)
        return data["data"]
