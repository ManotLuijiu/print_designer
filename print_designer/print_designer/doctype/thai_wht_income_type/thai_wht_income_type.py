# Copyright (c) 2026, Frappe Technologies Pvt Ltd. and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from print_designer.custom.document_fields import field_value


class ThaiWHTIncomeType(Document):
    def autoname(self):
        # Doc name format: {income_category} {recipient_type} {tax_rate} {form_type}
        # Example: "Advertising Income Corporation 2 PND53"
        # All English, space-separated, no special characters
        tax_rate = str(field_value(self, "tax_rate")) if field_value(self, "tax_rate") else "0"
        self.name = f"{field_value(self, 'income_category')} {field_value(self, 'recipient_type')} {tax_rate} {field_value(self, 'form_type')}"
