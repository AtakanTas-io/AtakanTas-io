#!/usr/bin/env python3
"""Generate a live Cyberpunk Telemetry HUD SVG from AtakanTas-io public GitHub data.

Uses Python standard library only so GitHub Actions runs in < 2 seconds with zero pip installs.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "AtakanTas-io")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = Path(os.environ.get("TELEMETRY_OUT", "dist/cyber-telemetry.svg"))


def api_get(url: str) -> object | None:
    headers = {
        "User-Agent": "AtakanTas-io-Telemetry-Bot",
        "Accept": "application/vnd.github+json",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"[warn] Failed GET {url}: {exc}", file=sys.stderr)
        return None


def fetch_leetcode_metrics() -> dict[str, int]:
    tree_data = api_get(f"https://api.github.com/repos/{USERNAME}/LeetCode-Solutions/git/trees/main?recursive=1")
    problems: dict[str, set[str]] = {}
    if isinstance(tree_data, dict):
        for item in tree_data.get("tree", []):
            path = item.get("path", "")
            parts = path.split("/")
            if len(parts) >= 2 and re.match(r"^\d{4}-", parts[0]):
                folder = parts[0]
                ext = Path(parts[-1]).suffix.lower()
                problems.setdefault(folder, set())
                if ext in {".py", ".sql", ".cpp", ".c", ".java", ".js", ".ts"}:
                    problems[folder].add(ext)

    py_cnt = sum(1 for exts in problems.values() if ".py" in exts)
    sql_cnt = sum(1 for exts in problems.values() if ".sql" in exts)
    other_cnt = sum(1 for exts in problems.values() if exts and ".py" not in exts and ".sql" not in exts)
    total = sum(1 for exts in problems.values() if exts)
    return {"total": total, "py": py_cnt, "sql": sql_cnt, "other": other_cnt}


def fetch_latest_tag(repo: str, fallback: str) -> str:
    tags = api_get(f"https://api.github.com/repos/{USERNAME}/{repo}/tags?per_page=1")
    if isinstance(tags, list) and tags and isinstance(tags[0], dict):
        name = str(tags[0].get("name", "")).strip()
        if name:
            return name
    return fallback


def fetch_repo_metrics() -> dict[str, object]:
    repos = api_get(f"https://api.github.com/users/{USERNAME}/repos?per_page=100")
    active_repos = 0
    total_stars = 0
    if isinstance(repos, list):
        for r in repos:
            if not isinstance(r, dict):
                continue
            if r.get("archived"):
                continue
            active_repos += 1
            total_stars += int(r.get("stargazers_count", 0))

    netmon_ver = fetch_latest_tag("NetMon", "v2.5.0")
    pylib_ver = fetch_latest_tag("PythonLibrary", "v0.3.0")
    return {
        "active_repos": active_repos,
        "total_stars": total_stars,
        "netmon_ver": netmon_ver,
        "pylib_ver": pylib_ver,
    }


def render_svg(lc: dict[str, int], repo: dict[str, object]) -> str:
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    total_lc = lc["total"]
    py_lc = lc["py"]
    sql_lc = lc["sql"]
    other_lc = lc["other"]

    # Dynamic progress bar widths inside 244px track
    bar_w = 244
    if total_lc > 0:
        py_w = max(14, int(bar_w * (py_lc / total_lc)))
        sql_w = max(14, int(bar_w * (sql_lc / total_lc)))
        other_w = max(0, bar_w - py_w - sql_w) if other_lc > 0 else 0
        if py_w + sql_w + other_w > bar_w:
            py_w = bar_w - sql_w - other_w
    else:
        py_w, sql_w, other_w = 120, 80, 0

    other_badge = ""
    if other_lc > 0:
        other_badge = (
            '<rect x="176" y="88" width="76" height="22" rx="4" fill="#1C1130" stroke="#A855F7" stroke-opacity="0.5" />'
            f'<text x="214" y="102.5" text-anchor="middle" fill="#D8B4FE">C/C++: {other_lc}</text>'
        )

    other_bar = ""
    if other_w > 0:
        other_bar = f'<rect x="{32 + py_w + sql_w}" y="122" width="{other_w}" height="6" rx="2" fill="#A855F7" />'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 156" width="900" height="156" role="img" aria-label="Live Cyberpunk GitHub and LeetCode Telemetry HUD">
  <defs>
    <linearGradient id="tmBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#060A14" />
      <stop offset="100%" stop-color="#0B1120" />
    </linearGradient>
    <filter id="tmGlow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.2" result="b" />
      <feMerge><feMergeNode in="b" /><feMergeNode in="SourceGraphic" /></feMerge>
    </filter>
  </defs>
  <style>
    .mono {{ font-family: ui-monospace, 'Cascadia Code', 'Fira Code', 'Consolas', 'Courier New', monospace; }}
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }}
  </style>

  <!-- Outer Frame -->
  <rect x="1" y="1" width="898" height="154" rx="12" fill="url(#tmBg)" stroke="#1E293B" stroke-width="1.3" />

  <!-- PANEL 1: LEETCODE LIVE ARCHIVE -->
  <g>
    <rect x="16" y="16" width="278" height="124" rx="9" fill="#0B1325" stroke="#FFB800" stroke-opacity="0.48" stroke-width="1.1" />
    <rect x="16" y="16" width="278" height="3" rx="1.5" fill="#FFB800" />
    <circle cx="32" cy="34" r="3.5" fill="#FFB800" filter="url(#tmGlow)">
      <animate attributeName="opacity" values="1;0.3;1" dur="2s" repeatCount="indefinite" />
    </circle>
    <text x="44" y="37.5" class="mono" font-size="10" font-weight="700" fill="#FCD34D" letter-spacing="0.8">LEETCODE // AUTO-SYNC</text>

    <text x="32" y="74" class="mono" font-size="28" font-weight="800" fill="#FFFFFF">{total_lc}</text>
    <text x="82" y="72" class="mono" font-size="12" font-weight="700" fill="#FFB800">PROBLEMS SOLVED</text>

    <g class="mono" font-size="9.5" font-weight="700">
      <rect x="32" y="88" width="66" height="22" rx="4" fill="#0E203C" stroke="#00F5FF" stroke-opacity="0.45" />
      <text x="65" y="102.5" text-anchor="middle" fill="#7DF9FF">PY: {py_lc}</text>

      <rect x="104" y="88" width="66" height="22" rx="4" fill="#23190A" stroke="#FFB800" stroke-opacity="0.5" />
      <text x="137" y="102.5" text-anchor="middle" fill="#FCD34D">SQL: {sql_lc}</text>

      {other_badge}
    </g>

    <!-- Language Distribution Bar -->
    <rect x="32" y="122" width="{bar_w}" height="6" rx="3" fill="#1E293B" />
    <rect x="32" y="122" width="{py_w}" height="6" rx="2" fill="#00F5FF" />
    <rect x="{32 + py_w}" y="122" width="{sql_w}" height="6" rx="2" fill="#FFB800" />
    {other_bar}
  </g>

  <!-- PANEL 2: REPOSITORY & RELEASE TELEMETRY -->
  <g>
    <rect x="310" y="16" width="280" height="124" rx="9" fill="#0B1325" stroke="#00FF9D" stroke-opacity="0.48" stroke-width="1.1" />
    <rect x="310" y="16" width="280" height="3" rx="1.5" fill="#00FF9D" />
    <circle cx="326" cy="34" r="3.5" fill="#00FF9D" filter="url(#tmGlow)">
      <animate attributeName="opacity" values="1;0.3;1" dur="1.8s" repeatCount="indefinite" />
    </circle>
    <text x="338" y="37.5" class="mono" font-size="10" font-weight="700" fill="#7EE787" letter-spacing="0.8">REPOS &amp; RELEASES // LIVE</text>

    <text x="326" y="74" class="mono" font-size="28" font-weight="800" fill="#FFFFFF">{repo["active_repos"]}</text>
    <text x="366" y="72" class="mono" font-size="11.5" font-weight="700" fill="#00FF9D">ACTIVE REPOS</text>
    <text x="488" y="72" class="mono" font-size="11.5" fill="#94A3B8">★ {repo["total_stars"]}</text>

    <g class="mono" font-size="9.5" font-weight="700">
      <rect x="326" y="88" width="118" height="22" rx="4" fill="#0A2220" stroke="#00FF9D" stroke-opacity="0.5" />
      <text x="385" y="102.5" text-anchor="middle" fill="#7EE787">NetMon {repo["netmon_ver"]}</text>

      <rect x="452" y="88" width="122" height="22" rx="4" fill="#0E203C" stroke="#00F5FF" stroke-opacity="0.45" />
      <text x="513" y="102.5" text-anchor="middle" fill="#7DF9FF">PyLib {repo["pylib_ver"]}</text>
    </g>

    <text x="326" y="128" class="mono" font-size="9.5" fill="#94A3B8">CI · LINT · SECURITY · PYTEST VERIFIED</text>
  </g>

  <!-- PANEL 3: AUTOMATION PIPELINE STATUS -->
  <g>
    <rect x="606" y="16" width="278" height="124" rx="9" fill="#0B1325" stroke="#FF2A85" stroke-opacity="0.5" stroke-width="1.1" />
    <rect x="606" y="16" width="278" height="3" rx="1.5" fill="#FF2A85" />
    <circle cx="622" cy="34" r="3.5" fill="#FF2A85" filter="url(#tmGlow)">
      <animate attributeName="opacity" values="1;0.3;1" dur="1.6s" repeatCount="indefinite" />
    </circle>
    <text x="634" y="37.5" class="mono" font-size="10" font-weight="700" fill="#FF7AB6" letter-spacing="0.8">AUTOMATION // PIPELINE</text>

    <text x="622" y="68" class="mono" font-size="14" font-weight="800" fill="#00FF9D">STATUS :: OPERATIONAL</text>
    <text x="622" y="92" class="mono" font-size="10.5" fill="#E2E8F0">▸ Daily Snake + 3D Isometric</text>
    <text x="622" y="110" class="mono" font-size="10.5" fill="#E2E8F0">▸ Live LeetCode &amp; Release Sync</text>
    <text x="622" y="129" class="mono" font-size="9.2" fill="#64748B">SYNC: {now_utc}</text>
  </g>
</svg>
'''


def main() -> None:
    lc = fetch_leetcode_metrics()
    repo = fetch_repo_metrics()
    svg = render_svg(lc, repo)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(svg, encoding="utf-8")
    print(f"Generated {OUT_PATH} -> LeetCode={lc}, Repo={repo}")


if __name__ == "__main__":
    main()
