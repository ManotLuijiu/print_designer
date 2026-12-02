from unittest.mock import Mock, patch

import frappe
import pytest
from erpnext.controllers.taxes_and_totals import calculate_taxes_and_totals

from print_designer.overrides.milestone_sales_invoice import MilestoneTaxesAndTotals


@pytest.mark.parametrize(
    ("qty", "is_return", "expected"),
    [(40, False, 90_000), (-40, True, -90_000), (0, True, -2_250)],
)
def test_milestone_keeps_contract_rate_and_bills_the_portion(qty, is_return, expected):
    milestone = frappe._dict(
        qty=qty,
        rate=7_500,
        sales_order="SO-1",
        so_detail="SO-LINE",
        pd_custom_invoice_portion=30,
        pd_custom_milestone_contract_rate_billing=1,
        precision=lambda _: 2,
    )
    legacy = frappe._dict(milestone, rate=2_250, pd_custom_milestone_contract_rate_billing=0)
    regular = frappe._dict(qty=1, rate=100, precision=lambda _: 2)
    calculator = MilestoneTaxesAndTotals.__new__(MilestoneTaxesAndTotals)
    calculator.doc = Mock(items=[milestone, legacy, regular])
    calculator.doc.get.side_effect = {"is_return": is_return}.get
    calculator.discount_amount_applied = False
    calculator._set_in_company_currency = Mock()

    def calculate_standard_amounts(self):
        for row in self.doc.items:
            row.net_rate = row.rate
            row.amount = row.net_amount = row.rate * (row.qty or -1)

    with patch.object(calculate_taxes_and_totals, "calculate_item_values", calculate_standard_amounts):
        calculator.calculate_item_values()

    assert milestone.rate == 7_500
    assert milestone.qty == qty
    assert milestone.amount == milestone.net_amount == expected
    assert milestone.net_rate == 2_250
    assert legacy.rate == 2_250
    assert legacy.amount == legacy.net_amount == expected
    assert regular.amount == 100
    calculator._set_in_company_currency.assert_called_once_with(
        milestone, ["amount", "net_amount", "net_rate"]
    )
