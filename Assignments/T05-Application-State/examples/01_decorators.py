"""
Example 01 - Python Decorators (no Flet yet)
============================================
From this module on we use  @ft.component . The  @  line is a Python
DECORATOR. This file explains decorators with plain Python first.

Run it with plain Python - it prints to the terminal, no window:
    python examples/01_decorators.py
"""

import functools
import time

print("=" * 60)
print("1. Functions are objects")
print("=" * 60)


def greet(name):
    return f"Hello, {name}"


say_hi = greet  # no parentheses: we are NOT calling it, just naming it
print(say_hi("Ada"))  # -> Hello, Ada
print(greet)  # <function greet at 0x...>


def call_twice(fn, value):  # a function can be passed to another function
    return [fn(value), fn(value)]


print(call_twice(greet, "Grace"))


print()
print("=" * 60)
print("2. A decorator is a function that takes a function")
print("   and returns a (usually new) function")
print("=" * 60)


def shout(fn):
    def wrapper(name):
        result = fn(name)  # call the original ...
        return result.upper() + "!"  # ... and change what it returns

    return wrapper


loud_greet = shout(greet)  # build a new, louder function
print(loud_greet("Alan"))  # -> HELLO, ALAN!


print()
print("=" * 60)
print("3. The @ syntax is just a shortcut")
print("=" * 60)


@shout  # exactly the same as writing:  welcome = shout(welcome)
def welcome(name):
    return f"Welcome, {name}"


print(welcome("Katherine"))  # -> WELCOME, KATHERINE!


print()
print("=" * 60)
print("4. A reusable decorator: works with any arguments")
print("=" * 60)


def log_calls(fn):
    @functools.wraps(fn)  # keep the original name/docstring on the wrapper
    def wrapper(*args, **kwargs):
        print(f"  -> calling {fn.__name__}{args}")
        start = time.perf_counter()
        result = fn(*args, **kwargs)
        ms = (time.perf_counter() - start) * 1000
        print(f"  <- {fn.__name__} returned {result!r} in {ms:.2f} ms")
        return result

    return wrapper


@log_calls
def add(a, b):
    return a + b


@log_calls
def area(width, height):
    return width * height


add(2, 3)
area(4, 5)
print("wrapped name is still:", add.__name__)  # thanks to functools.wraps


print()
print("=" * 60)
print("5. A decorator can also just MARK or REGISTER a function")
print("=" * 60)

COMMANDS = {}


def command(fn):
    COMMANDS[fn.__name__] = fn  # remember it ...
    fn.is_command = True  # ... label it ...
    return fn  # ... and hand back the SAME function


@command
def hello():
    return "hi there"


@command
def version():
    return "1.0"


print("registered:", list(COMMANDS))
print("run 'version':", COMMANDS["version"]())


print()
print("=" * 60)
print("6. So what does @ft.component do?")
print("=" * 60)
print(
    """  Both of the above. Looking at Flet's source, @ft.component
    * MARKS the function as a component, and
    * WRAPS it, so that calling MyCard(...) no longer runs your code
      right away. Instead Flet records the call, runs your function
      when it is time to draw, remembers its state between redraws
      (ft.use_state), and re-runs it when that state changes.
  You write a normal function that returns controls; the decorator
  turns it into something Flet can manage. See Examples 03 onwards."""
)
