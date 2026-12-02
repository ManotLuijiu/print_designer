"""Apply milestone billing to Sales Invoice totals before ERPNext computes taxes."""

from erpnext.controllers.taxes_and_totals import calculate_taxes_and_totals
from frappe.utils import cint, flt

from print_designer.commands.install_milestone_invoice_item_fields import (
    CONTRACT_RATE_BILLING_FIELD,
    FIELDNAME,
)


def contract_rate_billing_portion(item):
    if cint(item.get(CONTRACT_RATE_BILLING_FIELD)) and item.get("sales_order") and item.get("so_detail"):
        return flt(item.get(FIELDNAME))
    return 0


class MilestoneSalesInvoice:
    def calculate_taxes_and_totals(self):
        if self.get("is_consolidated") or not any(
            contract_rate_billing_portion(item) for item in self.get("items") or []
        ):
            return super().calculate_taxes_and_totals()

        MilestoneTaxesAndTotals(self)
        self.calculate_commission()
        self.calculate_contribution()


class MilestoneTaxesAndTotals(calculate_taxes_and_totals):
    def calculate_item_values(self):
        super().calculate_item_values()
        if self.doc.get("is_consolidated") or self.discount_amount_applied:
            return

        for item in self.doc.items:
            portion = contract_rate_billing_portion(item)
            if not portion:
                continue

            billed_rate = item.rate * portion / 100
            qty = self.get_billed_qty(item)
            if not qty and self.doc.get("is_return"):
                qty = -1
            elif not qty and self.doc.get("is_debit_note"):
                qty = 1

            item.amount = item.net_amount = flt(qty * item.rate * portion / 100, item.precision("amount"))
            item.net_rate = flt(billed_rate, item.precision("net_rate"))
            self._set_in_company_currency(item, ["amount", "net_amount", "net_rate"])
