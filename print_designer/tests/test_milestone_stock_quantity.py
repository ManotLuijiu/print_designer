"""The quantity of a milestone invoice of a stock item.

A service keeps the quantity of the contract: a milestone bills a part of the
contract, it does not deliver a part of the service.  A stock item delivers a
part of the quantity, so the quantity of the milestone line is prorated by the
portion of the milestone and the amount follows from that quantity.  Both
kinds of line bill the same value, so nothing is overbilled.
"""

import unittest
from typing import Any, cast
from unittest.mock import Mock, patch

import frappe
import frappe.utils
from erpnext.controllers.taxes_and_totals import calculate_taxes_and_totals
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt

from print_designer.custom import invoice_schedule as ms
from print_designer.custom import milestone_quantity
from print_designer.overrides.milestone_sales_invoice import MilestoneTaxesAndTotals


def _first_stock_item() -> str:
    items = frappe.get_all(
        "Item", filters={"is_stock_item": 1, "disabled": 0}, limit=1, pluck="name"
    )
    return items[0] if items else ""


def _first_company() -> str:
    companies = frappe.get_all("Company", filters={"is_group": 0}, limit=1, pluck="name")
    return companies[0] if companies else ""


def _first_customer() -> str:
    customers = frappe.get_all("Customer", filters={"disabled": 0}, limit=1, pluck="name")
    return customers[0] if customers else ""


def _company_with_warehouse() -> tuple[str, str]:
    """A company of the site and a warehouse that can deliver its goods."""
    rows = frappe.get_all(
        "Warehouse", filters={"is_group": 0, "disabled": 0}, fields=["name", "company"], limit=20
    )

    for row in rows:
        if frappe.db.exists("Company", {"name": row.company, "is_group": 0}):
            return row.company, row.name

    return "", ""


class TestMilestoneQuantityRule(unittest.TestCase):
    """The rule itself, without the database."""

    def test_a_service_keeps_the_quantity_of_the_contract(self):
        qty = milestone_quantity.the_milestone_quantity(40, 20, stock_line=False)

        self.assertEqual(qty, 40.0)

    def test_a_stock_item_delivers_a_part_of_the_quantity(self):
        qty = milestone_quantity.the_milestone_quantity(40, 20, stock_line=True)

        self.assertEqual(qty, 8.0)

    def test_the_portion_is_not_applied_to_the_amount_of_a_stock_line(self):
        amount = milestone_quantity.the_milestone_amount(8, 7500, 20, stock_line=True)

        self.assertEqual(amount, 60000.0)

    def test_a_service_bills_the_portion_of_the_contract(self):
        amount = milestone_quantity.the_milestone_amount(40, 7500, 20, stock_line=False)

        self.assertEqual(amount, 60000.0)

    def test_both_kinds_of_line_bill_the_same_value(self):
        service = milestone_quantity.the_milestone_amount(
            milestone_quantity.the_milestone_quantity(40, 20, stock_line=False),
            7500,
            20,
            stock_line=False,
        )
        stock = milestone_quantity.the_milestone_amount(
            milestone_quantity.the_milestone_quantity(40, 20, stock_line=True),
            7500,
            20,
            stock_line=True,
        )

        self.assertEqual(service, stock)


class TestMilestoneStockLine(FrappeTestCase):
    """The line of a milestone invoice of a stock item."""

    item_code: str

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()

        cls.item_code = _first_stock_item()

        if not cls.item_code:
            raise unittest.SkipTest("this site has no stock item")

    def tearDown(self) -> None:
        frappe.db.rollback()
        super().tearDown()

    def _so_item(self, qty: float = 40, rate: float = 7500) -> Any:
        return frappe._dict(
            item_code=self.item_code,
            qty=qty,
            rate=rate,
            amount=qty * rate,
            description="Goods",
        )

    def test_the_quantity_of_the_line_is_prorated(self):
        line = ms._milestone_line(self._so_item(), 20)

        self.assertEqual(line["qty"], 8.0)
        self.assertEqual(line["rate"], 7500.0)
        self.assertEqual(line["amount"], 60000.0)
        self.assertEqual(line["portion"], 20.0)

    def test_the_derivation_of_the_line_carries_the_percent_once(self):
        description = ms._build_item_description(
            self._so_item(), frappe._dict(payment_term="Upfront"), 20
        )

        self.assertIn("Upfront", description)
        self.assertIn("40.00 @ 7,500.00 = 300,000.00", description)
        self.assertIn("8.00 × 7,500.00 = 60,000.00", description)
        self.assertNotIn("20.00%", description.split("This milestone:")[1])

    def test_the_guard_accepts_the_prorated_quantity(self):
        so_item = self._so_item()
        line = ms._milestone_line(so_item, 20)

        item = frappe._dict(
            qty=line["qty"],
            rate=line["rate"],
            amount=line["amount"],
            item_code=self.item_code,
        )
        item[ms.MILESTONE_PORTION_FIELD] = 20
        item[ms.CONTRACT_RATE_BILLING_FIELD] = 1

        self.assertIsNone(ms._invoice_amount_problem("INV-1", item, so_item, 20))

    def test_the_guard_refuses_a_quantity_that_is_not_the_milestone(self):
        so_item = self._so_item()

        item = frappe._dict(
            qty=9.0,
            rate=7500.0,
            amount=67500.0,
            item_code=self.item_code,
        )
        item[ms.MILESTONE_PORTION_FIELD] = 20
        item[ms.CONTRACT_RATE_BILLING_FIELD] = 1

        self.assertIsNotNone(ms._invoice_amount_problem("INV-1", item, so_item, 20))

    def test_the_override_keeps_the_amount_of_a_stock_line(self):
        row = frappe._dict(
            qty=8,
            rate=7_500,
            item_code=self.item_code,
            sales_order="SO-1",
            so_detail="SO-LINE",
            pd_custom_invoice_portion=20,
            pd_custom_milestone_contract_rate_billing=1,
            precision=lambda _: 2,
        )
        calculator = MilestoneTaxesAndTotals.__new__(MilestoneTaxesAndTotals)
        calculator.doc = Mock(items=[row])
        calculator.doc.get.side_effect = {"is_return": False}.get
        calculator.discount_amount_applied = False
        calculator._set_in_company_currency = Mock()

        def calculate_standard_amounts(self):
            for item in self.doc.items:
                item.net_rate = item.rate
                item.amount = item.net_amount = item.rate * (item.qty or -1)

        with patch.object(
            calculate_taxes_and_totals, "calculate_item_values", calculate_standard_amounts
        ):
            calculator.calculate_item_values()

        self.assertEqual(row.amount, 60_000)
        self.assertEqual(row.net_amount, 60_000)
        self.assertEqual(row.net_rate, 7_500)


class TestMilestoneStockOrder(FrappeTestCase):
    """The milestone invoices of a Sales Order of goods."""

    company: str
    customer: str
    item_code: str
    warehouse: str

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()

        if "erpnext" not in frappe.get_installed_apps():
            raise unittest.SkipTest("ERPNext is not installed on this site")

        cls.company, cls.warehouse = _company_with_warehouse()
        cls.customer = _first_customer()
        cls.item_code = _first_stock_item()

        if not (cls.company and cls.customer and cls.item_code):
            raise unittest.SkipTest("this site has no company, customer or stock item")

        if not cls.warehouse:
            raise unittest.SkipTest("this site has no warehouse that can deliver the goods")

    def tearDown(self) -> None:
        frappe.db.rollback()
        super().tearDown()

    def _sales_order(self) -> Any:
        so = frappe.get_doc(
            {
                "doctype": "Sales Order",
                "company": self.company,
                "customer": self.customer,
                "transaction_date": frappe.utils.add_days(frappe.utils.nowdate(), 1),
                "delivery_date": frappe.utils.add_days(frappe.utils.nowdate(), 10),
                "items": [
                    {
                        "item_code": self.item_code,
                        "qty": 10,
                        "rate": 1000,
                        "warehouse": self.warehouse,
                        "delivery_date": frappe.utils.add_days(frappe.utils.nowdate(), 10),
                    }
                ],
            }
        )

        try:
            so.insert()
        except frappe.ValidationError as error:
            message = str(error)
            if "milestone" in message.lower() or "invoice schedule" in message.lower():
                raise
            self.skipTest(f"this site cannot take the test order: {message}")

        so.set("pd_custom_enable_invoice_schedule", 1)

        for term, portion, days in (("Upfront", 40, 2), ("Delivery", 60, 5)):
            so.append(
                "pd_custom_invoice_schedule",
                {
                    "payment_term": term,
                    "invoice_portion": portion,
                    "invoice_date": frappe.utils.add_days(frappe.utils.nowdate(), days),
                    "milestone_source": "Manual",
                },
            )

        so.save()

        return so

    def test_the_milestones_deliver_a_part_of_the_quantity(self):
        so = self._sales_order()

        result = ms.generate_milestone_invoices(so.name)

        self.assertEqual(len(result["created"]), 2)

        invoices = [
            frappe.get_doc("Sales Invoice", row["sales_invoice"]) for row in result["created"]
        ]

        lines = [cast(list[Any], invoice.get("items") or [])[0] for invoice in invoices]

        quantities = sorted(flt(line.get("qty")) for line in lines)
        self.assertEqual(quantities, [4.0, 6.0])

        rates = sorted(flt(line.get("rate")) for line in lines)
        self.assertEqual(rates, [1000.0, 1000.0])

        amounts = sorted(flt(line.get("amount")) for line in lines)
        self.assertEqual(amounts, [4000.0, 6000.0])

        # the milestones together deliver the contract and no more
        self.assertEqual(sum(quantities), 10.0)
        self.assertEqual(sum(amounts), 10000.0)
