"""Build the profile chart from 12 complete Sunday–Saturday weeks in UTC."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess


def fetch(starts):
    # Request all weeks at once. Use the public profile repo's GITHUB_TOKEN in CI.
    fields = []
    for i, start in enumerate(starts):
        end = start + timedelta(days=6)
        fields.append(f'''
            w{i}: contributionsCollection(from: "{start}T00:00:00Z", to: "{end}T23:59:59Z") {{
                totalCommitContributions
                totalPullRequestContributions
            }}''')
    query = 'query { user(login: "GoyalSidhant") {' + ''.join(fields) + '} }'
    result = subprocess.check_output(['gh', 'api', 'graphql', '-f', 'query=' + query])
    user = json.loads(result)['data']['user']
    return [user[f'w{i}'] for i in range(len(starts))]


def chart(starts, weeks):
    counts = [week['totalCommitContributions'] for week in weeks]
    prs = sum(week['totalPullRequestContributions'] for week in weeks)
    end = starts[-1] + timedelta(days=6)
    period = f'{starts[0]:%b %d, %Y} – {end:%b %d, %Y}'
    summary = f'{sum(counts):,} commits  ·  {prs:,} pull requests'
    peak = max(1, max(counts))
    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="888" height="278" viewBox="0 0 888 278" role="img" aria-labelledby="title">
  <title id="title">Weekly commits, {period}. {summary}</title>
  <style>
    text {{ font: 16px -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; fill: #59636e }}
    .total {{ font-size: 22px; font-weight: 600 }}
    .total, .count {{ fill: #1f2328 }}
    rect {{ fill: #1a8344 }}
    path {{ stroke: #d1d9e0 }}
    @media (prefers-color-scheme: dark) {{
      text {{ fill: #a1abb6 }}
      .total, .count {{ fill: #f0f6fc }}
      rect {{ fill: #3fb950 }}
      path {{ stroke: #3d444d }}
    }}
  </style>
  <text class="total" x="24" y="32">{summary}</text>
  <text x="864" y="31" text-anchor="end">{period}</text>
  <path d="M24 230H864"/>
  <g text-anchor="middle">''']
    for i, (start, count) in enumerate(zip(starts, counts)):
        x = 59 + 70 * i
        height = 144 * count / peak
        svg.append(f'''    <g transform="translate({x} 230)">
      <rect x="-21" y="{-height:.2f}" width="42" height="{height:.2f}" rx="3"/>
      <text class="count" y="{-height - 10:.2f}">{count:,}</text>
      <text y="27">{start:%b} {start.day}</text>
    </g>''')
    return '\n'.join(svg) + '\n  </g>\n</svg>\n'


if __name__ == '__main__':
    today = datetime.now(timezone.utc).date()
    sunday = today - timedelta(days=(today.weekday() + 1) % 7)
    starts = [sunday - timedelta(weeks=n) for n in range(12, 0, -1)]
    Path('assets/activity.svg').write_text(chart(starts, fetch(starts)), encoding='utf-8')
