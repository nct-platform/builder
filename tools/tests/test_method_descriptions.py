"""A dynamic CRUD method's `description` (doc 11 §2 "Method level", §"Standard descriptions").

These checks mirror what the platform does: how it stores a description (line ends, control characters, the edges it
trims - String.strip, which keeps the no-break spaces), its limit of 2000 characters, and the seven texts it gives the
standard methods. The texts are read from doc 11 itself, so the chapter and the toolkit cannot drift apart; if the
platform's texts or rules change, this file changes with them.

Every invisible character below is written as an escape, never typed.

Run:  python3 -m unittest discover -s tools/tests -v
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..")
sys.path.insert(0, TOOLS)

from mrjunkit import core, crud_cmds, validate_cmds  # noqa: E402

MRJUN = os.path.join(TOOLS, "mrjun.py")
EMPTY = os.path.join(TOOLS, "..", "initialtemplates", "empty.mrjun")
DOC11 = os.path.join(TOOLS, "..", "11-business-logic-dynamic-crud.md")


def run(*args):
    return subprocess.run([sys.executable, MRJUN] + list(args), capture_output=True, text=True)


class Recorder:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, message):
        self.errors.append(message)

    def warn(self, message):
        self.warnings.append(message)


def doc11_standard_texts():
    """The rows of doc 11's "Standard descriptions" table: method -> text."""
    with open(DOC11, encoding="utf-8") as fh:
        text = fh.read()
    start = text.index("#### Standard descriptions")
    end = text.index("\n#### ", start + 1) if "\n#### " in text[start + 1:] else len(text)
    rows = {}
    for line in text[start:end].splitlines():
        m = re.match(r"^\| `(\w+)` \| (.+) \|$", line)
        if m:
            rows[m.group(1)] = m.group(2)
    return rows


class StandardTexts(unittest.TestCase):

    def test_the_toolkit_writes_the_seven_texts_of_doc_11(self):
        self.assertEqual(doc11_standard_texts(), crud_cmds.STANDARD_DESCRIPTIONS)
        self.assertEqual(set(crud_cmds.STANDARD_METHODS), set(crud_cmds.STANDARD_DESCRIPTIONS))

    def test_every_text_is_stored_as_written_and_within_the_limit(self):
        for name, text in crud_cmds.STANDARD_DESCRIPTIONS.items():
            self.assertEqual(text, crud_cmds.normalize_description(text), name)
            self.assertLessEqual(len(text), crud_cmds.DESCRIPTION_MAX, name)


class Normalizing(unittest.TestCase):
    norm = staticmethod(crud_cmds.normalize_description)

    def test_line_ends_become_one_newline_and_tabs_stay(self):
        self.assertEqual(self.norm("one\r\ntwo\rthree\tfour"), "one\ntwo\nthree\tfour")

    def test_control_characters_go(self):
        self.assertEqual(self.norm("a\u0007b\u0000c\u007fd\u0085e"), "abcde")

    def test_the_edges_are_trimmed_as_string_strip_trims_them(self):
        self.assertEqual(self.norm(" \t\nwords 　 "), "words")
        self.assertEqual(self.norm(" words "), " words ", "no-break spaces stay")

    def test_blank_is_no_description(self):
        for blank in (None, "", "  ", "\r\n\t"):
            self.assertIsNone(self.norm(blank), repr(blank))


class Commands(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.proj = os.path.join(self.tmp, "proj")
        self.assertEqual(0, run("unpack", EMPTY, self.proj).returncode)
        r = run("source", "add", "--name", "app", "--dbtype", "POSTGRESQL", "--host", "db", "--port", "5432",
                "--db", "app", "--schema", "app", "--user", "app", "--password", "x", "--project", self.proj)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def methods(self, alias):
        with open(os.path.join(self.proj, core.F_CRUDS), encoding="utf-8") as fh:
            cruds = json.load(fh)["cruds"]
        return {m["methodName"]: m for m in next(c for c in cruds if c["alias"] == alias)["methods"]}

    def check(self):
        r = Recorder()
        with open(os.path.join(self.proj, core.F_CRUDS), encoding="utf-8") as f:
            validate_cmds._check_method_descriptions(json.load(f)["cruds"], r)
        return r

    def test_scaffolded_methods_get_the_standard_texts_and_pass_without_a_warning(self):
        r = run("crud", "add", "--alias", "orders", "--name", "Orders", "--source", "app", "--schema", "app",
                "--scaffold-methods", "--project", self.proj)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        methods = self.methods("orders")
        for name, text in crud_cmds.STANDARD_DESCRIPTIONS.items():
            self.assertEqual(text, methods[name]["description"], name)
        self.assertEqual([], self.check().warnings)

    def test_add_method_writes_the_description_and_refuses_a_long_one(self):
        run("crud", "add", "--alias", "orders", "--name", "Orders", "--source", "app", "--schema", "app",
            "--project", self.proj)
        r = run("crud", "add-method", "orders", "--name", "byStatus", "--type", "SQL",
                "--description", "  Finds orders in a status.\r\nTakes status. ", "--project", self.proj)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertEqual("Finds orders in a status.\nTakes status.", self.methods("orders")["byStatus"]["description"])

        r = run("crud", "add-method", "orders", "--name", "tooLong", "--type", "SQL",
                "--description", "x" * (crud_cmds.DESCRIPTION_MAX + 1), "--project", self.proj)
        self.assertNotEqual(0, r.returncode)
        self.assertIn("at most 2000 characters", r.stdout + r.stderr)
        self.assertNotIn("tooLong", self.methods("orders"))

    def test_a_method_without_a_description_is_one_warning_and_a_long_one_an_error(self):
        run("crud", "add", "--alias", "orders", "--name", "Orders", "--source", "app", "--schema", "app",
            "--project", self.proj)
        run("crud", "add-method", "orders", "--name", "bare", "--type", "SQL", "--project", self.proj)
        r = self.check()
        self.assertEqual(1, len(r.warnings), r.warnings)
        self.assertIn("orders.bare has no description", r.warnings[0])
        self.assertEqual([], r.errors)

        path = os.path.join(self.proj, core.F_CRUDS)
        data = json.load(open(path, encoding="utf-8"))
        data["cruds"][0]["methods"][0]["description"] = "y" * (crud_cmds.DESCRIPTION_MAX + 1)
        json.dump(data, open(path, "w", encoding="utf-8"))
        self.assertEqual(1, len(self.check().errors))

    def test_an_export_made_before_descriptions_has_no_error(self):
        cruds = [{"alias": "orders", "methods": [{"methodName": "get", "methodType": "SQL", "script": "select 1"},
                                                 {"methodName": "find", "methodType": "GROOVY", "description": None}]}]
        r = Recorder()
        validate_cmds._check_method_descriptions(cruds, r)
        self.assertEqual([], r.errors)
        self.assertEqual(2, len(r.warnings))


if __name__ == "__main__":
    unittest.main()
