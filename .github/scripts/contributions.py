"""Draw the real GitHub contribution calendar as blue SVGs (dark and light)."""
import json, os, sys, urllib.request
from datetime import date

LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {
    "dark": (["#161f2e", "#1d3f70", "#2f66b3", "#5590ec", "#a3cbff"], "#e6edf3", "#9aa7b4"),
    "light": (["#e9eef5", "#bcd4f4", "#7fabe8", "#3d76cd", "#174f9e"], "#1b2430", "#55616e"),
}
QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""


def fetch(user, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"u": user}}).encode(),
        {"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise SystemExit(data["errors"])
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def draw(cal, theme):
    colors, fg, muted = THEMES[theme]
    weeks, step, left, top = cal["weeks"], 15, 36, 66
    width, height = 846, 208
    total = cal["totalContributions"]
    out = [f'<text x="0" y="22" font-size="19" font-weight="600" fill="{fg}">{total:,} contributions in the last year</text>']
    last, last_x = None, -99
    for i, week in enumerate(weeks):
        d = date.fromisoformat(week["contributionDays"][0]["date"])
        x = left + i * step
        if d.month != last:
            # Skip a label that would touch the next one (partial first month).
            nxt = weeks[i + 2]["contributionDays"][0]["date"] if i + 2 < len(weeks) else None
            partial = i == 0 and nxt and date.fromisoformat(nxt).month != d.month
            if x - last_x >= 30 and not partial and i < len(weeks) - 1:
                out.append(f'<text x="{x}" y="{top - 10}" font-size="13" fill="{muted}">{d:%b}</text>')
                last_x = x
            last = d.month
        cells = ""
        for day in week["contributionDays"]:
            n = day["contributionCount"]
            c = colors[LEVELS.index(day["contributionLevel"])]
            cells += (f'<rect x="{x}" y="{top + day["weekday"] * step}" width="12" height="12" rx="2.5" fill="{c}">'
                      f'<title>{n} on {day["date"]}</title></rect>')
        out.append(f'<g class="w" style="animation-delay:{i * 0.028:.2f}s">{cells}</g>')
    for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        out.append(f'<text x="0" y="{top + row * step + 11}" font-size="13" fill="{muted}">{name}</text>')
    x = left + len(weeks) * step - 3
    y = top + 7 * step + 12
    out.append(f'<text x="{x - 122}" y="{y + 11}" font-size="13" fill="{muted}" text-anchor="end">Less</text>')
    for k, c in enumerate(colors):
        out.append(f'<rect x="{x - 114 + k * step}" y="{y}" width="12" height="12" rx="2.5" fill="{c}"/>')
    out.append(f'<text x="{x}" y="{y + 11}" font-size="13" fill="{muted}" text-anchor="end">More</text>')
    css = ("text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}"
           "@media (prefers-reduced-motion:no-preference){.w{animation:in .5s ease-out both}"
           "@keyframes in{from{opacity:0;transform:translateY(-8px)}}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">'
            f'<title>{total:,} contributions in the last year</title><style>{css}</style>{"".join(out)}</svg>')


if __name__ == "__main__":
    cal = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch(os.environ["GH_USER"], os.environ["GITHUB_TOKEN"])
    os.makedirs("dist", exist_ok=True)
    for theme in THEMES:
        with open(f"dist/contributions-{theme}.svg", "w", encoding="utf-8") as f:
            f.write(draw(cal, theme))
    print(cal["totalContributions"], "contributions,", len(cal["weeks"]), "weeks")
