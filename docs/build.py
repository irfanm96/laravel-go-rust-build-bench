#!/usr/bin/env python3
"""Builds docs/index.html from docs/results.json. Run: python3 docs/build.py"""
import html
import json
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, "results.json")))
RUNS = DATA["runs"]
SERVERS = DATA["servers"]
LANGS = [("go", "Go"), ("rust", "Rust")]
CASES = [("cold", "Cold", "Nothing cached: the first build of a new application."),
         ("warm", "Warm", "The same commit built again."),
         ("change", "Small change", "One line of application code changed.")]
# Where the build ran. CodeBuild builds for the server's architecture: x86_64 for the t3 servers, arm64 for the m8g.
PLACES = [(s["name"], "server", s["name"], f'{s["name"]} ({s["cpus"]} vCPU, {s["memory_gb"]} GB, {s["arch"]})') for s in SERVERS] + [
    ("t3.small", "hosted", "CodeBuild x86_64", "AWS CodeBuild, x86_64"),
    ("m8g.medium", "hosted", "CodeBuild arm64", "AWS CodeBuild, arm64")]
REPO = "https://github.com/irfanm96/laravel-go-rust-build-bench"


def runs(server, where, lang, case):
    return sorted((r for r in RUNS if (r["server"], r["where"], r["language"], r["case"]) == (server, where, lang, case)),
                  key=lambda r: r["run"])


def median(rs, key="build_seconds"):
    values = [r[key] for r in rs if r.get(key) is not None]
    return statistics.median(values) if values else None


def secs(v):
    if v is None:
        return "–"
    v = round(v)
    return f"{v} s" if v < 120 else f"{v} s ({v // 60} min {v % 60:02d} s)"


def short(v):
    return "–" if v is None else f"{round(v)} s"


def each(rs, key="build_seconds"):
    return ", ".join(str(r[key]) for r in rs)


def bars(lang, case):
    rows = []
    for server, where, label, _ in PLACES:
        rs = runs(server, where, lang, case)
        if rs:
            rows.append((label, where, median(rs), rs))
    best = min(r[2] for r in rows)
    top = max(r[2] for r in rows)
    out = []
    for label, where, value, rs in sorted(rows, key=lambda r: r[2]):
        tip = f"{label}\n{len(rs)} run{'s' if len(rs) > 1 else ''}: {each(rs)} s" + ("\nmedian" if len(rs) > 1 else "")
        out.append(f'<div class="b{" w" if value <= best * 1.1 else ""}" tabindex="0" data-tip="{html.escape(tip)}"><span class="l">{label}</span>'
                   f'<span class="t"><i class="s-{lang}{" h" if where == "hosted" else ""}" style="width:{100 * value / top:.2f}%"></i></span>'
                   f'<span class="v">{short(value)}</span></div>')
    return "".join(out)


def table(head, rows, caption=""):
    cells = "".join(f'<th scope="col"{"" if i == 0 else " class=num"}>{h}</th>' for i, h in enumerate(head))
    body = "".join("<tr>" + "".join(f'<th scope="row">{c}</th>' if i == 0 else f'<td class="num">{c}</td>' for i, c in enumerate(r)) + "</tr>"
                   for r in rows)
    return f'<div class="scroll"><table>{f"<caption>{caption}</caption>" if caption else ""}<thead><tr>{cells}</tr></thead><tbody>{body}</tbody></table></div>'


def summary():
    head = ["Build"] + [p[2] for p in PLACES]
    rows = []
    for lang, lname in LANGS:
        for case, cname, _ in CASES:
            row = [f"{lname}, {cname.lower()}"]
            for server, where, _, _ in PLACES:
                rs = runs(server, where, lang, case)
                v = median(rs)
                row.append("–" if v is None else f"{round(v)}{'*' if len(rs) == 1 else ''}")
            rows.append(row)
    return table(head, rows, "Build step, seconds. Median of 3 runs; * one run.")


def ratio(a, b):
    return f"{a / b:.1f}×"


def findings():
    def m(server, where, lang, case):
        return median(runs(server, where, lang, case))
    rust_hosted = [m(s, "hosted", "rust", c) for s in ("t3.small", "m8g.medium") for c in ("warm", "change")]
    rust_server = [m(s["name"], "server", "rust", c) for s in SERVERS for c in ("warm", "change")]
    go_server = [m(s["name"], "server", "go", c) for s in SERVERS for c in ("warm", "change")]
    go_hosted = [m(s, "hosted", "go", c) for s in ("t3.small", "m8g.medium") for c in ("warm", "change")]
    hosted_go_copy = [r["copy_to_server_seconds"] for r in RUNS if r["where"] == "hosted"]
    fe = [r["frontend_seconds"] for r in RUNS if r["where"] == "server"]
    items = [
        f"<b>Rust built faster on CodeBuild in every case, on every server.</b> Warm builds and small changes took "
        f"{round(min(rust_hosted))}–{round(max(rust_hosted))} s on CodeBuild and {round(min(rust_server))}–{round(max(rust_server))} s on the servers: "
        f"{ratio(min(rust_server), max(rust_hosted))} to {ratio(max(rust_server), min(rust_hosted))} as long. "
        f"A cold build took {round(m('m8g.medium', 'hosted', 'rust', 'cold'))}–{round(m('t3.small', 'hosted', 'rust', 'cold'))} s on CodeBuild "
        f"and {round(m('t3.xlarge', 'server', 'rust', 'cold'))} s on the fastest server, the t3.xlarge.",
        "<b>On the servers, Rust took as long warm as cold.</b> By default the compiled output was not kept between deployments, only the "
        "downloaded packages, so every build compiled all dependencies again. A follow-up with a compile cache on the server is "
        "<a href=\"#cache\">below</a>. The CodeBuild builds used a compile cache kept between builds: "
        "after the first build, about 349 of 351 compile steps came from it.",
        f"<b>Go built faster on the servers once anything was cached.</b> Warm builds and small changes took {round(min(go_server))}–{round(max(go_server))} s "
        f"on the servers and {round(min(go_hosted))}–{round(max(go_hosted))} s on CodeBuild. A CodeBuild build always included sending the code, "
        "waiting for and starting a builder, and sending the result back; Go's own work was a few seconds of that.",
        f"<b>Cold Go builds:</b> CodeBuild ({round(m('m8g.medium', 'hosted', 'go', 'cold'))}–{round(m('t3.small', 'hosted', 'go', 'cold'))} s) "
        f"was faster than the 1- and 2-vCPU servers ({round(m('m8g.medium', 'server', 'go', 'cold'))}–{round(m('t3.small', 'server', 'go', 'cold'))} s) "
        f"and slower than the t3.xlarge ({round(m('t3.xlarge', 'server', 'go', 'cold'))} s).",
        f"<b>More memory did not help; more CPUs did.</b> The t3.large (2 vCPU, 8 GB) built about as fast as the t3.small (2 vCPU, 2 GB). "
        f"The m8g.medium, with one Graviton4 vCPU, was faster than both. The t3.xlarge (4 vCPU) took about half as long as the t3.small for Rust.",
        f"<b>The frontend was a small part.</b> <code>npm ci</code> and the Vite build took {min(fe)}–{max(fe)} s of each server build. "
        f"Copying a CodeBuild result to the server took {min(hosted_go_copy)}–{max(hosted_go_copy)} s.",
        "<b>The runs repeated closely.</b> The three runs of a case were usually within a few percent of each other. One exception: a warm Rust "
        "build on the t3.large took 654 s against 582 and 595 s.",
    ]
    return '<ul class="notes">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def cache():
    rs = [r for r in RUNS if r["where"] == "server-cache"]
    if not rs:
        return ""
    head = ["Build", "Server, no cache", "Server, compile cache", "CodeBuild x86_64"]
    rows = []
    for case, cname, _ in CASES:
        off, on, hosted = (runs("t3.small", w, "rust", case) for w in ("server", "server-cache", "hosted"))
        rows.append([f"Rust, {cname.lower()}"] + [f"{round(median(x))}{'*' if len(x) == 1 else ''}" if x else "–" for x in (off, on, hosted)])
    warm_on, warm_off = median(runs("t3.small", "server-cache", "rust", "warm")), median(runs("t3.small", "server", "rust", "warm"))
    crate_on = [r["app_crate_seconds"] for r in rs if r["case"] != "cold"]
    crate_off = [r["app_crate_seconds"] for r in RUNS if r["where"] == "server" and r["server"] == "t3.small" and r["language"] == "rust"]
    kept = sorted({r["rust_compile_cache"] for r in rs if r.get("rust_compile_cache")})
    detail = "".join(
        f"<tr><th scope=row>{c.capitalize()} · run {r['run']}</th><td class=num>{r['commit']}</td><td class=num>{r['started'][11:16]}</td>"
        f"<td class=num>{r['build_seconds']}</td><td class=num>{r['app_crate_seconds']}</td><td class=num>{r['deployment_seconds']}</td></tr>"
        for c, _, _ in CASES for r in runs("t3.small", "server-cache", "rust", c))
    return f"""<section id="cache"><h2>Follow-up: Rust with a compile cache on the server</h2>
<p class="sub">After the first runs, the deployment tool added an optional compile cache for Rust server builds: Cargo's <code>target</code>
folder is kept between deployments, up to a size limit (5 GB by default). Measured on 24 December 2026 on a new t3.small, same
region and same commit, with the cache on; cold runs 2 and 3 used new applications with the cache on.</p>
{table(head, rows, "Rust, t3.small, build step in seconds. Median of 3 runs; * one run. The first two columns come from different t3.small servers on different days.")}
<ul class="notes">
<li><b>Warm builds and small changes took {round(warm_on)} s instead of {round(warm_off)} s</b>, {warm_off / warm_on:.1f}× faster, and still slower
than CodeBuild. Cold builds did not change: there was nothing to reuse yet.</li>
<li><b>What is left is the application's own crate.</b> With the cache, Cargo compiled only that crate; it took {min(crate_on)}–{max(crate_on)} s
({min(crate_off)}–{max(crate_off)} s in the runs without the cache). Its release profile sets <code>lto = "thin"</code> and
<code>codegen-units = 1</code>, so that crate is compiled on one CPU thread and optimised together with its dependencies when it is linked, on
every build. A project with the default release profile would likely gain more from the cache; this was not measured.</li>
<li>After each build the log reported the cache size: {", ".join(k.replace(" kept for the next build", "") for k in kept)}.</li>
<li>One more cold run was stopped by the deployment tool itself ("Deployment worker stopped unexpectedly") during its build step;
it was repeated on another new application. The stopped run is not counted.</li>
</ul>
<details><summary>Every run with the compile cache</summary>{table(["Run", "Commit", "Started (UTC)", "Build step, s", "Application crate, s", "Deployment, s"], [], "") .replace("<tbody></tbody>", "<tbody>" + detail + "</tbody>")}</details>
</section>"""


def charts():
    out = []
    for case, cname, cdesc in CASES:
        cards = []
        for lang, lname in LANGS:
            cards.append(f'<div class="card"><h3>{lname}</h3><p class="d">Build step, median. Shorter is better. Striped bars: AWS CodeBuild. Hover for each run.</p>{bars(lang, case)}</div>')
        note = ' The CodeBuild cold numbers are one run each: its cache could not be emptied, so only the first build was cold.' if case == "cold" else ""
        out.append(f'<section id="{case}"><h2>{cname}</h2><p class="sub">{cdesc}{note}</p><div class="two">{"".join(cards)}</div></section>')
    return "".join(out)


def parts():
    rows = []
    for server, where, label, _ in PLACES:
        for lang, lname in LANGS:
            for case, cname, _ in CASES:
                rs = runs(server, where, lang, case)
                if not rs:
                    continue
                if where == "server":
                    rows.append([f"{label} · {lname} · {cname.lower()}", short(median(rs, "frontend_seconds")),
                                 short(median(rs, "compile_seconds")), "–", short(median(rs)), short(median(rs, "deployment_seconds"))])
                else:
                    rows.append([f"{label} · {lname} · {cname.lower()}", "–", "–", short(median(rs, "builder_seconds")) + " + " +
                                 short(median(rs, "copy_to_server_seconds")), short(median(rs)), short(median(rs, "deployment_seconds"))])
    return table(["Build", "Frontend", "Compile", "CodeBuild + copy", "Build step", "Whole deployment"], rows,
                 "Medians. On the server the frontend and the compile run one after the other. On CodeBuild both run on the builder; "
                 "the log does not separate them.")


def every_run():
    out = []
    for server, where, label, desc in PLACES:
        rows = []
        for lang, lname in LANGS:
            for case, cname, _ in CASES:
                for r in runs(server, where, lang, case):
                    extra = r.get("rust_compile_cache", "")
                    rows.append([f"{lname} · {cname.lower()} · run {r['run']}", r["commit"], r["started"][11:16], r["build_seconds"],
                                 r["deployment_seconds"], extra or "–"])
        out.append(f"<details><summary>{desc}: every run</summary>"
                   + table(["Run", "Commit", "Started (UTC)", "Build step, s", "Deployment, s", "Rust compile cache"], rows) + "</details>")
    return "".join(out)


CSS = """
:root{color-scheme:light;--band:#f4f5f7;--line:#e3e5e9;--track:#eef0f3;--text:#0e0f12;--soft:#5a5f69;--go:#00add8;--rust:#dea584}
*{box-sizing:border-box;min-width:0}html{scroll-behavior:smooth;scroll-padding-top:76px}body{margin:0;background:#fff;color:var(--text);font:15.5px/1.55 ui-sans-serif,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-x:clip}a{color:inherit}code{font-size:.92em}
.top{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid var(--line)}.top div,.in{max-width:1200px;margin:0 auto;padding-inline:max(20px,env(safe-area-inset-left))}
.top div{display:flex;gap:4px;overflow-x:auto;padding-block:10px}.top a{flex:none;padding:7px 14px;border-radius:6px;font-size:14.5px;text-decoration:none;color:var(--soft)}.top a:hover{background:var(--band);color:var(--text)}
header{padding-top:40px}h1{font-size:clamp(25px,2.8vw,32px);line-height:1.2;letter-spacing:-.015em;font-weight:650;margin:0 0 10px}h2{font-size:21px;line-height:1.3;letter-spacing:-.01em;font-weight:650;margin:0 0 6px}h3{font-size:16px;font-weight:650;margin:0}
dl{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 40px;margin:24px 0 0;border-top:1px solid var(--line);font-size:14.5px}dl div{display:grid;grid-template-columns:150px minmax(0,1fr);gap:14px;padding:10px 0;border-bottom:1px solid var(--line)}dt{color:var(--soft)}dd{margin:0}
.lede{color:var(--soft);margin:0;max-width:75ch}.sub{margin:0 0 22px;color:var(--soft);max-width:72ch}section{margin-top:52px}
.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.card{background:#fff;border:1px solid var(--line);border-radius:8px;padding:18px 20px}.d{font-size:14px;color:var(--soft);margin:3px 0 14px}
.b{display:grid;grid-template-columns:150px 1fr 64px;gap:10px;align-items:center;font-size:14px;padding:4px 8px;margin:0 -8px;border-radius:8px;outline-offset:2px}.t{display:block}.t i{display:block;height:14px;min-width:2px;border-radius:0 4px 4px 0}.b:hover{background:var(--track)}.w{background:var(--band);font-weight:600}
.s-go{background:var(--go)}.s-rust{background:var(--rust)}.t i.h{background-image:repeating-linear-gradient(135deg,rgba(255,255,255,.45) 0 3px,transparent 3px 7px)}
.v{text-align:right;font-variant-numeric:tabular-nums}.key{font-size:14.5px;color:var(--soft);margin:0 0 16px}
.notes{margin:0;padding-left:20px;max-width:82ch}.notes li{margin:10px 0}
details{border-top:1px solid var(--line)}summary{cursor:pointer;padding:12px 0;font-weight:500}.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:15px;font-variant-numeric:tabular-nums}caption{text-align:left;color:var(--soft);font-size:14px;padding-bottom:8px}th,td{padding:10px 10px;border-bottom:1px solid var(--line);text-align:left}tbody tr:last-child>*{border-bottom:0}thead th{font-size:13.5px;color:var(--soft);font-weight:500}tbody th{font-weight:600}.num{text-align:right;white-space:nowrap}thead .num{white-space:normal}details table{font-size:14px}
footer{background:var(--band);margin-top:88px;padding-block:34px;font-size:15px;color:var(--soft)}#tip{position:fixed;pointer-events:none;background:var(--text);color:#fff;border-radius:10px;padding:9px 13px;font-size:13px;white-space:pre-line;opacity:0;max-width:280px;z-index:9}:focus-visible{outline:2px solid var(--go)}
@media (max-width:900px){dl{grid-template-columns:minmax(0,1fr)}}
@media (max-width:760px){.two{grid-template-columns:minmax(0,1fr)}.card{padding:18px 16px}.b{grid-template-columns:128px 1fr 56px}dl div{grid-template-columns:104px minmax(0,1fr)}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
"""
JS = """const t=document.getElementById('tip');const at=(x,y)=>{t.style.left=Math.max(8,Math.min(x+14,innerWidth-t.offsetWidth-8))+'px';t.style.top=Math.max(8,Math.min(y+14,innerHeight-t.offsetHeight-8))+'px'};
document.querySelectorAll('[data-tip]').forEach(e=>{const on=(x,y)=>{t.textContent=e.dataset.tip;t.style.opacity=1;at(x,y)};e.onmousemove=m=>on(m.clientX,m.clientY);e.onfocus=()=>{const r=e.getBoundingClientRect();on(r.left+150,r.top)};e.onmouseleave=e.onblur=()=>t.style.opacity=0})"""


def main():
    facts = [
        ("Applications", "Laravel for Go and Laravel for Rust, each with a React frontend built by Vite"),
        ("Build on the server", "t3.small, m8g.medium, t3.large, t3.xlarge; Ubuntu 24.04"),
        ("Build on CodeBuild", "AWS CodeBuild, for the server's architecture: x86_64 for the t3 servers, arm64 for the m8g.medium"),
        ("Cases", "Cold, warm, small change; 3 runs each"),
        ("Runs", f"{len(RUNS)}, all succeeded"),
        ("Where and when", "AWS us-east-1, 23 December 2026; the compile-cache follow-up on 24 December"),
    ]
    nav = "".join(f'<a href="#{h}">{n}</a>' for h, n in [("summary", "Summary"), ("cold", "Cold"), ("warm", "Warm"), ("change", "Small change"),
                                                        ("cache", "Rust compile cache"), ("parts", "What a build includes"), ("method", "How it was measured"), ("runs", "Every run")])
    body = f"""<main class="in"><header><h1>Build times: Laravel for Go and Laravel for Rust, on the server and on AWS CodeBuild</h1>
<p class="lede">How long one deployment's build step took when the application was compiled on the server it runs on, and when it was
compiled on AWS CodeBuild and the result copied to the server. Same applications, same commits, one deployment at a time per server.</p>
<dl>{"".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in facts)}</dl></header>
<section id="summary"><h2>Summary</h2><p class="sub">The build step: the frontend (<code>npm ci</code>, <code>npm run build</code>) and the compile
(<code>go build</code> or <code>cargo build --release</code>). For CodeBuild it also includes sending the code, waiting for a builder, and copying
the result to the server. Shorter is better.</p>{summary()}</section>
<section><h2>Findings</h2>{findings()}</section>
{charts()}
{cache()}
<section id="parts"><h2>What a build includes</h2><p class="sub">The build step split into its parts, and the whole deployment
(fetching the code, the build, putting the release in place, restarting and the health check).</p>{parts()}</section>
<section id="method"><h2>How it was measured</h2><ul class="notes">
<li>Each case is a real deployment. Its build step and the whole deployment are timed by the deployment tool's own start and end times for each
step, to the second.</li>
<li><b>Cold</b> on a server is the first deployment of a new application: nothing is cached. Runs 2 and 3 used new applications too.
On CodeBuild the cache is kept per project and cannot be emptied by its users, so only the first build per architecture was cold.</li>
<li><b>Warm</b> is the same commit deployed again. <b>Small change</b> is a new commit that adds one comment line to one source file of each
application (<code>go/bench/bench.go</code>, <code>rust/src/bench.rs</code>). Rounds on different servers ran at the same time and pushed their own
commits, so a small-change build could include another round's comment line as well; all of them change the same two files.</li>
<li>What is kept between builds, as the logs show: on the server, Go's module and build cache and the downloaded npm and Cargo packages;
not Rust's compiled output. On CodeBuild, npm packages, Go's module and build cache, and a Rust compile cache.</li>
<li>One deployment ran at a time on each server. The four servers ran their rounds partly at the same time; CodeBuild runs each build on its own builder.</li>
<li>The t3 servers ran in AWS's default "unlimited" mode, so they were not slowed when their CPU credits ran out.</li>
<li>Toolchains: Go 1.27.3, Rust 1.99.0, Node.js 24, installed on each server before its first build (not counted in the build step).</li>
</ul></section>
<section><h2>Limitations</h2><ul class="notes">
<li>Two small applications. A larger application would take longer to compile everywhere, and the share of fixed CodeBuild overhead would be smaller.</li>
<li>The CodeBuild compute size is chosen by the deployment tool and is not shown in the logs. Its default is CodeBuild's medium size; a larger size would likely be faster.</li>
<li>CodeBuild cold builds are a single run each.</li>
<li>One region, one day. Burstable t3 servers share their hosts, which can vary.</li>
</ul></section>
<section id="runs"><h2>Every run</h2><p class="sub">Every deployment, with its commit and start time. The same numbers, with each step, are in
<a href="results.json">results.json</a>.</p>{every_run()}</section>
"""
    page = (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<title>Build times: Laravel for Go and Rust, server vs AWS CodeBuild</title>'
            f'<meta name="description" content="Build times of Laravel for Go and Laravel for Rust on four AWS servers and on AWS CodeBuild: cold, warm and small change.">'
            f'<style>{CSS}</style></head>\n<body><nav class="top"><div>{nav}</div></nav>{body}</main>\n'
            f'<footer><div class="in">Code and raw numbers: <a href="{REPO}">{REPO.removeprefix("https://")}</a>. '
            f'The applications come from <a href="https://github.com/irfanm96/laravel-php-go-rust-bench-v2">laravel-php-go-rust-bench-v2</a>, '
            f'which measured how fast they answer requests.</div></footer>\n<div id="tip" role="status"></div><script>{JS}</script></body></html>\n')
    open(os.path.join(HERE, "index.html"), "w").write(page)
    print("docs/index.html written")


if __name__ == "__main__":
    main()
