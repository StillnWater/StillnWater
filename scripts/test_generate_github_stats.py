import unittest
from overview import streaks
from unittest.mock import patch
from xml.etree import ElementTree as ET
import generate_github_stats as stats


class StatsTests(unittest.TestCase):
    def test_public_counts_and_private_repo_exclusion(self):
        profile = {"data": {"user": {"name": "Manas", "repositoriesContributedTo": {"totalCount": 20}}}}
        profile["data"]["user"]["contributionsCollection"] = {
            "contributionCalendar": {"weeks": [{"contributionDays": [
                {"date": f"{j:03}", "contributionCount": 1} for j in range(365)]}]}}
        pages = [[{"private": False, "stargazers_count": 3}, {"private": True, "stargazers_count": 999}],
                 [{"private": False, "stargazers_count": 2}]]
        with patch.object(stats, "api", side_effect=[profile, pages, *[{"incomplete_results": False, "total_count": 2}] * 4,
                {"incomplete_results": False, "total_count": 233},
                {"incomplete_results": False, "total_count": 51},
                {"incomplete_results": False, "total_count": 7}]) as api:
            name, data = stats.collect("StillnWater")
        self.assertEqual(name, "Manas")
        self.assertEqual(data, {"days": [1]*365, "repos": 2, "merged": 2, "open_prs": 2, "open_issues": 2, "reviews": 2, "stars": 5, "commits": 233, "prs": 51, "issues": 7, "contribs": 20})
        for call in api.call_args_list[2:]:
            self.assertTrue(any("is:public" in str(arg) for arg in call.args))
        self.assertIn("privacy: PUBLIC", stats.QUERY)

    def test_incomplete_search_fails(self):
        with patch.object(stats, "api", return_value={"incomplete_results": True, "total_count": 0}):
            with self.assertRaises(RuntimeError):
                stats.search_count("search/issues", "is:pr is:public")

    def test_empty_and_inconsistent(self):
        data = dict.fromkeys("stars commits prs issues contribs repos merged open_prs open_issues reviews".split(), 0)
        data["days"] = [0]*365
        self.assertIn("—", stats.render("User", data))
        data["merged"] = 1
        with self.assertRaises(ValueError):
            stats.render("User", data)

    def test_streaks(self):
        self.assertEqual(streaks([0]*362+[1, 2, 0]), (2, 2))
        self.assertEqual(streaks([0]*362+[1, 0, 0]), (1, 0))
        self.assertEqual(streaks([1]*365), (365, 365))
        with self.assertRaises(ValueError):
            streaks([1]*100)

    def test_invalid_counts_fail(self):
        for value in (None, True, -1, "51"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    stats.nonnegative(value)

    def test_svg_is_accessible_safe_and_stable(self):
        data = {"days": [0]*365, "repos": 1, "merged": 30, "open_prs": 2, "open_issues": 1, "reviews": 1, "stars": 0, "commits": 233, "prs": 51, "issues": 7, "contribs": 20}
        svg = stats.render('A & <B>', data)
        root = ET.fromstring(svg)
        ns = {"svg": "http://www.w3.org/2000/svg"}
        self.assertEqual(root.find("svg:title", ns).text, "A & <B>'s GitHub Stats")
        self.assertEqual(root.find(".//svg:path[@data-testid='prs']", ns).get("aria-label"), "51")
        self.assertEqual(root.attrib["viewBox"], "0 0 960 356")
        self.assertNotIn("<text", svg)
        self.assertNotIn("<script", svg)
        self.assertNotIn("href=", svg)
        self.assertEqual(svg, stats.render('A & <B>', data))


class StreakCardTests(unittest.TestCase):
    def test_pixel_card(self):
        from pixel_streak import render_streak
        fields = ['1,234', 'Total Contributions', 'Aug 26, 2025 - Present',
                  '8', 'Current Streak', 'Dec 24 - Dec 31',
                  '10', 'Longest Streak', 'Dec 22 - Dec 31']
        source = ('<svg xmlns="http://www.w3.org/2000/svg">' +
                  ''.join(f'<text>{v}</text>' for v in fields) + '</svg>').encode()
        card = render_streak(source)
        ET.fromstring(card)
        self.assertNotIn('<text', card)
        for field in fields:
            self.assertIn(f'aria-label="{field}"', card)
        for bad in (b'<svg/>', source.replace(b'1,234', b'Error')):
            with self.assertRaises(ValueError):
                render_streak(bad)


if __name__ == "__main__":
    unittest.main()
