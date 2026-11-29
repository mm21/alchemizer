"""
Utilities to build descriptions which are either plain strings or, for rich output,
[Rich](https://github.com/Textualize/rich) `Text` objects.

`rich` is only imported when rich output is requested, as it's an optional dependency.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Iterable, Literal, overload

if TYPE_CHECKING:
    from rich.text import Text

__all__ = [
    "ReprT",
    "assemble",
    "join",
    "styled",
    "to_str",
]

type ReprT = str | Text
"""
Description which is a `Text` object for rich output, or a plain string otherwise.
"""


@overload
def styled(text: str, style: str, *, rich: Literal[True]) -> Text: ...
@overload
def styled(text: str, style: str, *, rich: Literal[False]) -> str: ...
@overload
def styled(text: str, style: str, *, rich: bool) -> ReprT: ...
def styled(text: str, style: str, *, rich: bool) -> ReprT:
    """
    Get text with the given style applied if rich.
    """
    if not rich:
        return text

    from rich.text import Text

    return Text(text, style=style)


@overload
def assemble(*parts: ReprT, rich: Literal[True]) -> Text: ...
@overload
def assemble(*parts: str, rich: Literal[False]) -> str: ...
@overload
def assemble(*parts: ReprT, rich: bool) -> ReprT: ...
def assemble(*parts: ReprT, rich: bool) -> ReprT:
    """
    Concatenate parts into a single description.
    """
    if not rich:
        return "".join(str(part) for part in parts)

    from rich.text import Text

    return Text.assemble(*parts)


@overload
def join(sep: str, parts: Iterable[ReprT], *, rich: Literal[True]) -> Text: ...
@overload
def join(sep: str, parts: Iterable[str], *, rich: Literal[False]) -> str: ...
@overload
def join(sep: str, parts: Iterable[ReprT], *, rich: bool) -> ReprT: ...
def join(sep: str, parts: Iterable[ReprT], *, rich: bool) -> ReprT:
    """
    Join parts into a single description using the given separator.
    """
    if not rich:
        return sep.join(str(part) for part in parts)

    from rich.text import Text

    return Text(sep).join(
        part if isinstance(part, Text) else Text(part) for part in parts
    )


def to_str(desc: ReprT) -> str:
    """
    Convert description to a string, using console markup if it's a `Text` object.
    """
    return desc if isinstance(desc, str) else desc.markup
