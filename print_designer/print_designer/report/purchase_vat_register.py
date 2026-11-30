"""Shared filters for the Thai purchase VAT registers (input VAT).

The purchase side of the Thai VAT uses two ledgers of Print Designer:

- ``Thai Purchase VAT`` holds the tax invoices whose original was received.
  It is not submittable, so ``docstatus`` is always 0 and a row is never
  filtered by it.  A cancelled row carries ``workflow_state = "Cancelled"``.
- ``Input VAT Undue`` holds the copy invoices that wait for their original.
  It declares no company and no period, so the company of a row is resolved
  through its Purchase Invoice.
"""

from datetime import date
from typing import cast

import frappe
from frappe import _
from frappe.utils import getdate

CANCELLED = "Cancelled"


class Period:
    """A date range of a report filter.

    An empty period keeps every row.  The comparison lives in one place so
    that a caller never has to narrow an optional date.
    """

    def __init__(self, start: date | None = None, end: date | None = None) -> None:
        self.start = start
        self.end = end

    @property
    def is_empty(self):
        return self.start is None and self.end is None

    def contains(self, value):
        """True when the date of a row falls inside the period."""
        if self.is_empty:
            return True
        if not value:
            return False
        moment = cast(date, getdate(value))
        start = self.start
        end = self.end
        if start and moment < start:
            return False
        if end and moment > end:
            return False
        return True


def resolve_period(filters, *, monthly=False):
    """Return the :class:`Period` of a report filter.

    ``monthly`` keeps the statutory rule of the purchase VAT book: the filing
    covers one calendar month, so a range that spans two months is refused.
    """
    filters = frappe._dict(filters or {})
    from_date = filters.get("from_date")
    to_date = filters.get("to_date")

    if bool(from_date) != bool(to_date):
        frappe.throw(_("From Date and To Date must be given together."))
    if not from_date:
        return Period()

    start = cast(date, getdate(from_date))
    end = cast(date, getdate(to_date))
    if start > end:
        frappe.throw(_("From Date must be on or before To Date."))
    if monthly and (start.year, start.month) != (end.year, end.month):
        frappe.throw(
            _(
                "The purchase VAT book is a monthly filing. From Date and To Date "
                "must fall in the same calendar month."
            )
        )
    return Period(start, end)


def get_purchase_vat_rows(filters, fields):
    """Rows of the ``Thai Purchase VAT`` ledger of the selected company."""
    filters = frappe._dict(filters or {})
    company = filters.get("company")
    if not company:
        frappe.throw(_("Company is mandatory."))

    period = resolve_period(filters, monthly=True)

    ledger_filters = {"purchase_for_company": company}
    if filters.get("purchase_invoice"):
        ledger_filters["purchase_invoice"] = filters.purchase_invoice

    fields = list(dict.fromkeys(list(fields) + ["workflow_state", "bill_date", "posting_date"]))
    rows = frappe.get_list(
        "Thai Purchase VAT", filters=ledger_filters, fields=fields, limit_page_length=0
    )

    result = []
    for row in rows:
        if (row.workflow_state or "") == CANCELLED:
            continue
        row_date = row.bill_date or row.posting_date
        if not period.contains(row_date):
            continue
        row.report_date = row_date
        result.append(row)
    return sorted(result, key=lambda row: (str(row.report_date or ""), row.name))


def get_input_vat_undue_rows(filters, fields):
    """Rows of the ``Input VAT Undue`` ledger of the selected company.

    The ledger carries no company, so the company of a row is resolved through
    the Purchase Invoice that the row belongs to.
    """
    filters = frappe._dict(filters or {})
    company = filters.get("company")
    if not company:
        frappe.throw(_("Company is mandatory."))

    period = resolve_period(filters)

    invoice_filters = {"company": company, "docstatus": 1}
    if filters.get("purchase_invoice"):
        invoice_filters["name"] = filters.purchase_invoice
    invoices = frappe.get_list(
        "Purchase Invoice", filters=invoice_filters, pluck="name", limit_page_length=0
    )
    if not invoices:
        return []

    fields = list(dict.fromkeys(list(fields) + ["status", "posting_date"]))
    rows = frappe.get_list(
        "Input VAT Undue",
        filters={"purchase_invoice": ["in", invoices]},
        fields=fields,
        limit_page_length=0,
    )

    result = []
    for row in rows:
        if (row.status or "") == CANCELLED:
            continue
        row_date = row.posting_date
        if not period.contains(row_date):
            continue
        row.report_date = row_date
        result.append(row)
    return sorted(result, key=lambda row: (str(row.report_date or ""), row.name))
