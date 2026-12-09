"""Resolve the contract rates displayed on milestone Sales Invoices."""

from decimal import Decimal
from numbers import Real

import frappe
from frappe.utils import flt

from print_designer.commands.install_milestone_invoice_item_fields import (
    CONTRACT_RATE_BILLING_FIELD,
)


def get_milestone_contract_rates(invoice):
    if not invoice or isinstance(invoice, str) or invoice.get("doctype") != "Sales Invoice":
        return {}

    order_items = {}
    rates = {}
    for row in invoice.get("items") or []:
        if row.get(CONTRACT_RATE_BILLING_FIELD):
            continue
        order_name = row.get("sales_order")
        order_item_name = row.get("so_detail")
        if not (order_name and order_item_name and flt(row.get("pd_custom_invoice_portion")) > 0):
            continue

        if order_name not in order_items:
            order_items[order_name] = _get_readable_order_items(order_name)

        source = order_items[order_name].get(order_item_name)
        if source and source.get("item_code") == row.get("item_code"):
            rate = source.get("rate")
            if isinstance(rate, (Real, Decimal)):
                rates[row.get("name")] = rate

    return rates


def _get_readable_order_items(order_name):
    try:
        order = frappe.get_doc("Sales Order", order_name)
    except frappe.DoesNotExistError:
        return {}
    if not order.has_permission("read"):
        return {}

    order.apply_fieldlevel_read_permissions()
    return {item.name: item for item in order.get("items") or []}
