# Copyright (c) 2026, Manot L. and contributors
# For license information, please see license.txt

"""The runtime behaviour of the registers of the input VAT of Print Designer.

The source of the app proves that the registers of the input VAT read the
ledgers of Print Designer the way the Thai law of the VAT wants it.  This
module proves the same thing at runtime: it creates the rows of the ledgers
and reads them back through the entry points of the two reports.

The rules that the module proves:

- the register of the tax invoices whose original was received shows a row of
  the ledger and hides a row that was cancelled,
- the purchase VAT book is a monthly filing, so a range that spans two
  calendar months is refused, and a range with only one date is refused,
- the register of the copy invoices that wait for their original resolves the
  company through the submitted Purchase Invoices of the company, shows a row
  that waits and hides a row that was cancelled, and honours the period of
  the filter.

Everything the test writes is undone with a savepoint, so the site keeps no
row, no invoice, no supplier and no entry of the ledger.
"""

from typing import cast

import frappe

from print_designer.print_designer.report.input_vat_register.input_vat_register import (
    execute as execute_purchase_register,
)
from print_designer.print_designer.report.input_vat_undue_register.input_vat_undue_register import (  # noqa: E501
    execute as execute_undue_register,
)
from print_designer.regional.thai_purchase_vat import _create_thai_purchase_vat
from print_designer.tests.input_vat_test_support import InputVatTestBase

# The state of a row of the ledger that was cancelled.  A cancelled row is
# history, so a register never shows it.
CANCELLED_STATE = "Cancelled"

# A period that lies in the future, so that no row of the ledger of the site
# can fall inside it.
FUTURE_MONTH = {"from_date": "2030-01-01", "to_date": "2030-01-31"}


class TestInputVatRegisterRuntime(InputVatTestBase):
    """The registers of the input VAT read the ledgers of the site."""

    SAVEPOINT = "tpv_register_test"

    def _register_names(self, execute, filters):
        """The names of the rows that a register shows."""
        _, rows = execute(filters)
        return [cast(str, row.name) for row in rows]

    def test_the_register_shows_the_row_of_the_ledger_and_hides_the_cancelled_one(self):
        """The register of the original shows the live row and hides the cancelled row."""
        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "TPV-BILL-REGISTER")
        _create_thai_purchase_vat(invoice, vat_type="General")
        live_name = cast(
            str,
            frappe.db.get_value("Thai Purchase VAT", {"purchase_invoice": invoice.name}, "name"),
        )
        self.assertTrue(live_name, "the writer created no row of the ledger")

        other = self._make_purchase_invoice(supplier, "TPV-BILL-REGISTER-CANCELLED")
        _create_thai_purchase_vat(other, vat_type="General")
        cancelled_name = cast(
            str, frappe.db.get_value("Thai Purchase VAT", {"purchase_invoice": other.name}, "name")
        )
        self.assertTrue(cancelled_name, "the writer created no row of the ledger")
        row = frappe.get_doc("Thai Purchase VAT", cancelled_name)
        row.set("workflow_state", CANCELLED_STATE)
        row.save()

        names = self._register_names(execute_purchase_register, {"company": self.company})

        self.assertIn(live_name, names)
        self.assertNotIn(cancelled_name, names)

    def test_the_register_refuses_a_period_that_spans_two_calendar_months(self):
        """The purchase VAT book is a monthly filing."""
        with self.assertRaises(frappe.ValidationError):
            execute_purchase_register(
                {
                    "company": self.company,
                    "from_date": "2026-01-01",
                    "to_date": "2026-02-28",
                }
            )

    def test_the_register_refuses_a_period_with_only_one_date(self):
        """A period needs both of its dates."""
        with self.assertRaises(frappe.ValidationError):
            execute_purchase_register({"company": self.company, "from_date": "2026-01-01"})

    def test_the_register_of_the_copy_invoices_shows_the_row_of_a_submitted_invoice(self):
        """The register of the copy invoices resolves the company through the invoice."""
        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "TPV-BILL-UNDUE-REGISTER", submit=True)
        pending = self._make_input_vat_undue(invoice, supplier, status="Pending")

        names = self._register_names(execute_undue_register, {"company": self.company})

        self.assertIn(pending.name, names)

    def test_the_register_of_the_copy_invoices_hides_the_cancelled_row(self):
        """A cancelled row of the copy invoices is history, so it is not shown."""
        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "TPV-BILL-UNDUE-CANCELLED", submit=True)
        cancelled = self._make_input_vat_undue(invoice, supplier, status=CANCELLED_STATE)

        names = self._register_names(execute_undue_register, {"company": self.company})

        self.assertNotIn(cancelled.name, names)

    def test_the_register_of_the_copy_invoices_honours_the_period(self):
        """The register of the copy invoices honours the period of the filter."""
        supplier = self._make_supplier()
        invoice = self._make_purchase_invoice(supplier, "TPV-BILL-UNDUE-PERIOD", submit=True)
        pending = self._make_input_vat_undue(invoice, supplier, status="Pending")

        names = self._register_names(
            execute_undue_register,
            {"company": self.company, **FUTURE_MONTH},
        )

        self.assertNotIn(pending.name, names)
