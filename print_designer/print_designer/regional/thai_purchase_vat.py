# Copyright (c) 2026, AWS Solution Ltd. and contributors
# For license information, please see license.txt

"""Compatibility shim of the purchase VAT writer.

The writer of the Thai input VAT lives in ``print_designer.regional``.  This
module keeps the older dotted path importable for the callers that still use
it, without a second copy of the behaviour.
"""

from print_designer.regional.thai_purchase_vat import (  # noqa: F401
    _create_input_vat_undue,
    _create_thai_purchase_vat,
    _get_tax_base_amount,
    _purchase_invoice_company,
    check_has_tax_invoice,
    check_if_import_clearance_pi,
    check_if_service_purchase,
    create_purchase_vat_records,
    get_thai_vat_summary,
    get_vat_months_years,
    handle_purchase_invoice_cancellation,
    mark_original_received,
    update_vat_from_payment_entry,
)

__all__ = [
    "check_if_service_purchase",
    "check_if_import_clearance_pi",
    "check_has_tax_invoice",
    "create_purchase_vat_records",
    "handle_purchase_invoice_cancellation",
    "mark_original_received",
    "get_thai_vat_summary",
    "get_vat_months_years",
    "update_vat_from_payment_entry",
]
