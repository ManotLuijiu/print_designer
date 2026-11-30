# Copyright (c) 2026, Manot L. and contributors
# For license information, please see license.txt

"""Shared support for the runtime tests of the input VAT of Print Designer.

The runtime tests of the input VAT write to the site: they need a supplier, a
purchase invoice and a company that the site really has.  The support builds
them and undoes them with a savepoint, so the site keeps no row, no invoice,
no supplier and no entry of the ledger.

The base class is a plain ``unittest.TestCase`` and not a ``FrappeTestCase``.
``FrappeTestCase`` commits in its own ``setUpClass``, which would leave the
rows of the test on the site.

The name of this module does not start with ``test_``, so the runner of the app
never collects it as a module of tests.
"""

import unittest

import frappe
from frappe.utils import nowdate


class InputVatTestBase(unittest.TestCase):
    """The masters that the runtime tests of the input VAT need.

    A subclass picks its own savepoint, so that the savepoint of one module
    never collides with the savepoint of another.
    """

    SAVEPOINT = "input_vat_test"

    @classmethod
    def setUpClass(cls):
        frappe.set_user("Administrator")
        cls.company = cls._pick_company()
        cls.currency = frappe.db.get_value("Company", cls.company, "default_currency") or "THB"
        cls.item = cls._pick_item()
        cls.supplier_group = cls._pick_supplier_group()

    @classmethod
    def _pick_company(cls):
        """A company of the site that can carry a purchase invoice."""
        companies = frappe.get_all("Company", pluck="name", limit=100)
        for company in [c for c in companies if c == "Demo Company"] + companies:
            if frappe.db.get_value("Company", company, "default_currency"):
                return company

        raise unittest.SkipTest("no company with a currency on this site")

    @classmethod
    def _pick_item(cls):
        """A non stock item, so that the test touches no stock ledger."""
        items = frappe.get_all(
            "Item",
            filters={"is_stock_item": 0, "disabled": 0},
            pluck="name",
            limit=50,
        )
        for item in items:
            if item.startswith("_Test"):
                return item

        if not items:
            raise unittest.SkipTest("no non stock item on this site")

        return items[0]

    @classmethod
    def _pick_supplier_group(cls):
        """A supplier group that is not a group of groups."""
        groups = frappe.get_all(
            "Supplier Group",
            filters={"is_group": 0},
            pluck="name",
            limit=50,
        )
        for group in groups:
            if group.startswith("_Test"):
                return group

        if not groups:
            raise unittest.SkipTest("no supplier group on this site")

        return groups[0]

    def setUp(self):
        frappe.set_user("Administrator")
        # Everything the test writes is undone with the savepoint of the
        # test, so the site keeps no row, no invoice and no supplier.
        frappe.db.savepoint(self.SAVEPOINT)

    def tearDown(self):
        frappe.db.rollback(save_point=self.SAVEPOINT)

    def _make_supplier(self, name="TPV Test Supplier"):
        """A supplier of the test.

        The supplier is created by the test itself, because a purchase
        invoice is refused when the supplier is not allowed to transact with
        the company of the invoice.
        """
        supplier = frappe.get_doc(
            {
                "doctype": "Supplier",
                "supplier_name": name,
                "supplier_group": self.supplier_group,
                "company": self.company,
            }
        )
        supplier.append("companies", {"company": self.company})
        supplier.flags.ignore_permissions = True
        supplier.insert()
        return supplier

    def _make_purchase_invoice(self, supplier, bill_no, submit=False):
        """A purchase invoice of the test.

        The invoice carries no tax row, so the production hook of the submit
        creates no row of the ledgers: the test creates the rows itself and
        stays in control of what it writes.

        The invoice is only submitted when the test asks for it, because the
        register of the copy invoices resolves the company through the
        submitted invoices of the company.
        """
        invoice = frappe.get_doc(
            {
                "doctype": "Purchase Invoice",
                "company": self.company,
                "supplier": supplier.name,
                "currency": self.currency,
                "conversion_rate": 1,
                "posting_date": nowdate(),
                "bill_date": nowdate(),
                "bill_no": bill_no,
                "items": [{"item_code": self.item, "qty": 1, "rate": 100, "amount": 100}],
            }
        )
        invoice.flags.ignore_permissions = True
        invoice.insert()
        if submit:
            invoice.submit()
        return invoice

    def _make_input_vat_undue(self, invoice, supplier, status="Pending"):
        """A row of the ledger of the copy invoices that wait for their original."""
        undue = frappe.get_doc(
            {
                "doctype": "Input VAT Undue",
                "purchase_invoice": invoice.name,
                "supplier": supplier.name,
                "supplier_name": supplier.get("supplier_name"),
                "posting_date": nowdate(),
                "bill_date": nowdate(),
                "base_amount": 100,
                "vat_amount": 7,
                "total_amount": 107,
                "status": status,
            }
        )
        undue.flags.ignore_permissions = True
        undue.insert()
        return undue
