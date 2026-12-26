"""Generate a static GitHub statistics card from public GitHub API data."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET

QUERY = """query($login: String!) {
  user(login: $login) {
    name
    repositoriesContributedTo(first: 1, includeUserRepositories: false,
      privacy: PUBLIC, contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) {
      totalCount
    }
  }
}"""

ROWS = (
    ("stars", "Total Stars Earned", "M8 1.5 10 5.5l4.5.6-3.2 3.2.8 4.5L8 11.7l-4.1 2.1.8-4.5L1.5 6.1 6 5.5 8 1.5Z"),
    ("commits", "Total Commits", "M1 8h3.5m7 0H15 M8 4.5a3.5 3.5 0 1 1 0 7 3.5 3.5 0 0 1 0-7Z"),
    ("prs", "Total PRs", "M5 4v8m6-8v4q0 3-3 3M5 2a2 2 0 1 1 0 4 2 2 0 0 1 0-4Zm0 10a2 2 0 1 1 0 4 2 2 0 0 1 0-4ZM11 2a2 2 0 1 1 0 4 2 2 0 0 1 0-4Z"),
    ("issues", "Total Issues", "M8 1.5a6.5 6.5 0 1 1 0 13 6.5 6.5 0 0 1 0-13Zm0 3.3v3.5m0 2.9v.3"),
    ("contribs", "Repositories contributed to", "M3 2h10v10H3ZM3 12a2 2 0 0 1 2-2h8M6 12v3l2-1 2 1v-3"),
)


def api(endpoint, *args):
    """Use gh's existing auth; never read, show, or save its token."""
    result = subprocess.run(["gh", "api", endpoint, *args], check=True,
                            capture_output=True, text=True, timeout=90)
    return json.loads(result.stdout)


def nonnegative(value):
    if type(value) is not int or value < 0:
        raise ValueError("GitHub returned an invalid count")
    return value


def search_count(endpoint, query):
    response = api(endpoint, "--method", "GET", "-f", f"q={query}", "-F", "per_page=1")
    if response.get("incomplete_results") is not False:
        raise RuntimeError("GitHub search is incomplete; retaining the previous card")
    return nonnegative(response["total_count"])


def collect(login):
    # Explicitly public-only queries; do not display private repo activity.
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", login):
        raise ValueError("Invalid GitHub login")
    response = api("graphql", "-f", f"query={QUERY}", "-f", f"login={login}")
    user = response["data"]["user"]
    if response.get("errors") or not user:
        raise RuntimeError("GitHub profile query failed")
    pages = api(f"users/{login}/repos?per_page=100&type=owner", "--paginate", "--slurp")
    stars = sum(nonnegative(repo["stargazers_count"]) for page in pages for repo in page
                if repo.get("private") is False)
    return user.get("name") or login, {
        "stars": stars,
        "commits": search_count("search/commits", f"author:{login} is:public"),
        "prs": search_count("search/issues", f"is:pr author:{login} is:public"),
        "issues": search_count("search/issues", f"is:issue author:{login} is:public"),
        "contribs": nonnegative(user["repositoriesContributedTo"]["totalCount"]),
    }


def render(name, stats):
    title = escape(f"{name}'s GitHub Stats")
    description = escape("Public GitHub data. " + "; ".join(
        f"{label}: {nonnegative(stats[key]):,}" for key, label, _ in ROWS))
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="467" height="195" viewBox="0 0 467 195" role="img" aria-labelledby="title desc">',
        f'  <title id="title">{title}</title>',
        f'  <desc id="desc">{description}</desc>',
        '  <rect width="467" height="195" rx="5" fill="#14001F"/>',
        '  <g font-family="Segoe UI, Ubuntu, Arial, sans-serif">',
        f'    <text x="25" y="35" fill="#E879F9" font-size="18" font-weight="700">{title}</text>',
        '    <text x="442" y="34" fill="#E9A8FF" font-size="10" font-weight="600" text-anchor="end">PUBLIC</text>',
    ]
    for index, (key, label, icon) in enumerate(ROWS):
        y = 67 + 25 * index
        lines.extend([
            f'    <path transform="translate(25 {y - 13})" d="{icon}" fill="none" stroke="#D946EF" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>',
            f'    <text x="50" y="{y}" fill="#E9A8FF" font-size="14" font-weight="600">{escape(label)}:</text>',
            f'    <text x="442" y="{y}" fill="#E9A8FF" font-size="14" font-weight="600" text-anchor="end" data-testid="{key}">{stats[key]:,}</text>',
        ])
    lines.extend(["  </g>", "</svg>", ""])
    svg = "\n".join(lines)
    ET.fromstring(svg)
    return svg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("login")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    name, stats = collect(args.login)
    svg = render(name, stats)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_suffix(".svg.tmp")
    tmp.write_text(svg, encoding="utf-8")
    tmp.replace(args.output)
    print(f"Updated {args.output}: {stats['prs']} public PRs, {stats['commits']} public commits")


if __name__ == "__main__":
    main()
