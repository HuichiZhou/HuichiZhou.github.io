'use strict';
const search = document.querySelector('#publication-search');
const topic = document.querySelector('#topic-filter');
const groups = [...document.querySelectorAll('.publication-group')];
const papers = [...document.querySelectorAll('.paper')];
const status = document.querySelector('#search-status');
const roleButtons = [...document.querySelectorAll('.filter-chip[data-role-filter]')];
const toggleAllButton = document.querySelector('#toggle-all-groups');
const normalize = value => value.normalize('NFKD').toLowerCase().replace(/[\u0300-\u036f]/g, '');
const searchText = new Map(papers.map(paper => [paper, normalize(paper.dataset.search)]));
let roleFilter = 'all';
let savedOpen = null;

function syncToggleAllLabel() {
  if (!toggleAllButton) return;
  const visibleGroups = groups.filter(group => !group.hidden);
  toggleAllButton.hidden = visibleGroups.length === 0;
  if (visibleGroups.length === 0) return;
  const allOpen = visibleGroups.every(group => group.open);
  toggleAllButton.textContent = allOpen ? 'Collapse all' : 'Expand all';
}

function filterPublications() {
  const terms = normalize(search.value.trim()).split(/\s+/).filter(Boolean);
  const active = terms.length > 0 || topic.value !== 'all' || roleFilter !== 'all';
  if (active && !savedOpen) savedOpen = new Map(groups.map(group => [group, group.open]));
  let visible = 0;
  for (const group of groups) {
    let count = 0;
    for (const paper of group.querySelectorAll('.paper')) {
      const matchesTopic = topic.value === 'all' || group.dataset.topic === topic.value;
      const matchesRole = roleFilter === 'all' || paper.dataset.lead === 'true';
      const matchesTerms = terms.every(term => searchText.get(paper).includes(term));
      const matches = matchesTopic && matchesRole && matchesTerms;
      paper.hidden = !matches;
      if (matches) count++;
    }
    group.hidden = count === 0;
    group.querySelector('.group-count').textContent = `${count} ${count === 1 ? 'paper' : 'papers'}`;
    const yearsEl = group.querySelector('.group-years');
    if (yearsEl) yearsEl.hidden = active;
    if (active && count) group.open = true;
    else if (!active && savedOpen) group.open = savedOpen.get(group);
    visible += count;
  }
  if (!active) savedOpen = null;
  status.textContent = active ? `${visible} of ${papers.length} publications` : `${papers.length} publications across ${groups.length} research areas`;
  document.querySelector('#no-results').hidden = visible !== 0;
  syncToggleAllLabel();
}

function setRoleFilter(nextRole) {
  roleFilter = nextRole;
  for (const button of roleButtons) {
    const selected = button.dataset.roleFilter === roleFilter;
    button.classList.toggle('is-active', selected);
    button.setAttribute('aria-pressed', String(selected));
  }
  filterPublications();
}

document.querySelector('.publication-tools').hidden = false;
document.querySelector('.publication-bar').hidden = false;
search.addEventListener('input', filterPublications);
topic.addEventListener('change', filterPublications);
for (const button of roleButtons) {
  button.addEventListener('click', () => setRoleFilter(button.dataset.roleFilter));
}
if (toggleAllButton) {
  toggleAllButton.addEventListener('click', () => {
    const visibleGroups = groups.filter(group => !group.hidden);
    const shouldOpen = !visibleGroups.every(group => group.open);
    for (const group of visibleGroups) group.open = shouldOpen;
    syncToggleAllLabel();
  });
}
for (const group of groups) {
  group.addEventListener('toggle', syncToggleAllLabel);
}
document.querySelector('#clear-search').addEventListener('click', () => {
  search.value = '';
  topic.value = 'all';
  setRoleFilter('all');
  search.focus();
});
filterPublications();

// Optional enhancement: citation data is already present in the HTML.
async function repoStars(element) {
  const repo = element.dataset.repo;
  const key = `repo-stars:${repo}`;
  let cached;
  try { cached = JSON.parse(localStorage.getItem(key)); } catch { /* Storage may be unavailable. */ }
  const show = count => { element.textContent = `★ ${count.toLocaleString('en-GB')}`; };
  if (Number.isInteger(cached?.count)) show(cached.count);
  if (cached && Date.now() - cached.at < 86400000) return;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 5000);
  try {
    const response = await fetch(`https://api.github.com/repos/${repo}`, { signal: controller.signal });
    if (!response.ok) return;
    const data = await response.json();
    if (!Number.isInteger(data.stargazers_count)) return;
    show(data.stargazers_count);
    try { localStorage.setItem(key, JSON.stringify({ count: data.stargazers_count, at: Date.now() })); } catch { /* Optional cache. */ }
  } catch { /* The Code link remains usable without a star count. */ }
  finally { clearTimeout(timeout); }
}
document.querySelectorAll('.github-stars').forEach(repoStars);

// Research evolution streamgraph progressive enhancement.
(function initResearchRiver() {
  const dataEl = document.querySelector('#river-data');
  const svg = document.querySelector('#river-svg');
  const controls = document.querySelector('.river-controls');
  if (!dataEl || !svg || !controls) return;
  let data;
  try { data = JSON.parse(dataEl.textContent); } catch { return; }
  const { years, themes } = data;
  if (!Array.isArray(years) || !Array.isArray(themes) || years.length < 2) return;

  const modeButtons = [...document.querySelectorAll('[data-river-mode]')];
  const pills = [...document.querySelectorAll('.river-pill[data-topic]')];
  const resetBtn = document.querySelector('#river-reset');
  const jumpBtn = document.querySelector('#river-jump');
  const cardsEl = document.querySelector('#river-cards');
  const headingEl = document.querySelector('#river-spotlight-label');
  const noteLead = document.querySelector('#river-note-lead');
  const tooltip = document.querySelector('#river-tooltip');
  const frame = svg.closest('.river-frame');
  let mode = 'works';
  let activeTopic = null;

  const SVG_NS = 'http://www.w3.org/2000/svg';
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

  function makeSpark(vals, color) {
    if (!vals) return '<span class="spark-na">GS only</span>';
    const w = 88, h = 26, p = 3.5;
    const mx = Math.max(...vals, 1);
    const pts = vals.map((v, i) => [p + ((w - 2 * p) * i) / (vals.length - 1), h - p - (v / mx) * (h - 2 * p)]);
    const poly = pts.map(pt => `${pt[0].toFixed(1)},${pt[1].toFixed(1)}`).join(' ');
    const last = pts[pts.length - 1];
    return `<svg class="spark-svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true"><polyline points="${poly}" fill="none" stroke="${esc(color)}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" /><circle cx="${last[0].toFixed(1)}" cy="${last[1].toFixed(1)}" r="2.8" fill="${esc(color)}" /></svg>`;
  }

  function relaxYs(items, minGap, topBound, botBound) {
    const ordered = [...items].sort((a, b) => a.targetY - b.targetY);
    for (let i = 1; i < ordered.length; i++) {
      if (ordered[i].y - ordered[i - 1].y < minGap) ordered[i].y = ordered[i - 1].y + minGap;
    }
    if (ordered.length && ordered[ordered.length - 1].y > botBound) {
      const shift = ordered[ordered.length - 1].y - botBound;
      ordered.forEach(it => { it.y -= shift; });
    }
    if (ordered.length && ordered[0].y < topBound) {
      const shift = topBound - ordered[0].y;
      ordered.forEach(it => { it.y += shift; });
    }
    for (let i = 1; i < ordered.length; i++) {
      if (ordered[i].y - ordered[i - 1].y < minGap) ordered[i].y = ordered[i - 1].y + minGap;
    }
    return ordered;
  }

  function renderCards() {
    let list;
    if (activeTopic) {
      const theme = themes.find(t => t.id === activeTopic);
      list = theme ? theme.papers.slice(0, 4) : [];
      headingEl.innerHTML = `${esc(theme ? theme.short_label : '')} · <span>top ${list.length} papers</span>`;
    } else {
      list = themes.map(t => t.papers.find(p => p.spark && Math.max(...p.spark) > 0) || t.papers[0]).filter(Boolean);
      headingEl.innerHTML = `Representative trajectories · <span>${years[0]} → ${years[years.length - 1]}</span>`;
    }
    cardsEl.innerHTML = list.map(p => {
      const tip = p.spark ? `${p.full_title} · OA ${p.spark.join('→')}` : p.full_title;
      return `<a class="river-card" href="#paper-${esc(p.id)}" data-topic="${esc(p.topic)}" title="${esc(tip)}">` +
        `<div class="river-card-copy"><div class="river-card-title"><span class="river-dot" style="background:${esc(p.color)}"></span><span>${esc(p.title)}</span></div>` +
        `<div class="river-card-meta">${esc(p.venue)} · ${p.gs_cites.toLocaleString('en-GB')} cites</div></div>` +
        `${makeSpark(p.spark, p.color)}</a>`;
    }).join('');
    cardsEl.querySelectorAll('.river-card').forEach(link => {
      link.addEventListener('click', () => {
        const target = document.querySelector(link.getAttribute('href'));
        const details = target?.closest('details.publication-group');
        if (details && !details.open) {
          details.open = true;
          syncToggleAllLabel();
        }
      });
    });
  }

  function renderRiver() {
    const compact = window.innerWidth <= 640;
    const W = compact ? 420 : 960;
    const H = compact ? 186 : 224;
    const padL = compact ? 38 : 46;
    const padR = compact ? 38 : 232;
    const padT = compact ? 16 : 24;
    const padB = compact ? 44 : 48;
    const plotW = W - padL - padR, plotH = H - padT - padB;
    const xs = years.map((_, i) => padL + (plotW * i) / (years.length - 1));
    const totals = years.map((_, yi) => themes.reduce((sum, t) => sum + t[mode][yi], 0));
    const maxTotal = Math.max(...totals, 1);

    const bands = themes.map(t => ({ id: t.id, label: t.short_label, color: t.color, vals: t[mode], y0: [], y1: [] }));
    years.forEach((_, yi) => {
      const colH = (totals[yi] / maxTotal) * plotH;
      let cur = padT + (plotH - colH) / 2;
      bands.forEach(b => {
        const h = totals[yi] ? (b.vals[yi] / totals[yi]) * colH : 0;
        b.y0.push(cur);
        b.y1.push(cur + h);
        cur += h;
      });
    });

    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    const parts = [];
    const unit = mode === 'works' ? 'papers' : 'cites';
    years.forEach((yr, yi) => {
      const x = xs[yi];
      parts.push(`<line class="river-guide" x1="${x.toFixed(1)}" y1="${padT - 6}" x2="${x.toFixed(1)}" y2="${H - padB + 8}" />`);
      parts.push(`<text class="river-year" x="${x.toFixed(1)}" y="${H - 22}" text-anchor="middle">${yr}</text>`);
      parts.push(`<text class="river-total" x="${x.toFixed(1)}" y="${H - 5}" text-anchor="middle">${totals[yi].toLocaleString('en-GB')} ${unit}</text>`);
    });

    const callouts = [];
    bands.forEach(b => {
      const topPts = xs.map((x, i) => [x, b.y0[i]]);
      const botPts = xs.map((x, i) => [x, b.y1[i]]);
      const d = [`M ${topPts[0][0].toFixed(1)} ${topPts[0][1].toFixed(1)}`];
      for (let i = 0; i < topPts.length - 1; i++) {
        const xm = (topPts[i][0] + topPts[i + 1][0]) / 2;
        d.push(`C ${xm.toFixed(1)} ${topPts[i][1].toFixed(1)}, ${xm.toFixed(1)} ${topPts[i + 1][1].toFixed(1)}, ${topPts[i + 1][0].toFixed(1)} ${topPts[i + 1][1].toFixed(1)}`);
      }
      d.push(`L ${botPts[botPts.length - 1][0].toFixed(1)} ${botPts[botPts.length - 1][1].toFixed(1)}`);
      for (let i = botPts.length - 1; i > 0; i--) {
        const xm = (botPts[i][0] + botPts[i - 1][0]) / 2;
        d.push(`C ${xm.toFixed(1)} ${botPts[i][1].toFixed(1)}, ${xm.toFixed(1)} ${botPts[i - 1][1].toFixed(1)}, ${botPts[i - 1][0].toFixed(1)} ${botPts[i - 1][1].toFixed(1)}`);
      }
      d.push('Z');
      const dim = activeTopic && activeTopic !== b.id;
      parts.push(`<path class="river-band${dim ? ' is-dimmed' : ''}" data-topic="${esc(b.id)}" d="${d.join(' ')}" fill="${esc(b.color)}" fill-opacity="${activeTopic === b.id ? '0.96' : '0.88'}"><title>${esc(b.label)}: ${b.vals.join(' → ')}</title></path>`);
      const midY = (b.y0[b.y0.length - 1] + b.y1[b.y1.length - 1]) / 2;
      callouts.push({ id: b.id, label: b.label, color: b.color, val: b.vals[b.vals.length - 1], targetY: midY, y: midY });
    });

    if (!compact) {
      const xEnd = xs[xs.length - 1];
      relaxYs(callouts, 26, 26, H - padB - 6).forEach(c => {
        const dim = activeTopic && activeTopic !== c.id;
        parts.push(
          `<g class="river-callout${dim ? ' is-dimmed' : ''}" data-topic="${esc(c.id)}">` +
          `<path class="river-leader" d="M ${(xEnd + 3).toFixed(1)} ${c.targetY.toFixed(1)} C ${(xEnd + 14).toFixed(1)} ${c.targetY.toFixed(1)}, ${(xEnd + 14).toFixed(1)} ${c.y.toFixed(1)}, ${(xEnd + 25).toFixed(1)} ${c.y.toFixed(1)}" stroke="${esc(c.color)}" />` +
          `<circle cx="${(xEnd + 29).toFixed(1)}" cy="${c.y.toFixed(1)}" r="3.4" fill="${esc(c.color)}" />` +
          `<text class="river-callout-text" x="${(xEnd + 39).toFixed(1)}" y="${(c.y + 4).toFixed(1)}">${esc(c.label)} <tspan class="river-callout-val">· ${c.val.toLocaleString('en-GB')}</tspan></text></g>`
        );
      });
    }

    svg.innerHTML = parts.join('');
    const bindTopicClick = el => {
      const tid = el.dataset.topic;
      el.addEventListener('click', () => setTopic(activeTopic === tid ? null : tid));
    };
    svg.querySelectorAll('.river-band').forEach(path => {
      const tid = path.dataset.topic;
      const b = bands.find(x => x.id === tid);
      bindTopicClick(path);
      path.addEventListener('mousemove', e => {
        if (!tooltip || !frame) return;
        const rect = frame.getBoundingClientRect();
        tooltip.innerHTML = `<strong>${esc(b.label)}</strong><span>${years.map((y, i) => `${y}: ${b.vals[i].toLocaleString('en-GB')}`).join(' · ')}</span>`;
        tooltip.hidden = false;
        const x = Math.min(Math.max(e.clientX - rect.left + 12, 8), Math.max(8, rect.width - tooltip.offsetWidth - 8));
        const y = Math.max(e.clientY - rect.top - tooltip.offsetHeight - 10, 8);
        tooltip.style.left = `${x}px`;
        tooltip.style.top = `${y}px`;
      });
      path.addEventListener('mouseleave', () => { if (tooltip) tooltip.hidden = true; });
    });
    svg.querySelectorAll('.river-callout').forEach(bindTopicClick);
    svg.setAttribute('xmlns', SVG_NS);
  }

  function setTopic(next) {
    activeTopic = next;
    for (const pill of pills) {
      const isActive = pill.dataset.topic === activeTopic;
      pill.classList.toggle('is-active', isActive);
      pill.classList.toggle('is-dimmed', Boolean(activeTopic && !isActive));
      pill.setAttribute('aria-pressed', String(isActive));
    }
    if (resetBtn) resetBtn.hidden = !activeTopic;
    if (jumpBtn) jumpBtn.hidden = !activeTopic;
    renderRiver();
    renderCards();
  }

  function setMode(next) {
    mode = next;
    for (const btn of modeButtons) {
      const selected = btn.dataset.riverMode === mode;
      btn.classList.toggle('is-active', selected);
      btn.setAttribute('aria-pressed', String(selected));
    }
    if (noteLead) {
      noteLead.textContent = mode === 'works'
        ? 'Stream width tracks curated publications by year.'
        : 'Stream width tracks yearly citations across matched papers.';
    }
    pills.forEach(pill => {
      const t = themes.find(x => x.id === pill.dataset.topic);
      const countEl = pill.querySelector('.river-pill-count');
      if (t && countEl) {
        countEl.textContent = mode === 'works'
          ? String(t.total_works)
          : t.cites.reduce((a, b) => a + b, 0).toLocaleString('en-GB');
      }
    });
    renderRiver();
  }

  controls.hidden = false;
  modeButtons.forEach(btn => btn.addEventListener('click', () => setMode(btn.dataset.riverMode)));
  pills.forEach(pill => pill.addEventListener('click', () => setTopic(activeTopic === pill.dataset.topic ? null : pill.dataset.topic)));
  if (resetBtn) resetBtn.addEventListener('click', () => setTopic(null));
  if (jumpBtn) {
    jumpBtn.addEventListener('click', () => {
      if (!activeTopic || !topic) return;
      topic.value = activeTopic;
      setRoleFilter('all');
      document.querySelector('#publications')?.scrollIntoView({ behavior: 'smooth' });
    });
  }
  let lastCompact = window.innerWidth <= 640;
  window.addEventListener('resize', () => {
    const nowCompact = window.innerWidth <= 640;
    if (nowCompact !== lastCompact) {
      lastCompact = nowCompact;
      renderRiver();
    }
  });
  renderRiver();
  renderCards();
})();
