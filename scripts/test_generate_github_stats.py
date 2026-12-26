import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET
import generate_github_stats as stats


class StatsTests(unittest.TestCase):
    def test_public_counts_and_private_repo_exclusion(self):
        profile = {"data": {"user": {"name": "Manas", "repositoriesContributedTo": {"totalCount": 20}}}}
        pages = [[{"private": False, "stargazers_count": 3}, {"private": True, "stargazers_count": 999}],
                 [{"private": False, "stargazers_count": 2}]]
        with patch.object(stats, "api", side_effect=[profile, pages,
                {"incomplete_results": False, "total_count": 233},
                {"incomplete_results": False, "total_count": 51},
                {"incomplete_results": False, "total_count": 7}]) as api:
            name, data = stats.collect("StillnWater")
        self.assertEqual(name, "Manas")
        self.assertEqual(data, {"stars": 5, "commits": 233, "prs": 51, "issues": 7, "contribs": 20})
        for call in api.call_args_list[2:]:
            self.assertTrue(any("is:public" in str(arg) for arg in call.args))
        self.assertIn("privacy: PUBLIC", stats.QUERY)

    def test_incomplete_search_fails(self):
        with patch.object(stats, "api", return_value={"incomplete_results": True, "total_count": 0}):
            with self.assertRaises(RuntimeError):
                stats.search_count("search/issues", "is:pr is:public")

    def test_invalid_counts_fail(self):
        for value in (None, True, -1, "51"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    stats.nonnegative(value)

    def test_svg_is_accessible_safe_and_stable(self):
        data = {"stars": 0, "commits": 233, "prs": 51, "issues": 7, "contribs": 20}
        svg = stats.render('A & <B>', data)
        root = ET.fromstring(svg)
        ns = {"svg": "http://www.w3.org/2000/svg"}
        self.assertEqual(root.find("svg:title", ns).text, "A & <B>'s GitHub Stats")
        self.assertEqual(root.find(".//svg:text[@data-testid='prs']", ns).text, "51")
        self.assertEqual(root.attrib["viewBox"], "0 0 467 195")
        self.assertNotIn("<script", svg)
        self.assertNotIn("href=", svg)
        self.assertEqual(svg, stats.render('A & <B>', data))


if __name__ == "__main__":
    unittest.main()
