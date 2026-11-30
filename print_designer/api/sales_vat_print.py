"""The PDF of the Thai sales tax report (PP30) of Print Designer.

The report is rendered with Chrome.  The renderer is shared, so that every
caller prints the same document, and it takes the contract of the layout of
``print_designer/custom/sales_vat_print.py``.
"""

from typing import cast

import frappe
from frappe import _
from frappe.utils.pdf import get_chrome_pdf

from print_designer.custom.document_permission import require_document_read
from print_designer.custom.sales_vat_print import (
    LAYOUT_PATH,
    PRINT_FORMAT_NAME,
    build_sales_vat_report,
)

#: The page of the report.
PDF_OPTIONS = {
    "page-size": "A4",
    "margin-top": "12mm",
    "margin-bottom": "12mm",
    "margin-left": "12mm",
    "margin-right": "12mm",
}


def render_sales_vat_pdf(context) -> bytes:
    """The sales tax report of Print Designer as a PDF.

    The context is the contract of the layout of the report.
    """
    html = frappe.render_template(LAYOUT_PATH, context)
    pdf = get_chrome_pdf(PRINT_FORMAT_NAME, html, dict(PDF_OPTIONS), None, pdf_generator="chrome")
    if not pdf:
        frappe.throw(_("The sales tax report could not be rendered with Chrome."))
    return cast(bytes, pdf)


@frappe.whitelist()
def get_output_vat_pdf(company, from_date, to_date=None):
    """The sales tax report of a period as a PDF.

    The rows are the posted records of the ``Thai Sales VAT`` ledger of the
    company.  The caller needs the right to read the company.
    """
    require_document_read("Company", company)
    context = build_sales_vat_report(company, from_date, to_date)
    return render_sales_vat_pdf(context)
