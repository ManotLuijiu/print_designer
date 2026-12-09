# Copyright (c) 2026, Frappe Technologies Pvt Ltd. and contributors
# For license information, please see license.txt
"""The quantity and the amount of a milestone invoice line.

A service item keeps the quantity of the contract: a milestone bills a part of
the contract, it does not deliver a part of the service.  The portion of the
milestone decides the amount of the line.

A stock item delivers a part of the quantity.  The quantity of the line is
prorated by the portion of the milestone and the amount follows from that
quantity.  The portion is not applied to the amount a second time, so a line
of goods bills the same value as a line of services.

Both the generator and the check of a milestone invoice use this module, so
the invoice that is written and the invoice that is accepted are the same
thing.
"""

import frappe
from frappe.utils import flt


def is_a_stock_item(item_code) -> bool:
    """Whether the item delivers goods.

    Frappe keeps the lookup for the length of the request, so every line of
    an order costs one read.
    """
    if not item_code:
        return False

    return bool(frappe.get_cached_value("Item", item_code, "is_stock_item"))


def the_milestone_quantity(
    contract_qty, portion, stock_line: bool, precision: int | None = None
) -> float:
    """The quantity that a milestone line bills."""
    qty = flt(contract_qty)

    if not stock_line:
        return qty

    return flt(qty * flt(portion) / 100, precision)


def the_milestone_amount(
    qty, rate, portion, stock_line: bool, precision: int | None = None
) -> float:
    """The amount that a milestone line bills."""
    quantity = flt(qty)
    price = flt(rate)

    if stock_line:
        return flt(quantity * price, precision)

    return flt(quantity * price * flt(portion) / 100, precision)
