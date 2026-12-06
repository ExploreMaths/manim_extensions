# SPDX-FileCopyrightText: 2026 ExploreMaths
# SPDX-License-Identifier: MIT

"""Patched :func:`~manim_extensions.utils.deprecation.deprecated` decorator.

Drop-in replacement for :func:`~typing_extensions.deprecated` that accepts a
message written in **RST**. The RST markup is preserved on the decorated
object's ``__deprecated__`` attribute (used by the Sphinx
``deprecated_warning`` extension to render a styled admonition), while the
runtime ``DeprecationWarning`` strips the inline markup so it stays
readable on the console.
"""

from __future__ import annotations
from collections.abc import Callable
from typing import TypeVar

import re

from typing_extensions import deprecated as _deprecated

T = TypeVar("T")

# Matches RST inline roles (:role:`target`) and interpreted text / code
# (``...`` or `...`); captures the inner text so it can be recovered.
_RST_MARKUP_RE = re.compile(r":[\w:]+:`([^`]+)`|``([^`]+)``|`([^`]+)`")


def _strip_rst(text: str) -> str:
    """Remove RST inline markup from a string.

    Parameters
    ----------
    text
        Text that may contain RST roles or literal markers.

    Returns
    -------
        The text with markup removed and the inner content preserved.
    """
    return _RST_MARKUP_RE.sub(lambda m: m.group(1) or m.group(2) or m.group(3), text)


def deprecated(
    msg: str,
    /,
    *,
    category: type[Warning] | None = DeprecationWarning,
    stacklevel: int = 1,
) -> Callable[[T], T]:
    """Mark ``obj`` as deprecated.

    Parameters
    ----------
    msg
        Deprecation message. May contain RST inline markup (``:func:``
        roles, double-backtick code, ...) which is kept for the docs but
        stripped from the runtime warning.
    category
        Warning category forwarded to
        :func:`~typing_extensions.deprecated`.
    stacklevel
        Stack level forwarded to :func:`~typing_extensions.deprecated`.

    Returns
    -------
        The decorated callable.

    Examples
    --------
    .. nbcell::

       from manim_extensions.utils.deprecation import deprecated

       @deprecated("``old`` is deprecated; use ``new`` instead.")
       def old():
           print("still works")

       old()
    """
    outer = _deprecated(_strip_rst(msg), category=category, stacklevel=stacklevel)

    def wrapper(obj: T) -> T:
        """Apply the deprecation decorator and restore the RST message."""
        decorated = outer(obj)
        # Restore the RST version for Sphinx (typing_extensions stored the
        # stripped one).
        try:
            setattr(decorated, "__deprecated__", msg)
        except (
            AttributeError,
            TypeError,
        ):  # pragma: no cover - decorator targets always accept attributes
            pass
        return decorated

    return wrapper
