"""Column builder shared by the Thai VAT registers."""

from frappe import _


def make_columns(definitions):
    """Build the Frappe column list of a script report.

    ``definitions`` is a sequence of
    ``(fieldname, label, fieldtype, options, width)`` tuples.
    """
    return [
        {
            "fieldname": field,
            "label": _(label),
            "fieldtype": fieldtype,
            "options": options,
            "width": width,
        }
        for field, label, fieldtype, options, width in definitions
    ]
