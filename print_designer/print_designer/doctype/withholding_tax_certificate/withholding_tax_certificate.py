# Copyright (c) 2025, Frappe Technologies Pvt Ltd. and contributors
# For license information, please see license.txt

from typing import Any, cast

import frappe
from frappe.model.document import Document
from frappe.utils import flt

from print_designer.custom.document_fields import field_text, field_value
from print_designer.custom.payment_wht_certificate_link import (
    get_issued_wht_certificate,
    set_issued_wht_certificate,
)

# The items child table of every supported PND form. The form doctype is the key itself.
PND_FORM_ITEMS = {
    "PND1 Form": "PND1 Items",
    "PND3 Form": "PND3 Items",
    "PND53 Form": "PND53 Items",
    "PND54 Form": "PND54 Items",
}

#: The status of a certificate that was not submitted yet.
STATUS_DRAFT = "Draft"

#: The status of a certificate that was submitted and issued.  The forms of
#: the tax (PND1, PND3, PND53, PND54) and the generator of the certificates
#: read the certificates of this status, so a submitted certificate has to
#: carry it.
STATUS_ISSUED = "Issued"

#: The status of a certificate that was cancelled.  A cancelled certificate
#: holds no tax any more.
STATUS_CANCELLED = "Cancelled"


class WithholdingTaxCertificate(Document):
    def validate(self):
        self.aggregate_income_items()

    def aggregate_income_items(self):
        """Compute totals from income_items child table and sync to parent summary fields."""
        income_items = cast("list[Any]", self.get("income_items") or [])
        if not income_items:
            return

        total_base = 0.0
        total_wht = 0.0
        for item in income_items:
            total_base += flt(item.get("gross_amount"))
            total_wht += flt(item.get("tax_amount"))

        self.set("tax_base_amount", flt(total_base, self.precision("tax_base_amount")))
        self.set("wht_amount", flt(total_wht, self.precision("wht_amount")))
        self.set(
            "net_payment_amount",
            flt(total_base - total_wht, self.precision("net_payment_amount")),
        )

    def on_submit(self):
        """A submitted certificate is issued.

        The status of the certificate follows the state of the document.  A
        certificate that was still a draft when it was submitted becomes
        `Issued`, the word that the forms of the tax and the generator of the
        certificates read.  A state that the site set itself, for example
        `Submitted to Revenue Dept`, is never taken back.

        The write is a `db_set`, because Frappe writes the row before it runs
        the post save methods: an assignment alone would be lost with the
        save that submitted the certificate.
        """
        if field_text(self, "status") == STATUS_DRAFT:
            self.db_set("status", STATUS_ISSUED)

    def on_cancel(self):
        """Remove PND form item and clear payment entry link when certificate is cancelled"""
        # Set flag to allow link to cancelled doc during save
        frappe.flags.allow_cancelled_linked_doc = True

        # First remove PND items (before clearing the link)
        self.remove_pnd_form_item()

        # Get the PE name before clearing payment_entry
        pe_name = field_text(self, "payment_entry")

        # Clear the payment_entry link using db directly (bypass any hooks)
        frappe.db.sql(
            "UPDATE `tabWithholding Tax Certificate` SET payment_entry = NULL WHERE name = %s",
            (self.name,),
        )

        if pe_name and frappe.db.exists("Payment Entry", pe_name):
            payment = frappe.get_doc("Payment Entry", pe_name)
            if get_issued_wht_certificate(payment) == self.name:
                set_issued_wht_certificate(payment, None)

        # A cancelled certificate holds no tax any more.  The write is a
        # `db_set`, because Frappe writes the row before it runs the post save
        # methods: an assignment alone would be lost with the save that
        # cancelled the certificate.
        self.db_set("status", STATUS_CANCELLED)

        # The clearing of the links belongs to the transaction of the caller.
        # A commit here would persist the half finished work of the caller and
        # would destroy the savepoints of the caller, so the cancellation
        # takes part in the transaction of the request that asked for it.

    def make_payment_entry_editable(self):
        """
        Make this cancelled WHTC editable by setting payment_entry to NULL.
        Called when PE needs to amend after cancelling.
        """
        if self.docstatus == 2:  # Cancelled
            frappe.db.sql(
                "UPDATE `tabWithholding Tax Certificate` SET payment_entry = NULL WHERE name = %s",
                (self.name,),
            )
            frappe.db.commit()

    def create_or_update_pnd_form_item(self, update_only=False):
        """
        Create or update appropriate PND Items child table entry based on PND form type.
        This enables accounting automation where PND forms are pre-populated and ready for review.
        """
        pnd_form_type = field_text(self, "pnd_form_type")
        if not pnd_form_type:
            return

        # Determine the PND items doctype based on form type
        pnd_items_doctype = PND_FORM_ITEMS.get(pnd_form_type)
        if not pnd_items_doctype:
            frappe.log_error(f"Unknown PND form type: {pnd_form_type}", "WHT Certificate")
            return

        # Get or create the PND form for this tax period
        pnd_form = self.get_or_create_pnd_form(pnd_form_type)
        if not pnd_form:
            return

        # Check if item already exists
        existing_item = frappe.db.exists(
            pnd_items_doctype, {"parent": pnd_form.name, "withholding_tax_cert": self.name}
        )

        if existing_item and not update_only:
            return  # Item already exists, no need to recreate

        if existing_item and update_only:
            # Update existing item
            self.update_pnd_item(pnd_items_doctype, existing_item)
        elif not update_only:
            # Create new item
            self.create_pnd_item(pnd_form, pnd_items_doctype)

    def get_or_create_pnd_form(self, pnd_form_doctype):
        """Get existing PND form for the tax period or create a new one in draft"""
        # Extract year and month from tax fields
        tax_year = field_text(self, "tax_year")
        raw_tax_month = field_text(self, "tax_month")
        tax_month = raw_tax_month.split(" - ")[0] if raw_tax_month else None

        # Remove leading zero from month (convert "09" to "9")
        if tax_month:
            tax_month = str(int(tax_month))

        if not tax_year or not tax_month:
            frappe.log_error(
                f"Missing tax period for WHT Certificate {self.name}", "WHT Certificate"
            )
            return None

        # Check if PND form already exists for this period
        existing_forms = frappe.get_all(
            pnd_form_doctype,
            filters={
                "tax_period_year": tax_year,
                "tax_period_month": tax_month,
                "docstatus": 0,  # Draft only
            },
            limit=1,
        )

        if existing_forms:
            return frappe.get_doc(pnd_form_doctype, existing_forms[0].name)

        # Create new PND form in draft
        pnd_form = frappe.new_doc(pnd_form_doctype)
        pnd_form.set("tax_period_year", tax_year)
        pnd_form.set("tax_period_month", tax_month)
        pnd_form.set("company", field_value(self, "company"))
        pnd_form.set("submission_status", "Draft")

        # Set form-specific fields, e.g. "PND53 Form" -> "PND53-2026-9-DRAFT"
        form_prefix = pnd_form_doctype.split(" ")[0]
        pnd_form.set("form_number", f"{form_prefix}-{tax_year}-{tax_month}-DRAFT")

        pnd_form.insert(ignore_permissions=True)

        frappe.msgprint(
            f"Created draft {pnd_form_doctype} for period {tax_month}/{tax_year}",
            alert=True,
            indicator="blue",
        )

        return pnd_form

    def create_pnd_item(self, pnd_form, pnd_items_doctype):
        """Create new PND item entry"""
        # Get the next sequence number
        existing_items = frappe.get_all(
            pnd_items_doctype,
            filters={"parent": pnd_form.name},
            fields=["sequence_number"],
            order_by="sequence_number desc",
            limit=1,
        )

        next_sequence = 1
        if existing_items:
            next_sequence = (existing_items[0].sequence_number or 0) + 1

        # Create the item
        pnd_item = frappe.new_doc(pnd_items_doctype)
        pnd_item.set("parent", pnd_form.name)
        pnd_item.set("parenttype", pnd_form.doctype)
        pnd_item.set("parentfield", "items")
        pnd_item.set("sequence_number", next_sequence)
        pnd_item.set("withholding_tax_cert", self.name)

        # Set common fields based on the specific PND Items doctype
        if pnd_items_doctype == "PND53 Items":
            pnd_item.set("company_name", field_value(self, "supplier_name"))
            pnd_item.set("company_tax_id", field_value(self, "supplier_tax_id"))
        elif pnd_items_doctype == "PND3 Items":
            # PND3 uses supplier_name field
            pnd_item.set("supplier_name", field_value(self, "supplier_name"))
            pnd_item.set("supplier_tax_id", field_value(self, "supplier_tax_id"))
        else:
            # For PND1, PND54 - check their field names
            # Using supplier_name as default fallback
            if hasattr(pnd_item, "person_name"):
                pnd_item.set("person_name", field_value(self, "supplier_name"))
                pnd_item.set("person_tax_id", field_value(self, "supplier_tax_id"))
            else:
                pnd_item.set("supplier_name", field_value(self, "supplier_name"))
                pnd_item.set("supplier_tax_id", field_value(self, "supplier_tax_id"))

        pnd_item.set("income_type", field_value(self, "income_type"))
        pnd_item.set("income_description", field_value(self, "income_description"))
        pnd_item.set("gross_amount", field_value(self, "tax_base_amount"))
        pnd_item.set("wht_rate", field_value(self, "wht_rate"))
        pnd_item.set("tax_amount", field_value(self, "wht_amount"))

        pnd_item.insert(ignore_permissions=True)

        # Update PND form totals
        pnd_form.reload()
        calculate_totals = getattr(pnd_form, "calculate_totals", None)
        if callable(calculate_totals):
            calculate_totals()
            pnd_form.save(ignore_permissions=True)

        # Link this certificate to the PND form
        self.set("custom_pnd_form", pnd_form.name)
        self.save(ignore_permissions=True)

        frappe.msgprint(
            f"Added WHT Certificate to {pnd_form.doctype} items", alert=True, indicator="green"
        )

    def update_pnd_item(self, pnd_items_doctype, item_name):
        """Update existing PND item with latest certificate data"""
        pnd_item = frappe.get_doc(pnd_items_doctype, item_name)

        # Update amounts and rates
        pnd_item.set("gross_amount", field_value(self, "tax_base_amount"))
        pnd_item.set("wht_rate", field_value(self, "wht_rate"))
        pnd_item.set("tax_amount", field_value(self, "wht_amount"))
        pnd_item.set("income_type", field_value(self, "income_type"))
        pnd_item.set("income_description", field_value(self, "income_description"))

        pnd_item.save(ignore_permissions=True)

        # Update parent form totals
        parent_form = frappe.get_doc(
            cast("str", pnd_item.get("parenttype")), cast("str", pnd_item.get("parent"))
        )
        calculate_totals = getattr(parent_form, "calculate_totals", None)
        if callable(calculate_totals):
            calculate_totals()
            parent_form.save(ignore_permissions=True)

    def remove_pnd_form_item(self):
        """Remove PND form item when certificate is cancelled"""
        pnd_form_type = field_text(self, "pnd_form_type")
        if not field_value(self, "custom_pnd_form") or not pnd_form_type:
            return

        pnd_items_doctype = PND_FORM_ITEMS.get(pnd_form_type)
        if not pnd_items_doctype:
            return

        # Find and delete the item
        items_to_delete = frappe.get_all(
            pnd_items_doctype, filters={"withholding_tax_cert": self.name}
        )

        for item in items_to_delete:
            frappe.delete_doc(pnd_items_doctype, item.name, ignore_permissions=True)

        frappe.msgprint(
            "Removed WHT Certificate from PND form items", alert=True, indicator="orange"
        )
