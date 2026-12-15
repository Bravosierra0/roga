# /// script
# requires-python = ">=3.11"
# dependencies = ["click>=8.1"]
# ///
"""Draws the Workspace page's boards for Roga's design canvas.

A message box that floats over the graph the way an agent workspace's prompt
does, four ways to lay out the window around it, what it says in every state,
and what could become of the branch row, the tabs and the refs panel.

    uv run docs/design/workspace/boards.py --out /path/to/root --canvas /path/to/root/project/canvas.json

Every window is 1440 by 900 and every row has its real height in points, so
the counts of rows and lines in the notes can be checked against the drawings.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import click

PAGE_ID = "workspace"
PAGE_NAME = "Workspace"
ICONS = Path(__file__).resolve().parent.parent / "icons"

W, H = 1440, 900
SIDE = 280          # the sidebar
REFS = 288          # the refs panel
TITLE = 44          # the title row, the branch row and every header
ROW = 28            # a row of history
FILE = 24           # a row of files
LINE = 19           # a line of the diff
COL = 12            # a lane of the graph
GRAPH = 500         # the graph's column, in C and D


def esc(text: str) -> str:
    return html.escape(text, quote=True)


# ---------------------------------------------------------------- icons

_icon_cache: dict[str, str] = {}


def icon(name: str, cls: str = "") -> str:
    if name not in _icon_cache:
        for folder in ("lucide", "roga"):
            path = ICONS / folder / f"{name}.svg"
            if path.exists():
                text = re.sub(r"<!--.*?-->", "", path.read_text(), flags=re.S)
                inner = re.search(r"<svg[^>]*>(.*)</svg>", text, re.S).group(1)
                inner = re.sub(r"\s+", " ", inner).strip()
                inner = re.sub(r"<(path|circle|rect|line|ellipse|polyline)([^>]*?)\s*/>", r"<\1\2></\1>", inner)
                _icon_cache[name] = inner
                break
        else:
            raise click.ClickException(f"No icon called {name}")
    return f'<svg class="i {cls}" viewBox="0 0 24 24" aria-hidden="true">{_icon_cache[name]}</svg>'


def mark(kind: str) -> str:
    """An agent's mark: working, waiting or done."""
    if kind == "work":
        return ('<svg class="mk" viewBox="0 0 14 14" aria-hidden="true"><rect class="p1" x="1" y="1" width="5.4" height="5.4" rx="1"></rect>'
                '<rect class="p2" x="7.6" y="1" width="5.4" height="5.4" rx="1"></rect><rect class="p3" x="1" y="7.6" width="5.4" height="5.4" rx="1"></rect>'
                '<rect class="p4" x="7.6" y="7.6" width="5.4" height="5.4" rx="1"></rect></svg>')
    if kind == "wait":
        return icon("circle-alert", "wait")
    if kind == "done":
        return '<span class="dot"></span>'
    return ""


def ib(name: str, label: str, cls: str = "") -> str:
    return f'<button class="ib {cls}" type="button" aria-label="{esc(label)}">{icon(name)}</button>'


# ---------------------------------------------------------------- styles

CSS = r"""
body{margin:0}
*{box-sizing:border-box}
.w{--bg:#fff;--title:#f5f5f5;--side:#f2f1f0;--line:#e2e2e2;--tx:#1a1a1a;--tx2:#66665f;--tx3:#a3a39e;--sel:#e8e8e8;--rsel:rgba(0,0,0,.11);--hov:rgba(0,0,0,.075);--act:#c94402;--fill:#c94402;--cnt:#c96a00;--warn:#9a5200;--blue:#2f6de1;--cur:#547a02;--oncur:#fff;--loc:#00566e;--edge:#bdbdb8;--add:#4d7000;--del:#cd1755;--addb:#e9f1dc;--delb:#fae4eb;--mod:#b35c00;--card:#f2f2f1;--tabon:#fff;--tabedge:#dcdcda;--tabsh:rgba(0,0,0,.12);--dedge:#d2d2cf;--dsh:0 10px 28px rgba(0,0,0,.13),0 2px 6px rgba(0,0,0,.07);--psh:0 12px 32px rgba(0,0,0,.2),0 1px 2px rgba(0,0,0,.12);--warnb:#fdf3e3;--redb:#fcecf1;--wl:rgba(0,0,0,.18);
--l0:#db1c61;--l1:#10819e;--l2:#608a00;--l3:#7240c0;--l4:#968505;--l5:#2552aa;--l6:#676450;--l7:#0d906d}
.w.dk{--bg:#222;--title:#282828;--side:#262626;--line:#393939;--tx:#ececec;--tx2:#a9a9a5;--tx3:#73736f;--sel:#3e3e3e;--rsel:rgba(255,255,255,.11);--hov:rgba(255,255,255,.075);--act:#f0813f;--cnt:#ff9f0a;--warn:#f0a54a;--cur:#a6e22e;--oncur:#1b1d14;--loc:#66d9ef;--edge:#62625c;--add:#a6e22e;--del:#fc5884;--addb:#2b351d;--delb:#3c2029;--mod:#ff9f0a;--card:#353535;--tabon:#3b3b3b;--tabedge:#4d4d4d;--tabsh:rgba(0,0,0,.4);--dedge:#4a4a48;--dsh:0 10px 28px rgba(0,0,0,.5),0 2px 6px rgba(0,0,0,.3);--psh:0 14px 36px rgba(0,0,0,.6),0 1px 2px rgba(0,0,0,.4);--warnb:#3a2f1f;--redb:#3a2229;--wl:rgba(255,255,255,.2);
--l0:#ff3478;--l1:#66d9ef;--l2:#a6e22e;--l3:#ae81ff;--l4:#e6db74;--l5:#6796e6;--l6:#a59f85;--l7:#a1efe4}
.w{color:var(--tx);font:13px/1.35 -apple-system,BlinkMacSystemFont,"SF Pro Text","Helvetica Neue",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
.w button{font:inherit;color:inherit;border:0;background:none;padding:0;margin:0;text-align:left;cursor:default}
.win{position:relative;display:flex;overflow:hidden;border-radius:12px;background:var(--bg);box-shadow:inset 0 0 0 1px var(--line)}
svg.i{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.75;stroke-linecap:round;stroke-linejoin:round;flex:none;display:block}
svg.i.s{width:13px;height:13px;stroke-width:2}
svg.i.xs{width:11px;height:11px;stroke-width:2.2}
svg.i.xxs{width:10px;height:10px;stroke-width:2.5}
svg.i.wait{width:14px;height:14px;stroke-width:2;color:var(--warn)}
svg.mk{width:14px;height:14px;flex:none;display:block;fill:var(--act)}
.mk .p2{opacity:.78}.mk .p3{opacity:.62}.mk .p4{opacity:.9}
.dot{width:8px;height:8px;margin:0 3px;border-radius:50%;background:var(--blue);flex:none;display:block}
.sp{flex:1 1 0;min-width:0}
.mu{color:var(--tx2)}.mono{font-family:ui-monospace,"SF Mono",Menlo,monospace}
.num{font-variant-numeric:tabular-nums}
.w .act{color:var(--act)}.w .cnt{color:var(--cnt)}.w .warn{color:var(--warn)}.w .red{color:var(--del)}.plus{color:var(--add)}.minus{color:var(--del)}.w .mu{color:var(--tx2)}
.b{font-weight:600}.m{font-weight:500}
.cut{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fade{min-width:0;overflow:hidden;white-space:nowrap;padding-right:16px;margin-right:-3px;-webkit-mask-image:linear-gradient(90deg,#000 calc(100% - 16px),transparent);mask-image:linear-gradient(90deg,#000 calc(100% - 16px),transparent)}
.w .ib{width:32px;height:32px;display:grid;place-items:center;border-radius:8px;color:var(--tx2);flex:none}
.w .ib.on{background:var(--rsel);color:var(--tx)}
.w .ib.n{width:26px;height:26px;border-radius:7px}
.vs{width:1px;height:16px;background:var(--line);flex:none;margin:0 5px}
.shim{background:linear-gradient(90deg,var(--tx2) 0%,var(--tx2) 40%,var(--act) 50%,var(--tx2) 60%,var(--tx2) 100%);background-size:300% 100%;-webkit-background-clip:text;background-clip:text;color:transparent;animation:wkshim 2.4s linear infinite}
@keyframes wkshim{from{background-position:100% 0}to{background-position:0 0}}
@media (prefers-reduced-motion:reduce){.shim{animation:none;background:none;color:var(--tx2)}}

.side{width:280px;flex:none;background:var(--side);border-right:1px solid var(--line);display:flex;flex-direction:column;min-height:0}
.stb{height:44px;flex:none;display:flex;align-items:center;gap:13px;padding:0 10px 0 17px}
.lights{display:flex;gap:8px}.lights i{width:12px;height:12px;border-radius:50%;display:block}
.stop{flex:none;display:flex;flex-direction:column;gap:2px;padding:2px 8px 8px;border-bottom:1px solid var(--line)}
.w .r{display:flex;align-items:center;gap:8px;height:32px;width:100%;padding:0 10px;border-radius:8px;white-space:nowrap;flex:none}
.r>svg.i{color:var(--tx2)}
.w .r.sel{background:var(--rsel)}
.slist{flex:1;min-height:0;overflow:hidden;display:flex;flex-direction:column;gap:2px;padding:6px 8px}
.lh{height:34px;flex:none;display:flex;align-items:center;padding:0 2px 0 10px;font-weight:600;font-size:14px}
.gl{height:28px;flex:none;display:flex;align-items:center;gap:12px;padding:0 10px;font-size:12px;font-weight:500;color:var(--tx2)}
.gl::before,.gl::after{content:"";flex:1;height:1px;background:var(--line)}
.wts{display:flex;flex-direction:column;gap:2px;flex:none;margin-left:13px;padding-left:5px;border-left:1.5px solid var(--wl)}
.w .r.two{height:50px;flex-direction:column;align-items:stretch;justify-content:center;gap:2px}
.l1,.l2{display:flex;align-items:center;gap:7px;min-width:0}
.l2{color:var(--tx2)}.l2.warn{color:var(--warn)}
.lb{margin-left:auto;flex:none;display:flex;align-items:center;gap:7px;font-variant-numeric:tabular-nums}

.main{flex:1;min-width:0;display:flex;flex-direction:column;position:relative}
.mid{flex:1;min-width:0;display:flex;flex-direction:column;position:relative;min-height:0}
.trow{height:44px;flex:none;display:flex;align-items:center;gap:3px;padding:0 6px 0 8px;background:var(--title);border-bottom:1px solid var(--line);white-space:nowrap;min-width:0}
.w .tab{height:32px;display:flex;align-items:center;gap:7px;padding:0 9px;border-radius:8px;flex:0 1 auto;min-width:0}
.tab>svg.i{color:var(--tx2)}.tab>svg.i.wait{color:var(--warn)}
.w .tab.on{background:var(--tabon);box-shadow:0 0 0 1px var(--tabedge),0 0 4px var(--tabsh)}
.w .tab.tall{height:44px;flex-direction:column;align-items:stretch;justify-content:center;gap:0;flex:0 1 196px;line-height:16px}
.tab.tall .l2{font-size:12px}
.brow{height:44px;flex:none;display:flex;align-items:center;gap:4px;padding:0 6px 0 13px;border-bottom:1px solid var(--line);white-space:nowrap;min-width:0}
.w .sync{height:32px;display:flex;align-items:center;gap:3px;padding:0 7px;border-radius:8px;flex:none;font-variant-numeric:tabular-nums;font-weight:600}
.sync.off{color:var(--tx2);font-weight:400}

.hist{position:relative;flex:none;overflow:hidden;padding-top:4px}
.hist.grow{flex:1;min-height:0}
.gsvg{position:absolute;left:0;top:4px;overflow:visible;pointer-events:none;z-index:2}
.ln{fill:none;stroke-width:1.5;stroke-linecap:round}
.w .hr{position:relative;display:grid;align-items:center;gap:10px;height:28px;width:calc(100% - 12px);margin:0 6px;padding-right:8px;border-radius:7px;white-space:nowrap}
.w .hr.sel{background:var(--sel)}
.hr .s{display:flex;align-items:center;gap:7px;min-width:0;overflow:hidden}
.hr .au,.hr .dt{color:var(--tx2)}.hr .hs{color:var(--tx3);font:11.5px ui-monospace,"SF Mono",Menlo,monospace}
.hr .dt.n{text-align:right;font-variant-numeric:tabular-nums}
.bdg{display:inline-flex;align-items:center;gap:4px;height:18px;padding:0 6px;border-radius:5px;border:1px solid var(--edge);font-size:11px;font-weight:500;flex:none;color:var(--loc);background:var(--bg)}
.bdg.cur{background:var(--cur);border-color:var(--cur);color:var(--oncur);font-weight:700}
.bdg.ref{color:var(--tx2)}
.bdg .bs{width:1px;height:11px;background:currentColor;opacity:.35}
.bdg .ro{opacity:.75;font-weight:400}
.under{position:absolute;left:0;right:0;bottom:0;pointer-events:none;background:linear-gradient(to bottom,transparent 0,var(--bg) 34px);z-index:3}

.lower{flex:1;min-height:0;display:flex;border-top:1px solid var(--line)}
.cp{width:320px;flex:none;border-right:1px solid var(--line);display:flex;flex-direction:column;min-width:0;min-height:0;position:relative;overflow:hidden}
.dp{flex:1;min-width:0;display:flex;flex-direction:column;min-height:0;position:relative;overflow:hidden}
.ph{height:44px;flex:none;display:flex;align-items:center;gap:2px;padding:0 6px 0 13px;border-bottom:1px solid var(--line);white-space:nowrap;min-width:0}
.ph.top{border-top:1px solid var(--line)}
.ttl{font-weight:500;flex:none}
.w .pw{height:26px;padding:0 8px;border-radius:7px;font-size:12px;flex:none;display:flex;align-items:center;gap:5px;white-space:nowrap}
.w .pw.run{background:var(--fill);color:#fff;font-weight:500}
.gh{display:flex;align-items:center;gap:7px;height:32px;padding:4px 8px 0 13px;font-size:12px;flex:none}
.gh .gt{font-weight:500}
.w .fr{display:flex;align-items:center;gap:8px;height:24px;width:calc(100% - 12px);margin:0 6px;padding:0 7px;border-radius:6px;white-space:nowrap;flex:none}
.w .fr.sel{background:var(--sel)}
.fl{width:12px;flex:none;font:500 11.5px ui-monospace,"SF Mono",Menlo,monospace;text-align:center}
.lM{color:var(--mod)}.lA{color:var(--add)}
.fn{flex:0 1 auto}.ff{flex:0 1000 auto;color:var(--tx2);font-size:12px}
.lc{margin-left:auto;display:flex;gap:6px;font-size:12px;font-variant-numeric:tabular-nums;flex:none}
.diff{flex:1;min-height:0;overflow:hidden;font:12px/19px ui-monospace,"SF Mono",Menlo,monospace}
.dl{display:grid;grid-template-columns:38px 36px 4px minmax(0,1fr);height:19px;white-space:pre}
.dl>span{color:var(--tx3);text-align:right;padding-right:8px;font-size:11px}
.dl i{display:block}.dl code{font:inherit;overflow:hidden;padding-left:8px}
.dl.a{background:var(--addb)}.dl.a i{background:var(--add)}
.dl.d{background:var(--delb)}.dl.d i{background:repeating-linear-gradient(-45deg,var(--del) 0 1.5px,transparent 1.5px 3.5px)}
.hk{height:38px;display:flex;align-items:flex-end;padding:0 13px 4px;font-weight:600;color:var(--tx2);border-bottom:1px solid var(--line);white-space:pre;overflow:hidden}
.ci{flex:none;display:flex;flex-direction:column;gap:7px;padding:13px;border-bottom:1px solid var(--line)}
.ci .kv{display:grid;grid-template-columns:52px minmax(0,1fr);gap:3px 8px}
.tbox{flex:none;border-top:1px solid var(--line);display:flex;flex-direction:column;background:var(--bg)}

.dock{position:absolute;bottom:12px;z-index:5}
.lip{position:relative;display:flex;align-items:center;gap:8px;height:34px;margin:0 12px;padding:0 6px 2px 11px;border:1px solid var(--dedge);border-bottom:0;border-radius:11px 11px 0 0;background:var(--bg);font-size:12.5px;white-space:nowrap}
.w button.lip{width:calc(100% - 24px);margin:0 12px;padding:0 6px 2px 11px;border:1px solid var(--dedge);border-bottom:0;background:var(--bg);border-radius:11px 11px 0 0}
.lip.amb{background:var(--warnb);color:var(--warn)}
.lip.bad{background:var(--redb);color:var(--del)}
.card{position:relative;border:1px solid var(--dedge);border-radius:14px;background:var(--bg);box-shadow:var(--dsh);overflow:hidden}
.txt{padding:12px 14px 6px;min-height:72px;font-size:13px;line-height:18px}
.txt .sj{display:flex;gap:10px;font-weight:600}.txt .sj .n{margin-left:auto;font-size:11px;font-weight:400;color:var(--tx2);font-variant-numeric:tabular-nums}
.txt .bd{margin-top:9px}.txt .ph0{color:var(--tx2)}
.bars{display:flex;flex-direction:column;gap:9px;padding-top:4px}.bars i{height:8px;border-radius:4px;background:var(--card);display:block}
.tools{display:flex;align-items:center;gap:3px;height:42px;padding:0 7px 2px 7px;white-space:nowrap}
.w .tl{height:28px;display:flex;align-items:center;gap:6px;padding:0 8px;border-radius:8px;font-size:12.5px;flex:none;color:var(--tx)}
.tl>svg.i{color:var(--tx2)}
.w .tl.ic{width:28px;padding:0;justify-content:center}
.w .tl.on{background:var(--card)}
.w .go{display:flex;align-items:stretch;height:28px;border-radius:8px;background:var(--fill);color:#fff;font-size:12.5px;font-weight:500;flex:none;overflow:hidden}
.w .go>span,.w .go>button{display:flex;align-items:center;padding:0 11px}
.w .go>.cv{padding:0 7px;border-left:1px solid rgba(255,255,255,.3)}
.w .go.off{background:var(--card);color:var(--tx2)}.w .go.off>.cv{border-left-color:var(--line)}
.strip{display:flex;align-items:center;gap:2px;height:38px;padding:0 5px 0 6px;background:var(--title);border-top:1px solid var(--line);white-space:nowrap}
.card.only .strip{border-top:0}
.w .br{height:28px;display:flex;align-items:center;gap:6px;padding:0 8px;border-radius:8px;flex:none;font-weight:500}
.br>svg.i.xs{color:var(--l1)}
.ag{display:flex;align-items:center;gap:6px;min-width:0;flex:0 1 auto;color:var(--tx2);padding:0 6px;font-size:12.5px}
.ag>svg.i{color:var(--tx2)}
.strip .sync{height:28px;padding:0 6px}
.w .next{height:26px;display:flex;align-items:center;gap:4px;padding:0 10px 0 8px;margin:0 3px;border-radius:8px;background:var(--fill);color:#fff;font-size:12.5px;font-weight:500;flex:none}

.pop{position:absolute;background:var(--bg);border:1px solid var(--dedge);border-radius:12px;box-shadow:var(--psh);overflow:hidden;z-index:8;display:flex;flex-direction:column}
.refs{width:288px;flex:none;border-left:1px solid var(--line);display:flex;flex-direction:column;min-height:0;background:var(--bg)}
.sec{padding:2px 6px 6px;border-top:1px solid var(--line);flex:none}.sec.f{border-top:0}
.sh{display:flex;align-items:center;gap:7px;height:32px;padding:0 7px;font-size:12px;font-weight:500}
.sh .c{color:var(--tx2);font-weight:400}
.w .rr{display:flex;align-items:center;gap:8px;height:28px;width:100%;padding:0 7px;border-radius:6px;white-space:nowrap}
.w .rr.sel{background:var(--sel)}
.rr>svg.i{width:13px;height:13px;stroke-width:2;color:var(--l1)}.rr>svg.i.g{color:var(--tx2)}.rr>svg.i.wait{color:var(--warn);width:14px;height:14px}
.rr .e{margin-left:auto;display:flex;align-items:center;gap:7px;color:var(--tx2);font-variant-numeric:tabular-nums;flex:none}
.seg{display:flex;padding:2px;border-radius:9px;background:var(--card);flex:none}
.w .seg button{height:24px;padding:0 10px;border-radius:7px;font-size:12.5px}
.w .seg button.on{background:var(--tabon);box-shadow:0 1px 2px rgba(0,0,0,.14);font-weight:500}
.fld{display:flex;align-items:center;gap:8px;height:44px;padding:0 13px;border-bottom:1px solid var(--line);color:var(--tx2);flex:none}

.sheet{background:#deded9;border-radius:12px;padding:34px 40px 40px;color:#1f1f1e;font:13px/1.4 -apple-system,BlinkMacSystemFont,"SF Pro Text",system-ui,sans-serif}
.sheet.dk{background:#141413;color:#ececea}
.cap{font-weight:500;margin-bottom:10px}.cap i{font-style:normal;font-weight:400;opacity:.78}
.stk{display:flex;flex-direction:column}
"""


# ---------------------------------------------------------------- history


@dataclass
class Row:
    id: str
    col: int
    color: int
    subject: str
    parents: list[str]
    author: str = ""
    date: str = ""
    ago: str = ""
    hash: str = ""
    badges: str = ""
    live: str = ""          # the markup of a live row, in place of a subject
    head: bool = False
    clean: bool = False     # a live row with nothing uncommitted


def badge(name: str, remote: str = "", current: bool = False, cls: str = "", worktree: bool = False) -> str:
    mk = icon("folder-git-2", "xxs") if worktree else ""
    tail = f'<span class="bs"></span><span class="ro">{esc(remote)}</span>' if remote else ""
    return f'<span class="bdg {"cur" if current else cls}">{mk}{esc(name)}{tail}</span>'


def history_rows(live: bool = False, current: str = "feed-retries") -> list[Row]:
    """The made-up repository, tideline, from the landing page's screenshots."""
    wt = dict(worktree=live)
    rows: list[Row] = []
    if live:
        def lr(name: str, kind: str, words: str, files: int, ago: str) -> str:
            cls = {"work": "shim", "wait": "warn", "done": "mu"}[kind]
            count = f'<span class="cnt num">{files}</span>' if files else '<span class="act num" style="font-weight:600">↑1</span>'
            return (badge(name, current=name == current) + f'{mark(kind)}<span class="fade {cls}" style="flex:1 1 0">{esc(words)}</span>'
                    f'{count}<span class="mu num" style="width:44px;text-align:right">{ago}</span>')
        rows += [
            Row("w-feed", 0, 2, "", ["feed2"], live=lr("feed-retries", "work", "Run the feed tests", 3, "3 min")),
            Row("w-off", 1, 3, "", ["off2"], live=lr("offline-maps", "wait", "Approval required: Download the home region's tiles", 1, "2 min")),
            Row("w-rate", 2, 5, "", ["rate3"], live=lr("rate-limits", "work", "Run the rate limit tests", 2, "6 min")),
            Row("w-storm", 3, 1, "", ["storm3"], live=lr("storm-digest", "done", "The morning digest is done and its tests pass", 0, "11 min"), clean=True),
        ]
        rate, storm, feed, off, tile, noor = 2, 3, 0, 1, 2, 2
    else:
        rows += [Row("w-feed", 0, 2, "", ["feed2"], live='<span class="mu">3 uncommitted files</span>')]
        rate, storm, feed, off, tile, noor = 1, 2, 0, 1, 1, 1
    J, P, N, M, T = "Jonah Okafor", "Priya Raman", "Noor Haddad", "Mara Lindqvist", "Theo Castellano"
    rows += [
        Row("rate3", rate, 5, "Exempt the status page from rate limits", ["rate2"], J, "Nov 29 at 2:24 PM", "2 h", "6973cfa2", badge("rate-limits", **wt)),
        Row("rate2", rate, 5, "Give each plan its own burst size", ["rate1"], J, "Nov 29 at 1:42 PM", "3 h", "478eda1c"),
        Row("rate1", rate, 5, "Return how long to wait when a client is over its limit", ["m"], J, "Nov 29 at 11:30 AM", "5 h", "d726b0bf"),
        Row("storm3", storm, 1, "Cover the digest with a week of storms", ["storm2"], P, "Nov 29 at 12:12 PM", "4 h", "72bce773", badge("storm-digest", **wt)),
        Row("storm2", storm, 1, "Pick the digest's send time from the subscriber's time zone", ["storm1"], P, "Nov 28 at 1:48 PM", "1 d", "3bc79399", badge("storm-digest", "origin", cls="ref")),
        Row("storm1", storm, 1, "Roll a day's alerts into a morning digest", ["f"], P, "Nov 28 at 1:06 PM", "1 d", "36845ac2"),
        Row("feed2", feed, 2, "Retry failed feeds with exponential backoff", ["feed1"], N, "Nov 29 at 11:54 AM", "4 h", "80027bbe", badge("feed-retries", current=current == "feed-retries", **wt), head=current == "feed-retries"),
        Row("feed1", feed, 2, "Count how often each feed fails", ["m"], N, "Nov 29 at 9:20 AM", "7 h", "c40e19d7", badge("feed-retries", "origin", cls="ref")),
        Row("m", 0, 0, "Merge pull request #126 from ferncrest/noor/ingest-backpressure", ["f", "noor2"], M, "Nov 29 at 8:55 AM", "7 h", "f4ec1bf1", badge("main", "origin")),
        Row("noor2", noor, 4, "Report queue depth on the status page", ["noor1"], N, "Nov 28 at 2:30 PM", "1 d", "a1350ea9"),
        Row("noor1", noor, 4, "Pause ingest when the write queue backs up", ["f"], N, "Nov 28 at 10:05 AM", "1 d", "ea34f0c5"),
        Row("f", 0, 0, "Fix high water times for stations across the date line", ["s"], T, "Nov 27 at 3:40 PM", "2 d", "a1daa3a4"),
        Row("off2", off, 3, "Show which regions are available offline", ["off1"], T, "Nov 27 at 11:36 AM", "2 d", "6d1f051f", badge("offline-maps", **wt)),
        Row("off1", off, 3, "Bundle the home region's tiles for offline use", ["s"], T, "Nov 27 at 10:48 AM", "2 d", "fcadc496", badge("offline-maps", "origin", cls="ref")),
        Row("s", 0, 0, "Correct the swell legend colors in dark mode", ["v"], T, "Nov 27 at 10:10 AM", "2 d", "77250786"),
        Row("tile2", tile, 7, "Cover eviction and staleness with tests", ["tile1"], M, "Nov 27 at 8:06 AM", "2 d", "0b8a2482", badge("tile-cache", "origin")),
        Row("tile1", tile, 7, "Serve chart tiles from the cache while they're fresh", ["v"], M, "Nov 27 at 7:18 AM", "2 d", "ebd7fbc3"),
        Row("v", 0, 0, "Add Darwin and Kodiak to the forecast fixtures", ["x1"], P, "Nov 26 at 4:02 PM", "3 d", "5c8e0b1f", badge("v1.4.0", cls="ref")),
        Row("x1", 0, 0, "Draw the tide curve from the station's own harmonics", ["x2"], T, "Nov 26 at 1:15 PM", "3 d", "91f7d2aa"),
        Row("x2", 0, 0, "Keep the last forecast when the model run is late", ["x3"], M, "Nov 26 at 9:31 AM", "3 d", "2ab6c07e"),
        Row("x3", 0, 0, "Rework swell period estimates", ["x4"], J, "Nov 25 at 5:47 PM", "4 d", "e3d90c54", badge("v1.3.0", cls="ref")),
        Row("x4", 0, 0, "Read buoy reports in either byte order", ["x5"], N, "Nov 25 at 2:20 PM", "4 d", "7f16ab3d"),
        Row("x5", 0, 0, "Show wind in the unit the station reports", ["x6"], P, "Nov 25 at 11:08 AM", "4 d", "c82b55e0"),
        Row("x6", 0, 0, "Name the nearest harbor on the station page", ["x7"], M, "Nov 24 at 3:55 PM", "5 d", "0de4917b"),
        Row("x7", 0, 0, "Split the importer from the scheduler", ["x8"], T, "Nov 24 at 10:12 AM", "5 d", "b5a3f8c6"),
        Row("x8", 0, 0, "Cache station metadata for a day", ["x9"], J, "Nov 23 at 4:40 PM", "6 d", "48c2e61a"),
    ]
    return rows


X0 = 15


def history(rows: list[Row], selected: str, wide: bool, count: int | None = None) -> str:
    """The rows and, over them, one drawing of the graph's lines and dots."""
    shown = rows[:count] if count else rows
    at = {r.id: i for i, r in enumerate(rows)}
    end = len(shown) * ROW + 20
    cx = lambda col: X0 + col * COL
    cy = lambda i: i * ROW + ROW / 2
    reach = [r.col for r in rows]
    lines: list[str] = []
    for i, r in enumerate(rows):
        for n, pid in enumerate(r.parents):
            j = at.get(pid)
            p = rows[j] if j is not None else None
            xa, ya = cx(r.col), cy(i)
            if p is None:
                d = f"M{xa} {ya}V{end}"
                span, col, color = range(i, len(rows)), r.col, r.color
            elif p.col == r.col:
                d = f"M{xa} {ya}V{cy(j)}"
                span, col, color = range(i, j + 1), r.col, r.color
            elif n == 0:                       # the branch's last commit, running into where it left
                xb, yb = cx(p.col), cy(j)
                s = 1 if xb > xa else -1
                d = f"M{xa} {ya}V{yb - 9}Q{xa} {yb} {xa + 9 * s} {yb}H{xb}"
                span, col, color = range(i, j + 1), r.col, r.color
            else:                              # a merge's other side
                xb, yb = cx(p.col), cy(j)
                s = 1 if xb > xa else -1
                d = f"M{xa} {ya}H{xb - 9 * s}Q{xb} {ya} {xb} {ya + 9}V{yb}"
                span, col, color = range(i, j + 1), p.col, p.color
            for k in span:
                reach[k] = max(reach[k], col)
            if i < len(shown):
                lines.append(f'<path class="ln" d="{d}" style="stroke:var(--l{color})"></path>')
    dots: list[str] = []
    for i, r in enumerate(shown):
        x, y = cx(r.col), cy(i)
        ground = "var(--sel)" if r.id == selected else "var(--bg)"
        if r.clean:
            dots.append(f'<circle cx="{x}" cy="{y}" r="2.6" style="fill:var(--l{r.color})"></circle>')
        elif r.live:
            dots.append(f'<circle cx="{x}" cy="{y}" r="4" style="fill:{ground};stroke:var(--l{r.color});stroke-width:1.6"></circle>')
        elif r.head:
            dots.append(f'<circle cx="{x}" cy="{y}" r="6.6" style="fill:{ground};stroke:var(--cur);stroke-width:1.6"></circle><circle cx="{x}" cy="{y}" r="3.6" style="fill:var(--l{r.color})"></circle>')
        else:
            dots.append(f'<circle cx="{x}" cy="{y}" r="4" style="fill:var(--l{r.color})"></circle>')
    out = []
    for i, r in enumerate(shown):
        lead = cx(reach[i]) + 13 - 6
        cls = "hr sel" if r.id == selected else "hr"
        if r.live:
            out.append(f'<button class="{cls}" type="button" style="grid-template-columns:{lead - 10}px minmax(0,1fr)"><span></span><span class="s">{r.live}</span></button>')
            continue
        subject = f'<span class="s">{r.badges}<span class="cut{" b" if r.head else ""}">{esc(r.subject)}</span></span>'
        if wide:
            out.append(f'<button class="{cls}" type="button" style="grid-template-columns:{lead - 10}px minmax(0,1fr) 106px 124px 62px"><span></span>{subject}'
                       f'<span class="au cut">{esc(r.author)}</span><span class="dt cut">{esc(r.date)}</span><span class="hs">{r.hash}</span></button>')
        else:
            out.append(f'<button class="{cls}" type="button" style="grid-template-columns:{lead - 10}px minmax(0,1fr) 28px"><span></span>{subject}<span class="dt n">{r.ago}</span></button>')
    svg = f'<svg class="gsvg" width="{cx(max(reach)) + 12}" height="{end}" aria-hidden="true">{"".join(lines)}{"".join(dots)}</svg>'
    return svg + "".join(out)


# ---------------------------------------------------------------- the diff and the files

INGEST = [
    ("@@ -18,15 +18,22 @@ export async function ingest(feed: Feed)", 18, 18, """
   const started = Date.now();

-  for (let attempt = 1; ; attempt++) {
+  for (let attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
     try {
       return parse(await fetchFeed(feed.url));
     } catch (error) {
-      log.warn("feed failed", feed.id, error);
+      log.warn("feed failed", { id: feed.id, attempt, error });
+      if (attempt === MAX_ATTEMPTS) break;
       await sleep(backoff(attempt));
     }
   }
+
+  // Give the slot back, and let the status page say so.
+  await markStale(feed, started);
+  return null;
 }"""),
    ("@@ -47,8 +54,14 @@ export async function pollFeeds(feeds: Feed[])", 47, 54, """
   for (const feed of due(feeds)) {
-    const report = await ingest(feed);
-    await store.write(feed.id, report);
+    if (feed.stale && !isRetryDue(feed)) continue;
+
+    const report = await ingest(feed);
+    if (report === null) {
+      stale.push(feed.id);
+      continue;
+    }
+    await store.write(feed.id, report);
   }"""),
    ("@@ -71,4 +84,9 @@ function due(feeds: Feed[])", 71, 84, """
   return feeds.filter((feed) => feed.nextPoll <= Date.now());
 }
+
+// A stale feed gets another try once an hour.
+function isRetryDue(feed: Feed): boolean {
+  return Date.now() - feed.staleSince >= HOUR;
+}"""),
]

TIDES = [
    ("@@ -1,13 +1,24 @@", 1, 1, """
 import { Station, TideEvent } from "../stations/types";
 import { DAY, HOUR } from "../core";
 import { harmonicsFor, heightAt, predictEvents } from "./harmonics";
+import { TideLookupError } from "./errors";

-export function nextHighWater(station: Station, from: Date) {
-  const offsetHours = station.longitude / 15;
+function normalizeLongitude(longitude: number): number {
+  const wrapped = ((longitude + 180) % 360) - 180;
+  return wrapped < -180 ? wrapped + 360 : wrapped;
+}
+
+export function nextHighWater(station: Station, from: Date) {
+  const offsetHours = normalizeLongitude(station.longitude) / 15;
   const local = new Date(from.getTime() + offsetHours * HOUR);
   const events = predictEvents(harmonicsFor(station), local, DAY);
-  return events.find((event) => event.kind === "high");
+  const high = events.find((event) => event.kind === "high");
+  if (!high) throw new TideLookupError(station.id, from);
+  return high;
 }"""),
    ("@@ -38,7 +49,8 @@ export function tideTable(station: Station, day: Date)", 38, 49, """
   const rows = [];
   for (const event of predictEvents(harmonics, day, DAY)) {
-    rows.push({ at: event.at, height: event.height });
+    const height = heightAt(harmonics, event.at);
+    rows.push({ at: event.at, height });
   }
   return rows;
 }"""),
]


def diff(hunks: list[tuple[str, int, int, str]]) -> str:
    out = []
    for header, old, new, body in hunks:
        out.append(f'<div class="hk">{esc(header)}</div>')
        for line in body.strip("\n").split("\n"):
            kind = line[:1]
            code = esc(line[1:]) or " "
            if kind == "+":
                out.append(f'<div class="dl a"><span></span><span>{new}</span><i></i><code>{code}</code></div>')
                new += 1
            elif kind == "-":
                out.append(f'<div class="dl d"><span>{old}</span><span></span><i></i><code>{code}</code></div>')
                old += 1
            else:
                out.append(f'<div class="dl"><span>{old}</span><span>{new}</span><i></i><code>{code}</code></div>')
                old += 1
                new += 1
    return f'<div class="diff">{"".join(out)}</div>'


def file_row(letter: str, name: str, folder: str, plus: int, minus: int, sel: bool = False) -> str:
    return (f'<button class="fr{" sel" if sel else ""}" type="button"><span class="fl l{letter}">{letter}</span><span class="fn cut">{esc(name)}</span>'
            f'<span class="ff cut">{esc(folder)}</span><span class="lc"><span class="plus">+{plus}</span><span class="minus">−{minus}</span></span></button>')


def heading(title: str, n: int, *buttons: tuple[str, str]) -> str:
    bs = "".join(f'<button class="pw {cls}" type="button" style="height:22px;padding:0 6px">{esc(t)}</button>' for t, cls in buttons)
    return f'<div class="gh"><span class="gt">{title}</span><span class="mu">{n}</span><span class="sp"></span>{bs}</div>'


UNCOMMITTED_FILES = (
    heading("Unstaged", 1, ("Discard All…", "red"), ("Stage All", ""))
    + file_row("M", "ingest.test.ts", "tests", 14, 2)
    + heading("Staged", 2, ("Unstage All", ""))
    + file_row("M", "ingest.ts", "src/feeds", 24, 5, True)
    + file_row("A", "stale.ts", "src/feeds", 22, 0)
)
COMMIT_FILES = (
    '<div class="gh"><span class="mu">4 files changed</span><span class="plus num">+31</span><span class="minus num">−6</span></div>'
    + file_row("A", "errors.ts", "src/forecast", 8, 0)
    + file_row("M", "tides.ts", "src/forecast", 15, 4, True)
    + file_row("M", "fixtures.ts", "tests", 1, 0)
    + file_row("M", "forecast.test.ts", "tests", 7, 2)
)
COMMIT_INFO = (
    '<div class="ci"><div class="b">Fix high water times for stations across the date line</div>'
    '<div class="kv"><span class="mu">Author</span><span class="cut">Theo Castellano <span class="mu">&lt;theo@ferncrest.example&gt;</span></span>'
    '<span class="mu">Date</span><span>Nov 27, 2026 at 3:40 PM</span><span class="mu">Parent</span><span class="mono" style="font-size:12px">77250786</span></div></div>'
)


def diff_header(uncommitted: bool, top: bool = False) -> str:
    path = ("src/feeds/", "ingest.ts") if uncommitted else ("src/forecast/", "tides.ts")
    words = '<button class="pw" type="button">Unstage File</button>' if uncommitted else ""
    return (f'<div class="ph{" top" if top else ""}"><span class="cut"><span class="mu">{path[0]}</span><span class="m">{path[1]}</span></span><span class="sp"></span>{words}'
            + ib("file-text", "Show the whole file") + ib("search", "Find in diff") + ib("maximize-2", "Maximize") + "</div>")


def changes_header(uncommitted: bool) -> str:
    if uncommitted:
        return ('<div class="ph"><span class="ttl">Uncommitted Changes</span><span class="sp"></span>' + ib("archive", "Stash Changes")
                + ib("search", "Filter files") + ib("list-tree", "Show as a tree") + "</div>")
    return ('<div class="ph"><span class="ttl">Commit</span><span class="mono mu" style="font-size:12px;margin-left:8px">a1daa3a4</span>' + ib("copy", "Copy the hash")
            + '<span class="sp"></span>' + ib("search", "Filter files") + ib("list-tree", "Show as a tree") + "</div>")


# ---------------------------------------------------------------- the sidebar, the title row and the refs panel


def sidebar(selected: str) -> str:
    def wt(name: str, n: str, kind: str, words: str, ago: str, warn: bool = False) -> str:
        sel = " sel" if name == selected else ""
        count = f'<span class="cnt">{n}</span>' if n else ""
        return (f'<button class="r two{sel}" type="button"><span class="l1"><span>{name}</span><span class="lb">{count}{mark(kind)}</span></span>'
                f'<span class="l2{" warn" if warn else ""}"><span class="fade">{esc(words)}</span><span class="lb">{ago}</span></span></button>')
    return (
        '<div class="side"><div class="stb"><span class="lights"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i></span>'
        + ib("panel-left", "Hide the sidebar") + "</div>"
        + f'<div class="stop"><button class="r" type="button">{icon("plus")}Add Repositories</button><button class="r" type="button">{icon("settings")}Settings</button></div>'
        + '<div class="slist"><div class="lh">Repositories<span class="sp"></span>' + ib("sliders-horizontal", "Group and sort") + "</div>"
        + '<div class="gl">ferncrest</div>'
        + f'<button class="r" type="button">chartkit{icon("chevron-right", "xs")}</button>'
        + f'<button class="r{" sel" if selected == "tideline" else ""}" type="button">tideline{icon("chevron-down", "xs")}</button><div class="wts">'
        + wt("feed-retries", "3", "work", "Run the feed tests", "3 min")
        + wt("offline-maps", "1", "wait", "Approval required: Download the home", "2 min", True)
        + wt("rate-limits", "2", "work", "Run the rate limit tests", "6 min")
        + wt("storm-digest", "", "done", "The morning digest is done and its tests pass", "")
        + f'</div><button class="r" type="button">tideline-ios{icon("chevron-right", "xs")}</button>'
        + '<div class="gl">oakhollow</div><button class="r" type="button">dotfiles</button><button class="r" type="button">field-notes</button></div></div>'
    )


def tabs(current: str = "feed-retries") -> str:
    def tab(name: str, mk: str, n: str, cls: str = "cnt") -> str:
        on = " on" if name == current else ""
        return f'<button class="tab{on}" type="button">{mk}<span class="fade">{name}</span><span class="{cls} num" style="font-size:12.5px">{n}</span></button>'
    return (tab("tideline", icon("folder-git-2"), "", "mu") + '<span class="vs"></span>' + tab("feed-retries", mark("work"), "3") + tab("offline-maps", mark("wait"), "1")
            + tab("rate-limits", mark("work"), "2") + tab("storm-digest", mark("done"), "↑1", "mu") + ib("plus", "New worktree"))


def agents_bar(current: str = "feed-retries") -> str:
    """D's title row: the repository, then how many agents are in each state."""
    chip = lambda mk, words, cls="": f'<button class="tab {cls}" type="button" style="gap:6px">{mk}{words}</button>'
    return (f'<button class="tab" type="button" style="font-weight:600">{icon("folder-git-2")}tideline{icon("chevron-down", "xs")}</button><span class="vs"></span>'
            + chip(mark("wait"), '<span class="warn">1 needs approval</span>') + chip(mark("work"), "2 working") + chip(mark("done"), "1 finished"))


def title_row(left: str, refs_panel: bool) -> str:
    tail = ib("user", "Who commits go out as")
    if not refs_panel:
        tail = ib("arrow-up-down", "Order of history") + tail + ib("search", "Go to a branch, tag or stash") + ib("panel-right", "Hide the review")
    return f'<div class="trow">{left}<span class="sp"></span>{tail}</div>'


def refs_panel(current: str = "feed-retries") -> str:
    def br(name: str, e: str = "", wt: bool = True, cur: bool = False) -> str:
        style = ' style="color:var(--cur)"' if cur else ""
        ic = icon("folder-git-2" if wt and not cur else "git-branch")
        return f'<button class="rr" type="button">{ic}<span{style}>{name}</span><span class="e">{e}</span></button>'
    cloud = icon("cloud", "s")
    return (
        '<div class="refs"><div class="trow" style="justify-content:flex-end">' + ib("search", "Filter refs") + ib("ellipsis", "More") + ib("panel-right", "Hide refs") + "</div>"
        + '<div class="sec f"><div class="sh">Branches<span class="c">6</span>' + icon("chevron-down", "xs") + "</div>"
        + br("feed-retries", cloud, cur=True) + br("main", cloud, wt=False) + br("offline-maps", "↑1" + cloud) + br("rate-limits", "↑3") + br("storm-digest", "↑1" + cloud) + br("tile-cache", cloud, wt=False) + "</div>"
        + '<div class="sec"><div class="sh">Remotes<span class="c">1</span>' + icon("chevron-down", "xs") + '<span class="sp"></span><span style="font-weight:400">Add Remote…</span></div>'
        + f'<button class="rr" type="button">{icon("cloud")}origin<span class="mu cut" style="font-size:12px">github.com/ferncrest/tideline.git</span></button></div>'
        + '<div class="sec"><div class="sh">Tags<span class="c">3</span>' + icon("chevron-down", "xs") + "</div>"
        + "".join(f'<button class="rr" type="button">{icon("tag", "g")}{t}<span class="mu fade" style="font-size:12px">{s}</span></button>' for t, s in
                  (("v1.4.0", "Add Darwin and Kodiak to the fore"), ("v1.3.0", "Rework swell period estimates"), ("v1.2.0", "Add the tide curve"))) + "</div>"
        + '<div class="sec"><div class="sh">Stashes<span class="c">1</span>' + icon("chevron-down", "xs") + "</div>"
        + f'<button class="rr" type="button">{icon("archive", "g")}<span class="fade">Try a darker legend for the swell chart</span></button></div></div>'
    )


# ---------------------------------------------------------------- the composer


@dataclass
class Dock:
    """What the composer says. `open` shows the message, otherwise it's folded."""
    open: bool = True
    branch: str = "feed-retries"
    subject: str = "Stop retrying a feed after five failures"
    body: str = "A feed that kept failing held its slot in the queue for good. Give up after five tries and mark it stale."
    placeholder: str = ""
    writing: bool = False
    mode: str = "New commit"
    generate: str = "Rewrite"
    go: str = "Commit 2 Files"
    go_off: bool = False
    go_menu: bool = True
    lip: str = ""
    lip_cls: str = ""
    agent: str = "Run the feed tests"
    agent_kind: str = "work"
    words: str = ""
    sync: str = "up1"
    detached: bool = False
    card_only: bool = field(default=False)


def sync_buttons(kind: str) -> str:
    up, down = icon("arrow-up-from-dot", "s"), icon("arrow-down-to-dot", "s")
    one = lambda arrow, n, cls="act": f'<button class="sync {cls}" type="button">{arrow}{n}</button>'
    nxt = lambda arrow, t: f'<button class="next" type="button">{arrow}{t}</button>'
    return {
        "": "",
        "up1": one("↑", 1),
        "push1": nxt(up, "Push 1"),
        "push2": nxt(up, "Push 2"),
        "pull3": nxt(down, "Pull 3"),
        "both": nxt(down, "Pull 3") + one("↑", 1, "off"),
        "never": '<button class="next" type="button">' + up + "Push</button>",
        "busy": '<span class="ag"><svg class="i" viewBox="0 0 24 24" style="color:var(--act)" aria-hidden="true"><path d="M4 11 12 4l8 7"></path><path d="M6 10v7h12v-7"></path><path d="M9 17v4M15 17v4"></path></svg>Pushing…</span>',
        "here": '<button class="pw" type="button">New Branch Here…</button>',
    }[kind]


def strip(d: Dock) -> str:
    name = (f'<span class="mono" style="font-size:12.5px">{d.branch}</span><span class="mu" style="font-weight:400">detached</span>' if d.detached else esc(d.branch))
    agent = ""
    if d.agent:
        cls = {"work": "shim", "wait": "warn", "done": ""}[d.agent_kind]
        agent = f'<span class="vs"></span><span class="ag">{icon("claude", "s")}<span class="fade {cls}">{esc(d.agent)}</span></span>'
    words = f'<span class="mu cut" style="font-size:12.5px">{esc(d.words)}</span>' if d.words else ""
    return (f'<div class="strip"><button class="br" type="button">{icon("git-branch", "xs")}{name}{icon("chevron-down", "xxs")}</button>{words}{agent}'
            f'<span class="sp"></span>{sync_buttons(d.sync)}{ib("fetch", "Fetch from origin", "n")}</div>')


def composer(d: Dock) -> str:
    lip = f'<div class="lip {d.lip_cls}">{d.lip}</div>' if d.lip else ""
    if not d.open:
        return f'{lip}<div class="card only">{strip(d)}</div>'
    if d.writing:
        text = '<div class="bars"><i style="width:62%"></i><i style="width:92%;margin-top:6px"></i><i style="width:78%"></i></div>'
    elif d.subject:
        text = f'<div class="sj"><span>{esc(d.subject)}</span><span class="n">{len(d.subject)}</span></div>' + (f'<div class="bd">{esc(d.body)}</div>' if d.body else "")
    else:
        text = f'<div class="ph0">{esc(d.placeholder)}</div>'
    if d.writing:
        gen = f'<button class="tl on" type="button">{icon("claude", "s")}Stop<span class="mu num">4 s</span></button>'
    elif d.generate:
        gen = f'<button class="tl" type="button">{icon("claude", "s")}{d.generate}{icon("chevron-down", "xxs")}</button>'
    else:
        gen = ""
    mode = f'<button class="tl" type="button">{d.mode}{icon("chevron-down", "xxs")}</button>' if d.mode else ""
    menu = f'<button class="cv" type="button" aria-label="More ways to commit">{icon("chevron-down", "xxs")}</button>' if d.go_menu else ""
    tools = (f'<div class="tools"><button class="tl ic" type="button" aria-label="Stage, stash or discard">{icon("plus")}</button>{mode}{gen}'
             f'<button class="tl ic" type="button" aria-label="Signed with SSH">{icon("shield", "s")}</button><span class="sp"></span>'
             f'<span class="go{" off" if d.go_off else ""}"><button type="button">{d.go}</button>{menu}</span></div>')
    return f'{lip}<div class="card"><div class="txt">{text}</div>{tools}{strip(d)}</div>'


def pending_lip(draft: str = "Stop retrying a feed after five failures", files: str = "3 uncommitted files") -> str:
    words = f'<span class="mu fade" style="flex:1 1 0">{esc(draft)}</span>' if draft else '<span class="sp"></span>'
    return (f'<svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true" style="flex:none"><circle cx="5" cy="5" r="3.9" style="fill:none;stroke:var(--l2);stroke-width:1.7"></circle></svg>'
            f'<span class="m">{files}</span>{words}<button class="ib n" type="button" aria-label="Open the message">{icon("chevron-up", "s")}</button>')


FOLDED = dict(open=False, lip=pending_lip())


def docked(d: Dock, style: str) -> str:
    return f'<div class="dock" style="{style}">{composer(d)}</div>'


# ---------------------------------------------------------------- the boards


@dataclass
class Board:
    file: str
    title: str
    w: int
    h: int
    html: str
    interactive: bool = False
    note: str = ""


PLAIN_SCRIPT = """class Component extends DCLogic {
  renderVals() {
    return { theme: this.props.dark ? 'dk' : '' };
  }
}"""


def page(title: str, body: str, w: int, h: int, script: str = PLAIN_SCRIPT, extra_css: str = "", dark: bool | None = False) -> str:
    props: dict = {"$preview": {"width": w, "height": h}}
    if dark is not None:
        props = {"dark": {"editor": "boolean", "default": dark}, **props}
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>{esc(title)}</title>\n<script src="./support.js"></script>\n</head>\n<body>\n<x-dc>\n'
            f"<helmet>\n<style>{CSS}{extra_css}</style>\n</helmet>\n{body}\n</x-dc>\n"
            f"<script type=\"text/x-dc\" data-dc-script data-props='{json.dumps(props)}'>\n{script}\n</script>\n</body>\n</html>\n")


def window(file: str, title: str, inner: str, note: str, dark: bool = False) -> Board:
    body = f'<div class="w {{{{theme}}}}"><div class="win" style="width:{W}px;height:{H}px">{inner}</div></div>'
    script = PLAIN_SCRIPT if not dark else PLAIN_SCRIPT.replace("this.props.dark ?", "(this.props.dark ?? true) ?")
    return Board(file, title, W, H, page(title, body, W, H, script, dark=dark), note=note)


def lower_panels(uncommitted: bool, message_box: str = "") -> str:
    files = UNCOMMITTED_FILES if uncommitted else COMMIT_INFO + COMMIT_FILES
    return (f'<div class="lower"><div class="cp">{changes_header(uncommitted)}<div style="flex:1;min-height:0;overflow:hidden">{files}</div>{message_box}</div>'
            f'<div class="dp">{diff_header(uncommitted)}{diff(INGEST if uncommitted else TIDES)}</div></div>')


def review_pane(uncommitted: bool) -> str:
    files = UNCOMMITTED_FILES if uncommitted else COMMIT_INFO + COMMIT_FILES
    return (f'<div class="dp" style="border-left:1px solid var(--line)">{changes_header(uncommitted)}<div style="flex:none;padding-bottom:8px">{files}</div>'
            f'{diff_header(uncommitted, True)}{diff(INGEST if uncommitted else TIDES)}</div>')


def fade_under(height: int) -> str:
    return f'<div class="under" style="height:{height}px"></div>'


SEL = {True: "w-feed", False: "f"}


def board_today() -> Board:
    branch = (f'<div class="brow">{icon("git-branch", "xs")}<span style="margin-left:2px">feed-retries</span><span class="mu">1 ahead of origin</span><span class="vs"></span>'
              f'<span class="ag" style="font-size:13px;padding:0 4px">{icon("claude", "s")}<span class="shim">Run the feed tests</span></span><span class="sp"></span>'
              f'<button class="sync act" type="button">↑1</button>{ib("fetch", "Fetch")}{ib("git-branch-plus", "New Branch")}<span class="vs"></span>{ib("arrow-up-down", "Order")}</div>')
    d = Dock()
    box = (f'<div class="tbox"><div class="txt" style="min-height:88px;padding:10px 13px 4px"><div class="sj"><span>{d.subject}</span><span class="n">{len(d.subject)}</span></div><div class="bd">{d.body}</div></div>'
           f'<div class="tools"><button class="tl on" type="button">{icon("claude", "s")}Rewrite{icon("chevron-down", "xxs")}</button><span class="sp"></span>'
           f'<span class="go"><button type="button">Commit 2 Files</button><button class="cv" type="button" aria-label="More">{icon("chevron-down", "xxs")}</button></span></div></div>')
    mid = (f'<div class="mid">{title_row(tabs(), True)}{branch}<div class="hist" style="height:{5 * ROW + 8}px">{history(history_rows(), "w-feed", True, 6)}</div>{lower_panels(True, box)}</div>')
    return window("Wk-Today.dc.html", "Today", sidebar("feed-retries") + mid + refs_panel(),
                  "Today, with the uncommitted row selected, at 1440 by 900. The window has two rows of chrome before any history, five rows of history, and the message in a corner of the file list. What's going on with one worktree is spread over four places: its tab, the branch row, the first row of history and the message box.")


def board_a(uncommitted: bool) -> Board:
    hist_h = 5 * ROW + 8 + 206 if uncommitted else 520
    d = Dock() if uncommitted else Dock(**FOLDED)
    under = fade_under(212 if uncommitted else 122)
    mid = (f'<div class="mid">{title_row(tabs(), True)}<div class="hist" style="height:{hist_h}px">{history(history_rows(), SEL[uncommitted], True, 20)}{under}'
           f'{docked(d, "left:50%;width:620px;margin-left:-310px")}</div>{lower_panels(uncommitted)}</div>')
    inner = sidebar("feed-retries") + mid + refs_panel()
    if uncommitted:
        return window("Wk-A-Graph.dc.html", "A · Over the graph, with the window as it is", inner,
                      "Your idea as you described it, changing the least. The branch row is gone, because the composer says everything it said. The trouble is height. Selecting the uncommitted row is exactly when today's window shrinks history to five rows, so a composer there needs 200 more points, and they come out of the diff.")
    return window("Wk-A-Folded.dc.html", "A · Folded", inner,
                  "With an older commit selected, the composer folds to its bottom strip, and the pending changes stay as a lip on top of it. Going from one row to the next moves the split as well as the composer, so a lot changes for one press of an arrow key.")


def board_b(uncommitted: bool) -> Board:
    hist_h = 5 * ROW + 8 if uncommitted else 420
    d = Dock() if uncommitted else Dock(**FOLDED)
    under = fade_under(212 if uncommitted else 122)
    lower = lower_panels(uncommitted)
    mid = (f'<div class="mid">{title_row(tabs(), True)}<div class="hist" style="height:{hist_h}px">{history(history_rows(), SEL[uncommitted], True, 16)}</div>{lower}{under}'
           f'{docked(d, "left:50%;width:680px;margin-left:-340px")}</div>')
    inner = sidebar("feed-retries") + mid + refs_panel()
    if uncommitted:
        return window("Wk-B-Bottom.dc.html", "B · Along the bottom of the window", inner,
                      "This is where an agent workspace really puts its prompt: at the bottom of the window, under everything it's about. You read the graph, then the files, then the diff, then write. It never moves, whatever is selected. But it floats over code rather than the graph, and the end of every diff has to scroll clear of it.")
    return window("Wk-B-Folded.dc.html", "B · Folded", inner,
                  "Folded, the strip sits under another commit's diff, where it has nothing to do with what's above it. That's the weak spot: it's central to the window, but not to the graph.")


def board_c(uncommitted: bool) -> Board:
    d = Dock() if uncommitted else Dock(**FOLDED)
    under = fade_under(216 if uncommitted else 122)
    graph = (f'<div class="mid" style="flex:none;width:{GRAPH}px"><div class="hist grow">{history(history_rows(), SEL[uncommitted], False, 30)}{under}'
             f'{docked(d, "left:12px;right:12px")}</div></div>')
    inner = (sidebar("feed-retries") + f'<div class="main">{title_row(tabs(), False)}<div style="flex:1;min-height:0;display:flex">{graph}{review_pane(uncommitted)}</div></div>')
    if uncommitted:
        return window("Wk-C-Beside.dc.html", "C · The review beside the graph", inner,
                      "C turns the split on its side. The graph runs the full height with the composer floating at its foot, and the changes have a pane of their own beside it. Now your idea has room: about 23 rows of history instead of 5, with the diff as tall as today's and about 15 columns wider. History gives up its author, date and hash columns, which the review shows for the commit you pick, and the refs panel becomes a card (see below).")
    return window("Wk-C-Folded.dc.html", "C · Folded", inner,
                  "Selecting another commit changes the review and folds the composer, and nothing else moves. The strip with the branch stays on the same pixels, so ↑ and Fetch are always where you left them.")


def board_d(uncommitted: bool, dark: bool = False) -> Board:
    d = Dock() if uncommitted else Dock(**FOLDED)
    under = fade_under(216 if uncommitted else 122)
    graph = (f'<div class="mid" style="flex:none;width:{GRAPH}px"><div class="hist grow">{history(history_rows(True), SEL[uncommitted], False, 30)}{under}'
             f'{docked(d, "left:12px;right:12px")}</div></div>')
    inner = (sidebar("feed-retries") + f'<div class="main">{title_row(agents_bar(), False)}<div style="flex:1;min-height:0;display:flex">{graph}{review_pane(uncommitted)}</div></div>')
    if uncommitted:
        return window("Wk-D-Live.dc.html", "D · C, with every worktree live at the top (the one I'd pick)", inner,
                      "D is C with one more step. The top of the graph is now: every worktree with uncommitted files, or an agent with something to say, has a live row on its own lane, running down to the commit it's built on. Click one and the review shows its changes and the composer is addressed to its branch. The graph becomes the monitor, so the tabs go, and the title row counts who is working, waiting and finished.")
    return window("Wk-D-Folded.dc.html", "D · Folded, in the dark", inner,
                  "While you read an older commit, the live rows keep moving and the lip keeps your draft in sight. A click on the lip, or ⇧⌘U, opens the message where you left it.", dark=True)


# -------------------------------------------------------- every state


def states() -> list[list[tuple[str, str, Dock]]]:
    link = lambda t, cls="": f'<span class="sp"></span><button class="pw {cls}" type="button" style="height:24px;color:inherit;font-weight:500">{t}</button>'
    tri = icon("triangle-alert", "s")
    clean = dict(open=False, agent="")
    return [
        [
            ("Nothing written yet", "The text says what would go in.", Dock(subject="", placeholder="Message for 2 staged files", generate="Generate", go_off=True)),
            ("Ready to commit", "", Dock()),
            ("Nothing staged", "The button says it stages first.", Dock(go="Stage All and Commit")),
            ("Amending", "Picked from New commit, which keeps your draft.", Dock(
                subject="Retry failed feeds with exponential backoff", body="Wait twice as long after each failure, up to ten minutes.", mode="Amend 80027bbe", go="Amend Commit", go_menu=False, agent="", words="")),
        ],
        [
            ("An agent writes the message", "Stop takes Generate's place.", Dock(writing=True, go_off=True)),
            ("The worktree's agent needs you", "", Dock(branch="offline-maps", agent="", sync="up1", subject="", placeholder="Message for 1 file", generate="Generate", go="Stage All and Commit", go_off=True,
                lip=icon("circle-alert", "s") + '<span class="cut">Approval required: Download the home region\'s tiles</span>' + link("Open in Terminal"), lip_cls="amb")),
            ("A commit that would go wrong", "", Dock(agent="", lip=tri + "<span>No email to commit with</span>" + link("Set Identity…"), lip_cls="amb", go_off=True)),
            ("A merge with conflicts", "The counts go until it's finished.", Dock(subject="Merge branch 'main' into feed-retries", body="", mode="", generate="", go="2 Conflicts Left", go_off=True, go_menu=False, agent="", sync="",
                lip=tri + "<span>Merging main · 2 conflicts</span>" + link("Abort…") + '<button class="pw" type="button" style="height:24px;color:inherit;font-weight:500">Resolve</button>', lip_cls="bad")),
        ],
        [
            ("Changes waiting, with a draft", "Another commit is selected.", Dock(open=False, lip=pending_lip())),
            ("Changes waiting, nothing written", "", Dock(open=False, lip=pending_lip(""), agent="")),
            ("Just committed", "Undo stays for 8 seconds.", Dock(**clean, sync="push2", lip=f'{icon("check", "s")}<span>Committed <span class="mono" style="font-size:12px">9f2c1ab0</span></span>{link("Undo", "act")}')),
            ("Commits to push", "With nothing to commit, pushing is what's next.", Dock(**clean, sync="push1")),
            ("Commits to pull", "", Dock(**clean, branch="main", sync="pull3")),
            ("Both", "Push stays gray, because Git would refuse it.", Dock(**clean, sync="both")),
            ("Pushing", "The house works here.", Dock(**clean, sync="busy")),
            ("Never pushed", "", Dock(**clean, branch="rate-limits", words="3 commits, not pushed yet", sync="never")),
            ("Nothing to do", "", Dock(**clean, branch="main", words="up to date with origin", sync="")),
            ("No branch", "", Dock(**clean, branch="80027bbe", detached=True, sync="here")),
        ],
    ]


def board_states(dark: bool) -> Board:
    dw, gap = 476, 44
    heads = ["Writing", "Writing, when something needs you", "Looking at something else, or nothing to commit"]
    cols = []
    for title, col in zip(heads, states()):
        cells = "".join(f'<div style="margin-bottom:26px"><div class="cap">{t}{f" <i>· {n}</i>" if n else ""}</div>{composer(d)}</div>' for t, n, d in col)
        cols.append(f'<div style="width:{dw}px;flex:none"><div style="font-size:15px;font-weight:600;margin-bottom:20px">{title}</div>{cells}</div>')
    w = 80 + dw * 3 + gap * 2
    h = 1128
    cls = "dk" if dark else ""
    body = f'<div class="w {cls}"><div class="sheet {cls}" style="width:{w}px;height:{h}px;box-sizing:border-box"><div style="display:flex;gap:{gap}px">{"".join(cols)}</div></div></div>'
    name = "Wk-States-Dark.dc.html" if dark else "Wk-States.dc.html"
    title = "What the composer says · dark" if dark else "What the composer says"
    note = ("The same states in the dark appearance." if dark else
            "The composer has three parts, and each has one job. The strip says where you are: the branch, what its agent is doing, and what there is to push or pull. The card above it holds the message, and shows only while uncommitted changes are selected. The lip on top shows what's waiting or what just happened. Only one button is ever filled with orange, and it's whatever comes next: Commit, then Push, then Pull when someone else has pushed.")
    return Board(name, title, w, h, page(title, body, w, h, "class Component extends DCLogic {\n  renderVals() { return {}; }\n}", dark=None), note=note)


# -------------------------------------------------------- the bar and the refs


def board_bars() -> Board:
    bw = 1160
    tail = ib("arrow-up-down", "Order") + ib("user", "Identity") + ib("search", "Go to") + ib("panel-right", "Hide the review")
    today = (f'<div class="trow">{tabs()}<span class="sp"></span>{ib("user", "Identity")}</div>'
             f'<div class="brow">{icon("git-branch", "xs")}<span style="margin-left:2px">feed-retries</span><span class="mu">1 ahead of origin</span><span class="vs"></span>'
             f'<span class="ag" style="font-size:13px">{icon("claude", "s")}<span class="shim">Run the feed tests</span></span><span class="sp"></span><button class="sync act" type="button">↑1</button>'
             f'{ib("fetch", "Fetch")}{ib("git-branch-plus", "New Branch")}<span class="vs"></span>{ib("arrow-up-down", "Order")}</div>')

    def tall(name: str, mk: str, n: str, words: str, cls: str = "", on: bool = False, ncls: str = "cnt") -> str:
        return (f'<button class="tab tall{" on" if on else ""}" type="button"><span class="l1">{mk}<span class="fade">{name}</span><span class="lb {ncls}" style="font-size:12.5px">{n}</span></span>'
                f'<span class="l2 {cls}"><span class="fade{" shim" if cls == "s" else ""}">{words}</span></span></button>')
    two = (f'<div class="trow" style="height:56px">{tall("tideline", icon("folder-git-2", "s"), "", "main, up to date", ncls="mu")}{tall("feed-retries", mark("work"), "3", "Run the feed tests", "s", True)}'
           f'{tall("offline-maps", mark("wait"), "1", "Approval required: Download", "warn")}{tall("rate-limits", mark("work"), "2", "Run the rate limit tests", "s")}'
           f'{tall("storm-digest", mark("done"), "↑1", "The morning digest is done", ncls="mu")}{ib("plus", "New worktree")}<span class="sp"></span>{tail}</div>')
    one = f'<div class="trow">{tabs()}<span class="sp"></span>{tail}</div>'
    count = f'<div class="trow">{agents_bar()}<span class="sp"></span>{tail}</div>'
    cells = [
        ("Today", "two rows, 88 points", today),
        ("T1", "the tabs alone, 44 points, with the branch in the composer's strip. C has this.", one),
        ("T2", "tabs that say what each agent is doing, 56 points. Best when the sidebar is hidden, and says it twice when it isn't.", two),
        ("T3", "the repository and its agents by state, 44 points. A click goes to the live row that has been waiting longest. D has this.", count),
    ]
    inner = "".join(f'<div style="margin-bottom:30px"><div class="cap">{t} <i>· {n}</i></div><div style="border-radius:10px;overflow:hidden;background:var(--bg);box-shadow:0 0 0 1px var(--line)">{b}<div style="height:14px"></div></div></div>' for t, n, b in cells)
    w, h = bw + 80, 560
    body = f'<div class="w {{{{theme}}}}"><div class="sheet {{{{theme}}}}" style="width:{w}px;height:{h}px">{inner}</div></div>'
    return Board("Wk-Bars.dc.html", "The rows at the top", w, h, page("The rows at the top", body, w, h),
                 note="Once the composer's strip carries the branch, its agent, ↑, ↓ and Fetch, the branch row has nothing left to say, and 44 points go back to history. New Branch moves to the card behind the branch's name. What's left is what the remaining row should be for. The tabs answer which worktree am I in. T3 answers which one needs me, which fits an app for watching agents better, but only once the live rows take over from the tabs.")


def refs_card(width: int, height: int) -> str:
    def rr(ic: str, name: str, e: str = "", extra: str = "", sel: bool = False) -> str:
        return f'<button class="rr{" sel" if sel else ""}" type="button">{ic}<span class="m" style="font-weight:400;flex:none">{name}</span>{extra}<span class="e">{e}</span></button>'
    say = lambda t, cls="mu": f'<span class="fade {cls}" style="font-size:12.5px;flex:0 1 auto">{t}</span>'
    g = lambda n: icon(n, "g")
    return (
        f'<div class="pop" style="position:relative;width:{width}px;height:{height}px"><div class="fld">{icon("search")}<span>Go to a branch, tag or stash</span></div>'
        + '<div class="sec f"><div class="sh">Worktrees<span class="c">5</span></div>'
        + rr(mark("wait"), "offline-maps", '<span class="cnt">1</span>', say("Approval required: Download", "warn"))
        + rr(mark("work"), "feed-retries", f'<span class="cnt">3</span><span>↑1</span>{icon("check", "s")}', say("Run the feed tests"), True)
        + rr(mark("work"), "rate-limits", '<span class="cnt">2</span><span>↑3</span>', say("Run the rate limit tests"))
        + rr(mark("done"), "storm-digest", "<span>↑1</span>", say("The morning digest is done"))
        + rr(g("folder-git-2"), "main", "", say("up to date with origin")) + "</div>"
        + '<div class="sec"><div class="sh">Not in a worktree<span class="c">3</span></div>'
        + rr(icon("git-branch"), "tile-cache", "<span>2 ahead of main</span>") + rr(icon("git-branch"), "swell-legend", "<span>merged</span>") + rr(icon("git-branch"), "noor/ingest-backpressure", "<span>merged</span>") + "</div>"
        + '<div class="sec"><div class="sh">Stashes<span class="c">1</span></div>' + rr(g("archive"), "Try a darker legend for the swell chart", "<span>6 h</span>") + "</div>"
        + '<div class="sec"><div class="sh">Tags<span class="c">14</span></div>' + rr(g("tag"), "v1.4.0", "<span>3 d</span>") + rr(g("tag"), "v1.3.0", "<span>4 d</span>") + "</div>"
        + '<span class="sp"></span><div style="display:flex;gap:2px;align-items:center;height:42px;padding:0 6px;border-top:1px solid var(--line);flex:none">'
        + '<button class="pw" type="button">New Branch…</button><button class="pw" type="button">New Worktree…</button><span class="sp"></span><button class="pw mu" type="button">Remotes…</button></div></div>'
    )


def board_refs() -> Board:
    hh = 700
    d = Dock(open=False, lip="", agent="Run the feed tests")
    r1 = f'<div style="position:relative;width:476px;height:{hh}px;display:flex;flex-direction:column;justify-content:flex-end;gap:8px">{refs_card(476, hh - 48)}{composer(d)}</div>'

    def br(name: str, e: str = "", ic: str = "git-branch", sel: bool = False) -> str:
        return f'<button class="rr{" sel" if sel else ""}" type="button">{icon(ic)}{name}<span class="e">{e}</span></button>'
    sec = lambda t, n, rows, first=False: f'<div class="sec{" f" if first else ""}"><div class="sh">{t}<span class="c">{n}</span>{icon("chevron-down", "xs")}</div>{rows}</div>'
    r2 = (f'<div style="width:400px;height:{hh}px;background:var(--bg);border-radius:10px;box-shadow:0 0 0 1px var(--line);overflow:hidden"><div class="ph"><span class="seg"><button type="button">Review</button><button class="on" type="button">Refs</button></span>'
          f'<span class="sp"></span>{ib("search", "Filter refs")}{ib("ellipsis", "More")}</div>'
          + sec("Branches", 6, br("feed-retries", "↑1", "folder-git-2", True) + br("main") + br("offline-maps", "↑1", "folder-git-2") + br("rate-limits", "↑3", "folder-git-2") + br("storm-digest", "↑1", "folder-git-2") + br("tile-cache"), True)
          + sec("Remotes", 1, br("origin", "", "cloud"))
          + sec("Tags", 14, br("v1.4.0", "", "tag") + br("v1.3.0", "", "tag") + br("v1.2.0", "", "tag") + br("v1.1.0", "", "tag"))
          + sec("Stashes", 1, br("Try a darker legend for the swell chart", "", "archive")) + "</div>")

    def sr(mk: str, name: str, say: str = "", e: str = "", cls: str = "mu") -> str:
        line2 = f'<span class="l2 {cls}" style="font-size:12px"><span class="fade">{say}</span></span>' if say else ""
        return f'<button class="rr" type="button" style="height:{42 if say else 28}px;display:flex;flex-direction:column;align-items:stretch;justify-content:center;gap:1px"><span class="l1"><span style="width:14px;display:grid;place-items:center;flex:none">{mk}</span><span>{name}</span><span class="lb mu">{e}</span></span>{line2}</button>'
    r3 = (f'<div style="width:300px;height:{hh}px;background:var(--bg);border-radius:10px;box-shadow:0 0 0 1px var(--line);overflow:hidden"><div class="ph"><span class="ttl">Branches</span><span class="sp"></span>{ib("search", "Filter")}{ib("ellipsis", "More")}</div>'
          + sec("Needs you", 1, sr(mark("wait"), "offline-maps", "Approval required: Download the home region", "2 min", "warn"), True)
          + sec("Ready to review", 1, sr(mark("done"), "storm-digest", "3 commits since main, all tests pass", "11 min"))
          + sec("Working", 2, sr(mark("work"), "feed-retries", "Run the feed tests", "3 min") + sr(mark("work"), "rate-limits", "Run the rate limit tests", "6 min"))
          + sec("To push", 1, sr(icon("git-branch", "s"), "tile-cache", "", "↑2"))
          + f'<div class="sec"><div class="sh">Merged<span class="c">2</span>{icon("chevron-down", "xs")}<span class="sp"></span><span class="red" style="font-weight:400">Delete 2…</span></div>{sr(icon("git-merge", "s"), "swell-legend", "", "5 d")}{sr(icon("git-merge", "s"), "noor/ingest-backpressure", "", "7 h")}</div>'
          + f'<div class="sec"><div class="sh">Tags<span class="c">14</span>{icon("chevron-right", "xs")}</div></div><div class="sec"><div class="sh">Stashes<span class="c">1</span>{icon("chevron-right", "xs")}</div></div></div>')
    cells = [("R1", "a card from the branch's name, or ⌥⌘F", r1), ("R2", "a tab beside the review", r2), ("R3", "a column sorted by what needs doing", r3)]
    inner = "".join(f'<div style="flex:none"><div class="cap">{t} <i>· {n}</i></div>{b}</div>' for t, n, b in cells)
    w, h = 80 + 476 + 400 + 300 + 96, hh + 110
    body = f'<div class="w {{{{theme}}}}"><div class="sheet {{{{theme}}}}" style="width:{w}px;height:{h}px"><div style="display:flex;gap:48px">{inner}</div></div></div>'
    return Board("Wk-Refs.dc.html", "Where the refs go", w, h, page("Where the refs go", body, w, h),
                 note="Most of the refs panel repeats the sidebar now that branches mostly live in worktrees, so it doesn't earn 288 points all day. R1, the one I'd pick, is a card that opens upward from the branch's name in the strip: worktrees first, the ones that need you on top, then the rest. R2 is the safest move, and hides the diff while you look. R3 is worth stealing from whichever wins, because it sorts branches by what they need rather than by what kind of ref they are.")


# ---------------------------------------------------------------- try it

TRY_W, TRY_H = 1440, 956

STALE = [("@@ -0,0 +1,22 @@", 0, 1, """
+import { Feed } from "./types";
+import { store } from "../store";
+import { log } from "../log";
+
+/** Marks a feed that has failed too often, so that it gives up its slot. */
+export async function markStale(feed: Feed, since: number) {
+  if (feed.stale) return;
+
+  await store.patch(feed.id, {
+    stale: true,
+    staleSince: since,
+  });
+  log.info("feed is stale", { id: feed.id });
+}
+
+/** A feed that answers again goes back to its usual schedule. */
+export async function markFresh(feed: Feed) {
+  if (!feed.stale) return;
+
+  await store.patch(feed.id, { stale: false, staleSince: null });
+  log.info("feed is back", { id: feed.id });
+}""")]
INGEST_TEST = [("@@ -31,9 +31,21 @@ describe(\"ingest\", () => {", 31, 31, """
   it("retries with a longer wait each time", async () => {
     const feed = failingFeed({ times: 2 });
-    await ingest(feed);
-    expect(sleep).toHaveBeenCalledTimes(2);
+    expect(await ingest(feed)).not.toBeNull();
+    expect(waits()).toEqual([1_000, 2_000]);
+  });
+
+  it("gives up after five failures", async () => {
+    const feed = failingFeed({ times: 5 });
+    expect(await ingest(feed)).toBeNull();
+    expect(feed.stale).toBe(true);
+  });
+
+  it("leaves a stale feed alone for an hour", async () => {
+    const feed = staleFeed({ minutesAgo: 20 });
+    await pollFeeds([feed]);
+    expect(fetchFeed).not.toHaveBeenCalled();
   });""")]
REGIONS = [("@@ -12,6 +12,13 @@ export function RegionList({ regions }: Props) {", 12, 12, """
   return regions.map((region) => (
     <Row key={region.id} title={region.name}>
-      <Switch checked={region.offline} />
+      {region.offline ? (
+        <Detail>{formatBytes(region.size)}</Detail>
+      ) : (
+        <button onClick={() => download(region)}>
+          Download {formatBytes(region.size)}
+        </button>
+      )}
     </Row>
   ));""")]
LIMITS = [("@@ -8,9 +8,12 @@ export function limitFor(request: Request, plan: Plan)", 8, 8, """
   const url = new URL(request.url);
-  if (url.pathname === "/status") return Infinity;
+  if (EXEMPT.has(url.pathname)) return Infinity;

   return plan.burst ?? DEFAULT_BURST;
 }
+
+// Health checks poll these every few seconds.
+const EXEMPT = new Set(["/status", "/healthz", "/version"]);""")]
LIMITS_TEST = [("@@ -22,4 +22,10 @@ describe(\"limitFor\", () => {", 22, 22, """
     expect(limitFor(get("/tides"), plan)).toBe(plan.burst);
   });
+
+  it.each(["/status", "/healthz", "/version"])("exempts %s", (path) => {
+    expect(limitFor(get(path), plan)).toBe(Infinity);
+  });
 });""")]


def diff_lines(hunks: list[tuple[str, int, int, str]]) -> list[dict]:
    """What `diff` draws, as data, with one line at a time."""
    out: list[dict] = []
    for header, old, new, body in hunks:
        out.append({"hk": True, "t": header})
        for line in body.strip("\n").split("\n"):
            kind, code = line[:1], line[1:] or " "
            if kind == "+":
                out.append({"c": "dl a", "o": "", "n": str(new), "t": code})
                new += 1
            elif kind == "-":
                out.append({"c": "dl d", "o": str(old), "n": "", "t": code})
                old += 1
            else:
                out.append({"c": "dl", "o": str(old), "n": str(new), "t": code})
                old += 1
                new += 1
    return out


def try_data() -> dict:
    f = lambda key, st, name, folder, plus, minus, staged, hunks: {
        "key": key, "st": st, "name": name, "dir": folder, "plus": plus, "minus": minus, "staged": staged, "lines": diff_lines(hunks)}
    rows = [{"id": r.id, "col": r.col, "color": r.color, "subject": r.subject, "parents": r.parents, "author": r.author, "date": r.date, "ago": r.ago, "hash": r.hash}
            for r in history_rows(True) if not r.live]
    trees = {
        "feed": {"id": "feed", "name": "feed-retries", "col": 0, "color": 2, "tip": "feed2", "origin": "feed1", "ahead": 1, "kind": "work", "say": "Run the feed tests", "ago": "3 min",
                 "subject": "Stop retrying a feed after five failures", "body": "A feed that kept failing held its slot in the queue for good. Give up after five tries and mark it stale.",
                 "gen": ["Stop retrying a feed after five failures", "A feed that kept failing held its slot in the queue for good. Give up after five tries and mark it stale."],
                 "again": ["Test that a feed gives up after five failures", "Covers the last attempt, and a stale feed that's left alone for an hour."],
                 "files": [f("ingest", "M", "ingest.ts", "src/feeds", 24, 5, True, INGEST), f("stale", "A", "stale.ts", "src/feeds", 22, 0, True, STALE), f("itest", "M", "ingest.test.ts", "tests", 14, 2, False, INGEST_TEST)]},
        "off": {"id": "off", "name": "offline-maps", "col": 1, "color": 3, "tip": "off2", "origin": "off1", "ahead": 1, "kind": "wait", "say": "Approval required: Download the home region's tiles", "ago": "2 min",
                "subject": "", "body": "", "gen": ["Download a region from its row", "The switch didn't say how large a region was. Show its size, and a button that downloads it."],
                "files": [f("regions", "M", "RegionList.tsx", "src/maps", 7, 1, False, REGIONS)]},
        "rate": {"id": "rate", "name": "rate-limits", "col": 2, "color": 5, "tip": "rate3", "origin": "", "ahead": 3, "kind": "work", "say": "Run the rate limit tests", "ago": "6 min",
                 "subject": "", "body": "", "gen": ["Exempt health checks from rate limits", "Monitors poll /healthz and /version as often as /status."],
                 "files": [f("limits", "M", "limits.ts", "src/api", 5, 1, False, LIMITS), f("ltest", "M", "limits.test.ts", "tests", 4, 0, False, LIMITS_TEST)]},
        "storm": {"id": "storm", "name": "storm-digest", "col": 3, "color": 1, "tip": "storm3", "origin": "storm2", "ahead": 1, "kind": "done", "say": "The morning digest is done and its tests pass", "ago": "11 min",
                  "subject": "", "body": "", "gen": ["", ""], "files": []},
    }
    tides = [f("errors", "A", "errors.ts", "src/forecast", 8, 0, False, []), f("tides", "M", "tides.ts", "src/forecast", 15, 4, False, TIDES),
             f("fixtures", "M", "fixtures.ts", "tests", 1, 0, False, []), f("ftest", "M", "forecast.test.ts", "tests", 7, 2, False, [])]
    return {"rows": rows, "trees": trees, "tides": tides}


TRY_CSS = r"""
.try{display:flex;flex-direction:column;gap:10px;padding:8px 0 0;background:#f1f1ee;border-radius:12px;overflow:hidden}
.tbar{display:flex;justify-content:center;align-items:center;gap:8px;height:38px;padding:0 14px;color:#5c5c58;white-space:nowrap}
.w .pill{height:28px;padding:0 12px;border-radius:14px;background:#dfdfda;color:#1f1f1e;font-size:12.5px}
.w .pill.on{background:#1f1f1e;color:#fff}
.w .pill:hover{filter:brightness(.95)}
.w .hr:hover,.w .r:hover,.w .rr:hover,.w .tab:hover{background:var(--hov)}
.w .hr.sel:hover{background:var(--sel)}.w .r.sel:hover{background:var(--rsel)}.w .tab.on:hover{background:var(--tabon)}
.w .ib:hover,.w .pw:hover,.w .tl:hover,.w .br:hover,.w .sync:hover{background:rgba(127,127,127,.17)}
.w .go button:hover,.w .next:hover{background:rgba(255,255,255,.13)}.w .next:hover{background:#d4591a}
.w .go.off button:hover{background:none}
.w button:focus-visible,.w .f1:focus-visible,.w .f2:focus-visible{outline:2px solid var(--blue);outline-offset:-2px}
.w .f1,.w .f2{display:block;width:100%;border:0;outline:0;background:none;color:inherit;font:inherit;padding:0;margin:0;resize:none}
.w .f1{font-weight:600;height:20px}.w .f2{height:58px;margin-top:6px;line-height:18px}
.w .f1::placeholder{color:var(--tx2);opacity:1;font-weight:400}.w .f2::placeholder{color:var(--tx2);opacity:1}
.gd{position:absolute;top:50%;border-radius:50%;z-index:3;transform:translate(-50%,-50%);box-sizing:border-box}
.fw{display:flex;align-items:center;width:calc(100% - 12px);margin:0 6px;border-radius:6px;position:relative}
.fw .fr{width:100%!important;margin:0!important}
.fw .stg{position:absolute;right:4px;top:1px;height:22px!important;display:none!important;background:var(--bg)!important;box-shadow:0 0 0 1px var(--line)}
.fw:hover .stg,.fw .stg:focus-visible{display:flex!important}
.fold{display:grid;transition:grid-template-rows .24s cubic-bezier(.2,.8,.25,1),opacity .18s ease-out}
.fold>div{min-height:0;overflow:hidden}
.scrim{position:absolute!important;inset:0;width:100%;height:100%;z-index:7}
.menu{padding:6px}
.w .mi{display:flex;align-items:center;gap:8px;width:100%;height:28px;padding:0 10px;border-radius:7px;white-space:nowrap}
.w .mi:hover{background:var(--hov)}
.mi .k{margin-left:auto;color:var(--tx2);padding-left:18px}
.emp{display:grid;place-items:center;flex:1;color:var(--tx2);padding:40px;text-align:center}
@media (prefers-reduced-motion:reduce){.fold{transition:none}}
"""

TRY_JS = r"""
const DATA = __DATA__;
const COL = 12, X0 = 15, ROW = 28;
const clone = (x) => JSON.parse(JSON.stringify(x));
const start = () => ({ trees: clone(DATA.trees), made: [], wt: 'feed', sel: 'w-feed', file: { feed: 'ingest' }, pop: '', amend: false, kept: null, writing: false, busy: '', lip: null, seq: 0 });

class Component extends DCLogic {
  state = { theme: '', all: true, ...start() };

  componentWillUnmount() { clearTimeout(this.t1); clearTimeout(this.t2); clearTimeout(this.t3); }

  tree(id) { return this.state.trees[id || this.state.wt]; }
  patch(id, change) { this.setState((s) => ({ trees: { ...s.trees, [id]: { ...s.trees[id], ...change } } })); }

  go(id) { this.leaveAmend(); this.setState({ wt: id, sel: 'w-' + id, pop: '', lip: null }); }
  pick(id) { if (id.startsWith('w-')) this.go(id.slice(2)); else this.setState({ sel: id, pop: '' }); }

  leaveAmend() {
    const s = this.state;
    if (!s.amend) return;
    this.patch(s.wt, s.kept);
    this.setState({ amend: false, kept: null });
  }
  startAmend() {
    const s = this.state, t = this.tree();
    if (s.amend) { this.setState({ pop: '' }); return; }
    const made = s.made.find((m) => m.id === t.tip);
    const subject = made ? made.subject : DATA.rows.find((r) => r.id === t.tip).subject;
    const kept = { subject: t.subject, body: t.body };
    this.patch(s.wt, { subject, body: made ? made.body : 'Wait twice as long after each failure, up to ten minutes.' });
    this.setState({ amend: true, kept, pop: '' });
  }

  stage(key, staged) {
    const t = this.tree();
    this.patch(t.id, { files: t.files.map((f) => (key === '*' || f.key === key ? { ...f, staged } : f)) });
    this.setState({ pop: '' });
  }

  generate() {
    if (this.state.writing) { clearTimeout(this.t1); this.setState({ writing: false }); return; }
    const id = this.state.wt;
    this.setState({ writing: true, pop: '' });
    this.t1 = setTimeout(() => {
      const t = this.tree(id);
      const again = t.again && this.state.made.some((m) => m.tree === id);
      this.patch(id, again ? { subject: t.again[0], body: t.again[1] } : { subject: t.gen[0], body: t.gen[1] });
      this.setState({ writing: false });
    }, 1600);
  }

  commit(thenPush) {
    const s = this.state, t = this.tree();
    if (s.writing || s.busy || !t.subject.trim()) return;
    const back = { trees: clone(s.trees), made: clone(s.made), sel: s.sel };
    let files = t.files.filter((f) => f.staged), rest = t.files.filter((f) => !f.staged);
    if (!files.length && !s.amend) { files = t.files; rest = []; }
    const seq = s.seq + 1, hash = ['9f2c1ab0', '3d81e7c4', 'b60f52d9', '17ce94a3', 'e4a8306b'][(seq - 1) % 5];
    const id = 'n' + seq;
    let made = s.made, parent = t.tip, ahead = t.ahead + 1, old = null;
    if (s.amend) {
      old = s.made.find((m) => m.id === t.tip);
      const base = old || DATA.rows.find((r) => r.id === t.tip);
      parent = base.parents[0]; ahead = Math.max(t.ahead, 1);
      if (old) files = [...old.files.filter((o) => !files.some((f) => f.key === o.key)), ...files];
    }
    const commit = { id, tree: t.id, col: t.col, color: t.color, subject: t.subject.trim(), body: t.body, parents: [parent], author: 'Sam Rivera', date: 'Just now', ago: 'now', hash, files, replaces: s.amend ? t.tip : '' };
    made = [commit, ...made];
    const draft = s.amend ? s.kept : { subject: '', body: '' };
    const gone = !rest.length && t.kind !== 'wait' && !(s.all && t.say);
    this.setState({
      made, seq, amend: false, kept: null, pop: '',
      trees: { ...s.trees, [t.id]: { ...t, ...draft, files: rest, tip: id, ahead } },
      lip: { tree: t.id, text: s.amend ? 'Amended to' : 'Committed', hash, back },
      sel: rest.length ? s.sel : id, file: { ...s.file, [t.id]: rest[0] ? rest[0].key : '' },
    }, () => { if (thenPush) this.push(); });
    clearTimeout(this.t3);
    this.t3 = setTimeout(() => this.setState({ lip: null }), 8000);
  }
  undo() { const b = this.state.lip && this.state.lip.back; if (b) this.setState({ trees: b.trees, made: b.made, sel: b.sel, lip: null }); }

  push() {
    const id = this.state.wt;
    if (this.state.busy) return;
    this.setState({ busy: id, pop: '', lip: null });
    this.t2 = setTimeout(() => { const t = this.tree(id); this.patch(id, { origin: t.tip, ahead: 0 }); this.setState({ busy: '' }); }, 1500);
  }

  graph(rows, live) {
    const at = {}; rows.forEach((r, i) => { at[r.id] = i; });
    const cx = (c) => X0 + c * COL, cy = (i) => i * ROW + ROW / 2, end = rows.length * ROW;
    const reach = rows.map((r) => r.col), paths = Array(8).fill('M0 0');
    rows.forEach((r, i) => r.parents.forEach((pid, n) => {
      const j = at[pid], p = j === undefined ? null : rows[j], xa = cx(r.col), ya = cy(i);
      let d, col = r.col, color = r.color, to = p ? j : rows.length - 1;
      if (!p) d = `M${xa} ${ya}V${end}`;
      else if (p.col === r.col) d = `M${xa} ${ya}V${cy(j)}`;
      else {
        const xb = cx(p.col), yb = cy(j), s = xb > xa ? 1 : -1;
        if (n === 0) d = `M${xa} ${ya}V${yb - 9}Q${xa} ${yb} ${xa + 9 * s} ${yb}H${xb}`;
        else { d = `M${xa} ${ya}H${xb - 9 * s}Q${xb} ${ya} ${xb} ${ya + 9}V${yb}`; col = p.col; color = p.color; }
      }
      for (let k = i; k <= to; k++) reach[k] = Math.max(reach[k], col);
      paths[color] += d;
    }));
    return { reach, paths, cx };
  }

  renderVals() {
    const s = this.state, t = this.tree();
    const isLive = s.sel === 'w-' + s.wt, open = isLive && (t.files.length > 0 || s.amend);
    const order = ['feed', 'off', 'rate', 'storm'];
    const liveIds = order.filter((id) => { const x = s.trees[id]; return s.all ? x.files.length || x.say : id === s.wt && (x.files.length || s.sel === 'w-' + id); });
    const dropped = new Set(s.made.map((m) => m.replaces).filter(Boolean));
    const rows = [
      ...liveIds.map((id) => ({ id: 'w-' + id, live: s.trees[id], col: s.trees[id].col, color: s.trees[id].color, parents: [s.trees[id].tip] })),
      ...s.made.filter((m) => !dropped.has(m.id)), ...DATA.rows.filter((r) => !dropped.has(r.id)),
    ];
    const g = this.graph(rows);
    const badges = {};
    const add = (id, b) => { (badges[id] = badges[id] || []).push(b); };
    order.forEach((id) => {
      const x = s.trees[id], cur = id === s.wt, same = x.origin === x.tip;
      add(x.tip, { name: x.name, cls: cur ? 'bdg cur' : 'bdg', remote: same });
      if (x.origin && !same) add(x.origin, { name: x.name, cls: 'bdg ref', remote: true });
    });
    add('m', { name: 'main', cls: 'bdg', remote: true });
    add('tile2', { name: 'tile-cache', cls: 'bdg', remote: true });
    add('v', { name: 'v1.4.0', cls: 'bdg ref' }); add('x3', { name: 'v1.3.0', cls: 'bdg ref' });

    const kinds = (x) => ({ work: x.kind === 'work', wait: x.kind === 'wait', done: x.kind === 'done', sayCls: 'fade ' + ({ work: 'shim', wait: 'warn', done: 'mu' })[x.kind] });
    const view = rows.map((r, i) => {
      const sel = r.id === s.sel, lead = g.cx(g.reach[i]) + 7, head = r.id === t.tip;
      const ground = sel ? 'var(--sel)' : 'var(--bg)', x = g.cx(r.col) - 6, lane = `var(--l${r.color})`;
      const dot = (d, style) => `left:${x}px;width:${d}px;height:${d}px;${style}`;
      const base = { id: r.id, cls: sel ? 'hr sel' : 'hr', pick: () => this.pick(r.id), grid: `grid-template-columns:${lead - 10}px minmax(0,1fr)` + (r.live ? '' : ' 30px'), ring: false };
      if (r.live) {
        const n = r.live.files.length, plain = !s.all;
        return { ...base, live: true, commit: false, speaks: !plain, plain, words: n === 1 ? '1 uncommitted file' : n ? n + ' uncommitted files' : 'No uncommitted changes',
          name: r.live.name, bcls: r.live.id === s.wt ? 'bdg cur' : 'bdg', say: r.live.say, ago: r.live.ago, n: n || '', up: !n && r.live.ahead ? '↑' + r.live.ahead : '', ...kinds(r.live),
          dot: n ? dot(9.6, `background:${ground};border:1.6px solid ${lane}`) : dot(5.2, `background:${lane}`) };
      }
      return { ...base, live: false, commit: true, badges: badges[r.id] || [], subject: r.subject, scls: head ? 'cut b' : 'cut', ago: r.ago, ring: head,
        ringStyle: dot(14.8, `background:${ground};border:1.6px solid var(--cur)`), dot: dot(head ? 7.2 : 8, `background:${lane}`) };
    });

    // The review
    const staged = t.files.filter((f) => f.staged), unstaged = t.files.filter((f) => !f.staged);
    const commit = isLive ? null : rows.find((r) => r.id === s.sel) || rows.find((r) => !r.live);
    const shown = isLive ? t.files : commit.files || (commit.id === 'f' ? DATA.tides : []);
    const key = isLive ? s.file[s.wt] : s.file[s.sel] || (commit.id === 'f' ? 'tides' : '');
    const file = shown.find((f) => f.key === key) || shown[0];
    const slot = isLive ? s.wt : s.sel;
    const fileView = (f) => ({ ...f, lcls: 'fl l' + f.st, plus: '+' + f.plus, minus: '−' + f.minus, cls: file && f.key === file.key ? 'fr sel' : 'fr',
      pick: () => this.setState({ file: { ...s.file, [slot]: f.key } }), act: f.staged ? 'Unstage' : 'Stage', move: () => this.stage(f.key, !f.staged) });
    const lines = file ? file.lines : [];

    // The composer
    const n = staged.length, many = (k) => k === 1 ? '1 File' : k + ' Files';
    const ready = !!t.subject.trim() && !s.writing && !s.busy;
    const goText = s.amend ? 'Amend Commit' : n ? 'Commit ' + many(n) : 'Stage All and Commit';
    const lipMine = s.lip && s.lip.tree === s.wt, busy = s.busy === s.wt;
    const waiting = t.files.length > 0 && !open, total = t.files.length;
    const approval = t.kind === 'wait' && !lipMine && open;
    const quiet = !open && !waiting;
    const key_ = (e) => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); this.commit(false); } };
    const toggle = (name) => () => this.setState({ pop: s.pop === name ? '' : name });
    const pills = (defs) => defs.map(([label, on, act]) => ({ label, cls: on ? 'pill on' : 'pill', act }));
    const treeView = (id) => { const x = s.trees[id], k = x.files.length; return { id, name: x.name, say: x.say, ago: x.ago, n: k || '', up: x.ahead ? '↑' + x.ahead : '', cur: id === s.wt, ...kinds(x), l2: x.kind === 'wait' ? 'l2 warn' : 'l2',
      cls: id === s.wt ? 'r two sel' : 'r two', tab: id === s.wt ? 'tab on' : 'tab', rr: id === s.wt ? 'rr sel' : 'rr', pick: () => this.go(id) }; };
    const of = (k) => order.filter((id) => s.trees[id].kind === k);
    return {
      theme: s.theme, themes: pills([['Light', !s.theme, () => this.setState({ theme: '' })], ['Dark', !!s.theme, () => this.setState({ theme: 'dk' })]]),
      graphs: pills([['Every worktree (D)', s.all, () => this.setState({ all: true, pop: '' })], ['This worktree (C)', !s.all, () => this.setState({ all: false, pop: '' })]]),
      again: () => { clearTimeout(this.t1); clearTimeout(this.t2); clearTimeout(this.t3); this.setState(start()); },
      trees: order.map(treeView), cards: ['off', 'feed', 'rate', 'storm'].map(treeView), all: s.all, one: !s.all,
      nextWait: () => this.go(of('wait')[0]), nextWork: () => { const w = of('work'); this.go(w[(w.indexOf(s.wt) + 1) % w.length]); }, nextDone: () => this.go(of('done')[0]),
      rows: view, p0: g.paths[0], p1: g.paths[1], p2: g.paths[2], p3: g.paths[3], p4: g.paths[4], p5: g.paths[5], p6: g.paths[6], p7: g.paths[7], gh: rows.length * ROW,
      isLive, isCommit: !isLive, hash: commit ? commit.hash : '', subject_: commit ? commit.subject : '', body_: commit && commit.body ? commit.body : '', hasBody: !!(commit && commit.body), author: commit ? commit.author : '', date: commit ? commit.date : '',
      parent: commit && commit.parents[0] ? (rows.find((r) => r.id === commit.parents[0]) || { hash: '' }).hash : '',
      hasUnstaged: isLive && unstaged.length > 0, hasStaged: isLive && staged.length > 0, unstaged: unstaged.map(fileView), staged: staged.map(fileView), nUnstaged: unstaged.length, nStaged: n,
      stageAll: () => this.stage('*', true), unstageAll: () => this.stage('*', false),
      hasFiles: !isLive && shown.length > 0, files: isLive ? [] : shown.map(fileView), nFiles: shown.length === 1 ? '1 file changed' : shown.length + ' files changed',
      hasFile: !!file, dir: file ? file.dir + '/' : '', fname: file ? file.name : '', lines: lines.map((l) => ({ ...l, code: !l.hk })), noLines: !lines.length,
      nothing: isLive && !file ? 'Nothing uncommitted in ' + t.name + '.' : "This commit's diff isn't drawn on this board. Try “Fix high water times for stations across the date line”.",
      foldStyle: `grid-template-rows:${open ? '1fr' : '0fr'};opacity:${open ? 1 : 0}`, inert: open ? undefined : true, underStyle: `height:${open ? 232 : quiet && !lipMine ? 84 : 122}px`,
      cardCls: open ? 'card' : 'card only', tab: open ? 0 : -1,
      lipDone: !!lipMine, lipText: lipMine ? s.lip.text : '', lipHash: lipMine ? s.lip.hash : '', undo: () => this.undo(),
      lipWait: waiting && !lipMine, waitText: total === 1 ? '1 uncommitted file' : total + ' uncommitted files', draft: t.subject, reopen: () => this.go(s.wt), lane: `fill:none;stroke-width:1.7;stroke:var(--l${t.color})`,
      lipAsk: approval, ask: t.say,
      writing: s.writing, notWriting: !s.writing, subject: t.subject, body: t.body, count: t.subject.length || '',
      onSubject: (e) => this.patch(t.id, { subject: e.target.value }), onBody: (e) => this.patch(t.id, { body: e.target.value }), onKey: key_,
      hint: s.amend ? 'Message' : 'Message for ' + (n || total) + (n ? ' staged' : '') + ((n || total) === 1 ? ' file' : ' files'),
      mode: s.amend ? 'Amend ' + (rows.find((r) => r.id === t.tip) || { hash: '' }).hash : 'New commit', genText: s.writing ? 'Stop' : t.subject ? 'Rewrite' : 'Generate', genCls: s.writing ? 'tl on' : 'tl', generate: () => this.generate(),
      goText, goCls: ready ? 'go' : 'go off', commit: () => this.commit(false), commitPush: () => this.commit(true),
      name: t.name, agentOn: t.kind === 'work' || (t.kind === 'done' && !quiet), agentSay: t.say, agentCls: 'fade ' + (t.kind === 'work' ? 'shim' : ''),
      quietWords: !t.ahead && !busy && t.kind !== 'work' ? 'up to date with origin' : '', busy, up: t.ahead > 0 && !busy && !quiet, upN: t.ahead, next: t.ahead > 0 && !busy && quiet, push: () => this.push(),
      popBranch: s.pop === 'branch', popMode: s.pop === 'mode', popGo: s.pop === 'go', popPlus: s.pop === 'plus', anyPop: !!s.pop, close: () => this.setState({ pop: '' }),
      openBranch: toggle('branch'), openMode: toggle('mode'), openGo: toggle('go'), openPlus: toggle('plus'),
      newCommit: () => { this.leaveAmend(); this.setState({ pop: '' }); }, amend: () => this.startAmend(),
    };
  }
}
"""


def sc_if(name: str, inner: str) -> str:
    return f'<sc-if value="{{{{{name}}}}}" hint-placeholder-val="{{{{false}}}}">{inner}</sc-if>'


def sc_for(name: str, var: str, inner: str, n: int = 3) -> str:
    return f'<sc-for list="{{{{{name}}}}}" as="{var}" hint-placeholder-count="{n}">{inner}</sc-for>'


def board_try() -> Board:
    marks = lambda v: sc_if(f"{v}.work", mark("work")) + sc_if(f"{v}.wait", mark("wait")) + sc_if(f"{v}.done", mark("done"))
    pills = lambda name: sc_for(name, "p", '<button class="{{p.cls}}" type="button" onClick="{{p.act}}">{{p.label}}</button>', 2)
    bar = (f'<div class="tbar"><span>Appearance</span>{pills("themes")}<span style="margin-left:14px">The graph shows</span>{pills("graphs")}'
           '<span style="margin-left:14px"></span><button class="pill" type="button" onClick="{{again}}">Start Over</button></div>')
    side_rows = sc_for("trees", "t", '<button class="{{t.cls}}" type="button" onClick="{{t.pick}}"><span class="l1"><span>{{t.name}}</span><span class="lb"><span class="cnt">{{t.n}}</span>' + marks("t")
                       + '</span></span><span class="{{t.l2}}"><span class="fade">{{t.say}}</span><span class="lb">{{t.ago}}</span></span></button>', 4)
    side = sidebar("")
    side = side[: side.index('<div class="wts">') + len('<div class="wts">')] + side_rows + side[side.index(f'</div><button class="r" type="button">tideline-ios'):]
    chip = lambda act, mk, words: f'<button class="tab" type="button" style="gap:6px" onClick="{{{{{act}}}}}">{mk}{words}</button>'
    title = ('<div class="trow">' + sc_if("all", f'<button class="tab" type="button" style="font-weight:600" onClick="{{{{openBranch}}}}">{icon("folder-git-2")}tideline{icon("chevron-down", "xs")}</button><span class="vs"></span>'
             + chip("nextWait", mark("wait"), '<span class="warn">1 needs approval</span>') + chip("nextWork", mark("work"), "2 working") + chip("nextDone", mark("done"), "1 finished"))
             + sc_if("one", f'<button class="tab" type="button">{icon("folder-git-2")}tideline</button><span class="vs"></span>'
                     + sc_for("trees", "t", '<button class="{{t.tab}}" type="button" onClick="{{t.pick}}">' + marks("t") + '<span>{{t.name}}</span><span class="cnt num" style="font-size:12.5px">{{t.n}}</span></button>', 4) + ib("plus", "New worktree"))
             + '<span class="sp"></span>' + ib("arrow-up-down", "Order of history") + ib("user", "Who commits go out as") + ib("search", "Go to a branch, tag or stash") + ib("panel-right", "Hide the review") + "</div>")
    row = ('<button class="{{r.cls}}" type="button" style="{{r.grid}}" onClick="{{r.pick}}"><span></span>'
           + sc_if("r.ring", '<span class="gd" style="{{r.ringStyle}}"></span>') + '<span class="gd" style="{{r.dot}}"></span>'
           + sc_if("r.live", '<span class="s">' + sc_if("r.plain", '<span class="mu">{{r.words}}</span>')
                   + sc_if("r.speaks", '<span class="{{r.bcls}}">{{r.name}}</span>' + marks("r") + '<span class="{{r.sayCls}}" style="flex:1 1 0">{{r.say}}</span><span class="cnt num">{{r.n}}</span><span class="act num" style="font-weight:600">{{r.up}}</span><span class="mu num" style="width:44px;text-align:right">{{r.ago}}</span>') + "</span>")
           + sc_if("r.commit", '<span class="s">' + sc_for("r.badges", "b", '<span class="{{b.cls}}">{{b.name}}' + sc_if("b.remote", '<span class="bs"></span><span class="ro">origin</span>') + "</span>", 1)
                   + '<span class="{{r.scls}}">{{r.subject}}</span></span><span class="dt n">{{r.ago}}</span>') + "</button>")
    svg = '<svg class="gsvg" width="70" height="{{gh}}" aria-hidden="true">' + "".join(f'<path class="ln" d="{{{{p{i}}}}}" style="stroke:var(--l{i})"></path>' for i in (7, 6, 5, 4, 3, 1, 2, 0)) + "</svg>"

    # the composer
    lane = '<svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true" style="flex:none"><circle cx="5" cy="5" r="3.9" style="{{lane}}"></circle></svg>'
    lips = (sc_if("lipDone", f'<div class="lip">{icon("check", "s")}<span>{{{{lipText}}}} <span class="mono" style="font-size:12px">{{{{lipHash}}}}</span></span><span class="sp"></span><button class="pw act" type="button" style="height:24px;font-weight:500" onClick="{{{{undo}}}}">Undo</button></div>')
            + sc_if("lipWait", f'<button class="lip" type="button" onClick="{{{{reopen}}}}">{lane}<span class="m">{{{{waitText}}}}</span><span class="mu fade" style="flex:1 1 0">{{{{draft}}}}</span>{icon("chevron-up", "s")}<span style="width:4px"></span></button>')
            + sc_if("lipAsk", f'<div class="lip amb">{icon("circle-alert", "s")}<span class="cut">{{{{ask}}}}</span><span class="sp"></span><button class="pw" type="button" style="height:24px;color:inherit;font-weight:500">Open in Terminal</button></div>'))
    text = ('<div class="txt" style="min-height:102px">' + sc_if("writing", '<div class="bars"><i style="width:62%"></i><i style="width:92%;margin-top:6px"></i><i style="width:78%"></i></div>')
            + sc_if("notWriting", '<div style="display:flex;gap:10px"><input class="f1" aria-label="Commit message, first line" tabIndex="{{tab}}" placeholder="{{hint}}" value="{{subject}}" onChange="{{onSubject}}" onKeyDown="{{onKey}}"><span class="num mu" style="font-size:11px">{{count}}</span></div>'
                    '<textarea class="f2" aria-label="Commit message, the rest" tabIndex="{{tab}}" value="{{body}}" onChange="{{onBody}}" onKeyDown="{{onKey}}"></textarea>') + "</div>")
    tools = (f'<div class="tools"><button class="tl ic" type="button" tabIndex="{{{{tab}}}}" aria-label="Stage, stash or discard" onClick="{{{{openPlus}}}}">{icon("plus")}</button>'
             f'<button class="tl" type="button" tabIndex="{{{{tab}}}}" onClick="{{{{openMode}}}}">{{{{mode}}}}{icon("chevron-down", "xxs")}</button>'
             f'<button class="{{{{genCls}}}}" type="button" tabIndex="{{{{tab}}}}" onClick="{{{{generate}}}}">{icon("claude", "s")}{{{{genText}}}}</button>'
             f'<button class="tl ic" type="button" tabIndex="{{{{tab}}}}" aria-label="Signed with SSH">{icon("shield", "s")}</button><span class="sp"></span>'
             f'<span class="{{{{goCls}}}}"><button type="button" tabIndex="{{{{tab}}}}" onClick="{{{{commit}}}}">{{{{goText}}}}</button><button class="cv" type="button" tabIndex="{{{{tab}}}}" aria-label="More ways to commit" onClick="{{{{openGo}}}}">{icon("chevron-down", "xxs")}</button></span></div>')
    strip_ = (f'<div class="strip"><button class="br" type="button" onClick="{{{{openBranch}}}}">{icon("git-branch", "xs")}{{{{name}}}}{icon("chevron-down", "xxs")}</button><span class="mu" style="font-size:12.5px">{{{{quietWords}}}}</span>'
              + sc_if("agentOn", f'<span class="vs"></span><span class="ag">{icon("claude", "s")}<span class="{{{{agentCls}}}}">{{{{agentSay}}}}</span></span>') + '<span class="sp"></span>'
              + sc_if("busy", sync_buttons("busy")) + sc_if("up", '<button class="sync act" type="button" onClick="{{push}}">↑{{upN}}</button>')
              + sc_if("next", f'<button class="next" type="button" onClick="{{{{push}}}}">{icon("arrow-up-from-dot", "s")}Push {{{{upN}}}}</button>') + ib("fetch", "Fetch from origin", "n") + "</div>")
    mi = lambda act, words, k="", cls="": f'<button class="mi {cls}" type="button" onClick="{{{{{act}}}}}">{words}<span class="k">{k}</span></button>'
    menus = (sc_if("popPlus", f'<div class="pop menu" style="left:8px;bottom:84px;width:216px">{mi("stageAll", "Stage all", "⌥⌘S")}{mi("unstageAll", "Unstage all")}{mi("close", "Stash changes", "⇧⌘S")}{mi("close", "Discard all changes…", "", "red")}</div>')
             + sc_if("popMode", f'<div class="pop menu" style="left:40px;bottom:84px;width:230px">{mi("newCommit", "New commit")}{mi("amend", "Amend the last commit", "⌥⌘↩")}</div>')
             + sc_if("popGo", f'<div class="pop menu" style="right:8px;bottom:84px;width:216px">{mi("commit", "Commit", "⌘↩")}{mi("commitPush", "Commit and Push", "⇧⌘↩")}{mi("amend", "Amend", "⌥⌘↩")}</div>'))
    rr = lambda ic, name, e="": f'<button class="rr" type="button" onClick="{{{{close}}}}">{ic}<span>{name}</span><span class="e">{e}</span></button>'
    card = sc_if("popBranch", f'<div class="pop" style="left:0;right:0;bottom:46px">'
                 f'<div class="fld">{icon("search")}<span>Go to a branch, tag or stash</span></div><div class="sec f"><div class="sh">Worktrees<span class="c">5</span></div>'
                 + sc_for("cards", "t", '<button class="{{t.rr}}" type="button" onClick="{{t.pick}}">' + marks("t") + '<span style="flex:none">{{t.name}}</span><span class="{{t.sayCls}}" style="font-size:12.5px">{{t.say}}</span><span class="e"><span class="cnt">{{t.n}}</span><span>{{t.up}}</span></span></button>', 4)
                 + rr(icon("folder-git-2", "g"), "main", "up to date with origin") + '</div><div class="sec"><div class="sh">Not in a worktree<span class="c">2</span></div>' + rr(icon("git-branch"), "tile-cache", "2 ahead of main")
                 + rr(icon("git-branch"), "noor/ingest-backpressure", "merged") + '</div><div class="sec"><div class="sh">Stashes<span class="c">1</span></div>' + rr(icon("archive", "g"), "Try a darker legend for the swell chart", "6 h")
                 + '</div><div style="display:flex;gap:2px;align-items:center;height:42px;padding:0 6px;border-top:1px solid var(--line)"><button class="pw" type="button">New Branch…</button><button class="pw" type="button">New Worktree…</button><span class="sp"></span><button class="pw mu" type="button">Remotes…</button></div></div>')
    dock = (f'<div class="dock" style="left:12px;right:12px">{lips}{card}{menus}<div class="{{{{cardCls}}}}"><div class="fold" style="{{{{foldStyle}}}}"><div>{text}{tools}</div></div>{strip_}</div></div>')
    graph = (f'<div class="mid" style="flex:none;width:{GRAPH}px">' + sc_if("anyPop", '<button class="scrim" type="button" aria-label="Close" onClick="{{close}}" style="z-index:4"></button>')
             + f'<div class="hist grow" style="overflow-y:auto;padding-bottom:210px">{svg}{sc_for("rows", "r", row, 20)}</div><div class="under" style="{{{{underStyle}}}}"></div>{dock}</div>')

    # the review
    frow = ('<div class="fw"><button class="{{f.cls}}" type="button" onClick="{{f.pick}}"><span class="{{f.lcls}}">{{f.st}}</span><span class="fn cut">{{f.name}}</span><span class="ff cut">{{f.dir}}</span>'
            '<span class="lc"><span class="plus">{{f.plus}}</span><span class="minus">{{f.minus}}</span></span></button>%s</div>')
    stg = '<button class="pw stg" type="button" onClick="{{f.move}}">{{f.act}}</button>'
    gh = lambda t, n, act, words: f'<div class="gh"><span class="gt">{t}</span><span class="mu">{{{{{n}}}}}</span><span class="sp"></span><button class="pw" type="button" style="height:22px;padding:0 6px" onClick="{{{{{act}}}}}">{words}</button></div>'
    review = ('<div class="dp" style="border-left:1px solid var(--line)"><div class="ph">' + sc_if("isLive", '<span class="ttl">Uncommitted Changes</span>')
              + sc_if("isCommit", '<span class="ttl">Commit</span><span class="mono mu" style="font-size:12px;margin-left:8px">{{hash}}</span>' + ib("copy", "Copy the hash"))
              + '<span class="sp"></span>' + ib("search", "Filter files") + ib("list-tree", "Show as a tree") + '</div><div style="flex:none">'
              + sc_if("isCommit", '<div class="ci"><div class="b">{{subject_}}</div>' + sc_if("hasBody", "<div>{{body_}}</div>") + '<div class="kv"><span class="mu">Author</span><span>{{author}}</span><span class="mu">Date</span><span>{{date}}</span><span class="mu">Parent</span><span class="mono" style="font-size:12px">{{parent}}</span></div></div>')
              + sc_if("hasUnstaged", gh("Unstaged", "nUnstaged", "stageAll", "Stage All") + sc_for("unstaged", "f", frow % stg)) + sc_if("hasStaged", gh("Staged", "nStaged", "unstageAll", "Unstage All") + sc_for("staged", "f", frow % stg))
              + sc_if("hasFiles", '<div class="gh"><span class="mu">{{nFiles}}</span></div>' + sc_for("files", "f", frow % "")) + '<div style="height:8px"></div></div>'
              + sc_if("hasFile", '<div class="ph top"><span class="cut"><span class="mu">{{dir}}</span><span class="m">{{fname}}</span></span><span class="sp"></span>' + ib("file-text", "Show the whole file") + ib("search", "Find in diff") + ib("maximize-2", "Maximize") + "</div>")
              + sc_if("noLines", '<div class="emp"><span style="max-width:360px">{{nothing}}</span></div>')
              + '<div class="diff" style="overflow:auto">' + sc_for("lines", "l", sc_if("l.hk", '<div class="hk">{{l.t}}</div>') + sc_if("l.code", '<div class="{{l.c}}"><span>{{l.o}}</span><span>{{l.n}}</span><i></i><code>{{l.t}}</code></div>'), 12) + "</div></div>")
    body = (f'<div class="w {{{{theme}}}} try" style="width:{TRY_W}px;height:{TRY_H}px">{bar}<div class="win" style="width:{W}px;height:{H}px">{side}<div class="main">{title}<div style="flex:1;min-height:0;display:flex">{graph}{review}</div></div></div></div>')
    script = TRY_JS.replace("__DATA__", json.dumps(try_data(), ensure_ascii=False).replace("</", "<\\/")).strip()
    return Board("Wk-Try.dc.html", "Try it · D, and C beside it", TRY_W, TRY_H, page("Try it", body, TRY_W, TRY_H, script, TRY_CSS, dark=None), interactive=True,
                 note="Press Play. Click a live row, then a commit, and watch the composer fold and come back with your draft. Stage or unstage a file from its row, press Commit, then Push 2, and follow the badge for origin as it catches up. Click the branch's name for the card that stands in for the refs panel. The pills switch between D and C, so you can feel what the live rows add. Only the commit “Fix high water times…” and the uncommitted files have diffs.")


# ---------------------------------------------------------------- the page


def all_boards() -> list[list[Board]]:
    rows = [
        [board_today(), board_a(True), board_b(True), board_c(True), board_d(True)],
        [board_a(False), board_b(False), board_c(False), board_d(False)],
        [board_states(False), board_states(True)],
        [board_bars(), board_refs()],
    ]
    rows.append([board_try()])
    return rows


TITLES = [
    "Where the message box could go",
    "The same four, with an older commit selected",
    "The composer in every state",
    "What becomes of the bars and the refs panel",
    "Try it",
]

INTROS = [
    "The idea is a composer that floats at the foot of the graph, the way an agent app's prompt does. With the uncommitted changes selected, you write the message there. With another commit selected, it folds to one line that still says what's waiting. It also holds the branch, its agent, and Push and Pull, so one place says what's going on. Today is on the left, and A to D are four ways to lay out the window around it. They're all the same repository at the same moment, at 1440 by 900.",
    "Each board sits under the one it folds from. The card goes, the strip stays, and the lip on top says there are three uncommitted files and how the message you started begins. What to compare here is how much else moves when you go from one row of history to the next.",
    "This is the same composer in all four layouts, so these states hold whichever you choose. They cover what today's message box, the branch row and the banners over the diff say between them.",
    "The composer takes over the branch row's work, which leaves two questions. What should the one remaining row at the top be for, and does the refs panel still need a column of its own?",
    "D and C, working. Commit, amend, undo, push and Generate all do something, the draft stays with its worktree, and both appearances are there.",
]

EXTRA_NOTES = {
    "nWkPick": {
        "x": 1080, "row": 0, "w": 900,
        "text": "I like the idea, and I'd build D, with C as the first step. The composer is right, but it doesn't fit over today's graph, because selecting the uncommitted changes is what shrinks history to five rows. Putting the review beside the graph gives the composer its room, and nothing moves as you step through commits. Giving every worktree a live row then makes the graph the place you watch agents from, which no tab can do.",
    },
    "nWkOpen": {
        "x": 2060, "row": 0, "w": 900,
        "text": "Still open. DESIGN.md keeps shadows for popovers and a few small controls, so a composer that floats would need an exception there. C and D lose the author, date and hash columns, which matters if you scan history by author. Push and Pull share one place, so you can't click them from memory. A narrow window isn't drawn, and below about 1200 points the review has to go back under the graph. Nothing here is built.",
    },
}

# The folded boards sit under the ones they fold from, and Today has none.
STARTS = [0, W + 80, 0, 0, 0]


def layout(rows: list[list[Board]]) -> tuple[dict, dict]:
    boards: dict[str, dict] = {}
    notes: dict[str, dict] = {}
    row_y: list[int] = []
    y = 0
    for index, row_boards in enumerate(rows):
        row_y.append(y)
        left = STARTS[index]
        width = sum(b.w for b in row_boards) + 80 * (len(row_boards) - 1)
        notes[f"tWk{index}"] = {"x": left, "y": y - 520, "text": TITLES[index], "kind": "title1", "maxW": max(width, 2000), "page": PAGE_ID}
        notes[f"nWk{index}"] = {"x": left, "y": y - 340, "w": 1000, "text": INTROS[index], "page": PAGE_ID}
        x = left
        tallest = 0
        for b in row_boards:
            entry = {"x": x, "y": y, "w": b.w, "h": b.h, "page": PAGE_ID, "title": b.title}
            if b.interactive:
                entry["is_interactive"] = True
            boards[b.file] = entry
            notes["n" + re.sub(r"[^A-Za-z0-9]", "", b.file.removesuffix(".dc.html"))] = {
                "x": x, "y": y + b.h + 40, "w": min(b.w, 720), "text": b.note, "page": PAGE_ID,
            }
            x += b.w + 80
            tallest = max(tallest, b.h)
        y += tallest + 40 + 300 + 640
    for key, note in EXTRA_NOTES.items():
        notes[key] = {"x": note["x"], "y": row_y[note["row"]] - 340, "w": note["w"], "text": note["text"], "page": PAGE_ID}
    return boards, notes


@click.command()
@click.option("--out", "out", type=click.Path(file_okay=False, path_type=Path), required=True, help="The folder that holds project/.")
@click.option("--canvas", "canvas", type=click.Path(dir_okay=False, exists=True, path_type=Path), help="A canvas.json to add the Workspace page to.")
def main(out: Path, canvas: Path | None) -> None:
    """Write the Workspace boards, and optionally merge them into a canvas.json."""
    rows = all_boards()
    project = out / "project"
    project.mkdir(parents=True, exist_ok=True)
    for b in (b for r in rows for b in r):
        (project / b.file).write_text(b.html)
        click.echo(f"{b.file}  {b.w}×{b.h}  {len(b.html) // 1024} KB")
    if canvas:
        data = json.loads(canvas.read_text())
        boards, notes = layout(rows)
        clashes = sorted(k for k in notes if k in data["notes"] and data["notes"][k].get("page") != PAGE_ID)
        if clashes:
            raise click.ClickException(f"Note ids already used on other pages: {', '.join(clashes)}")
        stale = sorted(k for k, v in data["boards"].items() if v.get("page") == PAGE_ID and k not in boards)
        data["boards"] = {k: v for k, v in data["boards"].items() if v.get("page") != PAGE_ID}
        data["notes"] = {k: v for k, v in data["notes"].items() if v.get("page") != PAGE_ID}
        data["boards"].update(boards)
        data["notes"].update(notes)
        data["order"] = [f for f in data["order"] if f in data["boards"]] + [f for f in boards if f not in data["order"]]
        if not any(p["id"] == PAGE_ID for p in data["pages"]):
            data["pages"].append({"id": PAGE_ID, "name": PAGE_NAME})
        canvas.write_text(json.dumps(data, ensure_ascii=False, indent=2))
        click.echo(f"Merged {len(boards)} boards and {len(notes)} notes into {canvas}")
        for name in stale:
            click.echo(f"No longer drawn, remove from the canvas: project/{name}")


if __name__ == "__main__":
    main()
