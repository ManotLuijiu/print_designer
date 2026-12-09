"""The tests of the status of the certificate of the withholding tax.

The status of the certificate follows the state of the document:

- a certificate that was still a draft when it was submitted becomes
  `Issued`.  The forms of the tax (PND1, PND3, PND53, PND54) and the
  generator of the certificates read the certificates of that status, so a
  submitted certificate that keeps the word `Draft` never reaches a form of
  the tax,
- a state that the site set itself, for example `Submitted to Revenue Dept`,
  is never taken back by a submit,
- a cancelled certificate holds no tax any more, so its status becomes
  `Cancelled`.

The write of the status is a `db_set`: Frappe writes the row before it runs
the post save methods, so an assignment alone would be lost with the save
that submitted or cancelled the certificate.

The tests work inside a savepoint that is rolled back at the end, so that the
site keeps no row of the test.
"""

import unittest
from typing import Any

import frappe

from print_designer.print_designer.doctype.withholding_tax_certificate.withholding_tax_certificate import (  # noqa: E501
    STATUS_CANCELLED,
    STATUS_DRAFT,
    STATUS_ISSUED,
)

SAVEPOINT = "wht_certificate_status_test"

COMPANY = "_Test Company"
SUPPLIER = "_Test Supplier"


class TestTheStatusOfTheCertificate(unittest.TestCase):
    """The status of the certificate of the withholding tax."""

    def setUp(self):
        self.certificate_names: list[str] = []
        frappe.db.savepoint(SAVEPOINT)

    def tearDown(self):
        try:
            frappe.db.rollback(save_point=SAVEPOINT)
        except Exception:
            # The savepoint of the test is gone: the transaction of the caller
            # was committed by the code under test.  The rows of the test are
            # removed one by one then, so that the site keeps no row of it.
            self._remove_the_certificates()
            frappe.db.commit()

    def _remove_the_certificates(self):
        """Remove the certificates of the test."""
        for the_name in self.certificate_names:
            if not frappe.db.exists("Withholding Tax Certificate", the_name):
                continue

            frappe.delete_doc("Withholding Tax Certificate", the_name, force=True)

        self.certificate_names = []

    def _the_first_option(self, fieldname: str) -> str:
        """The first real option of a select of the certificate."""
        the_field = frappe.get_meta("Withholding Tax Certificate").get_field(fieldname)
        if the_field is None:
            self.skipTest(f"the field {fieldname} is not on the certificate")

        the_options = str(the_field.options)
        for the_option in the_options.split("\n"):
            if the_option.strip():
                return the_option

        self.skipTest(f"the field {fieldname} has no option")

    def _the_draft_certificate(self, status: str = STATUS_DRAFT) -> Any:
        """A draft certificate, created outside the creator of the certificates.

        The creator of the certificates writes the status `Issued` at the
        creation, because it submits the certificate right away.  A
        certificate that another path creates keeps the default of the field,
        which is the drift that these tests cover.
        """
        the_certificate = frappe.new_doc("Withholding Tax Certificate")
        the_certificate.set(
            "certificate_number",
            f"WHTC-TEST-{frappe.generate_hash(length=8)}",
        )
        the_certificate.set("company", COMPANY)
        the_certificate.set("supplier", SUPPLIER)
        the_certificate.set("tax_month", self._the_first_option("tax_month"))
        the_certificate.set("income_type", self._the_first_option("income_type"))
        the_certificate.set("income_description", "A service of the test")
        the_certificate.set("wht_rate", 3)
        the_certificate.set("tax_base_amount", 1000)
        the_certificate.set("wht_amount", 30)
        the_certificate.set("status", status)

        the_certificate.insert(ignore_permissions=True, ignore_mandatory=True)
        self.certificate_names.append(str(the_certificate.name))

        return the_certificate

    def _the_status_in_the_database(self, the_certificate: Any) -> str:
        """The status of the certificate as it is written in the database."""
        return str(
            frappe.db.get_value("Withholding Tax Certificate", the_certificate.name, "status") or ""
        )

    def test_a_draft_certificate_carries_the_status_draft(self):
        the_certificate = self._the_draft_certificate()

        self.assertEqual(the_certificate.status, STATUS_DRAFT)
        self.assertEqual(self._the_status_in_the_database(the_certificate), STATUS_DRAFT)

    def test_a_submitted_certificate_becomes_issued(self):
        the_certificate = self._the_draft_certificate()

        the_certificate.submit()

        self.assertEqual(the_certificate.status, STATUS_ISSUED)
        self.assertEqual(self._the_status_in_the_database(the_certificate), STATUS_ISSUED)

    def test_a_submitted_certificate_keeps_a_state_that_the_site_set(self):
        """A state that the site set itself is never taken back by a submit."""
        the_certificate = self._the_draft_certificate(status="Submitted to Revenue Dept")

        the_certificate.submit()

        self.assertEqual(the_certificate.status, "Submitted to Revenue Dept")
        self.assertEqual(
            self._the_status_in_the_database(the_certificate), "Submitted to Revenue Dept"
        )

    def test_a_cancelled_certificate_becomes_cancelled(self):
        the_certificate = self._the_draft_certificate()
        the_certificate.submit()

        the_certificate.cancel()

        self.assertEqual(the_certificate.status, STATUS_CANCELLED)
        self.assertEqual(self._the_status_in_the_database(the_certificate), STATUS_CANCELLED)

    def test_a_submitted_certificate_reaches_the_forms_of_the_tax(self):
        """The forms of the tax read the certificates of the status Issued.

        A certificate that is submitted with the status Draft never reaches a
        form of the tax.  This is the gap that the move of the status on a
        submit closes.
        """
        the_certificate = self._the_draft_certificate()

        the_certificate.submit()

        the_reached = frappe.get_all(
            "Withholding Tax Certificate",
            filters={"docstatus": 1, "status": STATUS_ISSUED},
            pluck="name",
        )
        self.assertIn(the_certificate.name, the_reached)
