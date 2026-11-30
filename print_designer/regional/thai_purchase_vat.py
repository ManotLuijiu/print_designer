# Copyright (c) 2026, AWS Solution Ltd. and contributors
# For license information, please see license.txt

"""
Thai Purchase VAT Management

Two-doctype architecture for Input VAT:
  - Thai Purchase VAT  = Source of Truth (original tax invoice received)
  - Input VAT Undue   = Pending (copy tax invoice — waiting for original)

Flow:
  PI submitted
    ├── Import Clearance PI  → Input VAT Undue (copy, source_doctype=Import Clearance)
    ├── Service purchase     → Input VAT Undue (copy, source_doctype=Service)
    └── Regular purchase    → Thai Purchase VAT (original, vat_type=General)
                                (only if tax invoice received immediately)

  Input VAT Undue "Got Original" ticked
    └── Creates Thai Purchase VAT (vat_type=Undue)
"""

from datetime import date
from typing import cast

import frappe
from frappe import _
from frappe.defaults import get_user_default
from frappe.utils import flt, getdate, nowdate


def check_if_service_purchase(doc):
    """Check if Purchase Invoice contains service items based on item type or group."""
    items = doc.get("items")
    if not items:
        return False

    for item in items:
        if hasattr(item, "is_service_item") and item.is_service_item:
            return True
        if item.item_code:
            item_doc = frappe.get_cached_value(
                "Item", item.item_code, ["is_stock_item", "item_group"], as_dict=True
            )
            if item_doc:
                if not item_doc.is_stock_item:
                    return True
                if item_doc.item_group and any(
                    keyword in item_doc.item_group.lower()
                    for keyword in ["service", "consulting", "maintenance"]
                ):
                    return True
    return False


def check_if_import_clearance_pi(doc):
    """Check if this PI is from Import Clearance (tbs_custom_po_type == 'Import')."""
    return getattr(doc, "tbs_custom_po_type", None) == "Import"


def check_has_tax_invoice(doc):
    """Check if PI has tax invoice received (immediate or via pd_custom fields)."""
    return bool(getattr(doc, "pd_custom_tax_invoice_received", 0))


def create_the_original_vat_row(doc, vat_type=None):
    """Write the row of the ledger of the original tax invoices of an invoice.

    The page that reconciles the original of a tax invoice asks this
    function, so that the ledger of the original invoices has one writer and
    one amount.  The name of the row is returned; an invoice that already has
    a row keeps it.

    The tax of the row is the tax of the invoice.  The field of the ledger
    fetches it from the invoice, so the writer cannot change it.
    """
    if vat_type is None:
        vat_type = "Import" if check_if_import_clearance_pi(doc) else "General"

    _create_thai_purchase_vat(doc, vat_type=vat_type)

    return frappe.db.get_value(
        "Thai Purchase VAT", {"purchase_invoice": doc.name}, "name"
    )


def _purchase_invoice_company(purchase_invoice):
    """The company of a Purchase Invoice.

    The ledgers of the input VAT carry no company of their own, so the
    company of a row is resolved through the invoice of the row.
    """
    if not purchase_invoice:
        return None
    return frappe.db.get_value("Purchase Invoice", purchase_invoice, "company")


def _as_date(value):
    """The date of a value that a document stores (date, datetime or text)."""
    if not value:
        return None
    return cast(date, getdate(cast(str, value)))


def purchase_vat_dates_of_the_purchase_invoice(purchase_invoice, fallback_date=None):
    """The dates of a purchase invoice that the ledger of the purchase VAT uses.

    The ledger of the purchase VAT fetches the date of the bill and the
    posting date from the purchase invoice, and the register of the purchase
    VAT selects the rows of a month by the date of the bill.  The statutory
    period of a row therefore follows the same date, so that the book of the
    purchase VAT never carries a row of one month under the label of another
    month.

    The fallback date is used when the purchase invoice carries no date at
    all.  The month and the year are empty when no date can be found.
    """
    if not purchase_invoice:
        moment = _as_date(fallback_date)
        return {
            "bill_date": None,
            "posting_date": None,
            "vat_month": str(moment.month) if moment else None,
            "vat_year": str(moment.year) if moment else None,
        }
    dates = cast(
        dict,
        frappe.db.get_value(
            "Purchase Invoice",
            purchase_invoice,
            ["bill_date", "posting_date"],
            as_dict=True,
        )
        or {},
    )
    bill_date = dates.get("bill_date")
    posting_date = dates.get("posting_date")
    moment = _as_date(bill_date) or _as_date(posting_date) or _as_date(fallback_date)
    return {
        "bill_date": bill_date,
        "posting_date": posting_date,
        "vat_month": str(moment.month) if moment else None,
        "vat_year": str(moment.year) if moment else None,
    }


# =============================================================================
# CREATE VAT RECORDS — on PI submit
# =============================================================================


def create_purchase_vat_records(doc, method):
    """
    Create Input VAT record on Purchase Invoice submit.

    Routing logic:
      - Import Clearance PI  → Input VAT Undue (copy, source_doctype=Import Clearance)
      - Service purchase     → Input VAT Undue (copy, source_doctype=Service)
      - Regular purchase     → Thai Purchase VAT (original, vat_type=General)
                                (only when tax invoice received immediately)

    All Import Clearance PIs land in Input VAT Undue first (copy invoice).
    User marks "Got Original" later → Thai Purchase VAT created then.
    """
    if doc.doctype != "Purchase Invoice" or doc.docstatus != 1:
        return

    if flt(doc.get("base_total_taxes_and_charges")) <= 0:
        return

    # Route: Import Clearance PI → Input VAT Undue
    if check_if_import_clearance_pi(doc):
        _create_input_vat_undue(doc, source_doctype="Import Clearance")
        return

    # Route: Service purchase → Input VAT Undue (copy, waiting for original)
    if check_if_service_purchase(doc):
        if check_has_tax_invoice(doc):
            # Has tax invoice → create Thai Purchase VAT directly (original)
            _create_thai_purchase_vat(doc, vat_type="General")
        else:
            # No tax invoice → Input VAT Undue (copy)
            _create_input_vat_undue(doc, source_doctype="Service")
        return

    # Route: Regular purchase → Thai Purchase VAT (original, tax invoice already received)
    _create_thai_purchase_vat(doc, vat_type="General")


# =============================================================================
# INPUT VAT UNDUE
# =============================================================================


def _create_input_vat_undue(doc, source_doctype=None):
    """Create Input VAT Undue record (copy tax invoice — pending original)."""
    existing = frappe.db.exists("Input VAT Undue", {"purchase_invoice": doc.name})
    if existing:
        return

    vat_record = frappe.new_doc("Input VAT Undue")
    vat_record.set("purchase_invoice", doc.name)
    vat_record.set("supplier", doc.get("supplier"))
    vat_record.set("supplier_name", doc.get("supplier_name"))
    vat_record.set("posting_date", doc.get("posting_date"))

    # Tax invoice info (may be empty — copy invoice)
    vat_record.set(
        "tax_invoice_number",
        getattr(doc, "pd_custom_tax_invoice_number", None)
        or getattr(doc, "tax_invoice_number", None)
        or doc.get("bill_no")
        or "",
    )
    vat_record.set(
        "tax_invoice_date",
        getattr(doc, "pd_custom_tax_invoice_date", None)
        or getattr(doc, "tax_invoice_date", None)
        or doc.get("bill_date")
        or None,
    )
    vat_record.set("bill_no", doc.get("bill_no") or "")
    if hasattr(doc, "dgs_custom_bill_series"):
        vat_record.set("bill_series", getattr(doc, "dgs_custom_bill_series", "") or "")

    # Amounts — use the correct tax_base_amount
    vat_record.set("base_amount", _get_tax_base_amount(doc))
    vat_record.set("vat_amount", flt(doc.get("base_total_taxes_and_charges")))
    vat_record.set("total_amount", flt(doc.get("base_grand_total")))

    # Supplier info
    supplier = doc.get("supplier")
    if supplier:
        try:
            supplier_doc = frappe.get_doc("Supplier", supplier)
            vat_record.set("supplier_tax_id", getattr(supplier_doc, "tax_id", None) or "")
            vat_record.set(
                "supplier_branch",
                getattr(supplier_doc, "pd_custom_branch_code", None) or "00000",
            )
        except Exception:
            vat_record.set("supplier_tax_id", getattr(doc, "tax_id", None) or "")
            vat_record.set("supplier_branch", "00000")

    # The ledger declares no company and no period: the company of a row is
    # resolved through its Purchase Invoice and the period through the
    # posting date of that invoice.

    # New fields for the two-doctype flow
    vat_record.set("status", "Pending")
    vat_record.set("has_original", 0)
    vat_record.set("source_doctype", source_doctype or "Purchase Invoice")

    # Account
    vat_record.set(
        "input_vat_account",
        frappe.get_value("Company", doc.get("company"), "default_input_vat_undue_account"),
    )

    vat_record.flags.ignore_permissions = True

    try:
        vat_record.insert()
        frappe.msgprint(
            f"Input VAT Undue record created: {vat_record.name}",
            title="Input VAT Undue Created",
            indicator="green",
        )
    except Exception as e:
        frappe.log_error(f"Error creating Input VAT Undue: {str(e)}", "VAT Creation Error")


def _get_tax_base_amount(doc):
    """Get the correct tax base amount from PI, trying multiple sources."""
    # Try pd_custom_tax_base_amount first
    val = getattr(doc, "pd_custom_tax_base_amount", None)
    if val:
        return flt(val)

    # Try tax_base_amount field
    val = getattr(doc, "tax_base_amount", None)
    if val:
        return flt(val)

    # Fallback: calculate from net total and taxes
    # VAT = base_total_taxes_and_charges; base = VAT / 0.07
    vat = flt(doc.get("base_total_taxes_and_charges"))
    if vat and vat > 0:
        # Assume 7% standard rate
        return round(vat / 0.07, 2)

    # Last fallback: base_net_total
    return flt(doc.get("base_net_total")) or 0


# =============================================================================
# THAI PURCHASE VAT
# =============================================================================


def _create_thai_purchase_vat(doc, vat_type="General"):
    """Create Thai Purchase VAT record (original tax invoice received)."""
    # Prevent duplicate: one record per PI
    existing = frappe.get_value("Thai Purchase VAT", {"purchase_invoice": doc.name}, "name")
    if existing:
        return

    thai_vat = frappe.new_doc("Thai Purchase VAT")
    thai_vat.set("purchase_invoice", doc.name)
    thai_vat.set(
        "purchase_for_company",
        doc.get("company") or get_user_default("Company"),
    )
    thai_vat.set("purchase_for_branch", "00000")

    # Core invoice info
    thai_vat.set("supplier", doc.get("supplier"))
    thai_vat.set("supplier_name", doc.get("supplier_name"))
    thai_vat.set("bill_date", doc.get("bill_date") or doc.get("posting_date"))
    thai_vat.set("bill_no", doc.get("bill_no") or "")
    thai_vat.set("posting_date", doc.get("posting_date"))

    # Tax invoice details
    thai_vat.set(
        "tax_invoice_number",
        getattr(doc, "pd_custom_tax_invoice_number", None)
        or getattr(doc, "tax_invoice_number", None)
        or doc.get("bill_no")
        or "",
    )
    thai_vat.set(
        "tax_invoice_date",
        getattr(doc, "pd_custom_tax_invoice_date", None)
        or getattr(doc, "tax_invoice_date", None)
        or doc.get("bill_date")
        or None,
    )

    # Tax base amount
    thai_vat.set("tax_base_amount", _get_tax_base_amount(doc))

    # Amounts
    thai_vat.set("base_amount", flt(doc.get("base_net_total")))
    thai_vat.set("vat_amount", flt(doc.get("base_total_taxes_and_charges")))
    thai_vat.set("total_amount", flt(doc.get("base_grand_total")))

    # Supplier info
    supplier = doc.get("supplier")
    if supplier:
        try:
            supplier_doc = frappe.get_doc("Supplier", supplier)
            thai_vat.set(
                "supplier_name",
                supplier_doc.get("supplier_name") or doc.get("supplier_name"),
            )
            thai_vat.set("supplier_tax_id", getattr(supplier_doc, "tax_id", None) or "")
            thai_vat.set(
                "supplier_branch",
                getattr(supplier_doc, "pd_custom_branch_code", None) or "00000",
            )
        except Exception:
            thai_vat.set("supplier_name", doc.get("supplier_name"))
            thai_vat.set("supplier_tax_id", getattr(doc, "tax_id", None) or "")
            thai_vat.set("supplier_branch", "00000")

    if hasattr(doc, "dgs_custom_bill_series"):
        thai_vat.set("bill_series", getattr(doc, "dgs_custom_bill_series", "") or "")

    # VAT period
    period = _as_date(doc.get("bill_date")) or _as_date(doc.get("posting_date"))
    if period:
        thai_vat.set("vat_month", str(period.month))
        thai_vat.set("vat_year", str(period.year))

    # New field: vat_type
    thai_vat.set("vat_type", vat_type)
    thai_vat.set("workflow_state", "Draft")

    thai_vat.flags.ignore_permissions = True

    try:
        thai_vat.insert()
        frappe.msgprint(
            f"Thai Purchase VAT record created: {thai_vat.name}",
            title="VAT Record Created",
            indicator="green",
        )
    except Exception as e:
        frappe.log_error(f"Error creating Thai Purchase VAT: {str(e)}", "VAT Creation Error")


# =============================================================================
# CANCELLATION
# =============================================================================


def handle_purchase_invoice_cancellation(doc, method):
    """Handle PI cancellation — update related Input VAT Undue / Thai Purchase VAT."""
    if doc.doctype != "Purchase Invoice" or doc.docstatus != 2:
        return

    # Update Input VAT Undue
    undue_name = frappe.get_value("Input VAT Undue", {"purchase_invoice": doc.name}, "name")
    if undue_name:
        undue = frappe.get_doc("Input VAT Undue", undue_name)
        undue.flags.ignore_permissions = True
        undue.set("status", "Cancelled")
        undue.save()

    # Update Thai Purchase VAT
    vat_name = frappe.get_value("Thai Purchase VAT", {"purchase_invoice": doc.name}, "name")
    if vat_name:
        thai_vat = frappe.get_doc("Thai Purchase VAT", vat_name)
        thai_vat.flags.ignore_permissions = True
        thai_vat.set("workflow_state", "Cancelled")
        thai_vat.save()


# =============================================================================
# "GOT ORIGINAL" — creates Thai Purchase VAT from Input VAT Undue
# =============================================================================


@frappe.whitelist()
def mark_original_received(input_vat_undue_name):
    """
    Called when user ticks "Got Original" on an Input VAT Undue record.

    Creates a Thai Purchase VAT record and marks the Input VAT Undue as
    "Converted to Input VAT".

    Args:
        input_vat_undue_name: name of the Input VAT Undue record
    """
    if not frappe.has_permission("Input VAT Undue", "write"):
        frappe.throw(_("No permission to update Input VAT Undue"))

    undue = frappe.get_doc("Input VAT Undue", input_vat_undue_name)

    if undue.get("has_original"):
        frappe.msgprint(
            "Original already received — Thai Purchase VAT record already created.",
            title="Already Processed",
            indicator="orange",
        )
        return

    purchase_invoice = undue.get("purchase_invoice")

    # Prevent duplicate: one Thai Purchase VAT per PI
    existing = frappe.get_value("Thai Purchase VAT", {"purchase_invoice": purchase_invoice}, "name")
    if existing:
        frappe.throw(
            f"Thai Purchase VAT record already exists: {existing}",
            title="Duplicate",
        )

    # Determine vat_type from source_doctype
    vat_type = "Undue"
    if undue.get("source_doctype") == "Import Clearance":
        vat_type = "Import"

    # The ledger carries no company: it is resolved through the Purchase
    # Invoice of the row.
    company = _purchase_invoice_company(purchase_invoice)
    if not company:
        frappe.throw(_("The Purchase Invoice of the Input VAT Undue record was not found."))

    # Create Thai Purchase VAT from Input VAT Undue data
    thai_vat = frappe.new_doc("Thai Purchase VAT")
    thai_vat.set("purchase_invoice", purchase_invoice)
    thai_vat.set("purchase_for_company", company)
    thai_vat.set("purchase_for_branch", "00000")
    thai_vat.set("supplier", undue.get("supplier"))
    thai_vat.set("supplier_name", undue.get("supplier_name"))
    thai_vat.set("posting_date", undue.get("posting_date"))
    # The ledger fetches the date of the bill from the purchase invoice, so
    # the row carries the date of the invoice and not the date of the copy.
    invoice_dates = purchase_vat_dates_of_the_purchase_invoice(purchase_invoice)
    thai_vat.set("bill_date", invoice_dates.get("bill_date"))
    thai_vat.set(
        "tax_invoice_number",
        undue.get("tax_invoice_number") or undue.get("bill_no") or "",
    )
    thai_vat.set("tax_invoice_date", undue.get("tax_invoice_date"))
    thai_vat.set("tax_base_amount", flt(cast(float, undue.get("base_amount"))))
    thai_vat.set("bill_series", undue.get("bill_series") or "")
    thai_vat.set("supplier_tax_id", undue.get("supplier_tax_id") or "")
    thai_vat.set("supplier_branch", undue.get("supplier_branch") or "00000")
    thai_vat.set("base_amount", flt(cast(float, undue.get("base_amount"))))
    thai_vat.set("vat_amount", flt(cast(float, undue.get("vat_amount"))))
    thai_vat.set("total_amount", flt(cast(float, undue.get("total_amount"))))

    # The statutory period of the row follows the date of the bill, because
    # the register of the purchase VAT selects the rows of a month by that
    # date and the book of the purchase VAT prints it.  A period that
    # followed another date would put a row of one month into a book that is
    # labelled with another month.
    vat_month = invoice_dates.get("vat_month")
    vat_year = invoice_dates.get("vat_year")
    if vat_month and vat_year:
        thai_vat.set("vat_month", vat_month)
        thai_vat.set("vat_year", vat_year)

    thai_vat.set("vat_type", vat_type)
    thai_vat.set("workflow_state", "Draft")

    thai_vat.flags.ignore_permissions = True
    thai_vat.insert()

    # Update Input VAT Undue status
    undue.set("has_original", 1)
    undue.set("status", "Converted to Input VAT")
    undue.set("converted_date", nowdate())
    undue.set("converted_by", frappe.session.user)
    undue.flags.ignore_permissions = True
    undue.save()

    frappe.msgprint(
        f"Thai Purchase VAT {thai_vat.name} created from Input VAT Undue {undue.name}",
        title="Original Received",
        indicator="green",
    )

    return {"thai_purchase_vat": thai_vat.name, "input_vat_undue": undue.name}


# =============================================================================
# UTILITY
# =============================================================================


@frappe.whitelist()
def get_thai_vat_summary(vat_month=None, vat_year=None):
    """Get summary of all Thai Purchase VAT records with optional filtering."""
    filters = {}
    if vat_month:
        filters["vat_month"] = vat_month
    if vat_year:
        filters["vat_year"] = vat_year

    vat_records = frappe.get_all(
        "Thai Purchase VAT",
        filters=filters,
        fields=[
            "name",
            "purchase_invoice",
            "supplier",
            "base_amount",
            "vat_amount",
            "total_amount",
            "vat_month",
            "vat_year",
            "workflow_state",
            "vat_type",
        ],
    )

    undue_records = frappe.get_all(
        "Input VAT Undue",
        filters={"status": ["!=", "Cancelled"]},
        fields=[
            "name",
            "purchase_invoice",
            "supplier",
            "base_amount",
            "vat_amount",
            "total_amount",
            "posting_date",
            "status",
            "source_doctype",
            "has_original",
        ],
    )

    total_base = sum(r.base_amount or 0 for r in vat_records)
    total_vat = sum(r.vat_amount or 0 for r in vat_records)
    pending_base = sum(r.base_amount or 0 for r in undue_records)
    pending_vat = sum(r.vat_amount or 0 for r in undue_records)

    return {
        "thai_purchase_vat_records": vat_records,
        "input_vat_undue_records": undue_records,
        "total_base_amount": total_base,
        "total_vat_amount": total_vat,
        "pending_base_amount": pending_base,
        "pending_vat_amount": pending_vat,
        "total_thai_purchase_vat_records": len(vat_records),
        "total_input_vat_undue_records": len(undue_records),
    }


@frappe.whitelist()
def get_vat_months_years():
    """Get available VAT months and years for filtering."""
    tpv_months = frappe.get_all("Thai Purchase VAT", fields=["vat_month", "vat_year"])
    # The Input VAT Undue ledger carries no period: it is derived from the
    # posting date of the invoice of the row.
    iuv_months = frappe.get_all("Input VAT Undue", fields=["posting_date"])

    all_months = list(tpv_months)
    for row in iuv_months:
        if row.posting_date:
            posting_date = cast(date, getdate(row.posting_date))
            all_months.append(
                {
                    "vat_month": str(posting_date.month),
                    "vat_year": str(posting_date.year),
                }
            )

    unique = {}
    for m in all_months:
        if m.vat_month and m.vat_year:
            key = f"{m.vat_year}-{str(m.vat_month).zfill(2)}"
            unique[key] = {"vat_month": m.vat_month, "vat_year": m.vat_year}

    return [unique[k] for k in sorted(unique.keys(), reverse=True)]


# Keep legacy function name for backward compatibility
def update_vat_from_payment_entry(doc, method):
    """Legacy: handle PE with tax invoice to update Input VAT Undue."""
    # This function is kept for compatibility with existing hooks.
    # New flow uses mark_original_received() instead.
    pass
