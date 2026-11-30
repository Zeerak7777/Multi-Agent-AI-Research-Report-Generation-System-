"""
Research Desk: a Streamlit front end for the multi-agent research pipeline.

Nothing about the agents, tools, prompts or chains is changed. This file calls the
same objects from agent.py, in the same order as pipeline.py, and only adds the UI.

Run with:  streamlit run app.py
"""

import html
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import streamlit as st

# Make sure the project folder is importable no matter where streamlit is launched from.
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

# Pick the import based on where agent.py actually lives, so a real error inside
# agent.py / tools.py (for example a missing package) is shown instead of being hidden.
if (ROOT / "agent.py").exists():
    from agent import build_reader_agent, build_search_agent, writer_chain, critic_chain
else:
    from agents.agent import build_reader_agent, build_search_agent, writer_chain, critic_chain

st.set_page_config(page_title="Research Desk", page_icon="🧭", layout="wide")

# ----------------------------------------------------------------------------------
# Design tokens + CSS
# ----------------------------------------------------------------------------------

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700&family=Instrument+Sans:wght@400;500;600&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap');

:root{
  --page:#F3F5F9; --surface:#FFFFFF; --ink:#12182B; --muted:#5B6478; --line:#D9DEE8;
  --cobalt:#2D4BFF; --cobalt-soft:#E8ECFF; --amber:#F5A524; --danger:#D64545;
  --display:'Bricolage Grotesque',system-ui,sans-serif;
  --body:'Instrument Sans',system-ui,sans-serif;
  --serif:'Source Serif 4',Georgia,serif;
}

html, body, [data-testid="stApp"]{ background:var(--page); color:var(--ink); font-family:var(--body); }
#MainMenu, footer, [data-testid="stHeader"], [data-testid="stToolbar"]{ display:none !important; }
.block-container{ max-width:1180px; padding:2.2rem 2rem 4rem; }

/* ---- brand + hero ---- */
.brand{ display:flex; align-items:center; gap:10px; font-family:var(--display); font-weight:700; font-size:1.05rem; letter-spacing:-.01em; }
.brand svg{ display:block; }
.hero{ margin:3.2rem 0 1.6rem; max-width:760px; }
.hero h1{ font-family:var(--display); font-weight:700; font-size:clamp(2.4rem,5.2vw,3.9rem); line-height:1.02; letter-spacing:-.035em; margin:0 0 .9rem; padding:0; color:var(--ink); }
.hero p{ font-size:1.12rem; line-height:1.55; color:var(--muted); margin:0; max-width:56ch; }

/* ---- input form ---- */
[data-testid="stForm"]{ border:none !important; padding:0 !important; background:transparent !important; }
[data-testid="stTextInput"] [data-baseweb="input"]{ background:var(--ink) !important; border:1.5px solid var(--ink) !important; border-radius:14px; min-height:54px; transition:border-color .15s, box-shadow .15s; }
[data-testid="stTextInput"] [data-baseweb="input"]:focus-within{ border-color:var(--cobalt) !important; box-shadow:0 0 0 4px var(--cobalt-soft) !important; }
[data-testid="stTextInput"] [data-baseweb="base-input"]{ background:transparent !important; }
[data-testid="stTextInput"] input{ font-family:var(--body); font-size:1.05rem; color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important; caret-color:#FFFFFF; background:transparent !important; padding:0 1rem; }
[data-testid="stTextInput"] input::placeholder{ color:#9AA4BD !important; -webkit-text-fill-color:#9AA4BD !important; opacity:1; }
[data-testid="stTextInput"] input:-webkit-autofill{ -webkit-text-fill-color:#FFFFFF !important; box-shadow:0 0 0 1000px var(--ink) inset !important; }
[data-testid="InputInstructions"]{ color:#9AA4BD !important; }

button[data-testid="stBaseButton-primary"], button[data-testid="stBaseButton-primaryFormSubmit"]{
  background:var(--cobalt); color:#fff; border:none; border-radius:14px; min-height:54px;
  font-family:var(--body); font-weight:600; font-size:1rem; transition:background .15s, transform .1s;
}
button[data-testid="stBaseButton-primary"]:hover, button[data-testid="stBaseButton-primaryFormSubmit"]:hover{ background:#1F39D6; color:#fff; }
button[data-testid="stBaseButton-primary"]:active, button[data-testid="stBaseButton-primaryFormSubmit"]:active{ transform:translateY(1px); }

/* example topic chips */
.st-key-chips button{ background:var(--surface); border:1px solid var(--line); border-radius:999px; min-height:0; padding:.35rem .9rem; font-family:var(--body); font-size:.88rem; font-weight:500; color:var(--muted); }
.st-key-chips button:hover{ border-color:var(--cobalt); color:var(--cobalt); background:var(--cobalt-soft); }
.st-key-chips button p{ font-size:.88rem; }

/* ---- pipeline tracker (the one memorable element) ---- */
.tracker{ display:grid; grid-template-columns:repeat(4,1fr); background:var(--surface); border:1px solid var(--line); border-radius:18px; padding:24px 6px 22px; margin:1.4rem 0 .6rem; }
.stage{ position:relative; padding:0 20px; }
.stage:not(:last-child)::after{ content:""; position:absolute; top:17px; left:64px; right:-12px; height:2px; background:var(--line); border-radius:2px; }
.stage.done:not(:last-child)::after{ background:var(--cobalt); }
.node{ width:36px; height:36px; border-radius:50%; display:grid; place-items:center; font-family:var(--display); font-weight:700; font-size:.95rem; border:2px solid var(--line); color:var(--muted); background:var(--surface); position:relative; z-index:1; }
.stage.running .node{ border-color:var(--cobalt); color:var(--cobalt); }
.stage.done .node{ background:var(--cobalt); border-color:var(--cobalt); color:#fff; }
.stage.error .node{ background:var(--danger); border-color:var(--danger); color:#fff; }
.dot{ width:10px; height:10px; border-radius:50%; background:var(--cobalt); animation:pulse 1.1s ease-in-out infinite; }
@keyframes pulse{ 0%,100%{ transform:scale(.7); opacity:.55; } 50%{ transform:scale(1.15); opacity:1; } }
.name{ font-family:var(--display); font-weight:700; font-size:1.08rem; margin-top:12px; letter-spacing:-.01em; }
.note{ font-size:.86rem; color:var(--muted); margin-top:2px; }
.stage.running .note{ color:var(--cobalt); font-weight:500; }
.stage.error .note{ color:var(--danger); font-weight:500; }

/* ---- results ---- */
.result-head{ margin:2.4rem 0 1.1rem; }
.result-head h2{ font-family:var(--display); font-weight:700; font-size:clamp(1.6rem,3vw,2.2rem); letter-spacing:-.025em; line-height:1.1; margin:0 0 .45rem; padding:0; }
.result-head p{ color:var(--muted); margin:0; font-size:1rem; }

button[data-baseweb="tab"]{ font-family:var(--body); font-weight:500; font-size:.98rem; color:var(--muted); padding-left:.2rem; padding-right:.2rem; margin-right:1.2rem; }
button[data-baseweb="tab"][aria-selected="true"]{ color:var(--ink); font-weight:600; }
[data-baseweb="tab-highlight"]{ background:var(--cobalt) !important; height:3px !important; border-radius:3px; }
[data-baseweb="tab-border"]{ background:var(--line) !important; }

/* paper surface for long-form text */
[class*="st-key-paper"]{ background:var(--surface); border:1px solid var(--line); border-radius:18px; padding:2.2rem 2.6rem !important; margin-top:.9rem; }
[class*="st-key-paper"] p, [class*="st-key-paper"] li{ font-family:var(--serif); font-size:1.06rem; line-height:1.78; color:#1E2538; max-width:72ch; }
[class*="st-key-paper"] li{ margin-bottom:.35rem; }
[class*="st-key-paper"] h1, [class*="st-key-paper"] h2, [class*="st-key-paper"] h3, [class*="st-key-paper"] h4{
  font-family:var(--display); letter-spacing:-.02em; color:var(--ink); line-height:1.15; }
[class*="st-key-paper"] h1{ font-size:1.9rem; }
[class*="st-key-paper"] h2{ font-size:1.45rem; margin-top:1.8rem; }
[class*="st-key-paper"] h3{ font-size:1.18rem; margin-top:1.4rem; }
[class*="st-key-paper"] a{ color:var(--cobalt); text-decoration-thickness:1px; text-underline-offset:3px; }
[class*="st-key-paper"] table{ font-family:var(--body); font-size:.95rem; }
[class*="st-key-paper"] code{ font-size:.9em; background:var(--page); border-radius:6px; padding:.1em .35em; }

/* side cards */
.card{ background:var(--surface); border:1px solid var(--line); border-radius:18px; padding:1.4rem 1.5rem; margin-bottom:1rem; }
.card h3{ font-family:var(--display); font-weight:700; font-size:1.08rem; letter-spacing:-.01em; margin:0 0 .9rem; padding:0; }
.card h4{ font-family:var(--body); font-weight:600; font-size:.92rem; margin:1.1rem 0 .4rem; padding:0; color:var(--ink); }
.card ul{ margin:0; padding-left:1.1rem; }
.card li{ font-size:.93rem; line-height:1.5; color:#2B3349; margin-bottom:.3rem; }
.critic-top{ display:flex; gap:16px; align-items:center; }
.ring{ --p:0; flex:none; width:84px; height:84px; border-radius:50%; position:relative; display:flex; align-items:center; justify-content:center;
  background:conic-gradient(var(--amber) calc(var(--p) * 1%), var(--line) 0); }
.ring::before{ content:""; position:absolute; inset:8px; border-radius:50%; background:var(--surface); }
.ring span{ position:relative; font-family:var(--display); font-weight:700; font-size:1.7rem; letter-spacing:-.03em; }
.ring small{ position:relative; font-size:.8rem; color:var(--muted); margin:.5rem 0 0 1px; }
.verdict{ font-size:.95rem; line-height:1.45; color:#2B3349; margin:0; }

.src{ display:block; padding:.6rem 0; border-top:1px solid var(--line); text-decoration:none !important; }
.src:first-of-type{ border-top:none; padding-top:0; }
.src b{ display:block; color:var(--ink); font-size:.93rem; font-weight:600; }
.src span{ display:block; color:var(--muted); font-size:.8rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.src:hover b{ color:var(--cobalt); }
.src:focus-visible, button:focus-visible, a:focus-visible{ outline:2px solid var(--cobalt); outline-offset:2px; }

[data-testid="stDownloadButton"] button{ background:var(--surface); border:1.5px solid var(--line); border-radius:12px; min-height:46px; font-weight:600; color:var(--ink); }
[data-testid="stDownloadButton"] button:hover{ border-color:var(--cobalt); color:var(--cobalt); background:var(--cobalt-soft); }

@media (max-width:760px){
  .block-container{ padding:1.4rem 1rem 3rem; }
  .tracker{ grid-template-columns:1fr 1fr; row-gap:22px; }
  .stage:not(:last-child)::after{ display:none; }
  [class*="st-key-paper"]{ padding:1.4rem 1.2rem !important; }
}
@media (prefers-reduced-motion:reduce){ .dot{ animation:none; } *{ transition:none !important; } }
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)

# ----------------------------------------------------------------------------------
# Helpers (display only)
# ----------------------------------------------------------------------------------

STEPS = [
    ("Search", "Finds recent sources"),
    ("Read", "Scrapes the best page"),
    ("Write", "Drafts the report"),
    ("Review", "Scores the draft"),
]

EXAMPLES = [
    "Progress in solid-state batteries",
    "How GLP-1 drugs are changing the food industry",
    "The state of open-source language models",
]

BRAND_MARK = (
    '<svg width="26" height="26" viewBox="0 0 26 26" fill="none" aria-hidden="true">'
    '<path d="M5 8h6m4 0h6M5 18h6m4 0h6" stroke="#2D4BFF" stroke-width="2" stroke-linecap="round"/>'
    '<circle cx="5" cy="8" r="3" fill="#2D4BFF"/><circle cx="21" cy="8" r="3" fill="#2D4BFF"/>'
    '<circle cx="5" cy="18" r="3" fill="#12182B"/><circle cx="21" cy="18" r="3" fill="#12182B"/></svg>'
)


def esc(text) -> str:
    return html.escape(str(text), quote=True)


def tracker_html(states, times) -> str:
    parts = ['<div class="tracker">']
    for i, (name, sub) in enumerate(STEPS):
        s = states[i]
        if s == "done":
            glyph = "✓"
        elif s == "error":
            glyph = "!"
        elif s == "running":
            glyph = '<i class="dot"></i>'
        else:
            glyph = str(i + 1)
        if s == "done" and times[i] is not None:
            note = f"Done in {times[i]:.1f} s"
        elif s == "running":
            note = "Working"
        elif s == "error":
            note = "Failed"
        else:
            note = sub
        parts.append(
            f'<div class="stage {s}"><div class="node">{glyph}</div>'
            f'<div class="name">{name}</div><div class="note">{esc(note)}</div></div>'
        )
    parts.append("</div>")
    return "".join(parts)


def parse_critic(text: str):
    """Pull the score, bullet lists and verdict out of the critic's fixed format."""
    score_m = re.search(r"Score:\s*\**\s*(\d+(?:\.\d+)?)\s*/\s*10", text, re.I)
    if not score_m:
        return None

    def section(name, stop):
        m = re.search(rf"{name}:?\**\s*\n?(.*?)(?=\n\s*\**(?:{stop}):|\Z)", text, re.S | re.I)
        return m.group(1) if m else ""

    def bullets(block):
        items = []
        for line in block.splitlines():
            line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip().strip("*").strip()
            if line:
                items.append(line)
        return items

    verdict_m = re.search(r"One line verdict:?\**\s*(.+)", text, re.S | re.I)
    return {
        "score": float(score_m.group(1)),
        "strengths": bullets(section("Strengths", "Areas to Improve|One line verdict")),
        "improve": bullets(section("Areas to Improve", "One line verdict")),
        "verdict": verdict_m.group(1).strip().strip("*").strip() if verdict_m else "",
    }


def extract_sources(text: str):
    seen, out = set(), []
    for url in re.findall(r"https?://[^\s<>\"')\]]+", text):
        url = url.rstrip(".,;:*")
        if url not in seen:
            seen.add(url)
            out.append(url)
    return out


def critic_card(crit) -> str:
    score = crit["score"]
    score_txt = f"{score:g}"
    pct = max(0, min(100, score * 10))
    html_parts = [
        '<div class="card"><h3>Critic’s review</h3><div class="critic-top">',
        f'<div class="ring" style="--p:{pct}"><span>{score_txt}</span><small>/10</small></div>',
        f'<p class="verdict">{esc(crit["verdict"])}</p></div>',
    ]
    if crit["strengths"]:
        html_parts.append("<h4>What works</h4><ul>" + "".join(f"<li>{esc(s)}</li>" for s in crit["strengths"]) + "</ul>")
    if crit["improve"]:
        html_parts.append("<h4>What to improve</h4><ul>" + "".join(f"<li>{esc(s)}</li>" for s in crit["improve"]) + "</ul>")
    html_parts.append("</div>")
    return "".join(html_parts)


def sources_card(urls) -> str:
    if not urls:
        return ""
    rows = []
    for u in urls[:8]:
        p = urlparse(u)
        domain = p.netloc.replace("www.", "") or u
        path = (p.path or "/") + (f"?{p.query}" if p.query else "")
        rows.append(f'<a class="src" href="{esc(u)}" target="_blank" rel="noopener"><b>{esc(domain)}</b><span>{esc(path)}</span></a>')
    return f'<div class="card"><h3>Sources</h3>{"".join(rows)}</div>'


# ----------------------------------------------------------------------------------
# Pipeline: same four steps, same prompts, same order as pipeline.py
# ----------------------------------------------------------------------------------

def run_pipeline(topic: str, paint):
    state = {}
    states = ["idle"] * 4
    times = [None] * 4

    def go(i, fn):
        states[i] = "running"
        paint(states, times)
        t0 = time.time()
        try:
            out = fn()
        except Exception:
            states[i] = "error"
            paint(states, times)
            raise
        times[i] = time.time() - t0
        states[i] = "done"
        paint(states, times)
        return out

    # step 1 - search agent
    search_result = go(0, lambda: build_search_agent().invoke({
        "messages": [("user", f"Find recent, reliable and detailed information about: {topic}")]
    }))
    state["search_results"] = search_result["messages"][-1].content

    # step 2 - reader agent
    reader_result = go(1, lambda: build_reader_agent().invoke({
        "messages": [("user",
            f"Based on the following search results about '{topic}', "
            f"pick the most relevant URL and scrape it for deeper content.\n\n"
            f"Search Results:\n{state['search_results'][:800]}"
        )]
    }))
    state["scraped_content"] = reader_result["messages"][-1].content

    # step 3 - writer chain
    research_combined = (
        f"SEARCH RESULTS : \n {state['search_results']} \n\n"
        f"DETAILED SCRAPED CONTENT : \n {state['scraped_content']}"
    )
    state["report"] = go(2, lambda: writer_chain.invoke({
        "topic": topic,
        "research": research_combined,
    }))

    # step 4 - critic chain
    state["feedback"] = go(3, lambda: critic_chain.invoke({
        "report": state["report"],
    }))

    return state, states, times


# ----------------------------------------------------------------------------------
# Page
# ----------------------------------------------------------------------------------

def set_topic(value: str):
    st.session_state["topic"] = value


st.session_state.setdefault("topic", "")

st.markdown(f'<div class="brand">{BRAND_MARK}Research Desk</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="hero"><h1>What should we research?</h1>'
    "<p>Four AI agents search the web, read the best source, write a cited report and then review it. "
    "Enter a topic and watch each step as it runs.</p></div>",
    unsafe_allow_html=True,
)

with st.form("research"):
    c1, c2 = st.columns([5, 1.4])
    topic = c1.text_input(
        "Research topic",
        key="topic",
        placeholder="For example: how are solid-state batteries progressing?",
        label_visibility="collapsed",
    )
    submitted = c2.form_submit_button("Start research", type="primary", use_container_width=True)

with st.container(key="chips"):
    cols = st.columns(len(EXAMPLES))
    for i, (col, ex) in enumerate(zip(cols, EXAMPLES)):
        col.button(ex, key=f"ex{i}", on_click=set_topic, args=(ex,), use_container_width=True)

tracker_slot = st.empty()


def paint(states, times):
    tracker_slot.markdown(tracker_html(states, times), unsafe_allow_html=True)


if submitted and topic.strip():
    st.session_state.pop("result", None)
    paint(["idle"] * 4, [None] * 4)
    try:
        state, final_states, final_times = run_pipeline(topic.strip(), paint)
        st.session_state["result"] = {
            "topic": topic.strip(),
            "state": state,
            "states": final_states,
            "times": final_times,
        }
    except Exception as e:
        st.error(
            f"The pipeline stopped with an error: {e}\n\n"
            "Check that GROQ_API_KEY and TAVILY_API_KEY are set in your .env file, then try again."
        )
elif submitted:
    st.warning("Enter a topic to research.")

result = st.session_state.get("result")

if result:
    paint(result["states"], result["times"])
    state, times = result["state"], result["times"]
    total = sum(t for t in times if t)
    sources = extract_sources(state["report"] + "\n" + state["search_results"])

    st.markdown(
        f'<div class="result-head"><h2>{esc(result["topic"])}</h2>'
        f"<p>Report ready in {total:.0f} seconds, drawing on {len(sources)} source{'s' if len(sources) != 1 else ''}.</p></div>",
        unsafe_allow_html=True,
    )

    left, right = st.columns([2.2, 1], gap="large")

    with left:
        tab_report, tab_search, tab_scrape = st.tabs(["Report", "Search results", "Scraped content"])
        with tab_report:
            with st.container(key="paper_report"):
                st.markdown(state["report"])
        with tab_search:
            with st.container(key="paper_search"):
                st.markdown(state["search_results"])
        with tab_scrape:
            with st.container(key="paper_scrape"):
                st.markdown(state["scraped_content"])

    with right:
        crit = parse_critic(state["feedback"])
        if crit:
            st.markdown(critic_card(crit), unsafe_allow_html=True)
        else:
            st.markdown('<div class="card"><h3>Critic’s review</h3></div>', unsafe_allow_html=True)
            st.markdown(state["feedback"])

        st.markdown(sources_card(sources), unsafe_allow_html=True)

        slug = re.sub(r"[^a-z0-9]+", "-", result["topic"].lower()).strip("-")[:50] or "report"
        st.download_button(
            "Download report (.md)",
            data=state["report"],
            file_name=f"{slug}.md",
            mime="text/markdown",
            use_container_width=True,
        )
        full = (
            f"# {result['topic']}\n\n{state['report']}\n\n---\n\n## Critic's review\n\n{state['feedback']}\n\n---\n\n"
            f"## Search results\n\n{state['search_results']}\n\n---\n\n## Scraped content\n\n{state['scraped_content']}\n"
        )
        st.download_button(
            "Download everything (.md)",
            data=full,
            file_name=f"{slug}-full.md",
            mime="text/markdown",
            use_container_width=True,
        )
else:
    if not submitted:
        paint(["idle"] * 4, [None] * 4)