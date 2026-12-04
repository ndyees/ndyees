import json
import os
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "ndyees")
TOKEN = os.environ["GITHUB_TOKEN"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        weeks {
          contributionDays {
            contributionCount
            weekday
          }
        }
      }
    }
  }
}
"""


def fetch_contributions():
    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "github-action-shooter",
        },
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def level_color(count):
    if count <= 0:
        return "#24283b"
    if count <= 2:
        return "#1f4e5f"
    if count <= 5:
        return "#3d59a1"
    if count <= 9:
        return "#7aa2f7"
    return "#bb9af7"


def build_svg(weeks):
    pad_x, pad_y = 24, 34
    cell, gap = 11, 3
    pitch = cell + gap
    num_cols = len(weeks)
    width = pad_x * 2 + num_cols * pitch - gap
    ship_y = pad_y + 7 * pitch + 28
    height = ship_y + 32

    grid = []
    active_cols = []
    total_targets = 0

    for c, week in enumerate(weeks):
        col_cells = {}
        for day in week["contributionDays"]:
            r = day["weekday"]
            cnt = day["contributionCount"]
            col_cells[r] = cnt
            if cnt > 0:
                total_targets += 1
        grid.append(col_cells)
        if any(v > 0 for v in col_cells.values()):
            active_cols.append(c)

    # Fallback jika kontribusi masih kosong
    if not active_cols:
        active_cols = [c for c in range(4, num_cols - 4, 6)]
        for c in active_cols:
            grid[c][3] = 5
            grid[c][4] = 8
        total_targets = len(active_cols) * 2

    step_s = 0.45
    reset_s = 1.6
    total_s = len(active_cols) * step_s + reset_s
    p_respawn_start = (total_s - reset_s * 0.55) / total_s * 100
    p_respawn_end = (total_s - reset_s * 0.1) / total_s * 100

    css = []
    ship_frames = []
    lasers_svg = []
    cells_svg = []

    first_x = pad_x + active_cols[0] * pitch + cell / 2
    ship_frames.append(f"0% {{ transform: translateX({first_x:.1f}px); }}")

    for idx, col in enumerate(active_cols):
        cx = pad_x + col * pitch + cell / 2
        t_arrive = idx * step_s
        t_hold = (idx + 0.72) * step_s
        p_arrive = t_arrive / total_s * 100
        p_hold = t_hold / total_s * 100
        ship_frames.append(f"{p_arrive:.3f}%, {p_hold:.3f}% {{ transform: translateX({cx:.1f}px); }}")

        active_rows = [r for r, cnt in grid[col].items() if cnt > 0]
        top_row = min(active_rows)
        top_y = pad_y + top_row * pitch
        travel = max(12, (ship_y - 12) - top_y)

        t_fire_start = (idx + 0.15) * step_s
        t_fire_end = (idx + 0.65) * step_s
        p_start = t_fire_start / total_s * 100
        p_end = t_fire_end / total_s * 100
        p_pre = max(0.0, p_start - 0.05)
        p_post = min(100.0, p_end + 0.05)

        lname = f"laser_{col}"
        css.append(
            f"@keyframes {lname} {{\n"
            f"  0%, {p_pre:.3f}% {{ opacity: 0; transform: translateY(0px); }}\n"
            f"  {p_start:.3f}% {{ opacity: 1; transform: translateY(0px); }}\n"
            f"  {p_end:.3f}% {{ opacity: 1; transform: translateY(-{travel}px); }}\n"
            f"  {p_post:.3f}%, 100% {{ opacity: 0; transform: translateY(-{travel}px); }}\n"
            f"}}"
        )
        lasers_svg.append(
            f'<rect x="{cx - 1.5:.1f}" y="{ship_y - 12}" width="3" height="12" rx="1.5" '
            f'fill="#f7768e" style="animation: {lname} {total_s:.2f}s linear infinite;" />'
        )

        for r in active_rows:
            cy = pad_y + r * pitch
            frac = max(0.0, min(1.0, ((ship_y - 12) - cy) / travel))
            t_hit = t_fire_start + frac * (t_fire_end - t_fire_start)
            p_hit = t_hit / total_s * 100
            p_before = max(0.01, p_hit - 0.08)
            p_gone = min(p_respawn_start - 0.05, p_hit + 0.35)
            orig = level_color(grid[col][r])
            cname = f"cell_{col}_{r}"
            css.append(
                f"@keyframes {cname} {{\n"
                f"  0%, {p_before:.3f}% {{ fill: {orig}; opacity: 1; }}\n"
                f"  {p_hit:.3f}% {{ fill: #f7768e; opacity: 1; }}\n"
                f"  {p_gone:.3f}%, {p_respawn_start:.3f}% {{ fill: #24283b; opacity: 0.35; }}\n"
                f"  {p_respawn_end:.3f}%, 100% {{ fill: {orig}; opacity: 1; }}\n"
                f"}}"
            )

    ship_frames.append(f"100% {{ transform: translateX({first_x:.1f}px); }}")
    css.append("@keyframes shipMove {\n  " + "\n  ".join(ship_frames) + "\n}")

    for c in range(num_cols):
        for r in range(7):
            cnt = grid[c].get(r, 0)
            x = pad_x + c * pitch
            y = pad_y + r * pitch
            color = level_color(cnt)
            if cnt > 0 and c in active_cols:
                cells_svg.append(
                    f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" '
                    f'fill="{color}" style="animation: cell_{c}_{r} {total_s:.2f}s linear infinite;" />'
                )
            else:
                cells_svg.append(
                    f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2.5" fill="{color}" />'
                )

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <style>
    .hud {{ font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, monospace; font-size: 11px; font-weight: 600; }}
    .ship {{ animation: shipMove {total_s:.2f}s linear infinite; }}
    {" ".join(css)}
  </style>
  <rect width="100%" height="100%" rx="12" fill="#1a1b26" stroke="#292e42" stroke-width="1" />
  <text x="{pad_x}" y="21" class="hud" fill="#7aa2f7">CONTRIBUTION DEFENSE // @{USERNAME}</text>
  <text x="{width - pad_x}" y="21" text-anchor="end" class="hud" fill="#9ece6a">ACTIVE TARGETS: {total_targets}</text>
  {"".join(cells_svg)}
  {"".join(lasers_svg)}
  <g class="ship">
    <polygon points="0,{ship_y - 10} -11,{ship_y + 8} -4,{ship_y + 5} 0,{ship_y + 9} 4,{ship_y + 5} 11,{ship_y + 8}" fill="#7aa2f7" />
    <polygon points="0,{ship_y - 6} -4,{ship_y + 3} 4,{ship_y + 3}" fill="#7dcfff" />
    <rect x="-2" y="{ship_y + 9}" width="4" height="5" rx="2" fill="#f7768e" />
  </g>
</svg>'''
    return svg


if __name__ == "__main__":
    weeks = fetch_contributions()
    os.makedirs("assets", exist_ok=True)
    with open("assets/contribution-shooter.svg", "w", encoding="utf-8") as f:
        f.write(build_svg(weeks))
