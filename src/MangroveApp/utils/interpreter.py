"""Implements a code interpreter that can extract python code and run it inside a sandbox."""

import re
import ast
import io
import contextlib
import tempfile
import os
import builtins


class SecurityException(Exception):
    pass


class CodeFencesError(Exception):
    pass


def run_code(
    code: str,
    allowed_imports: list[str] = None,
    forbidden_imports: list[str] = (),
    safe_dir: str = None,
    local_vars: dict = {},
):
    """
    Executes Python code provided as a string, enclosed inside code fences.

    :param code: The string containing the Python code inside code fences.
    :param allowed_imports: List of allowed import libraries. If None, all imports are allowed.
    :param forbidden_imports: List of forbidden import libraries. If None, no imports are restricted.
    :param safe_dir: The directory within which the code is allowed to perform file operations.
    :param: local_cars: A dictionary of variables available locally to the code.
    :return: A dictionary with 'output', 'stdout', 'stderr', and 'globals'. "globals" contains global variables.
    """
    code_match = re.search(r"```(?:python)?\s*(.*?)\s*```", code, re.DOTALL)
    if not code_match:
        raise CodeFencesError("No code found inside the code fences (` ` `).")

    extracted_code = code_match.group(1).strip()
    imported_libs = detect_imported_libraries(extracted_code)

    forbidden_imports = set(
        forbidden_imports
        + ("builtins", "shellx", "multiprocessing", "os", "sys", "ast")
    )
    if forbidden := imported_libs.intersection(forbidden_imports):
        raise ValueError(f"Forbidden import detected: {forbidden}")

    if allowed_imports is not None:
        if forbidden := imported_libs.difference(set(allowed_imports)):
            raise ValueError(f"Forbidden import detected: {forbidden}")

    stdout = io.StringIO()
    stderr = io.StringIO()
    output = ""

    # Ensure safe_dir is provided or create a temporary directory
    if safe_dir is None:
        safe_dir = tempfile.mkdtemp()

    def secure_open(file, mode="r", *args, **kwargs):
        if not os.path.abspath(file).startswith(os.path.abspath(safe_dir)):
            raise SecurityException(f"File operation out of safe directory: {file}")
        return open(file, mode, *args, **kwargs)

    safe_builtins = {
        "abs": builtins.abs,
        "all": builtins.all,
        "any": builtins.any,
        "bin": builtins.bin,
        "bool": builtins.bool,
        "bytearray": builtins.bytearray,
        "bytes": builtins.bytes,
        "callable": builtins.callable,
        "chr": builtins.chr,
        "complex": builtins.complex,
        "dict": builtins.dict,
        "divmod": builtins.divmod,
        "enumerate": builtins.enumerate,
        "filter": builtins.filter,
        "float": builtins.float,
        "format": builtins.format,
        "frozenset": builtins.frozenset,
        "getattr": builtins.getattr,
        "hasattr": builtins.hasattr,
        "hash": builtins.hash,
        "hex": builtins.hex,
        "id": builtins.id,
        "int": builtins.int,
        "isinstance": builtins.isinstance,
        "issubclass": builtins.issubclass,
        "iter": builtins.iter,
        "len": builtins.len,  # builtins.len,
        "list": builtins.list,
        "map": builtins.map,
        "max": builtins.max,
        "min": builtins.min,
        "next": builtins.next,
        "object": builtins.object,
        "oct": builtins.oct,
        "ord": builtins.ord,
        "pow": builtins.pow,
        "print": builtins.print,
        "property": builtins.property,
        "range": builtins.range,
        "repr": builtins.repr,
        "reversed": builtins.reversed,
        "round": builtins.round,
        "set": builtins.set,
        "slice": builtins.slice,
        "sorted": builtins.sorted,
        "str": builtins.str,
        "sum": builtins.sum,
        "tuple": builtins.tuple,
        "zip": builtins.zip,
        "zip": builtins.zip,
        "open": secure_open,  # Custom secure open function
        "__import__": (
            __import__ if allowed_imports is not False else ""
        ),  # for importing
    }
    # do not overwrite default globals
    local_vars = {k: v for k, v in local_vars.items() if k not in safe_builtins}
    exec_globals = {
        "__builtins__": safe_builtins,  # TODO: Find a way to use `builtins` module. That crashes Jupyter kernel, however.
        **local_vars,  # See here https://stackoverflow.com/a/29979677 for why locals are added to globals
    }

    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        try:
            exec(extracted_code, exec_globals)
        except SecurityException as se:
            output += str(se)
        except Exception as e:
            output += str(e)
        finally:
            # Restore the original built-in functions
            # builtins.open = original_open
            # os.path.exists = original_os_path_exists
            pass

    result = {
        "output": output,
        "stdout": stdout.getvalue(),
        "stderr": stderr.getvalue(),
        "globals": {k: v for k, v in exec_globals.items() if k not in safe_builtins},
    }

    stdout.close()
    stderr.close()

    return result


def detect_imported_libraries(script) -> set:
    """
    Detect if the specified libraries are imported in the given Python script.

    Args:
    - script (str): The Python code/script to be analyzed.
    - libraries (list): A list of library names (strings) to detect in the script.

    Returns:
    - A set of imported library names
    """
    # Parse the script into an AST (Abstract Syntax Tree)
    tree = ast.parse(script)

    # To track which libraries have been imported
    imported_libraries = set()

    # Check for all Import and FromImport nodes in the AST
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            # Handling `import x, y, z`
            for alias in node.names:
                imported_libraries.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            # Handling `from x import y`
            imported_libraries.add(node.module)
        elif isinstance(node, ast.Assign):
            # Handle `x = __import__('x')` cases
            if (
                isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Name)
                and node.value.func.id == "__import__"
            ):
                if isinstance(node.value.args[0], ast.Str):
                    imported_libraries.add(node.value.args[0].s)

    return imported_libraries
