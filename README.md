# ✅ Slipfinder

**Find exactly where your math went wrong, without being given the answer.**

Built for **GenHacks 2026**.

## The problem

When a student gets a math problem wrong, the answer key only shows the final answer. They can't tell **which step** broke. AI chatbots make it worse: they solve the whole problem, so the student copies instead of learning.

## What Slipfinder does

Type your work one step per line. Slipfinder:

1. ✅ checks **every step** against the one before it
2. ❌ highlights the **first step that's wrong**
3. 💡 gives a **hint about the kind of mistake**, but **never the answer**

| Student writes | Slipfinder says |
|---|---|
| `2x + 5 = 11` → `2x = 16` | ❌ "Check your signs. When you move a number to the other side, does it become + or −?" |
| `3(x - 2) = 9` → `3x - 2 = 9` | ❌ "Did you multiply the number outside by EVERY term inside?" |
| `-2x < 6` → `x < -3` | ❌ "When you multiply or divide by a NEGATIVE number, flip < and >." |
| `4x = 12` → `x = 4` | ❌ "Did you divide BOTH sides by the same number?" |
| `(x-2)(x-3) = 0` → `x = 2` | ✅ "Correct! But there's more than one answer." |
| `sqrt(x+3) = x+1` → … → `x = 1 or x = -2` | ❌ "At least one of these answers doesn't work in the original problem." |

## How it works

Slipfinder doesn't guess. It **proves** each step with real math, using [SymPy](https://www.sympy.org), a computer-algebra library.

```
typed line ─► safe parser ─► SymPy finds every real value of x that makes the line true
                                         │
               compare with the line above ◄┘
                                         │
       same answers? ✅    different? ❌ ─► mistake detector ─► hint (never the answer)
```

- **Equations and inequalities:** a step is correct only if it keeps **exactly the same solutions** as the line before it. Students can solve in **any order, their own way**.
- **Expressions** (like expanding `(x+1)^2`): a step is correct if both lines simplify to the same thing.
- **Mistake detector:** compares the wrong line to the right one to find *how* it went wrong: a sign kept when moving a term, only one side divided, parentheses not distributed, an inequality not flipped, a lost answer, or a fake answer from squaring or cancelling.
- **Reads math the way students type it:** `2x`, `x^2`, `x²`, `±`, `√`, `|x|`, `−`, `×`, `÷`, `½`, decimals and rounded answers, fractions, `<=`, `-3 < x < 5`, `x = 2 or x = 3`, "no solution", "all real numbers", and filler like `so x = 3` or `x = 3 ✓`.
- **Safe:** typed text is never run as code. Each line passes a strict allow-list before SymPy reads it, and huge numbers like `9^9^9` are rejected before they can freeze the app.

## Run it yourself

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

Tests (130+ cases: correct work, common mistakes, junk input, code-injection attempts, huge numbers):

```bash
.venv/bin/pip install pytest
.venv/bin/python -m pytest -q
```

## Built with

Python · Streamlit · SymPy · pytest

**AI tools used:** Claude (Anthropic) helped write and test the code. *(GenHacks rules ask teams to list AI tools.)*

## Known limits

- Checks one equation at a time. Systems of equations show "can't check yet" instead of a wrong answer.
- Typed input only for now.

## What's next

- 📸 **Photo upload:** snap a picture of handwritten work and have a vision AI read it
- ➕ "Try a similar problem" button for practice
- 📊 Track which kinds of mistakes a student makes most
- 👩‍🏫 A teacher view for a whole class
