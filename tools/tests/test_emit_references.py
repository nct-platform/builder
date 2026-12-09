"""validate --emit-references: every reference a check resolves, as a JSON line (object kind and key at both ends,
resolved or not, read from code or from a field). The printed report must not change by a byte with the flag, and
the lines name objects by the keys the platform's object graph gives them - the references are what the graph of a
project is compared with.

Run:  python3 -m unittest discover -s tools/tests -v
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..")
MRJUN = os.path.join(TOOLS, "mrjun.py")
EMPTY = os.path.join(TOOLS, "..", "initialtemplates", "empty.mrjun")

KINDS = {"INTEGRATION_SERVICE", "ROLE_GROUP", "FEATURE_ACCESS", "DATA_SOURCE", "DB_SCHEMA", "DB_TABLE", "DB_ROWS",
         "ENUM", "CRUD", "CONTEXT", "QUERY", "RULE", "FORM_GROUP", "FORM", "SETTINGS_ROW", "MAIL_TEMPLATE",
         "PDF_TEMPLATE", "MESSENGER_INTEGRATION", "MESSENGER_LISTENER", "PUBSUB_INTEGRATION", "PUBSUB_LISTENER",
         "MAIL_ACCOUNT", "PROCESS_GROUP", "WORKFLOW", "BRANCH", "SHARED_COMPONENT", "LAYOUT", "PAGE", "NAV_ENTRY",
         "CHROME_ITEM", "FILE", "WEB_ASSET", "API_ENDPOINT", "SCHEDULER", "EXTENSION"}

CALLER = "0b7a5d2e-1c3f-4e5a-9b6c-7d8e9f0a1b21"
TARGET = "0b7a5d2e-1c3f-4e5a-9b6c-7d8e9f0a1b22"
FORM_GROUP = "0b7a5d2e-1c3f-4e5a-9b6c-7d8e9f0a1b23"
WORKFLOW = "0b7a5d2e-1c3f-4e5a-9b6c-7d8e9f0a1b24"
QUERY = "0b7a5d2e-1c3f-4e5a-9b6c-7d8e9f0a1b25"


def run(*args):
    return subprocess.run([sys.executable, MRJUN] + list(args), capture_output=True, text=True)


class EmitReferencesTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.proj = os.path.join(self.tmp, "proj")
        self.assertEqual(0, run("unpack", EMPTY, self.proj).returncode)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def path(self, name):
        return os.path.join(self.proj, name)

    def read(self, name):
        with open(self.path(name), encoding="utf-8") as fh:
            return json.load(fh)

    def write(self, name, data):
        with open(self.path(name), "w", encoding="utf-8") as fh:
            json.dump(data, fh)

    def validate(self, emit=True):
        args = ["validate", "--project", self.proj]
        target = os.path.join(self.tmp, "refs.jsonl")
        if emit:
            args += ["--emit-references", target]
        result = run(*args)
        lines = []
        if emit:
            with open(target, encoding="utf-8") as fh:
                lines = [json.loads(line) for line in fh if line.strip()]
        return result, lines

    @staticmethod
    def has(lines, check, from_kind, from_key, to_kind, to_key, resolved, literal=None):
        for line in lines:
            if (line["check"] == check and line["from"] == {"kind": from_kind, "key": from_key}
                    and line["to"] == {"kind": to_kind, "key": to_key} and line["resolved"] is resolved
                    and (literal is None or line["literal"] is literal)):
                return True
        return False

    # ------------------------------------------------------------------ the report does not change

    def test_the_printed_report_is_the_same_with_the_flag(self):
        plain, _ = self.validate(emit=False)
        flagged, lines = self.validate(emit=True)
        self.assertEqual(plain.stdout, flagged.stdout)
        self.assertEqual(plain.stderr, flagged.stderr)
        self.assertEqual(plain.returncode, flagged.returncode)
        self.assertTrue(lines, "the baseline has references - its left menu links pages")

    def test_every_line_has_the_shape_and_known_kinds(self):
        _, lines = self.validate()
        seen = set()
        for line in lines:
            self.assertEqual({"check", "from", "to", "resolved", "literal"}, set(line))
            self.assertIn(line["from"]["kind"], KINDS)
            self.assertIn(line["to"]["kind"], KINDS)
            self.assertTrue(line["from"]["key"].strip())
            self.assertTrue(line["to"]["key"].strip())
            self.assertIsInstance(line["resolved"], bool)
            self.assertIsInstance(line["literal"], bool)
            key = json.dumps(line, sort_keys=True)
            self.assertNotIn(key, seen, "one reference of one check is written once")
            seen.add(key)
        menu = [line for line in lines if line["from"]["kind"] == "NAV_ENTRY"]
        self.assertTrue(menu and all(line["from"]["key"].startswith("Nct left nav:") for line in menu))

    # ------------------------------------------------------------------ synthetic references

    def test_a_rule_calling_a_crud_and_rules_a_table_opening_a_form_group_a_bpmn_running_a_rule(self):
        rep = self.read("rep-objects.json")
        rep.pop("apiExposures", None)
        rep.setdefault("rules", []).extend([
            {"identifier": CALLER, "name": "Emit Caller", "ruleType": "EXECUTION_RULE", "executor": "GROOVY",
             "contextIdentifiers": [], "rule": {"ruleScriptStr":
                 'service.crud.emit_order.findAll([:])\n'
                 'service.rule("emit target")\n'
                 'service.rule("Nowhere")\n'
                 '// service.rule("Commented Out")\n'
                 'return null'}},
            {"identifier": TARGET, "name": "Emit Target", "ruleType": "EXECUTION_RULE", "executor": "GROOVY",
             "contextIdentifiers": [], "rule": {"ruleScriptStr": "return 1"}},
        ])
        rep.setdefault("queries", []).append({"identifier": QUERY, "name": "crud_emit_order_findAll", "query": "select 1"})
        rep.setdefault("formGroups", []).append({"identifier": FORM_GROUP, "name": "Emit Group", "contextIdentifiers": []})
        rep.setdefault("workflows", []).append({
            "identifier": WORKFLOW, "name": "Emit Flow",
            "bpmnContent": '<bpmn:definitions xmlns:bpmn="x" xmlns:flowable="y"><bpmn:process id="Process_emit">'
                           '<bpmn:serviceTask id="t1" flowable:rule="%s"/>'
                           '<bpmn:callActivity id="c1" calledElement="Process_missing"/></bpmn:process>'
                           '</bpmn:definitions>' % TARGET})
        self.write("rep-objects.json", rep)

        cruds = self.read("dynamic-cruds.json") if os.path.exists(self.path("dynamic-cruds.json")) else {}
        cruds.setdefault("exportVersion", 1)
        source = next((s.get("identifier") for s in rep.get("sources") or [] if s.get("identifier")), QUERY)
        cruds.setdefault("cruds", []).append({"alias": "emit_order", "name": "Emit order", "sourceIdentifier": source,
                                              "methods": [{"methodName": "findAll", "methodType": "SQL",
                                                           "queryIdentifier": QUERY}]})
        self.write("dynamic-cruds.json", cruds)

        branches = self.read("branches.json")
        root = branches[0]["rootContent"]
        page = next(child for child in root.get("children") or [] if child.get("pluginName") == "siteMapPage")
        model = {"createActions": [{"id": "a1", "formGroupIdentifier": FORM_GROUP},
                                   {"id": "a2", "formGroupIdentifier": "0b7a5d2e-0000-4000-8000-000000000000"}]}
        page.setdefault("children", []).append({
            "identifier": "emit-table", "uniqueIdentifier": "0b7a5d2e-1c3f-4e5a-9b6c-7d8e9f0a1b26",
            "name": "Emit table", "pluginName": "crud.table.plugin", "children": [],
            "properties": {"model": {"key": "model", "stringValue": json.dumps(model)}}})
        self.write("branches.json", branches)

        _, lines = self.validate()
        self.assertTrue(self.has(lines, "_check_crud_method_refs", "RULE", CALLER, "CRUD", "emit_order", True, True))
        self.assertTrue(self.has(lines, "_literal_callees", "RULE", CALLER, "RULE", TARGET, True, True),
                        "a name found without case resolves to the rule's identifier")
        self.assertTrue(self.has(lines, "_literal_callees", "RULE", CALLER, "RULE", "Nowhere", False, True),
                        "an unresolved reference keeps the name it used")
        self.assertFalse(any(line["to"]["key"] == "Commented Out" for line in lines), "commented-out code is no reference")
        self.assertTrue(self.has(lines, "cruds.methods.queryIdentifier", "CRUD", "emit_order", "QUERY", QUERY, True, False))
        uid = page["uniqueIdentifier"]
        self.assertTrue(self.has(lines, "_check_table_action_refs", "PAGE", uid, "FORM_GROUP", FORM_GROUP, True, False),
                        "a table's action belongs to the page above it")
        self.assertTrue(self.has(lines, "_check_table_action_refs", "PAGE", uid, "FORM_GROUP",
                                 "0b7a5d2e-0000-4000-8000-000000000000", False))
        self.assertTrue(self.has(lines, "_check_workflow_refs", "WORKFLOW", WORKFLOW, "RULE", TARGET, True, False))
        self.assertTrue(self.has(lines, "_check_callactivity_resolves", "WORKFLOW", WORKFLOW, "WORKFLOW",
                                 "Process_missing", False))


if __name__ == "__main__":
    unittest.main()
