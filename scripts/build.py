"""Render a complete, JavaScript-optional homepage from curated data."""
import json
import hashlib
import re
from datetime import datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def render_template(name, values):
    values = {**values, 'STYLE_VERSION': hashlib.sha256((ROOT/'stylesheet.css').read_bytes()).hexdigest()[:12]}
    return re.sub(r'\{\{([A-Z_]+)\}\}', lambda m: values[m[1]], (ROOT/'templates'/name).read_text())

THEME_COLORS = {
    'memento': '#345d4b',
    'llmagents': '#5b8473',
    'medical': '#b38b52',
    'aisafety': '#8a9a83',
}

THEME_SHORT_LABELS = {
    'memento': 'Stateful Reflection & Memory',
    'llmagents': 'LLM Agents & Multimodal',
    'medical': 'Medical & Scientific AI',
    'aisafety': 'AI Safety & Robustness',
}

SHORT_TITLES = {
    'NaGl4SEjCO4C': 'MLLM-as-a-Judge',
    '1yQoGdGgb4wC': 'Deep Research Agents',
    '4fKUyHm3Qg0C': 'Memento',
    'RGFaLdJalmkC': 'TrustRAG',
    '3s1wT3WcHBgC': 'GUI-World',
    'HE397vMXCloC': 'Memento-Skills',
    'V3AGJWp-ZtQC': 'LLM4RGNN',
    'tzM49s52ZIMC': 'HarnessPAI',
    'WqliGbK-hY8C': 'UniVA',
    'dshw04ExmUIC': 'Reason Like a Radiologist',
    '35N4QoGY0k4C': 'Verifiable Format Control',
    'XiSMed-E-HIC': 'GEMA-Score',
    'k_IJM867U9cC': 'VLMs in Medical Scenario',
    'kRWSkSYxWN8C': 'LogicReward',
    'SdhP9T11ey4C': 'TAME',
    'uLbwQdceFCQC': 'EvoArena',
    'isC4tDSrTZIC': 'Word-level Attack Validity',
    'zA6iFVUQeVQC': 'Medical Image Retrieval',
    'fPk4N6BV_jEC': 'DiffuseDef',
    '0KyAp5RtaNEC': 'RSI-Exam 1.0',
    'Mojj43d5GZwC': 'Adversarial Environments',
    'LjlpjdlvIbIC': 'HRCT Report Generation',
    '2KloaMYe4IUC': 'XRD Scientific Agent',
}

def short_venue(venue, year):
    v = venue.split('(')[0].split(',')[0].strip()
    return v if str(year) in v else f'{v} {year}'

def resolve_label_ys(items, min_gap=20, top_bound=18, bot_bound=178):
    """Relax vertical label positions so right-hand callouts never overlap."""
    ordered = sorted(items, key=lambda x: x['target_y'])
    for i in range(1, len(ordered)):
        if ordered[i]['y'] - ordered[i - 1]['y'] < min_gap:
            ordered[i]['y'] = ordered[i - 1]['y'] + min_gap
    if ordered and ordered[-1]['y'] > bot_bound:
        shift = ordered[-1]['y'] - bot_bound
        for it in ordered:
            it['y'] -= shift
    if ordered and ordered[0]['y'] < top_bound:
        shift = top_bound - ordered[0]['y']
        for it in ordered:
            it['y'] += shift
    for i in range(1, len(ordered)):
        if ordered[i]['y'] - ordered[i - 1]['y'] < min_gap:
            ordered[i]['y'] = ordered[i - 1]['y'] + min_gap
    return ordered

def build_river_svg(years, themes, mode='works'):
    W, H = 960, 224
    pad_l, pad_r, pad_t, pad_b = 46, 232, 24, 48
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b
    xs = [pad_l + (plot_w * i) / (len(years) - 1) for i in range(len(years))]
    totals = [sum(t[mode][i] for t in themes) for i in range(len(years))]
    max_total = max(totals) or 1
    bands = []
    for t in themes:
        bands.append({'id': t['id'], 'label': t['short_label'], 'color': t['color'], 'y0': [], 'y1': [], 'vals': t[mode]})
    for yi in range(len(years)):
        col_h = (totals[yi] / max_total) * plot_h
        cur = pad_t + (plot_h - col_h) / 2
        for b in bands:
            h = (b['vals'][yi] / totals[yi]) * col_h if totals[yi] else 0
            b['y0'].append(cur)
            b['y1'].append(cur + h)
            cur += h
    parts = []
    for yi, yr in enumerate(years):
        x = xs[yi]
        unit = 'papers' if mode == 'works' else 'cites'
        parts.append(f'<line class="river-guide" x1="{x:.1f}" y1="{pad_t - 8}" x2="{x:.1f}" y2="{H - pad_b + 8}" />')
        parts.append(f'<text class="river-year" x="{x:.1f}" y="{H - 22}" text-anchor="middle">{yr}</text>')
        parts.append(f'<text class="river-total" x="{x:.1f}" y="{H - 5}" text-anchor="middle">{totals[yi]:,} {unit}</text>')
    callouts = []
    for b in bands:
        top_pts = list(zip(xs, b['y0']))
        bot_pts = list(zip(xs, b['y1']))
        d = [f'M {top_pts[0][0]:.1f} {top_pts[0][1]:.1f}']
        for i in range(len(top_pts) - 1):
            xm = (top_pts[i][0] + top_pts[i + 1][0]) / 2
            d.append(f'C {xm:.1f} {top_pts[i][1]:.1f}, {xm:.1f} {top_pts[i + 1][1]:.1f}, {top_pts[i + 1][0]:.1f} {top_pts[i + 1][1]:.1f}')
        d.append(f'L {bot_pts[-1][0]:.1f} {bot_pts[-1][1]:.1f}')
        for i in range(len(bot_pts) - 1, 0, -1):
            xm = (bot_pts[i][0] + bot_pts[i - 1][0]) / 2
            d.append(f'C {xm:.1f} {bot_pts[i][1]:.1f}, {xm:.1f} {bot_pts[i - 1][1]:.1f}, {bot_pts[i - 1][0]:.1f} {bot_pts[i - 1][1]:.1f}')
        d.append('Z')
        parts.append(f'<path class="river-band" data-topic="{escape(b["id"])}" d="{" ".join(d)}" fill="{escape(b["color"])}" fill-opacity="0.88"><title>{escape(b["label"])}: {" → ".join(str(v) for v in b["vals"])}</title></path>')
        mid_y = (b['y0'][-1] + b['y1'][-1]) / 2
        callouts.append({'id': b['id'], 'label': b['label'], 'color': b['color'], 'val': b['vals'][-1], 'target_y': mid_y, 'y': mid_y})
    relaxed = resolve_label_ys(callouts, min_gap=26, top_bound=26, bot_bound=H - pad_b - 6)
    x_end = xs[-1]
    for c in relaxed:
        parts.append(f'<g class="river-callout" data-topic="{escape(c["id"])}">'
                     f'<path class="river-leader" d="M {x_end + 3:.1f} {c["target_y"]:.1f} C {x_end + 14:.1f} {c["target_y"]:.1f}, {x_end + 14:.1f} {c["y"]:.1f}, {x_end + 25:.1f} {c["y"]:.1f}" stroke="{escape(c["color"])}" />'
                     f'<circle cx="{x_end + 29:.1f}" cy="{c["y"]:.1f}" r="3.4" fill="{escape(c["color"])}" />'
                     f'<text class="river-callout-text" x="{x_end + 39:.1f}" y="{c["y"] + 4:.1f}">{escape(c["label"])} <tspan class="river-callout-val">· {c["val"]:,}</tspan></text></g>')
    return f'<svg class="river-svg" id="river-svg" viewBox="0 0 {W} {H}" role="img" aria-label="Research focus evolution across {", ".join(str(y) for y in years)}">{"".join(parts)}</svg>'

def sparkline_svg(vals, color):
    w, h, p = 88, 26, 3.5
    mx = max(vals) or 1
    pts = [(p + ((w - 2 * p) * i) / (len(vals) - 1), h - p - (v / mx) * (h - 2 * p)) for i, v in enumerate(vals)]
    poly = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    lx, ly = pts[-1]
    return f'<svg class="spark-svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" aria-hidden="true"><polyline points="{poly}" fill="none" stroke="{escape(color)}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" /><circle cx="{lx:.1f}" cy="{ly:.1f}" r="2.8" fill="{escape(color)}" /></svg>'

def render_river(groups, scholar, openalex):
    years = openalex.get('years', [2024, 2025, 2026]) if openalex else sorted({p['year'] for g in groups for p in g['papers']})
    oa_pubs = openalex.get('publications', {}) if openalex else {}
    themes = []
    spotlight_all = []
    for g in groups:
        gid = g['id']
        color = THEME_COLORS.get(gid, '#345d4b')
        short_lbl = THEME_SHORT_LABELS.get(gid, g['title'])
        works_yr = [sum(1 for p in g['papers'] if p['year'] == y) for y in years]
        cites_yr = [sum(oa_pubs.get(p['scholar_id'], {}).get('counts_by_year', {}).get(str(y), 0) for p in g['papers']) for y in years]
        papers_meta = []
        for p in g['papers']:
            sid = p['scholar_id']
            gs_cites = scholar['publications'][sid]['citations']
            oa_entry = oa_pubs.get(sid)
            spark = [oa_entry['counts_by_year'].get(str(y), 0) for y in years] if oa_entry else None
            papers_meta.append({
                'id': sid,
                'topic': gid,
                'topic_label': short_lbl,
                'color': color,
                'title': SHORT_TITLES.get(sid, p['title']),
                'full_title': p['title'],
                'venue': short_venue(p['venue'], p['year']),
                'year': p['year'],
                'gs_cites': gs_cites,
                'spark': spark,
            })
        papers_meta.sort(key=lambda x: x['gs_cites'], reverse=True)
        # Pick 1 top paper with sparkline from each theme for the default overview
        best_spark = next((x for x in papers_meta if x['spark'] and max(x['spark']) > 0), papers_meta[0])
        spotlight_all.append(best_spark)
        themes.append({
            'id': gid,
            'title': g['title'],
            'short_label': short_lbl,
            'color': color,
            'works': works_yr,
            'cites': cites_yr,
            'total_works': sum(works_yr),
            'papers': papers_meta,
        })
    default_cards = []
    for p in spotlight_all:
        spark_html = sparkline_svg(p['spark'], p['color']) if p['spark'] else '<span class="spark-na">GS only</span>'
        spark_desc = f' · OA {"→".join(str(v) for v in p["spark"])}' if p['spark'] else ''
        default_cards.append(
            f'<a class="river-card" href="#paper-{escape(p["id"])}" data-topic="{escape(p["topic"])}" title="{escape(p["full_title"] + spark_desc)}">'
            f'<div class="river-card-copy"><div class="river-card-title"><span class="river-dot" style="background:{escape(p["color"])}"></span><span>{escape(p["title"])}</span></div>'
            f'<div class="river-card-meta">{escape(p["venue"])} · {p["gs_cites"]:,} cites</div></div>'
            f'{spark_html}</a>'
        )
    legend_btns = ''.join(
        f'<button type="button" class="river-pill" data-topic="{escape(t["id"])}" aria-pressed="false">'
        f'<span class="river-dot" style="background:{escape(t["color"])}"></span>'
        f'<span>{escape(t["short_label"])}</span>'
        f'<span class="river-pill-count">{t["total_works"]}</span></button>'
        for t in themes
    )
    river_data = {'years': years, 'themes': themes, 'matched': len(oa_pubs), 'total': sum(len(g['papers']) for g in groups)}
    river_json = json.dumps(river_data, separators=(',', ':')).replace('</', '<\\/')
    author_url = escape(openalex['author_url']) if openalex else 'https://openalex.org/A5113392994'
    return f'''<section class="trajectory" id="trajectory" aria-labelledby="trajectory-heading">
        <div class="section-heading trajectory-heading">
          <div><p class="eyebrow">Trajectory · {years[0]}–{years[-1]}</p><h2 id="trajectory-heading">Research evolution</h2></div>
          <div class="river-controls" hidden>
            <div class="role-toggle" role="group" aria-label="Streamgraph metric">
              <button type="button" class="filter-chip is-active" data-river-mode="works" aria-pressed="true">Publications</button>
              <button type="button" class="filter-chip" data-river-mode="cites" aria-pressed="false">Yearly citations</button>
            </div>
          </div>
        </div>
        <div class="river-legend" role="group" aria-label="Filter research area in timeline">{legend_btns}<button type="button" class="text-action river-reset" id="river-reset" hidden>Show all</button></div>
        <div class="river-frame">{build_river_svg(years, themes, 'works')}<div class="river-tooltip" id="river-tooltip" hidden></div></div>
        <div class="river-spotlight">
          <div class="river-spotlight-head">
            <p id="river-spotlight-label">Representative trajectories · <span>{years[0]} → {years[-1]}</span></p>
            <button type="button" class="text-action river-jump" id="river-jump" hidden>Filter in publications ↓</button>
          </div>
          <div class="river-cards" id="river-cards">{''.join(default_cards)}</div>
        </div>
        <p class="river-note" id="river-note"><span id="river-note-lead">Stream width tracks curated publications by year.</span> Sparklines and yearly citation mode use <a href="{author_url}" target="_blank" rel="noopener noreferrer">OpenAlex <span aria-hidden="true">↗</span></a> ({len(oa_pubs)}/{sum(len(g['papers']) for g in groups)} matched); card totals show Google Scholar citations.</p>
        <script id="river-data" type="application/json">{river_json}</script>
      </section>'''

def render(groups, scholar, openalex=None):
    sections, seen = [], set()
    lead_count = 0
    for number, group in enumerate(groups, 1):
        cards = []
        years = []
        for paper in group['papers']:
            sid = paper['scholar_id']
            if sid in seen:
                raise ValueError('Duplicate Scholar ID: ' + sid)
            seen.add(sid)
            citation = scholar['publications'][sid]
            count = citation['citations']
            if type(count) is not int or count < 0:
                raise ValueError('Invalid citation count: ' + sid)
            years.append(paper['year'])
            authors = escape(paper['authors']).replace('Huichi Zhou', '<strong>Huichi Zhou</strong>')
            authors_html = f'<p class="paper-authors">{authors}</p>'
            author_names = paper['authors'].split(', ')
            is_lead = author_names[0].startswith('Huichi Zhou') or any('Huichi Zhou*' in a for a in author_names)
            if is_lead:
                lead_count += 1
            if len(author_names) > 14:
                short = author_names[:3]
                own = next((a for a in author_names if 'Huichi Zhou' in a), None)
                if own and own not in short:
                    short += ['…', own]
                short_text = escape(', '.join(short) + ', …').replace('Huichi Zhou', '<strong>Huichi Zhou</strong>')
                authors_html = (
                    f'<details class="author-details">'
                    f'<summary><span class="author-preview">{short_text}</span>'
                    f'<span class="all-authors-more">All {len(author_names)} authors</span>'
                    f'<span class="all-authors-less">Show fewer authors</span></summary>'
                    f'<p class="paper-authors">{authors}</p></details>'
                )
            venue_text = paper['venue'] if str(paper['year']) in paper['venue'] else f"{paper['venue']} · {paper['year']}"
            links = []
            for link in paper['links']:
                if not link['url'].startswith('https://'):
                    raise ValueError('Expected an HTTPS publication link')
                label = escape(link['label'])
                if link['label'] == 'Code' and paper.get('github_repo'):
                    label += f' <span class="github-stars" data-repo="{escape(paper["github_repo"])}"></span>'
                links.append(f'<a class="link-pill" href="{escape(link["url"])}" target="_blank" rel="noopener noreferrer">{label} <span aria-hidden="true">↗</span></a>')
            scholar_cls = 'link-pill' if not links else 'link-subtle'
            links.append(f'<a class="{scholar_cls}" href="{escape(citation["scholar_url"])}" target="_blank" rel="noopener noreferrer">Scholar <span aria-hidden="true">↗</span></a>')
            cited_url = citation.get('cited_by_url') or citation['scholar_url']
            noun = 'citation' if count == 1 else 'citations'
            label = f'{count:,} {noun}'
            high_attr = ' data-high="true"' if count >= 50 else ''
            citation_link = f'<a class="citation-link"{high_attr} href="{escape(cited_url)}" target="_blank" rel="noopener noreferrer" aria-label="{escape(label + " on Google Scholar for " + paper["title"])}">Cited by <strong>{count:,}</strong> <span aria-hidden="true">↗</span></a>'
            search = ' '.join(str(paper[k]) for k in ('title', 'authors', 'venue', 'type', 'year'))
            paper_type = paper['type']
            cards.append(f'''<article class="paper" id="paper-{sid}" data-lead="{str(is_lead).lower()}" data-search="{escape(search)}">
              <div class="paper-meta"><span class="paper-type" data-type="{escape(paper_type.lower())}">{escape(paper_type)}</span><span class="paper-venue">{escape(venue_text)}</span></div>
              <h3>{escape(paper['title'])}</h3>{authors_html}<div class="paper-links"><div class="paper-actions">{''.join(links)}</div>{citation_link}</div>
            </article>''')
        year_span = str(min(years)) if min(years) == max(years) else f'{min(years)}–{max(years)}'
        open_attr = ' open' if number == 1 else ''
        sections.append(f'''<details class="publication-group" data-topic="{escape(group['id'])}"{open_attr}><summary><span class="group-number">{number:02}</span><h3>{escape(group['title'])}</h3><span class="group-meta"><span class="group-count">{len(cards)} papers</span><span class="group-years"> · {year_span}</span></span><span class="disclosure" aria-hidden="true">−</span></summary><div class="group-papers">{''.join(cards)}</div></details>''')
    updated = datetime.fromisoformat(scholar['updated_at'].replace('Z', '+00:00'))
    if openalex is None:
        oa_path = ROOT / 'data/openalex.json'
        openalex = json.loads(oa_path.read_text()) if oa_path.exists() else None
    values = {
        'RESEARCH_RIVER': render_river(groups, scholar, openalex),
        'PUBLICATIONS': '\n'.join(sections),
        'PAPER_COUNT': str(len(seen)),
        'LEAD_COUNT': str(lead_count),
        'PROFILE_URL': escape(scholar['profile_url']),
        'CITATIONS': format(scholar['metrics']['citations'], ','),
        'H_INDEX': str(scholar['metrics']['h_index']),
        'UPDATED_ISO': updated.date().isoformat(),
        'UPDATED_DATE': f'{updated.day} {updated:%b %Y}',
        'TOPIC_OPTIONS': ''.join(f'<option value="{escape(g["id"])}">{escape(g["title"])}</option>' for g in groups),
    }
    return render_template('index.html', values)

def main():
    groups = json.loads((ROOT/'data/publications.json').read_text())
    scholar = json.loads((ROOT/'data/scholar.json').read_text())
    oa_path = ROOT/'data/openalex.json'
    openalex = json.loads(oa_path.read_text()) if oa_path.exists() else None
    (ROOT/'index.html').write_text(render(groups, scholar, openalex))
    (ROOT/'logs').mkdir(exist_ok=True)
    (ROOT/'logs/index.html').write_text(render_template('logs.html', {}))
    print(f'Rendered {sum(len(g["papers"]) for g in groups)} publications and the Logs page.')

if __name__ == '__main__':
    main()
