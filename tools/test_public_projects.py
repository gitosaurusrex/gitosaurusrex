import unittest

from public_projects import apply_descriptions, merge_projects


class BriefingTests(unittest.TestCase):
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
