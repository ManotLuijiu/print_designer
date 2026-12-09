"""The audit of the Payment Entry custom fields of this app.

The audit of the fields that hold no data (`print_designer-ime`) found that
the Payment Entry of a site carries several groups of custom fields:

* the canonical fields of this app, which are read and written by the code,
* the layout fields (Section Break, Column Break, Tab Break), which hold no
  value and are read by the framework of Frappe itself,
* the legacy twins of an older layout (the fields with the suffix
  `_details` and the fields without the prefix `pd_custom_`), which no code
  reads any more and which survive only on the sites that carried the older
  layout.

The tests below pin that audit:

* every data field that the installer of this app installs has a reader in
  the source of the app, so that a field without a reader cannot creep in,
* the fields without a reader are the layout fields of the form,
* the installer installs no legacy twin, so a new site never receives one,
* the deprecated income type field has no writer in the runtime code.

The removal of the legacy twins that the sites already carry needs the
authorization of the site, because it drops data. The audit of that data is
in `wiki/payment-entry-custom-field-audit-minimax.md`.
"""

import os
import re
import unittest

APP_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INSTALLER = os.path.join(APP_ROOT, "print_designer", "commands", "install_payment_entry_fields.py")

THE_SKIP_DIRECTORIES = {"__pycache__", "node_modules", ".git", ".claude", "history"}
THE_SKIP_SUFFIXES = (".pyc", ".pyo", ".map", ".backup")
THE_SOURCE_SUFFIXES = (".py", ".js", ".json", ".html")

# The fieldtypes that shape the form. The framework of Frappe reads them,
# the code of an app never does.
THE_LAYOUT_FIELDTYPES = ("Section Break", "Column Break", "Tab Break")

# The legacy twins of the canonical fields. No code of this app reads them
# any more, and the installer of this app does not install them.
THE_LEGACY_FIELDS = (
    "pd_custom_vat_treatment_details",
    "pd_custom_subject_to_wht_details",
    "pd_custom_net_after_wht_retention_words_details",
    "pd_custom_net_total_after_wht_words_details",
    "pd_custom_income_type",
    "wht_description",
    "wht_income_type",
    "wht_note",
    "wht_certificate_required",
    "subject_to_wht",
    "subject_to_retention",
    "vat_treatment",
    "net_total_after_wht",
    "net_total_after_wht_in_words",
)

# The packages that run at the request of a document.
THE_RUNTIME_DIRECTORIES = ("custom", "regional", "api", "utils", "overrides")


def the_sources():
    """Yield the text of every source file of the app, without the tests."""
    for the_directory, the_directories, the_names in os.walk(APP_ROOT):
        the_directories[:] = [
            the_name
            for the_name in the_directories
            if the_name not in THE_SKIP_DIRECTORIES and not the_name.startswith(".")
        ]
        for the_name in the_names:
            if the_name.endswith(THE_SKIP_SUFFIXES):
                continue
            if not the_name.endswith(THE_SOURCE_SUFFIXES):
                continue
            the_path = os.path.join(the_directory, the_name)
            if "/tests/" in the_path.replace(os.sep, "/"):
                continue
            try:
                with open(the_path, "r", encoding="utf-8") as the_handle:
                    yield the_path, the_handle.read()
            except (OSError, UnicodeDecodeError):
                continue


def the_installed_fields():
    """Return the fields of the Payment Entry that the installer defines."""
    from print_designer.commands.install_payment_entry_fields import (
        get_payment_entry_custom_fields_definition,
    )

    the_definition = get_payment_entry_custom_fields_definition()
    return the_definition.get("Payment Entry", [])


class TestThePaymentEntryCustomFieldAudit(unittest.TestCase):
    """The audit of the Payment Entry custom fields of this app."""

    def test_every_data_field_of_the_installer_has_a_reader(self):
        """Every data field that the app installs is read by the app."""
        the_bodies = [the_body for the_path, the_body in the_sources() if the_path != INSTALLER]

        for the_field in the_installed_fields():
            the_name = the_field.get("fieldname")
            if not the_name:
                continue
            if the_field.get("fieldtype") in THE_LAYOUT_FIELDTYPES:
                continue
            self.assertTrue(
                any(the_name in the_body for the_body in the_bodies),
                "the field %s is installed but no code of the app reads it" % the_name,
            )

    def test_the_fields_without_a_reader_are_the_layout_fields(self):
        """A field without a reader is a field that shapes the form."""
        the_bodies = [the_body for the_path, the_body in the_sources() if the_path != INSTALLER]

        for the_field in the_installed_fields():
            the_name = the_field.get("fieldname")
            if not the_name:
                continue
            if any(the_name in the_body for the_body in the_bodies):
                continue
            self.assertIn(
                the_field.get("fieldtype"),
                THE_LAYOUT_FIELDTYPES,
                "the field %s has no reader and is not a layout field" % the_name,
            )

    def test_the_installer_defines_no_legacy_field(self):
        """A new site never receives a legacy twin of a canonical field."""
        the_names = {the_field.get("fieldname") for the_field in the_installed_fields()}

        for the_legacy in THE_LEGACY_FIELDS:
            self.assertNotIn(
                the_legacy,
                the_names,
                "the installer still defines the legacy field %s" % the_legacy,
            )

    def test_the_deprecated_income_type_has_no_writer(self):
        """The deprecated income type is not written by the runtime code."""
        the_pattern = re.compile(r"pd_custom_income_type")

        for the_package in THE_RUNTIME_DIRECTORIES:
            the_directory = os.path.join(APP_ROOT, "print_designer", the_package)
            if not os.path.isdir(the_directory):
                continue
            for the_directory_path, the_directories, the_names in os.walk(the_directory):
                the_directories[:] = [
                    the_name for the_name in the_directories if the_name not in THE_SKIP_DIRECTORIES
                ]
                for the_name in the_names:
                    if not the_name.endswith(".py"):
                        continue
                    the_path = os.path.join(the_directory_path, the_name)
                    with open(the_path, "r", encoding="utf-8") as the_handle:
                        for the_number, the_line in enumerate(the_handle, start=1):
                            the_code = the_line.strip()
                            if the_code.startswith("#"):
                                continue
                            if not the_pattern.search(the_code):
                                continue
                            self.fail(
                                "the runtime code %s:%d writes the deprecated field "
                                "pd_custom_income_type: %s" % (the_name, the_number, the_code)
                            )
