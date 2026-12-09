"""The account translation endpoints that change data.

Three endpoints of ``print_designer/api/account_translation.py`` write:

* ``sync_account_glossary_from_file`` rewrites the records of the
  ``Translation Glossary Term``,
* ``push_account_glossary_to_github`` pushes the glossary to GitHub with the
  token of the site,
* ``auto_translate_company_accounts`` rewrites ``account_name_th`` of the
  chart of accounts of a company.

They were whitelisted without a method, so a GET request reached them, and
they asked for no role, so every logged in user could trigger them.

The tests prove that the three endpoints are POST only, that a caller without
the ``System Manager`` role is refused, and that the refusal is raised instead
of being reported as a failure of the work.
"""

from unittest import mock

import frappe
from frappe.tests.utils import FrappeTestCase

from print_designer.api.account_translation import (
    auto_translate_company_accounts,
    push_account_glossary_to_github,
    sync_account_glossary_from_file,
)

THE_MUTATING_ENDPOINTS = (
    sync_account_glossary_from_file,
    push_account_glossary_to_github,
    auto_translate_company_accounts,
)

A_COMPANY_WITHOUT_ACCOUNTS = "__a_company_without_accounts__"


class TestTheAccountTranslationEndpoints(FrappeTestCase):
    """The endpoints of the account translation that change data."""

    def _as_a_caller_without_a_role(self):
        """A caller without any role."""
        frappe.set_user("Guest")
        self.addCleanup(frappe.set_user, "Administrator")

    def test_every_endpoint_that_changes_data_is_post_only(self):
        """A GET request may not reach an endpoint that writes."""
        for the_endpoint in THE_MUTATING_ENDPOINTS:
            with self.subTest(the_endpoint=the_endpoint.__name__):
                the_allowed = frappe.allowed_http_methods_for_whitelisted_func.get(the_endpoint)

                self.assertEqual(the_allowed, ["POST"])

    def test_a_caller_without_the_system_manager_role_may_not_sync_the_glossary(self):
        """The sync of the glossary writes the records of the glossary."""
        self._as_a_caller_without_a_role()

        with self.assertRaises(frappe.PermissionError):
            sync_account_glossary_from_file()

    def test_a_caller_without_the_system_manager_role_may_not_push_the_glossary(self):
        """The push of the glossary sends the glossary to GitHub."""
        self._as_a_caller_without_a_role()

        with self.assertRaises(frappe.PermissionError):
            push_account_glossary_to_github()

    def test_a_caller_without_the_system_manager_role_may_not_auto_translate(self):
        """The auto translation rewrites the names of the chart of accounts."""
        self._as_a_caller_without_a_role()

        with self.assertRaises(frappe.PermissionError):
            auto_translate_company_accounts(A_COMPANY_WITHOUT_ACCOUNTS)

    def test_a_refusal_is_raised_and_not_reported_as_a_failure_of_the_work(self):
        """A refusal is a permission error, not a returned message."""
        self._as_a_caller_without_a_role()

        with self.assertRaises(frappe.PermissionError):
            auto_translate_company_accounts(A_COMPANY_WITHOUT_ACCOUNTS)

    def test_the_administrator_may_auto_translate_a_company(self):
        """The role check lets the administrator through."""
        with mock.patch(
            "print_designer.api.account_translation.get_account_glossary_dict",
            return_value={"Cash": "เงินสด"},
        ):
            the_result = auto_translate_company_accounts(A_COMPANY_WITHOUT_ACCOUNTS)

        self.assertTrue(the_result["success"])
        self.assertEqual(the_result["accounts_updated"], 0)
        self.assertEqual(the_result["total_accounts"], 0)
