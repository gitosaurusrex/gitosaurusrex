"""Merge public repository metadata into the numbered console registry."""
import re
from urllib.parse import quote, urlsplit

from telemetry import api

# Console-only exclusions leave the repositories and existing deployments alone.
HIDDEN_REPOSITORIES = {"atlas"}
PROJECT_LINK_OVERRIDES = {
    "astro-rush": ("https://gitosaurusrex.github.io/astro-rush/", "Play Now"),
    "hustle-heights": ("https://hustle-heights-alpha.vercel.app/", "Play Now"),
}


def repository_slug(project):
    # A private record may have a public website in slots 5 and 6.
    return project[4] if len(project) > 4 else None


def valid_site(url):
    try:
        parsed = urlsplit(url)
        return (parsed.scheme in {"http", "https"} and bool(parsed.hostname)
                and parsed.username is None and not any(c.isspace() for c in url))
    except ValueError:
        return False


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
        slug = repository_slug(record)
        if not slug:
            result.append(record.copy())
            continue
        repo = public.pop(slug.casefold(), None)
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
        # Ignore malformed free-form homepages from GitHub.
        if valid_site(homepage):
            record.extend([homepage, link_label])
        result.append(record)
    return result


def parse_briefing(key, value):
    """Accept plain text or a description with a curated website link."""
    if isinstance(value, str):
        return value.strip(), None
    if not isinstance(value, dict) or not value or value.keys() - {"description", "link"}:
        raise ValueError(f"{key}: expected a description or a project link.")
    description = value.get("description", "")
    if not isinstance(description, str):
        raise ValueError(f"{key}: description must be text.")
    if "link" not in value:
        return description.strip(), None
    link = value["link"]
    if not isinstance(link, dict) or link.keys() != {"url", "label"}:
        raise ValueError(f"{key}: link requires a URL and a label.")
    url, label = link["url"], link["label"]
    if not isinstance(label, str) or not label.strip():
        raise ValueError(f"{key}: link label must be nonempty text.")
    if not isinstance(url, str) or not valid_site(url.strip()):
        raise ValueError(f"{key}: expected an HTTP or HTTPS link without credentials.")
    return description.strip(), (url.strip(), label.strip())


def apply_descriptions(projects, overrides):
    if not isinstance(overrides, dict):
        raise ValueError("project-descriptions.json must map project keys to briefings.")
    briefings = {key.casefold(): parse_briefing(key, value) for key, value in overrides.items()}
    # Catch renamed or mistyped private aliases before deploying a missing briefing.
    aliases = {"private/" + p[0].casefold() for p in projects if p and not repository_slug(p)}
    for key in briefings:
        if key.startswith("private/") and not key.removeprefix("private/").isdigit() and key not in aliases:
            raise ValueError(f"Unknown private project in project-descriptions.json: {key}")
    for number, project in enumerate(projects, 1):
        if project is None:
            continue
        slug = repository_slug(project)
        key = slug.casefold() if slug else "private/" + project[0].casefold()
        if not slug and key not in briefings:
            key = f"private/{number:02d}"  # Existing numbered descriptions.
        description, link = briefings.get(key, ("", None))
        about = (project[2] or "").strip() if slug else ""
        project[2] = description or about or None
        if link:
            project[4:] = [slug, *link]
    return projects


def discover(curated, owner):
    repositories = api(f"users/{quote(owner, safe='')}/repos?type=owner&per_page=100", pages=True)
    return merge_projects(curated, repositories, owner)
