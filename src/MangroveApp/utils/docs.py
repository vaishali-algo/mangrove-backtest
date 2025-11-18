"""Functions to generate documentation outlines, source code, and schemas for Python modules and data structures."""

import inspect
from typing import get_type_hints, Any
import json

import pandas as pd


def generate_outline(module) -> tuple[str, dict[str, object]]:
    """
    Generate an outline of a Python module, including global variables, class definitions,
    and function definitions with their docstrings, parameter types, and return types.

    Args:
        module: The Python module to analyze.

    Returns:
        tuple: A tuple containing:
            - str: A formatted string representing the module's outline.
            - dict: A dictionary mapping object names to their corresponding objects.
    """
    outline = []
    objects = {}

    # Inspect global variables
    for name, value in vars(module).items():
        if not (
            name.startswith("_")
            or inspect.ismodule(value)
            or inspect.isclass(value)
            or inspect.isfunction(value)
        ):
            outline.append(f"Global Variable: {name} = {repr(value)}")
            objects[name] = value

    # Inspect classes
    for name, obj in inspect.getmembers(module, inspect.isclass):
        if obj.__module__ == module.__name__:
            outline.append(f"\nClass: {name}")
            objects[name] = obj
            if obj.__doc__:
                outline.append(f"  Docstring: {obj.__doc__.strip()}")
            for method_name, method in inspect.getmembers(obj, inspect.isfunction):
                if method.__module__ == module.__name__:
                    outline.append(f"  Method: {method_name}")
                    if method.__doc__:
                        outline.append(f"    Docstring: {method.__doc__.strip()}")
                    type_hints = get_type_hints(method)
                    params = (
                        ", ".join(
                            f"{param}: {ptype}"
                            for param, ptype in type_hints.items()
                            if param != "return"
                        )
                        if type_hints
                        else ", ".join(inspect.signature(method).parameters)
                    )
                    return_type = (
                        type_hints.get("return", "None") if type_hints else "None"
                    )
                    outline.append(f"    Signature: ({params}) -> {return_type}")

            # Include class methods and @property methods
            for method_name, method in inspect.getmembers(obj):
                if inspect.ismethod(method) or isinstance(method, property):
                    outline.append(
                        f"  {'Class Method' if inspect.ismethod(method) else 'Property'}: {method_name}"
                    )
                    if method.__doc__:
                        outline.append(f"    Docstring: {method.__doc__.strip()}")
                    try:
                        type_hints = get_type_hints(method)
                        params = (
                            ", ".join(
                                f"{param}: {ptype}"
                                for param, ptype in type_hints.items()
                                if param != "return"
                            )
                            if type_hints
                            else ", ".join(inspect.signature(method).parameters)
                        )
                        return_type = (
                            type_hints.get("return", "None") if type_hints else "None"
                        )
                        outline.append(f"    Signature: ({params}) -> {return_type}")
                    except (TypeError, ValueError):
                        outline.append("    Signature: Unable to determine")

    # Inspect functions
    for name, obj in inspect.getmembers(module, inspect.isfunction):
        if obj.__module__ == module.__name__:
            outline.append(f"\nFunction: {name}")
            objects[name] = obj
            if obj.__doc__:
                outline.append(f"  Docstring: {obj.__doc__.strip()}")
            try:
                type_hints = get_type_hints(obj)
                params = (
                    ", ".join(
                        f"{param}: {ptype}"
                        for param, ptype in type_hints.items()
                        if param != "return"
                    )
                    if type_hints
                    else ", ".join(inspect.signature(obj).parameters)
                )
                return_type = type_hints.get("return", "None") if type_hints else "None"
                outline.append(f"  Signature: ({params}) -> {return_type}")
            except (TypeError, ValueError):
                outline.append("  Signature: Unable to determine")

    return "\n".join(outline), objects


def generate_source(module) -> str:
    """
    Generate the entire source code of a Python module by reading its file.

    Args:
        module: The Python module to analyze.

    Returns:
        str: The source code of the module.
    """
    try:
        source_file = inspect.getfile(module)
        with open(source_file, "r", encoding="utf-8") as file:
            return file.read()
    except (TypeError, OSError) as e:
        raise ValueError(f"Unable to read source for module {module.__name__}: {e}")


def get_type(value: Any):
    """Infer the type of a value for schema generation"""
    if isinstance(value, dict):
        return "object"
    elif isinstance(value, list):
        return "array"
    elif isinstance(value, str):
        return "string"
    elif isinstance(value, (int, float)):
        return "number"
    elif isinstance(value, bool):
        return "boolean"
    else:
        return "null"


def generate_json_schema(json_dict: dict) -> str:
    """Generate a schema for a JSON object (incliuding nested objects and their types).

    This function generates a JSON schema that describes the structure of the provided JSON object.
    The schema includes the types of each field, including nested objects and arrays.

    Args:
        json_dict (dict): The JSON object read into a dictionary

    Returns:
        str: The JSON schema as a string.
    """

    def build_schema(d):
        schema = {"type": "object", "properties": {}}
        for key, value in d.items():
            schema["properties"][key] = {"type": get_type(value)}
            if isinstance(value, dict):
                schema["properties"][key].update(build_schema(value))
            elif isinstance(value, list) and value:
                schema["properties"][key]["items"] = {"type": get_type(value[0])}
        return schema

    return json.dumps(build_schema(json_dict), indent=2)


def generate_table_schema(table: pd.DataFrame) -> str:
    """Generate a schema for a pandas DataFrame.

    This function generates a JSON schema that describes the structure of the provided DataFrame,
    including the types of each column.

    Args:
        table (pd.DataFrame): The DataFrame to analyze.

    Returns:
        str: The JSON schema as a string.
    """
    schema = {
        "type": "object",
        "properties": {
            col: {"type": get_type(table[col].dtype)} for col in table.columns
        },
    }
    return json.dumps(schema, indent=2)
