"""The data of the Thai sales tax report (PP30) of Print Designer.

The report is the Thai ``รายงานภาษีขาย``: the itemised return of the output
VAT of one filing period.  Its rows are the posted records of the ``Thai
Sales VAT`` ledger, the same records that the Output VAT register of Print
Designer reads.

The module owns the contract of the layout of the report:

``tax_period``
    the Thai name of the month of the filing, for example ``มกราคม``
``tax_year``
    the Buddhist year of the filing, for example ``2569``
``company``
    the ``Company`` document of the filing
``branch_code``
    the branch code of the selling company; an empty value or ``00000``
    means the head office
``sales``
    the rows of the period
``total_goods_value`` and ``total_vat_amount``
    the totals of the rows

Every row of ``sales`` carries ``tax_invoice_no``, ``tax_invoice_date``,
``customer_name``, ``customer_tax_id``, ``head_office``, ``branch_code``,
``goods_value`` and ``vat_amount``.

Print Designer does not import Thai Business Suite.  The branch code of the
selling company is read through the company registration module of this app,
and the rows are read through the shared register of the sales VAT reports of
this app.
"""

import calendar
from datetime import date
from typing import Any, cast

import frappe
from frappe import _
from frappe.utils import flt, getdate

from print_designer.custom.thai_company_registration import get_company_registration
from print_designer.print_designer.report.sales_vat_register import get_register_rows

__all__ = [
    "BUDDHIST_ERA_OFFSET",
    "HEAD_OFFICE_BRANCH_CODE",
    "LAYOUT_PATH",
    "PRINT_FORMAT_NAME",
    "THAI_MONTH_NAMES",
    "build_sales_vat_report",
    "get_posted_sales_vat_rows",
    "get_sales_vat_print_data",
    "map_ledger_row",
    "period_label",
    "resolve_period",
]

THAI_MONTH_NAMES = {
    1: "มกราคม",
    2: "กุมภาพันธ์",
    3: "มีนาคม",
    4: "เมษายน",
    5: "พฤษภาคม",
    6: "มิถุนายน",
    7: "กรกฎาคม",
    8: "สิงหาคม",
    9: "กันยายน",
    10: "ตุลาคม",
    11: "พฤศจิกายน",
    12: "ธันวาคม",
}

BUDDHIST_ERA_OFFSET = 543

#: The branch code of the head office of a company.
HEAD_OFFICE_BRANCH_CODE = "00000"

#: The layout of the report, owned by Print Designer.
LAYOUT_PATH = "templates/print_formats/PP30/output_vat_report/output_vat_report.html"

#: The print format that renders the layout.
PRINT_FORMAT_NAME = "PP30 Output VAT Report"

#: The fields of the ledger that the report reads.
LEDGER_FIELDS = (
    "name",
    "posting_date",
    "tax_invoice_date",
    "vat_conversion_date",
    "tax_invoice_number",
    "invoice_no",
    "customer_name",
    "customer_tax_id",
    "customer_branch",
    "base_amount",
    "vat_amount",
)


def resolve_period(from_date, to_date=None) -> tuple[date, date]:
    """The first and the last day of the calendar month of the filing.

    The sales tax report is a monthly filing: a period that reaches into a
    second month is refused instead of being cut into two filings.
    """
    start = cast(date, getdate(from_date))
    end = cast(date, getdate(to_date)) if to_date else start
    if start > end:
        frappe.throw(_("From Date must be on or before To Date."))
    if (start.year, start.month) != (end.year, end.month):
        frappe.throw(
            _(
                "The sales tax report is a monthly filing. From Date and To Date "
                "must fall in the same calendar month."
            )
        )
    last_day = calendar.monthrange(start.year, start.month)[1]
    return start.replace(day=1), start.replace(day=last_day)


def get_posted_sales_vat_rows(company, start, end) -> list:
    """The posted output VAT records of the company in the period.

    Only the records that carry the output VAT as due are read; a record
    that was reversed keeps the type ``VAT Undue`` and stays out of the
    return.
    """
    if not company:
        return []
    return get_register_rows(
        "Thai Sales VAT",
        {"company": company, "from_date": start, "to_date": end},
        list(LEDGER_FIELDS),
        due=True,
    )


def period_label(start, end=None) -> dict[str, str]:
    """The statutory period of the report.

    The form of the Thai tax names the month in Thai and the year in the
    Buddhist era, so a report that is filed for the Gregorian year 2026 reads
    ``สิงหาคม 2569``.
    """
    first, _last = resolve_period(start, end)
    return {
        "tax_period": THAI_MONTH_NAMES[first.month],
        "tax_year": str(first.year + BUDDHIST_ERA_OFFSET),
        "tax_year_gregorian": str(first.year),
    }


def map_ledger_row(row) -> dict[str, Any]:
    """The row of the report from one record of the ledger."""
    branch_code = (row.get("customer_branch") or "").strip()
    tax_invoice_date = row.get("tax_invoice_date") or row.get("posting_date")
    return {
        "tax_invoice_no": row.get("tax_invoice_number") or row.get("invoice_no") or "",
        "tax_invoice_date": getdate(tax_invoice_date) if tax_invoice_date else None,
        "customer_name": row.get("customer_name") or "",
        "customer_tax_id": row.get("customer_tax_id") or "",
        "head_office": not branch_code,
        "branch_code": branch_code,
        "goods_value": flt(row.get("base_amount")),
        "vat_amount": flt(row.get("vat_amount")),
    }


def build_sales_vat_report(company, from_date, to_date=None) -> dict[str, Any]:
    """The data of the sales tax report of one period."""
    start, end = resolve_period(from_date, to_date)
    rows = get_posted_sales_vat_rows(company, start, end)
    sales = [map_ledger_row(row) for row in rows]
    registration = get_company_registration(company, end)
    company_doc = (
        frappe.get_doc("Company", company) if frappe.db.exists("Company", company) else None
    )
    label = period_label(start, end)
    return {
        "tax_period": label["tax_period"],
        "tax_year": label["tax_year"],
        "tax_year_gregorian": label["tax_year_gregorian"],
        "company": company_doc,
        "company_name": company_doc.get("company_name") if company_doc else (company or ""),
        "company_tax_id": company_doc.get("tax_id") if company_doc else "",
        "branch_code": registration.branch_code or "",
        "sales": sales,
        "total_goods_value": sum(flt(sale["goods_value"]) for sale in sales),
        "total_vat_amount": sum(flt(sale["vat_amount"]) for sale in sales),
    }


def get_sales_vat_print_data(doc=None, method=None) -> dict[str, Any]:
    """The data of the sales tax report for a print format.

    The document is the entry point of the filing: a Sales Invoice or a
    record of the ledger.  The period of the report is the calendar month of
    the tax invoice of that document, the same month that the register of
    Print Designer reads.
    """
    company, period_date = document_period(doc)
    if not company or not period_date:
        return build_sales_vat_report(company, getdate(), getdate())
    return build_sales_vat_report(company, period_date, period_date)


def document_period(doc) -> tuple[str | None, date | None]:
    """The company and the date of the period of a document."""
    if not doc:
        return None, None

    doctype = doc.get("doctype")
    if doctype == "Thai Sales VAT":
        sales_invoice = cast(str | None, doc.get("sales_invoice"))
        company = (
            cast(str | None, frappe.db.get_value("Sales Invoice", sales_invoice, "company"))
            if sales_invoice
            else None
        )
        return company, _as_date(doc.get("tax_invoice_date") or doc.get("posting_date"))

    if doctype == "Sales Invoice":
        company = cast(str | None, doc.get("company"))
        return company, _as_date(
            tax_invoice_date_of_invoice(doc.get("name")) or doc.get("posting_date")
        )

    return cast(str | None, doc.get("company")), _as_date(doc.get("posting_date"))


def tax_invoice_date_of_invoice(sales_invoice) -> date | None:
    """The date of the tax invoice of the ledger record of a sales invoice."""
    if not sales_invoice:
        return None
    return _as_date(
        frappe.db.get_value("Thai Sales VAT", {"sales_invoice": sales_invoice}, "tax_invoice_date")
    )


def _as_date(value) -> date | None:
    """The value as a date, or nothing when it is empty."""
    return cast(date, getdate(value)) if value else None
