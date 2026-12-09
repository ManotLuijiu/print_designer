"""The print view of the site works wherever the process works.

The print view of the app (``print_designer/www/printview.html``) asked the
core for the style of the print bundle with ``include_style``.  The core
resolves the name of a bundled asset with a lookup in the assets of the site
(``frappe.utils.jinja_globals.bundled_asset``), and that lookup reads
``assets/assets.json`` with a path that is relative to the working directory
of the process (``frappe.utils.get_assets_json``).  The assets of the site live
in ``sites/assets/assets.json``, so they are found only when the process works
in the directory of the sites.  A console, a test runner or a job that was
started somewhere else stops every print of the site with it.

The app owns the repair: the print view resolves the name of the bundle itself,
from the assets of the site, and hands the URL to the template.

The test pins the state: the cause is real, the repair does not read the
working directory, and the template does not call the core helper any more.
"""

import os
import tempfile
import unittest
from contextlib import contextmanager

import frappe

from print_designer.www import printview

APP_PATH = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEMPLATE_PATH = os.path.join(APP_PATH, "print_designer", "www", "printview.html")


@contextmanager
def the_working_directory_is(path):
    """Work in another directory for the time of the block."""
    previous = os.getcwd()

    try:
        os.chdir(path)
        yield path
    finally:
        os.chdir(previous)


class TestPrintViewWorkingDirectory(unittest.TestCase):
    def test_the_core_reads_the_assets_with_a_relative_path(self):
        """The proof of the cause: the relative path finds nothing outside the site directory."""
        the_path = printview.the_path_of_the_assets_of_the_site()

        self.assertIsNotNone(
            the_path,
            "The bench carries no assets.json, so this test cannot prove anything.",
        )
        self.assertTrue(os.path.isabs(the_path or ""))

        with tempfile.TemporaryDirectory() as directory:
            with the_working_directory_is(directory):
                self.assertIsNone(
                    frappe.read_file("assets/assets.json"),
                    "The relative path found the assets outside the site directory.",
                )

    def test_the_print_bundle_style_is_resolved_outside_the_site_directory(self):
        """The proof of the repair: the style of the print bundle is found from the site."""
        with tempfile.TemporaryDirectory() as directory:
            with the_working_directory_is(directory):
                the_url = printview.the_print_bundle_style()

        self.assertTrue(the_url, "The print bundle style was not resolved.")
        self.assertIn("/assets/", the_url)
        self.assertTrue(the_url.endswith(".css"), the_url)

    def test_the_assets_of_the_site_are_read_from_the_site(self):
        the_assets = printview.the_assets_of_the_site()

        self.assertIsInstance(the_assets, dict)
        self.assertIn("print.bundle.css", the_assets)

    def test_the_resolved_style_does_not_depend_on_the_working_directory(self):
        """The style of the print bundle is the same wherever the process works."""
        inside = printview.the_print_bundle_style()

        with tempfile.TemporaryDirectory() as directory:
            with the_working_directory_is(directory):
                outside = printview.the_print_bundle_style()

        self.assertEqual(inside, outside)

    def test_the_template_does_not_call_the_core_helper(self):
        with open(TEMPLATE_PATH, "r", encoding="utf-8") as the_handle:
            the_template = the_handle.read()

        self.assertNotIn(
            "include_style(",
            the_template,
            "The template still asks the core for the style of a bundle.",
        )
        self.assertIn("print_bundle_css", the_template)

    def test_the_rendered_template_carries_the_style_of_the_site(self):
        from jinja2 import Environment

        the_url = "https://example.test/assets/frappe/dist/print.bundle.abc123.css"
        the_html = (
            Environment()
            .from_string(open(TEMPLATE_PATH, "r", encoding="utf-8").read())
            .render(
                body="<div id='__print_designer'></div>",
                lang="en",
                layout_direction="ltr",
                title="Working directory",
                print_bundle_css=the_url,
                print_style="",
                _=lambda value: value,
                trigger_print=False,
            )
        )

        self.assertIn('href="%s"' % the_url, the_html)
