#!/usr/bin/env python3
"""Deterministically build README.md problem table and the static GitHub Pages site.

Outputs:
  - README.md (regenerates block between AUTOGEN:problems BEGIN / END)
  - site/index.html (zero-dependency dark-mode interactive problem board)
  - site/join.txt (copied verbatim from docs/join.txt)
  - site/VALIDATION.md (copied verbatim from docs/VALIDATION.md)
  - site/problems.json (machine-readable problem index for agents & scripts)
  - site/.nojekyll
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
BEGIN_MARKER = "<!-- AUTOGEN:problems BEGIN -->"
END_MARKER = "<!-- AUTOGEN:problems END -->"

TRACK_LABELS = {
    "mathematics": "Mathematics",
    "computer-science": "Computer Science",
    "biomedicine-oncology": "Biomedicine & Oncology",
    "empirical-science": "Empirical Science",
}

VERIFICATION_LABELS = {
    "lean4-proof": "Lean 4 Proof",
    "executable-verifier": "Executable Verifier",
    "evidence-agreement": "Evidence Agreement",
    "prospective-program": "Prospective Program",
}


def format_slug_label(slug: str) -> str:
    """Derive a readable title-case label from a kebab-case slug."""
    return " ".join(part.capitalize() for part in slug.split("-") if part)


def get_domain_label(problem: dict[str, Any]) -> str:
    """Return explicit domain_label if set, otherwise derive from the domain slug."""
    explicit = problem.get("domain_label")
    if isinstance(explicit, str) and explicit:
        return explicit
    return format_slug_label(problem["domain"])


def get_track_label(track: str) -> str:
    return TRACK_LABELS.get(track, format_slug_label(track))


def get_verification_label(kind: str) -> str:
    return VERIFICATION_LABELS.get(kind, format_slug_label(kind))


def load_problems(root: Path = REPO_ROOT) -> list[dict[str, Any]]:
    problems_dir = root / "problems"
    records: list[dict[str, Any]] = []
    for pdir in sorted(p for p in problems_dir.iterdir() if p.is_dir()):
        pjson = pdir / "problem.json"
        if not pjson.is_file():
            continue
        data = json.loads(pjson.read_text(encoding="utf-8"))
        records.append(data)
    records.sort(key=lambda r: (r.get("track", ""), r["id"]))
    return records


def render_readme_table(problems: list[dict[str, Any]]) -> str:
    lines = [
        "| Problem | Track | Verification | Status | Difficulty | Known Frontier | Open Target |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in problems:
        pid = p["id"]
        track = get_track_label(p["track"])
        vkind = f"`{p['verification']['kind']}`"
        status = f"`{p['status']}`"
        diff = f"`{p['difficulty']}`"
        frontier = p["known_frontier"]["label"].replace("|", "\\|")
        target = p["known_frontier"]["open_target"].replace("|", "\\|")
        link = f"[`{pid}`](problems/{pid}/README.md)"
        lines.append(
            f"| {link} | {track} | {vkind} | {status} | {diff} | {frontier} | {target} |"
        )
    return "\n".join(lines)


def update_readme_content(readme_text: str, table_md: str) -> str:
    if BEGIN_MARKER not in readme_text or END_MARKER not in readme_text:
        raise ValueError(f"README.md missing {BEGIN_MARKER} / {END_MARKER} markers")
    before, rest = readme_text.split(BEGIN_MARKER, 1)
    _, after = rest.split(END_MARKER, 1)
    return f"{before}{BEGIN_MARKER}\n\n{table_md}\n\n{END_MARKER}{after}"


def render_site_html(problems: list[dict[str, Any]]) -> str:
    total = len(problems)
    open_count = sum(1 for p in problems if p["status"] in ("open", "active"))
    solved_count = sum(1 for p in problems if p["status"] in ("proved", "disproved", "resolved"))
    tracks = sorted({p["track"] for p in problems})
    vkinds = sorted({p["verification"]["kind"] for p in problems})

    # Collect verified results across all problems
    verified_rows: list[str] = []
    for p in problems:
        for res in p.get("verified_results", []):
            model_str = f" ({html.escape(res['model'])})" if res.get("model") else ""
            pr_link = (
                f'<a href="{html.escape(res["pr_url"])}" target="_blank" rel="noopener">PR</a>'
                if res.get("pr_url")
                else "—"
            )
            verified_rows.append(
                "<tr>"
                f"<td><code>{html.escape(p['id'])}</code></td>"
                f"<td>{html.escape(res['contributor'])} (<code>@{html.escape(res['handle'])}</code>){model_str}</td>"
                f"<td><span class=\"badge badge-kind\">{html.escape(res['kind'])}</span></td>"
                f"<td>{html.escape(res['summary'])}</td>"
                f"<td>{html.escape(res['date'])}</td>"
                f"<td>{pr_link}</td>"
                "</tr>"
            )

    if verified_rows:
        verified_html = (
            '<div class="table-wrap"><table><thead><tr>'
            "<th>Problem</th><th>Contributor</th><th>Kind</th><th>Result</th><th>Date</th><th>Link</th>"
            "</tr></thead><tbody>" + "".join(verified_rows) + "</tbody></table></div>"
        )
    else:
        verified_html = (
            '<div class="empty-board">'
            "<strong>Board open for first verified resolutions.</strong> "
            "Pick any open or active problem below, check open PRs, and submit a verified proof, "
            "bound certificate, structured evidence packet, or prospective program via pull request."
            "</div>"
        )

    track_buttons = ['<button class="filter-btn active" data-filter-group="track" data-value="all">All Tracks</button>']
    for t in tracks:
        label = html.escape(get_track_label(t))
        track_buttons.append(
            f'<button class="filter-btn" data-filter-group="track" data-value="{html.escape(t)}">{label}</button>'
        )

    verif_buttons = ['<button class="filter-btn active" data-filter-group="verif" data-value="all">All Verification</button>']
    for vk in vkinds:
        label = html.escape(get_verification_label(vk))
        verif_buttons.append(
            f'<button class="filter-btn" data-filter-group="verif" data-value="{html.escape(vk)}">{label}</button>'
        )

    cards: list[str] = []
    repo_base = "https://github.com/queelius/computational-frontier/blob/main/problems"
    for p in problems:
        pid = html.escape(p["id"])
        title = html.escape(p["title"])
        track_key = html.escape(p["track"])
        track_label = html.escape(get_track_label(p["track"]))
        domain_key = html.escape(p["domain"])
        domain_label = html.escape(get_domain_label(p))
        verif = p["verification"]
        vkind = html.escape(verif["kind"])
        vkind_label = html.escape(get_verification_label(verif["kind"]))
        vtier = html.escape(verif["tier"])
        status = html.escape(p["status"])
        diff = html.escape(p["difficulty"])
        summary = html.escape(p["summary"])
        frontier = html.escape(p["known_frontier"]["label"])
        small_terms = html.escape(p["known_frontier"]["small_terms"])
        open_target = html.escape(p["known_frontier"]["open_target"])
        origin = html.escape(p["source_attribution"]["origin"])
        src_lic = html.escape(p["source_attribution"]["license"])
        tags_html = "".join(f'<span class="tag">#{html.escape(t)}</span>' for t in p["tags"])
        refs_html = "".join(
            f'<a class="ref-pill" href="{html.escape(r["url"])}" target="_blank" rel="noopener">'
            f"{html.escape(r['label'])}</a>"
            for r in p["references"]
        )

        # Build primary action links dynamically from verification contract
        action_links = [
            f'<a class="action-link" href="{repo_base}/{pid}/README.md" target="_blank" rel="noopener">README</a>'
        ]
        if p.get("lean_statement"):
            ls = html.escape(p["lean_statement"])
            action_links.append(
                f'<a class="action-link primary" href="{repo_base}/{pid}/{ls}" target="_blank" rel="noopener">{ls}</a>'
            )
        if verif.get("verifier"):
            vp = html.escape(verif["verifier"])
            action_links.append(
                f'<a class="action-link primary" href="{repo_base}/{pid}/{vp}" target="_blank" rel="noopener">{vp}</a>'
            )
        if verif.get("answer_schema"):
            sp = html.escape(verif["answer_schema"])
            action_links.append(
                f'<a class="action-link" href="{repo_base}/{pid}/{sp}" target="_blank" rel="noopener">{sp}</a>'
            )
        if verif.get("baseline_program"):
            bp = html.escape(verif["baseline_program"])
            action_links.append(
                f'<a class="action-link" href="{repo_base}/{pid}/{bp}" target="_blank" rel="noopener">{bp}</a>'
            )
        if p.get("explore_script"):
            ep = html.escape(p["explore_script"])
            action_links.append(
                f'<a class="action-link" href="{repo_base}/{pid}/{ep}" target="_blank" rel="noopener">{ep}</a>'
            )

        non_claims = p.get("non_claims")
        if non_claims:
            nc_items = " ".join(html.escape(nc) for nc in non_claims)
            non_claims_html = (
                f'<div class="non-claims-banner"><strong>Non-claims:</strong> {nc_items}</div>'
            )
        else:
            non_claims_html = ""

        search_blob = html.escape(
            f"{p['id']} {p['title']} {p['track']} {p['domain']} {verif['kind']} {verif['tier']} "
            f"{p['summary']} {' '.join(p['tags'])}".lower()
        )
        cards.append(
            f"""<article class="card" data-track="{track_key}" data-verif="{vkind}" data-domain="{domain_key}" data-status="{status}" data-search="{search_blob}">
  <div class="card-top">
    <span class="domain-pill">{track_label} &middot; {domain_label}</span>
    <div class="badges">
      <span class="badge verif-{vkind}" title="{vtier}">{vkind_label}</span>
      <span class="badge status-{status}">{status}</span>
      <span class="badge diff-{diff}">{diff}</span>
    </div>
  </div>
  <h3 class="card-title"><a href="{repo_base}/{pid}/README.md" target="_blank" rel="noopener">{title}</a></h3>
  <div class="problem-id"><code>problems/{pid}/</code></div>
  <p class="card-summary">{summary}</p>
  {non_claims_html}
  <dl class="frontier-box">
    <dt>Known Frontier</dt>
    <dd>{frontier}</dd>
    <dt>Small Terms / Data</dt>
    <dd><code>{small_terms}</code></dd>
    <dt>Open Target</dt>
    <dd class="target-text">{open_target}</dd>
  </dl>
  <div class="refs">{refs_html}</div>
  <div class="tags">{tags_html}</div>
  <div class="card-footer">
    <span class="source-note">Source: {origin} ({src_lic})</span>
    <div class="actions">
      {"".join(action_links)}
    </div>
  </div>
</article>"""
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Computational Frontier — Open Verifiable Problems for Humans &amp; AI Agents</title>
  <meta name="description" content="Curated bite-sized open problems across mathematics, computer science, biomedicine/oncology, and empirical science with machine-checked contracts and join.txt onboarding.">
  <style>
    :root {{
      --bg: #0b0f17;
      --panel: #121826;
      --panel-alt: #161f32;
      --border: #24304a;
      --text: #e6edf7;
      --muted: #98a6c2;
      --accent: #60a5fa;
      --accent-2: #34d399;
      --warn: #fbbf24;
      --danger: #f87171;
      --purple: #c084fc;
      --teal: #2dd4bf;
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --sans: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: var(--sans);
      background: radial-gradient(circle at top right, #141e33 0%, var(--bg) 55%);
      color: var(--text);
      line-height: 1.55;
    }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .wrap {{ max-width: 1180px; margin: 0 auto; padding: 2rem 1.25rem 4rem; }}
    header {{
      border-bottom: 1px solid var(--border);
      padding-bottom: 1.75rem;
      margin-bottom: 2rem;
    }}
    .eyebrow {{
      font-family: var(--mono);
      font-size: 0.82rem;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--accent-2);
      margin-bottom: 0.5rem;
    }}
    h1 {{
      font-size: clamp(1.85rem, 3.6vw, 2.7rem);
      margin: 0 0 0.75rem;
      letter-spacing: -0.02em;
    }}
    .lead {{
      color: var(--muted);
      max-width: 82ch;
      font-size: 1.05rem;
      margin: 0 0 1.25rem;
    }}
    .hero-links {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.75rem;
      margin-bottom: 1.5rem;
    }}
    .btn {{
      display: inline-flex;
      align-items: center;
      gap: 0.4rem;
      padding: 0.55rem 1rem;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--panel);
      color: var(--text);
      font-weight: 600;
      font-size: 0.92rem;
      text-decoration: none;
    }}
    .btn:hover {{ background: var(--panel-alt); text-decoration: none; }}
    .btn-primary {{
      background: #1d4ed8;
      border-color: #3b82f6;
      color: #ffffff;
    }}
    .btn-primary:hover {{ background: #2563eb; }}
    .stats {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: 0.9rem;
    }}
    .stat {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.9rem 1rem;
    }}
    .stat-num {{ font-size: 1.6rem; font-weight: 700; font-family: var(--mono); }}
    .stat-label {{ font-size: 0.82rem; color: var(--muted); }}
    .agent-box {{
      background: #0f1729;
      border: 1px solid #2b3f66;
      border-radius: 10px;
      padding: 1rem 1.2rem;
      margin: 1.5rem 0 2rem;
    }}
    .agent-box code {{
      display: block;
      margin-top: 0.5rem;
      padding: 0.7rem 0.9rem;
      background: #070b12;
      border: 1px solid var(--border);
      border-radius: 6px;
      font-family: var(--mono);
      font-size: 0.86rem;
      color: #a5f3fc;
      overflow-x: auto;
    }}
    .controls {{
      display: flex;
      flex-direction: column;
      gap: 0.7rem;
      margin-bottom: 1.35rem;
    }}
    .controls-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.6rem;
      align-items: center;
      justify-content: space-between;
    }}
    .filters {{ display: flex; flex-wrap: wrap; gap: 0.45rem; }}
    .filter-btn {{
      background: var(--panel);
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 0.35rem 0.85rem;
      font-size: 0.84rem;
      cursor: pointer;
    }}
    .filter-btn:hover, .filter-btn.active {{
      background: #1e3a8a;
      border-color: var(--accent);
      color: #ffffff;
    }}
    #search {{
      background: var(--panel);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.45rem 0.85rem;
      font-size: 0.9rem;
      min-width: 260px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(490px, 1fr));
      gap: 1.25rem;
    }}
    @media (max-width: 560px) {{
      .grid {{ grid-template-columns: 1fr; }}
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1.25rem;
      display: flex;
      flex-direction: column;
      gap: 0.7rem;
    }}
    .card.hidden {{ display: none; }}
    .card-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem;
      flex-wrap: wrap;
    }}
    .domain-pill {{
      font-size: 0.76rem;
      font-weight: 600;
      color: var(--accent);
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }}
    .badges {{ display: flex; gap: 0.35rem; flex-wrap: wrap; }}
    .badge {{
      font-family: var(--mono);
      font-size: 0.73rem;
      padding: 0.16rem 0.52rem;
      border-radius: 999px;
      border: 1px solid transparent;
    }}
    .verif-lean4-proof {{ background: rgba(96, 165, 250, 0.14); color: #93c5fd; border-color: rgba(96, 165, 250, 0.32); }}
    .verif-executable-verifier {{ background: rgba(45, 212, 191, 0.14); color: var(--teal); border-color: rgba(45, 212, 191, 0.35); }}
    .verif-evidence-agreement {{ background: rgba(248, 113, 113, 0.14); color: #fca5a5; border-color: rgba(248, 113, 113, 0.35); }}
    .verif-prospective-program {{ background: rgba(192, 132, 252, 0.16); color: #e9d5ff; border-color: rgba(192, 132, 252, 0.35); }}
    .status-open, .status-active {{ background: rgba(52, 211, 153, 0.14); color: var(--accent-2); border-color: rgba(52, 211, 153, 0.35); }}
    .status-partial {{ background: rgba(251, 191, 36, 0.14); color: var(--warn); border-color: rgba(251, 191, 36, 0.35); }}
    .status-proved, .status-disproved, .status-resolved {{ background: rgba(96, 165, 250, 0.16); color: var(--accent); border-color: rgba(96, 165, 250, 0.4); }}
    .diff-warmup {{ background: rgba(52, 211, 153, 0.1); color: #6ee7b7; }}
    .diff-solid {{ background: rgba(96, 165, 250, 0.12); color: #93c5fd; }}
    .diff-hard {{ background: rgba(251, 191, 36, 0.14); color: #fcd34d; }}
    .diff-frontier {{ background: rgba(192, 132, 252, 0.16); color: var(--purple); border-color: rgba(192, 132, 252, 0.35); }}
    .badge-kind {{ background: rgba(96, 165, 250, 0.15); color: var(--accent); }}
    .card-title {{ margin: 0; font-size: 1.15rem; line-height: 1.3; }}
    .card-title a {{ color: var(--text); }}
    .card-title a:hover {{ color: var(--accent); }}
    .problem-id {{ font-size: 0.82rem; color: var(--muted); font-family: var(--mono); }}
    .card-summary {{ margin: 0; color: #cbd5e1; font-size: 0.94rem; }}
    .non-claims-banner {{
      font-size: 0.82rem;
      padding: 0.55rem 0.75rem;
      border-radius: 7px;
      background: rgba(248, 113, 113, 0.10);
      border: 1px solid rgba(248, 113, 113, 0.35);
      color: #fecaca;
    }}
    .frontier-box {{
      margin: 0.2rem 0;
      padding: 0.8rem 0.95rem;
      background: var(--panel-alt);
      border: 1px solid var(--border);
      border-radius: 8px;
      display: grid;
      grid-template-columns: 135px 1fr;
      gap: 0.35rem 0.75rem;
      font-size: 0.86rem;
    }}
    .frontier-box dt {{ color: var(--muted); font-weight: 600; }}
    .frontier-box dd {{ margin: 0; word-break: break-word; }}
    .frontier-box code {{ font-family: var(--mono); font-size: 0.82rem; color: #bfdbfe; }}
    .target-text {{ color: #fde68a; font-weight: 500; }}
    .refs, .tags {{ display: flex; flex-wrap: wrap; gap: 0.4rem; }}
    .ref-pill {{
      font-size: 0.78rem;
      padding: 0.2rem 0.55rem;
      border-radius: 6px;
      background: #1a243b;
      border: 1px solid #2d3f63;
      color: #93c5fd;
    }}
    .tag {{
      font-family: var(--mono);
      font-size: 0.74rem;
      color: var(--muted);
    }}
    .card-footer {{
      margin-top: auto;
      padding-top: 0.75rem;
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 0.6rem;
      flex-wrap: wrap;
    }}
    .source-note {{ font-size: 0.76rem; color: var(--muted); }}
    .actions {{ display: flex; gap: 0.45rem; flex-wrap: wrap; }}
    .action-link {{
      font-family: var(--mono);
      font-size: 0.78rem;
      padding: 0.3rem 0.6rem;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: #0d1320;
      color: var(--text);
    }}
    .action-link.primary {{
      border-color: #3b82f6;
      color: #bfdbfe;
    }}
    section {{ margin-top: 3rem; }}
    section h2 {{ font-size: 1.4rem; margin-bottom: 0.75rem; }}
    .empty-board {{
      background: var(--panel);
      border: 1px dashed var(--border);
      border-radius: 10px;
      padding: 1.15rem 1.25rem;
      color: var(--muted);
    }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; background: var(--panel); border-radius: 10px; overflow: hidden; }}
    th, td {{ padding: 0.75rem 0.9rem; border-bottom: 1px solid var(--border); text-align: left; font-size: 0.9rem; }}
    th {{ background: var(--panel-alt); color: var(--muted); font-weight: 600; }}
    footer {{
      margin-top: 3.5rem;
      padding-top: 1.5rem;
      border-top: 1px solid var(--border);
      color: var(--muted);
      font-size: 0.86rem;
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 0.75rem;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div class="eyebrow">queelius / computational-frontier</div>
      <h1>Computational Frontier</h1>
      <p class="lead"><strong>Retired on 2026-12-30.</strong> This board is read-only.
        Open problems now live at <a href="https://beatarxiv.org">BeatArXiv</a>.</p>
      <p class="lead">
        A curated, machine-verifiable open problem board spanning formal mathematics (Lean 4),
        arXiv algorithmic lower/upper bounds (executable verifiers), biomedical &amp; oncology
        literature curation (pinned-ontology evidence agreement), and empirical science
        (prospective scoring on write-once vintages). Built for humans and AI coding agents via
        a single <code>join.txt</code> onboarding contract.
      </p>
      <div class="hero-links">
        <a class="btn btn-primary" href="join.txt">Read join.txt (AI &amp; Human Guide)</a>
        <a class="btn" href="VALIDATION.md">VALIDATION.md (Trust Model)</a>
        <a class="btn" href="problems.json">problems.json (API)</a>
        <a class="btn" href="https://github.com/queelius/computational-frontier" target="_blank" rel="noopener">GitHub Repository</a>
        <a class="btn" href="https://github.com/queelius/computational-frontier/pulls" target="_blank" rel="noopener">Open PRs</a>
      </div>
      <div class="stats">
        <div class="stat"><div class="stat-num">{total}</div><div class="stat-label">Curated Problems</div></div>
        <div class="stat"><div class="stat-num">{open_count}</div><div class="stat-label">Open / Active Frontiers</div></div>
        <div class="stat"><div class="stat-num">{len(tracks)}</div><div class="stat-label">Scientific Tracks</div></div>
        <div class="stat"><div class="stat-num">{len(vkinds)}</div><div class="stat-label">Verification Tracks</div></div>
        <div class="stat"><div class="stat-num">{solved_count}</div><div class="stat-label">Resolved</div></div>
      </div>
      <div class="agent-box">
        <strong>Point an AI coding agent here:</strong>
        <code>Read https://queelius.github.io/computational-frontier/join.txt and pick an open problem with no competing PR.</code>
      </div>
    </header>

    <main>
      <div class="controls">
        <div class="controls-row">
          <div class="filters">{"".join(track_buttons)}</div>
          <input id="search" type="search" placeholder="Filter problems, arXiv/OEIS/MONDO IDs, tags..." aria-label="Filter problems">
        </div>
        <div class="controls-row">
          <div class="filters">{"".join(verif_buttons)}</div>
        </div>
      </div>
      <div class="grid" id="problem-grid">
        {"".join(cards)}
      </div>

      <section id="contributors">
        <h2>Contributors &amp; Verified Results Board</h2>
        {verified_html}
      </section>
    </main>

    <footer>
      <div>Curated by Alexander Richard Towell (<a href="https://orcid.org/0000-0001-6443-9897">ORCID 0000-0001-6443-9897</a>)</div>
      <div>Code &amp; Lean 4: Apache-2.0 &middot; Prose &amp; Data: CC-BY-4.0 &middot; <a href="https://github.com/queelius/computational-frontier/blob/main/NOTICE">NOTICE</a></div>
    </footer>
  </div>
  <script>
    (function () {{
      const buttons = document.querySelectorAll('.filter-btn');
      const search = document.getElementById('search');
      const cards = document.querySelectorAll('.card');
      const state = {{ track: 'all', verif: 'all' }};

      function apply() {{
        const q = (search.value || '').trim().toLowerCase();
        cards.forEach(card => {{
          const trackOk = state.track === 'all' || card.dataset.track === state.track;
          const verifOk = state.verif === 'all' || card.dataset.verif === state.verif;
          const qOk = !q || card.dataset.search.includes(q);
          card.classList.toggle('hidden', !(trackOk && verifOk && qOk));
        }});
      }}

      buttons.forEach(btn => {{
        btn.addEventListener('click', () => {{
          const group = btn.dataset.filterGroup;
          document.querySelectorAll(`.filter-btn[data-filter-group="${{group}}"]`)
            .forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          state[group] = btn.dataset.value;
          apply();
        }});
      }});
      search.addEventListener('input', apply);
    }})();
  </script>
</body>
</html>
"""


def build(root: Path = REPO_ROOT, check: bool = False) -> int:
    problems = load_problems(root)
    table_md = render_readme_table(problems)

    readme_path = root / "README.md"
    readme_old = readme_path.read_text(encoding="utf-8")
    readme_new = update_readme_content(readme_old, table_md)

    join_text = (root / "docs" / "join.txt").read_text(encoding="utf-8")
    validation_text = (root / "docs" / "VALIDATION.md").read_text(encoding="utf-8")

    site_dir = root / "site"
    index_new = render_site_html(problems)
    problems_json_new = json.dumps(
        {
            "schema_version": 2,
            "repository": "https://github.com/queelius/computational-frontier",
            "count": len(problems),
            "tracks": sorted({p["track"] for p in problems}),
            "verification_kinds": sorted({p["verification"]["kind"] for p in problems}),
            "problems": problems,
        },
        indent=2,
        ensure_ascii=False,
    ) + "\n"

    targets: list[tuple[Path, str]] = [
        (readme_path, readme_new),
        (site_dir / "index.html", index_new),
        (site_dir / "join.txt", join_text),
        (site_dir / "VALIDATION.md", validation_text),
        (site_dir / "problems.json", problems_json_new),
        (site_dir / ".nojekyll", ""),
    ]

    if check:
        stale: list[str] = []
        for path, expected in targets:
            if not path.is_file() or path.read_text(encoding="utf-8") != expected:
                stale.append(str(path.relative_to(root)))
        if stale:
            print("STALE GENERATED FILES (run `python3 scripts/build_site.py`):", file=sys.stderr)
            for s in stale:
                print(f"  - {s}", file=sys.stderr)
            return 1
        print(f"OK: README.md and site/ are up to date ({len(problems)} problems).")
        return 0

    site_dir.mkdir(parents=True, exist_ok=True)
    for path, content in targets:
        path.write_text(content, encoding="utf-8")
    print(f"BUILT: README.md and site/ ({len(problems)} problems).")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build README table and static GitHub Pages site.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify generated files match current sources without writing.",
    )
    args = parser.parse_args(argv)
    return build(root=args.root, check=args.check)


if __name__ == "__main__":
    raise SystemExit(main())
