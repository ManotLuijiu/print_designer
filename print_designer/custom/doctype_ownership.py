# Copyright (c) 2026, MooCoding and contributors
# For license information, please see license.txt

"""The ownership of the DocTypes that more than one app carries.

Several DocTypes of the tax of Thailand live in more than one app: the
canonical DocTypes of Print Designer, the copies of the Thai Business Suite
and the copies of a fork of a client.  The model synchronisation imports the
metadata of every app, and the owner of a DocType is the app whose metadata
was imported last.

A migration that puts the ownership back must therefore know who owns the
DocType:

- the owner that carries the DocType only, the modules of the Thai Business
  Suite, may be taken back to Print Designer,
- the owner of a fork of a client is never taken.  A fork carries the records
  of the withholding tax of that client; a DocType that is taken from such an
  owner changes the metadata of those records with it.

The module reads the metadata of a DocType and nothing else.  It creates no
record, it changes no record, and it posts no entry to the ledger.
"""

import os

import frappe
from frappe.modules.import_file import import_file_by_path

APP_PATH = frappe.get_app_path("print_designer")
DOCTYPE_PATH = os.path.join(APP_PATH, "print_designer", "doctype")

#: The owner of the canonical DocTypes of Print Designer.
OWNER = "Print Designer"

#: The owners whose DocType may be taken back to Print Designer.  They are the
#: modules of the Thai Business Suite that carried the DocTypes of the tax of
#: Thailand before the relocation.
RELOCATABLE_OWNERS = ("Thai Tax", "Thai Business Suite")

#: The DocTypes of the tax of Thailand, of the VAT and of the withholding tax
#: that Print Designer owns.  Thai Business Suite still carries a copy of the
#: intake of the tax invoice, so a migration of that app can hand the DocType
#: back to it.
THE_DOCTYPES_OF_THE_TAX = (
    # the tax of Thailand
    "Thai Tax Settings",
    "Thai WHT Rate Setting",
    "Thai Tax Invoice Intake",
    # the withholding tax of Thailand
    "Withholding Tax Certificate",
    "Withholding Tax Item",
    "Receive WHT Register",
    # the VAT of Thailand
    "VAT Offset Entry",
    "Thai Sales VAT",
    "VAT Type",
    "Thai VAT Recognition",
    "Thai VAT Recognition Item",
)


def the_owner_of(doctype: str) -> str | None:
    """The module that owns the DocType.

    Args:
            doctype: the name of the DocType.

    Returns:
            The name of the module that owns the DocType, or None when the
            DocType has no metadata yet.
    """
    the_owner = frappe.db.get_value("DocType", doctype, "module")
    return the_owner if isinstance(the_owner, str) else None


def the_path_of(doctype: str) -> str:
    """The path of the file of the DocType of Print Designer.

    Args:
            doctype: the name of the DocType.

    Returns:
            The path of the file of the DocType inside the app.
    """
    folder = frappe.scrub(doctype)
    return os.path.join(DOCTYPE_PATH, folder, f"{folder}.json")


def take_the_ownership_back(doctype: str) -> str:
    """Put the ownership of the DocType back to Print Designer when it is safe.

    The ownership of a DocType of a fork of a client is kept, with the
    records of that client.

    Args:
            doctype: the name of the DocType.

    Returns:
            The message of the step, for the log of the migration.
    """
    before = the_owner_of(doctype)

    if before == OWNER:
        return f"  {doctype}: owner {before}"

    if before and before not in RELOCATABLE_OWNERS:
        return f"  {doctype}: owner {before} is kept, the records of that app are never taken"

    path = the_path_of(doctype)
    if not os.path.exists(path):
        return f"  {doctype}: the file of Print Designer is missing, the owner stays {before}"

    import_file_by_path(path, force=True, ignore_version=True)
    after = the_owner_of(doctype)

    return f"  {doctype}: owner {before} -> {after}"


def put_the_ownership_of_the_tax_back() -> list[str]:
    """Put the ownership of the DocTypes of the tax back to Print Designer.

    The model synchronisation imports the metadata of every app, and the app
    that is imported last owns the DocType.  Thai Business Suite still
    carries a copy of the intake of the tax invoice, so a migration can hand
    that DocType back to it.  A patch runs once, so the repair has to run on
    every migration.

    A DocType that the site does not carry is skipped: the repair must never
    create a DocType that the site does not have.

    Returns:
            The messages of the step, for the log of the migration.
    """
    messages = []

    for doctype in THE_DOCTYPES_OF_THE_TAX:
        if not frappe.db.exists("DocType", doctype):
            continue
        messages.append(take_the_ownership_back(doctype))

    return messages


def put_the_ownership_of_the_tax_back_after_migrate() -> None:
    """The step of the migration that keeps the ownership of the tax.

    The step runs after the model synchronisation of every migration.  A
    failure of the repair must not stop the migration, so the error is
    written to the log of the errors and the migration carries on.

    Returns:
            Nothing.
    """
    try:
        for message in put_the_ownership_of_the_tax_back():
            print(message)
    except Exception:
        frappe.log_error(
            "The ownership of the DocTypes of the tax could not be put back",
            frappe.get_traceback(),
        )
