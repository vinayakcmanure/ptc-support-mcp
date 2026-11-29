"""Offline unit tests for ptc-support-mcp.

These tests use only synthetic data. They never launch a browser, never
contact PTC and need no credentials. Run from the project root:

    python -m unittest discover -s tests -v
"""

import asyncio
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import server  # noqa: E402


class ExtractSectionsTests(unittest.TestCase):
    def test_splits_named_sections_after_title(self):
        text = "\n".join(
            [
                "Site navigation",
                "Example Title",
                "Applies To",
                "Product X 1.0 to 2.0",
                "Description",
                "Synthetic description line.",
                "Cause",
                "Synthetic cause line.",
                "Resolution",
                "Synthetic resolution line.",
                "Knowledgebase Search",
                "Footer text that must be ignored",
            ]
        )

        sections = server._extract_sections(text, "Example Title")

        self.assertEqual(sections["Applies To"], "Product X 1.0 to 2.0")
        self.assertEqual(sections["Description"], "Synthetic description line.")
        self.assertEqual(sections["Cause"], "Synthetic cause line.")
        self.assertEqual(sections["Resolution"], "Synthetic resolution line.")
        self.assertNotIn("Footer", "".join(sections.values()))

    def test_missing_sections_are_absent(self):
        self.assertEqual(server._extract_sections("nothing here", ""), {})


class DedupeResultsTests(unittest.TestCase):
    def test_dedupes_strips_prefix_and_limits(self):
        raw = [
            ["CS111111 - First title", "https://example.invalid/support/article/CS111111"],
            ["duplicate", "https://example.invalid/support/article/cs111111"],
            ["Second title", "https://example.invalid/support/article/CS222222"],
            ["Third title", "https://example.invalid/support/article/CS333333"],
            ["not an article", "https://example.invalid/other"],
        ]

        results = server._dedupe_results(raw, max_results=2)

        self.assertEqual([r["article"] for r in results], ["CS111111", "CS222222"])
        self.assertEqual(results[0]["title"], "First title")
        self.assertTrue(results[0]["url"].endswith("/CS111111"))


class LoginDetectionTests(unittest.TestCase):
    def test_detects_login_like_urls(self):
        self.assertTrue(server._looks_like_login("https://example.invalid/oidc/authorize"))
        self.assertTrue(server._looks_like_login("https://example.invalid/Sign-In"))

    def test_ignores_normal_urls(self):
        self.assertFalse(server._looks_like_login("https://www.ptc.com/en/support/search"))


class ToolInputValidationTests(unittest.TestCase):
    """Validation paths return before any browser is launched."""

    def test_search_rejects_empty_query(self):
        result = asyncio.run(server.search_ptc_kb("   "))
        self.assertIn("error", result)

    def test_article_rejects_bad_id(self):
        result = asyncio.run(server.get_ptc_article("not-an-id"))
        self.assertIn("error", result)

    def test_diagnose_rejects_empty_text(self):
        result = asyncio.run(server.diagnose_windchill_error("  "))
        self.assertIn("error", result)


class DiagnoseQueryTests(unittest.TestCase):
    def test_builds_specific_to_broad_queries(self):
        trace = (
            "wt.pds.AdvancedQueryAccessException: Query failed\n"
            "    at wt.example.Demo(Demo.java:10)"
        )

        fake = AsyncMock(return_value={"query": "", "results": []})

        with patch.object(server, "search_ptc_kb", fake):
            result = asyncio.run(
                server.diagnose_windchill_error(trace, windchill_version="13.0")
            )

        tried = result["queries_tried"]

        self.assertEqual(
            tried[0], "Windchill 13.0 AdvancedQueryAccessException Query failed"
        )
        self.assertIn("Windchill AdvancedQueryAccessException", tried)
        self.assertEqual(fake.await_count, len(tried))


if __name__ == "__main__":
    unittest.main()
