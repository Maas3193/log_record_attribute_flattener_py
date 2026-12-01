# log_record_attribute_flattener_py

Flattens nested dictionaries and objects in a log record's attributes into
dot-separated keys for flat-schema sinks.

```python
from log_record_attribute_flattener_py import flatten_record, flatten_attributes

record = {
    "level": "info",
    "message": "login",
    "attributes": {"user": {"id": 7, "name": "ada"}, "tags": ["a", "b"]},
}

flat = flatten_record(record)
# {
#     'level': 'info',
#     'message': 'login',
#     'user.id': 7,
#     'user.name': 'ada',
#     'tags.0': 'a',
#     'tags.1': 'b',
# }

# Flatten a bare attribute mapping without a record wrapper:
flatten_attributes({"a": {"b": 1}}, separator="_", prefix="attr")
# {'attr_a_b': 1}
```

## Why this exists

Flat-schema sinks (CSV, columnar stores, some log query engines) cannot index a
nested value. The common workaround is to serialise the whole attribute blob
into one column, which makes it impossible to filter on a single nested field.
This library instead collapses the structure into flat keys so each leaf gets
its own column.

The trade-off: only `dict` instances are traversed as mappings. Arbitrary
objects are treated as opaque leaves rather than introspected via `__dict__`.
Introspecting objects would make output depend on implementation details of
classes we do not control, which is surprising in production. If a class has
meaningful structure, convert it to a `dict` before logging.

## Behaviour worth knowing

* Lists and tuples are indexed (`tags.0`, `tags.1`). Sets are left as leaves
  because their iteration order is not stable, and non-deterministic keys are
  worse than an unflattened value.
* Non-string mapping keys are converted with `str`, so integer keys from
  JSON-like data do not crash the flattener.
* `flatten_record` copies top-level fields unchanged and merges the flattened
  attributes over them. If a record already has a key that collides with a
  flattened attribute key, the flattened attribute wins. Rename your top-level
  fields if that is not what you want.
* The `separator` argument must be a non-empty string; an empty separator
  raises `ValueError` because it would make distinct paths indistinguishable.

## Design notes

The window stores values eagerly rather than keeping running aggregates. Running
sums drift with floating point over long streams, and recomputing from a small
buffer is cheap enough that the drift is not worth the speed.

