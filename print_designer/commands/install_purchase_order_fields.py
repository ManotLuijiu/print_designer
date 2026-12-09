"""Install Thai tax custom fields for Purchase Order DocType."""

from typing import Any, cast

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def migrate_wht_income_type_field(doctype):
    """
    Migrate pd_custom_wht_income_type field from Select to Link type.
    Frappe doesn't allow changing fieldtype directly, so we need to delete and recreate.
    """
    field_name = f"{doctype}-pd_custom_wht_income_type"
    if frappe.db.exists("Custom Field", field_name):
        existing_field = frappe.db.get_value("Custom Field", field_name, "fieldtype")
        if existing_field == "Select":
            # Delete old Select field to allow creating new Link field
            frappe.delete_doc("Custom Field", field_name, force=True)
            frappe.db.commit()
            print(f"  Migrated {doctype}.pd_custom_wht_income_type: Select → Link")


def execute():
    """Install custom Thai tax fields for Purchase Order."""

    custom_fields = {
        "Purchase Order": [
            # Thai WHT Compliance - Independent system
            {
                "fieldname": "pd_custom_apply_thai_wht_compliance",
                "label": "Apply Thai Withholding Tax Compliance",
                "fieldtype": "Check",
                "insert_after": "is_subcontracted",
                "description": 'TDS enabled: VAT Treatment will be auto-set to "VAT Undue" for compliance',
                "default": "0",
                "read_only": 0,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            # Thai Ecosystem (Withholding Tax & Retention)
            # Thai Ecosystem (Withholding Tax & Retention)
            {
                "fieldname": "pd_custom_wht_preview_section",
                "label": "Thai Ecosystem (Withholding Tax & Retention)",
                "fieldtype": "Section Break",
                "insert_after": "named_place",
                "read_only": 1,
                "hidden": 0,
                "collapsible": 1,
                "collapsible_depends_on": "eval:doc.pd_custom_apply_thai_wht_compliance",
                "length": 0,
                "bold": 0,
            },
            # Left Column
            {
                "fieldname": "pd_custom_wht_amounts_cb",
                "label": None,
                "fieldtype": "Column Break",
                "insert_after": "pd_custom_wht_preview_section",
                "read_only": 1,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_vat_treatment",
                "label": "VAT Treatment",
                "fieldtype": "Select",
                "insert_after": "pd_custom_wht_amounts_cb",
                "default": "VAT Due",
                "options": "\nVAT Due\nVAT Undue\nExempt from VAT\nZero-rated for Export\nStandard VAT",
                "description": "The VAT treatment of the purchase: 'VAT Due' for a taxable supply, 'VAT Undue' for a service (the VAT becomes due on the payment), 'Exempt from VAT' when the company is not registered for the VAT. 'Standard VAT' is the legacy name of 'VAT Due': it is only read for historical documents and never written.",
                "read_only": 0,
                "hidden": 0,
                "collapsible": 0,
                "in_list_view": 1,
                "in_standard_filter": 1,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_subject_to_wht",
                "label": "Subject to Withholding Tax",
                "fieldtype": "Check",
                "insert_after": "pd_custom_vat_treatment",
                "depends_on": "eval:doc.pd_custom_apply_thai_wht_compliance",
                "default": "0",
                "read_only": 0,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_wht_income_type",
                "label": "WHT Income Type",
                "fieldtype": "Link",
                "insert_after": "pd_custom_subject_to_wht",
                "depends_on": "eval:doc.pd_custom_subject_to_wht",
                "options": "Tax Withholding Category",
                "read_only": 0,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_wht_description",
                "label": "WHT Description",
                "fieldtype": "Data",
                "insert_after": "pd_custom_wht_income_type",
                "depends_on": "eval:doc.pd_custom_wht_income_type",
                "read_only": 1,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_net_total_after_wht",
                "label": "Net Total (After WHT)",
                "fieldtype": "Currency",
                "insert_after": "pd_custom_wht_description",
                "depends_on": "eval:doc.pd_custom_subject_to_wht",
                "options": "Company:company:default_currency",
                "read_only": 1,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_net_total_after_wht_words",
                "label": "Net Total (After WHT) in Words",
                "fieldtype": "Data",
                "insert_after": "pd_custom_net_total_after_wht",
                "depends_on": "eval:doc.pd_custom_subject_to_wht && doc.pd_custom_net_total_after_wht",
                "read_only": 1,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_wht_note",
                "label": "WHT Note",
                "fieldtype": "Small Text",
                "insert_after": "pd_custom_net_total_after_wht_words",
                "depends_on": "eval:doc.pd_custom_wht_income_type",
                "default": "หมายเหตุ: จำนวนเงินภาษีหัก ณ ที่จ่าย จะถูกหักเมื่อชำระเงิน\nNote: Withholding tax amount will be deducted upon payment",
                "read_only": 1,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            # Right Column
            {
                "fieldname": "pd_custom_wht_preview_cb",
                "label": None,
                "fieldtype": "Column Break",
                "insert_after": "pd_custom_wht_note",
                "read_only": 1,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_subject_to_retention",
                "label": "Subject to Retention",
                "fieldtype": "Check",
                "insert_after": "pd_custom_wht_preview_cb",
                "depends_on": "eval:doc.pd_custom_apply_thai_wht_compliance",
                "read_only": 0,
                "hidden": 0,
                "collapsible": 0,
                "in_list_view": 1,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_net_after_wht_retention",
                "label": "Net Total (After WHT & Retention)",
                "fieldtype": "Currency",
                "insert_after": "pd_custom_subject_to_retention",
                "depends_on": "eval:doc.pd_custom_subject_to_retention",
                "options": "Company:company:default_currency",
                "read_only": 1,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_net_after_wht_retention_words",
                "label": "Net Total (After WHT and Retention) in Words",
                "fieldtype": "Data",
                "insert_after": "pd_custom_net_after_wht_retention",
                "description": "Net total amount in Thai words (After WHT & Retention)",
                "depends_on": "eval:doc.pd_custom_subject_to_retention",
                "translatable": 1,
                "read_only": 1,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_retention_note",
                "label": "Retention Note",
                "fieldtype": "Small Text",
                "insert_after": "pd_custom_net_after_wht_retention_words",
                "depends_on": "eval:doc.pd_custom_subject_to_retention",
                "default": "หมายเหตุ: จำนวนเงินประกันผลงาน  จะถูกหักเมื่อชำระเงิน\nNote: Retention amount will be deducted upon payment",
                "read_only": 1,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            # Insert at Totals Section
            # WHT
            {
                "fieldname": "pd_custom_withholding_tax_pct",
                "label": "Withholding Tax (%)",
                "fieldtype": "Percent",
                "insert_after": "base_in_words",
                "depends_on": "eval:doc.pd_custom_subject_to_wht",
                "read_only": 0,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_withholding_tax_amount",
                "label": "Withholding Tax Amount",
                "fieldtype": "Currency",
                "insert_after": "pd_custom_withholding_tax_pct",
                "depends_on": "eval:doc.pd_custom_subject_to_wht",
                "options": "Company:company:default_currency",
                "read_only": 1,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            # Retention
            {
                "fieldname": "pd_custom_retention_pct",
                "label": "Retention (%)",
                "fieldtype": "Percent",
                "insert_after": "pd_custom_withholding_tax_amount",
                "depends_on": "eval:doc.pd_custom_subject_to_retention",
                "read_only": 0,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_retention_amount",
                "label": "Retention Amount",
                "fieldtype": "Currency",
                "insert_after": "pd_custom_retention_pct",
                "depends_on": "eval:doc.pd_custom_subject_to_retention",
                "options": "Company:company:default_currency",
                "read_only": 1,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
            {
                "fieldname": "pd_custom_payment_amount",
                "label": "Payment Amount",
                "fieldtype": "Currency",
                "insert_after": "base_rounded_total",
                "depends_on": "eval:doc.pd_custom_subject_to_wht || doc.pd_custom_subject_to_retention",
                "options": "Company:company:default_currency",
                "read_only": 1,
                "hidden": 0,
                "collapsible": 0,
                "length": 0,
                "bold": 0,
            },
        ]
    }

    print("Creating custom fields for Purchase Order...")
    # Migrate pd_custom_wht_income_type from Select to Link (if exists as Select)
    migrate_wht_income_type_field("Purchase Order")
    create_custom_fields(custom_fields, update=True)

    # Clear cache
    frappe.clear_cache(doctype="Purchase Order")

    print("✅ Successfully installed Thai tax custom fields for Purchase Order")
    print("✅ Added 19 custom fields:")
    print("   - Thai WHT Preview Section with VAT and WHT fields")
    print("   - Retention fields for construction services")
    print("   - Payment calculation fields")

    return True


@frappe.whitelist()
def check_purchase_order_fields():
    """Check if Purchase Order Thai tax fields are installed."""

    required_fields = [
        "pd_custom_apply_thai_wht_compliance",
        "pd_custom_wht_preview_section",
        "pd_custom_vat_treatment",
        "pd_custom_subject_to_wht",
        "pd_custom_wht_income_type",
        "pd_custom_wht_description",
        "pd_custom_net_total_after_wht",
        "pd_custom_net_total_after_wht_words",
        "pd_custom_wht_note",
        "pd_custom_subject_to_retention",
        "pd_custom_net_after_wht_retention",
        "pd_custom_net_after_wht_retention_words",
        "pd_custom_retention_note",
        "pd_custom_retention_pct",
        "pd_custom_retention_amount",
        "pd_custom_withholding_tax_pct",
        "pd_custom_withholding_tax_amount",
        "pd_custom_payment_amount",
    ]

    existing_fields = frappe.db.sql(
        """
        SELECT fieldname
        FROM `tabCustom Field`
        WHERE dt = 'Purchase Order'
        AND fieldname IN ({})
    """.format(",".join(["%s"] * len(required_fields))),
        required_fields,
        as_dict=True,
    )

    existing_field_names = [f.fieldname for f in cast("list[Any]", existing_fields)]
    missing_fields = [f for f in required_fields if f not in existing_field_names]

    if missing_fields:
        print(f"❌ Missing {len(missing_fields)} fields in Purchase Order:")
        for field in missing_fields:
            print(f"   - {field}")
        return False
    else:
        print("✅ All Purchase Order Thai tax fields are installed")
        return True


def uninstall_purchase_order_fields():
    """Remove all Purchase Order Thai tax fields during app uninstall."""

    fields_to_remove = [
        "pd_custom_apply_thai_wht_compliance",
        "pd_custom_wht_preview_section",
        "pd_custom_wht_amounts_cb",
        "pd_custom_vat_treatment",
        "pd_custom_subject_to_wht",
        "pd_custom_wht_income_type",
        "pd_custom_wht_description",
        "pd_custom_net_total_after_wht",
        "pd_custom_net_total_after_wht_words",
        "pd_custom_wht_note",
        "pd_custom_wht_preview_cb",
        "pd_custom_subject_to_retention",
        "pd_custom_net_after_wht_retention",
        "pd_custom_net_after_wht_retention_words",
        "pd_custom_retention_note",
        "pd_custom_retention_pct",
        "pd_custom_retention_amount",
        "pd_custom_withholding_tax_pct",
        "pd_custom_withholding_tax_amount",
        "pd_custom_payment_amount",
    ]

    try:
        # Delete custom fields
        frappe.db.delete(
            "Custom Field", {"dt": "Purchase Order", "fieldname": ("in", fields_to_remove)}
        )

        # Clear cache
        frappe.clear_cache(doctype="Purchase Order")
        frappe.db.commit()

        print(f"✅ Successfully removed {len(fields_to_remove)} Purchase Order Thai tax fields")
        return True

    except Exception as e:
        frappe.db.rollback()
        print(f"❌ Error removing Purchase Order fields: {str(e)}")
        return False
