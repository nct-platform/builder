"""Vertical tabs (14-plugin-catalog-all.md §1.8): `validate` accepts `orientation`, `side` and `navColumns` with the
values the platform reads, refuses names it cannot read, warns where a value is read differently or means nothing, and
`node add --plugin nct.tab.plugin` still makes a SMALL tab set that carries no new key unless it was given one.

Run:  python3 -m unittest discover -s tools/tests -v
"""

import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from mrjunkit import validate_cmds  # noqa: E402


class Findings:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)


def page_with_tabs(model):
    tab = {"pluginName": "nct.tab.plugin", "identifier": "tabs-1",
           "properties": {"tabModel": {"key": "tabModel", "propertyType": "STRING", "stringValue": json.dumps(model)}}}
    return {"pluginName": "root", "children": [{"pluginName": "siteMapPage", "alias": "profile", "children": [tab]}]}


def check(model):
    found = Findings()
    validate_cmds._check_tab_layout(page_with_tabs(model), found)
    return found


class TabLayoutTest(unittest.TestCase):

    def test_a_horizontal_set_written_before_the_keys_is_never_flagged(self):
        found = check({"items": [], "size": "SMALL"})
        self.assertEqual(([], []), (found.errors, found.warnings))

    def test_a_vertical_set_on_the_right_four_columns_wide_is_accepted(self):
        found = check({"items": [], "size": "SMALL", "orientation": "VERTICAL", "side": "RIGHT", "navColumns": 4})
        self.assertEqual(([], []), (found.errors, found.warnings))

    def test_names_the_platform_cannot_read_are_errors(self):
        found = check({"items": [], "orientation": "SIDEWAYS", "side": "TOP"})
        self.assertEqual(2, len(found.errors))
        self.assertIn("orientation 'SIDEWAYS'", found.errors[0])
        self.assertIn("side 'TOP'", found.errors[1])

    def test_columns_that_are_not_a_number_are_an_error(self):
        found = check({"orientation": "VERTICAL", "navColumns": "four"})
        self.assertIn("navColumns 'four'", found.errors[0])
        self.assertIn("no tabs", found.errors[0])

    def test_columns_out_of_range_and_keys_of_a_horizontal_set_are_warnings(self):
        self.assertIn("navColumns 6", check({"orientation": "VERTICAL", "navColumns": 6}).warnings[0])
        self.assertIn("horizontal tab set", check({"side": "LEFT"}).warnings[0])


if __name__ == "__main__":
    unittest.main()


class Project:
    """What the two id checks read: the root content and the branches with the shared left navigation."""

    package = None  # a project's archive, not a package's payload

    def __init__(self, root, menu=None):
        self.root_content = root
        nav = {"pluginName": "site.kicker.plugin", "properties": {"modelGroups": {
            "key": "modelGroups", "propertyType": "STRING", "stringValue": json.dumps({"pagesModel": menu or []})}}}
        self.branches = [{"name": "master", "virtualPlugins": [{"name": "Nct left nav", "content": nav}]}]


class IdsTest(unittest.TestCase):
    """A tab or a menu entry without its id is refused (David, 2026-12-05, decision 4: A): the platform makes up a new
    tab id at every read - the tab never opens and the first Save deletes its blocks; a menu entry is found by its
    uuid."""

    def test_a_tab_without_an_id_is_an_error_and_one_with_its_content_passes(self):
        content = {"pluginName": "nct.parsis.plugin", "identifier": "t-1"}
        tab = {"pluginName": "nct.tab.plugin", "name": "Tabs", "children": [content], "properties": {"tabModel": {
            "key": "tabModel", "propertyType": "STRING",
            "stringValue": json.dumps({"items": [{"id": "t-1", "name": "One"}, {"name": "Two"}]})}}}
        found = Findings()
        validate_cmds._check_tabs(Project({"pluginName": "root", "children": [tab]}), found)
        self.assertEqual(1, len(found.errors), found.errors)
        self.assertIn("item 2 has no id", found.errors[0])
        self.assertEqual([], found.warnings)

    def test_a_link_outside_every_section_is_shown_to_nobody(self):
        link = {"uuid": "l", "name": "Orders", "linkModel": {"name": "Orders", "internal": True, "identifier": "page-orders"}}
        pages = {"pluginName": "root", "children": [{"pluginName": "siteMapPage", "identifier": "page-orders", "name": "Orders"}]}
        found = Findings()
        validate_cmds._check_quicklinks(Project(pages, [link]), found)
        self.assertEqual(1, len(found.warnings))
        self.assertIn("'Orders' stands outside a section", found.warnings[0])
        found = Findings()
        validate_cmds._check_quicklinks(Project(pages, [{"uuid": "s", "name": "Sales", "children": [link]}]), found)
        self.assertEqual([], found.warnings)

    def test_a_menu_entry_without_a_uuid_is_an_error_at_any_depth(self):
        menu = [{"name": "Sales", "uuid": "u-1", "children": [{"name": "Orders", "children": []}]},
                {"name": "Help", "uuid": "u-3", "children": []}]
        found = Findings()
        validate_cmds._check_menu_uuids(Project({"pluginName": "root"}, menu), found)
        self.assertEqual(1, len(found.errors), found.errors)
        self.assertIn("'Orders' (under 'Sales') has no uuid", found.errors[0])
