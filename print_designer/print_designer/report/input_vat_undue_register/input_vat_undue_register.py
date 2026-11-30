"""Input VAT Undue balances and retained conversion history."""

from print_designer.print_designer.report.purchase_vat_register import (
    get_input_vat_undue_rows,
)
from print_designer.print_designer.report.vat_report_columns import make_columns

COLUMNS = (
    ("posting_date", "Posting Date", "Date", None, 105),
    ("name", "Input VAT Undue", "Link", "Input VAT Undue", 155),
    ("purchase_invoice", "Purchase Invoice", "Link", "Purchase Invoice", 145),
    ("tax_invoice_number", "Tax Invoice Number", "Data", None, 145),
    ("tax_invoice_date", "Tax Invoice Date", "Date", None, 115),
    ("bill_series", "Bill Series", "Data", None, 100),
    ("bill_no", "Bill No", "Data", None, 120),
    ("supplier_name", "Supplier", "Data", None, 170),
    ("supplier_tax_id", "Supplier Tax ID", "Data", None, 130),
    ("supplier_branch", "Supplier Branch", "Data", None, 120),
    ("base_amount", "Base Amount", "Float", None, 120),
    ("vat_amount", "VAT Amount", "Float", None, 115),
    ("total_amount", "Total Amount", "Float", None, 120),
    ("status", "Status", "Data", None, 175),
    ("has_original", "Has Original", "Check", None, 110),
    ("source_doctype", "Source", "Data", None, 135),
    ("converted_date", "Converted On", "Date", None, 105),
)


def execute(filters=None):
    fields = [field for field, *_ in COLUMNS]
    return make_columns(COLUMNS), get_input_vat_undue_rows(filters, fields)
