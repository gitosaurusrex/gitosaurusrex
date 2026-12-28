import unittest

from public_projects import apply_descriptions, merge_projects


class BriefingTests(unittest.TestCase):
    def test_private_site_follows_alias_across_rebuilds_and_reordering(self):
        records = [["Archive", "Archive", None, "HTML"], ["Other", "Other", None, "Python"]]
        overrides = {
            "private/Archive": {
                "description": "Browse the records.",
                "link": {"label": "Explore", "url": "https://example.com/archive/"},
            }
        }
        apply_descriptions(records, overrides)
        rebuilt = merge_projects(records[::-1], [], "owner")
        other, archive = apply_descriptions(rebuilt, overrides)
        self.assertEqual(other, ["Other", "Other", None, "Python"])
        self.assertEqual(archive, ["Archive", "Archive", "Browse the records.", "HTML",
                                   None, "https://example.com/archive/", "Explore"])

    def test_custom_link_overrides_discovery_and_preserves_public_repository(self):
        project = ["Demo", "Demo", "About", "HTML", "demo", "https://old.example/", "Site"]
        link = {"url": "https://example.com/", "label": "Open"}
        apply_descriptions([project], {"demo": {"link": link}})
        self.assertEqual(project[2:], ["About", "HTML", "demo", "https://example.com/", "Open"])

    def test_invalid_curated_links_and_unknown_private_aliases_fail_build(self):
        for link in [{"url": "https://example.com/"},
                     {"url": "https://example.com/", "label": " "},
                     {"url": "javascript:alert(1)", "label": "Open"},
                     {"url": "https://user:secret@example.com", "label": "Open"}]:
            with self.subTest(link=link), self.assertRaises(ValueError):
                apply_descriptions([], {"demo": {"link": link}})
        with self.assertRaisesRegex(ValueError, "Unknown private project"):
            apply_descriptions([], {"private/Missing": "Unmatched alias"})

    def test_precedence_for_featured_discovered_and_private_records(self):
        curated = [["Featured", "Featured", "Cached About", "Python", "featured"],
                   ["Alias", "Alias", None, "Markdown"]]
        def metadata(name, about, ident):
            return {"name": name, "description": about, "private": False, "visibility": "public",
                    "owner": {"login": "owner"}, "id": ident, "created_at": "2026-11-30"}

        repositories = [metadata("featured", "Updated About", 1), metadata("new", "New About", 2),
                        metadata("empty", "  ", 3)]
        def briefings(overrides):
            rows = merge_projects(curated, repositories, "owner")
            return [r[2] for r in apply_descriptions(rows, overrides)]

        self.assertEqual(briefings({"FEATURED": " My briefing ", "private/02": "Alias briefing",
                                    "new": "Custom new", "empty": "   "}),
                         ["My briefing", "Alias briefing", "Custom new", None])
        self.assertEqual(briefings({"featured": "  "}), ["Updated About", None, "New About", None])

    def test_console_hides_atlas_and_links_directly_to_astro_rush(self):
        def repo(name, ident, *, private=False, homepage=None):
            return {"name": name, "description": name, "private": private,
                    "visibility": "private" if private else "public",
                    "owner": {"login": "owner"}, "id": ident,
                    "created_at": "2026-12-01", "homepage": homepage}

        demo = ["Early Warning Agent", "Project Early Warning Agent", None, "Python",
                "project-early-warning-agent", "https://mvp-atlas-demo.onrender.com/",
                "Demo · access required"]
        repositories = [repo("project-early-warning-agent", 1), repo("hello-world", 2, private=True),
                        repo("astro-rush", 3), repo("ATLAS", 4),
                        repo("other", 5, homepage="https://example.com/")]
        rows = merge_projects([demo], repositories, "owner")
        self.assertEqual([row[4] for row in rows],
                         ["project-early-warning-agent", "astro-rush", "other"])
        self.assertEqual(rows[0][5:], demo[5:])
        self.assertEqual(rows[1][5:], ["https://gitosaurusrex.github.io/astro-rush/", "Play Now"])
        self.assertEqual(rows[2][5:], ["https://example.com/", "Project site"])

    def test_console_links_directly_to_hustle_heights(self):
        repository = {"name": "hustle-heights", "description": "Life sim", "private": False,
                      "visibility": "public", "owner": {"login": "owner"}, "id": 6,
                      "created_at": "2026-12-15", "homepage": None}
        [row] = merge_projects([], [repository], "owner")
        self.assertEqual(row[5:], ["https://hustle-heights-alpha.vercel.app/", "Play Now"])
