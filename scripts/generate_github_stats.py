"""Generate a static GitHub statistics card from public GitHub API data."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from overview import render

QUERY = """query($login: String!) {
  user(login: $login) {
    name
    contributionsCollection {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
    repositoriesContributedTo(first: 1, includeUserRepositories: false,
      privacy: PUBLIC, contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]) {
      totalCount
    }
  }
}"""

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
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    calendar = {day["date"]: nonnegative(day["contributionCount"])
                for week in weeks for day in week["contributionDays"]}
    return user.get("name") or login, {
        "stars": stars,
        "days": [calendar[d] for d in sorted(calendar)[-365:]],
        "repos": sum(repo.get("private") is False for page in pages for repo in page),
        "merged": search_count("search/issues", f"is:pr author:{login} is:public is:merged"),
        "open_prs": search_count("search/issues", f"is:pr author:{login} is:public is:open"),
        "open_issues": search_count("search/issues", f"is:issue author:{login} is:public is:open"),
        "reviews": search_count("search/issues", f"is:pr reviewed-by:{login} is:public"),
        "commits": search_count("search/commits", f"author:{login} is:public"),
        "prs": search_count("search/issues", f"is:pr author:{login} is:public"),
        "issues": search_count("search/issues", f"is:issue author:{login} is:public"),
        "contribs": nonnegative(user["repositoriesContributedTo"]["totalCount"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("login")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    name, stats = collect(args.login)
    from rpg import update
    update(stats, args.login, api)
    svg = render(name, stats)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.output.with_suffix(".svg.tmp")
    tmp.write_text(svg, encoding="utf-8")
    tmp.replace(args.output)
    print(f"Updated {args.output}: {stats['prs']} public PRs, {stats['commits']} public commits")


if __name__ == "__main__":
    main()

