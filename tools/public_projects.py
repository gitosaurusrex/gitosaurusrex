"""Merge public repository metadata into the numbered console registry."""
import re
from urllib.parse import quote, urlsplit

from telemetry import api


def merge_projects(curated, repositories, owner):
    public = {
        repo["name"].casefold(): repo for repo in repositories
        if repo.get("visibility") == "public" and repo.get("private") is False
        and repo["owner"]["login"].casefold() == owner.casefold()
        and repo["name"].casefold() != owner.casefold()
    }
    result = []
    for record in curated:
        # A missing public repository leaves its key vacant. The private
        # aliases and their bookmarked key numbers stay in their original slots.
        if len(record) > 4 and not public.pop(record[4].casefold(), None):
            result.append(None)
        else:
            result.append(record)
    for repo in sorted(public.values(), key=lambda r: (r["created_at"], r["id"])):
        slug = repo["name"]
        label = re.sub(r"[-_]+", " ", slug).strip() or slug
        record = [label, label, repo.get("description") or "No repository description provided.",
                  repo.get("language") or "Language not reported by GitHub.", slug]
        homepage = (repo.get("homepage") or "").strip()
        try:
            url = urlsplit(homepage)
            if url.scheme in {"http", "https"} and url.hostname and not (url.username or url.password):
                record.extend([homepage, "Project site"])
        except ValueError:
            pass  # GitHub accepts free-form values in its homepage field.
        result.append(record)
    return result


def discover(curated, owner):
    repositories = api(f"users/{quote(owner, safe='')}/repos?type=owner&per_page=100", pages=True)
    return merge_projects(curated, repositories, owner)
