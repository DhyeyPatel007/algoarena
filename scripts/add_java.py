"""Inject the Java Coding / Predict Output tabs into index.html.

Paths are resolved relative to this repo (scripts/..), so the script works
from any checkout location and any working directory.

Usage:
    python3 scripts/add_java.py           # rewrite index.html in place
    python3 scripts/add_java.py --check   # dry run: report entry counts and
                                          # whether index.html would change,
                                          # write nothing; exit 1 if it would
"""
import argparse, json, re, pathlib, sys

BASE = pathlib.Path(__file__).resolve().parent.parent

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true",
                    help="dry run: report counts and whether index.html "
                         "would change, without writing (exit 1 if it would)")
args = parser.parse_args()

index_path = BASE / "index.html"
original = index_path.read_text()
html = original
# Fail loudly instead of silently writing a page with no Java tabs if the
# anchors this script depends on are renamed in index.html.
for anchor in ("</body>", "function showMCQ(){", "function showCoding(){",
               "function showSol(){"):
    if anchor not in html:
        sys.exit(f"add_java: anchor {anchor!r} not found in index.html; "
                 "update the injection script, nothing written")
if "tabJava" not in html and "Solutions — 128</b></nav>" not in html:
    sys.exit("add_java: nav anchor 'Solutions — 128</b></nav>' not found in "
             "index.html; update the injection script, nothing written")
# A lone START/END marker (e.g. an edit deleted one) would survive the
# removal below and a fresh copy would be injected next to it, duplicating
# the Java tabs and element ids. Refuse instead of corrupting the page.
for start, end in (("<!--JAVA-START-->", "<!--JAVA-END-->"),
                   ("/*JAVA-START*/", "/*JAVA-END*/")):
    if html.count(start) != html.count(end):
        sys.exit(f"add_java: mismatched injection markers {start!r} "
                 f"({html.count(start)}) vs {end!r} ({html.count(end)}) "
                 "in index.html; fix the markers, nothing written")
coding = json.loads((BASE / "data" / "java-coding.json").read_text())
output = json.loads((BASE / "data" / "java-output.json").read_text())
print(len(coding), len(output))
# remove previous java injection if re-run (consume the surrounding
# newlines too, otherwise each re-run adds another blank line)
html=re.sub(r'\n?<!--JAVA-START-->.*?<!--JAVA-END-->\n?','',html,flags=re.S)
html=re.sub(r'/\*JAVA-START\*/.*?/\*JAVA-END\*/','',html,flags=re.S)
# tabs
if 'tabJava' not in html:
    html=html.replace('Solutions — 128</b></nav>',
      'Solutions — 128</b> &nbsp; <b id="tabJava" onclick="showJava()" style="cursor:pointer;color:#738f93">Java Coding — '+str(len(coding))+'</b> &nbsp; <b id="tabOut" onclick="showOut()" style="cursor:pointer;color:#738f93">Predict Output — '+str(len(output))+'</b></nav>')
else:
    html=re.sub(r'Java Coding — \d+','Java Coding — '+str(len(coding)),html)
    html=re.sub(r'Predict Output — \d+','Predict Output — '+str(len(output)),html)
# update show functions to hide java wraps
html=html.replace("function showMCQ(){document.getElementById('solwrap').style.display='none';",
 "function showMCQ(){hideJava();document.getElementById('solwrap').style.display='none';")
html=html.replace("function showCoding(){document.getElementById('solwrap').style.display='none';",
 "function showCoding(){hideJava();document.getElementById('solwrap').style.display='none';")
html=html.replace("function showSol(){document.getElementById('wrap').style.display='none';",
 "function showSol(){hideJava();document.getElementById('wrap').style.display='none';")
# UI before </body> (question data itself is fetched at runtime, not embedded)
inject=f'''<!--JAVA-START-->
<div id="javawrap" style="display:none;overflow:auto;padding:24px;max-width:980px;margin:0 auto;width:100%">
<h1 style="color:#0e141e;margin:0 0 6px">Java Coding — Pen-Paper Level</h1>
<p style="color:#57606a">Module 1–2 famous questions, HackerRank style but exam level. Read question, think logic, then open solution. Logic has step-by-step / loop math trace.</p>
<div id="solbar"><select id="javatopic" onchange="renderJava()"><option value="">All Topics ({len(coding)})</option></select><input id="javasearch" placeholder="Search question…" oninput="renderJava()"></div>
<div id="javalist"></div></div>
<div id="outwrap" style="display:none;overflow:auto;padding:24px;max-width:980px;margin:0 auto;width:100%">
<h1 style="color:#0e141e;margin:0 0 6px">Predict Output — Java</h1>
<p style="color:#57606a">Snippet dekho, output khud predict karo, phir open karke step-by-step trace check karo. Module 1–2 traps.</p>
<div id="solbar"><select id="outtopic" onchange="renderOut()"><option value="">All Topics ({len(output)})</option></select><input id="outsearch" placeholder="Search question…" oninput="renderOut()"></div>
<div id="outlist"></div></div>
<script>
let JAVA=null,JAVA_P=null;function loadJava(){{if(JAVA)return Promise.resolve(JAVA);JAVA_P??=(async()=>{{const r=await fetch('https://algoarena-solutions-dhyey-patels-projects-80ed463b.vercel.app/java.b64');if(!r.ok)throw new Error('HTTP '+r.status);const b64=(await r.text()).trim();const bin=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));const ds=new DecompressionStream('gzip');const txt=await new Response(new Blob([bin]).stream().pipeThrough(ds)).text();JAVA=JSON.parse(txt);return JAVA;}})().catch(e=>{{JAVA_P=null;throw e;}});return JAVA_P;}}
function hideJava(){{['javawrap','outwrap'].forEach(id=>{{let e=document.getElementById(id);if(e)e.style.display='none';}});}}
function javaTopics(sel,arr){{let e=document.getElementById(sel);if(e.options.length>1)return;let t=[...new Set(arr.map(x=>x.topic))];e.innerHTML='<option value="">All Topics ('+arr.length+')</option>'+t.map(x=>'<option>'+esc(x)+'</option>').join('');}}
function showJava(){{document.getElementById('wrap').style.display='none';document.getElementById('mcqwrap').style.display='none';document.getElementById('solwrap').style.display='none';document.getElementById('outwrap').style.display='none';document.getElementById('javawrap').style.display='block';loadJava().then(()=>{{javaTopics('javatopic',JAVA.coding);renderJava();}}).catch(()=>{{document.getElementById('javalist').innerHTML='<p>Could not load Java questions. Check your connection and open this tab again to retry.</p>';}});}}
function showOut(){{document.getElementById('wrap').style.display='none';document.getElementById('mcqwrap').style.display='none';document.getElementById('solwrap').style.display='none';document.getElementById('javawrap').style.display='none';document.getElementById('outwrap').style.display='block';loadJava().then(()=>{{javaTopics('outtopic',JAVA.output);renderOut();}}).catch(()=>{{document.getElementById('outlist').innerHTML='<p>Could not load Java questions. Check your connection and open this tab again to retry.</p>';}});}}
function renderJava(){{if(!JAVA)return;let tp=document.getElementById('javatopic').value;let q=document.getElementById('javasearch').value.toLowerCase();let h='',last='';JAVA.coding.forEach((s,i)=>{{if(tp&&s.topic!==tp)return;if(q&&!(s.title.toLowerCase().includes(q)||s.topic.toLowerCase().includes(q)))return;if(s.topic!==last){{h+='<h2 class="soltopic-h">'+esc(s.topic)+'</h2>';last=s.topic;}}h+='<details class="solcard"><summary><span>'+(i+1)+'. '+esc(s.title)+'</span><span class="diff">'+esc(s.diff||'Easy')+'</span></summary><div class="sollogic" style="white-space:pre-wrap">'+esc(s.stmt)+'</div><pre class="solcode">'+esc(s.code)+'</pre><div class="sollogic" style="white-space:pre-wrap"><b>Logic — step by step:</b>\\n'+esc(s.logic)+'</div>'+(s.sampleIn?'<div class="solsample"><b>Sample Input</b><pre>'+esc(s.sampleIn)+'</pre></div>':'')+'<div class="solsample"><b>Sample Output</b><pre>'+esc(s.sampleOut)+'</pre></div></details>';}});document.getElementById('javalist').innerHTML=h||'<p>No question matches.</p>';}}
function renderOut(){{if(!JAVA)return;let tp=document.getElementById('outtopic').value;let q=document.getElementById('outsearch').value.toLowerCase();let h='',last='';JAVA.output.forEach((s,i)=>{{if(tp&&s.topic!==tp)return;if(q&&!(s.title.toLowerCase().includes(q)||s.topic.toLowerCase().includes(q)))return;if(s.topic!==last){{h+='<h2 class="soltopic-h">'+esc(s.topic)+'</h2>';last=s.topic;}}h+='<details class="solcard"><summary><span>'+(i+1)+'. '+esc(s.title)+' — predict output</span><span class="diff">'+esc(s.diff||'Easy')+'</span></summary><pre class="solcode">'+esc(s.code)+'</pre><div class="solsample"><b>Output</b><pre>'+esc(s.output)+'</pre></div><div class="sollogic" style="white-space:pre-wrap"><b>Trace — step by step:</b>\\n'+esc(s.logic)+'</div></details>';}});document.getElementById('outlist').innerHTML=h||'<p>No question matches.</p>';}}
</script>
<!--JAVA-END-->
'''
html=html.replace('</body>',inject+'</body>')

if args.check:
    print(f"java-coding: {len(coding)} entries")
    print(f"java-output: {len(output)} entries")
    if html == original:
        print("index.html: up to date (injection would not change it)")
        sys.exit(0)
    print("index.html: STALE (injection would change it; run without --check)")
    sys.exit(1)

index_path.write_text(html)
print("size",len(html))
