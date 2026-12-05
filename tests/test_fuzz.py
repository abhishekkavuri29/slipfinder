"""Randomized tests: thousands of generated problems.

Correctly solved problems must be marked all-correct. Problems with a planted
mistake must be caught on exactly that line. Random junk must never crash or hang.
"""

import random
import string
import time
from fractions import Fraction

import pytest

from checker import check_steps

SEED_COUNT = 400


def term(coef: int, var: str = "x", first: bool = False) -> str:
    """Format coef*var the way students write it: 3x, -x, + 2x, - 5x."""
    if coef == 0:
        return ""
    body = (var if abs(coef) == 1 else f"{abs(coef)}{var}") if var else str(abs(coef))
    if first:
        return ("-" if coef < 0 else "") + body
    return (" - " if coef < 0 else " + ") + body


def side(*pairs) -> str:
    """Join terms like [(3,'x'), (-5,'')] into '3x - 5'. Empty side -> '0'."""
    out, first = "", True
    for coef, var in pairs:
        t = term(coef, var, first)
        if t:
            out += t
            first = False
    return out or "0"


def frac(v: Fraction) -> str:
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def nonzero(rng, lo=-9, hi=9):
    while True:
        n = rng.randint(lo, hi)
        if n:
            return n


def spacing(rng, line: str) -> str:
    """Students type with random spacing."""
    style = rng.choice(["as-is", "tight", "loose"])
    if style == "tight":
        return line.replace(" ", "")
    if style == "loose":
        return "  " + line.replace(" = ", "   =   ") + "  "
    return line


# ---------------------------------------------------------------- linear equations

def linear_case(rng):
    a, c = nonzero(rng), nonzero(rng)
    while a == c:
        c = nonzero(rng)
    b, d = rng.randint(-20, 20), rng.randint(-20, 20)
    k = a - c
    ans = Fraction(d - b, k)
    lines = [
        f"{side((a, 'x'), (b, ''))} = {side((c, 'x'), (d, ''))}",
        f"{side((k, 'x'), (b, ''))} = {d}",
        f"{side((k, 'x'))} = {d - b}",
        f"x = {frac(ans)}",
    ]
    return lines, (a, b, c, d, k, ans)


@pytest.mark.parametrize("seed", range(SEED_COUNT))
def test_linear_correct(seed):
    rng = random.Random(seed)
    lines, _ = linear_case(rng)
    lines = [spacing(rng, l) for l in lines]
    got = [r.ok for r in check_steps(lines)]
    assert got == [True] * 4, (lines, got, [r.hint for r in check_steps(lines)])


@pytest.mark.parametrize("seed", range(SEED_COUNT))
def test_linear_sign_mistake_caught(seed):
    rng = random.Random(seed)
    lines, (a, b, c, d, k, ans) = linear_case(rng)
    if b == 0:
        return
    lines[2] = f"{side((k, 'x'))} = {d + b}"  # kept the sign when moving b
    results = check_steps(lines)
    assert [r.ok for r in results][:3] == [True, True, False], (lines, [r.ok for r in results])
    assert "sign" in results[2].hint.lower(), (lines, results[2].hint)


@pytest.mark.parametrize("seed", range(SEED_COUNT))
def test_linear_division_mistake_caught(seed):
    rng = random.Random(seed)
    lines, (a, b, c, d, k, ans) = linear_case(rng)
    wrong = Fraction(d - b) * k  # multiplied instead of dividing
    if wrong == ans:
        return
    lines[3] = f"x = {frac(wrong)}"
    got = [r.ok for r in check_steps(lines)]
    assert got == [True, True, True, False], (lines, got)


@pytest.mark.parametrize("seed", range(SEED_COUNT))
def test_distribute(seed):
    rng = random.Random(seed)
    m, p, r = nonzero(rng, 2, 9) * rng.choice([1, -1]), nonzero(rng), rng.randint(-30, 30)
    right = [f"{m}(x {'-' if p < 0 else '+'} {abs(p)}) = {r}",
             f"{side((m, 'x'), (m * p, ''))} = {r}"]
    assert [x.ok for x in check_steps(right)] == [True, True], right
    wrong = [right[0], f"{side((m, 'x'), (p, ''))} = {r}"]  # only multiplied the x
    if m * p == p:
        return
    res = check_steps(wrong)
    assert [x.ok for x in res] == [True, False], wrong


# ---------------------------------------------------------------- quadratics

@pytest.mark.parametrize("seed", range(SEED_COUNT))
def test_quadratic(seed):
    rng = random.Random(seed)
    r1, r2 = rng.randint(-9, 9), rng.randint(-9, 9)
    s, p = r1 + r2, r1 * r2
    std = f"{side((1, 'x^2'), (-s, 'x'), (p, ''))} = 0"
    fact = f"(x {'-' if r1 >= 0 else '+'} {abs(r1)})(x {'-' if r2 >= 0 else '+'} {abs(r2)}) = 0"
    roots = sorted({r1, r2})
    answer = " or ".join(f"x = {v}" for v in roots)
    got = [r.ok for r in check_steps([std, fact, answer])]
    assert got == [True, True, True], ([std, fact, answer], got)

    # one root only: correct but incomplete (when there are two)
    if len(roots) == 2:
        res = check_steps([std, fact, f"x = {roots[0]}"])
        assert res[2].ok is True and "more than one" in res[2].hint, res

    # a wrong root must be caught
    bad = roots[-1] + rng.randint(1, 5)
    res = check_steps([std, fact, f"x = {roots[0]} or x = {bad}"])
    assert res[2].ok is False, ([std, fact], bad, [r.ok for r in res])


# ---------------------------------------------------------------- inequalities

@pytest.mark.parametrize("seed", range(SEED_COUNT))
def test_inequality_flip(seed):
    rng = random.Random(seed)
    a = -nonzero(rng, 1, 9)  # negative coefficient
    b, c = rng.randint(-20, 20), rng.randint(-20, 20)
    op, flip = rng.choice([("<", ">"), (">", "<"), ("<=", ">="), (">=", "<=")])
    bound = frac(Fraction(c - b, a))
    right = [f"{side((a, 'x'), (b, ''))} {op} {c}", f"{side((a, 'x'))} {op} {c - b}", f"x {flip} {bound}"]
    assert [r.ok for r in check_steps(right)] == [True, True, True], right
    wrong = right[:2] + [f"x {op} {bound}"]
    res = check_steps(wrong)
    assert [r.ok for r in res] == [True, True, False], wrong
    assert "flip" in res[2].hint.lower(), res[2].hint


# ---------------------------------------------------------------- expressions

@pytest.mark.parametrize("seed", range(SEED_COUNT))
def test_expand(seed):
    rng = random.Random(seed)
    p, q = nonzero(rng), nonzero(rng)
    start = f"(x {'-' if p < 0 else '+'} {abs(p)})(x {'-' if q < 0 else '+'} {abs(q)})"
    right = side((1, "x^2"), (p + q, "x"), (p * q, ""))
    assert [r.ok for r in check_steps([start, right])] == [True, True], (start, right)
    wrong = side((1, "x^2"), (p * q, ""))  # forgot the middle term
    if p + q != 0:
        assert [r.ok for r in check_steps([start, wrong])] == [True, False], (start, wrong)


# ---------------------------------------------------------------- junk never crashes or hangs

ALPHABET = string.ascii_letters + string.digits + " +-*/^()=<>.,|±√²½≤≥?!@#$%&_[]{}'\"\\\t"


@pytest.mark.parametrize("seed", range(SEED_COUNT))
def test_random_junk(seed):
    rng = random.Random(seed)
    lines = ["".join(rng.choice(ALPHABET) for _ in range(rng.randint(0, 40))) for _ in range(rng.randint(1, 5))]
    start = time.time()
    results = check_steps(lines)
    assert time.time() - start < 3, lines
    assert len(results) == len([l for l in lines if l.strip()])


def test_long_input_is_fast():
    lines = ["2x + 5 = 11", "2x = 6", "x = 3"] * 25
    start = time.time()
    check_steps(lines)
    assert time.time() - start < 5


def test_windows_line_endings_and_tabs():
    text = "2x + 5 = 11\r\n2x = 6\r\n\tx = 3\t"
    assert [r.ok for r in check_steps(text.splitlines())] == [True, True, True]
