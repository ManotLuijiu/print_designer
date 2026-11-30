# Copyright (c) 2026, MooCoding and contributors
# For license information, please see license.txt

"""The ownership of the DocTypes of the tax is put back on every migration.

The model synchronisation imports the metadata of every app, and the app that
is imported last owns the DocType.  Thai Business Suite still carries a copy
of the intake of the tax invoice, so a migration of that app can hand the
DocType back to it.  A patch runs once, so the repair has to run on every
migration.

The tests of this module read the source and the metadata of the module only;
they write nothing.
"""

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from frappe.utils import get_bench_path

from print_designer.custom import doctype_ownership

#: The path of the file of the DocType of Print Designer that the tests use.
THE_PATH = doctype_ownership.the_path_of("Thai Tax Invoice Intake")

#: A path that does not carry a file.
THE_MISSING_PATH = os.path.join(os.sep, "no", "such", "doctype.json")

#: The step of the migration that puts the ownership back.
THE_STEP = (
    "print_designer.custom.doctype_ownership.put_the_ownership_of_the_tax_back_after_migrate"
)


class _FakeDatabase:
    """The database that the ownership module reads."""

    def __init__(self, owners):
        self.owners = dict(owners)

    def get_value(self, doctype, name, fieldname):
        return self.owners.get(name)

    def exists(self, doctype, name):
        return name in self.owners


class _FakeFrappe:
    """The parts of frappe that the ownership module uses."""

    def __init__(self, owners):
        self.db = _FakeDatabase(owners)
        self.errors = []

    def log_error(self, title, message):
        self.errors.append((title, message))

    def get_traceback(self):
        return "the traceback"


def the_steps_of_the_migration():
    """The steps of the migration of Print Designer.

    Returns:
            The paths of the steps, as they are written in the hooks.
    """
    the_path = Path(get_bench_path()) / "apps" / "print_designer" / "print_designer" / "hooks.py"
    the_source = the_path.read_text()

    the_start = the_source.index("after_migrate = [")
    the_end = the_source.index("]", the_start)
    the_block = the_source[the_start:the_end]

    return [
        line.strip().strip(",").strip('"')
        for line in the_block.splitlines()
        if line.strip().startswith('"')
    ]


class TestTheOwnershipOfTheDocTypesOfTheTax(unittest.TestCase):
    """The rule that decides who owns a DocType of the tax."""

    def test_the_repair_is_a_step_of_every_migration(self):
        """The repair runs after the model synchronisation of every migration."""
        self.assertIn(THE_STEP, the_steps_of_the_migration())

    def test_a_doc_type_of_print_designer_is_left_alone(self):
        """A DocType that Print Designer owns is not imported again."""
        the_frappe = _FakeFrappe({"Thai Tax Invoice Intake": "Print Designer"})
        the_imports = []

        with patch.object(doctype_ownership, "frappe", the_frappe), patch.object(
            doctype_ownership, "import_file_by_path", lambda *args, **kwargs: the_imports.append(args)
        ):
            the_message = doctype_ownership.take_the_ownership_back("Thai Tax Invoice Intake")

        self.assertEqual(the_imports, [])
        self.assertIn("Print Designer", the_message)

    def test_the_copy_of_thai_business_suite_is_taken_back(self):
        """A DocType of the modules of Thai Business Suite goes back to Print Designer."""
        the_frappe = _FakeFrappe({"Thai Tax Invoice Intake": "Thai Business Suite"})
        the_imports = []

        def the_import(path, **kwargs):
            the_imports.append(path)
            the_frappe.db.owners["Thai Tax Invoice Intake"] = "Print Designer"

        with patch.object(doctype_ownership, "frappe", the_frappe), patch.object(
            doctype_ownership, "import_file_by_path", the_import
        ), patch.object(doctype_ownership, "the_path_of", lambda doctype: THE_PATH):
            the_message = doctype_ownership.take_the_ownership_back("Thai Tax Invoice Intake")

        self.assertEqual(the_imports, [THE_PATH])
        self.assertIn("Thai Business Suite -> Print Designer", the_message)

    def test_the_records_of_a_fork_are_never_taken(self):
        """A DocType of a fork of a client keeps its owner."""
        the_frappe = _FakeFrappe({"Thai Tax Invoice Intake": "The Application Of A Client"})
        the_imports = []

        with patch.object(doctype_ownership, "frappe", the_frappe), patch.object(
            doctype_ownership, "import_file_by_path", lambda *args, **kwargs: the_imports.append(args)
        ):
            the_message = doctype_ownership.take_the_ownership_back("Thai Tax Invoice Intake")

        self.assertEqual(the_imports, [])
        self.assertIn("is kept", the_message)

    def test_a_missing_file_leaves_the_owner(self):
        """A DocType whose file is missing keeps its owner."""
        the_frappe = _FakeFrappe({"Thai Tax Invoice Intake": "Thai Business Suite"})
        the_imports = []

        with patch.object(doctype_ownership, "frappe", the_frappe), patch.object(
            doctype_ownership, "import_file_by_path", lambda *args, **kwargs: the_imports.append(args)
        ), patch.object(doctype_ownership, "the_path_of", lambda doctype: THE_MISSING_PATH):
            the_message = doctype_ownership.take_the_ownership_back("Thai Tax Invoice Intake")

        self.assertEqual(the_imports, [])
        self.assertIn("is missing", the_message)

    def test_a_doc_type_that_the_site_does_not_carry_is_skipped(self):
        """The repair never creates a DocType that the site does not have."""
        the_frappe = _FakeFrappe({})
        the_imports = []

        with patch.object(doctype_ownership, "frappe", the_frappe), patch.object(
            doctype_ownership, "import_file_by_path", lambda *args, **kwargs: the_imports.append(args)
        ):
            the_messages = doctype_ownership.put_the_ownership_of_the_tax_back()

        self.assertEqual(the_imports, [])
        self.assertEqual(the_messages, [])

    def test_the_repair_takes_back_every_doc_type_that_was_taken(self):
        """Every DocType of the tax that was taken goes back to Print Designer."""
        the_owners = {doctype: "Print Designer" for doctype in doctype_ownership.THE_DOCTYPES_OF_THE_TAX}
        the_owners["Thai Tax Invoice Intake"] = "Thai Business Suite"
        the_frappe = _FakeFrappe(the_owners)
        the_imports = []

        def the_import(path, **kwargs):
            the_imports.append(path)
            the_frappe.db.owners["Thai Tax Invoice Intake"] = "Print Designer"

        with patch.object(doctype_ownership, "frappe", the_frappe), patch.object(
            doctype_ownership, "import_file_by_path", the_import
        ), patch.object(doctype_ownership, "the_path_of", lambda doctype: THE_PATH):
            the_messages = doctype_ownership.put_the_ownership_of_the_tax_back()

        self.assertEqual(the_imports, [THE_PATH])
        self.assertEqual(len(the_messages), len(doctype_ownership.THE_DOCTYPES_OF_THE_TAX))

    def test_a_failure_of_the_repair_does_not_stop_the_migration(self):
        """The error of the repair is written to the log of the errors."""
        the_frappe = _FakeFrappe({"Thai Tax Invoice Intake": "Thai Business Suite"})

        def the_import(path, **kwargs):
            raise RuntimeError("the import of the DocType failed")

        with patch.object(doctype_ownership, "frappe", the_frappe), patch.object(
            doctype_ownership, "import_file_by_path", the_import
        ), patch.object(doctype_ownership, "the_path_of", lambda doctype: THE_PATH):
            doctype_ownership.put_the_ownership_of_the_tax_back_after_migrate()

        self.assertEqual(len(the_frappe.errors), 1)
        self.assertIn("could not be put back", the_frappe.errors[0][0])
