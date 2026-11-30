"""The sales tax report (PP30) of Print Designer.

The report is the Thai ``รายงานภาษีขาย``: the itemised return of the output
VAT of one filing month.  Its rows are the posted records of the ``Thai
Sales VAT`` ledger, the same records that the Output VAT register of Print
Designer reads.

The tests prove the contract of the helper and of the layout of Print
Designer without writing to a site: the period is resolved against the
calendar, the records of the ledger are mapped to the rows of the report,
the totals are summed, and the print format of the report is read from the
source of the app.
"""

import json
import os
from datetime import date
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import get_bench_path

from print_designer.custom import sales_vat_print as svp

PD_APP = "print_designer"

LAYOUT = (
    "templates",
    "print_formats",
    "PP30",
    "output_vat_report",
    "output_vat_report.html",
)

PRINT_FORMAT = (
    "print_designer",
    "print_format",
    "pp30_output_vat_report",
    "pp30_output_vat_report.json",
)


def pd_path(*parts):
    """The path of a file of the package of Print Designer."""
    return os.path.join(get_bench_path(), "apps", PD_APP, "print_designer", *parts)


def read_text(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def read_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


class TestSalesTaxReportPeriod(FrappeTestCase):
    """The period of the report is one calendar month."""

    def test_the_period_of_a_month_is_the_whole_month(self):
        start, end = svp.resolve_period("2026-08-15")

        self.assertEqual(start, date(2026, 8, 1))
        self.assertEqual(end, date(2026, 8, 31))

    def test_a_period_that_reaches_into_a_second_month_is_refused(self):
        with self.assertRaises(frappe.ValidationError):
            svp.resolve_period("2026-08-01", "2026-09-01")

    def test_a_period_that_reaches_into_a_second_year_is_refused(self):
        with self.assertRaises(frappe.ValidationError):
            svp.resolve_period("2026-12-01", "2027-01-15")

    def test_a_period_that_ends_before_it_starts_is_refused(self):
        with self.assertRaises(frappe.ValidationError):
            svp.resolve_period("2026-08-20", "2026-08-10")

    def test_the_month_of_the_period_is_a_calendar_month(self):
        self.assertEqual(svp.THAI_MONTH_NAMES[1], "มกราคม")
        self.assertEqual(svp.THAI_MONTH_NAMES[8], "สิงหาคม")
        self.assertEqual(svp.THAI_MONTH_NAMES[12], "ธันวาคม")
        self.assertEqual(len(svp.THAI_MONTH_NAMES), 12)


class TestSalesTaxReportRows(FrappeTestCase):
    """A record of the ledger becomes a row of the report."""

    def test_a_record_of_the_ledger_becomes_a_row_of_the_report(self):
        row = svp.map_ledger_row(
            frappe._dict(
                {
                    "tax_invoice_number": "INV-0001",
                    "tax_invoice_date": "2026-08-05",
                    "customer_name": "Customer",
                    "customer_tax_id": "0105500000001",
                    "customer_branch": "",
                    "base_amount": 1000.0,
                    "vat_amount": 70.0,
                }
            )
        )

        self.assertEqual(row["tax_invoice_no"], "INV-0001")
        self.assertEqual(row["tax_invoice_date"], date(2026, 8, 5))
        self.assertEqual(row["customer_name"], "Customer")
        self.assertEqual(row["customer_tax_id"], "0105500000001")
        self.assertEqual(row["goods_value"], 1000.0)
        self.assertEqual(row["vat_amount"], 70.0)

    def test_a_buyer_without_a_branch_is_of_the_head_office(self):
        row = svp.map_ledger_row(frappe._dict({"customer_branch": ""}))

        self.assertTrue(row["head_office"])
        self.assertEqual(row["branch_code"], "")

    def test_a_buyer_of_a_branch_is_not_of_the_head_office(self):
        row = svp.map_ledger_row(frappe._dict({"customer_branch": "00012"}))

        self.assertFalse(row["head_office"])
        self.assertEqual(row["branch_code"], "00012")

    def test_a_record_without_a_tax_invoice_falls_back_to_the_invoice(self):
        row = svp.map_ledger_row(frappe._dict({"invoice_no": "SINV-0002"}))

        self.assertEqual(row["tax_invoice_no"], "SINV-0002")
        self.assertIsNone(row["tax_invoice_date"])

    def test_the_rows_of_the_report_are_the_records_that_owe_the_tax(self):
        with patch.object(svp, "get_register_rows", return_value=[]) as query:
            svp.get_posted_sales_vat_rows("Test Company", date(2026, 8, 1), date(2026, 8, 31))

        query.assert_called_once()
        args, kwargs = query.call_args
        self.assertEqual(args[0], "Thai Sales VAT")
        self.assertEqual(args[1]["company"], "Test Company")
        self.assertTrue(kwargs["due"])

    def test_a_company_without_a_ledger_row_reads_nothing(self):
        with patch.object(svp, "get_register_rows") as query:
            rows = svp.get_posted_sales_vat_rows(None, date(2026, 8, 1), date(2026, 8, 31))

        self.assertEqual(rows, [])
        query.assert_not_called()


class TestSalesTaxReportContext(FrappeTestCase):
    """The context of the report carries the contract of the layout."""

    def _report(self, rows, branch_code="00001"):
        with (
            patch.object(svp, "get_posted_sales_vat_rows", return_value=rows),
            patch.object(svp, "get_company_registration") as registration,
        ):
            registration.return_value = frappe._dict({"branch_code": branch_code})
            return svp.build_sales_vat_report("Test Company", "2026-08-05")

    def test_the_context_carries_the_thai_month_and_the_buddhist_year(self):
        context = self._report([])

        self.assertEqual(context["tax_period"], "สิงหาคม")
        self.assertEqual(context["tax_year"], "2569")
        self.assertEqual(context["tax_year_gregorian"], "2026")

    def test_the_context_carries_the_totals_of_the_rows(self):
        context = self._report(
            [
                frappe._dict({"base_amount": 1000.0, "vat_amount": 70.0}),
                frappe._dict({"base_amount": 2500.5, "vat_amount": 175.0}),
            ]
        )

        self.assertEqual(context["total_goods_value"], 3500.5)
        self.assertEqual(context["total_vat_amount"], 245.0)
        self.assertEqual(len(context["sales"]), 2)

    def test_the_context_carries_the_branch_of_the_company(self):
        context = self._report([], branch_code="00012")

        self.assertEqual(context["branch_code"], "00012")

    def test_the_rows_of_the_context_are_the_rows_of_the_report(self):
        context = self._report(
            [
                frappe._dict(
                    {"tax_invoice_number": "INV-0001", "base_amount": 10.0, "vat_amount": 0.7}
                )
            ]
        )

        self.assertEqual(context["sales"][0]["tax_invoice_no"], "INV-0001")
        self.assertEqual(context["sales"][0]["goods_value"], 10.0)


class TestSalesTaxReportSources(FrappeTestCase):
    """The source of the app carries the report."""

    def test_the_print_format_of_the_report_is_a_chrome_form_of_print_designer(self):
        data = read_json(pd_path(*PRINT_FORMAT))

        self.assertEqual(data["name"], "PP30 Output VAT Report")
        self.assertEqual(data["doc_type"], "Sales Invoice")
        self.assertEqual(data["module"], "Print Designer")
        self.assertEqual(data["print_format_type"], "Jinja")
        self.assertEqual(data["pdf_generator"], "chrome")
        self.assertEqual(data["pdf_page_size"], "A4")
        self.assertEqual(data["page_orientation"], "Portrait")
        self.assertEqual(data["default_print_language"], "th")
        self.assertIn("get_sales_vat_print_data", data["html"])
        self.assertIn(
            "templates/print_formats/PP30/output_vat_report/output_vat_report.html", data["html"]
        )

    def test_the_layout_of_the_report_uses_the_contract_of_the_helper(self):
        layout = read_text(pd_path(*LAYOUT))

        for variable in (
            "tax_period",
            "tax_year",
            "company",
            "branch_code",
            "sales",
            "total_goods_value",
            "total_vat_amount",
        ):
            self.assertIn(variable, layout)

    def test_the_layout_of_the_report_does_not_reset_the_page_around_it(self):
        layout = read_text(pd_path(*LAYOUT))

        self.assertNotIn("\nbody {", layout)
        self.assertNotIn("\n* {", layout)
        self.assertIn(".pd-pp30 {", layout)

    def test_the_layout_of_the_report_loads_the_font_of_this_app(self):
        layout = read_text(pd_path(*LAYOUT))

        self.assertIn("/assets/print_designer/fonts/thai/Sarabun/", layout)

    def test_the_helper_of_the_report_does_not_import_thai_business_suite(self):
        helper = read_text(
            os.path.join(
                get_bench_path(), "apps", PD_APP, "print_designer", "custom", "sales_vat_print.py"
            )
        )
        api = read_text(
            os.path.join(
                get_bench_path(), "apps", PD_APP, "print_designer", "api", "sales_vat_print.py"
            )
        )

        self.assertNotIn("thai_business_suite", helper)
        self.assertNotIn("thai_business_suite", api)

    def test_the_helper_of_the_report_is_registered_as_a_jinja_method(self):
        hooks = read_text(
            os.path.join(get_bench_path(), "apps", PD_APP, "print_designer", "hooks.py")
        )

        self.assertIn("print_designer.custom.sales_vat_print.get_sales_vat_print_data", hooks)

    def test_the_pdf_of_the_report_is_rendered_with_chrome(self):
        api = read_text(
            os.path.join(
                get_bench_path(), "apps", PD_APP, "print_designer", "api", "sales_vat_print.py"
            )
        )

        self.assertIn('pdf_generator="chrome"', api)
        self.assertIn("@frappe.whitelist()", api)
        self.assertIn("require_document_read", api)
