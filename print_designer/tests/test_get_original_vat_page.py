# Copyright (c) 2026, Manot L. and contributors
# For license information, please see license.txt

"""The page of the original VAT of Print Designer.

The page used to write the row of the ledger of the original invoices on its
own, with a second writer that computed the amount of the tax from the
customs rows of the invoice.  Two writers of one ledger cannot agree on the
amount, so the page lost its writer and asks the canonical writer of the
ledger instead.

The page also read the customs rows of the purchase invoices with columns
that the child table of the site does not carry, and it wrote the ledgers of
a cancelled invoice with a raw write that skipped the validation of the
document.  This module proves the current behaviour at runtime and proves
the shape of the source.

Everything the test writes is undone with a savepoint, so the site keeps no
row, no invoice and no supplier.
"""

import inspect
import unittest
from pathlib import Path
from typing import cast

import frappe

from print_designer.print_designer.page.get_original_vat import get_original_vat
from print_designer.print_designer.page.get_original_vat.get_original_vat import (
    _import_clearance_transactions,
    toggle_reconciled,
)
from print_designer.regional.thai_purchase_vat import (
    _create_thai_purchase_vat,
    handle_purchase_invoice_cancellation,
)
from print_designer.tests.input_vat_test_support import InputVatTestBase

# The state of a row of the ledger that the canonical writer creates.
DRAFT_STATE = "Draft"

# The state of a row of a cancelled invoice.
CANCELLED_STATE = "Cancelled"


class TestTheOriginalVatPage(InputVatTestBase):
    """The page of the original VAT and the ledgers of the input VAT."""

    SAVEPOINT = "original_vat_page_test"

    def _the_row_of_the_ledger(self, invoice):
        """The row of the ledger of the original invoices of an invoice."""
        name = frappe.db.get_value("Thai Purchase VAT", {"purchase_invoice": invoice.name}, "name")
        return cast(str, name) if name else None

    def test_the_cancellation_cancels_the_row_of_the_copy_invoices(self):
        """The cancellation of an invoice cancels the row of the copy invoices."""
        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "OVP-BILL-UNDUE", submit=True)
        undue = self._make_input_vat_undue(invoice, supplier, status="Pending")

        invoice.cancel()

        status = frappe.db.get_value("Input VAT Undue", undue.name, "status")
        self.assertEqual(CANCELLED_STATE, status)

    def test_the_cancellation_cancels_the_row_of_the_original_invoices(self):
        """The cancellation of an invoice cancels the row of the original invoices."""
        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "OVP-BILL-ORIGINAL", submit=True)
        _create_thai_purchase_vat(invoice, vat_type="General")
        name = self._the_row_of_the_ledger(invoice)
        self.assertTrue(name, "the writer created no row of the ledger")

        invoice.cancel()

        state = frappe.db.get_value("Thai Purchase VAT", name, "workflow_state")
        self.assertEqual(CANCELLED_STATE, state)

    def test_a_cancellation_without_a_row_of_the_ledgers_is_silent(self):
        """An invoice without a row of the ledgers cancels without an error."""
        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "OVP-BILL-EMPTY", submit=True)

        invoice.cancel()

        self.assertEqual(2, frappe.db.get_value("Purchase Invoice", invoice.name, "docstatus"))

    def test_the_page_reconciles_an_invoice_through_the_writer_of_the_ledger(self):
        """The page reconciles an invoice through the canonical writer.

        The row of the ledger of the original invoices comes from the writer of
        the ledger, and the answer of the page names it.
        """
        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "OVP-BILL-PAGE")
        self._make_input_vat_undue(invoice, supplier, status="Pending")

        results = cast(list, toggle_reconciled([invoice.name]))

        self.assertEqual(1, len(results))
        result = cast(dict, results[0])
        self.assertEqual(invoice.name, result.get("name"))
        self.assertTrue(result.get("success"))
        self.assertEqual(1, result.get("has_original"))
        self.assertTrue(result.get("tpv_name"))
        self.assertEqual(
            invoice.name,
            frappe.db.get_value("Thai Purchase VAT", result.get("tpv_name"), "purchase_invoice"),
        )

        state = frappe.db.get_value("Thai Purchase VAT", result.get("tpv_name"), "workflow_state")
        self.assertEqual(DRAFT_STATE, state)

    def test_the_page_reads_the_customs_rows_of_the_live_schema(self):
        """The query of the customs rows reads only the columns that exist.

        The child table of the customs rows carries the amount of the tax and
        the base of the tax.  A column that the table does not carry makes
        the query of the page fail, and the page shows no row at all.
        """
        transactions = _import_clearance_transactions()

        self.assertIsInstance(transactions, list)
        for transaction in transactions:
            row = cast(dict, transaction)
            self.assertIn("vat_amount", row)
            self.assertIn("base_amount", row)
            self.assertIn("vendor", row)

    def test_the_page_has_no_writer_of_the_ledger_of_its_own(self):
        """The page writes no row of the ledger on its own."""
        source = inspect.getsource(get_original_vat)

        self.assertNotIn('new_doc("Thai Purchase VAT")', source)
        self.assertIn("create_the_original_vat_row", source)

    def test_the_page_writes_the_row_of_an_invoice_with_a_customs_tax(self):
        """The page writes the row of an invoice whose tax is a customs tax.

        An import invoice declares the tax of the import in its customs rows
        and not in its tax rows.  The row of the ledger is written all the
        same, and its tax is the tax of the invoice, because the field of
        the ledger fetches it from there.
        """
        if not frappe.db.has_column("Purchase Invoice", "tbs_import_vat_amount"):
            self.skipTest("the site carries no field for the tax of the customs")

        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "OVP-BILL-CUSTOMS")
        # The field of the customs is read only, so the test writes it in the
        # database; the savepoint of the test undoes the write.
        frappe.db.set_value(
            "Purchase Invoice", cast(str, invoice.name), "tbs_import_vat_amount", 107
        )

        results = cast(list, toggle_reconciled([invoice.name]))

        result = cast(dict, results[0])
        self.assertTrue(result.get("success"))
        self.assertTrue(result.get("tpv_name"))
        # The tax of the ledger is the tax of the invoice.
        self.assertEqual(
            frappe.db.get_value(
                "Purchase Invoice", cast(str, invoice.name), "base_total_taxes_and_charges"
            ),
            frappe.db.get_value("Thai Purchase VAT", result.get("tpv_name"), "vat_amount"),
        )

    def test_the_cancellation_writes_the_ledgers_with_the_document_api(self):
        """The cancellation writes the ledgers with the document API.

        A raw write skips the validation of the document and the workflow of
        the doctype, so a state that the doctype does not know could reach
        the ledger.
        """
        source = inspect.getsource(handle_purchase_invoice_cancellation)

        self.assertIn("frappe.get_doc", source)
        self.assertIn(".save()", source)
        self.assertNotIn("frappe.db.set_value", source)

    def test_the_query_of_the_customs_rows_names_no_column_of_another_app(self):
        """The query of the customs rows names no field of another app."""
        source = inspect.getsource(get_original_vat)

        self.assertNotIn("tbs_", source.replace("tbs_custom_po_type", ""))

    def test_the_columns_of_the_customs_rows_exist_on_the_site(self):
        """The columns of the customs rows are the columns of the child table."""
        columns = set(frappe.db.get_table_columns("Import Clearance Item"))

        for column in ("vendor_name", "vat_type", "base_amount", "vat_amount", "description"):
            self.assertIn(column, columns)


class TestTheSourceOfThePage(unittest.TestCase):
    """The source of the page of the original VAT."""

    def test_the_module_of_the_page_is_the_one_of_the_app(self):
        """The page lives in the package of the app."""
        path = Path(inspect.getfile(get_original_vat))

        self.assertIn("print_designer", path.parts)
