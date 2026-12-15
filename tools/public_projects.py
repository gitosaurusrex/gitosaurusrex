"""Merge public repository metadata into the numbered console registry."""
import re
from urllib.parse import quote, urlsplit

from telemetry import api

# Console-only exclusions leave the repositories and existing deployments alone.
HIDDEN_REPOSITORIES = {"atlas"}
PROJECT_LINK_OVERRIDES = {
    "astro-rush": ("https://gitosaurusrex.github.io/astro-rush/", "Play Now"),
    "hustle-heights": ("https://gitosaurusrex.github.io/hustle-heights/", "Play Now"),
}


def merge_projects(curated, repositories, owner):
    public = {
        repo["name"].casefold(): repo for repo in repositories
        if repo.get("visibility") == "public" and repo.get("private") is False
        and repo["owner"]["login"].casefold() == owner.casefold()
        and repo["name"].casefold() not in HIDDEN_REPOSITORIES | {owner.casefold()}
    }
    result = []
    for record in curated:
        # A missing public repository leaves its key vacant. The private
        # aliases and their bookmarked key numbers stay in their original slots.
        if len(record) == 4:
            result.append(record.copy())
            continue
        repo = public.pop(record[4].casefold(), None)
        if repo is None:
            result.append(None)
            continue
        featured = record.copy()
        featured[2] = repo.get("description")
        result.append(featured)
    for repo in sorted(public.values(), key=lambda r: (r["created_at"], r["id"])):
        slug = repo["name"]
        label = re.sub(r"[-_]+", " ", slug).strip() or slug
        record = [label, label, repo.get("description"),
                  repo.get("language") or "Language not reported by GitHub.", slug]
        link = PROJECT_LINK_OVERRIDES.get(slug.casefold())
        homepage, link_label = link or ((repo.get("homepage") or "").strip(), "Project site")
        try:
            url = urlsplit(homepage)
            if url.scheme in {"http", "https"} and url.hostname and not (url.username or url.password):
                record.extend([homepage, link_label])
        except ValueError:
            pass  # GitHub accepts free-form values in its homepage field.
        result.append(record)
    return result


def apply_descriptions(projects, overrides):
    if not isinstance(overrides, dict) or not all(isinstance(v, str) for v in overrides.values()):
        raise ValueError("project-descriptions.json must map project keys to text.")
    descriptions = {key.casefold(): value.strip() for key, value in overrides.items()}
    for number, project in enumerate(projects, 1):
        if project is None:
            continue
        public = len(project) > 4
        key = project[4].casefold() if public else f"private/{number:02d}"
        about = (project[2] or "").strip() if public else ""
        project[2] = descriptions.get(key) or about or None
    return projects


def discover(curated, owner):
    repositories = api(f"users/{quote(owner, safe='')}/repos?type=owner&per_page=100", pages=True)
    return merge_projects(curated, repositories, owner)
