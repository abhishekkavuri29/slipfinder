"""StepCheck's math checker.

Takes a student's work as a list of lines (like "2x + 5 = 11") and finds the
first line that does not follow from the line before it. Uses SymPy, so the
checking is real math, not a guess.

How it decides if a step is correct:
  * Equations and inequalities: both lines must have exactly the same solutions.
  * Expressions: both lines must simplify to the same thing.

Safety: typed text is never run as code. Every line must pass a strict
allow-list (digits, single letters, + - * / ^ ( ) = < > and a few math
function names) before SymPy reads it.
"""

import re
import string
from dataclasses import dataclass, field

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    rationalize,
    standard_transformations,
)

TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor, rationalize)

# ---------------------------------------------------------------- hints (never contain the answer)
SIGN_HINT = "Check your signs. When you move a number to the other side, does it become + or −?"
DIVIDE_HINT = "Check your division. Did you divide BOTH sides by the same number?"
DISTRIBUTE_HINT = "Check the parentheses. Did you multiply the number outside by EVERY term inside?"
PLUG_IN_HINT = "Try plugging your answer back into the line above. Does it make it true?"
EXPRESSION_HINT = "This doesn't simplify to the line before it. Check each term carefully."
ARITHMETIC_HINT = "This isn't true. Check your arithmetic."
FLIP_HINT = "Check the inequality sign. When you multiply or divide by a NEGATIVE number, flip < and >."
INEQ_HINT = "Pick a number from your answer and try it in the line above. Does it work?"
KIND_CHANGE_HINT = "This line switched between an equation (=) and an inequality (<, >). Keep the same kind of sign."
EXTRANEOUS_HINT = ("At least one of these answers doesn't work in the original problem. "
                   "Plug each one into the first line to check.")
MISSING_EQUALS_HINT = "This line is missing its = sign. Write both sides of the equation."
GENERAL_HINT = ("This line isn't equal to the one before it. "
                "Whatever you do to one side, do the same to the other side.")
UNREADABLE_HINT = "I couldn't read this line. Check how it's written."
WORDS_HINT = "Type only math on each line (no words)."
TOO_BIG_HINT = "These numbers are too big for StepCheck to work with."
TOO_HARD_HINT = "This step is too advanced for StepCheck to check yet."
SYSTEM_HINT = "StepCheck can only check one equation at a time, so it can't check systems of equations yet."


class CannotCheck(Exception):
    """The math is valid but StepCheck can't check it. The message is shown to the student."""


class Unreadable(Exception):
    """The line isn't math StepCheck understands. The message is shown to the student."""


@dataclass
class StepResult:
    line: str
    ok: bool | None  # True = correct, False = wrong, None = not checked
    hint: str = ""


@dataclass
class Line:
    text: str                       # what the student typed
    norm: str                       # cleaned-up version
    kind: str                       # "cond" (equations/inequalities), "expr", or "set"
    parts: list = field(default_factory=list)
    mode: str = "or"                # how parts combine: "or" = union, "and" = both must hold
    value: object = None            # for kind "set": the solution set it states

    @property
    def symbols(self):
        return set().union(*(p.free_symbols for p in self.parts)) if self.parts else set()

    @property
    def has_inequality(self):
        return any(not isinstance(p, sp.Equality) for p in self.parts)


# ---------------------------------------------------------------- safe reading

LETTERS = {c: sp.Symbol(c) for c in string.ascii_letters}
FUNCTIONS = {
    "sqrt": sp.sqrt, "abs": sp.Abs, "ln": sp.log, "log": lambda x, **kw: sp.log(x, 10),  # base 10, as in school
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "pi": sp.pi,
}
LOCALS = {**LETTERS, **FUNCTIONS}
# Only the number/symbol builders SymPy's parser needs. No Python builtins at all.
GLOBALS = {"Integer": sp.Integer, "Float": sp.Float, "Rational": sp.Rational,
           "Symbol": sp.Symbol, "Add": sp.Add, "Mul": sp.Mul, "Pow": sp.Pow,
           "__builtins__": {}}

ALLOWED_CHARS = re.compile(r"^[0-9A-Za-z\s+\-*/^().=<>,±]*$")
# Two-letter English words that would otherwise be read as two variables multiplied.
SHORT_WORDS = {"so", "is", "it", "of", "to", "in", "on", "if", "as", "at", "by", "we", "be", "do", "no", "my"}
FILLER_WORDS =r"^(so|therefore|thus|hence|then|answer|ans|solve|solution|check)\b\s*:?\s*"
SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
UNICODE = {
    "−": "-", "–": "-", "—": "-", "×": "*", "⋅": "*", "∙": "*", "·": "*", "÷": "/",
    "≤": "<=", "≥": ">=", "≈": "=", "**": "^", "+/-": "±", "+-": "±",
    "½": "(1/2)", "⅓": "(1/3)", "⅔": "(2/3)", "¼": "(1/4)", "¾": "(3/4)",
    "[": "(", "]": ")", "{": "(", "}": ")", "✓": "", "✔": "", "∴": "",
}
EMPTY_WORDS = r"(no( real)? solutions?|none|∅|\(\s*\))"
ALL_WORDS = r"(all real numbers|all reals|infinitely many solutions|every number|any number)"


def normalize(raw: str) -> str:
    """Turn the many ways students type math into one standard form."""
    t = raw.strip()
    for old, new in UNICODE.items():
        t = t.replace(old, new)
    # Superscript powers: x² -> x^2
    t = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+", lambda m: "^" + m.group().translate(SUPERSCRIPTS), t)
    # Square roots: √(x+3) -> sqrt(x+3), √2 -> sqrt(2), √x -> sqrt(x)
    t = re.sub(r"√\s*\(", "sqrt(", t)
    t = re.sub(r"√\s*([0-9.]+|[A-Za-z])", r"sqrt(\1)", t)
    # Absolute value bars: |x - 3| -> abs(x - 3)
    t = re.sub(r"\|([^|]+)\|", r"abs(\1)", t)
    # Leading words like "so", "Answer:", "Solve:"
    t = re.sub(FILLER_WORDS, "", t, flags=re.IGNORECASE)
    # Thousands separators: 1,000 -> 1000
    t = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", t)
    # Trailing periods and "..." (as in 0.333...)
    t = t.rstrip(". ")
    t = re.sub(r"\b(OR|Or)\b", "or", t)
    t = re.sub(r"\b(AND|And)\b", "and", t)
    # "2x" -> "2*x" (also stops Python reading "2j" as a complex number)
    t = re.sub(r"(\d)\s*(?=[A-Za-z(])(?!(?:or|and)\b)", r"\1*", t)
    return t.strip()


def _check_safe(text: str):
    """Allow-list check. Anything that isn't plain math is rejected before parsing."""
    if not ALLOWED_CHARS.match(text):
        raise Unreadable(UNREADABLE_HINT)
    if re.search(r"\.(?!\d)", text):  # dots only inside numbers like 1.5 or .5
        raise Unreadable(UNREADABLE_HINT)
    for word in re.findall(r"[A-Za-z]+", text):
        if (len(word) >= 3 and word not in FUNCTIONS) or word.lower() in SHORT_WORDS:
            raise Unreadable(WORDS_HINT)
    if any(len(d) > 15 for d in re.findall(r"\d+", text)):
        raise Unreadable(TOO_BIG_HINT)


def _too_big(expr) -> bool:
    """Catch things like 9^9^9 BEFORE SymPy tries to compute them (it would freeze)."""
    for node in sp.preorder_traversal(expr):
        if isinstance(node, sp.Pow):
            base, exp = node.args
            if any(isinstance(n, sp.Pow) for n in sp.preorder_traversal(exp)) and exp.is_number:
                return True
            if exp.is_Number and abs(exp) > 200 and base.is_number:
                return True
    return False


def _parse_expr(text: str):
    if not text.strip():
        raise Unreadable(UNREADABLE_HINT)
    _check_safe(text)
    local = dict(LOCALS)
    if re.search(r"(?<![A-Za-z])e\s*\^", text):  # "e^2" means Euler's number e ≈ 2.718
        local["e"] = sp.E
    try:
        raw = parse_expr(text, local_dict=dict(local), global_dict=dict(GLOBALS),
                         transformations=TRANSFORMS, evaluate=False)
        if _too_big(raw):
            raise Unreadable(TOO_BIG_HINT)
        return parse_expr(text, local_dict=dict(local), global_dict=dict(GLOBALS),
                          transformations=TRANSFORMS, evaluate=True)
    except Unreadable:
        raise
    except Exception as exc:
        raise Unreadable(UNREADABLE_HINT) from exc


REL_OPS = {"<=": sp.LessThan, ">=": sp.GreaterThan, "<": sp.StrictLessThan,
           ">": sp.StrictGreaterThan, "=": sp.Eq}
REL_SPLIT = re.compile(r"(<=|>=|<|>|=)")


def _parse_condition(piece: str) -> list:
    """'2x + 1 = 7' -> [Eq]; '-3 < 2x + 1 < 7' -> [Lt, Lt] (both must hold)."""
    tokens = REL_SPLIT.split(piece)
    sides, ops = tokens[0::2], tokens[1::2]
    if not ops or len(ops) > 2 or (len(ops) == 2 and "=" in ops):
        raise Unreadable(UNREADABLE_HINT)
    exprs = [_parse_expr(s) for s in sides]
    return [REL_OPS[op](exprs[i], exprs[i + 1], evaluate=False) for i, op in enumerate(ops)]


def parse_line(raw: str) -> Line:
    """Turn one typed line into a Line. Raises Unreadable if it isn't math StepCheck understands."""
    norm = normalize(raw)
    if not norm:
        raise Unreadable(UNREADABLE_HINT)

    # Written-out answers: "no solution", "x = all real numbers"
    lowered = re.sub(r"^[a-z]\s*=\s*", "", norm.lower())
    if re.fullmatch(EMPTY_WORDS, lowered):
        return Line(raw, norm, "set", value=sp.S.EmptySet)
    if re.fullmatch(ALL_WORDS, lowered):
        return Line(raw, norm, "set", value=sp.S.Reals)

    if norm.startswith("=") and not REL_SPLIT.search(norm[1:]):
        return Line(raw, norm, "expr", [_parse_expr(norm[1:])])  # "= (x-3)(x+3)" continues the line above
    if not REL_SPLIT.search(norm):
        return Line(raw, norm, "expr", [_parse_expr(norm)])

    # Several answers: "x = 2 or x = 3", "x = 3, -3", "x > 2 and x < 5"
    # "and" joins inequalities ("x > 2 and x < 5"); for equations it just lists answers.
    mode = "and" if re.search(r"\band\b", norm) and re.search(r"[<>]", norm) else "or"
    pieces = [p.strip() for p in re.split(r"\bor\b|\band\b|,", norm) if p.strip()]

    # "x = 3 or -3": reuse "x =" for pieces that are just a value
    prefix = re.match(r"^\s*([A-Za-z])\s*=", pieces[0])
    pieces = [p if REL_SPLIT.search(p) or not prefix else f"{prefix.group(1)} = {p}" for p in pieces]

    # "x = ±3" -> "x = +3" or "x = -3"
    expanded = []
    for p in pieces:
        if p.count("±") > 1:
            raise Unreadable(UNREADABLE_HINT)
        expanded += [p.replace("±", "+"), p.replace("±", "-")] if "±" in p else [p]

    parts = []
    for p in expanded:
        conds = _parse_condition(p)
        if len(conds) == 2:  # compound inequality inside an "or" list
            if len(expanded) > 1:
                raise Unreadable(UNREADABLE_HINT)
            mode = "and"
        parts += conds
    return Line(raw, norm, "cond", parts, mode)


# ---------------------------------------------------------------- the math

def main_symbol(*lines: Line):
    syms = set().union(*(l.symbols for l in lines))
    return sorted(syms, key=str)[0] if syms else None


def solution_set(line: Line, sym):
    """Every real value of `sym` that makes the line true."""
    if line.kind == "set":
        return line.value
    sets = []
    for cond in line.parts:
        target = (cond.lhs - cond.rhs) if isinstance(cond, sp.Equality) else cond
        try:
            sols = sp.solveset(target, sym, domain=sp.S.Reals)
        except Exception as exc:
            raise CannotCheck(TOO_HARD_HINT) from exc
        if isinstance(sols, sp.ConditionSet):
            raise CannotCheck(TOO_HARD_HINT)
        sets.append(sols)
    return sp.Intersection(*sets) if line.mode == "and" else sp.Union(*sets)


def is_true(line: Line) -> bool:
    """For lines with no letters, like '2(3) + 5 = 11'."""
    results = []
    for cond in line.parts:
        if isinstance(cond, sp.Equality):
            results.append(sp.simplify(cond.lhs - cond.rhs) == 0)
        else:
            results.append(bool(cond.doit()))
    return all(results) if line.mode == "and" else any(results)


def is_answer(line: Line) -> bool:
    """True for final-answer lines like 'x = 3', '4 = x', 'x = 2 or x = 3'."""
    if line.kind == "set":
        return True
    return line.kind == "cond" and all(
        isinstance(p, sp.Equality) and (
            (isinstance(p.lhs, sp.Symbol) and p.rhs.is_number) or
            (isinstance(p.rhs, sp.Symbol) and p.lhs.is_number))
        for p in line.parts)


def _decimals(text: str) -> int:
    found = re.findall(r"\.(\d+)", text)
    return max((len(d) for d in found), default=-1)


def _rounded_match(answers, truth, places: int) -> bool:
    """True if every typed decimal answer is a correctly rounded true answer."""
    if places < 0 or not isinstance(answers, sp.FiniteSet) or not isinstance(truth, sp.FiniteSet):
        return False
    tol = 0.5 * 10 ** -places + 1e-9
    return all(any(abs(float(a) - float(t)) <= tol for t in truth) for a in answers)


def _scaled_copy(a: Line, b: Line) -> bool:
    """True if b is a multiplied by a nonzero number, e.g. 2sin(x) = 1 -> sin(x) = 1/2."""
    if len(a.parts) != 1 or len(b.parts) != 1 or a.has_inequality or b.has_inequality:
        return False
    ea, eb = a.parts[0], b.parts[0]
    try:
        ratio = sp.simplify((ea.lhs - ea.rhs) / (eb.lhs - eb.rhs))
    except Exception:
        return False
    return bool(ratio.is_number and ratio != 0 and ratio.is_finite)


def compare(a: Line, b: Line) -> str:
    """'same', 'rounded', 'partial', 'extra' (b added answers), or 'different'."""
    if a.kind == "expr" or b.kind == "expr":
        if a.kind != b.kind:
            raise CannotCheck(MISSING_EQUALS_HINT if b.kind == "expr" else UNREADABLE_HINT)
        try:
            return "same" if sp.simplify(a.parts[0] - b.parts[0]) == 0 else "different"
        except Exception as exc:
            raise CannotCheck(TOO_HARD_HINT) from exc

    syms = a.symbols | b.symbols
    if len(syms) >= 2:
        if a.symbols != b.symbols and b.kind != "set":
            raise CannotCheck(SYSTEM_HINT)
        sym = main_symbol(a, b)
        if solution_set(a, sym) == solution_set(b, sym):
            return "same"
        raise CannotCheck(SYSTEM_HINT)

    sym = main_symbol(a, b)
    try:
        sa, sb = solution_set(a, sym), solution_set(b, sym)
    except CannotCheck:
        if _scaled_copy(a, b):
            return "same"
        raise
    if sa == sb or (not sa.is_finite_set and not sb.is_finite_set and _scaled_copy(a, b)):
        return "same"
    if is_answer(b) and _rounded_match(sb, sa, _decimals(b.norm)):
        return "rounded"
    if sb != sp.S.EmptySet and sb.is_subset(sa) and sa.is_finite_set:
        return "partial"
    if sa.is_subset(sb) and sb.is_finite_set and sb != sp.S.EmptySet:
        return "extra"
    return "different"


# ---------------------------------------------------------------- hints

def _has_parentheses(text: str) -> bool:
    """True if the line has a number times parentheses, like 3(x - 2)."""
    return re.search(r"\d\s*\*?\s*\(", text) is not None


def make_hint(a: Line, b: Line) -> str:
    """A hint about what went wrong, without giving the answer."""
    if a.kind == "expr" or b.kind == "expr":
        return EXPRESSION_HINT
    if b.kind == "set" or a.kind == "set":
        return PLUG_IN_HINT
    if a.has_inequality != b.has_inequality:
        return KIND_CHANGE_HINT
    if b.has_inequality:
        return _inequality_hint(a, b)
    if len(b.parts) > 1 or len(a.parts) > 1:
        return PLUG_IN_HINT

    ea, eb = a.parts[0], b.parts[0]

    # Moved a number across the "=" but kept its sign (e.g. 2x+5=11 -> 2x=16).
    diff = sp.expand((eb.lhs - eb.rhs) - (ea.lhs - ea.rhs))
    terms = sp.Add.make_args(sp.expand(ea.lhs)) + sp.Add.make_args(sp.expand(ea.rhs))
    if diff.is_number and diff != 0 and any(t.is_number and abs(diff) == 2 * abs(t) for t in terms):
        return SIGN_HINT

    # Removed parentheses but didn't multiply every term (e.g. 3(x-2) -> 3x-2).
    if _has_parentheses(a.norm) and not _has_parentheses(b.norm):
        return DISTRIBUTE_HINT

    sym = main_symbol(a, b)
    if sym is not None:
        try:
            sa, sb = solution_set(a, sym), solution_set(b, sym)
        except CannotCheck:
            return GENERAL_HINT
        if isinstance(sa, sp.FiniteSet) and isinstance(sb, sp.FiniteSet) and len(sa) == 1 == len(sb):
            if next(iter(sb)) == -next(iter(sa)):
                return SIGN_HINT
        # A dividing step: "4x = 12" -> "x = ...", or "3x = 12 + 3" -> "x = ..."
        coeff = sp.expand(ea.lhs).coeff(sym)
        if eb.lhs == sym and coeff not in (0, 1) and not (sp.expand(ea.lhs) - coeff * sym).free_symbols:
            return DIVIDE_HINT
        if is_answer(b):
            return PLUG_IN_HINT
    return GENERAL_HINT


FLIPPED = {sp.StrictLessThan: sp.StrictGreaterThan, sp.StrictGreaterThan: sp.StrictLessThan,
           sp.LessThan: sp.GreaterThan, sp.GreaterThan: sp.LessThan}


def _inequality_hint(a: Line, b: Line) -> str:
    sym = main_symbol(a, b)
    if sym is not None and len(b.parts) == 1 and type(b.parts[0]) in FLIPPED:
        eb = b.parts[0]
        flip = Line(b.text, b.norm, "cond", [FLIPPED[type(eb)](eb.lhs, eb.rhs, evaluate=False)])
        try:
            if solution_set(flip, sym) == solution_set(a, sym):
                return FLIP_HINT
        except CannotCheck:
            pass
    return INEQ_HINT


# ---------------------------------------------------------------- main entry

def check_steps(lines: list[str]) -> list[StepResult]:
    """Check every line against the one before it. Stops marking after the first mistake."""
    lines = [l for l in lines if l.strip()]
    results: list[StepResult] = []
    ref: Line | None = None          # the line the next step is compared against
    original = None                  # solution set of the first equation (the real answers)
    squared = False                  # a step added fake answers (e.g. squaring both sides)
    found_answers = sp.S.EmptySet    # for answers given on separate lines
    prev_unreadable = False
    found_mistake = False

    def add(raw, ok, hint=""):
        results.append(StepResult(raw, ok, hint))

    for i, raw in enumerate(lines):
        try:
            current = parse_line(raw)
        except Unreadable as exc:
            add(raw, None, str(exc))
            ref, prev_unreadable = None, True
            continue

        if found_mistake:
            add(raw, None)
            continue

        try:
            # ---- Lines with no letters: just check if they're true ("2(3) + 5 = 11").
            if current.kind == "cond" and not current.symbols:
                ref_set = None
                if ref is not None and ref.kind == "cond" and ref.symbols:
                    ref_set = solution_set(ref, main_symbol(ref))
                truth = is_true(current)
                if not truth and ref_set == sp.S.EmptySet:
                    add(raw, True, "Right: this can never be true, so there's no solution.")
                elif truth and ref_set == sp.S.Reals:
                    add(raw, True, "Right: this is always true, so every number works.")
                elif truth:
                    add(raw, True, "Nice: checking your answer is a great habit!" if ref_set is not None else "")
                    if ref is None:
                        ref = current
                else:
                    add(raw, False, ARITHMETIC_HINT)
                    found_mistake = True
                continue

            # ---- The first line is the problem itself.
            if ref is None:
                if prev_unreadable:
                    add(raw, None, "Couldn't check this, because the line above couldn't be read.")
                else:
                    add(raw, True)
                ref, prev_unreadable, found_answers = current, False, sp.S.EmptySet
                if current.kind == "cond" and len(current.symbols) == 1:
                    original = solution_set(current, main_symbol(current))
                continue

            # ---- After a squaring step, judge final answers against the ORIGINAL problem.
            if squared and is_answer(current) and original is not None:
                answers = solution_set(current, main_symbol(current, ref))
                if answers == original:
                    add(raw, True, "Correct! You checked for fake answers.")
                elif answers.is_subset(original) and answers != sp.S.EmptySet:
                    add(raw, True, "Correct! But there's more than one answer.")
                else:
                    add(raw, False, EXTRANEOUS_HINT if original.is_subset(answers) else PLUG_IN_HINT)
                    found_mistake = True
                continue

            verdict = compare(ref, current)
        except CannotCheck as exc:
            add(raw, None, str(exc))
            ref, found_answers = current, sp.S.EmptySet
            continue

        if verdict == "same":
            add(raw, True)
            ref, found_answers = current, sp.S.EmptySet
        elif verdict == "rounded":
            add(raw, True, "Correct (rounded).")
        elif verdict == "partial":
            # Some (not all) answers. Keep comparing later lines to the full equation.
            sym = main_symbol(ref, current)
            found_answers = sp.Union(found_answers, solution_set(current, sym))
            if found_answers == solution_set(ref, sym):
                add(raw, True, "Correct! That's all the answers.")
            elif is_answer(current):
                add(raw, True, "Correct! But there's more than one answer. Can you find the others?")
            else:
                add(raw, True, "Careful: this step lost an answer. "
                               "Dividing both sides by something with x in it can do that.")
                ref = current
        elif verdict == "extra" and is_answer(current):
            add(raw, False, EXTRANEOUS_HINT)  # a final answer that doesn't work in the problem
            found_mistake = True
        elif verdict == "extra":
            add(raw, True, "This step is allowed, but it can create fake answers "
                           "(squaring both sides or cancelling can do that). "
                           "Check your final answers in the first line.")
            ref, squared = current, True
        else:
            add(raw, False, make_hint(ref, current))
            found_mistake = True

    return results
