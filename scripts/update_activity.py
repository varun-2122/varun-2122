#!/usr/bin/env python3
"""
Fetch the last 5 public GitHub events for a user and update the
<!--ACTIVITY-START--> ... <!--ACTIVITY-END--> block in README.md.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

START_MARKER = "<!--ACTIVITY-START-->"
END_MARKER = "<!--ACTIVITY-END-->"


def fetch_events(username: str, token: str | None) -> list[dict[str, Any]]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-activity-updater",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(
        f"https://api.github.com/users/{username}/events/public?per_page=30",
        headers=headers,
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data if isinstance(data, list) else []
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub API error {exc.code}: {detail}") from exc


def format_event(event: dict[str, Any]) -> str | None:
    etype = event.get("type", "")
    repo = event.get("repo", {}).get("name", "")
    repo_url = f"https://github.com/{repo}"
    payload = event.get("payload", {})
    date_str = (event.get("created_at") or "")[:10]
    prefix = f"`{date_str}` · " if date_str else ""

    if etype == "PushEvent":
        commits = payload.get("size") or len(payload.get("commits", []))
        branch = (payload.get("ref") or "").replace("refs/heads/", "") or "main"
        head = payload.get("head") or ""
        if commits:
            noun = "commit" if commits == 1 else "commits"
            return f"- {prefix}Pushed {commits} {noun} to `{branch}` in [{repo}]({repo_url})"
        if head:
            short_sha = head[:7]
            return f"- {prefix}Pushed [`{short_sha}`]({repo_url}/commit/{head}) to `{branch}` in [{repo}]({repo_url})"
        return f"- {prefix}Pushed updates to `{branch}` in [{repo}]({repo_url})"

    if etype == "PullRequestEvent":
        action = payload.get("action", "updated")
        pr = payload.get("pull_request", {})
        num = pr.get("number") or payload.get("number")
        pr_url = pr.get("html_url") or f"{repo_url}/pull/{num}"
        return f"- {prefix}{action.capitalize()} PR [#{num}]({pr_url}) in [{repo}]({repo_url})"

    if etype == "IssuesEvent":
        action = payload.get("action", "updated")
        issue = payload.get("issue", {})
        num = issue.get("number")
        issue_url = issue.get("html_url") or f"{repo_url}/issues/{num}"
        return f"- {prefix}{action.capitalize()} issue [#{num}]({issue_url}) in [{repo}]({repo_url})"

    if etype == "IssueCommentEvent":
        issue = payload.get("issue", {})
        num = issue.get("number")
        comment_url = payload.get("comment", {}).get("html_url") or issue.get("html_url") or repo_url
        return f"- {prefix}Commented on [#{num}]({comment_url}) in [{repo}]({repo_url})"

    if etype == "CreateEvent":
        ref_type = payload.get("ref_type", "repository")
        ref = payload.get("ref")
        if ref_type == "repository":
            return f"- {prefix}Created repository [{repo}]({repo_url})"
        return f"- {prefix}Created {ref_type} `{ref}` in [{repo}]({repo_url})"

    if etype == "ReleaseEvent":
        tag = payload.get("release", {}).get("tag_name", "release")
        rel_url = payload.get("release", {}).get("html_url") or repo_url
        return f"- {prefix}Published release [{tag}]({rel_url}) in [{repo}]({repo_url})"

    if etype == "ForkEvent":
        return f"- {prefix}Forked [{repo}]({repo_url})"

    if etype == "WatchEvent":
        return f"- {prefix}Starred [{repo}]({repo_url})"

    if etype == "PublicEvent":
        return f"- {prefix}Open-sourced [{repo}]({repo_url})"

    return None


def build_block(events: list[dict[str, Any]], limit: int = 5) -> str:
    lines: list[str] = []
    for ev in events:
        formatted = format_event(ev)
        if formatted:
            lines.append(formatted)
        if len(lines) >= limit:
            break

    if not lines:
        lines = ["- No recent public activity found yet."]

    return "\n".join(lines)


def update_readme(readme_path: Path, block: str) -> bool:
    content = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        flags=re.DOTALL,
    )
    if not pattern.search(content):
        raise ValueError(f"Markers {START_MARKER} ... {END_MARKER} not found in {readme_path}")

    replacement = f"{START_MARKER}\n{block}\n{END_MARKER}"
    updated = pattern.sub(replacement, content, count=1)
    if updated == content:
        return False

    readme_path.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Update recent GitHub activity in README.md.")
    parser.add_argument("--username", default=os.environ.get("GITHUB_USERNAME", "varun-2122"))
    parser.add_argument("--readme", default="README.md")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()

    events = fetch_events(args.username, os.environ.get("GITHUB_TOKEN"))
    block = build_block(events, limit=args.limit)
    changed = update_readme(Path(args.readme), block)
    print(f"Updated {args.readme}: changed={changed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
