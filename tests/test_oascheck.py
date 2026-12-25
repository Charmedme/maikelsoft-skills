"""Tests for doc-manual/scripts/oascheck.py (package P8): the OpenAPI checks of the developer profile."""
import contextlib
import copy
import hashlib
import io
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "plugins" / "dev-docs" / "skills" / "doc-manual" / "scripts"
FIXTURES = ROOT / "evals" / "dev-docs" / "fixtures"
sys.path.insert(0, str(SCRIPTS))
import oascheck  # noqa: E402

def problem(code, status):
    """Problem details content (RFC 9457) with an example that has the error code."""
    return {"application/problem+json": {"schema": {"$ref": "#/components/schemas/Problem"},
                                         "example": {"type": f"https://api.example.com/problems/{code}",
                                                     "title": "An error", "status": status, "code": code}}}


PROBLEM = problem("order_shipped", 409)
CLEAN = {
    "openapi": "3.1.0",
    "info": {"title": "Orders API", "version": "1.4.0", "description": "Read and cancel the orders of a customer."},
    "servers": [{"url": "https://sandbox.example.com/v1", "description": "Sandbox"}],
    "tags": [{"name": "Orders", "description": "The orders of a customer."}],
    "security": [{"bearer": []}],
    "components": {
        "securitySchemes": {"bearer": {"type": "http", "scheme": "bearer",
                                       "description": "A token of the dashboard, in the Authorization header."}},
        "schemas": {
            "Order": {"type": "object", "description": "One order of a customer.",
                      "properties": {"id": {"type": "string", "description": "The ID of the order."},
                                     "status": {"type": "string", "description": "open, shipped, or cancelled."}}},
            "Problem": {"type": "object", "description": "Problem details (RFC 9457).",
                        "properties": {"code": {"type": "string", "description": "A stable error code."},
                                       "title": {"type": "string", "description": "A short text for a person."}}},
        },
    },
    "paths": {"/orders/{id}": {
        "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"},
                        "description": "The ID of the order, for example ord_1042."}],
        "get": {"operationId": "getOrder", "summary": "Get one order", "tags": ["Orders"],
                "description": "Returns the order with its status.",
                "responses": {
                    "200": {"description": "The order.", "content": {"application/json": {
                        "schema": {"$ref": "#/components/schemas/Order"},
                        "example": {"id": "ord_1042", "status": "open"}}}},
                    "404": {"description": "No order with this ID exists.",
                            "content": problem("order_not_found", 404)}}},
        "post": {"operationId": "updateOrder", "summary": "Update one order", "tags": ["Orders"],
                 "description": "Changes the status of the order.",
                 "requestBody": {"content": {"application/json": {
                     "schema": {"$ref": "#/components/schemas/Order"}, "example": {"status": "cancelled"}}}},
                 "responses": {"204": {"description": "The order is changed."},
                               "409": {"description": "The order is already shipped. Code: order_shipped.",
                                       "content": PROBLEM}}},
    }},
}
CATALOGUE = """# Errors

| Code | Status | Cause | Fix | Retry |
|---|---|---|---|---|
| order_shipped | 409 | The order is shipped. | Ask for a return. | No |
| order_not_found | 404 | No order with this ID. | Check the ID. | No |
"""


def check(data, **kw):
    """Run the checks on a document. Return the set of (rule, path) of the errors and the Spec."""
    spec = oascheck.run(data, **kw)
    return {(rule, where) for sev, rule, where, _ in spec.found if sev == "error"}, spec


def main(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = oascheck.main([str(a) for a in argv])
    return code, out.getvalue(), err.getvalue()


class CleanFile(unittest.TestCase):
    def test_clean_file_has_no_errors(self):
        errors, spec = check(CLEAN)
        self.assertEqual(errors, set())
        self.assertEqual(spec.operations, 2)

    def test_openapi_30_and_32_are_read(self):
        for version in ("3.0.3", "3.2.0"):
            data = dict(CLEAN, openapi=version)
            self.assertEqual(check(data)[0], set(), version)

    def test_query_method_and_additional_operations_of_32(self):
        data = copy.deepcopy(CLEAN)
        data["openapi"] = "3.2.0"
        data["paths"]["/orders/{id}"]["additionalOperations"] = {"LOCK": {"responses": {}}}
        errors, spec = check(data)
        self.assertEqual(spec.operations, 3)
        self.assertIn(("OA-OPID", "paths./orders/{id}.additionalOperations.LOCK"), errors)


class Rules(unittest.TestCase):
    def setUp(self):
        self.data = copy.deepcopy(CLEAN)
        self.get = self.data["paths"]["/orders/{id}"]["get"]

    def test_empty_descriptions_with_their_paths(self):
        del self.get["description"]
        self.data["components"]["schemas"]["Order"]["properties"]["id"]["description"] = "id"
        self.data["paths"]["/orders/{id}"]["parameters"][0]["description"] = ""
        errors, _ = check(self.data)
        self.assertIn(("OA-DESC", "paths./orders/{id}.get"), errors)
        self.assertIn(("OA-DESC", "components.schemas.Order.properties.id"), errors)
        self.assertIn(("OA-DESC", "paths./orders/{id}.get.parameters.0"), errors)

    def test_operation_id_summary_and_tag(self):
        del self.get["operationId"], self.get["tags"]
        self.data["paths"]["/orders/{id}"]["post"]["operationId"] = "getOrder"
        self.get["summary"] = "The order"
        errors, spec = check(self.data)
        self.assertIn(("OA-OPID", "paths./orders/{id}.get"), errors)
        self.assertIn(("OA-TAGS", "paths./orders/{id}.get"), errors)
        warnings = {(r, w) for s, r, w, _ in spec.found if s == "warning"}
        self.assertIn(("OA-OPID", "paths./orders/{id}.get"), warnings)

    def test_duplicate_operation_id(self):
        self.data["paths"]["/orders/{id}"]["post"]["operationId"] = "getOrder"
        self.assertIn(("OA-OPID", "paths./orders/{id}.post"), check(self.data)[0])

    def test_dutch_summary_ends_with_the_verb(self):
        self.get["summary"] = "Een bestelling ophalen"
        _, spec = check(self.data)
        self.assertEqual([f for f in spec.found if f[1] == "OA-OPID"], [])

    def test_error_without_schema(self):
        self.get["responses"]["404"] = {"description": "No order with this ID exists."}
        self.assertIn(("OA-ERR", "paths./orders/{id}.get.responses.404"), check(self.data)[0])

    def test_error_without_problem_details_is_a_warning(self):
        self.get["responses"]["404"]["content"] = {"application/json": PROBLEM["application/problem+json"]}
        errors, spec = check(self.data)
        self.assertEqual(errors, set())
        self.assertIn("problem+json", " ".join(f[3] for f in spec.found if f[1] == "OA-ERR"))

    def test_operation_without_error_response(self):
        del self.get["responses"]["404"]
        self.assertIn(("OA-ERR", "paths./orders/{id}.get.responses"), check(self.data)[0])

    def test_error_without_a_fix_in_the_catalogue(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = pathlib.Path(tmp, "errors.md")
            page.write_text(CATALOGUE.replace("Ask for a return.", ""), encoding="utf-8")
            errors, spec = check(self.data, errors_page=page)
            self.assertIn(("OA-ERR", "paths./orders/{id}.post.responses.409"), errors)
            self.assertIn("has no fix", " ".join(f[3] for f in spec.found))
            page.write_text(CATALOGUE, encoding="utf-8")
            self.assertEqual(check(self.data, errors_page=page)[0], set())

    def test_error_code_without_a_catalogue_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = pathlib.Path(tmp, "errors.md")
            page.write_text(CATALOGUE.replace("| order_not_found |", "| order_gone |"), encoding="utf-8")
            errors, spec = check(self.data, errors_page=page)
            self.assertIn(("OA-ERR", "paths./orders/{id}.get.responses.404"), errors)

    def test_deprecated_item_without_replacement(self):
        self.get["deprecated"] = True
        errors, spec = check(self.data)
        self.assertIn(("OA-DEPR", "paths./orders/{id}.get"), errors)
        self.assertIn("Replacement: and no line End date:", " ".join(f[3] for f in spec.found))
        self.get["description"] += "\n\nReplacement: GET /v2/orders/{id}.\nEnd date: 2027-06-30."
        self.assertEqual(check(self.data)[0], set())

    def test_deprecated_property(self):
        self.data["components"]["schemas"]["Order"]["properties"]["status"]["deprecated"] = True
        self.assertIn(("OA-DEPR", "components.schemas.Order.properties.status"), check(self.data)[0])

    def test_examples(self):
        del self.get["responses"]["200"]["content"]["application/json"]["example"]
        del self.data["paths"]["/orders/{id}"]["post"]["requestBody"]["content"]["application/json"]["example"]
        errors, _ = check(self.data)
        self.assertIn(("OA-EXAMPLE", "paths./orders/{id}.get.responses"), errors)
        self.assertIn(("OA-EXAMPLE", "paths./orders/{id}.post.requestBody.content.application/json"), errors)

    def test_schema_example_counts(self):
        del self.get["responses"]["200"]["content"]["application/json"]["example"]
        self.data["components"]["schemas"]["Order"]["examples"] = [{"id": "ord_1", "status": "open"}]
        self.assertEqual(check(self.data)[0], set())

    def test_auth(self):
        self.data["security"] = [{"apiKey": []}]
        del self.data["components"]["securitySchemes"]["bearer"]["description"]
        errors, _ = check(self.data)
        self.assertIn(("OA-AUTH", "security.0"), errors)
        self.assertIn(("OA-AUTH", "components.securitySchemes.bearer"), errors)
        del self.data["components"]["securitySchemes"]
        self.assertIn(("OA-AUTH", "components.securitySchemes"), check(self.data)[0])

    def test_servers(self):
        self.data["servers"] = [{"url": "http://localhost:5000"}]
        self.assertIn(("OA-SERVER", "servers.0"), check(self.data)[0])
        del self.data["servers"]
        self.assertIn(("OA-SERVER", "servers"), check(self.data)[0])

    def test_try_it_server_must_be_a_sandbox_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            style = pathlib.Path(tmp, "style.md")
            style.write_text("# Style\n\n## Try-it servers\n\n| url | sandbox |\n|---|---|\n"
                             "| https://api.example.com/v1 | no |\n", encoding="utf-8")
            self.assertIn(("OA-SERVER", "servers.0"), check(self.data, style=style)[0])
            style.write_text(style.read_text(encoding="utf-8") + "| https://sandbox.example.com/v1/ | yes |\n",
                             encoding="utf-8")
            self.assertEqual(check(self.data, style=style)[0], set())

    def test_ref_that_does_not_resolve(self):
        self.get["responses"]["200"]["content"]["application/json"]["schema"] = {"$ref": "#/components/schemas/Nope"}
        self.assertIn(("OA-REF", "paths./orders/{id}.get.responses.200"), check(self.data)[0])

    def test_ref_cycle_ends(self):
        props = self.data["components"]["schemas"]["Order"]["properties"]
        props["parent"] = {"$ref": "#/components/schemas/Order"}
        self.assertEqual(check(self.data)[0], set())


class CommandLine(unittest.TestCase):
    def test_orders_fixture_lists_the_empty_descriptions(self):
        path = FIXTURES / "orders-api.json"
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        code, out, _ = main(path)
        self.assertEqual(code, 1)
        self.assertIn("components.schemas.Order.properties.customerId: ERROR OA-DESC", out)
        self.assertIn("paths./orders/{id}.delete.parameters.1: ERROR OA-DESC", out)
        self.assertIn("paths./orders/{id}.delete.responses.409: ERROR OA-ERR", out)
        self.assertRegex(out.splitlines()[-1], r"^oascheck: \d+ errors, \d+ warnings \| openapi=3.1.0 operations=2$")
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), before, "the file must not change")

    def test_clean_file_exits_0_and_json_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp, "api.json")
            path.write_text(json.dumps(CLEAN), encoding="utf-8")
            self.assertEqual(main(path)[0], 0)
            data = copy.deepcopy(CLEAN)
            del data["paths"]["/orders/{id}"]["get"]["tags"]
            path.write_text(json.dumps(data), encoding="utf-8")
            code, out, _ = main(path, "--format", "json")
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(out)[0]["rule"], "OA-TAGS")

    def test_yaml_without_pyyaml_exits_3_with_the_bundle_command(self):
        saved, oascheck.yaml = oascheck.yaml, None
        try:
            code, out, err = main(FIXTURES / "orders-api.yaml")
        finally:
            oascheck.yaml = saved
        self.assertEqual(code, 3)
        self.assertEqual(out, "")
        self.assertIn(f"npx --yes @redocly/cli@{oascheck.REDOCLY_PIN} bundle", err)
        self.assertIn("--ext json --output orders-api.bundled.json", err)

    @unittest.skipIf(oascheck.yaml is None, "PyYAML is not installed")
    def test_yaml_with_pyyaml(self):
        code, out, _ = main(FIXTURES / "orders-api.yaml")
        self.assertEqual(code, 1)
        self.assertIn("operations=2", out)

    def test_not_openapi_3(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp, "api.json")
            path.write_text(json.dumps({"swagger": "2.0", "paths": {}}), encoding="utf-8")
            code, _, err = main(path)
            self.assertEqual(code, 2)
            self.assertIn("swagger 2.0", err)
            path.write_text("{ not json", encoding="utf-8")
            self.assertEqual(main(path)[0], 2)

    def test_missing_files_exit_2(self):
        self.assertEqual(main(FIXTURES / "nope.json")[0], 2)
        self.assertEqual(main(FIXTURES / "orders-api.json", "--errors", FIXTURES / "nope.md")[0], 2)

    def test_page_without_a_catalogue_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = pathlib.Path(tmp, "errors.md")
            page.write_text("# Errors\n\nNo table.\n", encoding="utf-8")
            errors, _ = check(CLEAN, errors_page=page)
            self.assertIn(("OA-ERR", "errors.md"), errors)


if __name__ == "__main__":
    unittest.main()
