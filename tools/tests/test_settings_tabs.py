"""Tabs of Settings (doc 40): the toolkit writes a tab exactly where and how the platform reads it — the JSON
`{"tabs": [...]}` of `settingsTabs` on the Settings page's own `project.settings.plugin` node — refuses what the platform's
editor refuses, takes away with a tab the plugins only it placed, and the validator catches what a hand-written list
gets wrong.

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
sys.path.insert(0, TOOLS)

from mrjunkit import core, settingstab_cmds, validate_cmds  # noqa: E402

MRJUN = os.path.join(TOOLS, "mrjun.py")
EMPTY = os.path.join(TOOLS, "..", "initialtemplates", "empty.mrjun")


def run(*args):
    return subprocess.run([sys.executable, MRJUN] + list(args), capture_output=True, text=True)


class Recorder:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, message):
        self.errors.append(message)

    def warn(self, message):
        self.warnings.append(message)


class SettingsTabsTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.proj = os.path.join(self.tmp, "proj")
        self.assertEqual(0, run("unpack", EMPTY, self.proj).returncode)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def st(self, *args):
        return run("settingstab", *args, "--project", self.proj)

    def project(self):
        return core.Project(self.proj)

    def host(self, project=None):
        pages = settingstab_cmds.settings_pages(project or self.project())
        self.assertEqual(1, len(pages), "the empty template has one Settings page")
        return pages[0][1]

    def tabs(self):
        return settingstab_cmds.read_tabs(self.host())

    def validate(self):
        r = Recorder()
        validate_cmds._check_settings_tabs(self.project(), r)
        return r

    def write(self, value):
        p = self.project()
        core.set_inner_json(self.host(p), settingstab_cmds.PROPERTY, value)
        p.mark(core.F_BRANCHES)
        p.save()

    # ------------------------------------------------------------------ the toolkit

    def test_a_tab_is_kept_on_the_settings_node_as_the_platform_reads_it(self):
        res = self.st("add", "--title", "Rates", "--icon", "pe-7s-cash", "--position", "2", "--html", "<p>Today</p>")
        self.assertEqual(0, res.returncode, res.stderr + res.stdout)
        host = self.host()
        self.assertEqual("project.settings.plugin", host["pluginName"])
        stored = json.loads(host["properties"]["settingsTabs"]["stringValue"])
        self.assertEqual(["tabs"], list(stored))
        tab = stored["tabs"][0]
        self.assertTrue(core.looks_uuid(tab["uuid"]))
        self.assertEqual({self.project().default_locale(): "Rates"}, tab["titles"])
        self.assertEqual("pe-7s-cash", tab["icon"])
        self.assertEqual(2, tab["position"])
        self.assertEqual("<p>Today</p>", tab["html"])
        self.assertEqual([], self.validate().errors)

    def test_a_new_tab_without_an_icon_gets_the_default_one_and_goes_last(self):
        self.assertEqual(0, self.st("add", "--title", "Rates").returncode)
        tab = self.tabs()[0]
        self.assertEqual(settingstab_cmds.DEFAULT_ICON, tab["icon"])
        self.assertNotIn("position", tab)

    def test_what_the_editor_refuses_the_toolkit_refuses(self):
        res = self.st("add", "--html", "<p>x</p>")
        self.assertNotEqual(0, res.returncode)
        self.assertIn("no title", res.stderr + res.stdout)
        res = self.st("add", "--title", "x" * 61)
        self.assertIn("60 characters at most", res.stderr + res.stdout)
        res = self.st("add", "--title", "Rates", "--position", "0")
        self.assertIn("counts from 1", res.stderr + res.stdout)
        res = self.st("add", "--title", "Rates", "--icon", 'pe-7s-cash" onclick="x')
        self.assertIn("is not the class of an icon", res.stderr + res.stdout)
        res = self.st("add", "--title", "Rates", "--position", "first")
        self.assertIn("--position takes a whole number", res.stderr + res.stdout)
        self.assertEqual([], self.tabs())

    def test_one_plugin_id_cannot_be_two_plugins_among_the_tabs(self):
        self.assertEqual(0, self.st("add", "--title", "A",
                                    "--html", '<plugin id="x" name="nct.label.plugin"></plugin>').returncode)
        res = self.st("add", "--title", "B", "--html", '<plugin id="x" name="nct.image.plugin"></plugin>')
        self.assertNotEqual(0, res.returncode)
        self.assertIn("the tabs share one node", res.stderr + res.stdout)
        # the same plugin under the same id is one plugin — allowed, and the validator says so
        self.assertEqual(0, self.st("add", "--title", "C",
                                    "--html", '<plugin id="x" name="nct.label.plugin"></plugin>').returncode)
        self.assertTrue(any("placed by 2 tabs" in w for w in self.validate().warnings))

    def test_set_changes_only_what_is_given(self):
        self.st("add", "--title", "Rates", "--position", "3", "--html", "<p>Today</p>")
        tab_id = self.tabs()[0]["uuid"]
        self.assertEqual(0, self.st("set", "--id", tab_id, "--title-loc", "ru_RU=Курсы").returncode)
        tab = self.tabs()[0]
        self.assertEqual("Курсы", tab["titles"]["ru_RU"])
        self.assertEqual(3, tab["position"])
        self.assertEqual("<p>Today</p>", tab["html"])
        self.assertEqual(0, self.st("set", "--id", tab_id, "--position", "end", "--role-group", "Sales").returncode)
        tab = self.tabs()[0]
        self.assertNotIn("position", tab)
        self.assertFalse(tab["roleAccess"]["publicReadAccess"])
        self.assertTrue(tab["roleAccess"]["roleGroupAccessors"]["Sales"]["view"])
        res = self.st("set", "--id", core.new_uuid(), "--title", "x")
        self.assertIn("no settings tab with id", res.stderr + res.stdout)

    def test_a_removed_tab_takes_the_plugins_only_it_placed(self):
        self.st("add", "--title", "Mine", "--html",
                '<plugin id="only" name="nct.label.plugin"></plugin><plugin id="both" name="nct.label.plugin"></plugin>')
        self.st("add", "--title", "Theirs", "--html", '<plugin id="both" name="nct.label.plugin"></plugin>')
        p = self.project()
        host = self.host(p)
        for identifier in ("only", "both"):
            host.setdefault("children", []).append({"id": core.new_uuid(), "uniqueIdentifier": core.new_uuid(),
                                                    "identifier": identifier, "name": identifier,
                                                    "pluginName": "nct.label.plugin", "properties": {}, "children": []})
        p.mark(core.F_BRANCHES)
        p.save()
        mine = next(tab["uuid"] for tab in self.tabs() if tab["titles"].get(p.default_locale()) == "Mine")
        res = self.st("rm", "--id", mine)
        self.assertEqual(0, res.returncode, res.stderr + res.stdout)
        self.assertEqual(["Theirs"], [next(iter(tab["titles"].values())) for tab in self.tabs()])
        self.assertEqual(["both"], [child["identifier"] for child in self.host().get("children") or []])

    def test_list_says_where_each_tab_stands_and_who_sees_it(self):
        self.st("add", "--title", "Rates", "--position", "2")
        self.st("add", "--title", "Contracts", "--role-group", "Legal")
        res = self.st("list")
        self.assertEqual(0, res.returncode)
        self.assertIn("Rates", res.stdout)
        self.assertIn("item 2", res.stdout)
        self.assertIn("role groups: Legal", res.stdout)
        self.assertIn("at the end", res.stdout)

    # ------------------------------------------------------------------ the validator

    def test_a_hand_written_list_that_is_not_one_is_an_error(self):
        self.write({"items": [{"uuid": core.new_uuid(), "titles": {"en_US": "Rates"}}]})
        self.assertTrue(any("is not {\"tabs\": [...]}" in e for e in self.validate().errors))

    def test_a_tab_without_a_uuid_or_a_title_or_with_a_twin_is_an_error(self):
        twin = core.new_uuid()
        self.write({"tabs": [{"titles": {"en_US": "No id"}, "html": "<p>x</p>"},
                             {"uuid": twin, "titles": {"en_US": "A"}, "html": "<p>a</p>"},
                             {"uuid": twin, "titles": {"en_US": "B"}, "html": "<p>b</p>"},
                             {"uuid": core.new_uuid(), "html": "<p>untitled</p>"},
                             {"uuid": core.new_uuid(), "titles": {"en_US": "Bad"}, "position": "2"}]})
        errors = self.validate().errors
        self.assertTrue(any("no uuid" in e for e in errors), errors)
        self.assertTrue(any("another tab of this Settings screen has this uuid" in e for e in errors), errors)
        self.assertTrue(any("no title" in e for e in errors), errors)
        self.assertTrue(any("position must be a whole number" in e for e in errors), errors)

    def test_a_list_on_another_plugin_is_read_by_nothing(self):
        p = self.project()
        page = next(n for n, _a, _b in core.iter_nodes(p.root_content) if n.get("pluginName") == "siteMapPage")
        core.set_inner_json(page, settingstab_cmds.PROPERTY, {"tabs": []})
        p.mark(core.F_BRANCHES)
        p.save()
        self.assertTrue(any("nothing reads it there" in w for w in self.validate().warnings))

    def test_a_tab_for_a_group_the_settings_page_is_not_open_to_is_said(self):
        # the template's Settings page is the Author group's alone, as the platform's templates make it
        self.assertEqual(0, self.st("add", "--title", "Rates", "--role-group", "Finance", "--html", "<p>x</p>").returncode)
        warnings = self.validate().warnings
        self.assertTrue(any("is not open to Finance" in w and "roleaccess set" in w for w in warnings), warnings)

    def test_once_the_settings_page_is_open_to_the_group_nothing_is_said_and_the_authors_keep_it(self):
        self.assertEqual(0, self.st("add", "--title", "Rates", "--role-group", "Finance", "--html", "<p>x</p>").returncode)
        page = settingstab_cmds.settings_pages(self.project())[0][0]
        res = run("roleaccess", "set", page["identifier"], "--rolegroup", "Finance:view", "--project", self.proj)
        self.assertEqual(0, res.returncode, res.stderr + res.stdout)
        self.assertFalse(any("is not open to" in w for w in self.validate().warnings))
        access = settingstab_cmds.settings_pages(self.project())[0][0]["roleAccess"]["roleGroupAccessors"]
        self.assertTrue(access["Author"]["view"], "the group added, the others kept")
        self.assertTrue(access["Finance"]["view"])

    def test_a_tab_for_everyone_who_opens_settings_keeps_nobody_out(self):
        self.assertEqual(0, self.st("add", "--title", "Rates", "--html", "<p>x</p>").returncode)
        self.assertFalse(any("is not open to" in w for w in self.validate().warnings))

    def test_a_tab_with_nothing_to_show_is_said(self):
        self.st("add", "--title", "Empty")
        self.assertTrue(any("shows an empty state" in w for w in self.validate().warnings))


if __name__ == "__main__":
    unittest.main()
