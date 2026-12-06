"""Tests for Slipfinder's math checker.

Run with:  .venv/bin/python -m pytest -q
Each case lists the student's lines and what each line should be marked:
  "ok"  = correct, "bad" = the first mistake, "skip" = not checked
"""

import pytest

from checker import check_steps

OK, BAD, SKIP = True, False, None

CASES = {
    # ---------- Correct work: must NEVER be marked wrong ----------
    "one-step add": (["x + 3 = 7", "x = 4"], [OK, OK]),
    "two-step": (["2x + 5 = 11", "2x = 6", "x = 3"], [OK, OK, OK]),
    "negative answer": (["x + 9 = 2", "x = -7"], [OK, OK]),
    "negative coefficient": (["-3x = 12", "x = -4"], [OK, OK]),
    "fraction answer": (["2x = 3", "x = 3/2"], [OK, OK]),
    "decimal answer": (["2x = 3", "x = 1.5"], [OK, OK]),
    "fraction coefficient": (["x/2 + 1 = 4", "x/2 = 3", "x = 6"], [OK, OK, OK]),
    "variables both sides": (["5x - 2 = 3x + 8", "2x - 2 = 8", "2x = 10", "x = 5"], [OK, OK, OK, OK]),
    "distribute": (["3(x - 2) = 9", "3x - 6 = 9", "3x = 15", "x = 5"], [OK, OK, OK, OK]),
    "distribute negative": (["-2(x + 1) = 6", "-2x - 2 = 6", "-2x = 8", "x = -4"], [OK, OK, OK, OK]),
    "swap sides": (["11 = 2x + 5", "6 = 2x", "3 = x"], [OK, OK, OK]),
    "answer written backwards": (["2x = 8", "4 = x"], [OK, OK]),
    "multiply both sides": (["x/3 = 5", "x = 15"], [OK, OK]),
    "same step twice": (["2x = 8", "2x = 8", "x = 4"], [OK, OK, OK]),
    "unicode minus": (["x − 3 = 2", "x = 5"], [OK, OK]),
    "times sign": (["3×x = 12", "x = 4"], [OK, OK]),
    "star multiply": (["3*x + 1 = 7", "3*x = 6", "x = 2"], [OK, OK, OK]),
    "other letter": (["4y - 1 = 11", "4y = 12", "y = 3"], [OK, OK, OK]),
    "quadratic both answers": (["x^2 - 5x + 6 = 0", "(x - 2)(x - 3) = 0", "x = 2 or x = 3"], [OK, OK, OK]),
    "quadratic comma answers": (["x^2 = 9", "x = 3, x = -3"], [OK, OK]),
    "quadratic answers on separate lines": (["(x - 2)(x - 3) = 0", "x = 2", "x = 3"], [OK, OK, OK]),
    "expand expression": (["(x + 1)^2", "x^2 + 2x + 1"], [OK, OK]),
    "simplify expression": (["2x + 3x - x", "4x"], [OK, OK]),
    "expression with equals chain": (["(x + 2)(x + 3)", "x^2 + 3x + 2x + 6", "x^2 + 5x + 6"], [OK, OK, OK]),
    "blank lines ignored": (["2x = 4", "", "x = 2"], [OK, OK]),
    "spaces everywhere": (["  2 x  +  1  =  5 ", "2x = 4", "x=2"], [OK, OK, OK]),
    "linear in two variables": (["2x + y = 5", "y = 5 - 2x"], [OK, OK]),
    "identity": (["2x + 2 = 2(x + 1)", "2x + 2 = 2x + 2"], [OK, OK]),

    # ---------- Mistakes: must be caught on the right line ----------
    "kept sign moving": (["2x + 5 = 11", "2x = 16", "x = 8"], [OK, BAD, SKIP]),
    "sign answer": (["x + 4 = 1", "x = 3"], [OK, BAD]),
    "divide wrong": (["4x = 12", "x = 4"], [OK, BAD]),
    "divide one side only": (["3x = 12 + 3", "x = 4 + 3"], [OK, BAD]),
    "distribute only first": (["3(x - 2) = 9", "3x - 2 = 9", "3x = 11"], [OK, BAD, SKIP]),
    "distribute negative wrong": (["-2(x + 1) = 6", "-2x + 2 = 6"], [OK, BAD]),
    "combine like terms wrong": (["5x - 2 = 3x + 8", "8x - 2 = 8"], [OK, BAD]),
    "wrong answer factored": (["(x - 2)(x - 3) = 0", "x = 5"], [OK, BAD]),
    "expand wrong": (["(x + 1)^2", "x^2 + 1"], [OK, BAD]),
    "mistake in the middle": (["2x + 4 = 10", "2x = 6", "x = 2"], [OK, OK, BAD]),
    "wrong fraction": (["x/2 = 3", "x = 3/2"], [OK, BAD]),
    "one wrong root": (["x^2 = 9", "x = 3 or x = 4"], [OK, BAD]),
}


@pytest.mark.parametrize("name", list(CASES))
def test_case(name):
    lines, expected = CASES[name]
    results = check_steps(lines)
    got = [r.ok for r in results]
    assert got == expected, f"{name}: got {got}, hints={[r.hint for r in results]}"


def test_wrong_lines_have_hints():
    for name, (lines, expected) in CASES.items():
        for r, e in zip(check_steps(lines), expected):
            if e is BAD:
                assert r.hint, f"{name}: wrong line '{r.line}' has no hint"


def test_hint_never_gives_answer():
    """A hint must never contain the correct answer."""
    for lines, answer in [(["2x + 5 = 11", "2x = 16"], "3"), (["4x = 12", "x = 4"], "3"),
                          (["3(x - 2) = 9", "3x - 2 = 9"], "5")]:
        hint = [r for r in check_steps(lines) if r.ok is False][0].hint
        assert answer not in hint, hint


@pytest.mark.parametrize("junk", [
    "2x + = 5", "x ==== 3", "hello", "x > 3", "=", "((x+1", "x = 2 = 3", "1/0 = x", "😀 = 2",
    "x^x^x^x = 5", "sin(x) = 2", "x = 1 and so on",
])
def test_never_crashes(junk):
    """Weird input must never crash the app."""
    results = check_steps(["2x = 4", junk, "x = 2"])
    assert len(results) == 3


def test_false_arithmetic_is_caught():
    assert check_steps(["5 = 7"])[0].ok is False
    assert [r.ok for r in check_steps(["2 + 3 = 6", "5 = 7"])] == [False, None]


INEQUALITY_CASES = {
    "inequality correct": (["2x + 1 > 7", "2x > 6", "x > 3"], [OK, OK, OK]),
    "inequality negative correct": (["-2x < 6", "x > -3"], [OK, OK]),
    "inequality forgot to flip": (["-2x < 6", "x < -3"], [OK, BAD]),
    "inequality <= correct": (["3x - 3 <= 9", "3x <= 12", "x <= 4"], [OK, OK, OK]),
    "inequality unicode": (["2x ≥ 8", "x ≥ 4"], [OK, OK]),
    "inequality arithmetic wrong": (["x + 5 > 2", "x > 7"], [OK, BAD]),
    "inequality backwards": (["6 < 2x", "x > 3"], [OK, OK]),
    "trailing period": (["2x = 6", "x = 3."], [OK, OK]),
    "decimal coefficient": (["0.5x = 2", "x = 4"], [OK, OK]),
    "two-variable rearrange": (["y = 2x + 3", "2x = y - 3", "x = (y - 3)/2"], [OK, OK, OK]),
    "answers then wrong one": (["(x - 2)(x - 3) = 0", "x = 2", "x = 7"], [OK, OK, BAD]),
    "extraneous root": (["sqrt(x) = -2", "x = 4"], [OK, BAD]),
}


@pytest.mark.parametrize("name", list(INEQUALITY_CASES))
def test_more_cases(name):
    lines, expected = INEQUALITY_CASES[name]
    got = [r.ok for r in check_steps(lines)]
    assert got == expected, f"{name}: got {got}"


def test_flip_hint():
    r = check_steps(["-2x < 6", "x < -3"])[1]
    assert "flip" in r.hint.lower()


# ---------------------------------------------------------------- problems found by the review
REVIEW_CASES = {
    # Correct work that used to be marked wrong
    "rounded decimal 2 places": (["7x = 10", "x = 1.43"], [OK, OK]),
    "rounded decimal 0.33": (["3x = 1", "x = 0.33"], [OK, OK]),
    "repeating decimal": (["3x = 1", "x = 0.333..."], [OK, OK]),
    "approx sign": (["3x = 1", "x ≈ 0.33"], [OK, OK]),
    "plus minus": (["x^2 = 9", "x = ±3"], [OK, OK]),
    "plus minus inside": (["(x + 3)^2 = 16", "x + 3 = ±4", "x = 1 or x = -7"], [OK, OK, OK]),
    "quadratic formula": (["x^2 - 5x + 3 = 0", "x = (5 ± sqrt(13))/2"], [OK, OK]),
    "root symbol": (["x^2 = 50", "x = ±5√2"], [OK, OK]),
    "check mark": (["2x = 6", "x = 3 ✓"], [OK, OK]),
    "dot multiply": (["3⋅x = 12", "x = 4"], [OK, OK]),
    "half symbol": (["½x = 4", "x = 8"], [OK, OK]),
    "therefore symbol": (["2x = 6", "∴ x = 3"], [OK, OK]),
    "so prefix": (["2x = 6", "so x = 3"], [OK, OK]),
    "answer prefix": (["2x = 6", "Answer: x = 3"], [OK, OK]),
    "solve prefix": (["Solve: 2x + 5 = 11", "2x = 6", "x = 3"], [OK, OK, OK]),
    "letter j": (["2j + 1 = 7", "2j = 6", "j = 3"], [OK, OK, OK]),
    "letter N": (["3N = 12", "N = 4"], [OK, OK]),
    "letter S": (["S + 2 = 5", "S = 3"], [OK, OK]),
    "letter Q": (["Q/2 = 5", "Q = 10"], [OK, OK]),
    "substitution check": (["2x + 5 = 11", "x = 3", "2(3) + 5 = 11"], [OK, OK, OK]),
    "squaring radicals": (["sqrt(x + 3) = x + 1", "x + 3 = (x + 1)^2", "x^2 + x - 2 = 0", "x = 1"],
                          [OK, OK, OK, OK]),
    "log base 10": (["log(x) = 2", "x = 100"], [OK, OK]),
    "natural log": (["ln(x) = 2", "x = e^2"], [OK, OK]),
    "absolute value bars": (["|x - 3| = 5", "x - 3 = 5 or x - 3 = -5", "x = 8 or x = -2"], [OK, OK, OK]),
    "compound inequality": (["-3 < 2x + 1 < 7", "-4 < 2x < 6", "-2 < x < 3"], [OK, OK, OK]),
    "or inequality": (["x^2 > 4", "x < -2 or x > 2"], [OK, OK]),
    "x = 3 or -3": (["x^2 = 9", "x = 3 or -3"], [OK, OK]),
    "OR capitals": (["x^2 = 9", "x = 3 OR x = -3"], [OK, OK]),
    "square brackets": (["2[x + 3] = 10", "x + 3 = 5", "x = 2"], [OK, OK, OK]),
    "superscript 4": (["x⁴ = 16", "x = ±2"], [OK, OK]),
    "no solution words": (["x + 1 = x + 2", "no solution"], [OK, OK]),
    "all real numbers": (["2(x + 1) = 2x + 2", "all real numbers"], [OK, OK]),
    "no solution arithmetic": (["x + 1 = x + 2", "1 = 2"], [OK, OK]),
    "thousands separator": (["x/1000 = 1", "x = 1,000"], [OK, OK]),
    "literal equation": (["A = l w", "w = A/l"], [OK, OK]),
    # Mistakes that used to be missed
    "fake answer kept after squaring": (["sqrt(x + 3) = x + 1", "x + 3 = (x + 1)^2", "x = 1 or x = -2"],
                                        [OK, OK, BAD]),
    "wrong rounding": (["3x = 1", "x = 0.35"], [OK, BAD]),
    "wrong plus minus": (["x^2 = 9", "x = ±4"], [OK, BAD]),
    "wrong substitution": (["2x + 5 = 11", "x = 4", "2(4) + 5 = 11"], [OK, BAD, SKIP]),
}


@pytest.mark.parametrize("name", list(REVIEW_CASES))
def test_review_cases(name):
    lines, expected = REVIEW_CASES[name]
    results = check_steps(lines)
    got = [r.ok for r in results]
    assert got == expected, f"{name}: got {got}, hints={[r.hint for r in results]}"


@pytest.mark.parametrize("line", ["x = 3 apples", "Let x = number of apples", "2x = 6 (subtract 5)"])
def test_words_are_not_marked_wrong(line):
    r = check_steps(["2x = 6", line])[1]
    assert r.ok is not False, r


def test_systems_are_not_marked_wrong():
    for lines in (["x + y = 10", "x - y = 2"], ["x + y = 10", "x - y = 2", "x = 6", "y = 4"],
                  ["x + y = 10", "x = 6, y = 4"]):
        assert all(r.ok is not False for r in check_steps(lines)), lines


def test_dividing_by_x_warns():
    r = check_steps(["x^2 = 3x", "x = 3"])[1]
    assert r.ok is True and "more than one" in r.hint


@pytest.mark.parametrize("attack", [
    "__import__('os').system('echo PWNED')",
    "x = __import__('os').getcwd()",
    "x.__class__ = 1",
    "().__class__.__bases__[0]",
    "x.n = 3",
    "lambda: 1",
    "exec('1')",
])
def test_code_never_runs(attack, capfd):
    r = check_steps([attack])[0]
    out = capfd.readouterr().out
    assert r.ok is None and "PWNED" not in out


@pytest.mark.parametrize("huge", ["10^10^10", "9^9^9 = x", "x = 99999999999999999999^99999999", "2^1000000 = x"])
def test_huge_numbers_do_not_freeze(huge):
    import time
    start = time.time()
    check_steps(["2x = 4", huge])
    assert time.time() - start < 2


ROUND2 = {
    "e as a variable": (["2e + 1 = 7", "2e = 6", "e = 3"], [OK, OK, OK]),
    "e as Euler's number": (["ln(x) = 1", "x = e^1"], [OK, OK]),
    "trig divide": (["2sin(x) = 1", "sin(x) = 1/2"], [OK, OK]),
    "cancel hole then answer": (["(x^2 - 4)/(x - 2) = 4", "x + 2 = 4", "x = 2"], [OK, OK, BAD]),
    "expression continued with =": (["x^2 - 9", "= (x - 3)(x + 3)"], [OK, OK]),
    "missing equals not wrong": (["2x + 3 = 7", "2x"], [OK, SKIP]),
    "sqrt of square is abs": (["sqrt(x^2)", "x"], [OK, BAD]),
    "quadratic inequality wrong": (["x^2 < 4", "x < 2"], [OK, BAD]),
    "quadratic inequality right": (["x^2 < 4", "-2 < x < 2"], [OK, OK]),
}


@pytest.mark.parametrize("name", list(ROUND2))
def test_round2(name):
    lines, expected = ROUND2[name]
    results = check_steps(lines)
    got = [r.ok for r in results]
    assert got == expected, f"{name}: got {got}, hints={[r.hint for r in results]}"


# ---------------------------------------------------------------- second review
ROUND3 = {
    # 1. exponent equations, different bases
    "exp 9^x": (["9^x = 27", "x = 3/2"], [OK, OK]),
    "exp 8^x": (["8^x = 4", "x = 2/3"], [OK, OK]),
    "exp half base": (["(1/2)^x = 8", "x = -3"], [OK, OK]),
    "exp rewrite base": (["4^x = 8", "2^(2x) = 2^3", "2x = 3", "x = 3/2"], [OK, OK, OK, OK]),
    "exp wrong": (["9^x = 27", "x = 3"], [OK, BAD]),
    # 2. prefixes
    "solve for x prefix": (["Solve for x: 2x + 5 = 11", "2x = 6", "Final answer: x = 3"], [OK, OK, OK]),
    "numbered lines": (["1) 2x + 5 = 11", "2) 2x = 6", "3) x = 3"], [OK, OK, OK]),
    "step labels": (["Step 1: 2x + 5 = 11", "Step 2: 2x = 6", "=> x = 3"], [OK, OK, OK]),
    "arrow prefix": (["2x = 6", "→ x = 3"], [OK, OK]),
    # 3. division sign with fractions
    "divide fractions": (["3/4 ÷ 1/2", "3/2"], [OK, OK]),
    "divide by fraction": (["3/4x = 6", "x = 6 ÷ 3/4", "x = 8"], [OK, OK, OK]),
    # 4. mixed numbers
    "mixed number": (["2x = 5", "x = 2 1/2"], [OK, OK]),
    "mixed vulgar": (["2x = 9", "x = 4½"], [OK, OK]),
    "mixed after fraction": (["3x = 7", "x = 7/3", "x = 2 1/3"], [OK, OK, OK]),
    # 5. fractional exponents
    "half power": (["x^(1/2) = 3", "x = 9"], [OK, OK]),
    "two-thirds power": (["16^(1/2)", "4"], [OK, OK]),
    # 6. lost ±
    "lost plus minus": (["(x+3)^2 = 16", "x + 3 = 4", "x = 1"], [OK, BAD, SKIP]),
    "lost factor": (["x^2 - 4 = 0", "x - 2 = 0", "x = 2"], [OK, BAD, SKIP]),
    "kept plus minus": (["(x+3)^2 = 16", "x + 3 = ±4", "x = 1 or x = -7"], [OK, OK, OK]),
    # 7. sign error that used to pass as "fake answers"
    "sign error into square": (["x^2 + 4 = 0", "x^2 = 4"], [OK, BAD]),
    # 9. never more results than lines
    "unsolvable first line": (["2^x = x^2", "x = 2"], None),
    # 10. state after skipped lines
    "missing equals then continue": (["2x + 3 = 7", "2x", "x = 2"], [OK, SKIP, OK]),
    "side work then continue": (["2x + 5 = 11", "11 - 5", "2x = 6"], [OK, SKIP, OK]),
    "comment then wrong answer": (["2x + 5 = 11", "2x = 6 (subtract 5)", "x = 4"], [OK, OK, BAD]),
    # 11. letters and formulas
    "capital X": (["2X = 6", "x = 3"], [OK, OK]),
    "volume formula": (["V = lwh", "h = V/(lw)"], [OK, OK]),
    "interest formula": (["I = Prt", "r = I/(Pt)"], [OK, OK]),
    # 12. arithmetic line before the real problem
    "arithmetic first": (["5 + 3 = 8", "2x + 5 = 11", "x = 3"], [OK, OK, OK]),
    # 13. pasted non-breaking spaces
    "nbsp": (["2x + 5 = 11", "2x = 6"], [OK, OK]),
}


@pytest.mark.parametrize("name", list(ROUND3))
def test_round3(name):
    lines, expected = ROUND3[name]
    results = check_steps(lines)
    assert len(results) == len([l for l in lines if l.strip()]), (name, results)
    if expected is not None:
        got = [r.ok for r in results]
        assert got == expected, f"{name}: got {got}, hints={[r.hint for r in results]}"


def test_round3_hints():
    assert "sign" in check_steps(["2x + 5 = 11", "x = 8"])[1].hint.lower()
    assert "±" in check_steps(["(x+3)^2 = 16", "x + 3 = 4"])[1].hint
    r = check_steps(["x^2 = 2", "x = 1.41"])[1]
    assert r.ok is True and "more than one" in r.hint
    assert "system" not in check_steps(["2X = 6", "x = 3"])[1].hint.lower()
