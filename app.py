"""Slipfinder web app: find the first wrong step in your math, without being given the answer."""

from html import escape
from pathlib import Path

import streamlit as st

from checker import check_steps

st.set_page_config(page_title="Slipfinder · Find where your math went wrong", page_icon="✅", layout="wide")

REPO_URL = "https://github.com/abhishekkavuri29/slipfinder"
CSS = (Path(__file__).parent / "style.css").read_text()
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


# ------------------------------------------------------------------ icons (Lucide-style, inline)
def icon(paths: str, size: int = 24) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" fill="none" '
            f'stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" '
            f'aria-hidden="true">{paths}</svg>')


I_CHECK = icon('<path d="M5 12.5l4.5 4.5L19 7.5"/>')
I_X = icon('<path d="M18 6 6 18"/><path d="m6 6 12 12"/>')
I_PAUSE = icon('<path d="M5 12h14"/>')
I_BULB = icon('<path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6"/><path d="M10 22h4"/>')
I_ARROW = icon('<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>')
I_PLUSMINUS = icon('<path d="M12 4v10"/><path d="M7 9h10"/><path d="M7 19h10"/>')
I_DIVIDE = icon('<circle cx="12" cy="6" r="1.2"/><path d="M5 12h14"/><circle cx="12" cy="18" r="1.2"/>')
I_PARENS = icon('<path d="M8 3a13 13 0 0 0 0 18"/><path d="M16 3a13 13 0 0 1 0 18"/>')
I_FLIP = icon('<path d="m8 3-4 4 4 4"/><path d="M4 7h16"/><path d="m16 21 4-4-4-4"/><path d="M20 17H4"/>')
I_SEARCH = icon('<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>')
I_SHIELD = icon('<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6l-8-3z"/><path d="M12 8v4"/><path d="M12 16h.01"/>')
I_GITHUB = icon('<path d="M15 22v-4a4.8 4.8 0 0 0-1-3.5c3 0 6-2 6-5.5.08-1.25-.27-2.48-1-3.5.28-1.15.28-2.35 0-3.5 0 0-1 0-3 1.5-2.64-.5-5.36-.5-8 0C6 2 5 2 5 2c-.3 1.15-.3 2.35 0 3.5A5.4 5.4 0 0 0 4 9c0 3.5 3 5.5 6 5.5-.39.49-.68 1.05-.85 1.65S8.93 17.38 9 18v4"/><path d="M9 18c-4.51 2-5-2-7-2"/>')
I_CIRCLE_CHECK = icon('<circle cx="12" cy="12" r="9"/><path d="m8.5 12 2.5 2.5 4.5-5"/>')
I_INFO = icon('<circle cx="12" cy="12" r="9"/><path d="M12 16v-4"/><path d="M12 8h.01"/>')
APP_ICON = ('<span class="app-icon">'
            '<svg viewBox="0 0 24 24" fill="none" stroke="#FFC45A" stroke-width="3" stroke-linecap="round" '
            'stroke-linejoin="round" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></span>')


def html(markup: str):
    """Render our own HTML (st.html strips SVG icons, so use markdown's raw-HTML mode).

    Collapsing it to one line keeps Markdown from treating indentation or blank lines as
    formatting. Anything a student types is escaped before it gets here.
    """
    one_line = " ".join(part.strip() for part in markup.splitlines() if part.strip())
    st.markdown(f'<div class="sc">{one_line}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ result rendering
def render_results(results) -> str:
    """The student's steps as rows in an app window. Everything typed is escaped."""
    if not results:
        body = '<div class="empty">Type your work on the left, one step per line, then press <b>Check my work</b>.</div>'
        return _window(body)

    rows = []
    for n, r in enumerate(results, start=1):
        math = escape(r.line.strip())
        if r.ok is True:
            cls, pill = "ok", f'<span class="pill">{I_CHECK}Correct</span>'
        elif r.ok is False:
            cls, pill = "bad", f'<span class="pill">{I_X}First mistake</span>'
        else:
            cls, pill = "skip", f'<span class="pill">{I_PAUSE}Not checked</span>'
        note = f'<div class="step__note">{escape(r.hint)}</div>' if r.hint and r.ok is not False else ""
        rows.append(f'<div class="step step--{cls}"><span class="step__n">{n}</span>'
                    f'<code class="step__math">{math}</code>{pill}{note}</div>')
        if r.ok is False:
            rows.append(f'<div class="hint"><span class="hint__icon">{I_BULB}</span>'
                        f'<div><b>Hint</b><p>{escape(r.hint)}</p></div></div>')

    unfinished = any(r.ok and ("more than one answer" in r.hint or "more answers" in r.hint) for r in results[-1:])
    if all(r.ok for r in results) and unfinished:
        summary = (f'<div class="summary summary--bad">{I_INFO}Every step so far is correct, '
                   f'but you\'re not done yet: there\'s another answer to find.</div>')
    elif all(r.ok for r in results):
        summary = f'<div class="summary summary--ok">{I_CIRCLE_CHECK}Every step is correct. Nice work.</div>'
    elif any(r.ok is False for r in results):
        bad = next(i for i, r in enumerate(results, start=1) if r.ok is False)
        summary = (f'<div class="summary summary--bad">{I_INFO}Fix step {bad}, then check again. '
                   f'Steps after a mistake build on it, so they aren\'t checked yet.</div>')
    else:
        summary = f'<div class="summary summary--wait">{I_INFO}Some lines couldn\'t be checked. See the notes above.</div>'
    return _window(f'<div class="steps">{"".join(rows)}</div>{summary}')


def _window(body: str, title: str = "Your steps", flat: bool = True) -> str:
    return (f'<div class="window{" window--flat" if flat else ""}"><div class="window__bar">'
            f'<div class="lights"><i></i><i></i><i></i></div><span class="window__title">{title}</span></div>{body}</div>')


# ------------------------------------------------------------------ nav + hero
html(f"""
<nav class="sc-nav" aria-label="Main">
  <div class="sc-nav__bar">
    <a class="sc-nav__brand" href="#top">{APP_ICON}Slipfinder</a>
    <div class="sc-nav__links">
      <a href="#try">Try it</a><a href="#catches">What it catches</a><a href="#how">How it works</a><a href="#faq">FAQ</a>
    </div>
    <a class="btn btn-ink btn-sm" href="#try">Check my work</a>
  </div>
</nav>

<span class="anchor" id="top"></span>
<header class="sc-hero">
  <div class="aurora" aria-hidden="true"><i></i><i></i><i></i></div>
  <span class="badge rise" style="--d:.05s"><span class="badge__tag">GenHacks 2026</span>Free for every student</span>
  <h1 class="rise" style="--d:.15s">See the exact step <span class="hl">where it broke</span>.</h1>
  <p class="lead rise" style="--d:.3s">Type your math one line at a time. Slipfinder checks every step with real algebra,
  finds the first mistake, and gives you a hint. Never the answer.</p>
  <div class="cta-row rise" style="--d:.45s">
    <a class="btn btn-candy" href="#try">Check my work {I_ARROW}</a>
    <a class="btn btn-outline" href="#how">See how it works</a>
  </div>
  <div class="trust rise" style="--d:.55s"><span>Free</span><span>No account needed</span><span>Never shows the answer</span></div>

  <div class="stage stage--live rise" style="--d:.7s" aria-hidden="true">
    <div class="float float--a" style="left:3%;bottom:6%"><div class="float__in"><span class="icon-tile">{I_CHECK}</span>
      <div><b>Step 1 is correct</b><small>Same answers as the problem</small></div></div></div>
    <div class="float float--b" style="right:3%;top:6%"><div class="float__in"><span class="icon-tile">{I_SEARCH}</span>
      <div><b>Checked with SymPy</b><small>Real algebra, no guessing</small></div></div></div>
    {_window('''<div class="steps">
      <div class="step step--ok lv-r1"><span class="step__n">1</span><code class="step__math">3(x − 2) = 9</code><span class="pill lv-pill">''' + I_CHECK + '''Correct</span></div>
      <div class="swap lv-r2">
        <div class="step step--checking"><span class="step__n">2</span><code class="step__math">3x − 2 = 9</code><span class="pill">Checking…</span></div>
        <div class="step step--bad lv-bad"><span class="step__n">2</span><code class="step__math">3x − 2 = 9</code><span class="pill">''' + I_X + '''First mistake</span></div>
      </div>
      <div class="hint lv-hint"><span class="hint__icon">''' + I_BULB + '''</span><div><b>Hint</b><p>Check the parentheses. Did you multiply the number outside by EVERY term inside?</p></div></div>
      <div class="step step--skip lv-r3"><span class="step__n">3</span><code class="step__math">3x = 11</code><span class="pill">''' + I_PAUSE + '''Not checked</span></div>
    </div>''', title="Slipfinder", flat=False)}
  </div>
</header>
""")

# ------------------------------------------------------------------ try it (the real checker)
EXAMPLES = {
    "Sign mistake": "2x + 5 = 11\n2x = 16\nx = 8",
    "Parentheses": "3(x - 2) = 9\n3x - 2 = 9\n3x = 11",
    "Inequality": "-2x + 1 < 7\n-2x < 6\nx < -3",
    "Two answers": "x^2 - 5x + 6 = 0\n(x - 2)(x - 3) = 0\nx = 2",
    "All correct": "5x - 2 = 3x + 8\n2x - 2 = 8\n2x = 10\nx = 5",
}

if "work" not in st.session_state:
    st.session_state.work = EXAMPLES["Sign mistake"]


def load_example():
    """Example pills work like buttons: load the example, then un-select the pill.

    Nothing stays selected, so a pill can never re-load its example over the student's own typing.
    """
    choice = st.session_state.example
    if choice:
        st.session_state.work = EXAMPLES[choice]
    st.session_state.example = None


html("""
<span class="anchor" id="try"></span>
<section class="sc-section">
  <div class="sc-head reveal">
    <span class="eyebrow"><span class="dot"></span>Try it now</span>
    <h2>Check your own work.</h2>
    <p class="lead">Pick an example or type a problem from your homework. One step per line.</p>
  </div>
</section>
""")

left, right = st.columns([1, 1.15], gap="large")
with left:
    with st.container(border=True, key="input_card"):
        st.pills("Examples", list(EXAMPLES), key="example", on_change=load_example)
        st.text_area(
            "Your work",
            key="work",
            height=210,
            help="Type 2x for 2 times x, x^2 for x squared, sqrt(x) for a square root, "
                 "and two answers as: x = 2 or x = 3",
        )
        st.button("Check my work", type="primary", width="stretch")
with right:
    html(render_results(check_steps(st.session_state.work.splitlines())))

# ------------------------------------------------------------------ what it catches
TILES = [
    (I_PLUSMINUS, "Sign slips", "Moving a number across the <code>=</code> without changing + to −."),
    (I_DIVIDE, "One-sided division", "Dividing one side by a number but forgetting the other side."),
    (I_PARENS, "Distributing", "Multiplying the number outside parentheses by only some of the terms inside."),
    (I_FLIP, "Inequality flips", "Dividing by a negative number and forgetting to flip <code>&lt;</code> and <code>&gt;</code>."),
    (I_SEARCH, "Missing answers", "Stopping at <code>x = 2</code> when a quadratic has two answers."),
    (I_SHIELD, "Fake answers", "Keeping an answer from squaring both sides that doesn't work in the original problem."),
]
tiles = "".join(f'<div class="tile reveal"><span class="icon-tile">{i}</span><div><p class="t-title">{t}</p><p>{d}</p></div></div>'
                for i, t, d in TILES)
html(f"""
<span class="anchor" id="catches"></span>
<section class="sc-section">
  <div class="sc-head reveal">
    <span class="eyebrow"><span class="dot"></span>What it catches</span>
    <h2>The mistakes that cost the most points.</h2>
    <p class="lead">Each one gets its own hint, so you learn the rule instead of copying a fix.</p>
  </div>
  <div class="grid3">{tiles}</div>
</section>
""")

# ------------------------------------------------------------------ how it works
html(f"""
<span class="anchor" id="how"></span>
<section class="sc-section band"><div class="band-pad">
  <div class="sc-head reveal">
    <span class="eyebrow"><span class="dot"></span>How it works</span>
    <h2>It proves every step. <span class="t-muted">It doesn't guess.</span></h2>
  </div>
  <div class="how">
    <div class="how__card reveal">
      <span class="how__n">01</span><h3>Read</h3>
      <p>Each line becomes real math. <code>2x</code>, <code>x²</code>, <code>±</code>, <code>√</code>, fractions,
      decimals and inequalities all work. What you type is never run as code.</p>
      <div class="how__viz">"2x + 5 = 11"<br>→ Eq(2·x + 5, 11)</div>
    </div>
    <div class="how__card reveal">
      <span class="how__n">02</span><h3>Prove</h3>
      <p>SymPy, a computer-algebra engine, finds every value of x that makes each line true and compares it with the line above.</p>
      <div class="how__viz">2x + 5 = 11 → {{3}}<br>2x = 6 &nbsp;&nbsp;&nbsp;&nbsp; → {{3}} <span class="ok">same ✓</span><br>2x = 16 &nbsp;&nbsp;&nbsp; → {{8}} <span class="bad">changed ✗</span></div>
    </div>
    <div class="how__card reveal">
      <span class="how__n">03</span><h3>Hint</h3>
      <p>When the answers change, Slipfinder works out <em>how</em> the step went wrong and picks a matching hint. It never writes the answer.</p>
      <div class="how__viz">kept +5 when moving it<br>→ "Check your signs."</div>
    </div>
  </div>
  <div class="callout reveal"><p>Your method, your order. <span>Any valid step passes, even if it's not how the textbook does it.</span></p>
    <a class="btn btn-candy" href="#try">Try it {I_ARROW}</a></div>
</div></section>
""")

# ------------------------------------------------------------------ FAQ
FAQ = [
    ("Does Slipfinder give me the answer?",
     "No. It tells you <b>which</b> step is wrong and <b>what kind</b> of mistake it is. Fixing it is up to you. That's how you learn it."),
    ("What math can it check?",
     "Algebra 1 and 2: linear equations, inequalities (including <code>-3 &lt; x &lt; 5</code>), quadratics, absolute value, "
     "square roots, logs and simplifying expressions. Systems of equations aren't supported yet. It tells you so instead of guessing."),
    ("How do I type math?",
     "<table><tr><td>2 times x</td><td><code>2x</code></td></tr><tr><td>x squared</td><td><code>x^2</code> or <code>x²</code></td></tr>"
     "<tr><td>square root</td><td><code>sqrt(x)</code> or <code>√x</code></td></tr><tr><td>absolute value</td><td><code>|x - 3|</code></td></tr>"
     "<tr><td>at most / at least</td><td><code>&lt;=</code> / <code>&gt;=</code></td></tr><tr><td>two answers</td><td><code>x = 2 or x = 3</code>, <code>x = ±3</code></td></tr>"
     "<tr><td>no answer / every number</td><td><code>no solution</code> / <code>all real numbers</code></td></tr></table>"),
    ("How is this different from asking a chatbot?",
     "A chatbot writes out its own solution, and it can be confidently wrong. Slipfinder checks <b>your</b> steps with a math engine, "
     "so a ✓ means the step really keeps the same answers."),
    ("Is my work saved?",
     "No. There's no account, and Slipfinder doesn't store what you type."),
    ("What's next for Slipfinder?",
     "Photo upload so you can snap your handwritten homework, a “try a similar problem” button, and a view for teachers."),
]
faq = "".join(f"<details><summary>{q}</summary><div>{a}</div></details>" for q, a in FAQ)
html(f"""
<span class="anchor" id="faq"></span>
<section class="sc-section">
  <div class="sc-head reveal"><span class="eyebrow"><span class="dot"></span>FAQ</span><h2>Questions, answered.</h2></div>
  <div class="faq reveal">{faq}</div>
</section>

<section class="final reveal">
  {APP_ICON}
  <h2>Stop guessing where it went wrong. <span class="t-muted">Check it step by step.</span></h2>
  <div class="cta-row"><a class="btn btn-candy" href="#try">Check my work {I_ARROW}</a>
    <a class="btn btn-outline" href="{REPO_URL}" target="_blank" rel="noopener">{I_GITHUB}View the code</a></div>
</section>

<footer class="sc-footer">
  <span class="brand">{APP_ICON}Slipfinder</span>
  <span>Made for GenHacks 2026 · Built with Python, Streamlit and SymPy</span>
  <a href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a>
</footer>
""")
