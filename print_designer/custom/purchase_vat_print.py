"""The data of the Thai purchase VAT print format (รายงานภาษีซื้อ).

The rows come from the ``Thai Purchase VAT`` ledger of Print Designer, the
same rows that the ``Input VAT Register`` report shows.  The print format
itself carries the statutory labels of the book, this module only collects the
values.
"""

import calendar
from datetime import date
from typing import cast

import frappe
from frappe import _
from frappe.defaults import get_user_default
from frappe.utils import flt, fmt_money, format_date, get_fullname, nowdate

from print_designer.print_designer.report.purchase_vat_register import (
    get_purchase_vat_rows,
)

# The Thai tax book of the purchase side prints 25 entries on a page.
ENTRIES_PER_PAGE = 25

FIELDS = (
    "name",
    "purchase_invoice",
    "tax_invoice_number",
    "bill_date",
    "bill_no",
    "bill_series",
    "supplier_name",
    "supplier_tax_id",
    "supplier_branch",
    "base_amount",
    "vat_amount",
    "total_amount",
)


def _request_filters():
    """The filters of the request, empty outside of a request."""
    form_dict = getattr(frappe.local, "form_dict", None) or {}
    return frappe._dict(form_dict)


def _month_of(doc):
    """The month and the year of the report.

    The document of the ledger carries its own period.  A print that is
    started from the report view carries the period in the request.
    """
    month = None
    year = None
    if doc:
        month = doc.get("vat_month")
        year = doc.get("vat_year")
    if not month or not year:
        request_filters = _request_filters()
        month = month or request_filters.get("vat_month")
        year = year or request_filters.get("vat_year")
    return month, year


def _company_of(doc):
    """The company of the report."""
    company = doc.get("purchase_for_company") if doc else None
    if not company:
        company = _request_filters().get("company")
    if not company:
        company = get_user_default("Company")
    if not company:
        frappe.throw(_("Company is mandatory."))
    return company


def _period_of(month, year):
    """The first and the last day of a calendar month."""
    today = date.today()
    month = _as_int(month) or today.month
    year = _as_int(year) or today.year
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def _as_int(value):
    """The number of a value, 0 when the value is not a number."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _branch_display(branch):
    """The display of a branch code of a supplier."""
    code = str(branch or "00000")
    if code == "00000":
        return "สำนักงานใหญ่"
    return f"สาขาที่ {code.lstrip('0') or code}"


def _page_entries(rows, currency):
    """The entries of a page, padded to the size of the page."""
    entries = []
    for index, row in enumerate(rows, 1):
        entries.append(
            {
                "idx": index,
                "bill_date_thai": format_date(row.bill_date, "dd/MM/yyyy") if row.bill_date else "",
                "bill_no": row.bill_no or "",
                "bill_series": row.bill_series or "",
                "supplier_name": row.supplier_name or "",
                "supplier_tax_id": row.supplier_tax_id or "",
                "branch_display": _branch_display(row.supplier_branch),
                "base_amount_formatted": fmt_money(flt(row.base_amount), currency=currency),
                "vat_amount_formatted": fmt_money(flt(row.vat_amount), currency=currency),
            }
        )
    return entries


def _pages(entries):
    """The pages of the report."""
    pages = []
    total_pages = max(1, -(-len(entries) // ENTRIES_PER_PAGE))
    for number in range(total_pages):
        page_entries = entries[number * ENTRIES_PER_PAGE : (number + 1) * ENTRIES_PER_PAGE]
        pages.append(
            {
                "page_number": number + 1,
                "total_pages": total_pages,
                "entries": page_entries,
                "is_last_page": number == total_pages - 1,
            }
        )
    return pages


def get_purchase_vat_print_data(doc=None, method=None):
    """The values of the purchase VAT book of a company.

    ``doc`` is the ``Thai Purchase VAT`` document of the print.  The period of
    the book is the calendar month of that document.
    """
    company = _company_of(doc)
    month, year = _month_of(doc)
    from_date, to_date = _period_of(month, year)

    company_doc = frappe.get_doc("Company", cast(str, company))
    currency = cast(str, company_doc.get("default_currency") or "THB")

    rows = get_purchase_vat_rows(
        {"company": company, "from_date": from_date, "to_date": to_date},
        FIELDS,
    )

    entries = _page_entries(rows, currency)
    total_base_amount = sum(flt(row.base_amount) for row in rows)
    total_vat_amount = sum(flt(row.vat_amount) for row in rows)

    return {
        "company_name": company_doc.get("company_name"),
        "company_tax_id": company_doc.get("tax_id") or "",
        "vat_month": str(month or ""),
        "vat_year": str(year or ""),
        "vat_year_buddhist": int(year) + 543 if year else "",
        "currency": currency,
        "pages": _pages(entries),
        "total_entries": len(entries),
        "total_base_amount": fmt_money(total_base_amount, currency=currency),
        "total_vat_amount": fmt_money(total_vat_amount, currency=currency),
        "prepared_by": get_fullname(),
        "preparation_date": format_date(nowdate(), "dd/MM/yyyy"),
    }
