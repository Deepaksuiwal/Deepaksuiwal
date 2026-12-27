#!/usr/bin/env node
/**
 * Generate Ivory Slate GitHub Statistics SVG assets & verified JSON data
 * from live GitHub REST & GraphQL APIs. Fail-safe: exits non-zero before
 * writing if any GitHub API call fails so committed assets are preserved.
 */

import { execSync } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "..");
const STATS_DIR = path.join(ROOT, "assets", "statistics");
const DIRS = ["icons", "cards", "charts", "animations", "data"].map((d) =>
  path.join(STATS_DIR, d)
);

const USERNAME = process.env.GITHUB_USERNAME || "Deepaksuiwal";

function resolveToken() {
  if (process.env.GITHUB_TOKEN && process.env.GITHUB_TOKEN.trim()) {
    return process.env.GITHUB_TOKEN.trim();
  }
  try {
    return execSync("gh auth token", { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim();
  } catch {
    return "";
  }
}

const TOKEN = resolveToken();
if (!TOKEN) {
  console.error("Error: GITHUB_TOKEN is missing and `gh auth token` is unavailable.");
  process.exit(1);
}

const PALETTE = {
  bg: "#FFFFFF",
  ivory: "#F8FAFC",
  secBg: "#F1F5F9",
  primary: "#0F172A",
  secondary: "#475569",
  muted: "#64748B",
  accent: "#2563EB",
  deepBlue: "#1D4ED8",
  softBlue: "#EFF6FF",
  conn: "#BFDBFE",
  border: "#E2E8F0",
  green: "#16A34A",
  greenBg: "#F0FDF4",
  greenBorder: "#BBF7D0",
  ramp: ["#F1F5F9", "#DBEAFE", "#93C5FD", "#60A5FA", "#2563EB"],
};

const FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif";
const FONT_MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace";

const LANG_COLORS = {
  HTML: "#E34C26",
  TypeScript: "#3178C6",
  JavaScript: "#EAB308",
  Python: "#3572A5",
  CSS: "#563D7C",
  Shell: "#475569",
  Markdown: "#0F172A",
};

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function ghGraphQL(query) {
  const res = await fetch("https://api.github.com/graphql", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${TOKEN}`,
      "Content-Type": "application/json",
      "User-Agent": "Deepaksuiwal-Stats-Generator",
    },
    body: JSON.stringify({ query }),
  });
  if (!res.ok) {
    throw new Error(`GraphQL HTTP ${res.status}: ${await res.text()}`);
  }
  const json = await res.json();
  if (json.errors?.length || !json.data?.user) {
    throw new Error(`GraphQL payload error: ${JSON.stringify(json.errors || json)}`);
  }
  return json.data.user;
}

async function ghRest(endpoint) {
  const res = await fetch(`https://api.github.com${endpoint}`, {
    headers: {
      Authorization: `Bearer ${TOKEN}`,
      Accept: "application/vnd.github+json",
      "User-Agent": "Deepaksuiwal-Stats-Generator",
    },
  });
  if (!res.ok) {
    throw new Error(`REST ${endpoint} HTTP ${res.status}: ${await res.text()}`);
  }
  return res.json();
}

function computeStreaks(days) {
  let longest = 0;
  let longestStart = "";
  let longestEnd = "";
  let cur = 0;
  let runStart = "";
  let activeDays = 0;
  let maxDay = { contributionCount: 0, date: "" };

  for (const d of days) {
    const c = d.contributionCount;
    if (c > 0) {
      activeDays++;
      if (cur === 0) runStart = d.date;
      cur++;
      if (cur > longest) {
        longest = cur;
        longestStart = runStart;
        longestEnd = d.date;
      }
      if (c >= maxDay.contributionCount) {
        maxDay = { contributionCount: c, date: d.date };
      }
    } else {
      cur = 0;
    }
  }

  let currentStreak = 0;
  let idx = days.length - 1;
  if (idx >= 0 && days[idx].contributionCount === 0 && idx > 0 && days[idx - 1].contributionCount > 0) {
    idx -= 1;
  }
  while (idx >= 0 && days[idx].contributionCount > 0) {
    currentStreak++;
    idx--;
  }

  return { longest, longestStart, longestEnd, currentStreak, activeDays, maxDay };
}

function rampLevel(count, maxCount) {
  if (count <= 0) return 0;
  if (maxCount <= 4) return Math.min(4, count);
  const r = count / maxCount;
  if (r <= 0.25) return 1;
  if (r <= 0.5) return 2;
  if (r <= 0.75) return 3;
  return 4;
}

function shortMonth(ym) {
  const names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const m = Number(ym.split("-")[1]) - 1;
  return names[m] || ym;
}

function formatAction(evType) {
  switch (evType) {
    case "PushEvent":
      return "Push";
    case "PullRequestEvent":
      return "Pull Request";
    case "CreateEvent":
      return "Created";
    case "IssuesEvent":
      return "Issue";
    case "ReleaseEvent":
      return "Release";
    case "WatchEvent":
      return "Starred";
    case "ForkEvent":
      return "Forked";
    default:
      return evType.replace(/Event$/, "");
  }
}

function iconPath(kind) {
  if (kind === "repos") {
    return '<path d="M-7 -8h10a3 3 0 0 1 3 3v13a1 1 0 0 1-1 1H-5a3 3 0 0 1-3-3V-5a3 3 0 0 1 1-3zm1 13h11M-3 -4h6" fill="none" stroke="#2563EB" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>';
  }
  if (kind === "commits") {
    return '<circle cx="0" cy="0" r="4" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.9"/><path d="M-10 0h6M4 0h6" stroke="#2563EB" stroke-width="1.9" stroke-linecap="round"/>';
  }
  if (kind === "prs") {
    return '<circle cx="-5" cy="-5" r="2.5" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.8"/><circle cx="-5" cy="5" r="2.5" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.8"/><circle cx="5" cy="5" r="2.5" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.8"/><path d="M-5 -2.5v5M5 2.5v-4a3 3 0 0 0-3-3h-2" fill="none" stroke="#2563EB" stroke-width="1.8" stroke-linecap="round"/>';
  }
  if (kind === "streak") {
    return '<path d="M1 -9L-6 1h6l-1 8 7-10h-6l1-8z" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.8" stroke-linejoin="round"/>';
  }
  if (kind === "languages") {
    return '<path d="M-4 -4l-4 4 4 4M4 -4l4 4-4 4M1 -6l-2 12" fill="none" stroke="#2563EB" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>';
  }
  if (kind === "calendar") {
    return '<rect x="-8" y="-7" width="16" height="15" rx="2" fill="none" stroke="#2563EB" stroke-width="1.8"/><path d="M-8 -2h16M-4 -9v3M4 -9v3" stroke="#2563EB" stroke-width="1.8" stroke-linecap="round"/>';
  }
  // activity
  return '<path d="M-10 1h4l2.5 -6 3 10 2.5 -4h6" fill="none" stroke="#2563EB" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>';
}

function writeIcons() {
  const specs = {
    "repos.svg": ["Repositories Icon", "repos"],
    "commits.svg": ["Commits Icon", "commits"],
    "prs.svg": ["Pull Requests Icon", "prs"],
    "streak.svg": ["Contribution Streak Icon", "streak"],
    "languages.svg": ["Top Languages Icon", "languages"],
    "activity.svg": ["Recent Activity Icon", "activity"],
    "calendar.svg": ["Contribution Calendar Icon", "calendar"],
  };
  for (const [fname, [label, kind]] of Object.entries(specs)) {
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="44" height="44" viewBox="0 0 44 44" role="img" aria-label="${esc(label)}"><rect x="1" y="1" width="42" height="42" rx="11" fill="${PALETTE.softBlue}" stroke="${PALETTE.conn}" stroke-width="1.2"/><g transform="translate(22,22)">${iconPath(kind)}</g></svg>`;
    fs.writeFileSync(path.join(STATS_DIR, "icons", fname), svg);
  }
}

function buildHeaderSvg(animated = true) {
  const anim = animated
    ? `<g clip-path="url(#stHead_clip)"><rect x="-220" y="107.5" width="240" height="3.5" rx="1.75" fill="url(#stHead_line)"><animate attributeName="x" values="-220;850" dur="9.5s" repeatCount="indefinite"/></rect></g>`
    : "";
  return `<svg xmlns="http://www.w3.org/2000/svg" width="860" height="128" viewBox="0 0 860 128" role="img" aria-label="09 / DEVELOPMENT ANALYTICS — GitHub Statistics">
  <defs>
    <linearGradient id="stHead_line" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="${PALETTE.accent}" stop-opacity="0"/>
      <stop offset="50%" stop-color="${PALETTE.accent}" stop-opacity="1"/>
      <stop offset="100%" stop-color="${PALETTE.accent}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="stHead_clip"><rect x="24" y="108" width="812" height="3" rx="1.5"/></clipPath>
  </defs>
  <rect x="1" y="1" width="858" height="126" rx="14" fill="${PALETTE.bg}" stroke="${PALETTE.border}" stroke-width="1.3"/>
  <rect x="24" y="16" width="246" height="24" rx="12" fill="${PALETTE.softBlue}" stroke="${PALETTE.conn}" stroke-width="1"/>
  <text x="147" y="32" text-anchor="middle" font-family="${FONT_MONO}" font-size="11.5" font-weight="700" fill="${PALETTE.accent}" letter-spacing="0.9">09 / DEVELOPMENT ANALYTICS</text>
  <text x="24" y="71" font-family="${FONT_SANS}" font-size="27" font-weight="800" fill="${PALETTE.primary}" letter-spacing="-0.6">GitHub Statistics</text>
  <text x="24" y="96" font-family="${FONT_SANS}" font-size="14.5" font-weight="500" fill="${PALETTE.muted}">Live repository metrics, contribution velocity, and language distribution.</text>
  <rect x="24" y="108" width="812" height="2.5" rx="1.25" fill="${PALETTE.border}"/>
  <rect x="24" y="108" width="184" height="2.5" rx="1.25" fill="${PALETTE.accent}"/>
  ${anim}
</svg>`;
}

function buildDividerSvg(animated = true) {
  const anim = animated
    ? `<g clip-path="url(#stFoot_c)"><rect x="40" y="14.5" width="170" height="3.5" rx="1.75" fill="url(#stFoot_g)"><animate attributeName="x" values="40;650" dur="8.5s" repeatCount="indefinite"/></rect></g>`
    : "";
  return `<svg xmlns="http://www.w3.org/2000/svg" width="860" height="86" viewBox="0 0 860 86" role="img" aria-label="Consistent building. Transparent metrics. Real progress.">
  <defs>
    <linearGradient id="stFoot_g" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="${PALETTE.accent}" stop-opacity="0"/>
      <stop offset="50%" stop-color="${PALETTE.accent}" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="${PALETTE.accent}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="stFoot_c"><rect x="190" y="15" width="480" height="2.5" rx="1.25"/></clipPath>
  </defs>
  <rect x="1" y="1" width="858" height="84" rx="14" fill="${PALETTE.ivory}" stroke="${PALETTE.border}" stroke-width="1.3"/>
  <rect x="190" y="15" width="480" height="2.5" rx="1.25" fill="${PALETTE.border}"/>
  ${anim}
  <text x="430" y="46" text-anchor="middle" font-family="${FONT_SANS}" font-size="16.5" font-weight="700" fill="${PALETTE.primary}" letter-spacing="-0.2">Consistent building. <tspan fill="${PALETTE.accent}">Transparent metrics.</tspan> Real progress.</text>
  <text x="430" y="68" text-anchor="middle" font-family="${FONT_MONO}" font-size="11" font-weight="700" fill="${PALETTE.muted}" letter-spacing="1.1">SYNCED DAILY FROM GITHUB API VIA ACTIONS</text>
</svg>`;
}

function buildOverviewCard(data, animated = true) {
  const kpis = [
    ["PUBLIC REPOS", String(data.publicRepos)],
    ["YEARLY CONTRIBS", String(data.totalContributions)],
    ["COMMITS (1Y)", String(data.commitsYear)],
    ["PULL REQUESTS", String(data.pullRequestsYear)],
    ["STARS · FORKS", `${data.totalStars} · ${data.totalForks}`],
    ["ACTIVE DAYS (1Y)", String(data.activeDays)],
  ];
  const cells = kpis
    .map(([lbl, val], idx) => {
      const col = idx % 2;
      const row = Math.floor(idx / 2);
      const x = 20 + col * 194;
      const y = 76 + row * 58;
      return `<rect x="${x}" y="${y}" width="184" height="50" rx="10" fill="${PALETTE.ivory}" stroke="${PALETTE.border}" stroke-width="1.1"/>
        <text x="${x + 12}" y="${y + 18}" font-family="${FONT_MONO}" font-size="9.5" font-weight="700" fill="${PALETTE.muted}">${esc(lbl)}</text>
        <text x="${x + 12}" y="${y + 40}" font-family="${FONT_SANS}" font-size="18.5" font-weight="800" fill="${PALETTE.primary}">${esc(val)}</text>`;
    })
    .join("");
  const borderAnim = animated
    ? `<animate attributeName="stroke" values="#E2E8F0;#2563EB;#E2E8F0;#E2E8F0" keyTimes="0;0.25;0.55;1" dur="10s" repeatCount="indefinite"/>`
    : "";
  return `<svg xmlns="http://www.w3.org/2000/svg" width="420" height="264" viewBox="0 0 420 264" role="img" aria-label="GitHub Overview Statistics for ${esc(USERNAME)}">
  <rect x="1" y="1" width="418" height="262" rx="16" fill="${PALETTE.bg}" stroke="${PALETTE.border}" stroke-width="1.5">${borderAnim}</rect>
  <rect x="20" y="18" width="38" height="38" rx="10" fill="${PALETTE.softBlue}" stroke="${PALETTE.conn}" stroke-width="1.1"/>
  <g transform="translate(39, 37) scale(0.85)">${iconPath("repos")}</g>
  <text x="68" y="34" font-family="${FONT_SANS}" font-size="16" font-weight="800" fill="${PALETTE.primary}">Overview &amp; Activity</text>
  <text x="68" y="52" font-family="${FONT_MONO}" font-size="10.5" font-weight="700" fill="${PALETTE.muted}">@${esc(USERNAME)} · SINCE ${esc(data.sinceLabel)}</text>
  <rect x="304" y="22" width="96" height="22" rx="11" fill="${PALETTE.greenBg}" stroke="${PALETTE.greenBorder}" stroke-width="1"/>
  <text x="352" y="37" text-anchor="middle" font-family="${FONT_MONO}" font-size="9.5" font-weight="700" fill="${PALETTE.green}">LIVE DATA</text>
  ${cells}
</svg>`;
}

function buildStreakCard(data, animated = true) {
  const borderAnim = animated
    ? `<animate attributeName="stroke" values="#E2E8F0;#E2E8F0;#2563EB;#E2E8F0" keyTimes="0;0.45;0.75;1" dur="10s" repeatCount="indefinite"/>`
    : "";
  const pct = Math.min(1, data.activeDays / 30);
  const r = 34;
  const circ = 2 * Math.PI * r;
  const dash = (circ * pct).toFixed(1);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="420" height="264" viewBox="0 0 420 264" role="img" aria-label="Contribution Streaks &amp; Cadence for ${esc(USERNAME)}">
  <rect x="1" y="1" width="418" height="262" rx="16" fill="${PALETTE.bg}" stroke="${PALETTE.border}" stroke-width="1.5">${borderAnim}</rect>
  <rect x="20" y="18" width="38" height="38" rx="10" fill="${PALETTE.softBlue}" stroke="${PALETTE.conn}" stroke-width="1.1"/>
  <g transform="translate(39, 37) scale(0.85)">${iconPath("streak")}</g>
  <text x="68" y="34" font-family="${FONT_SANS}" font-size="16" font-weight="800" fill="${PALETTE.primary}">Contribution Streaks</text>
  <text x="68" y="52" font-family="${FONT_MONO}" font-size="10.5" font-weight="700" fill="${PALETTE.muted}">CADENCE &amp; PEAK OUTPUT</text>
  <rect x="304" y="22" width="96" height="22" rx="11" fill="${PALETTE.softBlue}" stroke="${PALETTE.conn}" stroke-width="1"/>
  <text x="352" y="37" text-anchor="middle" font-family="${FONT_MONO}" font-size="9.5" font-weight="700" fill="${PALETTE.accent}">SYNC ${esc(data.syncedDate)}</text>

  <!-- Ring gauge on left -->
  <rect x="20" y="76" width="184" height="114" rx="12" fill="${PALETTE.ivory}" stroke="${PALETTE.border}" stroke-width="1.1"/>
  <g transform="translate(74, 133)">
    <circle r="${r}" fill="none" stroke="${PALETTE.border}" stroke-width="7"/>
    <circle r="${r}" fill="none" stroke="${PALETTE.accent}" stroke-width="7" stroke-linecap="round" stroke-dasharray="${dash} ${circ.toFixed(1)}" transform="rotate(-90)"/>
    <text y="5" text-anchor="middle" font-family="${FONT_SANS}" font-size="19" font-weight="800" fill="${PALETTE.primary}">${data.currentStreak}</text>
    <text y="19" text-anchor="middle" font-family="${FONT_MONO}" font-size="9" font-weight="700" fill="${PALETTE.muted}">DAYS</text>
  </g>
  <text x="122" y="122" font-family="${FONT_SANS}" font-size="13.5" font-weight="800" fill="${PALETTE.primary}">Current</text>
  <text x="122" y="139" font-family="${FONT_SANS}" font-size="13.5" font-weight="800" fill="${PALETTE.accent}">Streak</text>
  <text x="122" y="159" font-family="${FONT_MONO}" font-size="9.5" font-weight="600" fill="${PALETTE.muted}">Active: ${data.activeDays}d</text>

  <!-- Right metrics -->
  <rect x="216" y="76" width="184" height="53" rx="10" fill="${PALETTE.ivory}" stroke="${PALETTE.border}" stroke-width="1.1"/>
  <text x="228" y="94" font-family="${FONT_MONO}" font-size="9.5" font-weight="700" fill="${PALETTE.muted}">LONGEST STREAK</text>
  <text x="228" y="117" font-family="${FONT_SANS}" font-size="18" font-weight="800" fill="${PALETTE.primary}">${data.longestStreak} Days</text>

  <rect x="216" y="137" width="184" height="53" rx="10" fill="${PALETTE.ivory}" stroke="${PALETTE.border}" stroke-width="1.1"/>
  <text x="228" y="155" font-family="${FONT_MONO}" font-size="9.5" font-weight="700" fill="${PALETTE.muted}">PEAK SINGLE DAY</text>
  <text x="228" y="178" font-family="${FONT_SANS}" font-size="16.5" font-weight="800" fill="${PALETTE.primary}">${data.maxDay.contributionCount} <tspan font-size="11.5" font-weight="600" fill="${PALETTE.secondary}">(${esc(data.maxDay.date)})</tspan></text>

  <rect x="20" y="200" width="380" height="44" rx="10" fill="${PALETTE.softBlue}" stroke="${PALETTE.conn}" stroke-width="1"/>
  <text x="34" y="227" font-family="${FONT_MONO}" font-size="10.5" font-weight="700" fill="${PALETTE.deepBlue}">FOLLOWERS: ${data.followers} · FOLLOWING: ${data.following} · ISSUES: ${data.issuesYear}</text>
</svg>`;
}

function buildReposCard(data) {
  const rows = data.topRepos.slice(0, 5).map((r, i) => {
    const y = 76 + i * 36;
    const lang = r.primaryLanguage || "Markdown";
    const col = LANG_COLORS[lang] || PALETTE.accent;
    const nm = r.name.length > 22 ? r.name.slice(0, 20) + ".." : r.name;
    return `<rect x="20" y="${y}" width="380" height="30" rx="8" fill="${PALETTE.ivory}" stroke="${PALETTE.border}" stroke-width="1"/>
      <circle cx="34" cy="${y + 15}" r="4.5" fill="${col}"/>
      <text x="46" y="${y + 19.5}" font-family="${FONT_SANS}" font-size="12.5" font-weight="700" fill="${PALETTE.primary}">${esc(nm)}</text>
      <text x="260" y="${y + 19}" font-family="${FONT_MONO}" font-size="10.5" font-weight="600" fill="${PALETTE.secondary}">${esc(lang)}</text>
      <text x="388" y="${y + 19}" text-anchor="end" font-family="${FONT_MONO}" font-size="10" font-weight="600" fill="${PALETTE.muted}">${esc(r.pushedAt.slice(0, 10))}</text>`;
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="420" height="270" viewBox="0 0 420 270" role="img" aria-label="Recently Active Public Repositories">
  <rect x="1" y="1" width="418" height="268" rx="16" fill="${PALETTE.bg}" stroke="${PALETTE.border}" stroke-width="1.5"/>
  <rect x="20" y="18" width="38" height="38" rx="10" fill="${PALETTE.softBlue}" stroke="${PALETTE.conn}" stroke-width="1.1"/>
  <g transform="translate(39, 37) scale(0.85)">${iconPath("repos")}</g>
  <text x="68" y="34" font-family="${FONT_SANS}" font-size="16" font-weight="800" fill="${PALETTE.primary}">Active Repositories</text>
  <text x="68" y="52" font-family="${FONT_MONO}" font-size="10.5" font-weight="700" fill="${PALETTE.muted}">RECENTLY UPDATED PUBLIC REPOS</text>
  ${rows.join("")}
</svg>`;
}

function buildRecentActivityCard(data) {
  const rows = data.recentEvents.slice(0, 5).map((e, i) => {
    const y = 76 + i * 36;
    const repo = e.repo.length > 22 ? e.repo.slice(0, 20) + ".." : e.repo;
    return `<rect x="20" y="${y}" width="380" height="30" rx="8" fill="${PALETTE.ivory}" stroke="${PALETTE.border}" stroke-width="1"/>
      <rect x="28" y="${y + 6}" width="78" height="18" rx="9" fill="${PALETTE.softBlue}" stroke="${PALETTE.conn}" stroke-width="0.9"/>
      <text x="67" y="${y + 18.5}" text-anchor="middle" font-family="${FONT_MONO}" font-size="9.5" font-weight="700" fill="${PALETTE.accent}">${esc(e.action.toUpperCase())}</text>
      <text x="116" y="${y + 19.5}" font-family="${FONT_SANS}" font-size="12.5" font-weight="700" fill="${PALETTE.primary}">${esc(repo)}</text>
      <text x="388" y="${y + 19}" text-anchor="end" font-family="${FONT_MONO}" font-size="10" font-weight="600" fill="${PALETTE.muted}">${esc(e.date)}</text>`;
  });
  return `<svg xmlns="http://www.w3.org/2000/svg" width="420" height="270" viewBox="0 0 420 270" role="img" aria-label="Recent Public GitHub Activity">
  <rect x="1" y="1" width="418" height="268" rx="16" fill="${PALETTE.bg}" stroke="${PALETTE.border}" stroke-width="1.5"/>
  <rect x="20" y="18" width="38" height="38" rx="10" fill="${PALETTE.softBlue}" stroke="${PALETTE.conn}" stroke-width="1.1"/>
  <g transform="translate(39, 37) scale(0.85)">${iconPath("activity")}</g>
  <text x="68" y="34" font-family="${FONT_SANS}" font-size="16" font-weight="800" fill="${PALETTE.primary}">Recent Activity</text>
  <text x="68" y="52" font-family="${FONT_MONO}" font-size="10.5" font-weight="700" fill="${PALETTE.muted}">LATEST PUBLIC GITHUB EVENTS</text>
  ${rows.join("")}
</svg>`;
}

function buildLanguageChart(data, animated = true) {
  const barW = 812;
  let curX = 24;
  const segs = data.languages.map((l, idx) => {
    const w = Math.max(4, (l.pct / 100) * barW);
    const rx = idx === 0 ? 6 : 0;
    const s = `<rect x="${curX.toFixed(1)}" y="78" width="${w.toFixed(1)}" height="16" rx="${rx}" fill="${l.color}"/>`;
    curX += w;
    return s;
  });

  const legend = data.languages.slice(0, 6).map((l, idx) => {
    const col = idx % 3;
    const row = Math.floor(idx / 3);
    const lx = 24 + col * 274;
    const ly = 114 + row * 42;
    return `<rect x="${lx}" y="${ly}" width="260" height="34" rx="9" fill="${PALETTE.ivory}" stroke="${PALETTE.border}" stroke-width="1"/>
      <circle cx="${lx + 16}" cy="${ly + 17}" r="5.5" fill="${l.color}"/>
      <text x="${lx + 30}" y="${ly + 21.5}" font-family="${FONT_SANS}" font-size="13" font-weight="700" fill="${PALETTE.primary}">${esc(l.name)}</text>
      <text x="${lx + 246}" y="${ly + 21.5}" text-anchor="end" font-family="${FONT_MONO}" font-size="11.5" font-weight="700" fill="${PALETTE.secondary}">${l.pct.toFixed(1)}%</text>`;
  });

  const shimmer = animated
    ? `<rect x="24" y="78" width="120" height="16" fill="#FFFFFF" opacity="0.22"><animate attributeName="x" values="-120;860" dur="7.5s" repeatCount="indefinite"/></rect>`
    : "";

  return `<svg xmlns="http://www.w3.org/2000/svg" width="860" height="214" viewBox="0 0 860 214" role="img" aria-label="Language Distribution Across Public Repositories">
  <defs><clipPath id="langBarClip"><rect x="24" y="78" width="812" height="16" rx="8"/></clipPath></defs>
  <rect x="1" y="1" width="858" height="212" rx="16" fill="${PALETTE.bg}" stroke="${PALETTE.border}" stroke-width="1.4"/>
  <rect x="24" y="18" width="38" height="38" rx="10" fill="${PALETTE.softBlue}" stroke="${PALETTE.conn}" stroke-width="1.1"/>
  <g transform="translate(43, 37) scale(0.85)">${iconPath("languages")}</g>
  <text x="72" y="34" font-family="${FONT_SANS}" font-size="17" font-weight="800" fill="${PALETTE.primary}">Language Footprint</text>
  <text x="72" y="52" font-family="${FONT_MONO}" font-size="10.5" font-weight="700" fill="${PALETTE.muted}">MEASURED BY REPOSITORY CODE BYTES · NO ESTIMATES</text>
  <rect x="24" y="78" width="812" height="16" rx="8" fill="${PALETTE.secBg}"/>
  <g clip-path="url(#langBarClip)">${segs.join("")}${shimmer}</g>
  ${legend.join("")}
</svg>`;
}

function buildContributionCalendarChart(data, animated = true) {
  // Left side: 53-week matrix; Right side: Recent monthly velocity mini-bars
  const weeks = data.weeks;
  const maxDayCount = Math.max(1, data.maxDay.contributionCount);
  const cell = 10;
  const gap = 2;
  const gridX = 24;
  const gridY = 92;

  const rects = [];
  const monthLabels = [];
  let lastMonth = "";
  let lastLabelX = -100;
  weeks.forEach((w, wi) => {
    const firstDay = w.contributionDays[0];
    if (firstDay) {
      const m = shortMonth(firstDay.date.slice(0, 7));
      const lx = gridX + wi * (cell + gap);
      if (m !== lastMonth && wi < weeks.length - 1 && lx - lastLabelX >= 28) {
        lastMonth = m;
        lastLabelX = lx;
        monthLabels.push(
          `<text x="${lx}" y="${gridY - 8}" font-family="${FONT_MONO}" font-size="9.5" font-weight="700" fill="${PALETTE.muted}">${m}</text>`
        );
      } else if (m !== lastMonth) {
        lastMonth = m;
      }
    }
    w.contributionDays.forEach((d, di) => {
      const lvl = rampLevel(d.contributionCount, maxDayCount);
      const cx = gridX + wi * (cell + gap);
      const cy = gridY + di * (cell + gap);
      rects.push(
        `<rect x="${cx}" y="${cy}" width="${cell}" height="${cell}" rx="2.5" fill="${PALETTE.ramp[lvl]}"/>`
      );
    });
  });

  // Right side: Monthly Activity Bars (last 4 recent months)
  const months = data.monthly.slice(-4);
  const mMax = Math.max(1, ...months.map((m) => m.count));
  const bars = months.map((m, idx) => {
    const bx = 684 + idx * 38;
    const bh = Math.max(4, Math.round((m.count / mMax) * 58));
    const by = 172 - bh;
    const fill = m.count > 0 ? PALETTE.accent : PALETTE.secBg;
    return `<rect x="${bx}" y="${by}" width="24" height="${bh}" rx="4" fill="${fill}"/>
      <text x="${bx + 12}" y="${by - 6}" text-anchor="middle" font-family="${FONT_MONO}" font-size="10" font-weight="700" fill="${PALETTE.primary}">${m.count}</text>
      <text x="${bx + 12}" y="188" text-anchor="middle" font-family="${FONT_MONO}" font-size="9.5" font-weight="600" fill="${PALETTE.muted}">${shortMonth(m.month)}</text>`;
  });

  const pulse = animated
    ? `<circle cx="820" cy="36" r="4" fill="${PALETTE.green}"><animate attributeName="opacity" values="0.35;1;0.35" dur="3s" repeatCount="indefinite"/></circle>`
    : `<circle cx="820" cy="36" r="4" fill="${PALETTE.green}"/>`;

  return `<svg xmlns="http://www.w3.org/2000/svg" width="860" height="236" viewBox="0 0 860 236" role="img" aria-label="12-Month Contribution Calendar Heatmap for ${esc(USERNAME)}">
  <rect x="1" y="1" width="858" height="234" rx="16" fill="${PALETTE.bg}" stroke="${PALETTE.border}" stroke-width="1.4"/>
  <rect x="24" y="18" width="38" height="38" rx="10" fill="${PALETTE.softBlue}" stroke="${PALETTE.conn}" stroke-width="1.1"/>
  <g transform="translate(43, 37) scale(0.85)">${iconPath("calendar")}</g>
  <text x="72" y="34" font-family="${FONT_SANS}" font-size="17" font-weight="800" fill="${PALETTE.primary}">Contribution Activity Calendar</text>
  <text x="72" y="52" font-family="${FONT_MONO}" font-size="10.5" font-weight="700" fill="${PALETTE.muted}">${data.totalContributions} TOTAL CONTRIBUTIONS IN PAST 12 MONTHS</text>
  ${pulse}

  ${monthLabels.join("")}
  ${rects.join("")}

  <!-- Legend -->
  <text x="24" y="206" font-family="${FONT_MONO}" font-size="10" font-weight="600" fill="${PALETTE.muted}">Less</text>
  ${PALETTE.ramp
    .map((c, i) => `<rect x="${58 + i * 15}" y="197" width="11" height="11" rx="2.5" fill="${c}"/>`)
    .join("")}
  <text x="138" y="206" font-family="${FONT_MONO}" font-size="10" font-weight="600" fill="${PALETTE.muted}">More</text>

  <!-- Monthly breakdown panel -->
  <rect x="668" y="74" width="168" height="128" rx="12" fill="${PALETTE.ivory}" stroke="${PALETTE.border}" stroke-width="1.1"/>
  <text x="752" y="92" text-anchor="middle" font-family="${FONT_MONO}" font-size="9.5" font-weight="700" fill="${PALETTE.muted}">RECENT MONTHS</text>
  ${bars.join("")}
</svg>`;
}

function buildUnifiedDashboard(data) {
  // Compact 1200x210 top summary strip
  const pills = [
    ["PUBLIC REPOS", String(data.publicRepos)],
    ["1Y CONTRIBUTIONS", String(data.totalContributions)],
    ["COMMITS (1Y)", String(data.commitsYear)],
    ["ACTIVE DAYS", String(data.activeDays)],
    ["CURRENT STREAK", `${data.currentStreak}d`],
    ["LONGEST STREAK", `${data.longestStreak}d`],
  ];
  const cards = pills
    .map(([lbl, val], idx) => {
      const x = 24 + idx * 193;
      return `<rect x="${x}" y="70" width="181" height="86" rx="12" fill="${PALETTE.ivory}" stroke="${PALETTE.border}" stroke-width="1.2"/>
        <text x="${x + 16}" y="98" font-family="${FONT_MONO}" font-size="10.5" font-weight="700" fill="${PALETTE.muted}">${esc(lbl)}</text>
        <text x="${x + 16}" y="136" font-family="${FONT_SANS}" font-size="27" font-weight="800" fill="${PALETTE.primary}">${esc(val)}</text>`;
    })
    .join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="186" viewBox="0 0 1200 186" role="img" aria-label="GitHub Executive Analytics Summary for ${esc(USERNAME)}">
  <rect x="1" y="1" width="1198" height="184" rx="16" fill="${PALETTE.bg}" stroke="${PALETTE.border}" stroke-width="1.5"/>
  <text x="24" y="40" font-family="${FONT_SANS}" font-size="18" font-weight="800" fill="${PALETTE.primary}">Verified GitHub Analytics Snapshot</text>
  <rect x="980" y="20" width="196" height="26" rx="13" fill="${PALETTE.softBlue}" stroke="${PALETTE.conn}" stroke-width="1"/>
  <text x="1078" y="37" text-anchor="middle" font-family="${FONT_MONO}" font-size="10.5" font-weight="700" fill="${PALETTE.accent}">AUTO-UPDATED · ${esc(data.syncedDate)}</text>
  ${cards}
</svg>`;
}

async function main() {
  for (const d of DIRS) fs.mkdirSync(d, { recursive: true });

  const gqlQuery = `{
    user(login: "${USERNAME}") {
      login
      createdAt
      followers { totalCount }
      following { totalCount }
      repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, orderBy: {field: PUSHED_AT, direction: DESC}) {
        totalCount
        nodes {
          name
          stargazerCount
          forkCount
          pushedAt
          primaryLanguage { name color }
          languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
            edges { size node { name color } }
          }
        }
      }
      contributionsCollection {
        totalCommitContributions
        totalPullRequestContributions
        totalIssueContributions
        contributionCalendar {
          totalContributions
          weeks {
            contributionDays {
              contributionCount
              date
            }
          }
        }
      }
    }
  }`;

  const [user, eventsRaw] = await Promise.all([
    ghGraphQL(gqlQuery),
    ghRest(`/users/${USERNAME}/events/public?per_page=20`),
  ]);

  const repos = user.repositories.nodes;
  const cc = user.contributionsCollection;
  const weeks = cc.contributionCalendar.weeks;
  const days = weeks.flatMap((w) => w.contributionDays);
  const streaks = computeStreaks(days);

  const monthMap = new Map();
  for (const d of days) {
    const ym = d.date.slice(0, 7);
    monthMap.set(ym, (monthMap.get(ym) || 0) + d.contributionCount);
  }
  const monthly = [...monthMap.entries()]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([month, count]) => ({ month, count }));

  const langTotals = new Map();
  let totalBytes = 0;
  for (const r of repos) {
    for (const edge of r.languages.edges) {
      const name = edge.node.name;
      langTotals.set(name, (langTotals.get(name) || 0) + edge.size);
      totalBytes += edge.size;
    }
  }
  const languages = [...langTotals.entries()]
    .sort((a, b) => b[1] - a[1])
    .map(([name, bytes]) => ({
      name,
      bytes,
      pct: totalBytes > 0 ? (bytes / totalBytes) * 100 : 0,
      color: LANG_COLORS[name] || PALETTE.accent,
    }));

  const recentEvents = [];
  const seenKey = new Set();
  for (const ev of eventsRaw) {
    const repo = (ev.repo?.name || "").split("/").pop() || USERNAME;
    const action = formatAction(ev.type || "");
    const date = (ev.created_at || "").slice(0, 10);
    const key = `${action}:${repo}:${date}`;
    if (!seenKey.has(key)) {
      seenKey.add(key);
      recentEvents.push({ action, repo, date });
    }
  }

  const created = new Date(user.createdAt);
  const sinceLabel = `${shortMonth(user.createdAt.slice(0, 7)).toUpperCase()} ${created.getUTCFullYear()}`;
  const syncedDate = new Date().toISOString().slice(0, 10);

  const data = {
    username: USERNAME,
    syncedDate,
    sinceLabel,
    publicRepos: user.repositories.totalCount,
    totalStars: repos.reduce((s, r) => s + r.stargazerCount, 0),
    totalForks: repos.reduce((s, r) => s + r.forkCount, 0),
    followers: user.followers.totalCount,
    following: user.following.totalCount,
    totalContributions: cc.contributionCalendar.totalContributions,
    commitsYear: cc.totalCommitContributions,
    pullRequestsYear: cc.totalPullRequestContributions,
    issuesYear: cc.totalIssueContributions,
    currentStreak: streaks.currentStreak,
    longestStreak: streaks.longest,
    activeDays: streaks.activeDays,
    maxDay: streaks.maxDay,
    languages,
    topRepos: repos.slice(0, 6).map((r) => ({
      name: r.name,
      stars: r.stargazerCount,
      forks: r.forkCount,
      pushedAt: r.pushedAt,
      primaryLanguage: r.primaryLanguage?.name || "Markdown",
    })),
    recentEvents: recentEvents.slice(0, 8),
    monthly,
    weeks,
  };

  writeIcons();
  fs.writeFileSync(path.join(STATS_DIR, "data", "statistics-data.json"), JSON.stringify(data, null, 2));

  fs.writeFileSync(path.join(STATS_DIR, "animations", "stats-header.svg"), buildHeaderSvg(true));
  fs.writeFileSync(path.join(STATS_DIR, "animations", "stats-header-static.svg"), buildHeaderSvg(false));
  fs.writeFileSync(path.join(STATS_DIR, "animations", "stats-divider.svg"), buildDividerSvg(true));
  fs.writeFileSync(path.join(STATS_DIR, "animations", "stats-divider-static.svg"), buildDividerSvg(false));

  fs.writeFileSync(path.join(STATS_DIR, "cards", "github-overview.svg"), buildOverviewCard(data, true));
  fs.writeFileSync(path.join(STATS_DIR, "cards", "github-overview-static.svg"), buildOverviewCard(data, false));
  fs.writeFileSync(path.join(STATS_DIR, "cards", "development-streak.svg"), buildStreakCard(data, true));
  fs.writeFileSync(path.join(STATS_DIR, "cards", "development-streak-static.svg"), buildStreakCard(data, false));
  fs.writeFileSync(path.join(STATS_DIR, "cards", "repository-statistics.svg"), buildReposCard(data));
  fs.writeFileSync(path.join(STATS_DIR, "cards", "recent-activity.svg"), buildRecentActivityCard(data));

  fs.writeFileSync(path.join(STATS_DIR, "charts", "language-distribution.svg"), buildLanguageChart(data, true));
  fs.writeFileSync(path.join(STATS_DIR, "charts", "language-distribution-static.svg"), buildLanguageChart(data, false));
  fs.writeFileSync(path.join(STATS_DIR, "charts", "contribution-activity.svg"), buildContributionCalendarChart(data, true));
  fs.writeFileSync(path.join(STATS_DIR, "charts", "contribution-activity-static.svg"), buildContributionCalendarChart(data, false));

  fs.writeFileSync(path.join(STATS_DIR, "github-stats-animated.svg"), buildUnifiedDashboard(data));

  console.log(`Generated live GitHub stats for ${USERNAME}: repos=${data.publicRepos}, contribs=${data.totalContributions}, commits=${data.commitsYear}, activeDays=${data.activeDays}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
