"""Flatten nested log record attributes into dot-separated keys.

Log records often carry structured ``attributes``: nested dicts, lists, and
arbitrary objects. Flat-schema sinks (CSV, columnar stores, some log query
engines) cannot index nested values, so the nested structure is collapsed into
flat keys such as ``user.id`` or ``tags.0``.

Design decisions:

* Only ``dict`` instances are traversed as mappings. Objects with a ``__dict__``
  are not introspected: that would make the output depend on implementation
  details of arbitrary classes and is surprising in production.
* Lists and tuples are treated as sequences; each element is emitted under its
  index. Sets are not traversed because their iteration order is not stable,
  which would make output non-deterministic.
* Values that cannot be flattened further (scalars, ``None``, objects) are
  emitted as-is at their leaf key.
* A configurable separator is supported because some sinks reserve ``.`` for
  other purposes.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, Mapping, Optional, Tuple

__all__ = ["flatten_record", "flatten_attributes"]


def flatten_attributes(
    attributes: Mapping[str, Any],
    *,
    separator: str = ".",
    prefix: Optional[str] = None,
) -> Dict[str, Any]:
    """Flatten a mapping of log attributes into dot-separated keys.

    Parameters
    ----------
    attributes:
        The mapping to flatten. Keys must be strings; non-string keys are
        converted with ``str`` so that integer keys from JSON-like data do not
        crash the flattener.
    separator:
        String placed between nested key segments. Must be non-empty.
    prefix:
        Optional string prepended to every emitted key. Useful when merging
        flattened attributes into a larger record.

    Returns
    -------
    dict
        A new dict whose keys are flat strings and whose values are the leaves
        of the original structure.
    """
    if not separator:
        raise ValueError("separator must be a non-empty string")

    result: Dict[str, Any] = {}
    _flatten_into(attributes, prefix or "", result, separator)
    return result


def flatten_record(
    record: Mapping[str, Any],
    *,
    attributes_key: str = "attributes",
    separator: str = ".",
    prefix: Optional[str] = None,
) -> Dict[str, Any]:
    """Flatten the attributes of a log record, preserving other fields.

    ``record`` is treated as a mapping. The value at ``attributes_key`` (if it
    is a mapping) is flattened, and the flattened keys are merged into the
    top-level result. Other top-level fields are copied unchanged. If the
    record already has a key that collides with a flattened attribute key, the
    flattened attribute wins; this is documented so callers can rename their
    fields if that is not desired.

    The original ``record`` is not mutated.
    """
    if not separator:
        raise ValueError("separator must be a non-empty string")

    result: Dict[str, Any] = {}
    for key, value in record.items():
        if key == attributes_key:
            continue
        result[key] = value

    raw_attributes = record.get(attributes_key)
    if isinstance(raw_attributes, Mapping):
        flattened = flatten_attributes(
            raw_attributes, separator=separator, prefix=prefix
        )
        result.update(flattened)

    return result


def _flatten_into(
    value: Any,
    prefix: str,
    out: Dict[str, Any],
    separator: str,
) -> None:
    """Recursively walk ``value`` and write leaves into ``out``."""
    if isinstance(value, Mapping):
        for key, child in value.items():
            child_prefix = _join(prefix, str(key), separator)
            _flatten_into(child, child_prefix, out, separator)
        return

    if isinstance(value, (list, tuple)):
        for index, child in enumerate(value):
            child_prefix = _join(prefix, str(index), separator)
            _flatten_into(child, child_prefix, out, separator)
        return

    # Scalars, None, and opaque objects are leaves. An empty prefix would mean
    # the caller passed an empty mapping, in which case there is nothing to
    # emit and we simply do nothing.
    if prefix == "":
        return
    out[prefix] = value


def _join(prefix: str, key: str, separator: str) -> str:
    if prefix == "":
        return key
    return f"{prefix}{separator}{key}"
