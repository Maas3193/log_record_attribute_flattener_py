import unittest

from log_record_attribute_flattener_py import flatten_attributes, flatten_record


class FlattenAttributesTests(unittest.TestCase):
    def test_empty_mapping_returns_empty_dict(self):
        self.assertEqual(flatten_attributes({}), {})

    def test_flat_mapping_is_copied_verbatim(self):
        attrs = {"a": 1, "b": "two"}
        self.assertEqual(flatten_attributes(attrs), {"a": 1, "b": "two"})
        # The input must not be mutated.
        self.assertEqual(attrs, {"a": 1, "b": "two"})

    def test_nested_dicts_use_dot_separator(self):
        attrs = {"user": {"id": 7, "profile": {"name": "ada"}}}
        self.assertEqual(
            flatten_attributes(attrs),
            {"user.id": 7, "user.profile.name": "ada"},
        )

    def test_lists_are_indexed(self):
        attrs = {"tags": ["a", "b"], "matrix": [[1, 2], [3]]}
        self.assertEqual(
            flatten_attributes(attrs),
            {
                "tags.0": "a",
                "tags.1": "b",
                "matrix.0.0": 1,
                "matrix.0.1": 2,
                "matrix.1.0": 3,
            },
        )

    def test_tuples_are_indexed_like_lists(self):
        self.assertEqual(
            flatten_attributes({"point": (1, 2)}),
            {"point.0": 1, "point.1": 2},
        )

    def test_sets_are_leaves_because_order_is_not_stable(self):
        value = {1, 2, 3}
        self.assertEqual(flatten_attributes({"s": value}), {"s": value})

    def test_none_and_scalars_are_leaves(self):
        attrs = {"nothing": None, "flag": False, "count": 0}
        self.assertEqual(
            flatten_attributes(attrs),
            {"nothing": None, "flag": False, "count": 0},
        )

    def test_non_string_keys_are_stringified(self):
        self.assertEqual(
            flatten_attributes({1: "one", 2: "two"}),
            {"1": "one", "2": "two"},
        )

    def test_custom_separator(self):
        attrs = {"user": {"id": 7}}
        self.assertEqual(flatten_attributes(attrs, separator="_"), {"user_id": 7})

    def test_prefix_is_prepended(self):
        attrs = {"user": {"id": 7}}
        self.assertEqual(
            flatten_attributes(attrs, prefix="log"),
            {"log.user.id": 7},
        )

    def test_empty_separator_rejected(self):
        with self.assertRaises(ValueError):
            flatten_attributes({"a": 1}, separator="")


class FlattenRecordTests(unittest.TestCase):
    def test_record_without_attributes_is_copied(self):
        record = {"level": "info", "message": "hi"}
        self.assertEqual(
            flatten_record(record),
            {"level": "info", "message": "hi"},
        )

    def test_record_attributes_are_flattened_and_merged(self):
        record = {
            "level": "info",
            "attributes": {"user": {"id": 7}, "ok": True},
        }
        self.assertEqual(
            flatten_record(record),
            {"level": "info", "user.id": 7, "ok": True},
        )

    def test_record_is_not_mutated(self):
        record = {"level": "info", "attributes": {"user": {"id": 7}}}
        flatten_record(record)
        self.assertEqual(record, {"level": "info", "attributes": {"user": {"id": 7}}})

    def test_attributes_key_can_be_customised(self):
        record = {"level": "info", "fields": {"user": {"id": 7}}}
        self.assertEqual(
            flatten_record(record, attributes_key="fields"),
            {"level": "info", "user.id": 7},
        )

    def test_non_mapping_attributes_are_dropped(self):
        record = {"level": "info", "attributes": None}
        self.assertEqual(flatten_record(record), {"level": "info"})

    def test_flattened_attributes_win_on_collision(self):
        record = {"user.id": "top-level", "attributes": {"user": {"id": 7}}}
        self.assertEqual(flatten_record(record), {"user.id": 7})

    def test_record_prefix_applies_to_attributes_only(self):
        record = {"level": "info", "attributes": {"user": {"id": 7}}}
        self.assertEqual(
            flatten_record(record, prefix="attr"),
            {"level": "info", "attr.user.id": 7},
        )

    def test_record_empty_separator_rejected(self):
        with self.assertRaises(ValueError):
            flatten_record({"attributes": {}}, separator="")


if __name__ == "__main__":
    unittest.main()
