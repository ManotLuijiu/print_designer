import frappe

from print_designer.commands.install_milestone_invoice_item_fields import (
	uninstall_milestone_invoice_item_fields,
)
from print_designer.custom_fields import CUSTOM_FIELDS
from print_designer.install import set_pdf_generator_option


def delete_custom_fields(custom_fields):
	"""
	:param custom_fields: a dict like `{'Sales Invoice': [{fieldname: 'test', ...}]}`
	"""

	for doctypes, fields in custom_fields.items():
		if isinstance(fields, dict):
			# only one field
			fields = [fields]

		if isinstance(doctypes, str):
			# only one doctype
			doctypes = (doctypes,)

		for doctype in doctypes:
			frappe.db.delete(
				"Custom Field",
				{
					"fieldname": ("in", [field["fieldname"] for field in fields]),
					"dt": doctype,
				},
			)

			frappe.clear_cache(doctype=doctype)


def delete_all_print_designer_custom_fields():
	"""
	Comprehensive removal of ALL custom fields created by print_designer app
	This function discovers and removes all print_designer fields, not just those in CUSTOM_FIELDS
	"""
	print("🗑️ Starting comprehensive print_designer custom fields removal...")
	
	try:
		# Get all custom fields that were likely created by print_designer
		all_custom_fields = frappe.get_all(
			"Custom Field",
			fields=["name", "dt", "fieldname", "label", "owner"],
			order_by="dt, idx"
		)
		
		# Known print_designer SPECIFIC field patterns (exclude generic terms)
		print_designer_specific_patterns = [
			# Direct print_designer field names (very specific)
			"print_designer",
			# Print Designer specific field types (exact matches)
			"print_designer_print_format", "print_designer_body", "print_designer_header",
			"print_designer_footer", "print_designer_settings", "print_designer_preview",
			"print_designer_after_table", "print_designer_template_app", 
			# Watermark fields (print_designer specific)
			"watermark_settings", "watermark_font", "watermark_position", "watermark_per_page",
			# Copy/multiple copy system (print_designer feature)
			"enable_multiple_copies", "default_copy_count", "copy_labels", "show_copy_controls",
			"default_original_label", "default_copy_label",
			# Signature fields created by print_designer signature system
			"pd_custom_prepared_by_signature", "pd_custom_approved_by_signature",
			# Delivery approval QR system (print_designer feature)
			"custom_delivery_approval_section", "customer_approval_status", "customer_signature",
			"customer_approved_by", "customer_approved_on", "approval_qr_code", "custom_approval_url",
			"custom_goods_received_status", "custom_approval_qr_code", "custom_customer_approval_date",
			"custom_approved_by", "custom_customer_signature", "custom_rejection_reason",
			# Typography system (print_designer feature)
			"typography_section", "primary_font_family", "font_preferences_column", 
			"enable_thai_font_support", "custom_font_stack", "custom_typography_css",
		]
		
		# Payment Entry fields SPECIFICALLY created by print_designer install_payment_entry_retention_fields.py
		print_designer_payment_entry_fields = [
			# Payment Entry retention system fields (both pd_custom_ and legacy)
			"pd_custom_retention_summary_section", "retention_summary_section",
			"pd_custom_has_retention", "has_retention",
			"pd_custom_retention_column_break", "retention_column_break",
			"pd_custom_total_retention_amount", "total_retention_amount",
			"pd_custom_net_payment_after_retention", "net_payment_after_retention",
			"pd_custom_retention_account", "retention_account",
			"pd_custom_retention_details_section", "retention_details_section",
			"pd_custom_retention_details_column_break", "retention_details_column_break",
			"pd_custom_retention_note", "retention_note",
			"pd_custom_thai_tax_section", "thai_tax_section",
			"pd_custom_has_thai_taxes", "has_thai_taxes",
			"pd_custom_total_wht_amount", "total_wht_amount",
			"pd_custom_total_vat_undue_amount", "total_vat_undue_amount",
			"pd_custom_thai_tax_accounts_section", "thai_tax_accounts_section",
			"pd_custom_wht_account", "wht_account",
			"pd_custom_output_vat_undue_account", "output_vat_undue_account",
			"pd_custom_thai_tax_column_break", "thai_tax_column_break",
			"pd_custom_output_vat_account", "output_vat_account",
			"retention_liability_account",  # Legacy field name
			# Payment Entry Reference fields
			"pd_custom_retention_amount", "retention_amount",
			"pd_custom_retention_percentage", "retention_percentage",
			"pd_custom_wht_amount", "wht_amount",
			"pd_custom_wht_percentage", "wht_percentage",
			"pd_custom_vat_undue_amount", "vat_undue_amount",
			"pd_custom_net_payable_amount", "net_payable_amount",
			# Payment Entry Thai WHT Preview Section fields (install_payment_entry_fields.py)
			"pd_custom_wht_preview_section", "pd_custom_wht_amounts_cb", "pd_custom_wht_preview_cb",
			"pd_custom_vat_treatment", "pd_custom_subject_to_wht", "pd_custom_wht_income_type", "pd_custom_wht_description",
			"pd_custom_wht_certificate_required", "pd_custom_net_total_after_wht", "pd_custom_net_total_after_wht_words", "pd_custom_wht_note",
			"pd_custom_subject_to_retention", "pd_custom_net_after_wht_retention",
			"pd_custom_net_after_wht_retention_words", "pd_custom_retention_note",
			"pd_custom_retention_pct", "pd_custom_retention_amount",  # Recently added fields
			"pd_custom_withholding_tax_pct", "pd_custom_withholding_tax_amount",  # Recently added fields
			# WHT Certificate link fields (install_wht_certificate_link_field.py)
			"pd_custom_wht_certificate", "pd_custom_needs_wht_certificate",
			# Thai Compliance Tab fields (Payment Entry Pay scenario)
			"pd_custom_thai_compliance_tab", "pd_custom_tax_base_amount",
			"pd_custom_wht_certificate_no", "pd_custom_wht_certificate_date",
			"pd_custom_withholding_tax_rate", "pd_custom_withholding_tax_amount",
			"pd_custom_net_payment_amount", "pd_custom_total_payment_amount",
			"pd_custom_apply_withholding_tax", "pd_custom_income_type",
		]
		
		# Sales Invoice fields SPECIFICALLY created by print_designer install_sales_invoice_fields.py
		print_designer_sales_invoice_fields = [
			# Watermark field
			"pd_custom_watermark_text",
			# Thai WHT Preview Section (print_designer specific)
			"pd_custom_wht_preview_section", "pd_custom_wht_amounts_cb", "pd_custom_wht_preview_cb",
			"pd_custom_vat_treatment", "pd_custom_subject_to_wht", "pd_custom_wht_income_type", "pd_custom_wht_description",
			"pd_custom_net_total_after_wht", "pd_custom_net_total_after_wht_words", "pd_custom_wht_certificate_required", "pd_custom_wht_note",
			# Retention fields (print_designer construction feature)
			"pd_custom_subject_to_retention", "pd_custom_net_after_wht_retention",
			"pd_custom_net_after_wht_retention_words", "pd_custom_retention_note",
			"pd_custom_retention_pct", "pd_custom_retention_amount",
			# Construction service (print_designer feature)
			"construction_service",
			# WHT calculation fields (print_designer calculations)
			"pd_custom_withholding_tax_pct", "pd_custom_withholding_tax_amount", "pd_custom_payment_amount",
			# Signature fields
			"pd_custom_prepared_by_signature", "pd_custom_approved_by_signature",
		]
		# Sales Invoice Item fields SPECIFICALLY created by print_designer
		# install_milestone_invoice_item_fields.py
		print_designer_sales_invoice_item_fields = [
			# Percent column of the milestone Sales Invoice Item
			"pd_custom_invoice_portion",
			"pd_custom_milestone_contract_rate_billing",
		]
		# Purchase Order fields SPECIFICALLY created by print_designer install_purchase_order_fields.py
		print_designer_purchase_order_fields = [
			# Thai WHT Preview Section (print_designer specific)
			"pd_custom_wht_preview_section", "pd_custom_wht_amounts_cb", "pd_custom_wht_preview_cb",
			"pd_custom_vat_treatment", "pd_custom_subject_to_wht", "pd_custom_wht_income_type", "pd_custom_wht_description",
			"pd_custom_net_total_after_wht", "pd_custom_net_total_after_wht_words", "pd_custom_wht_note",
			# Retention fields (print_designer construction feature)
			"pd_custom_subject_to_retention", "pd_custom_net_after_wht_retention",
			"pd_custom_net_after_wht_retention_words", "pd_custom_retention_note",
			"pd_custom_retention_pct", "pd_custom_retention_amount",
			# WHT calculation fields (print_designer calculations)
			"pd_custom_withholding_tax_pct", "pd_custom_withholding_tax_amount", "pd_custom_payment_amount",
		]

		# Purchase Invoice fields SPECIFICALLY created by print_designer install_purchase_invoice_fields.py
		print_designer_purchase_invoice_fields = [
			# Thai Tax Compliance Tab fields
			"pd_custom_tax_compliance_section",
			"pd_custom_tax_invoice_number", "pd_custom_tax_invoice_date",
			"pd_custom_income_type", "pd_custom_tax_base_amount",
			"pd_custom_column_break_thai_tax",
			"pd_custom_apply_withholding_tax", "pd_custom_wht_certificate_no",
			"pd_custom_wht_certificate_date", "pd_custom_withholding_tax_rate",
			"pd_custom_withholding_tax_amount", "pd_custom_net_payment_amount",
			# Thai WHT Preview Section (shared fields)
			"pd_custom_wht_preview_section", "pd_custom_wht_amounts_cb", "pd_custom_wht_preview_cb",
			"pd_custom_vat_treatment", "pd_custom_subject_to_wht", "pd_custom_wht_income_type", "pd_custom_wht_description",
			"pd_custom_net_total_after_wht", "pd_custom_net_total_after_wht_words", "pd_custom_wht_note",
			# Retention fields (print_designer construction feature)
			"pd_custom_subject_to_retention", "pd_custom_net_after_wht_retention",
			"pd_custom_net_after_wht_retention_words", "pd_custom_retention_note",
			"pd_custom_retention_pct", "pd_custom_retention_amount",
			# WHT calculation fields (print_designer calculations)
			"pd_custom_withholding_tax_pct", "pd_custom_withholding_tax_amount", "pd_custom_payment_amount",
		]

		# Company Thai Tax fields SPECIFICALLY created by print_designer install_company_thai_tax_fields.py
		print_designer_company_tax_fields = [
			# Thai Compliance Tab and Sections
			"accounts_thai_tab", "thai_accounting_section", "thai_accounting_column_left",
			# Thai Accounting Translation fields
			"enable_thai_accounting_translation", "auto_populate_thai_accounts",
			# Company Thai tax system fields
			"thailand_service_business", "default_wht_rate", "default_wht_account",
			# Construction service retention fields
			"construction_service", "default_retention_rate", "default_retention_account",
			# Right column
			"thai_accounting_column_right",
			# VAT account fields
			"default_output_vat_undue_account", "default_output_vat_account",
			"default_input_vat_undue_account", "default_input_vat_account", "default_wht_debt_account",
			# Branch code field
			"default_company_branch_code",
			# Export fields (from thai_business_suite)
			"tbs_custom_require_export_documentation", "tbs_custom_default_export_account",
			# Legacy export section structural fields (from old thai_business_suite implementation)
			"tbs_custom_export_settings_section", "tbs_custom_column_break_company_export_left",
			"tbs_custom_column_break_company_export_right",
		]
		
		# Item service field SPECIFICALLY created by print_designer install_item_service_field.py
		print_designer_item_fields = [
			# Item service field (both old and new naming)
			"is_service_item", "pd_custom_is_service_item",
		]
		
		# Fields in hooks.py (fixtures) - these are definitely print_designer fields
		fixtures_fields = get_fixtures_field_names()
		
		# Collect fields to remove by pattern matching and fixtures
		fields_to_remove = []
		doctypes_affected = set()
		
		# Combine all print_designer specific field lists
		all_print_designer_fields = (
			print_designer_specific_patterns
			+ print_designer_payment_entry_fields
			+ print_designer_sales_invoice_fields
			+ print_designer_sales_invoice_item_fields
			+ print_designer_purchase_order_fields
			+ print_designer_purchase_invoice_fields
			+ print_designer_company_tax_fields
			+ print_designer_item_fields
		)
		for field in all_custom_fields:
			should_remove = False
			
			# Check if field is in fixtures (definitive print_designer fields)
			field_key = f"{field.dt}-{field.fieldname}"
			if field_key in fixtures_fields:
				should_remove = True
				print(f"📌 Fixtures field: {field.dt}.{field.fieldname}")
			
			# Check EXACT match for print_designer specific fields (no partial matching to avoid conflicts)
			elif field.fieldname in all_print_designer_fields:
				should_remove = True  
				print(f"🔍 Exact match: {field.dt}.{field.fieldname}")
			
			# Only check label for very specific print_designer terms (avoid generic terms)
			elif field.label and any(term in field.label.lower() for term in ["print designer", "watermark settings", "copy settings"]):
				should_remove = True
				print(f"🏷️ Label matched: {field.dt}.{field.fieldname} ({field.label})")
			
			if should_remove:
				fields_to_remove.append(field)
				doctypes_affected.add(field.dt)
		print("\n📊 Summary:")
		print(f"   Total custom fields found: {len(all_custom_fields)}")
		print(f"   Print Designer fields to remove: {len(fields_to_remove)}")
		print(f"   DocTypes affected: {len(doctypes_affected)}")
		
		if not fields_to_remove:
			print("✅ No print_designer custom fields found to remove")
			return
		
		# Group by DocType for organized removal
		fields_by_doctype = {}
		for field in fields_to_remove:
			if field.dt not in fields_by_doctype:
				fields_by_doctype[field.dt] = []
			fields_by_doctype[field.dt].append(field)
		
		# Remove fields DocType by DocType
		total_removed = 0
		for doctype, fields in fields_by_doctype.items():
			try:
				field_names = [f.name for f in fields]
				frappe.db.delete("Custom Field", {"name": ("in", field_names)})
				
				print(f"✅ Removed {len(fields)} fields from {doctype}")
				for field in fields:
					print(f"   - {field.fieldname} ({field.label or 'No label'})")
				
				total_removed += len(fields)
				
				# Clear cache for this DocType
				frappe.clear_cache(doctype=doctype)
				
			except Exception as e:
				print(f"❌ Error removing fields from {doctype}: {str(e)}")
		
		# Commit the changes
		frappe.db.commit()
		print(f"\n🎯 Successfully removed {total_removed} print_designer custom fields")
		print("✅ Print Designer custom fields cleanup completed")
		
	except Exception as e:
		frappe.db.rollback()
		print(f"❌ Error during comprehensive cleanup: {str(e)}")
		raise


def get_fixtures_field_names():
	"""Get all field names from hooks.py fixtures configuration"""
	try:
		from print_designer.hooks import fixtures

		if not fixtures:
			return set()
		# The fixtures list holds one entry per doctype.
		custom_field_filter = None
		for fixture in fixtures:
			if isinstance(fixture, dict) and fixture.get("doctype") == "Custom Field":
				custom_field_filter = fixture
				break

		if not custom_field_filter:
			return set()

		# Extract field names from the filter
		field_names = set()
		filters = custom_field_filter.get("filters")
		if isinstance(filters, list):
			for filter_item in filters:
				if isinstance(filter_item, str) and "-" in filter_item:
					# Format: "DocType-fieldname"
					field_names.add(filter_item)

		print(f"Found {len(field_names)} fields in fixtures configuration")
		return field_names
		
	except Exception as e:
		print(f"Could not load fixtures: {str(e)}")
		return set()


def remove_pdf_generator_option():
	set_pdf_generator_option("remove")


def remove_print_designer_doctypes():
	"""Remove custom DocTypes created by print_designer"""
	print("🗑️ Removing print_designer custom DocTypes...")
	
	try:
		# Known print_designer DocTypes
		print_designer_doctypes = [
			"Print Designer Signature", "Print Designer Company Stamp", 
			"Print Designer User Signature", "Company Retention Settings"
		]
		removed_count = 0
		for doctype_name in print_designer_doctypes:
			if frappe.db.exists("DocType", doctype_name):
				try:
					# Delete all documents of this type first
					frappe.db.delete(doctype_name)
					
					# Then delete the DocType itself
					frappe.delete_doc("DocType", doctype_name, force=True)
					print(f"✅ Removed DocType: {doctype_name}")
					removed_count += 1
				except Exception as e:
					print(f"❌ Error removing DocType {doctype_name}: {str(e)}")
		
		if removed_count > 0:
			frappe.db.commit()
			print(f"🎯 Successfully removed {removed_count} print_designer DocTypes")
		else:
			print("✅ No print_designer DocTypes found to remove")
			
	except Exception as e:
		print(f"❌ Error removing DocTypes: {str(e)}")


def remove_print_designer_print_formats():
	"""Remove print formats created by print_designer"""
	print("🗑️ Removing print_designer Print Formats...")
	
	try:
		# Find print formats that use print_designer
		print_formats = frappe.get_all(
			"Print Format",
			filters={"print_designer": 1},
			fields=["name", "doc_type"]
		)
		
		if not print_formats:
			print("✅ No print_designer Print Formats found to remove")
			return
		
		removed_count = 0
		for pf in print_formats:
			try:
				frappe.delete_doc("Print Format", pf.name, force=True)
				print(f"✅ Removed Print Format: {pf.name} ({pf.doc_type})")
				removed_count += 1
			except Exception as e:
				print(f"❌ Error removing Print Format {pf.name}: {str(e)}")
		
		if removed_count > 0:
			frappe.db.commit()
			print(f"🎯 Successfully removed {removed_count} print_designer Print Formats")
			
	except Exception as e:
		print(f"❌ Error removing Print Formats: {str(e)}")


def before_uninstall():
	"""Comprehensive print_designer app cleanup"""
	print("🚀 Starting print_designer app uninstallation...")

	try:
		# 0. Remove the percent column of the milestone Sales Invoice Item.
		# It goes first so the bulk cleanup below cannot pick it up again.
		# Frappe removes the Custom Field metadata, the property setters and
		# the layout entries, the physical column stays like every other
		# custom field column of the app.
		uninstall_milestone_invoice_item_fields()

		# 1. Remove print formats FIRST (before custom fields are deleted)
		# This must happen first because it queries the print_designer field
		print("\n🖨️ Removing Print Formats...")
		remove_print_designer_print_formats()

		# 2. Remove all custom fields (comprehensive approach)
		delete_all_print_designer_custom_fields()

		# 3. Also remove fields defined in CUSTOM_FIELDS (fallback)
		print("\n🔄 Running fallback cleanup for CUSTOM_FIELDS...")
		delete_custom_fields(CUSTOM_FIELDS)

		# 4. Remove custom DocTypes
		print("\n🗑️ Removing custom DocTypes...")
		remove_print_designer_doctypes()

		# 5. Remove PDF generator option
		print("\n⚙️ Removing PDF generator settings...")
		remove_pdf_generator_option()

		# 6. Final cleanup
		print("\n🧹 Final cleanup...")
		frappe.clear_cache()

		print("\n✅ Print Designer app uninstallation completed successfully!")
		print("🔄 Please restart your Frappe services to complete the cleanup")

	except Exception as e:
		print(f"❌ Error during uninstallation: {str(e)}")
		frappe.db.rollback()
		raise
