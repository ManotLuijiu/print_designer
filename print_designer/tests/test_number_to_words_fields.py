import json
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import frappe


@contextmanager
def _the_language_of_the_request(language):
    """Set the language of the request and put the old one back afterwards.

    `frappe.local` is a proxy over a context variable, so `mock.patch.object`
    with `create=True` deletes the language when it stops instead of restoring
    it, and every test that runs afterwards is left without a language.
    """
    missing = object()
    previous = getattr(frappe.local, "lang", missing)
    frappe.local.lang = language
    try:
        yield
    finally:
        if previous is missing:
            del frappe.local.lang
        else:
            frappe.local.lang = previous


class FakeMeta:
    fields = {
        "amount": SimpleNamespace(fieldtype="Currency"),
        "amount_words": SimpleNamespace(fieldtype="Small Text"),
        "tax": SimpleNamespace(fieldtype="Float"),
        "tax_words": SimpleNamespace(fieldtype="Data"),
        "notes": SimpleNamespace(fieldtype="Small Text"),
    }

    def get_field(self, fieldname):
        return self.fields.get(fieldname)


class FakeDoc(SimpleNamespace):
    def get(self, fieldname, default=None):
        return getattr(self, fieldname, default)


PAIRS = [{"source_field": "amount", "target_field": "amount_words"}]


class TestNumberToWordsFieldPairs(unittest.TestCase):
    def test_merge_pair_is_idempotent(self):
        from print_designer.utils.number_to_words_fields import (
            merge_number_to_words_pair,
        )

        settings = {"numberToWordsFieldPairs": []}
        pair = {
            "source_field": "pd_custom_net_total_after_wht",
            "target_field": "pd_custom_net_total_after_wht_words",
        }

        merge_number_to_words_pair(settings, pair)
        merge_number_to_words_pair(settings, pair)

        self.assertEqual(settings["numberToWordsFieldPairs"], [pair])

    def test_preview_endpoint_returns_only_computed_targets(self):
        from print_designer.print_designer.page.print_designer import print_designer

        doc = MagicMock()
        doc.get.return_value = None
        print_format = SimpleNamespace(
            doc_type="Payment Entry",
            default_print_language="th",
            print_designer_settings=json.dumps({"numberToWordsFieldPairs": PAIRS}),
        )

        with (
            _the_language_of_the_request("th"),
            patch.object(
                print_designer.frappe,
                "get_doc",
                side_effect=[doc, print_format],
            ),
            patch.object(print_designer.frappe, "get_meta", return_value=FakeMeta()),
            patch.object(
                print_designer,
                "apply_number_to_words_pairs",
                return_value={"amount_words": "หนึ่งร้อยบาทถ้วน"},
                create=True,
            ) as apply_pairs,
        ):
            result = print_designer.get_number_to_words_preview(
                doctype="Payment Entry",
                docname="ACC-PAY-2606-00001",
                print_format="Receipt",
            )

        self.assertEqual(result, {"amount_words": "หนึ่งร้อยบาทถ้วน"})
        doc.check_permission.assert_called_once_with("read")
        doc.save.assert_not_called()
        apply_pairs.assert_called_once()

    def test_reads_pairs_from_print_designer_settings(self):
        from print_designer.utils.number_to_words_fields import get_number_to_words_pairs

        print_format = SimpleNamespace(
            print_designer_settings=json.dumps({"numberToWordsFieldPairs": PAIRS})
        )
        self.assertEqual(get_number_to_words_pairs(print_format), PAIRS)

    def test_explicit_language_wins_over_format_default(self):
        from print_designer.utils.number_to_words_fields import resolve_print_language

        print_format = SimpleNamespace(default_print_language="th")
        self.assertEqual(resolve_print_language(print_format, "en", None, "th"), "en")

    def test_automatic_user_language_does_not_override_format_default(self):
        from print_designer.utils.number_to_words_fields import resolve_print_language

        print_format = SimpleNamespace(default_print_language="th")
        self.assertEqual(
            resolve_print_language(print_format, "en", None, "en"),
            "th",
        )

    def test_a_chosen_language_wins_over_the_format_default(self):
        """The language of the session is not a choice, a chosen one is.

        The two cannot be told apart by their value alone: a user whose
        session is English and who asks for English has chosen the same
        language as the session.  The caller of the language knows whether
        the language is a choice, and that knowledge decides the language.
        """
        from print_designer.utils.number_to_words_fields import resolve_print_language

        print_format = SimpleNamespace(default_print_language="th")
        self.assertEqual(
            resolve_print_language(
                print_format,
                "en",
                None,
                "en",
                explicit_language_is_a_choice=True,
            ),
            "en",
        )

    def test_an_inherited_language_loses_against_the_format_default(self):
        from print_designer.utils.number_to_words_fields import resolve_print_language

        print_format = SimpleNamespace(default_print_language="th")
        self.assertEqual(
            resolve_print_language(
                print_format,
                "en",
                None,
                "en",
                explicit_language_is_a_choice=False,
            ),
            "th",
        )

    def test_a_chosen_language_wins_over_the_format_default_in_another_language(self):
        from print_designer.utils.number_to_words_fields import resolve_print_language

        print_format = SimpleNamespace(default_print_language="th")
        self.assertEqual(
            resolve_print_language(
                print_format,
                "en",
                None,
                "th",
                explicit_language_is_a_choice=True,
            ),
            "en",
        )

    def test_format_default_wins_over_english_menu(self):
        from print_designer.utils.number_to_words_fields import resolve_print_language

        print_format = SimpleNamespace(default_print_language="ไทย")
        self.assertEqual(resolve_print_language(print_format, None, None, "en"), "th")

    def test_validates_multiple_declarative_pairs(self):
        from print_designer.utils.number_to_words_fields import (
            validate_number_to_words_pairs,
        )

        pairs = [
            {"source_field": "amount", "target_field": "amount_words"},
            {"source_field": "tax", "target_field": "tax_words"},
        ]

        self.assertEqual(validate_number_to_words_pairs(FakeMeta(), pairs), pairs)

    def test_rejects_invalid_field_pairs(self):
        from print_designer.utils.number_to_words_fields import (
            validate_number_to_words_pairs,
        )

        pairs = [
            {"source_field": "missing", "target_field": "amount_words"},
            {"source_field": "amount", "target_field": "missing"},
            {"source_field": "amount", "target_field": "amount"},
            {"source_field": "notes", "target_field": "amount_words"},
            {"source_field": "amount", "target_field": "tax"},
        ]

        self.assertEqual(validate_number_to_words_pairs(FakeMeta(), pairs), [])

    @patch("print_designer.utils.number_to_words_fields.thai_money_in_words")
    def test_thai_render_replaces_stored_english_on_temporary_doc(self, thai_words):
        from print_designer.utils.number_to_words_fields import (
            apply_number_to_words_pairs,
        )

        thai_words.return_value = "หนึ่งร้อยบาทถ้วน"
        doc = FakeDoc(
            amount=100,
            amount_words="THB One Hundred only.",
            currency="THB",
        )

        values = apply_number_to_words_pairs(
            doc,
            FakeMeta(),
            PAIRS,
            language="th",
        )

        self.assertEqual(values, {"amount_words": "หนึ่งร้อยบาทถ้วน"})
        self.assertEqual(doc.amount_words, "หนึ่งร้อยบาทถ้วน")
        thai_words.assert_called_once_with(100)

    def test_empty_source_clears_temporary_target(self):
        from print_designer.utils.number_to_words_fields import (
            apply_number_to_words_pairs,
        )

        doc = FakeDoc(amount=None, amount_words="old", currency="THB")

        values = apply_number_to_words_pairs(
            doc,
            FakeMeta(),
            PAIRS,
            language="th",
        )

        self.assertEqual(values, {"amount_words": ""})
        self.assertEqual(doc.amount_words, "")


if __name__ == "__main__":
    unittest.main()
