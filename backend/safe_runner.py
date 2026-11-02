"""Constrained execution for beginner Python exercises.

This is intentionally not a general Python shell. It only permits a small AST subset,
runs in a new process with a temporary working directory, and has a strict timeout.
That allows real code practice while protecting Academy files from normal exercise code.
"""
import ast
import subprocess
import sys
import tempfile

MAX_SOURCE_BYTES = 4_000
MAX_AST_NODES = 200
MAX_AST_DEPTH = 30
MAX_LITERAL_INTEGER = 1_000_000
MAX_RANGE_ITEMS = 1_000
MAX_OUTPUT_CHARS = 8_000
MAX_TIMEOUT_SECONDS = 3
ALLOWED_NODES = {
    ast.Module, ast.Assign, ast.Expr, ast.Name, ast.Store, ast.Load, ast.Constant,
    ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
    ast.UnaryOp, ast.USub, ast.UAdd, ast.Call, ast.Compare, ast.Eq, ast.NotEq,
    ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.If, ast.IfExp, ast.For, ast.List, ast.Tuple,
    ast.Dict, ast.Subscript, ast.Slice, ast.And, ast.Or, ast.BoolOp, ast.keyword,
    ast.FunctionDef, ast.arguments, ast.arg, ast.Return,
}
ALLOWED_CALLS = {"print", "range", "len", "sum", "min", "max", "round", "sorted"}


def validate(code: str) -> str | None:
    if len(code.encode("utf-8")) > MAX_SOURCE_BYTES:
        return "Code is too long for this exercise (maximum 4,000 bytes)."
    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError as error:
        return f"SyntaxError on line {error.lineno}: {error.msg}"
    nodes = list(ast.walk(tree))
    defined_functions = {node.name for node in nodes if isinstance(node, ast.FunctionDef)}
    if len(nodes) > MAX_AST_NODES:
        return "This solution is too structurally complex for the beginner practice runner."
    def depth(node: ast.AST) -> int:
        children = list(ast.iter_child_nodes(node))
        return 1 + max((depth(child) for child in children), default=0)
    if depth(tree) > MAX_AST_DEPTH:
        return "This solution is too deeply nested for the beginner practice runner."
    for node in nodes:
        if type(node) not in ALLOWED_NODES:
            return f"{type(node).__name__} is not available in this safe exercise runner."
        if isinstance(node, ast.Name) and node.id.startswith("__"):
            return "Special Python names are not allowed."
        if isinstance(node, ast.Constant) and isinstance(node.value, int) and abs(node.value) > MAX_LITERAL_INTEGER:
            return "Numeric literals must be no larger than 1,000,000 in this exercise runner."
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) > 1_000:
            return "String literals must be 1,000 characters or fewer in this exercise runner."
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            if not (isinstance(node.left, ast.Constant) and isinstance(node.right, ast.Constant)):
                return "Dynamic exponentiation is unavailable in the constrained beginner runner."
            if node.right.value > 10:
                return "Exponents above 10 are not available in this beginner exercise runner."
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult) and (isinstance(node.left, ast.Constant) and isinstance(node.left.value, str) or isinstance(node.right, ast.Constant) and isinstance(node.right.value, str)):
            string_node = node.left if isinstance(node.left, ast.Constant) and isinstance(node.left.value, str) else node.right
            count_node = node.right if string_node is node.left else node.left
            if not isinstance(count_node, ast.Constant):
                return "Dynamic string repetition is unavailable in the constrained beginner runner."
            if count_node.value > 1_000:
                return "Large repeated strings are not available in this beginner exercise runner."
        if isinstance(node, ast.Call) and (not isinstance(node.func, ast.Name) or node.func.id not in ALLOWED_CALLS | defined_functions):
            return "Only basic built-in functions are available in this exercise."
    return None


def run(code: str, timeout_seconds: int = MAX_TIMEOUT_SECONDS) -> tuple[bool, str]:
    issue = validate(code)
    if issue:
        return False, issue
    timeout_seconds = min(max(timeout_seconds, 1), MAX_TIMEOUT_SECONDS)
    wrapper = """
import builtins
import sys

MAX_OUTPUT = %d
MAX_RANGE = %d
class AcademyLimitError(Exception): pass
class Output:
    def __init__(self): self.parts = []; self.size = 0
    def write(self, value):
        value = str(value)
        if self.size + len(value) > MAX_OUTPUT: raise AcademyLimitError('Output limit reached (8,000 characters). Reduce what you print.')
        self.parts.append(value); self.size += len(value)
    def value(self): return ''.join(self.parts)
output = Output()
def safe_print(*values, sep=' ', end='\\n'):
    output.write(sep.join(str(value) for value in values) + end)
def safe_range(*values):
    sequence = builtins.range(*values)
    if len(sequence) > MAX_RANGE: raise AcademyLimitError('Loop limit reached (1,000 iterations). Use a smaller practice example.')
    return sequence
SAFE = {'print': safe_print, 'range': safe_range, 'len': builtins.len, 'sum': builtins.sum,
        'min': builtins.min, 'max': builtins.max, 'round': builtins.round, 'sorted': builtins.sorted}
try:
    namespace = {'__builtins__': SAFE}
    exec(compile(%r, '<learner-code>', 'exec'), namespace, namespace)
except Exception as error:
    sys.stdout.write('ACADEMY_ERROR:' + str(error))
    sys.exit(1)
sys.stdout.write(output.value())
""" % (MAX_OUTPUT_CHARS, MAX_RANGE_ITEMS, code)
    with tempfile.TemporaryDirectory(prefix="academy-exercise-") as directory:
        try:
            result = subprocess.run(
                [sys.executable, "-I", "-c", wrapper], cwd=directory, input="", text=True,
                capture_output=True, timeout=timeout_seconds, env={"PYTHONIOENCODING": "utf-8"},
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except subprocess.TimeoutExpired:
            return False, "Execution stopped after 3 seconds. Check for an infinite loop."
    output = (result.stdout + result.stderr).strip()
    if output.startswith("ACADEMY_ERROR:"):
        return False, output.removeprefix("ACADEMY_ERROR:")
    return result.returncode == 0, output
