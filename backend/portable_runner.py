"""Bounded Python practice for runtimes without subprocess support.

Keep the local subprocess runner. Cloudflare uses this instrumented version of
the same validated beginner subset; no learner code receives platform bindings.
"""
import ast
import builtins
import operator

from backend.safe_runner import validate


class PracticeLimitError(Exception):
    pass


def run(code: str) -> tuple[bool, str]:
    issue = validate(code)
    if issue:
        return False, issue
    remaining = 10_000
    output = []
    output_size = 0

    def tick():
        nonlocal remaining
        remaining -= 1
        if remaining < 0:
            raise PracticeLimitError("Execution stopped at the practice step limit. Simplify the loop or recursion.")

    def bounded(value):
        if isinstance(value, (str, list, tuple, dict)) and len(value) > 8_000:
            raise PracticeLimitError("Practice values must contain at most 8,000 items or characters.")
        if isinstance(value, (int, float)) and abs(value) > 10**15:
            raise PracticeLimitError("The numeric result is too large for beginner practice.")
        return value

    operations = {"Add": operator.add, "Sub": operator.sub, "Mult": operator.mul,
                  "Div": operator.truediv, "FloorDiv": operator.floordiv,
                  "Mod": operator.mod, "Pow": operator.pow}

    def binary(kind, left, right):
        tick()
        if kind == "Mult":
            sequence, count = (left, right) if isinstance(left, (str, list, tuple)) else (right, left)
            if isinstance(sequence, (str, list, tuple)) and isinstance(count, int) and len(sequence) * max(count, 0) > 8_000:
                raise PracticeLimitError("Repeated practice values would be too large.")
        if kind == "Add" and isinstance(left, (str, list, tuple)) and isinstance(right, type(left)) and len(left) + len(right) > 8_000:
            raise PracticeLimitError("Combined practice values would be too large.")
        if kind == "Mod" and isinstance(left, str):
            raise PracticeLimitError("Use print values instead of percent-formatting in this practice runner.")
        return bounded(operations[kind](left, right))

    def safe_print(*values, sep=" ", end="\n"):
        nonlocal output_size
        value = sep.join(str(item) for item in values) + end
        output_size += len(value)
        if output_size > 8_000:
            raise PracticeLimitError("Output limit reached (8,000 characters). Reduce what you print.")
        output.append(value)

    def safe_range(*values):
        result = range(*values)
        if len(result) > 1_000:
            raise PracticeLimitError("Loop limit reached (1,000 iterations). Use a smaller practice example.")
        return result

    def wrapped(function):
        def call(*args, **kwargs):
            tick()
            return bounded(function(*args, **kwargs))
        return call

    class Instrument(ast.NodeTransformer):
        def visit_BinOp(self, node):
            self.generic_visit(node)
            return ast.copy_location(ast.Call(func=ast.Name(id="_academy_binary", ctx=ast.Load()),
                args=[ast.Constant(type(node.op).__name__), node.left, node.right], keywords=[]), node)

        def generic_visit(self, node):
            node = super().generic_visit(node)
            # Every executable statement gets a budget check. This also bounds
            # nested loops and recursive function bodies without threads/signals.
            for field in ("body", "orelse"):
                values = getattr(node, field, None)
                if isinstance(values, list) and values and all(isinstance(item, ast.stmt) for item in values):
                    checked = []
                    for statement in values:
                        check = ast.Expr(ast.Call(func=ast.Name(id="_academy_tick", ctx=ast.Load()), args=[], keywords=[]))
                        checked.extend([ast.copy_location(check, statement), statement])
                    setattr(node, field, checked)
            return node

    safe = {name: wrapped(getattr(builtins, name)) for name in ("len", "sum", "min", "max", "round", "sorted")}
    safe.update(print=safe_print, range=safe_range)
    namespace = {"__builtins__": safe, "_academy_tick": tick, "_academy_binary": binary}
    try:
        tree = ast.fix_missing_locations(Instrument().visit(ast.parse(code)))
        exec(compile(tree, "<academy-practice>", "exec"), namespace, namespace)
        return True, "".join(output).strip()
    except Exception as error:
        return False, str(error)
