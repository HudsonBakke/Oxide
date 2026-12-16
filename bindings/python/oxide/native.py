"""Typed native buffers and compiled numeric kernels for Python game code."""

from __future__ import annotations

import ast
import ctypes
from functools import update_wrapper
import inspect
import struct
import textwrap
from typing import Callable, Generic, Iterable, Iterator, TypeVar

from ._native import NativeBufferView, check, lib

T = TypeVar("T")


class NativeCompileError(SyntaxError):
    """Raised when a decorated function uses code outside Oxide's native subset."""


class Buffer(Generic[T]):
    """Fixed-size contiguous native data accessible from Python and ``@native`` kernels."""

    def __init__(self, element_type: type[T], count: int, values: Iterable[T] | None = None):
        if element_type is not float:
            raise TypeError("the initial native compiler supports Buffer(float, count)")
        if not isinstance(count, int) or count < 0:
            raise ValueError("Buffer count must be a non-negative integer")
        self.element_type = element_type
        self._storage = (ctypes.c_double * count)()
        if values is not None:
            materialized = list(values)
            if len(materialized) != count:
                raise ValueError("Buffer values must exactly match its count")
            for index, value in enumerate(materialized):
                self._storage[index] = float(value)

    def __len__(self) -> int:
        return len(self._storage)

    def __getitem__(self, index: int) -> T:
        return self._storage[index]

    def __setitem__(self, index: int, value: T) -> None:
        self._storage[index] = value

    def __iter__(self) -> Iterator[T]:
        return iter(self._storage)

    def _native_view(self) -> NativeBufferView:
        return NativeBufferView(ctypes.cast(self._storage, ctypes.c_void_p), len(self))


class _ParallelRange:
    def __init__(self, values: range):
        self.values = values

    def __iter__(self):
        return iter(self.values)


def parallel(values: range) -> _ParallelRange:
    """Marks a native loop as explicitly reorderable while retaining memory safety."""
    if not isinstance(values, range):
        raise TypeError("oxide.parallel currently requires a range")
    return _ParallelRange(values)


_PUSH_CONSTANT = 1
_PUSH_INDEX = 2
_PUSH_SCALAR = 3
_LOAD_BUFFER = 4
_ADD = 5
_SUBTRACT = 6
_MULTIPLY = 7
_DIVIDE = 8
_NEGATE = 9
_STORE_BUFFER = 10
_END = 255


class _Compiler:
    def __init__(self, function: Callable, arguments: tuple[object, ...]):
        self.function = function
        self.parameter_names = list(inspect.signature(function).parameters)
        if len(arguments) != len(self.parameter_names):
            self.fail(None, "native functions currently require positional arguments")
        self.buffers: dict[str, int] = {}
        self.scalars: dict[str, int] = {}
        for name, value in zip(self.parameter_names, arguments):
            if isinstance(value, Buffer):
                self.buffers[name] = len(self.buffers)
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                self.scalars[name] = len(self.scalars)
            else:
                self.fail(None, f"unsupported argument {name!r}; expected Buffer or numeric scalar")

        try:
            source_lines, self.source_start_line = inspect.getsourcelines(function)
            source = textwrap.dedent("".join(source_lines))
        except (OSError, TypeError) as error:
            raise NativeCompileError(f"cannot read source for {function.__qualname__}: {error}") from error
        module = ast.parse(source)
        definitions = [node for node in module.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
        if len(definitions) != 1 or isinstance(definitions[0], ast.AsyncFunctionDef):
            self.fail(None, "@oxide.native requires one synchronous function definition")
        self.definition = definitions[0]
        self.code = bytearray()
        self.loop_name = ""
        self.iteration_buffer = -1
        self.explicit_parallel = False

    def fail(self, node: ast.AST | None, message: str):
        line = getattr(node, "lineno", None)
        if line:
            line = self.source_start_line + line - 1
        location = f"{inspect.getsourcefile(self.function) or '<unknown>'}:{line}" if line else self.function.__qualname__
        raise NativeCompileError(f"{location}: {message}")

    def operand(self, value: int):
        self.code.extend(struct.pack("<H", value))

    def expression(self, node: ast.AST):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            self.code.append(_PUSH_CONSTANT)
            self.code.extend(struct.pack("<d", float(node.value)))
        elif isinstance(node, ast.Name) and node.id == self.loop_name:
            self.code.append(_PUSH_INDEX)
        elif isinstance(node, ast.Name) and node.id in self.scalars:
            self.code.append(_PUSH_SCALAR); self.operand(self.scalars[node.id])
        elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id in self.buffers:
            if not isinstance(node.slice, ast.Name) or node.slice.id != self.loop_name:
                self.fail(node, "native Buffer indices must be the current loop index")
            self.code.append(_LOAD_BUFFER); self.operand(self.buffers[node.value.id])
        elif isinstance(node, ast.BinOp) and type(node.op) in (ast.Add, ast.Sub, ast.Mult, ast.Div):
            self.expression(node.left); self.expression(node.right)
            self.code.append({ast.Add: _ADD, ast.Sub: _SUBTRACT, ast.Mult: _MULTIPLY, ast.Div: _DIVIDE}[type(node.op)])
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            self.expression(node.operand); self.code.append(_NEGATE)
        else:
            self.fail(node, f"unsupported native expression: {type(node).__name__}")

    def target(self, node: ast.AST) -> int:
        if not isinstance(node, ast.Subscript) or not isinstance(node.value, ast.Name) or node.value.id not in self.buffers:
            self.fail(node, "native assignments must target a Buffer")
        if not isinstance(node.slice, ast.Name) or node.slice.id != self.loop_name:
            self.fail(node, "native Buffer writes must use the current loop index")
        return self.buffers[node.value.id]

    def compile(self) -> tuple[bytes, int, bool]:
        body = self.definition.body
        if len(body) != 1 or not isinstance(body[0], ast.For):
            self.fail(self.definition, "the initial native subset requires one top-level for loop")
        loop = body[0]
        if loop.orelse:
            self.fail(loop.orelse[0], "native loops do not support an else block")
        if not isinstance(loop.target, ast.Name): self.fail(loop.target, "loop target must be a name")
        self.loop_name = loop.target.id
        iterator = loop.iter
        if isinstance(iterator, ast.Call) and isinstance(iterator.func, ast.Attribute) and iterator.func.attr == "parallel":
            self.explicit_parallel = True
            if len(iterator.args) != 1: self.fail(iterator, "parallel() requires one range")
            iterator = iterator.args[0]
        if not isinstance(iterator, ast.Call) or not isinstance(iterator.func, ast.Name) or iterator.func.id != "range" or len(iterator.args) != 1:
            self.fail(iterator, "native loops currently require range(len(buffer))")
        length = iterator.args[0]
        if not isinstance(length, ast.Call) or not isinstance(length.func, ast.Name) or length.func.id != "len" or len(length.args) != 1:
            self.fail(length, "native loops currently require range(len(buffer))")
        reference = length.args[0]
        if not isinstance(reference, ast.Name) or reference.id not in self.buffers:
            self.fail(reference, "loop length must come from a Buffer argument")
        self.iteration_buffer = self.buffers[reference.id]

        for statement in loop.body:
            if isinstance(statement, ast.Assign) and len(statement.targets) == 1:
                target = self.target(statement.targets[0]); self.expression(statement.value)
            elif isinstance(statement, ast.AugAssign) and type(statement.op) in (ast.Add, ast.Sub, ast.Mult, ast.Div):
                target = self.target(statement.target)
                self.code.append(_LOAD_BUFFER); self.operand(target)
                self.expression(statement.value)
                self.code.append({ast.Add: _ADD, ast.Sub: _SUBTRACT, ast.Mult: _MULTIPLY, ast.Div: _DIVIDE}[type(statement.op)])
            else:
                self.fail(statement, "native loop bodies currently support Buffer assignments and augmented assignments")
            self.code.append(_STORE_BUFFER); self.operand(target)
        self.code.append(_END)
        return bytes(self.code), self.iteration_buffer, True


class NativeFunction:
    def __init__(self, function: Callable):
        self.function = function
        self._cache: dict[tuple[type, ...], tuple[bytes, int, bool]] = {}
        update_wrapper(self, function)

    def __call__(self, *arguments):
        key = tuple(type(value) for value in arguments)
        compiled = self._cache.get(key)
        if compiled is None:
            compiled = _Compiler(self.function, arguments).compile()
            self._cache[key] = compiled
        program, iteration_buffer, use_parallel = compiled
        buffers = [value for value in arguments if isinstance(value, Buffer)]
        scalars = [float(value) for value in arguments if isinstance(value, (int, float)) and not isinstance(value, bool)]
        native_buffers = (NativeBufferView * len(buffers))(*(value._native_view() for value in buffers))
        native_scalars = (ctypes.c_double * len(scalars))(*scalars)
        native_program = (ctypes.c_uint8 * len(program)).from_buffer_copy(program)
        check(lib.oxide_native_execute_f64(
            native_program, len(program), native_buffers, len(buffers), native_scalars, len(scalars),
            len(buffers[iteration_buffer]), 1 if use_parallel else 0))


def native(function: Callable) -> NativeFunction:
    """Compiles a supported Python numeric kernel on its first specialized call."""
    return NativeFunction(function)
