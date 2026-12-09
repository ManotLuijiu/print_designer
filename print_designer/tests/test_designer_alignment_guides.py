"""The alignment guides and the ruler of the designer.

The chunk "the visual grid and the ruler alignment guides of the designer"
adds two things to the designer:

  - a guide that shows where the element that is dragged aligns with another
    element of the same page, and
  - a ruler that shows the size of the page in millimetres.

The calculation of the guides and of the ruler lives in
``print_designer/public/js/print_designer/utils/alignmentGuides.js``.  That
module knows nothing about Vue and nothing about the store, so the behaviour
is covered by ``print_designer/tests/test_designer_alignment_guides.cjs``,
which runs the real module in a sandbox.  This module runs that proof, so
the behaviour of the client is part of the suite of the app and not only a
proof that has to be repeated by hand.

The proof also checks that the feature is wired in the designer: the button
of the toolbar, the state of the store, the component of the page, the drag
listener and the removal of the dead grid overlay of the canvas.

The browser proof of the feature needs a build of the app and a cleared
cache of the site, like the other proofs of the frontend of the app.
"""

import pathlib
import shutil
import subprocess
import unittest

import frappe
from frappe.tests.utils import FrappeTestCase

# The behavioural proof of the guides and of the ruler.
CLIENT_PROOF = "print_designer/tests/test_designer_alignment_guides.cjs"

DESIGNER = "print_designer/public/js/print_designer"


class TestTheAlignmentGuidesOfTheDesigner(FrappeTestCase):
    """The guides and the ruler of the designer behave as they are written."""

    @unittest.skipUnless(shutil.which("node"), "node is not available on this host")
    def test_the_client_proof_runs(self):
        """The behavioural proof of the guides runs with the suite.

        Without this test the proof would only run when it is called by
        hand, and a module that the browser refuses would stay unnoticed.
        """
        app_path = pathlib.Path(frappe.get_app_path("print_designer")).parent

        result = subprocess.run(
            ["node", str(app_path / CLIENT_PROOF)],
            cwd=app_path,
            capture_output=True,
            text=True,
            timeout=120,
        )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_the_guides_are_computed_by_a_module_of_its_own(self):
        """The calculation of the guides does not need Vue or the store.

        The module is read as it is written, so that the behaviour of the
        guides can be proved without a browser.
        """
        app_path = pathlib.Path(frappe.get_app_path("print_designer")).parent
        the_module = app_path / DESIGNER / "utils" / "alignmentGuides.js"
        the_source = the_module.read_text()

        self.assertIn("export const theAlignmentGuides", the_source)
        self.assertIn("export const theRulerTicks", the_source)

        # The module knows nothing about Vue and nothing about the store,
        # so that it can be run outside of the browser.
        self.assertNotIn('from "vue"', the_source)
        self.assertNotIn('from "../store/', the_source)
        self.assertNotIn("require(", the_source)
