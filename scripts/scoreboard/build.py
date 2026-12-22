"""Build the scoreboard page from mannerly JSON reports: build.py REPORT_DIR OUT.html"""
import glob, html, json, os, re, sys

reports = sorted((json.load(open(f)) for f in glob.glob(os.path.join(sys.argv[1], "*.json"))),
                 key=lambda d: (-d["score"], d["command"]))
versions = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "versions.json")))
e = html.escape
CATS = ["help", "errors", "output", "robustness"]
APPLE = {"awk", "cat", "find", "grep", "ls", "sed", "sort", "tar", "xargs"}

def text(s):  # `code` in a plain string becomes <code>; local paths are dropped
    s = re.sub(r"(file://)?/(private|Users|var/folders)/[^\s`']*", "…", str(s))
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", e(s))

def failing(check):
    return sum(any(c["id"] == check and c["status"] == "fail" for c in d["checks"]) for d in reports)

rows = []
for rank, d in enumerate(reports, 1):
    name = d["command"]
    bad = [c for c in d["checks"] if c["status"] not in ("pass", "skip", "skipped")]
    fails = [c for c in bad if c["status"] == "fail"]
    notes = []
    if name in APPLE:
        notes.append("This is the BSD version that ships with macOS. It has no <code>--help</code> or <code>--version</code> by design; the GNU version does.")
    if d["no_bare"]:
        notes.append("Not run without arguments, because that could deploy, install or start a session.")
    items = "".join(f'<li class="{"f" if c["status"] == "fail" else "w"}"><b>{e(c["title"])}</b> '
                    f'<span>{"Failed" if c["status"] == "fail" else "Warning"}: {text(c["detail"])}</span></li>' for c in bad)
    cats = "".join(f'<td data-v="{-1 if d["categories"][k] is None else d["categories"][k]}">'
                   f'{"–" if d["categories"][k] is None else d["categories"][k]}</td>' for k in CATS)
    rows.append(f'''<tr data-name="{e(name.lower())}"><td data-v="{d["score"]}"><strong>{d["score"]}</strong></td>
<th scope="row" data-v="{e(name.lower())}"><details><summary><code>{e(name)}</code> <small>{e(versions.get(name, ""))}</small></summary>
{"".join(f"<p>{n}</p>" for n in notes)}{f"<ul>{items}</ul>" if items else "<p>Passed every check.</p>"}
<p>Reproduce: <code>mannerly {"--no-bare " if d["no_bare"] else ""}{e(name)}</code></p></details></th>
{cats}<td data-v="{len(fails)}">{len(fails)}</td></tr>''')

n = len(reports)
page = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{n} command-line tools, scored on their manners</title>
<meta name="description" content="How {n} well-known CLIs behave for people, scripts and coding agents, scored from 0 to 100 by mannerly.">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fbfcfb,#111614);--ink:light-dark(#17201c,#e6ece8);--mute:light-dark(#56635c,#9aa8a0);
--line:light-dark(#d9e0dc,#2a332e);--hot:light-dark(#a3341f,#f0937f);--go:light-dark(#17663f,#6fcf9d)}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}}
main{{max-width:1040px;margin:auto;padding:56px 20px 80px}}
h1{{font-size:clamp(1.9rem,5vw,3rem);line-height:1.1;letter-spacing:-.02em;margin:0 0 16px;max-width:18ch;text-wrap:balance}}
p{{max-width:65ch}}a{{color:var(--go)}}code{{font:.92em ui-monospace,Menlo,monospace;overflow-wrap:anywhere}}
.facts{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:20px 32px;margin:32px 0;padding:0;list-style:none}}
.facts li{{border-top:2px solid var(--ink);padding-top:10px}}.facts b{{display:block;font-size:2rem;line-height:1.2;font-variant-numeric:tabular-nums}}
label{{display:block;font-weight:600;margin-bottom:6px}}
input{{font:inherit;width:min(100%,320px);padding:10px 12px;border:1px solid var(--mute);border-radius:6px;background:transparent;color:inherit}}
.wrap{{overflow-x:auto;margin-top:16px}}table{{border-collapse:collapse;width:100%;min-width:640px;font-variant-numeric:tabular-nums}}
td,th{{padding:8px 10px;border-bottom:1px solid var(--line);text-align:right;vertical-align:top;font-weight:400}}
tbody th,thead th:nth-child(2){{text-align:left;width:46%}}
thead button{{font:inherit;font-weight:600;color:inherit;background:none;border:0;padding:6px 0;cursor:pointer}}
th[aria-sort=ascending] button::after{{content:" ↑"}}th[aria-sort=descending] button::after{{content:" ↓"}}
summary{{cursor:pointer}}small{{color:var(--mute)}}details ul{{padding-left:18px;margin:10px 0}}details li{{margin:6px 0}}
.f span{{color:var(--hot)}}.w span{{color:var(--mute)}}
:focus-visible{{outline:2px solid var(--go);outline-offset:3px}}
</style></head><body><main>
<h1>{n} command-line tools, scored on their manners</h1>
<p><a href="https://github.com/Baimmmss/mannerly">mannerly</a> runs a command about 20 times: in a pipe, in a real terminal, and with its output cut off. It checks what scripts, CI and coding agents depend on, then gives a score from 0 to 100. Open any tool to see what happened.</p>
<ul class="facts">
<li><b>{failing("errors.exit-code")}</b>accept a flag that doesn't exist without an error</li>
<li><b>{failing("output.no-color")}</b>still print color when <code>NO_COLOR</code> is set</li>
<li><b>{failing("help.examples")}</b>show no example in <code>--help</code></li>
<li><b>{sum(d["failed"] == 0 for d in reports)}</b>fail nothing at all</li></ul>
<label for="q">Find a tool</label><input id="q" type="search" autocomplete="off">
<p id="count" role="status"></p>
<div class="wrap" tabindex="0" role="region" aria-label="Scores"><table><thead><tr>
{"".join(f'<th scope="col"{s}><button type="button">{h}</button></th>' for h, s in [("Score", ' aria-sort="descending"'), ("Tool", ""), ("Help", ""), ("Errors", ""), ("Output", ""), ("Robustness", ""), ("Failed", "")])}
</tr></thead><tbody>
{chr(10).join(rows)}
</tbody></table></div>
<h2>How this was measured</h2>
<p>Run on 22 December 2026 on an Intel Mac, one tool at a time, each in an empty home folder with no logins. Scores come from an unreleased build of mannerly that fixes three bugs this survey found in mannerly itself. Startup time depends on the machine, so a tool near the limit can move a few points between runs.</p>
<p>Left out: <code>gemini</code>, whose score changed too much between runs, and GitHub's <code>copilot</code>, which doesn't start on this Mac.</p>
<p>A score is about command-line behavior, not whether a tool is good. Think one is wrong? <a href="https://github.com/Baimmmss/mannerly/issues/new?template=false-positive.yml">Report it</a> and it will be rechecked.</p>
</main><script>
const body=document.querySelector("tbody"),rows=[...body.rows],heads=[...document.querySelectorAll("thead th")],q=document.getElementById("q"),count=document.getElementById("count");
heads.forEach((h,i)=>h.firstElementChild.onclick=()=>{{
  const asc=h.ariaSort?h.ariaSort==="descending":i===1;
  heads.forEach(x=>x.removeAttribute("aria-sort"));h.setAttribute("aria-sort",asc?"ascending":"descending");
  const v=r=>r.cells[i].dataset.v;
  rows.sort((a,b)=>(i===1?v(a).localeCompare(v(b)):v(a)-v(b))*(asc?1:-1));body.append(...rows);
}});
const filter=()=>{{let n=0;for(const r of rows){{r.hidden=!r.dataset.name.includes(q.value.trim().toLowerCase());n+=!r.hidden}}count.textContent=n?`Showing ${{n}} of ${{rows.length}} tools`:"No tool matches. Try a shorter name."}};
q.oninput=filter;filter();
</script></body></html>'''
open(sys.argv[2], "w").write(page)
print(f"{n} tools -> {sys.argv[2]}")
