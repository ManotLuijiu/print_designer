app_name = "print_designer"
app_title = "Print Designer"
app_publisher = "Frappe Technologies Pvt Ltd."
app_description = "Frappe App to Design Print Formats using interactive UI."
app_email = "hello@frappe.io"
app_license = "AGPLv3"

required_apps = ["erpnext"]

# Custom bench commands
commands = [
    # Signature field management (clean installation system)
    "print_designer.commands.install_signature_fields.install_signature_fields_cmd",
    "print_designer.commands.install_signature_fields.check_signature_fields_cmd",
    "print_designer.commands.install_signature_fields.uninstall_signature_fields_cmd",
    # Customer field management (Branch Code for Thai tax invoices)
    "print_designer.commands.install_customer_fields.install_customer_fields_cmd",
    "print_designer.commands.install_customer_fields.check_customer_fields_cmd",
    "print_designer.commands.install_customer_fields.uninstall_customer_fields_cmd",
    # Supplier field management (Branch Code for Thai tax invoices)
    "print_designer.commands.install_supplier_fields.install_supplier_fields_cmd",
    "print_designer.commands.install_supplier_fields.check_supplier_fields_cmd",
    "print_designer.commands.install_supplier_fields.uninstall_supplier_fields_cmd",
    "print_designer.commands.install_print_format_fields.install_print_format_fields_cmd",  # Print Format custom fields
    "print_designer.commands.install_print_format_fields.check_print_format_fields_cmd",  # Check status
    "print_designer.commands.install_thai_form_50_twi.install_thai_form_50_twi",
    "print_designer.commands.install_delivery_qr.install_delivery_qr",
    "print_designer.commands.install_complete_system.install_complete_system",
    "print_designer.commands.install_complete_system.check_system_status",
    "print_designer.commands.install_delivery_fields.install_delivery_note_fields",
    "print_designer.commands.install_typography_system.install_typography_system",
    # DISABLED: Old retention installer - replaced by enhanced retention installer (file renamed to .backup)
    # "print_designer.commands.install_retention_fields.install_retention_fields",
    # "print_designer.commands.install_retention_fields.check_retention_fields",
    "print_designer.commands.install_enhanced_retention_fields.install_enhanced_retention_fields",
    "print_designer.commands.install_enhanced_retention_fields.check_enhanced_retention_fields",
    # REMOVED: install_thailand_wht_fields commands - Now handled by separate quotation module
    "print_designer.commands.install_item_service_field.install_item_service_field",
    "print_designer.commands.install_item_service_field.check_item_service_field",
    "print_designer.commands.install_wht_rate_field.install_wht_rate_field",
    "print_designer.commands.install_wht_rate_field.check_wht_rate_field",
    "print_designer.commands.install_company_tab.install_company_tab",
    "print_designer.commands.install_company_tab.remove_company_tab",
    "print_designer.commands.fix_target_signature_field.fix_target_signature_field",
    "print_designer.commands.emergency_fix_watermark.emergency_fix_watermark",
    "print_designer.commands.install_retention_client_script.install_retention_client_script",
    "print_designer.commands.install_retention_client_script.check_retention_client_script",
    # Field validation commands
    "print_designer.commands.validate_construction_service_field.validate_construction_service_field",
    "print_designer.commands.validate_construction_service_field.check_construction_service_dependencies",
    "print_designer.commands.validate_construction_service_field.test_construction_service_functionality",
    "print_designer.commands.test_print_designer_installation.test_complete_print_designer_installation",
    # Production fix commands
    "print_designer.commands.force_install_construction_service.force_install_construction_service",
    # Company Thai Tax Fields (check function only - installation handled in after_install)
    "print_designer.commands.install_company_thai_tax_fields.check_company_thai_tax_fields",
    # Thai Account Translation Fields
    "print_designer.commands.install_account_thai_fields.install_account_thai_fields",
    "print_designer.commands.install_account_thai_fields.check_account_thai_fields_status",
    "print_designer.commands.install_account_thai_fields.remove_account_thai_translation_fields",
    # Account translation system commands (simple direct approach)
    "print_designer.commands.apply_account_thai_translations.execute",
    "print_designer.commands.apply_account_thai_translations.apply_account_thai_translations",
    "print_designer.commands.apply_account_thai_translations.get_translation_stats",
    "print_designer.commands.apply_account_thai_translations.check_glossary_coverage",
    # Account file generation for external server access
    "print_designer.utils.account_file_api.generate_files",
    "print_designer.utils.account_file_api.check_files",
    # Thai Language Setup Commands (check functions only - installation handled in after_install)
    "print_designer.install_utils.thai_defaults.check_thai_language_setup",
    # Thai WHT System Commands (DocType-specific check functions)
    # Note: install_thai_wht_preview.py deleted - functionality moved to DocType-specific field installers
    # Payment Entry check functions (installation handled in after_install/before_uninstall)
    "print_designer.commands.install_payment_entry_fields.check_payment_entry_fields_status",
    # Console Utilities for Development and Debugging
    "print_designer.commands.console_utils.execute_sql_query",
    "print_designer.commands.console_utils.check_custom_field",
    "print_designer.commands.console_utils.fix_fetch_from_field",
    "print_designer.commands.console_utils.check_thai_tax_fields_status",
    # Purchase Invoice and Purchase Order check functions (installation/removal handled in after_install/before_uninstall)
    "print_designer.commands.install_purchase_invoice_fields.check_purchase_invoice_fields",
    "print_designer.commands.install_purchase_order_fields.check_purchase_order_fields",
    # Thai WHT Override Testing
    "print_designer.commands.test_thai_wht_override.execute",
    "print_designer.commands.test_thai_wht_override.test_purchase_order_wht_override",
    # Thai WHT Calculation Precision Testing
    "print_designer.regional.purchase_order_wht_override.test_thai_wht_calculation_precision",
    "print_designer.regional.purchase_order_wht_override.test_thai_wht_automation",
    # Purchase Invoice Thai WHT Testing
    "print_designer.regional.purchase_invoice_wht_override.test_thai_wht_automation",
    # Payment Entry Thai tax fields are installed by install_payment_entry_fields.py
    # "print_designer.commands.install_wht_certificate_link_field.install_wht_certificate_link_field",
    # "print_designer.commands.install_wht_certificate_link_field.check_wht_certificate_link_field",
    # Field cleanup commands
    "print_designer.commands.cleanup_has_thai_taxes_field.cleanup_has_thai_taxes_field",
    "print_designer.commands.cleanup_has_thai_taxes_field.check_has_thai_taxes_field_status",
    # PND Form testing utilities
    "print_designer.commands.test_pnd_population.test_pnd_population",
    # Employee Thai Tax ID field
    "print_designer.commands.install_employee_thai_tax_fields.install_employee_thai_tax_fields",
    "print_designer.commands.install_employee_thai_tax_fields.remove_employee_thai_tax_fields",
    "print_designer.commands.install_employee_thai_tax_fields.check_employee_thai_tax_fields",
    # Thai Billing link field moved to thai_business_suite
]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
app_include_js = [
    "print_watermark.bundle.js",
    "print_designer.app.bundle.js",
    # "print_override.bundle.js",
]

app_include_css = [
    "thai_fonts.bundle.css",
    # Additional CSS files are included via doctype_js or conditionally loaded
]


# include js, css files in header of web template
# web_include_css = "/assets/print_designer/css/print_designer.css"
# web_include_js = "/assets/print_designer/js/print_designer.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "print_designer/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
page_js = {
    "print": [
        "public/js/print_table_borders.js",
        "public/js/print.js",
        "print_designer/js/print_designer/client_scripts/safe_pdf_client.js",
        "print_designer/js/print_designer/client_scripts/print.js",
    ],
    "point-of-sale": "print_designer/print_designer/client_scripts/point_of_sale.js",
}

# include js in doctype views
doctype_js = {
    "Print Format": [
        "public/js/print_format/print_format.js",
        "public/js/print_format/print_format_conversion_dialog.js",
    ],
    # "Print Settings": "print_designer/client_scripts/print_settings.js",
    "Client Script": "print_designer/client_scripts/client_script.js",
    # "Global Defaults": "print_designer/client_scripts/global_defaults.js",
    # Corrected path for doctype_js
    "Quotation": [
        "public/js/thailand_wht/thailand_wht_vat_helper.js",
        "public/js/thailand_wht/thailand_wht_quotation.js",
    ],
    "Item": "public/js/thailand_wht/thailand_wht_item.js",
    "Payment Entry": [
        "public/js/delivery_approval.js",
        "public/js/thailand_wht/thailand_wht_payment_entry.js",
        "public/js/payment_entry_thai_tax.js",
        "public/js/payment_entry_wht_certificate.js",
        "public/js/payment_entry.js",
        "public/js/payment_entry_receive_wht_register.js",
    ],
    "Sales Invoice": [
        "public/js/invoice_schedule/sales_invoice_milestone_grid.js",
        "public/js/invoice_schedule/sales_invoice_milestone_totals.js",
        "public/js/thailand_wht/thailand_wht_vat_helper.js",
        "public/js/thailand_wht/thailand_wht_sales_invoice.js",
        "public/js/sales_invoice/vat_preview.js",
        "public/js/sales_invoice/output_vat_report.js",
    ],
    "Sales Order": [
        "public/js/thailand_wht/thailand_wht_vat_helper.js",
        "public/js/thailand_wht/thailand_wht_sales_order.js",
        "public/js/invoice_schedule/sales_order_invoice_schedule.js",
    ],
    "Purchase Order": [
        "public/js/thailand_wht/thailand_wht_vat_helper.js",
        "public/js/thailand_wht/thailand_wht_purchase_order.js",
    ],
    "Purchase Invoice": [
        "public/js/thailand_wht/thailand_wht_vat_helper.js",
        "public/js/thailand_wht/thailand_wht_purchase_invoice.js",
    ],
    "Print Settings": "public/js/print_format/print_settings.js",
    "Signature Basic Information": "public/js/stamps_signatures/signature_basic_information.js",
    "Delivery Note": "public/js/delivery_note/delivery_approval.js",
    "Company": ["public/js/print_format/company.js", "public/js/company/company_thai_accounts.js"],
    "Designation": "public/js/stamps_signatures/designation_signature.js",
}
doctype_list_js = {
    "Tax Withholding Category": "public/js/tax_withholding_category_list.js",
}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Fixtures for deployment
# Note: Custom fields are installed programmatically via install.py to handle existing fields gracefully
# Fixtures are used for Client Scripts and Property Setters only
fixtures = [
    {"doctype": "Print Format", "filters": [["module", "=", "Print Designer"]]},
    {"doctype": "Report", "filters": [["module", "=", "Print Designer"]]},
    # {
    #     "doctype": "Custom Field",
    #     "filters": [
    #         [
    #             "name",
    #             "in",
    #             [
    #                 # Company DocType - All Custom Fields for Print Designer
    #                 # Company - Stamps & Signatures Fields (relocated to proper sections)
    #                 "Company-company_signatures_section",
    #                 "Company-authorized_signature_1",
    #                 "Company-authorized_signature_2",
    #                 "Company-ceo_signature",
    #                 "Company-company_stamps_section",
    #                 "Company-company_stamp_1",
    #                 "Company-company_stamp_2",
    #                 "Company-official_seal",
    #                 # Company - Thai Business Configuration
    #                 "Company-thailand_service_business",
    #                 "Company-default_wht_account",
    #                 "Company-default_wht_rate",
    #                 "Company-default_output_vat_undue_account",
    #                 "Company-default_output_vat_account",
    #                 "Company-default_input_vat_undue_account",
    #                 "Company-default_input_vat_account",
    #                 "Company-construction_service",
    #                 "Company-default_retention_rate",
    #                 "Company-default_retention_account",
    #                 # Company - Retention Settings
    #                 "Company-retention_section",
    #                 "Company-retention_enabled",
    #                 "Company-retention_percentage",
    #                 "Company-retention_account",
    #                 "Company-retention_description",
    #                 "Company-retention_notes",
    #                 # Company - Thai WHT Settings
    #                 "Company-thai_wht_section",
    #                 "Company-wht_enabled",
    #                 "Company-default_wht_rate",
    #                 "Company-wht_liability_account",
    #                 "Company-pd_custom_wht_description",
    #                 "Company-pd_custom_wht_certificate_required",
    #                 # Company - Typography Settings
    #                 "Company-typography_section",
    #                 "Company-default_print_font",
    #                 "Company-enable_thai_fonts",
    #                 "Company-custom_css_styles",
    #                 # Company - Watermark Settings
    #                 "Company-watermark_section",
    #                 "Company-default_watermark_text",
    #                 "Company-watermark_enabled",
    #                 "Company-watermark_position",
    #                 "Company-watermark_opacity",
    #                 # Company - Print Format Settings
    #                 "Company-print_format_section",
    #                 "Company-default_print_format",
    #                 "Company-enable_company_signature",
    #                 "Company-auto_apply_watermark",
    #                 # Company - Document Numbering
    #                 "Company-document_numbering_section",
    #                 "Company-custom_invoice_prefix",
    #                 "Company-enable_thai_numbering",
    #                 "Company-thai_business_registration",
    #                 "Company-vat_registration_number",
    #                 # Employee - Thai Tax ID
    #                 "Employee-pd_custom_thai_tax_id",
    #                 # Account - Thai Translation Fields
    #                 "Account-account_name_th",
    #                 "Account-auto_translate_thai",
    #                 "Account-thai_notes",
    #                 # Sales Invoice - Signature Fields
    #                 "Sales Invoice-pd_custom_prepared_by_signature",
    #                 "Sales Invoice-pd_custom_approved_by_signature",
    #                 # Sales Invoice - Watermark Field
    #                 "Sales Invoice-pd_custom_watermark_text",
    #                 # Sales Invoice - Example Co., Ltd. Tab
    #                 "Sales Invoice-your_app_tab",
    #                 # Removed redundant Thai Tax Information Fields - using pd_custom_wht_preview_section instead
    #                 # Sales Invoice - Thai Compliance Fields
    #                 "Sales Invoice-thai_compliance_section",
    #                 "Sales Invoice-thai_vat_eligible",
    #                 "Sales Invoice-thai_export_eligible",
    #                 "Sales Invoice-thai_cash_receipt",
    #                 # Sales Invoice - VAT Treatment Field
    #                 "Sales Invoice-custom_vat_treatment",
    #                 # Sales Invoice - WHT (Withholding Tax) Fields
    #                 "Sales Invoice-pd_custom_subject_to_wht",
    #                 "Sales Invoice-pd_custom_wht_income_type",
    #                 "Sales Invoice-pd_custom_wht_description",
    #                 "Sales Invoice-pd_custom_wht_certificate_required",
    #                 "Sales Invoice-pd_custom_net_total_after_wht",
    #                 "Sales Invoice-pd_custom_net_total_after_wht_words",
    #                 "Sales Invoice-pd_custom_wht_note",
    #                 # Sales Invoice - Thai WHT Preview Fields
    #                 "Sales Invoice-pd_custom_wht_preview_section",
    #                 "Sales Invoice-pd_custom_wht_amounts_cb",
    #                 "Sales Invoice-pd_custom_wht_preview_cb",
    #                 # Sales Invoice - Retention System Fields
    #                 "Sales Invoice-pd_custom_subject_to_retention",
    #                 "Sales Invoice-pd_custom_net_after_wht_retention",
    #                 "Sales Invoice-pd_custom_net_after_wht_retention_words",
    #                 "Sales Invoice-pd_custom_retention_note",
    #                 "Sales Invoice-pd_custom_retention_pct",
    #                 "Sales Invoice-pd_custom_retention_amount",
    #                 "Sales Invoice-pd_custom_withholding_tax_pct",
    #                 "Sales Invoice-pd_custom_withholding_tax_amount",
    #                 "Sales Invoice-pd_custom_payment_amount",
    #                 # Quotation - Signature Fields
    #                 "Quotation-pd_custom_prepared_by_signature",
    #                 # Quotation - Watermark Field
    #                 "Quotation-pd_custom_watermark_text",
    #                 # Quotation - VAT Treatment Field
    #                 "Quotation-pd_custom_vat_treatment",
    #                 # Quotation - WHT (Withholding Tax) Fields
    #                 "Quotation-pd_custom_wht_note",
    #                 "Quotation-pd_custom_subject_to_wht",
    #                 "Quotation-pd_custom_wht_description",
    #                 "Quotation-pd_custom_wht_income_type",
    #                 "Quotation-pd_custom_net_total_after_wht_words",
    #                 "Quotation-pd_custom_net_total_after_wht",
    #                 # Quotation - Thai WHT Preview Fields
    #                 "Quotation-pd_custom_wht_preview_section",
    #                 "Quotation-pd_custom_wht_amounts_cb",
    #                 "Quotation-pd_custom_wht_preview_cb",
    #                 # Quotation - Retention System Fields
    #                 "Quotation-pd_custom_subject_to_retention",
    #                 "Quotation-pd_custom_net_after_wht_retention",
    #                 "Quotation-pd_custom_net_after_wht_retention_words",
    #                 "Quotation-pd_custom_retention_pct",
    #                 "Quotation-pd_custom_retention_amount",
    #                 "Quotation-pd_custom_retention_note",
    #                 "Quotation-pd_custom_withholding_tax_pct",
    #                 "Quotation-pd_custom_withholding_tax_amount",
    #                 "Quotation-pd_custom_payment_amount",
    #                 # Sales Order - Signature Fields
    #                 "Sales Order-pd_custom_prepared_by_signature",
    #                 "Sales Order-pd_custom_approved_by_signature",
    #                 # Sales Order - Watermark Field
    #                 "Sales Order-pd_custom_watermark_text",
    #                 # Sales Order - Deposit Fields
    #                 "Sales Order-has_deposit",
    #                 "Sales Order-deposit_invoice",
    #                 "Sales Order-percent_deposit",
    #                 "Sales Order-column_break_euapx",
    #                 "Sales Order-section_break_o8q38",
    #                 "Sales Order-deposit_deduction_method",
    #                 # Sales Order - VAT Treatment Field
    #                 "Sales Order-custom_vat_treatment",
    #                 # Sales Order - WHT (Withholding Tax) Fields
    #                 "Sales Order-pd_custom_subject_to_wht",
    #                 "Sales Order-pd_custom_wht_note",
    #                 "Sales Order-pd_custom_wht_description",
    #                 "Sales Order-pd_custom_wht_income_type",
    #                 "Sales Order-pd_custom_net_total_after_wht_words",
    #                 "Sales Order-pd_custom_net_total_after_wht",
    #                 # Sales Order - Thai WHT Preview Fields
    #                 "Sales Order-pd_custom_wht_preview_section",
    #                 "Sales Order-pd_custom_wht_amounts_cb",
    #                 "Sales Order-pd_custom_wht_preview_cb",
    #                 # Sales Order - Retention System Fields
    #                 "Sales Order-pd_custom_subject_to_retention",
    #                 "Sales Order-pd_custom_net_after_wht_retention",
    #                 "Sales Order-pd_custom_net_after_wht_retention_words",
    #                 "Sales Order-pd_custom_retention_note",
    #                 "Sales Order-pd_custom_retention_pct",
    #                 "Sales Order-pd_custom_retention_amount",
    #                 "Sales Order-pd_custom_withholding_tax_pct",
    #                 "Sales Order-pd_custom_withholding_tax_amount",
    #                 "Sales Order-pd_custom_payment_amount",
    #                 # Customer - Thai WHT Configuration Fields (Print Designer Section)
    #                 "Customer-print_designer_wht_section",
    #                 "Customer-print_designer_wht_column_1",
    #                 "Customer-pd_custom_subject_to_wht",
    #                 "Customer-pd_custom_wht_income_type",
    #                 "Customer-custom_wht_rate",
    #                 "Customer-print_designer_wht_column_2",
    #                 "Customer-is_juristic_person",
    #                 # Payment Entry - Thai Tax Compliance Fields
    #                 "Payment Entry-pd_custom_thai_compliance_tab",
    #                 "Payment Entry-pd_custom_thai_tax_column_1",
    #                 "Payment Entry-pd_custom_tax_base_amount",
    #                 "Payment Entry-pd_custom_tax_invoice_number",
    #                 "Payment Entry-pd_custom_tax_invoice_date",
    #                 "Payment Entry-pd_custom_income_type",
    #                 "Payment Entry-pd_custom_thai_tax_column_2",
    #                 "Payment Entry-pd_custom_wht_certificate_no",
    #                 "Payment Entry-pd_custom_wht_certificate_date",
    #                 "Payment Entry-pd_custom_withholding_tax_amount",
    #                 "Payment Entry-pd_custom_withholding_tax_rate",
    #                 "Payment Entry-pd_custom_net_payment_amount",
    #                 "Payment Entry-pd_custom_apply_withholding_tax",
    #             ],
    #         ]
    #     ],
    # },
    {
        "doctype": "Property Setter",
        "filters": [
            [
                "doc_type",
                "in",
                [
                    "Company",
                    "Customer",
                    "Print Format",
                    "Print Settings",
                    "Global Defaults",
                    "Delivery Note",
                    "Digital Signature",
                    "Signature Basic Information",
                ],
            ]
        ],
    },
    {
        "doctype": "Client Script",
        "filters": [
            [
                "name",
                "in",
                [
                    "Company-Form",
                    "Print Format-Form",
                    "Print Settings-Form",
                    "Delivery Note-Form",
                    "Digital Signature-Form",
                    "Signature Basic Information-Form",
                ],
            ]
        ],
    },
]

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
jinja = {
    "methods": [
        "print_designer.utils.print_labels.translate_print_label",
        "print_designer.utils.print_labels.translate_table_column_label",
        "print_designer.print_designer.page.print_designer.print_designer.render_user_text",
        "print_designer.print_designer.page.print_designer.print_designer.convert_css",
        "print_designer.print_designer.page.print_designer.print_designer.convert_uom",
        "print_designer.print_designer.page.print_designer.print_designer.get_barcode",
        "print_designer.utils.signature_integration.get_signature_data_for_print",
        "print_designer.utils.signature_integration.get_signature_for_document",
        "print_designer.utils.signature_integration.get_available_signatures",
        "print_designer.utils.signature_integration.log_signature_usage",
        # NEW: Signature and stamp methods
        "print_designer.utils.signature_stamp.get_signature_and_stamp_context",
        "print_designer.utils.signature_stamp.get_signature_image_url",
        "print_designer.utils.signature_stamp.get_company_stamp_url",
        "print_designer.utils.signature_stamp.get_signature_image",
        "print_designer.utils.signature_stamp.get_company_stamp_image",
        # Thai language methods
        "print_designer.utils.thai_amount_to_word.thai_money_in_words",
        "print_designer.utils.thai_amount_to_word.get_thai_in_words_for_print",
        "print_designer.utils.thai_amount_to_word.is_thai_format",
        "print_designer.utils.thai_amount_to_word.smart_money_in_words",
        "print_designer.utils.thai_amount_to_word.get_smart_in_words",
        # Thai withholding tax certificate form 50 ทวิ
        "print_designer.custom.form_50_tawi.get_form_50_tawi_data",
        "print_designer.custom.form_50_tawi.get_form_50_tawi_wrapper_class",
        # Delivery Note QR code methods
        "print_designer.custom.delivery_note_qr.generate_delivery_approval_qr",
        "print_designer.custom.delivery_note_qr.get_qr_code_image",
        "print_designer.custom.delivery_note_qr.get_delivery_status",
        # Delivery QR Jinja macros
        "print_designer.utils.delivery_qr_macros.render_delivery_approval_qr",
        # Typography CSS injection
        # "print_designer.api.global_typography.get_typography_css",
        "print_designer.utils.delivery_qr_macros.render_delivery_qr_compact",
        "print_designer.utils.delivery_qr_macros.render_delivery_status_badge",
        "print_designer.utils.delivery_qr_macros.render_delivery_approval_summary",
        "print_designer.utils.delivery_qr_macros.render_delivery_qr_with_instructions",
        "print_designer.utils.delivery_qr_macros.render_legacy_delivery_qr",
        # Sales Invoice QR code methods (Thai e-Tax format)
        "print_designer.custom.sales_invoice_qr.generate_sales_invoice_qr",
        "print_designer.custom.sales_invoice_qr.get_qr_code_for_print",
        "print_designer.custom.sales_invoice_qr.get_invoice_qr_data",
        # Sales Invoice QR Jinja macros
        "print_designer.utils.sales_invoice_qr_macros.render_sales_invoice_qr",
        "print_designer.utils.sales_invoice_qr_macros.render_sales_invoice_qr_footer",
        "print_designer.utils.sales_invoice_qr_macros.render_sales_invoice_verification_info",
        "print_designer.utils.sales_invoice_qr_macros.render_sales_invoice_qr_compact",
        "print_designer.utils.sales_invoice_qr_macros.get_sales_invoice_qr_data_url",
        # Thai Withholding Tax methods
        "print_designer.custom.withholding_tax.get_wht_certificate_data",
        "print_designer.custom.withholding_tax.determine_income_type",
        "print_designer.custom.withholding_tax.convert_to_thai_date",
        "print_designer.custom.withholding_tax.get_suggested_wht_rate",
        # Thai WHT Override and Debug methods
        "print_designer.regional.purchase_order_wht_override.get_thai_wht_calculation_debug_info",
        # Thai purchase VAT book (input VAT report)
        "print_designer.custom.purchase_vat_print.get_purchase_vat_print_data",
        # Thai sales tax report (PP30)
        "print_designer.custom.sales_vat_print.get_sales_vat_print_data",
        # Thai Billing amount conversion moved to thai_business_suite
    ]
}

# Boot session enhancements - consolidated
# (Moved to consolidated boot_session hook below)

# Override whitelisted methods to support signature and stamp in PDF generation and watermarks in print preview
override_whitelisted_methods = {
    "frappe.utils.print_format.download_pdf": "print_designer.utils.signature_stamp.download_pdf_with_signature_stamp",
    # Override print view to add watermark support from sidebar settings
    "frappe.www.printview.get_html_and_style": "print_designer.overrides.printview_watermark.get_html_and_style_with_watermark",
    "frappe.www.printview.get_rendered_template": "print_designer.overrides.printview_watermark.get_rendered_template_with_watermark",
    "frappe.printing.get_print_format": "print_designer.api.print_format.get_print_format_with_watermark",
    # Override Print Settings API to include watermark fields in print sidebar
    "frappe.printing.page.print.print.get_print_settings_to_show": "print_designer.overrides.print_settings_api.get_print_settings_to_show",
    # Override Quotation make_sales_order to include WHT field mapping
    "erpnext.selling.doctype.quotation.quotation.make_sales_order": "print_designer.overrides.quotation_mapper.make_sales_order_with_wht",
    # Override Payment Entry creation to populate Thai tax fields from Sales Invoice
    "erpnext.accounts.doctype.payment_entry.payment_entry.get_payment_entry": "print_designer.custom.payment_entry_creation_hook.get_payment_entry_with_thai_tax",
}

# Installation
# ------------

before_install = "print_designer.install.before_install"
after_install = [
    "print_designer.install.after_install",
    # REMOVED: after_app_install is legacy and redundant
    "print_designer.utils.override_thailand.override_thailand_monkey_patch",
    # REMOVED: handle_erpnext_override - never implemented, ERPNext overrides handled by override_whitelisted_methods and doc_events
    "print_designer.api.enable_print_designer_ui.ensure_print_designer_ui_setup",  # Enable Print Designer UI visibility
    "print_designer.api.install_typography_ui.setup_typography_on_install",  # Install typography fields
    # REMOVED: thailand_wht_fields.py - Now handled by separate quotation module
    # Consolidated installers own watermark fields; the legacy install.py hooks were removed.
    "print_designer.commands.install_print_settings_fields.install_print_settings_fields",  # Install Print Settings watermark/copy/page-number fields
    "print_designer.commands.install_print_format_fields.install_print_format_fields",  # Install Print Format custom fields (page_orientation)
    "print_designer.custom.print_format_profile.install_profile_fields",  # Install Print Format transaction profile fields (direction/type)
    "print_designer.commands.install_quotation_fields.install_quotation_custom_fields",  # Install Quotation fields programmatically
    "print_designer.commands.install_company_thai_tax_fields.install_company_thai_tax_fields",  # Install Company Thai Tax fields
    "print_designer.commands.install_customer_fields.create_customer_fields",  # Install Customer branch_code field
    "print_designer.commands.install_supplier_fields.create_supplier_fields",  # Install Supplier branch_code field
    "print_designer.commands.install_employee_thai_tax_fields.install_employee_thai_tax_fields",  # Install Employee Thai Tax ID field
    "print_designer.commands.install_account_thai_fields.install_account_thai_fields",  # Install Account Thai translation fields
    "print_designer.commands.install_enhanced_retention_fields.install_enhanced_retention_fields",  # Install Company retention fields (construction_service, default_retention_rate, default_retention_account)
    "print_designer.commands.install_payment_entry_fields.install_payment_entry_custom_fields",  # Install Payment Entry Thai tax preview fields
    "print_designer.commands.install_purchase_invoice_fields.install_purchase_invoice_thai_tax_fields",  # Install Purchase Invoice Thai tax compliance fields
    "print_designer.commands.install_purchase_order_fields.execute",  # Install Purchase Order Thai tax compliance fields
    "print_designer.overrides.tax_charge_type.execute",  # Add 'Thai Tax Compliance' to charge_type options in tax tables
    "print_designer.commands.install_item_service_field.install_item_service_field",  # Install Item Is Service field (required before WHT fields)
    "print_designer.commands.install_thai_wht_income_type.install_thai_wht_income_types",  # Install Thai WHT Income Type master data
    "print_designer.commands.install_tax_withholding_category_fields.create_tax_withholding_category_fields",  # Install contract installment WHT flag on Tax Withholding Category
    "print_designer.commands.install_wht_account_child_fields.execute",  # Install WHT Liability Account field on TWC accounts child table
    "print_designer.commands.install_twx_gross_amount_field.execute",  # Install Gross Amount field on Tax Withholding Entry
    "print_designer.setup.install_tax_withholding_category_data.seed_tax_withholding_categories",  # Seed TWC records from Thai WHT Income Type data
    "print_designer.setup.install_tax_withholding_category_data.apply_tax_deduction_basis_descriptions",  # Update tax_deduction_basis field description for Thai users
    # Task 2: Set autoname to Thai fields (runs AFTER seed so TWCs/records exist)
    "print_designer.commands.set_autoname_thai_wht.set_autoname_thai_wht",  # Set Thai WHT Income Type autoname to income_category_th
    "print_designer.commands.set_autoname_twc.set_autoname_twc",  # Set Tax Withholding Category autoname to category_name
    # DISABLED: old retention installer - using enhanced installer above
    # "print_designer.commands.restructure_retention_fields.restructure_retention_fields",  # Restructure retention fields to eliminate API loops
    # "print_designer.api.global_typography.after_install",
    # "print_designer.custom.company_tab.create_company_stamps_signatures_tab",
    "print_designer.install_utils.thai_defaults.setup_thai_language_defaults",  # Setup Thai as default language for Thai users
    # Thai Billing fields + workspace moved to thai_business_suite
    # Generate Account Thai translation files for external server access
    "print_designer.utils.account_file_api.generate_account_files_for_external_access",
    # Address field label overrides for Thai localization
    # (city → Sub-district, county → District, state → Province)
    "print_designer.commands.install_address_fields.install_address_fields",
    # Missing-only installer for the default templates. Runs LAST so that the
    # custom fields and DocTypes a template design refers to already exist
    # when the dependency check runs. Never overwrites an existing format.
    "print_designer.default_templates_installer.install_missing_default_formats",
]

# Retry the templates that were deferred by a missing dependency after
# another app was installed. Only the templates whose target DocType belongs
# to the newly installed app are retried.
after_app_install = "print_designer.default_templates_installer.after_app_install"
# Boot session enhancements (Frappe v15+ uses extend_bootinfo, older versions use boot_session)
# OLD: boot_session = "print_designer.utils.signature_stamp.boot_session"
# OLD: extend_bootinfo = "print_designer.utils.signature_stamp.boot_session"
# NEW: Consolidated boot session with Print Designer + Thai Billing workspace
boot_session = "print_designer.boot.boot_session"
extend_bootinfo = "print_designer.boot.boot_session"

# Initialize protection against third-party app conflicts
after_migrate = [
    # Address field label overrides (re-applied on every migrate to keep
    # them in sync with the install_address_fields function; idempotent)
    "print_designer.commands.install_address_fields.install_address_fields",
    # Put the ownership of the DocTypes of the tax back after the model
    # synchronisation (Thai Business Suite still ships a copy of the intake
    # of the tax invoice, and the app that is imported last owns the DocType)
    "print_designer.custom.doctype_ownership.put_the_ownership_of_the_tax_back_after_migrate",
    # CRITICAL: Install core Print Designer custom fields first (fixes print_designer_template_app missing error)
    "print_designer.api.print_settings_api.ensure_custom_fields",
    "print_designer.custom.print_format_profile.install_profile_fields",  # Install Print Format transaction profile fields (direction/type)
    "print_designer.utils.print_protection.initialize_print_protection",
    "print_designer.utils.override_thailand.override_thailand_monkey_patch",
    "print_designer.startup.initialize_print_designer",  # Initialize Print Designer components
    # print_designer.hooks.override_erpnext_install,  # OBSOLETE - handled by install_print_settings_fields.py
    "print_designer.commands.install_signature_fields.create_signature_fields",  # Install signature fields using clean system
    "print_designer.api.enable_print_designer_ui.ensure_print_designer_ui_setup",  # Ensure Print Designer UI visibility after migration
    # REMOVED DUPLICATE: "print_designer.api.install_typography_ui.setup_typography_on_install" - already in after_install
    "print_designer.commands.install_quotation_fields.install_quotation_custom_fields",  # Install Quotation fields programmatically
    "print_designer.commands.install_company_thai_tax_fields.install_company_thai_tax_fields",  # Install Company Thai Tax fields during migration
    "print_designer.commands.install_customer_fields.create_customer_fields",  # Ensure Customer branch_code field is installed during migration
    "print_designer.commands.install_supplier_fields.create_supplier_fields",  # Ensure Supplier branch_code field is installed during migration
    "print_designer.commands.install_employee_thai_tax_fields.install_employee_thai_tax_fields",  # Install Employee Thai Tax ID field during migration
    "print_designer.commands.install_account_thai_fields.install_account_thai_fields",  # Ensure Account Thai translation fields are installed during migration
    "print_designer.commands.install_enhanced_retention_fields.install_enhanced_retention_fields",  # Install Company retention fields (construction_service, default_retention_rate, default_retention_account)
    "print_designer.commands.install_sales_order_fields.reinstall_sales_order_custom_fields",  # Ensure Sales Order WHT fields have correct depends_on conditions
    "print_designer.commands.install_sales_invoice_fields.reinstall_sales_invoice_custom_fields",  # Ensure Sales Invoice WHT fields have correct depends_on conditions
    "print_designer.commands.install_milestone_invoice_item_fields.install_milestone_invoice_item_fields",  # Percent column of the milestone Sales Invoice Item
    "print_designer.commands.install_payment_entry_fields.install_payment_entry_custom_fields",  # Ensure Payment Entry Thai tax preview fields are installed during migration
    "print_designer.commands.install_purchase_invoice_fields.install_purchase_invoice_thai_tax_fields",  # Ensure Purchase Invoice Thai tax compliance fields are installed during migration
    "print_designer.commands.install_purchase_order_fields.execute",  # Ensure Purchase Order Thai tax compliance fields are installed during migration
    "print_designer.commands.install_item_service_field.install_item_service_field",  # Ensure Item Is Service field is installed during migration (required before WHT fields)
    "print_designer.commands.install_print_settings_fields.install_print_settings_fields",  # Install page number fields during migration
    "print_designer.commands.install_print_format_fields.install_print_format_fields",  # Install Print Format custom fields (page_orientation) during migration
    "print_designer.overrides.tax_charge_type.execute",  # Add 'Thai Tax Compliance' to charge_type options in tax tables
    "print_designer.overrides.sales_invoice_thai_wht_gl.execute",  # Patch Sales Invoice GL posting for Thai WHT (Thai Tax Compliance → debit)
    "print_designer.commands.install_thai_wht_income_type.install_thai_wht_income_types",  # Install Thai WHT Income Type master data during migration
    "print_designer.commands.install_tax_withholding_category_fields.create_tax_withholding_category_fields",  # Install contract installment WHT flag on Tax Withholding Category
    "print_designer.commands.install_wht_account_child_fields.execute",  # Install WHT Liability Account field on TWC accounts child table
    "print_designer.commands.install_twx_gross_amount_field.execute",  # Install Gross Amount field on Tax Withholding Entry
    "print_designer.setup.install_tax_withholding_category_data.seed_tax_withholding_categories",  # Seed TWC records from Thai WHT Income Type data
    "print_designer.setup.install_tax_withholding_category_data.apply_tax_deduction_basis_descriptions",  # Update tax_deduction_basis field description for Thai users
    "print_designer.commands.populate_twc_reverse_links.populate_twc_reverse_links",  # Populate TWC.pd_custom_thai_wht_income_type reverse links
    # Task 2: Set autoname to Thai fields (runs AFTER seed so TWCs/records exist)
    "print_designer.commands.set_autoname_thai_wht.set_autoname_thai_wht",  # Set Thai WHT Income Type autoname to income_category_th
    "print_designer.commands.set_autoname_twc.set_autoname_twc",  # Set Tax Withholding Category autoname to category_name
    # Generate Account Thai translation files for external server access
    "print_designer.utils.account_file_api.generate_account_files_for_external_access",
    # Apply Account Thai translations after migration to ensure complete coverage
    "print_designer.commands.apply_account_thai_translations.apply_account_thai_translations",
    # Thai Billing fields + workspace moved to thai_business_suite
    # Fix Thailand Address Template to include county (อำเภอ/District) with Thai labels
    "print_designer.commands.fix_thai_address_template.execute",
    "print_designer.overrides.sales_invoice_thai_wht_gl.execute",  # Patch Sales Invoice GL posting for Thai WHT (Thai Tax Compliance → debit)
]

# Uninstallation
# ------------

before_uninstall = [
    "print_designer.uninstall.before_uninstall",
    "print_designer.commands.install_signature_fields.uninstall_signature_fields",  # Remove all signature fields using clean system
    "print_designer.custom.company_tab.remove_company_stamps_signatures_tab",  # Remove Company tab on uninstall
    "print_designer.commands.install_customer_fields.uninstall_customer_fields",  # Remove Customer branch_code field
    "print_designer.commands.install_supplier_fields.uninstall_supplier_fields",  # Remove Supplier branch_code field
    "print_designer.commands.install_employee_thai_tax_fields.remove_employee_thai_tax_fields",  # Remove Employee Thai Tax ID field
    "print_designer.commands.install_account_thai_fields.remove_account_thai_translation_fields",  # Remove Account Thai translation fields
    "print_designer.commands.install_payment_entry_fields.uninstall_payment_entry_custom_fields",  # Remove Payment Entry Thai tax preview fields
    "print_designer.commands.install_purchase_invoice_fields.remove_purchase_invoice_thai_tax_fields",  # Remove Purchase Invoice Thai tax compliance fields
    "print_designer.commands.install_purchase_order_fields.uninstall_purchase_order_fields",  # Remove Purchase Order Thai tax compliance fields
    "print_designer.commands.install_item_service_field.uninstall_item_service_field",  # Remove Item Is Service field
    "print_designer.commands.install_tax_withholding_category_fields.uninstall_tax_withholding_category_fields",  # Remove contract installment WHT flag field
    "print_designer.commands.install_wht_account_child_fields.remove_wht_account_child_fields",  # Remove WHT Liability Account field from TWC accounts child table
    "print_designer.commands.install_twx_gross_amount_field.remove_twx_custom_fields",  # Remove Gross Amount field from Tax Withholding Entry
    "print_designer.setup.install_tax_withholding_category_data.cleanup_tax_deduction_basis_descriptions",  # Remove tax_deduction_basis description Property Setter
    # Address field label overrides removal (mirror of install)
    "print_designer.commands.install_address_fields.remove_address_fields",
    "print_designer.commands.install_company_thai_tax_fields.remove_company_certificate_fields",
    "print_designer.overrides.tax_charge_type.remove",  # Remove 'Thai Tax Compliance' from charge_type options
    "print_designer.commands.install_print_settings_fields.uninstall_print_settings_fields",  # Remove page number fields
]
# after_uninstall = "print_designer.uninstall.after_uninstall"

# ------------
# PDF
# ------------

pdf_header_html = "print_designer.pdf.pdf_header_footer_html"
pdf_body_html = "print_designer.pdf.pdf_body_html"
pdf_footer_html = "print_designer.pdf.pdf_header_footer_html"

get_print_format_template = "print_designer.pdf.get_print_format_template"
# before_print = "print_designer.pdf.before_print"  # Moved to doc_events for better control


pdf_generator = "print_designer.pdf_generator.pdf.get_pdf"

# Selects the PDF generator for the `download_pdf` endpoint.
# Frappe core defaults `download_pdf` to wkhtmltopdf; these hooks let the
# Print Designer Chrome pipeline (header/footer merge, page numbers, watermark)
# take over for the download endpoint.
before_request = ["print_designer.pdf_generator.pdf.before_request"]
after_request = ["print_designer.pdf_generator.pdf.after_request"]

override_doctype_class = {
    "Print Format": "print_designer.print_designer.overrides.print_format.PDPrintFormat",
    "Company": "print_designer.overrides.company.CustomCompany",
}

extend_doctype_class = {
    "Sales Invoice": ["print_designer.overrides.milestone_sales_invoice.MilestoneSalesInvoice"],
}

# Path Relative to the app folder where default templates should be stored
pd_standard_format_folder = "default_templates"

# The Invoice Schedule of a Sales Order links to its milestone invoices. That
# link would block the deletion of a draft milestone invoice, while the
# cancellation of the Sales Order is blocked while draft milestone invoices
# exist - a deadlock. The link is released in on_sales_invoice_delete, so the
# link check does not have to stand in the way.
ignore_links_on_delete = ["Invoice Schedule"]

doc_events = {
    # Applies to every doctype: print the root document number of an amended
    # document (see print_designer.utils.document_number)
    "*": {
        "before_print": "print_designer.utils.document_number.apply_printed_document_number",
    },
    # Watermark
    "Watermark Settings": {
        "validate": "print_designer.api.watermark.validate_watermark_settings",
        "on_update": "print_designer.api.watermark.clear_watermark_cache",
    },
    "Print Format": {
        "on_update": "print_designer.api.watermark.clear_format_watermark_cache",
    },
    # Sales Invoice events - consolidated in doc_events section below
    "Purchase Invoice": {
        "before_print": "print_designer.pdf.before_print",
        "validate": [
            "print_designer.regional.purchase_invoice_wht_override.validate_thai_wht_configuration",
            "print_designer.regional.purchase_invoice_tax_override.override_service_credit_tax_account",
            "print_designer.custom.erpnext_tds_disabler.disable_tds_for_thai_wht",
        ],
        "before_save": "print_designer.regional.purchase_invoice_wht_override.override_purchase_invoice_wht_calculation",
        "on_update": "print_designer.regional.purchase_invoice_wht_override.override_purchase_invoice_wht_calculation",
        "on_submit": [
            "print_designer.custom.erpnext_tds_disabler.block_tds_gl_entries",
            "print_designer.regional.thai_purchase_vat.create_purchase_vat_records",
        ],
        "on_cancel": "print_designer.regional.thai_purchase_vat.handle_purchase_invoice_cancellation",
    },
    # Sales Order and Quotation events - consolidated in doc_events section below
    "Purchase Order": {
        "before_print": "print_designer.pdf.before_print",
        "validate": "print_designer.regional.purchase_order_wht_override.validate_thai_wht_configuration",
        "before_save": "print_designer.regional.purchase_order_wht_override.override_purchase_order_wht_calculation",
        "on_update": "print_designer.regional.purchase_order_wht_override.override_purchase_order_wht_calculation",
    },
    "Delivery Note": {
        "before_print": "print_designer.pdf.before_print",
        "on_submit": "print_designer.custom.delivery_note.on_submit_delivery_note",  # Server-side QR generation
        "before_save": "print_designer.utils.field_sync.sync_delivery_note_fields",
    },
    "Purchase Receipt": {
        "before_print": "print_designer.pdf.before_print",
    },
    "Signature Basic Information": {
        "after_insert": "print_designer.utils.signature_integration.handle_signature_save",
        "on_update": "print_designer.utils.signature_integration.handle_signature_save",
        "after_save": "print_designer.api.signature_sync.auto_sync_on_signature_save",
    },
    # NEW: Digital Signature and Company Stamp events
    "Digital Signature": {
        "after_insert": "print_designer.utils.signature_integration.handle_signature_save",
        "on_update": "print_designer.utils.signature_integration.handle_signature_save",
    },
    "Company Stamp": {
        "after_insert": "print_designer.utils.signature_integration.handle_signature_save",
        "on_update": "print_designer.utils.signature_integration.handle_signature_save",
    },
    # Thai Withholding Tax events - Updated for GL entry modification approach
    "Payment Entry": {
        "before_print": "print_designer.pdf.before_print",
        "before_validate": "print_designer.custom.payment_tax_withholding.patch_payment_tax_withholding",
        "before_save": "print_designer.custom.payment_entry_tax_events.patch_twc_tax_accounts",
        "validate": [
            "print_designer.custom.payment_entry_retention.payment_entry_validate_thai_compliance",
            "print_designer.custom.payment_entry_retention.payment_entry_calculate_retention_amounts",
            "print_designer.custom.payment_entry_retention.payment_entry_validate_retention",
            "print_designer.custom.payment_entry_server_events.validate",
            "print_designer.regional.thai_purchase_vat.update_vat_from_payment_entry",
        ],
        "after_insert": "print_designer.custom.payment_entry_server_events.after_insert",
        "on_submit": [
            "print_designer.custom.payment_entry_retention.payment_entry_on_submit_thai_compliance",
            "print_designer.custom.payment_entry_server_events.on_submit",
            # Thai Billing hook moved to thai_business_suite
        ],
        "on_cancel": [
            "print_designer.custom.payment_entry_retention.payment_entry_on_cancel_reverse_retention_entries",
            "print_designer.custom.payment_entry_server_events.on_cancel",
            # Thai Billing hook moved to thai_business_suite
        ],
        "on_update_after_submit": "print_designer.custom.payment_entry_server_events.on_update_after_submit",
    },
    # Company DocType - Retention sync DISABLED (redundant)
    # Retention settings are read directly from Company fields (construction_service,
    # default_retention_rate, default_retention_account) in SO/SI calculations.
    # on_trash is handled by CustomCompany class override (deletes linked Company Retention Settings)
    # "Company": {
    #     "on_update": "print_designer.overrides.company.sync_company_retention_settings",
    # },
    # Thai WHT Preview System - Sales Documents (Consolidated Calculations)
    "Quotation": {
        "before_print": "print_designer.pdf.before_print",
        "validate": [
            "print_designer.custom.quotation_calculations.quotation_calculate_thailand_amounts",
            "print_designer.custom.quotation_calculations.calculate_wht_preview_for_quotation",
        ],
    },
    "Sales Order": {
        "before_print": "print_designer.pdf.before_print",
        "validate": [
            "print_designer.custom.sales_order_calculations.sales_order_calculate_thailand_amounts",
            "print_designer.custom.invoice_schedule.sales_order_invoice_schedule",
        ],
        "before_submit": "print_designer.custom.invoice_schedule.on_sales_order_before_submit",
        "on_submit": "print_designer.custom.invoice_schedule.on_sales_order_submit",
        "on_cancel": "print_designer.custom.invoice_schedule.on_sales_order_cancel",
    },
    # Sales Invoice - Using consolidated calculation functions
    "Sales Invoice": {
        "before_print": "print_designer.pdf.before_print",
        "before_mapping": "print_designer.custom.invoice_schedule.on_sales_invoice_before_mapping",
        "before_validate": "print_designer.custom.sales_invoice_calculations.before_validate_sales_invoice",
        "validate": [
            "print_designer.custom.sales_invoice_calculations.sales_invoice_calculate_thailand_amounts",
        ],
        "on_submit": [
            "print_designer.custom.output_vat_undue_tracking.create_output_vat_undue_record",
            "print_designer.custom.invoice_schedule.on_sales_invoice_submit",
        ],
        "on_cancel": [
            "print_designer.custom.output_vat_undue_tracking.cancel_output_vat_undue_record",
            "print_designer.custom.invoice_schedule.on_sales_invoice_cancel",
        ],
        "after_delete": "print_designer.custom.invoice_schedule.on_sales_invoice_delete",
    },
    # Customer WHT Configuration Changes - Consolidated handlers
    "Customer": {
        "validate": "print_designer.custom.customer_wht_config_handler.handle_customer_wht_config_changes",
        "on_update": "print_designer.custom.customer_wht_config_handler.handle_customer_wht_config_changes",
    },
    # Salary Slip - Employee Tax Ledger Integration
    "Salary Slip": {
        "on_submit": "print_designer.print_designer.doctype.employee_tax_ledger.employee_tax_ledger.update_from_salary_slip",
    },
}


# OBSOLETE - Print Settings fields handled by commands/install_print_settings_fields.py
# def override_erpnext_install():
#     """Override ERPNext's create_print_setting_custom_fields function"""
#     ... moved to install_print_settings_fields.py


# scheduler_events = {
#     "hourly": [
#         # will run hourly
#         "app.scheduled_tasks.update_database_usage"
#     ],
# }

# Scheduled tasks for watermark cache management
scheduler_events = {
    "daily": [
        "print_designer.api.watermark.cleanup_watermark_cache",
    ]
}


# Permission query conditions
permission_query_conditions = {
    "Watermark Template": "print_designer.api.watermark.get_permission_query_conditions"
}

# Regional overrides for Thai compliance
regional_overrides = {
    "Thailand": {
        "erpnext.accounts.doctype.payment_entry.payment_entry.add_regional_gl_entries": "print_designer.regional.payment_entry.add_regional_gl_entries",
        "erpnext.accounts.doctype.sales_invoice.sales_invoice.make_regional_gl_entries": "print_designer.regional.sales_invoice.make_regional_gl_entries",
    }
}


# Test bootstrap: make the ERPNext test records work on a site that already
# runs a local company (duplicate price lists, fiscal years, Thai mandatory
# fields). The shim is a no-op when thai_business_suite is not installed.
before_tests = [
    "print_designer.testing_bootstrap.prepare_test_bootstrap",
]

# Standard portal menu items
standard_portal_menu_items = [
    {
        "title": "Print Formats",
        "route": "/print-formats",
        "reference_doctype": "Print Format",
        "role": "Print Manager",
    }
]

# Website route rules for custom URLs
# Using /print-designer-print to avoid conflict with Frappe core /printview
website_route_rules = [
    {"from_route": "/app/billing", "to_route": "/app/thai-billing"},
    {"from_route": "/print-designer-print", "to_route": "/print-designer-print"},
]

# Workspace extension is handled by the existing extend_bootinfo hook
