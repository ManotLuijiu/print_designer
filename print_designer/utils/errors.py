from typing import NoReturn

import frappe


def throw_always(message: str) -> NoReturn:
    """Raise a Frappe validation error and tell the type checkers it never returns.

    ``frappe.throw`` is annotated as returning ``None``, so it does not narrow
    the types for the static analysis. A function that ends with a throw would
    therefore look like a function that may fall through without a value.
    """
    frappe.throw(message)
    raise RuntimeError(message)  # pragma: no cover - frappe.throw always raises
