# Copyright (c) 2026, Manot L. and contributors
# For license information, please see license.txt

"""The runtime creation of the rows of the ledgers of the input VAT.

The source of the app proves that the writers of Print Designer build the rows
of the ledger of the input VAT with the document API of Frappe.  This module
proves the same thing at runtime: it creates a Purchase Invoice, lets the
production code create the rows of the ledger, and reads the state of the rows
back from the database.

The state of a row is the state of the workflow of the doctype.  The valid
states are Draft, Validated, Available, Used, Expired and Cancelled.  The
state "Completed" is not one of them, and Frappe refuses an insert with a
state that is not one of them, so a writer that wrote it would fail the
creation of the whole row.

Everything the test writes is undone with a savepoint, so the site keeps no
row, no invoice and no supplier.
"""

import inspect
from typing import cast

import frappe

from print_designer.print_designer.page.get_original_vat import get_original_vat
from print_designer.regional.thai_purchase_vat import (
    _create_thai_purchase_vat,
    mark_original_received,
)
from print_designer.tests.input_vat_test_support import InputVatTestBase

# The state of a new row of the ledger.  It is a state of the workflow of the
# doctype, so Frappe accepts it.
DRAFT_STATE = "Draft"

# The state that the ledger used to carry.  It is not a state of the workflow
# of the doctype, so Frappe refuses it.
INVALID_STATE = "Completed"


class TestThaiPurchaseVatCreation(InputVatTestBase):
    """The creation of the rows of the ledgers of the input VAT."""

    SAVEPOINT = "tpv_creation_test"

    def _stored_state(self, name):
        """The state of a row of the ledger, read from the database."""
        return frappe.db.get_value("Thai Purchase VAT", name, "workflow_state")

    def _valid_states(self):
        """The states of the workflow of the doctype."""
        field = frappe.get_meta("Thai Purchase VAT").get_field("workflow_state")
        options = field.options if field else ""
        return [state for state in (options or "").split("\n") if state]

    def test_the_page_has_no_writer_of_the_ledger_of_its_own(self):
        """The page of the original VAT writes no row of the ledger.

        Two writers of one ledger cannot agree on the amount of the tax, so
        the page asks the canonical writer of the ledger instead of writing a
        row of its own.
        """
        source = inspect.getsource(get_original_vat)

        self.assertNotIn('new_doc("Thai Purchase VAT")', source)
        self.assertIn("create_the_original_vat_row", source)

    def test_the_writer_creates_the_row_in_the_draft_state(self):
        """The writer of the ledger creates a row in the draft state."""
        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "TPV-BILL-WRITER")

        _create_thai_purchase_vat(invoice, vat_type="General")

        name = frappe.db.get_value("Thai Purchase VAT", {"purchase_invoice": invoice.name}, "name")
        self.assertTrue(name, "the writer created no row of the ledger")
        self.assertEqual(DRAFT_STATE, self._stored_state(name))

    def test_the_ledger_writer_creates_the_row_in_the_draft_state(self):
        """The writer of the ledger creates a row from an undue invoice.

        The row of the ledger of the copy invoices that wait for their
        original is the canonical path of the creation.
        """
        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "TPV-BILL-UNDUE")

        undue = self._make_input_vat_undue(invoice, supplier, status="Pending")

        result = cast(dict, mark_original_received(undue.name))
        name = cast(str, result.get("thai_purchase_vat"))

        self.assertTrue(name)
        self.assertEqual(DRAFT_STATE, self._stored_state(name))
        self.assertEqual(invoice.name, name.split("-", 2)[-1])

    def test_the_period_of_the_row_follows_the_date_of_the_bill(self):
        """The statutory month of the row must follow the date that the book prints.

        The register of the purchase VAT selects the rows of a month by the
        date of the bill, and the book of the purchase VAT prints that date.
        A period that follows another date would put a row of one month into
        a book that is labelled with another month.
        """
        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "TPV-BILL-PERIOD")
        # the bill of the purchase invoice carries a date of the month before
        # the date of its posting
        invoice.db_set("bill_date", "2026-10-28")

        undue = self._make_input_vat_undue(invoice, supplier, status="Pending")

        result = cast(dict, mark_original_received(undue.name))
        name = cast(str, result.get("thai_purchase_vat"))

        row = cast(
            dict,
            frappe.db.get_value(
                "Thai Purchase VAT", name, ["bill_date", "vat_month", "vat_year"], as_dict=True
            ),
        )
        self.assertEqual(str(row.get("vat_month")), "10")
        self.assertEqual(str(row.get("vat_year")), "2026")
        self.assertEqual(str(row.get("bill_date")), "2026-10-28")

    def test_the_state_of_a_new_row_is_a_state_of_the_workflow(self):
        """The draft state is one of the states of the doctype."""
        states = self._valid_states()

        self.assertIn(DRAFT_STATE, states)
        self.assertNotIn(INVALID_STATE, states)

    def test_a_state_that_is_not_a_state_of_the_workflow_is_refused(self):
        """An insert with a state that the doctype does not know is refused.

        This is the guard against the ledger carrying a state that Frappe
        does not accept: the whole insert of the row fails, so the invoice
        of the user is never reconciled.
        """
        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "TPV-BILL-STATE")

        row = frappe.new_doc("Thai Purchase VAT")
        row.set("purchase_invoice", invoice.name)
        row.set("purchase_for_company", self.company)
        row.set("vat_month", "1")
        row.set("vat_year", "2026")
        row.set("workflow_state", INVALID_STATE)

        with self.assertRaises(frappe.ValidationError):
            row.insert()

        self.assertFalse(frappe.db.exists("Thai Purchase VAT", {"purchase_invoice": invoice.name}))

    def test_the_row_carries_no_column_that_the_doctype_does_not_declare(self):
        """The row of the ledger writes no column of its own.

        The ledger of the input VAT declares no column for the original of the
        tax invoice: the existence of the row of an invoice is its
        reconciliation.  A writer that wrote such a column would write a
        column that the table does not carry, and the insert would fail.
        """
        meta = frappe.get_meta("Thai Purchase VAT")

        self.assertFalse(meta.has_field("has_original"))
        self.assertFalse(frappe.db.has_column("Thai Purchase VAT", "has_original"))

        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "TPV-BILL-COLUMN")

        _create_thai_purchase_vat(invoice, vat_type="General")
        name = cast(
            str,
            frappe.db.get_value("Thai Purchase VAT", {"purchase_invoice": invoice.name}, "name"),
        )
        self.assertTrue(name, "the writer created no row of the ledger")
        written = cast(dict, frappe.get_doc("Thai Purchase VAT", name).get_valid_dict())

        self.assertNotIn("has_original", written)
