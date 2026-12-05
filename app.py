import streamlit as st

from checker import check_steps

st.set_page_config(page_title="StepCheck", page_icon="✅", layout="centered")

EXAMPLES = {
    "➕ Sign mistake": "2x + 5 = 11\n2x = 16\nx = 8",
    "🔢 Parentheses": "3(x - 2) = 9\n3x - 2 = 9\n3x = 11\nx = 11/3",
    "↔️ Inequality": "-2x + 1 < 7\n-2x < 6\nx < -3",
    "✖️ Two answers": "x^2 - 5x + 6 = 0\n(x - 2)(x - 3) = 0\nx = 2",
    "🎉 All correct": "5x - 2 = 3x + 8\n2x - 2 = 8\n2x = 10\nx = 5",
}

if "work" not in st.session_state:
    st.session_state.work = EXAMPLES["➕ Sign mistake"]
    st.session_state.run = False

# ------------------------------------------------------------------ header
st.title("✅ StepCheck")
st.markdown(
    "**Find exactly where your math went wrong, without being given the answer.**  \n"
    "Answer keys only show the final answer. AI chatbots just solve it for you. "
    "StepCheck checks **every step** of *your* work and gives you a hint, so you learn how to fix it yourself."
)

# ------------------------------------------------------------------ examples
st.caption("Try an example:")
cols = st.columns(len(EXAMPLES))
for col, (label, text) in zip(cols, EXAMPLES.items()):
    if col.button(label, use_container_width=True):
        st.session_state.work = text
        st.session_state.run = True

# ------------------------------------------------------------------ input
st.text_area(
    "Your work, one step per line",
    key="work",
    height=170,
    help="Type 2x for 2 times x, x^2 for x squared, and sqrt(x) for a square root. "
         "Write two answers as: x = 2 or x = 3",
)

if st.button("Check my work", type="primary", use_container_width=True):
    st.session_state.run = True

# ------------------------------------------------------------------ results
if st.session_state.run:
    results = check_steps(st.session_state.work.splitlines())

    if not results:
        st.warning("Type at least one line of math first.")
    else:
        st.subheader("Your steps")
        for n, r in enumerate(results, start=1):
            if r.ok is True:
                st.success(f"**Step {n}** ✅ `{r.line.strip()}`" + (f"  \n💬 {r.hint}" if r.hint else ""))
            elif r.ok is False:
                st.error(f"**Step {n}** ❌ `{r.line.strip()}`  \n💡 **Hint:** {r.hint}")
            else:
                st.info(f"**Step {n}** ⏸️ `{r.line.strip()}`" + (f"  \n{r.hint}" if r.hint else ""))

        if all(r.ok for r in results):
            st.balloons()
            st.success("🎉 **Every step is correct. Nice work!**")
        elif any(r.ok is False for r in results):
            st.warning("Fix the red step, then press **Check my work** again. "
                       "Steps after a mistake aren't checked, because they build on it.")

# ------------------------------------------------------------------ explainer
with st.expander("🔍 How does StepCheck know a step is right?"):
    st.markdown(
        """
StepCheck doesn't guess. It uses **SymPy**, a computer-algebra library, to **prove** each step.

1. **Read:** each line is safely turned into real math (it understands `2x`, `x²`, `±`, `√`, fractions, rounded decimals and inequalities). Typed text is never run as code.
2. **Compare:** for each step, StepCheck works out every value of *x* that makes that line true
   and compares it with the line before. If the answers changed, that step broke the math.
3. **Hint:** it looks at *how* the step went wrong (a sign flipped, only one side divided,
   parentheses not multiplied out, an inequality not flipped) and gives a matching hint. **It never shows the answer.**

Because it compares the math itself, students can solve a problem **their own way**, in any order,
and StepCheck still knows if each step is valid.
"""
    )

with st.expander("✍️ How to type math"):
    st.markdown(
        """
| You want | Type |
|---|---|
| 2 times x | `2x` or `2*x` |
| x squared | `x^2` |
| fraction | `3/4` or `(x + 1)/2` |
| square root | `sqrt(x)` or `√x` |
| absolute value | `|x - 3|` or `abs(x - 3)` |
| at most / at least | `<=` / `>=` |
| between | `-3 < x < 5` |
| two answers | `x = 2 or x = 3` or `x = ±3` |
| no answer / every number | `no solution` / `all real numbers` |
"""
    )

st.caption("Made for GenHacks 2026 · Built with Python, Streamlit and SymPy")
