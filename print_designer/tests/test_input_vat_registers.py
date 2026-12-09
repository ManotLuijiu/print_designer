"""The input VAT registers of Print Designer.

The purchase side of the Thai VAT is owned by Print Designer since the input
VAT reporting moved there.  Two registers read the ledgers of Print Designer:

- ``Input VAT Register`` reads ``Thai Purchase VAT``, the ledger of the tax
  invoices whose original was received.
- ``Input VAT Undue Register`` reads ``Input VAT Undue``, the ledger of the
  copy invoices that wait for their original.  That ledger declares no
  company, so the company of a row is resolved through its Purchase Invoice.

The tests prove the contract of the registers without writing to a site:
the metadata of the reports is read from the source of the app, the filters
of the shared helper are proven against a stub of the query of Frappe, and
the retirement of the legacy reports of Thai Business Suite is proven by the
source of the app.
"""

import ast
import json
import os
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import get_bench_path

from print_designer.print_designer.report import purchase_vat_register as pvr
from print_designer.print_designer.report.input_vat_register import input_vat_register
from print_designer.print_designer.report.input_vat_undue_register import (
    input_vat_undue_register,
)

PD_APP = "print_designer"
TBS_APP = "thai_business_suite"

REGISTER = "Input VAT Register"
UNDUE_REGISTER = "Input VAT Undue Register"
PRINT_FORMAT = "Thai Purchase VAT"

# The names of the legacy reports of Thai Business Suite.  They are owned by an
# independent implementation of another app, so the names of Print Designer
# never collide with them.
LEGACY_NAMES = (
    "Purchase VAT Report",
    "Thai Input VAT Report",
    "Input VAT Undue Report",
)


def app_path(app_name, *parts):
    """The path of a file of an app, independent of its installation."""
    return os.path.join(get_bench_path(), "apps", app_name, *parts)


def pd_path(*parts):
    """The path of a file of the package of Print Designer."""
    return app_path(PD_APP, "print_designer", *parts)


def tbs_path(*parts):
    """The path of a file of the package of Thai Business Suite."""
    return app_path(TBS_APP, "thai_business_suite", *parts)


def read_source(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def read_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def function_source(path, function_name):
    """The source of a function of a module, or an empty string."""
    source = read_source(path)
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name == function_name:
                return ast.get_source_segment(source, node) or ""
    return ""


def function_code(path, function_name):
    """The source of a function without its docstring.

    A docstring may mention a field that the code never reads, so a check of
    the code of a function uses its statements only.
    """
    source = read_source(path)
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name != function_name:
                continue
            body = list(node.body)
            if body and isinstance(body[0], ast.Expr):
                value = body[0].value
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    body = body[1:]
            return "\n".join(ast.get_source_segment(source, statement) or "" for statement in body)
    return ""


def doctype_fields(app_name, doctype):
    """The fieldnames of a doctype of an app."""
    path = app_path(
        app_name, "print_designer", "print_designer", "doctype", doctype, f"{doctype}.json"
    )
    data = read_json(path)
    return {field["fieldname"] for field in data["fields"]}


class TestRegisterMetadata(FrappeTestCase):
    """The metadata of the two registers."""

    def test_the_register_is_a_script_report_of_print_designer(self):
        data = read_json(
            pd_path(
                "print_designer",
                "report",
                "input_vat_register",
                "input_vat_register.json",
            )
        )
        self.assertEqual(data["doctype"], "Report")
        self.assertEqual(data["report_name"], REGISTER)
        self.assertEqual(data["name"], REGISTER)
        self.assertEqual(data["module"], "Print Designer")
        self.assertEqual(data["report_type"], "Script Report")
        self.assertEqual(data["is_standard"], "Yes")

    def test_the_undue_register_is_a_script_report_of_print_designer(self):
        data = read_json(
            pd_path(
                "print_designer",
                "report",
                "input_vat_undue_register",
                "input_vat_undue_register.json",
            )
        )
        self.assertEqual(data["report_name"], UNDUE_REGISTER)
        self.assertEqual(data["module"], "Print Designer")
        self.assertEqual(data["report_type"], "Script Report")
        self.assertEqual(data["is_standard"], "Yes")

    def test_the_company_of_a_register_is_mandatory(self):
        for name in (REGISTER, UNDUE_REGISTER):
            folder = name.lower().replace(" ", "_")
            data = read_json(
                pd_path(
                    "print_designer",
                    "report",
                    folder,
                    f"{folder}.json",
                )
            )
            filters = {item["fieldname"]: item for item in data["filters"]}
            self.assertIn("company", filters, name)
            self.assertEqual(filters["company"]["mandatory"], 1, name)
            self.assertEqual(filters["company"]["fieldtype"], "Link", name)
            self.assertEqual(filters["company"]["options"], "Company", name)

    def test_the_columns_of_the_register_exist_on_the_ledger(self):
        fields = doctype_fields(PD_APP, "thai_purchase_vat")
        for column in input_vat_register.COLUMNS:
            field = column[0]
            if field in ("name", "report_date"):
                # The name is the primary key of the row, the date of the row
                # is computed by the helper.
                continue
            self.assertIn(field, fields, field)

    def test_the_columns_of_the_undue_register_exist_on_the_ledger(self):
        fields = doctype_fields(PD_APP, "input_vat_undue")
        for column in input_vat_undue_register.COLUMNS:
            if column[0] == "name":
                # The name is the primary key of the row.
                continue
            self.assertIn(column[0], fields, column[0])

    def test_the_names_of_print_designer_do_not_collide(self):
        reports_root = pd_path("print_designer", "report")
        folders = {
            name
            for name in os.listdir(reports_root)
            if os.path.isdir(os.path.join(reports_root, name))
        }
        for legacy in LEGACY_NAMES:
            self.assertNotIn(legacy.lower().replace(" ", "_"), folders, legacy)

    def test_the_legacy_names_are_absent_from_the_source_of_print_designer(self):
        root = app_path(PD_APP, "print_designer")
        for directory, _sub, files in os.walk(root):
            if "__pycache__" in directory or "tests" in directory:
                continue
            for name in files:
                if not name.endswith(".py"):
                    continue
                body = read_source(os.path.join(directory, name))
                for legacy in LEGACY_NAMES:
                    self.assertNotIn(f'"{legacy}"', body, f"{name}: {legacy}")


class TestPurchaseVatPeriod(FrappeTestCase):
    """The period of the registers."""

    def test_a_period_without_dates_keeps_every_row(self):
        period = pvr.resolve_period({"company": "_Test Company"})
        self.assertTrue(period.is_empty)

    def test_a_period_with_one_date_is_refused(self):
        self.assertRaises(
            frappe.ValidationError,
            pvr.resolve_period,
            {"company": "_Test Company", "from_date": "2026-01-01"},
        )

    def test_a_reversed_period_is_refused(self):
        self.assertRaises(
            frappe.ValidationError,
            pvr.resolve_period,
            {
                "company": "_Test Company",
                "from_date": "2026-01-31",
                "to_date": "2026-01-01",
            },
        )

    def test_a_cross_month_period_is_refused_for_the_monthly_book(self):
        self.assertRaises(
            frappe.ValidationError,
            pvr.resolve_period,
            {
                "company": "_Test Company",
                "from_date": "2026-04-30",
                "to_date": "2026-05-31",
            },
            monthly=True,
        )

    def test_a_single_month_is_accepted(self):
        period = pvr.resolve_period(
            {
                "company": "_Test Company",
                "from_date": "2026-01-01",
                "to_date": "2026-01-31",
            },
            monthly=True,
        )
        self.assertFalse(period.is_empty)

    def test_a_cross_month_period_is_allowed_outside_the_monthly_book(self):
        period = pvr.resolve_period(
            {
                "company": "_Test Company",
                "from_date": "2026-04-30",
                "to_date": "2026-05-31",
            }
        )
        self.assertFalse(period.is_empty)


class FakeQuery:
    """A stub of the queries of Frappe that records the calls."""

    def __init__(self, rows=None):
        self.rows = rows or {}
        self.calls = []

    def __call__(self, doctype, filters=None, fields=None, **kwargs):
        self.calls.append({"doctype": doctype, "filters": filters, "fields": fields})
        result = self.rows.get(doctype, [])
        pluck = kwargs.get("pluck")
        if pluck:
            return [row.get(pluck) for row in result]
        return [frappe._dict(row) for row in result]


class TestPurchaseVatRows(FrappeTestCase):
    """The rows of the purchase VAT ledger."""

    def _rows(self, rows, filters):
        query = FakeQuery({"Thai Purchase VAT": rows})
        with patch.object(pvr.frappe, "get_list", query):
            result = pvr.get_purchase_vat_rows(filters, ["name", "vat_amount"])
        return result, query

    def test_the_ledger_is_read_by_the_purchase_company(self):
        _result, query = self._rows([], {"company": "_Test Company", "purchase_invoice": "PI-0001"})
        ledger = [call for call in query.calls if call["doctype"] == "Thai Purchase VAT"]
        self.assertEqual(len(ledger), 1)
        self.assertEqual(ledger[0]["filters"]["purchase_for_company"], "_Test Company")
        self.assertEqual(ledger[0]["filters"]["purchase_invoice"], "PI-0001")

    def test_the_ledger_is_never_filtered_by_a_document_status(self):
        _result, query = self._rows([], {"company": "_Test Company"})
        ledger = [call for call in query.calls if call["doctype"] == "Thai Purchase VAT"]
        self.assertNotIn("docstatus", ledger[0]["filters"])

    def test_a_cancelled_row_is_excluded(self):
        rows = [
            {"name": "TPV-1", "workflow_state": "Cancelled", "bill_date": "2026-01-10"},
            {"name": "TPV-2", "workflow_state": "Draft", "bill_date": "2026-01-11"},
        ]
        result, _query = self._rows(rows, {"company": "_Test Company"})
        self.assertEqual([row.name for row in result], ["TPV-2"])

    def test_a_row_outside_the_period_is_excluded(self):
        rows = [
            {"name": "TPV-1", "workflow_state": "Draft", "bill_date": "2026-01-10"},
            {"name": "TPV-2", "workflow_state": "Draft", "bill_date": "2026-02-10"},
        ]
        result, _query = self._rows(
            rows,
            {
                "company": "_Test Company",
                "from_date": "2026-01-01",
                "to_date": "2026-01-31",
            },
        )
        self.assertEqual([row.name for row in result], ["TPV-1"])

    def test_the_rows_are_sorted_by_the_report_date(self):
        rows = [
            {"name": "TPV-2", "workflow_state": "Draft", "bill_date": "2026-01-20"},
            {"name": "TPV-1", "workflow_state": "Draft", "bill_date": "2026-01-10"},
        ]
        result, _query = self._rows(rows, {"company": "_Test Company"})
        self.assertEqual([row.name for row in result], ["TPV-1", "TPV-2"])

    def test_the_company_is_mandatory(self):
        self.assertRaises(frappe.ValidationError, pvr.get_purchase_vat_rows, {}, ["name"])


class TestInputVatUndueRows(FrappeTestCase):
    """The rows of the ledger of the copy invoices."""

    def _rows(self, rows, filters):
        query = FakeQuery(
            {
                "Purchase Invoice": [{"name": "PI-0001"}],
                "Input VAT Undue": rows,
            }
        )
        with patch.object(pvr.frappe, "get_list", query):
            result = pvr.get_input_vat_undue_rows(filters, ["name", "vat_amount"])
        return result, query

    def test_the_company_is_resolved_through_the_purchase_invoice(self):
        _result, query = self._rows([], {"company": "_Test Company"})
        invoices = [call for call in query.calls if call["doctype"] == "Purchase Invoice"]
        self.assertEqual(len(invoices), 1)
        self.assertEqual(invoices[0]["filters"]["company"], "_Test Company")
        self.assertEqual(invoices[0]["filters"]["docstatus"], 1)

    def test_the_ledger_is_read_through_the_invoices_of_the_company(self):
        _result, query = self._rows([], {"company": "_Test Company"})
        ledger = [call for call in query.calls if call["doctype"] == "Input VAT Undue"]
        self.assertEqual(len(ledger), 1)
        self.assertEqual(ledger[0]["filters"]["purchase_invoice"], ["in", ["PI-0001"]])

    def test_a_cancelled_row_is_excluded(self):
        rows = [
            {"name": "IUV-1", "status": "Cancelled", "posting_date": "2026-01-10"},
            {"name": "IUV-2", "status": "Pending", "posting_date": "2026-01-11"},
        ]
        result, _query = self._rows(rows, {"company": "_Test Company"})
        self.assertEqual([row.name for row in result], ["IUV-2"])

    def test_a_row_outside_the_period_is_excluded(self):
        rows = [
            {"name": "IUV-1", "status": "Pending", "posting_date": "2026-01-10"},
            {"name": "IUV-2", "status": "Pending", "posting_date": "2026-03-10"},
        ]
        result, _query = self._rows(
            rows,
            {
                "company": "_Test Company",
                "from_date": "2026-01-01",
                "to_date": "2026-01-31",
            },
        )
        self.assertEqual([row.name for row in result], ["IUV-1"])

    def test_a_ledger_that_is_not_read_by_a_document_status(self):
        rows = [{"name": "IUV-1", "status": "Pending", "posting_date": "2026-01-10"}]
        result, _query = self._rows(rows, {"company": "_Test Company"})
        self.assertEqual(len(result), 1)

    def test_the_company_is_mandatory(self):
        self.assertRaises(frappe.ValidationError, pvr.get_input_vat_undue_rows, {}, ["name"])


class TestPurchaseVatPrintFormat(FrappeTestCase):
    """The print format of the purchase VAT book."""

    def _format(self):
        return read_json(
            pd_path(
                "print_designer",
                "print_format",
                "thai_purchase_vat",
                "thai_purchase_vat.json",
            )
        )

    def test_the_print_format_is_owned_by_print_designer(self):
        data = self._format()
        self.assertEqual(data["doctype"], "Print Format")
        self.assertEqual(data["name"], PRINT_FORMAT)
        self.assertEqual(data["doc_type"], "Thai Purchase VAT")
        self.assertEqual(data["module"], "Print Designer")
        self.assertEqual(data["standard"], "Yes")
        self.assertEqual(data["print_format_type"], "Jinja")

    def test_the_print_format_calls_the_helper_of_print_designer(self):
        data = self._format()
        self.assertIn("get_purchase_vat_print_data", data["html"])
        self.assertNotIn("thai_business_suite", data["html"])

    def test_the_helper_does_not_depend_on_thai_business_suite(self):
        body = read_source(pd_path("custom", "purchase_vat_print.py"))
        self.assertNotIn("thai_business_suite", body)

    def test_the_helper_is_registered_in_the_hooks(self):
        hooks = read_source(pd_path("hooks.py"))
        self.assertIn(
            "print_designer.custom.purchase_vat_print.get_purchase_vat_print_data",
            hooks,
        )

    def test_the_ledger_uses_the_new_print_format(self):
        data = read_json(
            pd_path(
                "print_designer",
                "doctype",
                "thai_purchase_vat",
                "thai_purchase_vat.json",
            )
        )
        self.assertEqual(data["default_print_format"], PRINT_FORMAT)


class TestLegacyInputVatRetirement(FrappeTestCase):
    """The legacy reports of Thai Business Suite are retired."""

    def test_the_legacy_reports_are_gone(self):
        for relative in (
            ("thai_business_suite", "report", "thai_input_vat_report"),
            ("thai_tax", "report", "purchase_vat_report"),
            ("thai_tax", "report", "input_vat_undue_report"),
        ):
            path = tbs_path(*relative)
            self.assertFalse(os.path.exists(path), path)

    def test_the_legacy_print_format_is_gone(self):
        path = tbs_path("thai_tax", "print_format", "thai_input_vat_report")
        self.assertFalse(os.path.exists(path))

    def test_the_dead_templates_are_gone(self):
        for name in (
            "thai_input_vat_report.css",
            "thai_input_vat_report.html",
            "thai_input_vat_report.jpg",
        ):
            path = tbs_path("templates", name)
            self.assertFalse(os.path.exists(path), path)

    def test_the_live_purchase_tax_template_stays(self):
        path = tbs_path("templates", "print_formats", "input_vat_report.html")
        self.assertTrue(os.path.exists(path))

    def test_the_consumers_of_thai_business_suite_name_the_new_report(self):
        root = app_path(TBS_APP)
        skipped = ("__pycache__", "graphify-out", "harness", "wiki", "tests")
        # A built asset of the desk is a bundle of an older build, not a
        # consumer of a report.
        built = ("assets", "dist", "node_modules")
        for directory, _sub, files in os.walk(root):
            if any(part in directory for part in skipped):
                continue
            if any(part in os.path.basename(directory) for part in built):
                continue
            for name in files:
                if not name.endswith((".py", ".js", ".html", ".json")):
                    continue
                if name.endswith(".min.js"):
                    continue
                body = read_source(os.path.join(directory, name))
                for legacy in LEGACY_NAMES:
                    self.assertNotIn(f'"{legacy}"', body, f"{name}: {legacy}")
                    self.assertNotIn(f"'{legacy}'", body, f"{name}: {legacy}")


class TestPurchaseVatWriter(FrappeTestCase):
    """The writer of the ledgers of the input VAT."""

    def _writer(self):
        return pd_path("regional", "thai_purchase_vat.py")

    def test_the_writer_does_not_commit(self):
        body = read_source(self._writer())
        self.assertNotIn("frappe.db.commit()", body)
        self.assertNotIn("frappe.db.commit (", body)

    def test_the_undue_ledger_carries_no_company_and_no_period(self):
        body = function_source(self._writer(), "_create_input_vat_undue")
        for field in ("company", "vat_month", "vat_year"):
            self.assertNotIn(f'set("{field}"', body, field)

    def test_a_new_row_starts_in_the_draft_state(self):
        body = function_source(self._writer(), "_create_thai_purchase_vat")
        self.assertIn('set("workflow_state", "Draft")', body)

    def test_the_company_of_the_undue_row_is_resolved_through_the_invoice(self):
        body = function_source(self._writer(), "_purchase_invoice_company")
        self.assertIn("Purchase Invoice", body)

    def test_the_duplicate_module_is_gone(self):
        """The app carries one regional tree, not two.

        The second copy of the regional overrides used to live under the
        module folder of the app.  Nothing imported it, and a copy of a
        posting override is a trap: a fix that lands in the live tree leaves
        the dead tree behind, and a reader cannot tell which tree decides a
        posting.  The tree is gone, so the writer of the ledger is the only
        one.
        """
        the_duplicate = pd_path("print_designer", "regional", "thai_purchase_vat.py")
        self.assertFalse(
            os.path.exists(the_duplicate),
            f"The dead duplicate regional tree still exists: {the_duplicate}",
        )

        body = read_source(self._writer())
        self.assertIn("def create_purchase_vat_records", body)


class TestGetOriginalVat(FrappeTestCase):
    """The page that reconciles the original of a tax invoice."""

    def _page(self):
        return pd_path(
            "print_designer",
            "page",
            "get_original_vat",
            "get_original_vat.py",
        )

    def test_the_purchase_ledger_has_no_original_column(self):
        fields = doctype_fields(PD_APP, "thai_purchase_vat")
        self.assertNotIn("has_original", fields)

    def test_the_page_does_not_read_the_original_column_of_the_ledger(self):
        body = read_source(self._page())
        self.assertNotIn("tpv.has_original", body)
        self.assertNotIn('tpv.get("has_original")', body)

    def test_the_page_does_not_use_an_invalid_workflow_state(self):
        body = read_source(self._page())
        self.assertNotIn('"Completed"', body)

    def test_the_page_does_not_filter_the_undue_ledger_by_a_document_status(self):
        body = function_code(self._page(), "_undue_rows")
        self.assertNotIn("docstatus", body)

    def test_the_page_does_not_commit(self):
        body = read_source(self._page())
        self.assertNotIn("frappe.db.commit()", body)

    def _writer(self):
        return pd_path(
            "regional",
            "thai_purchase_vat.py",
        )

    def test_the_page_writes_no_row_of_the_ledger_on_its_own(self):
        """The page asks the canonical writer of the ledger.

        Two writers of one ledger cannot agree on the amount of the tax, so
        the page lost its own writer.
        """
        body = read_source(self._page())
        self.assertNotIn('frappe.new_doc("Thai Purchase VAT")', body)
        self.assertIn("create_the_original_vat_row", body)

    def test_the_canonical_writer_creates_the_row_with_the_document_api(self):
        """The canonical writer of the ledger creates the row with the document API."""
        body = function_source(self._writer(), "_create_thai_purchase_vat")
        self.assertIn('frappe.new_doc("Thai Purchase VAT")', body)
        self.assertIn('set("workflow_state", "Draft")', body)
