"""Collect aggregate language bytes and weekly authored commits for the console."""
import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
from urllib.parse import quote, urlencode


def api(endpoint, *, pages=False, allow_empty=False):
    command = ["gh", "api"]
    if pages:
        command.extend(["--paginate", "--slurp"])
    result = subprocess.run(command + [endpoint], capture_output=True)
    if result.returncode:
        if allow_empty and b"Git Repository is empty" in result.stdout + result.stderr:
            return []
        # gh errors may contain private repository names or request URLs.
        raise RuntimeError("GitHub API request failed. Check token access, expiry and rate limits.")
    payload = json.loads(result.stdout)
    return [entry for page in payload for entry in page] if pages else payload


def collect(owner):
    if api("user")["login"].lower() != owner.lower():
        raise ValueError("The telemetry token must belong to the profile owner.")
    repos = api("user/repos?affiliation=owner&visibility=all&per_page=100", pages=True)
    repos = [r for r in repos if r["owner"]["login"].lower() == owner.lower()]
    if not any(r["private"] for r in repos):
        raise ValueError("Private repositories are unavailable. Keeping the last good snapshot.")
    now = datetime.now(timezone.utc)
    through = now.date() - timedelta(days=1)
    first = through - timedelta(weeks=11, days=through.weekday())
    query = urlencode({"author":owner, "since":first.isoformat()+"T00:00:00Z",
                       "until":through.isoformat()+"T23:59:59Z", "per_page":100})
    languages = Counter()
    weeks = [0] * 12
    seen = set()
    for repo in repos:
        base = "repos/" + quote(repo["full_name"], safe="/")
        languages.update(api(base + "/languages"))
        # The endpoint defaults to the repository's default branch.
        for commit in api(base + "/commits?" + query, pages=True, allow_empty=True):
            if commit["sha"] in seen:
                continue
            day = date.fromisoformat(commit["commit"]["committer"]["date"][:10])
            if first <= day <= through:
                seen.add(commit["sha"])
                weeks[(day-first).days//7] += 1
    if not languages:
        raise ValueError("No language bytes returned.")
    return {"updatedAt":now.isoformat(timespec="seconds"), "through":through.isoformat(),
            "repositories":len(repos), "languages":dict(languages.most_common()),
            "weeks":[[(first+timedelta(weeks=i)).isoformat(),n] for i,n in enumerate(weeks)]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--owner", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    snapshot = collect(args.owner)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    tmp = args.output.with_suffix(".tmp")
    tmp.write_text(json.dumps(snapshot, indent=2)+"\n", encoding="utf-8")
    tmp.replace(args.output)
    print(f"Collected {snapshot['repositories']} repositories and 12 weekly buckets.")
