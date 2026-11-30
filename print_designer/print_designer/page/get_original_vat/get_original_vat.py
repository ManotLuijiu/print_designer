# Copyright (c) 2026, AWS Solution Ltd. and contributors
# For license information, please see license.txt

"""Backend of the Get Original VAT page.

The page lists the VAT transactions of the site and lets the user reconcile a
transaction (the original of the tax invoice was received) and mark it as used
in the VAT declaration.

The state of a transaction is read from the ledgers of Print Designer:

- ``Thai Purchase VAT`` holds the invoices whose original was received.  The
  existence of the row of an invoice is its reconciliation; the doctype has no
  ``has_original`` column.
- ``Input VAT Undue`` holds the invoices that still wait for their original.
  It carries its own ``has_original`` flag and is not submittable, so it is
  never filtered by ``docstatus``.
"""

import json
from datetime import date
from typing import cast

import frappe
from frappe import _
from frappe.utils import getdate

from print_designer.regional.thai_purchase_vat import (
    create_the_original_vat_row,
    mark_original_received,
)


def get_context(context):
    context.brand_html = "Get Original VAT"
    context.title = "Get Original VAT"


def flt(v):
    try:
        return float(v or 0)
    except (ValueError, TypeError):
        return 0.0


def _as_date(value):
    """The date of a value that a document stores (date, datetime or text)."""
    if not value:
        return None
    return cast(date, getdate(cast(str, value)))


def _purchase_vat_rows(pi_names):
    """The Thai Purchase VAT rows of the given Purchase Invoices."""
    if not pi_names:
        return {}
    rows = frappe.get_all(
        "Thai Purchase VAT",
        filters={"purchase_invoice": ["in", list(pi_names)]},
        fields=["name", "purchase_invoice", "is_input_vat_used", "vat_type"],
    )
    return {row.purchase_invoice: row for row in rows}


def _invoice_docstatus(pi_names):
    """The docstatus of the given Purchase Invoices."""
    if not pi_names:
        return {}
    rows = frappe.get_all(
        "Purchase Invoice",
        filters={"name": ["in", list(pi_names)]},
        fields=["name", "docstatus"],
    )
    return {row.name: row.docstatus for row in rows}


def _import_clearance_transactions():
    """The transactions of the customs entries of the purchase invoices."""
    # Query Import Clearance Item rows that have VAT
    # parenttype='Purchase Invoice' means this is a PI customs entry row
    rows = cast(
        list,
        frappe.db.sql(
            """
            SELECT
                ici.name,
                ici.parent,
                ici.idx,
                ici.vendor_name,
                ici.vat_type,
                ici.base_amount,
                ici.vat_amount,
                ici.description,
                COALESCE(s.supplier_name, ici.vendor_name) AS vendor_display_name,
                pi.supplier_name AS pi_supplier_name,
                pi.supplier AS pi_supplier,
                pi.posting_date,
                pi.docstatus
            FROM `tabImport Clearance Item` ici
            INNER JOIN `tabPurchase Invoice` pi ON pi.name = ici.parent
            LEFT JOIN `tabSupplier` s ON s.name = ici.vendor_name
            WHERE ici.parenttype = 'Purchase Invoice'
              AND ici.vat_amount > 0
            ORDER BY pi.posting_date DESC, ici.idx ASC
            LIMIT 500
            """,
            as_dict=True,
        ),
    )

    transactions = []
    for r in rows:
        # Determine the display vendor name
        vendor = (
            r.vendor_display_name or r.pi_supplier_name or r.pi_supplier or r.vendor_name or "-"
        )

        transactions.append(
            {
                # Core identifiers — name+idx uniquely identify an ICI row
                "name": r.name,
                "row_idx": r.idx,
                # PI link
                "pi_name": r.parent,
                "pi_posting_date": r.posting_date,
                "pi_docstatus": r.docstatus,
                # Vendor / party
                "vendor": vendor,
                "description": r.description or "",
                # VAT details
                "vat_type": r.vat_type or "No VAT",
                "base_amount": flt(r.base_amount),
                "vat_amount": flt(r.vat_amount),
                # Status — will be populated below
                "has_original": 0,
                "is_input_vat_used": 0,
                "tpv_name": "",
                # Display type
                "doctype": "Import Clearance Item",
            }
        )
    return transactions


def _undue_rows():
    """The rows of the Input VAT Undue ledger.

    The ledger holds the invoices that wait for their original.  It is not
    submittable, so it is never filtered by ``docstatus``.
    """
    return frappe.get_all(
        "Input VAT Undue",
        fields=[
            "name",
            "purchase_invoice",
            "supplier",
            "supplier_name",
            "posting_date",
            "base_amount",
            "vat_amount",
            "source_doctype",
            "has_original",
            "status",
        ],
        order_by="posting_date desc",
        limit=100,
    )


def _undue_transactions(undue_rows, tpv_map, docstatus_map):
    """The transactions of the copy invoices that wait for their original."""
    transactions = []
    for i in undue_rows:
        tpv = tpv_map.get(i.purchase_invoice)
        transactions.append(
            {
                "name": i.name,
                "row_idx": 0,
                "pi_name": i.purchase_invoice,
                "pi_posting_date": i.posting_date,
                "pi_docstatus": docstatus_map.get(i.purchase_invoice, 0),
                "vendor": i.supplier_name or i.supplier or "-",
                "description": "",
                "vat_type": i.source_doctype or "-",
                "base_amount": flt(i.base_amount),
                "vat_amount": flt(i.vat_amount),
                "has_original": (i.has_original or 0) or (1 if tpv else 0),
                "is_input_vat_used": (tpv.is_input_vat_used or 0) if tpv else 0,
                "tpv_name": tpv.name if tpv else "",
                "doctype": "Input VAT Undue",
            }
        )
    return transactions


@frappe.whitelist()
def get_all_vat_transactions():
    """
    Return all VAT transactions by Import Clearance Item rows.
    Each row = one VAT record from the PI's Customs Entries (tabImport Clearance Item).
    """
    if not frappe.has_permission("Purchase Invoice", "read"):
        frappe.throw(_("No permission to read Purchase Invoice"))

    transactions = _import_clearance_transactions()

    undue_rows = _undue_rows()

    pi_names = list({t["pi_name"] for t in transactions})
    pi_names += [row.purchase_invoice for row in undue_rows if row.purchase_invoice]
    tpv_map = _purchase_vat_rows(pi_names)
    docstatus_map = _invoice_docstatus(pi_names)

    # Look up the Thai Purchase VAT rows and mark the status
    for t in transactions:
        tpv = tpv_map.get(t["pi_name"])
        if tpv:
            # The row of the ledger is the record of a received original.
            t["has_original"] = 1
            t["is_input_vat_used"] = tpv.is_input_vat_used or 0
            t["tpv_name"] = tpv.name

    # Also include IUV records
    transactions += _undue_transactions(undue_rows, tpv_map, docstatus_map)

    # Sort by posting date desc
    transactions.sort(key=lambda t: t.get("pi_posting_date") or "", reverse=True)

    # Counts
    draft_count = sum(1 for t in transactions if t["pi_docstatus"] == 0)
    pending_reconcile = sum(
        1 for t in transactions if t["pi_docstatus"] == 1 and not t["has_original"]
    )
    pending_use = sum(1 for t in transactions if t["has_original"] and not t["is_input_vat_used"])

    return {
        "transactions": transactions,
        "total": len(transactions),
        "pending_pi_draft": draft_count,
        "pending_pi_reconcile": pending_reconcile,
        "pending_pi_use": pending_use,
    }


def _fiscal_year_of(posting_date):
    """The Fiscal Year that holds a posting date.

    ``Thai Purchase VAT.input_vat_used_year`` is a link to the Fiscal Year, so
    the year is never written as a plain number.
    """
    period = _as_date(posting_date)
    if not period:
        return None
    year = str(period.year)
    name = frappe.db.get_value("Fiscal Year", {"year": year}, "name")
    return name or frappe.db.get_value("Fiscal Year", year, "name")


@frappe.whitelist()
def toggle_reconciled(names, doctype=None):
    """
    Mark the transactions of the given Purchase Invoices as reconciled.

    A Purchase Invoice that already has an Input VAT Undue row is reconciled
    through the writer of the ledger, every other invoice gets its own Thai
    Purchase VAT row.
    """
    if not frappe.has_permission("Thai Purchase VAT", "write"):
        frappe.throw(_("No permission to update Thai Purchase VAT"))

    if isinstance(names, str):
        try:
            names = json.loads(names)
        except ValueError:
            frappe.throw(_("The list of documents could not be read."))

    results = []
    for pi_name in names:
        try:
            pi = frappe.get_doc("Purchase Invoice", pi_name)
            tpv_name = frappe.db.exists("Thai Purchase VAT", {"purchase_invoice": pi_name})

            if not tpv_name:
                undue_name = frappe.db.exists("Input VAT Undue", {"purchase_invoice": pi_name})
                if undue_name:
                    # The ledger of the copy invoices owns the reconciliation
                    # of an invoice that waits for its original.
                    mark_original_received(undue_name)
                    tpv_name = frappe.db.exists("Thai Purchase VAT", {"purchase_invoice": pi_name})
                else:
                    # The canonical writer of the ledger owns the row of an
                    # invoice that has no copy invoice of its own.
                    tpv_name = create_the_original_vat_row(pi)

            is_input_vat_used = 0
            if tpv_name:
                is_input_vat_used = (
                    frappe.db.get_value("Thai Purchase VAT", tpv_name, "is_input_vat_used") or 0
                )

            results.append(
                {
                    "name": pi_name,
                    "success": True,
                    "has_original": 1 if tpv_name else 0,
                    "is_input_vat_used": is_input_vat_used,
                    "tpv_name": tpv_name,
                }
            )
        except Exception as e:
            frappe.log_error(f"Error reconciling {pi_name}: {str(e)}", "Get Original VAT Error")
            results.append({"name": pi_name, "success": False, "error": str(e)})

    return results


@frappe.whitelist()
def toggle_vat_used(names, doctype=None):
    """
    Mark PI (via TPV) or TPV as used in VAT declaration.
    """
    if not frappe.has_permission("Thai Purchase VAT", "write"):
        frappe.throw(_("No permission to update Thai Purchase VAT"))

    if isinstance(names, str):
        try:
            names = json.loads(names)
        except ValueError:
            frappe.throw(_("The list of documents could not be read."))

    results = []
    for name in names:
        try:
            pi_exists = frappe.db.exists("Purchase Invoice", name)
            if pi_exists:
                # First ensure reconciled (TPV exists)
                reconciled = toggle_reconciled([name])
                if not any(row.get("success") for row in reconciled):
                    raise frappe.ValidationError(_("The invoice could not be reconciled."))
                tpv_name = frappe.db.exists("Thai Purchase VAT", {"purchase_invoice": name})
            else:
                tpv_name = name

            if tpv_name:
                tpv = frappe.get_doc("Thai Purchase VAT", cast(str, tpv_name))
                posting_date = tpv.get("posting_date")
                period = _as_date(posting_date)
                tpv.set("is_input_vat_used", 1)
                if period:
                    tpv.set("input_vat_used_month", str(period.month))
                    fiscal_year = _fiscal_year_of(posting_date)
                    if fiscal_year:
                        tpv.set("input_vat_used_year", fiscal_year)
                tpv.save()
            results.append({"name": name, "success": True})
        except Exception as e:
            frappe.log_error(f"Error marking {name} as used: {str(e)}", "Get Original VAT Error")
            results.append({"name": name, "success": False, "error": str(e)})

    return results


@frappe.whitelist()
def delete_transaction(doctype, name):
    """Delete a VAT transaction record."""
    if doctype == "Input VAT Undue":
        if not frappe.has_permission("Input VAT Undue", "delete"):
            frappe.throw(_("No permission to delete Input VAT Undue"))
        frappe.delete_doc("Input VAT Undue", name, ignore_permissions=True)
        return {"success": True, "name": name}
    return {"success": False, "error": "Cannot delete this record type"}
