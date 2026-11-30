"""Input VAT entries recorded in the Thai Purchase VAT ledger."""

from print_designer.print_designer.report.purchase_vat_register import (
    get_purchase_vat_rows,
)
from print_designer.print_designer.report.vat_report_columns import make_columns

COLUMNS = (
    ("report_date", "VAT Date", "Date", None, 105),
    ("name", "Thai Purchase VAT", "Link", "Thai Purchase VAT", 155),
    ("purchase_invoice", "Purchase Invoice", "Link", "Purchase Invoice", 145),
    ("tax_invoice_number", "Tax Invoice Number", "Data", None, 145),
    ("bill_series", "Bill Series", "Data", None, 100),
    ("bill_no", "Bill No", "Data", None, 120),
    ("supplier_name", "Supplier", "Data", None, 170),
    ("supplier_tax_id", "Supplier Tax ID", "Data", None, 130),
    ("supplier_branch", "Supplier Branch", "Data", None, 120),
    ("base_amount", "Base Amount", "Float", None, 120),
    ("vat_amount", "VAT Amount", "Float", None, 115),
    ("total_amount", "Total Amount", "Float", None, 120),
    ("vat_type", "VAT Type", "Data", None, 110),
    ("is_input_vat_used", "Input VAT Used", "Check", None, 115),
)


def execute(filters=None):
    fields = [field for field, *_ in COLUMNS if field != "report_date"]
    return make_columns(COLUMNS), get_purchase_vat_rows(filters, fields)
