"""
Install Company Thai Tax Fields

Creates all Thai tax-related custom fields for Company doctype in the correct order.
This handles the missing WHT fields and adds the new VAT account fields.
"""

import json
from typing import Any, cast

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

COMPANY_REGISTRATION_LAYOUT = (
    "pd_custom_company_register_name",
    "pd_custom_company_name_en",
    "registration_details",
    "pd_custom_company_certificate_column",
    "pd_custom_company_certificate",
    "pd_custom_company_certificate_preview",
)
COMPANY_CERTIFICATE_FIELDS = COMPANY_REGISTRATION_LAYOUT[3:]
COMPANY_DOCUMENT_FIELDS = (
    *COMPANY_CERTIFICATE_FIELDS,
    "pd_custom_thai_register_docs_section",
    "pd_custom_company_pk0401",
    "pd_custom_company_pk0401_preview",
    "pd_custom_company_boj1",
    "pd_custom_company_boj1_preview",
    "pd_custom_company_boj2",
    "pd_custom_company_boj2_preview",
    "pd_custom_company_boj_column",
    "pd_custom_company_boj3",
    "pd_custom_company_boj3_preview",
    "pd_custom_company_boj4",
    "pd_custom_company_boj4_preview",
    "pd_custom_company_boj5",
    "pd_custom_company_boj5_preview",
)
COMPANY_FIELD_ORDER_FILTERS = {
    "doc_type": "Company",
    "doctype_or_field": "DocType",
    "property": "field_order",
}


def _set_company_registration_field_order():
    """Order the registration block without changing unrelated Company fields."""
    meta = frappe.get_meta("Company", cached=False)
    current_order = [field.fieldname for field in meta.fields]
    if "registration_info" not in current_order or not set(COMPANY_REGISTRATION_LAYOUT).issubset(
        current_order
    ):
        frappe.throw(
            "Company registration fields must exist before applying the certificate layout."
        )

    field_order = [name for name in current_order if name not in COMPANY_REGISTRATION_LAYOUT]
    index = field_order.index("registration_info") + 1
    field_order[index:index] = COMPANY_REGISTRATION_LAYOUT

    setter = frappe.db.get_value("Property Setter", COMPANY_FIELD_ORDER_FILTERS, ["name", "value"])
    value = json.dumps(field_order)
    if setter:
        name, previous_value = setter
        if json.loads(previous_value or "[]") != field_order:
            frappe.db.set_value("Property Setter", name, "value", value)
    else:
        make_property_setter(
            doctype="Company",
            fieldname=None,
            property="field_order",
            value=value,
            property_type="Text",
            for_doctype=True,
        )
    frappe.clear_cache(doctype="Company")


def remove_company_certificate_fields():
    """Remove Company document fields while retaining other layout choices."""
    setter = frappe.db.get_value("Property Setter", COMPANY_FIELD_ORDER_FILTERS, ["name", "value"])
    if setter:
        name, value = setter
        order = json.loads(value or "[]")
        field_order = [field for field in order if field not in COMPANY_DOCUMENT_FIELDS]
        left = list(COMPANY_REGISTRATION_LAYOUT[:3])
        if left[0] in field_order:
            start = field_order.index(left[0])
            if field_order[start : start + len(left)] == left:
                field_order[start : start + len(left)] = [left[2], *left[:2]]
        if field_order != order:
            frappe.db.set_value("Property Setter", name, "value", json.dumps(field_order))

    for fieldname in COMPANY_DOCUMENT_FIELDS:
        name = frappe.db.exists("Custom Field", {"dt": "Company", "fieldname": fieldname})
        if name:
            frappe.delete_doc("Custom Field", name)
    frappe.clear_cache(doctype="Company")


def install_company_thai_tax_fields():
    """Install all Thai tax-related custom fields for Company doctype."""

    print("Installing Company Thai Tax Fields...")
    print("DEBUG: Starting installation of Thai tax fields for Company DocType")

    # Define custom fields for Company in the correct insertion order
    custom_fields = {
        "Company": [
            # Thai Compliance Tab
            {
                "fieldname": "accounts_thai_tab",
                "fieldtype": "Tab Break",
                "label": "Thai Compliance",
                "insert_after": "asset_received_but_not_billed",
            },
            {
                "fieldname": "thai_accounting_section",
                "fieldtype": "Section Break",
                "label": "Thai Accounting Settings",
                "insert_after": "accounts_thai_tab",
            },
            {
                "fieldname": "thai_accounting_column_left",
                "fieldtype": "Column Break",
                "insert_after": "thai_accounting_section",
            },
            {
                "fieldname": "enable_thai_accounting_translation",
                "fieldtype": "Check",
                "label": "Enable Thai Chart of Accounts Translation",
                "insert_after": "thai_accounting_column_left",
                "default": 0,
                "description": "Show Thai account names in Chart of Accounts tree view",
            },
            {
                "fieldname": "auto_populate_thai_accounts",
                "fieldtype": "Button",
                "label": "Auto-populate Thai Account Names",
                "insert_after": "enable_thai_accounting_translation",
                "description": "Automatically translate common account names to Thai",
            },
            # Thailand Service Business (base field)
            {
                "fieldname": "thailand_service_business",
                "fieldtype": "Check",
                "label": "Thailand Service Business",
                "insert_after": "auto_populate_thai_accounts",
                "description": "Enable Thailand withholding tax features for service businesses",
                "default": "0",
            },
            # Apply WHT to Contract Installments (Thai law)
            {
                "fieldname": "thailand_apply_wht_to_contracts",
                "fieldtype": "Check",
                "label": "Apply WHT to All Contract Installments >= 1,000 THB",
                "insert_after": "thailand_service_business",
                "depends_on": "eval:doc.thailand_service_business",
                "description": "When enabled alongside Thailand Service Business, WHT is deducted from every installment when total contract value exceeds 1,000 THB. Per Thai Revenue Department regulations.",
                "default": "0",
            },
            # WHT Rate field
            {
                "fieldname": "default_wht_rate",
                "fieldtype": "Percent",
                "label": "Default WHT Rate (%)",
                "insert_after": "thailand_apply_wht_to_contracts",
                "depends_on": "eval:doc.thailand_service_business",
                "description": "Default withholding tax rate for services (e.g., 3% for most services)",
                "default": "3",
                "precision": 2,
            },
            # WHT Account field
            {
                "fieldname": "default_wht_account",
                "fieldtype": "Link",
                "label": "Default Withholding Tax Assets Account",
                "options": "Account",
                "insert_after": "default_wht_rate",
                "depends_on": "eval:doc.thailand_service_business",
                "description": "Default account for withholding tax asset (e.g., Withholding Tax Assets)",
            },
            # Enable Construction Service
            {
                "fieldname": "construction_service",
                "label": "Enable Construction Service",
                "fieldtype": "Check",
                "insert_after": "default_wht_account",
                "description": "Enable construction service features including retention calculations",
                "default": 0,
            },
            # Default Retention Rate (%)
            {
                "fieldname": "default_retention_rate",
                "fieldtype": "Percent",
                "label": "Default Retention Rate (%)",
                "insert_after": "construction_service",
                "depends_on": "eval:doc.construction_service",
                "description": "Default retention rate for construction projects (e.g., 5% for most projects)",
                "default": "5",
                "precision": 2,
            },
            # Default Retention Account
            {
                "fieldname": "default_retention_account",
                "fieldtype": "Link",
                "label": "Default Retention Account",
                "options": "Account",
                "insert_after": "default_retention_rate",
                "depends_on": "eval:doc.construction_service",
                "description": "Default account for retention liability (e.g., Construction Retention Payable)",
            },
            # Right Column
            {
                "fieldname": "thai_accounting_column_right",
                "fieldtype": "Column Break",
                "insert_after": "default_retention_account",
            },
            # Output VAT Undue Account field
            {
                "fieldname": "default_output_vat_undue_account",
                "fieldtype": "Link",
                "label": "Default Output VAT Undue Account",
                "options": "Account",
                "insert_after": "thai_accounting_column_right",
                "description": "Default account for Output VAT undue (e.g., Output VAT Undue)",
            },
            # Output VAT Output Account field
            {
                "fieldname": "default_output_vat_account",
                "fieldtype": "Link",
                "label": "Default Output VAT Account",
                "options": "Account",
                "insert_after": "default_output_vat_undue_account",
                "description": "Default account for Output VAT (e.g., Output VAT)",
            },
            # Input VAT Undue Account field
            {
                "fieldname": "default_input_vat_undue_account",
                "fieldtype": "Link",
                "label": "Default Input VAT Undue Account",
                "options": "Account",
                "insert_after": "default_output_vat_account",
                "description": "Default account for Input VAT undue (e.g., Input VAT Undue)",
            },
            # Input VAT Account field
            {
                "fieldname": "default_input_vat_account",
                "fieldtype": "Link",
                "label": "Default Input VAT Account",
                "options": "Account",
                "insert_after": "default_input_vat_undue_account",
                "description": "Default account for Input VAT (e.g., Input VAT)",
            },
            # WHT Debt Account field
            {
                "fieldname": "default_wht_debt_account",
                "fieldtype": "Link",
                "label": "Default Withholding Tax Debt Account",
                "options": "Account",
                "insert_after": "default_input_vat_account",
                "description": "Default account for withholding tax debt (e.g., Withholding Tax Debt)",
            },
            # Default Company Branch Code field
            {
                "fieldname": "default_company_branch_code",
                "fieldtype": "Data",
                "label": "Default Company Branch Code",
                "insert_after": "default_wht_debt_account",
                "description": "Default company branch code (e.g., 00000)",
                "default": "00000",
            },
            # Export Settings (from thai_business_suite)
            {
                "fieldname": "tbs_custom_require_export_documentation",
                "fieldtype": "Check",
                "label": "Require Export Documentation",
                "insert_after": "default_company_branch_code",
                "default": "0",
                "description": "Require export fields (license, port, shipping bill) before submitting export invoices",
            },
            {
                "fieldname": "tbs_custom_default_export_account",
                "fieldtype": "Link",
                "label": "Default Export Sales Account",
                "options": "Account",
                "depends_on": "eval:doc.tbs_custom_require_export_documentation",
                "insert_after": "tbs_custom_require_export_documentation",
                "description": "Default income account for export sales transactions",
            },
            {
                "fieldname": "pd_custom_default_expense_claim_account",
                "fieldtype": "Link",
                "label": "Default Expense Claim Account",
                "options": "Account",
                "insert_after": "tbs_custom_default_export_account",
                "description": "Default expense claim type account (fall back account)",
            },
            # Disable Default ERPNext's TDS
            {
                "fieldname": "pd_custom_disable_erpnext_tds",
                "fieldtype": "Check",
                "label": "Disable ERPNext default TDS",
                "insert_after": "pd_custom_default_expense_claim_account",
                "default": "1",
                "description": "Need to disable ERPNext's default TDS if using in Thailand",
            },
            # Thai Registration Documents [พค.0401 บอจ.1 บอจ.2 บอจ.3 บอจ.4 บอจ.5]
            {
                "fieldname": "pd_custom_thai_register_docs_section",
                "fieldtype": "Section Break",
                "label": "Thai Registration Documents",
                "insert_after": "pd_custom_disable_erpnext_tds",
                "collapsible": 1,
            },
            {
                "fieldname": "pd_custom_company_pk0401",
                "fieldtype": "Attach",
                "label": "Company PK 0401",
                "description": "PK 0401 (PDF or JPEG)",
                "insert_after": "pd_custom_thai_register_docs_section",
            },
            {
                "fieldname": "pd_custom_company_pk0401_preview",
                "fieldtype": "HTML",
                "label": "Company PK 0401 Preview",
                "insert_after": "pd_custom_company_pk0401",
            },
            {
                "fieldname": "pd_custom_company_boj1",
                "fieldtype": "Attach",
                "label": "Company BOJ 1",
                "description": "BOJ 1 (PDF or JPEG)",
                "insert_after": "pd_custom_company_pk0401_preview",
            },
            {
                "fieldname": "pd_custom_company_boj1_preview",
                "fieldtype": "HTML",
                "label": "Company BOJ 1 Preview",
                "insert_after": "pd_custom_company_boj1",
            },
            {
                "fieldname": "pd_custom_company_boj2",
                "fieldtype": "Attach",
                "label": "Company BOJ 2",
                "description": "BOJ 2 (PDF or JPEG)",
                "insert_after": "pd_custom_company_boj1_preview",
            },
            {
                "fieldname": "pd_custom_company_boj2_preview",
                "fieldtype": "HTML",
                "label": "Company BOJ 2 Preview",
                "insert_after": "pd_custom_company_boj2",
            },
            {
                "fieldname": "pd_custom_company_boj_column",
                "fieldtype": "Column Break",
                "insert_after": "pd_custom_company_boj2_preview",
            },
            {
                "fieldname": "pd_custom_company_boj3",
                "fieldtype": "Attach",
                "label": "Company BOJ 3",
                "description": "BOJ 3 (PDF or JPEG)",
                "insert_after": "pd_custom_company_boj_column",
            },
            {
                "fieldname": "pd_custom_company_boj3_preview",
                "fieldtype": "HTML",
                "label": "Company BOJ 3 Preview",
                "insert_after": "pd_custom_company_boj3",
            },
            {
                "fieldname": "pd_custom_company_boj4",
                "fieldtype": "Attach",
                "label": "Company BOJ 4",
                "description": "BOJ 4 (PDF or JPEG)",
                "insert_after": "pd_custom_company_boj3_preview",
            },
            {
                "fieldname": "pd_custom_company_boj4_preview",
                "fieldtype": "HTML",
                "label": "Company BOJ 4 Preview",
                "insert_after": "pd_custom_company_boj4",
            },
            {
                "fieldname": "pd_custom_company_boj5",
                "fieldtype": "Attach",
                "label": "Company BOJ 5",
                "description": "BOJ 5 (PDF or JPEG)",
                "insert_after": "pd_custom_company_boj4_preview",
            },
            {
                "fieldname": "pd_custom_company_boj5_preview",
                "fieldtype": "HTML",
                "label": "Company BOJ 5 Preview",
                "insert_after": "pd_custom_company_boj5",
            },
            # Thai Register Name
            {
                "fieldname": "pd_custom_company_register_name",
                "fieldtype": "Data",
                "label": "Register Name (TH)",
                "insert_after": "registration_details",
            },
            {
                "fieldname": "pd_custom_company_name_en",
                "fieldtype": "Data",
                "label": "Register Name (EN)",
                "insert_after": "pd_custom_company_register_name",
            },
            {
                "fieldname": "pd_custom_company_certificate_column",
                "fieldtype": "Column Break",
                "insert_after": "pd_custom_company_name_en",
            },
            {
                "fieldname": "pd_custom_company_certificate",
                "fieldtype": "Attach",
                "label": "Company Certificate",
                "description": "หนังสือรับรองบริษัท (PDF or JPEG)",
                "insert_after": "pd_custom_company_certificate_column",
            },
            {
                "fieldname": "pd_custom_company_certificate_preview",
                "fieldtype": "HTML",
                "label": "Company Certificate Preview",
                "insert_after": "pd_custom_company_certificate",
            },
        ]
    }

    try:
        print("DEBUG: Creating custom fields with debugging output...")

        # Create custom fields
        create_custom_fields(custom_fields, update=True)

        print("✅ Company Thai tax fields created successfully!")
        print("   Thai Translation Fields:")
        print("   - Company: enable_thai_accounting_translation (checkbox)")
        print("   - Company: auto_populate_thai_accounts (button)")
        print("   WHT Fields:")
        print("   - Company: thailand_service_business (checkbox)")
        print("   - Company: default_wht_rate (percentage)")
        print("   - Company: default_wht_account (link to Account)")
        print("   Construction/Retention Fields:")
        print("   - Company: construction_service (checkbox)")
        print("   - Company: default_retention_rate (percentage)")
        print("   - Company: default_retention_account (link to Account)")
        print("   VAT Account Fields:")
        print("   - Company: default_output_vat_undue_account (link to Account)")
        print("   - Company: default_output_vat_account (link to Account)")
        print("   - Company: default_input_vat_undue_account (link to Account)")
        print("   - Company: default_input_vat_account (link to Account)")
        print("   - Company: default_wht_debt_account (link to Account)")
        print("   - Company: default_company_branch_code (data)")
        print("   Export Fields (from thai_business_suite):")
        print("   - Company: tbs_custom_require_export_documentation (checkbox)")
        print("   - Company: tbs_custom_default_export_account (link to Account)")
        # Setup default accounts for companies
        # _setup_default_accounts()  # Commented out - Chart of Accounts is dynamic per user

        # Fix idx conflicts by positioning fields after all DocFields
        _fix_field_positioning()
        _set_company_registration_field_order()

        frappe.db.commit()
        print("✅ Company Thai tax fields installation completed!")

    except Exception as e:
        print(f"❌ Error installing Company Thai tax fields: {str(e)}")
        frappe.db.rollback()
        raise


def _fix_field_positioning():
    """Fix idx conflicts by positioning Thai fields after all standard DocFields."""

    print("   Fixing field positioning to avoid idx conflicts...")

    # Find the highest DocField idx for Company
    max_docfield_idx = (
        cast(
            "Any",
            frappe.db.sql("""
        SELECT MAX(idx) as max_idx FROM `tabDocField` WHERE parent = 'Company'
    """),
        )[0][0]
        or 0
    )

    # Thai fields in correct order
    thai_fields_order = [
        ("accounts_thai_tab", "asset_received_but_not_billed"),
        ("thai_accounting_section", "accounts_thai_tab"),
        ("thai_accounting_column_left", "thai_accounting_section"),
        ("enable_thai_accounting_translation", "thai_accounting_column_left"),
        ("auto_populate_thai_accounts", "enable_thai_accounting_translation"),
        ("thailand_service_business", "auto_populate_thai_accounts"),
        ("thailand_apply_wht_to_contracts", "thailand_service_business"),
        ("default_wht_rate", "thailand_apply_wht_to_contracts"),
        ("default_wht_account", "default_wht_rate"),
        ("construction_service", "default_wht_account"),
        ("default_retention_rate", "construction_service"),
        ("default_retention_account", "default_retention_rate"),
        ("thai_accounting_column_right", "default_retention_account"),
        ("default_output_vat_undue_account", "thai_accounting_column_right"),
        ("default_output_vat_account", "default_output_vat_undue_account"),
        ("default_input_vat_undue_account", "default_output_vat_account"),
        ("default_input_vat_account", "default_input_vat_undue_account"),
        ("default_wht_debt_account", "default_input_vat_account"),
        ("default_company_branch_code", "default_wht_debt_account"),
        ("tbs_custom_require_export_documentation", "default_company_branch_code"),
        ("tbs_custom_default_export_account", "tbs_custom_require_export_documentation"),
    ]

    # Position Thai fields starting after max DocField idx
    current_idx = max_docfield_idx + 1

    for fieldname, insert_after in thai_fields_order:
        custom_field_name = f"Company-{fieldname}"

        if frappe.db.exists("Custom Field", custom_field_name):
            frappe.db.set_value(
                "Custom Field",
                custom_field_name,
                cast("Any", {"idx": current_idx, "insert_after": insert_after}),
            )
            current_idx += 1

    print(
        f"   ✓ Positioned Thai fields at idx {max_docfield_idx + 1}+ (after DocField max of {max_docfield_idx})"
    )


def _setup_default_accounts():  # Commented out - Chart of Accounts is dynamic per user
    """Setup default accounts for companies with Thai tax features enabled."""

    try:
        # Get all companies with Thailand service business enabled
        thai_companies = frappe.get_all(
            "Company",
            filters={"thailand_service_business": 1},
            fields=["name", "default_currency", "abbr"],
        )

        for company in thai_companies:
            print(f"   Setting up accounts for {company.name}...")

            # Setup WHT account if not already set
            if not frappe.db.get_value("Company", company.name, "default_wht_account"):
                wht_account = _find_or_suggest_wht_account(company)
                if wht_account:
                    frappe.db.set_value(
                        "Company", company.name, "default_wht_account", wht_account
                    )
                    print(f"   ✓ Set default WHT account: {wht_account}")

            # Setup VAT accounts if not already set
            vat_accounts = _find_vat_accounts(company)

            if vat_accounts.get("vat_undue") and not frappe.db.get_value(
                "Company", company.name, "default_output_vat_undue_account"
            ):
                frappe.db.set_value(
                    "Company",
                    company.name,
                    "default_output_vat_undue_account",
                    vat_accounts["vat_undue"],
                )
                print(f"   ✓ Set default output VAT undue account: {vat_accounts['vat_undue']}")

            if vat_accounts.get("vat_output") and not frappe.db.get_value(
                "Company", company.name, "default_output_vat_account"
            ):
                frappe.db.set_value(
                    "Company",
                    company.name,
                    "default_output_vat_account",
                    vat_accounts["vat_output"],
                )
                print(f"   ✓ Set default output VAT account: {vat_accounts['vat_output']}")

    except Exception as e:
        print(f"   ⚠️  Warning: Could not setup default accounts: {str(e)}")


def _find_or_suggest_wht_account(company):  # Commented out - Chart of Accounts is dynamic per user
    """Find existing or suggest WHT account for a company."""

    try:
        # Try to find existing WHT accounts
        wht_accounts = frappe.get_all(
            "Account",
            filters={
                "company": company.name,
                "account_name": ["like", "%withholding%"],
                "is_group": 0,
            },
            fields=["name", "account_name"],
        )

        if wht_accounts:
            print(f"   ✓ Found existing WHT account: {wht_accounts[0].name}")
            return wht_accounts[0].name

        # Try alternative search terms
        alt_accounts = frappe.get_all(
            "Account",
            filters={"company": company.name, "account_name": ["like", "%tax%"], "is_group": 0},
            fields=["name", "account_name"],
        )

        for account in alt_accounts:
            if "asset" in account.account_name.lower() and "tax" in account.account_name.lower():
                print(f"   ✓ Found suitable tax asset account: {account.name}")
                return account.name

        print(f"   ⚠️  No suitable WHT account found for {company.name}. Please create manually.")
        return None

    except Exception as e:
        print(f"   ⚠️  Error finding WHT account for {company.name}: {str(e)}")
        return None


def _find_vat_accounts(company):  # Commented out - Chart of Accounts is dynamic per user
    """Find existing VAT accounts for a company."""

    try:
        # Try to find existing VAT accounts
        vat_accounts = frappe.get_all(
            "Account",
            filters={"company": company.name, "account_name": ["like", "%VAT%"], "is_group": 0},
            fields=["name", "account_name"],
        )

        result = {"vat_undue": None, "vat_output": None}

        for account in vat_accounts:
            account_name_lower = account.account_name.lower()

            # Look for VAT undue accounts
            if "undue" in account_name_lower and "output" in account_name_lower:
                result["vat_undue"] = account.name
                print(f"   ✓ Found VAT undue account: {account.name}")

            # Look for output VAT accounts
            elif (
                "output" in account_name_lower
                and "vat" in account_name_lower
                and "undue" not in account_name_lower
            ):
                result["vat_output"] = account.name
                print(f"   ✓ Found output VAT account: {account.name}")

        return result

    except Exception as e:
        print(f"   ⚠️  Error finding VAT accounts for {company.name}: {str(e)}")
        return {"vat_undue": None, "vat_output": None}


def remove_company_thai_tax_fields():
    """Remove all Thai tax-related custom fields from Company doctype during uninstallation."""

    print("Removing Company Thai Tax Fields...")

    # List of all Company Thai tax fields to remove (including translation fields)
    fields_to_remove = [
        # Thai Accounting Translation Fields
        "accounts_thai_tab",
        "thai_accounting_section",
        "thai_accounting_column_left",
        "enable_thai_accounting_translation",
        "auto_populate_thai_accounts",
        "thai_accounting_column_right",
        # WHT (Withholding Tax) Fields
        "thailand_service_business",
        "thailand_apply_wht_to_contracts",
        "default_wht_rate",
        "default_wht_account",
        # Construction Service & Retention Fields
        "construction_service",
        "default_retention_rate",
        "default_retention_account",
        # VAT Account Fields
        "default_output_vat_undue_account",
        "default_output_vat_account",
        "default_input_vat_undue_account",
        "default_input_vat_account",
        "default_wht_debt_account",
        "default_company_branch_code",
        # Export Fields (from thai_business_suite)
        "tbs_custom_require_export_documentation",
        "tbs_custom_default_export_account",
        # Company Register Name Fields
        "pd_custom_company_register_name",
        "pd_custom_company_name_en",
    ]

    try:
        remove_company_certificate_fields()
        removed_count = 0
        for field_name in fields_to_remove:
            try:
                # Check if custom field exists
                custom_field_name = f"Company-{field_name}"
                if frappe.db.exists("Custom Field", custom_field_name):
                    frappe.delete_doc("Custom Field", custom_field_name)
                    print(f"✅ Removed Company.{field_name}")
                    removed_count += 1
                else:
                    print(f"⏭️ Company.{field_name} not found (already removed)")
            except Exception as e:
                print(f"❌ Error removing Company.{field_name}: {str(e)}")

        frappe.db.commit()
        print(f"✅ Successfully removed {removed_count} Company Thai tax fields")

    except Exception as e:
        print(f"❌ Error removing Company Thai tax fields: {str(e)}")
        frappe.db.rollback()
        raise


def check_company_thai_tax_fields():
    """Check if Company Thai tax fields are properly installed."""

    print("Checking Company Thai Tax Fields Installation...")

    # company_meta = frappe.get_meta("Company")  # Not needed - using frappe.db.exists instead

    # Check each field (including translation fields)
    fields_to_check = [
        # Thai Accounting Translation Fields
        "accounts_thai_tab",
        "thai_accounting_section",
        "thai_accounting_column_left",
        "enable_thai_accounting_translation",
        "auto_populate_thai_accounts",
        "thai_accounting_column_right",
        # WHT (Withholding Tax) Fields
        "thailand_service_business",
        "thailand_apply_wht_to_contracts",
        "default_wht_rate",
        "default_wht_account",
        # Construction Service & Retention Fields
        "construction_service",
        "default_retention_rate",
        "default_retention_account",
        # VAT Account Fields
        "default_output_vat_undue_account",
        "default_output_vat_account",
        "default_input_vat_undue_account",
        "default_input_vat_account",
        "default_wht_debt_account",
        "default_company_branch_code",
        # Export Fields (from thai_business_suite)
        "tbs_custom_require_export_documentation",
        "tbs_custom_default_export_account",
        # Company Register Name Fields
        "pd_custom_company_register_name",
        "pd_custom_company_name_en",
        *COMPANY_DOCUMENT_FIELDS,
    ]

    all_fields_exist = True

    for field_name in fields_to_check:
        if frappe.db.exists("Custom Field", f"Company-{field_name}"):
            print(f"✅ Company.{field_name} - Installed")
        else:
            print(f"❌ Company.{field_name} - Missing")
            all_fields_exist = False

    return all_fields_exist


if __name__ == "__main__":
    install_company_thai_tax_fields()
