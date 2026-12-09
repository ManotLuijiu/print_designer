"""The app carries one regional override tree, not two.

The app had a second copy of the regional overrides under the module folder
``print_designer/print_designer/regional/``.  Nothing imported it: the hooks
and every caller address the tree at the root of the package,
``print_designer.regional``.  The second copy was dead, but a copy of a
posting override is a trap: a fix that lands in the live tree leaves the dead
tree behind, and a reader cannot tell which tree decides a posting.

The test pins the state: the dead tree is gone, the live tree is there, and
no file of the app addresses the dead dotted path any more.
"""

import os
import re
import unittest

APP_PATH = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIVE_TREE = os.path.join(APP_PATH, "print_designer", "regional")
DEAD_TREE = os.path.join(APP_PATH, "print_designer", "print_designer", "regional")
# The dotted path is built from its parts, so that this file does not carry
# the address of the dead tree itself: the scan below reads every file of the
# app, this one included.
DEAD_DOTTED_PATH = ".".join(("print_designer", "print_designer", "regional"))

# The files of the app that can carry an import.
SCANNED_SUFFIXES = (".py", ".js", ".json", ".html", ".md")


def the_files_of_the_app():
    for the_root, the_directories, the_names in os.walk(APP_PATH):
        the_directories[:] = [
            the_name
            for the_name in the_directories
            if the_name not in ("__pycache__", "node_modules", ".git")
        ]
        for the_name in the_names:
            if the_name.endswith(SCANNED_SUFFIXES):
                yield os.path.join(the_root, the_name)


class TestNoDuplicateRegionalTree(unittest.TestCase):
    def test_the_dead_tree_is_gone(self):
        self.assertFalse(
            os.path.exists(DEAD_TREE),
            "The dead duplicate regional tree still exists: %s" % DEAD_TREE,
        )

    def test_the_live_tree_is_there(self):
        self.assertTrue(
            os.path.isdir(LIVE_TREE),
            "The live regional tree is missing: %s" % LIVE_TREE,
        )
        for the_name in (
            "payment_entry.py",
            "purchase_invoice_tax_override.py",
            "purchase_invoice_wht_override.py",
            "purchase_order_wht_override.py",
            "sales_invoice.py",
            "thai_purchase_vat.py",
        ):
            self.assertTrue(
                os.path.isfile(os.path.join(LIVE_TREE, the_name)),
                "The live regional tree lost %s" % the_name,
            )

    def test_nothing_addresses_the_dead_dotted_path(self):
        the_offenders = []
        for the_file in the_files_of_the_app():
            try:
                with open(the_file, "r", encoding="utf-8") as the_handle:
                    the_body = the_handle.read()
            except (OSError, UnicodeDecodeError):
                continue

            if DEAD_DOTTED_PATH in the_body:
                the_offenders.append(os.path.relpath(the_file, APP_PATH))

        self.assertEqual(
            the_offenders,
            [],
            "These files address the dead dotted path %s: %s" % (DEAD_DOTTED_PATH, the_offenders),
        )

    def test_the_hooks_address_the_live_tree(self):
        with open(os.path.join(APP_PATH, "print_designer", "hooks.py"), "r") as the_handle:
            the_hooks = the_handle.read()

        the_addresses = re.findall(r"print_designer\.regional\.[a-z_]+", the_hooks)
        self.assertTrue(
            the_addresses,
            "The hooks do not address the live regional tree any more.",
        )
        self.assertNotIn(DEAD_DOTTED_PATH, the_hooks)
