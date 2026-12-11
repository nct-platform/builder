"""An unpacked `.dext` — an extension package (doc 39): `inspect` reads it as a package (manifest, media, checksums,
then its payload as a partial archive), `validate` checks what a package must be and what its payload must never
carry. The package is built here, in a temporary folder, from the bundled baseline — no fixture file in the
repository.

Run:  python3 -m unittest discover -s tools/tests -v
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, "..")
sys.path.insert(0, TOOLS)

from mrjunkit import dext  # noqa: E402

MRJUN = os.path.join(TOOLS, "mrjun.py")
EMPTY = os.path.join(TOOLS, "..", "initialtemplates", "empty.mrjun")
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
EXT = "8b1f2c3d-0000-4000-8000-000000000001"


def run(*args):
    return subprocess.run([sys.executable, MRJUN] + list(args), capture_output=True, text=True)


class Findings:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)


class DextTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.pkg = os.path.join(self.tmp, "pkg")
        os.makedirs(os.path.join(self.pkg, "media"))
        # the payload: a partial export - the baseline's tenant, pages and rep-objects (no endpoint list)
        with zipfile.ZipFile(EMPTY) as base:
            self.payload_entries = {
                "tenant.json": base.read("tenant.json"),
                "branches.json": base.read("branches.json"),
                "branch-metadata.json": base.read("branch-metadata.json"),
            }
            rep = json.loads(base.read("rep-objects.json"))
        rep.pop("apiExposures", None)
        rep["mailTemplates"] = []
        self.rep = rep
        self.manifest = {"format": "dokie-extension", "formatVersion": 1, "kind": "EXTENSION", "extensionId": EXT,
                         "version": "1.0.0", "name": {"en": "CRM Pipeline", "hy": "CRM"}, "requires": {},
                         "contents": {"chrome": [{"kind": "HEADER"}]}}
        self.write_payload()
        self.write_json("graph.json", {"graphVersion": 1, "nodes": [self.node("n1", "PAGE", "branches.json", "/0")],
                                       "edges": []})
        self.write_bytes("media/logo.png", PNG)
        self.write_manifest()

    @staticmethod
    def node(node_id, kind, path=None, pointer="", role="SELECTED"):
        """A graph node; with `path` - in the payload at that entry."""
        found = {"id": node_id, "kind": kind, "key": {"type": "IDENTIFIER", "value": node_id}, "role": role,
                 "selection": "ROOT"}
        if path is not None:
            found["entry"] = {"path": path, "pointer": pointer}
        return found

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_bytes(self, name, data):
        path = os.path.join(self.pkg, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(data)

    def write_json(self, name, data):
        self.write_bytes(name, json.dumps(data).encode("utf-8"))

    def write_manifest(self, checksums=True):
        """The manifest; with `checksums` - the sha256 of every other file of the package as it is now (the platform
        refuses a file whose entries are not all listed)."""
        if checksums:
            entries = {}
            for base, _dirs, names in os.walk(self.pkg):
                for name in names:
                    rel = os.path.relpath(os.path.join(base, name), self.pkg).replace(os.sep, "/")
                    if rel != "manifest.json" and not os.path.islink(os.path.join(base, name)):
                        with open(os.path.join(base, name), "rb") as fh:
                            entries[rel] = hashlib.sha256(fh.read()).hexdigest()
            self.manifest["checksums"] = {"algorithm": "SHA-256", "entries": entries}
        self.write_json("manifest.json", self.manifest)

    def write_payload(self, extra=None, marker=None):
        entries = {"extension-payload.json": json.dumps(marker or {
            "format": "dokie-extension-payload", "formatVersion": 1, "extensionId": self.manifest["extensionId"],
            "version": self.manifest["version"], "kind": self.manifest["kind"]}).encode("utf-8")}
        entries.update(self.payload_entries)
        entries["rep-objects.json"] = json.dumps(self.rep).encode("utf-8")
        entries.update(extra or {})
        with zipfile.ZipFile(os.path.join(self.pkg, "payload.mrjun"), "w") as zf:
            for name, data in entries.items():
                zf.writestr(name, data)

    def package_findings(self):
        found = Findings()
        dext.check_package(self.pkg, found)
        return found

    def payload_findings(self):
        found = Findings()
        with dext.Payload(self.pkg) as payload:
            dext.check_payload(payload.path, found)
        return found

    def graph_findings(self):
        found = Findings()
        with dext.Payload(self.pkg) as payload:
            dext.check_graph(self.pkg, payload.path, found)
        return found

    # ------------------------------------------------------------------ inspect

    def test_inspect_reads_a_package_not_a_project(self):
        self.assertTrue(dext.is_dext(self.pkg))
        out = run("inspect", "--project", self.pkg).stdout
        self.assertIn("Extension package (.dext): CRM Pipeline 1.0.0 — " + EXT, out)
        self.assertIn("kind EXTENSION", out)
        self.assertIn("header actions and footer panels: 1", out)
        self.assertIn("price: none in a package", out)
        self.assertIn("media/logo.png", out)
        self.assertIn("png", out)
        self.assertIn("Payload (payload.mrjun, a partial export):", out)
        self.assertIn("Pages, forms and rules  yes", out)
        self.assertIn("Graph (graph.json): 1 object(s), 0 reference(s): PAGE 1", out)

    def test_a_clean_package_has_no_package_errors(self):
        self.assertEqual([], self.package_findings().errors)
        self.assertEqual([], self.payload_findings().errors)
        self.assertEqual([], self.graph_findings().errors)
        res = run("validate", "--project", self.pkg)
        self.assertIn("validate: extension package pkg", res.stdout)
        self.assertIn("— the payload (payload.mrjun) as a partial archive —", res.stdout)

    # ------------------------------------------------------------------ the package must be a package

    def test_the_manifest_is_complete_and_has_no_price(self):
        del self.manifest["extensionId"]
        self.manifest["formatVersion"] = 2
        self.manifest["kind"] = "THEME"
        self.manifest["price"] = {"model": "MONTHLY"}
        self.write_manifest()
        errors = "\n".join(self.package_findings().errors)
        self.assertIn("has no 'extensionId'", errors)
        self.assertIn("formatVersion 2 is not the supported 1", errors)
        self.assertIn("kind 'THEME' is neither EXTENSION nor BACKUP", errors)
        self.assertIn("carries 'price'", errors)

    def test_a_restore_point_needs_its_origin_and_its_ledger(self):
        self.manifest["kind"] = "BACKUP"
        self.write_manifest()
        errors = "\n".join(self.package_findings().errors)
        self.assertIn("a BACKUP has no backupOf", errors)
        self.assertIn("a BACKUP has no backup/ledger.json", errors)

    def test_pictures_are_png_jpeg_or_webp_within_their_sizes(self):
        self.write_bytes("media/logo.png", b"<svg xmlns='http://www.w3.org/2000/svg'/>")
        self.write_bytes("media/carousel/01.png", PNG + b"\x00" * (2 * 1024 * 1024))
        self.write_bytes("media/banner.png", PNG)
        errors = "\n".join(self.package_findings().errors)
        self.assertIn("media/logo.png is not a PNG, JPEG or WebP picture (SVG is refused)", errors)
        self.assertIn("over a carousel picture's", errors)
        self.assertIn("media/banner.png is not media/logo.* or media/carousel/01…08.*", errors)

    def test_checksums_are_verified(self):
        self.manifest["checksums"]["entries"]["graph.json"] = "0" * 64
        self.write_manifest(checksums=False)
        errors = self.package_findings().errors
        self.assertEqual(["the sha256 of graph.json does not match the manifest's"], errors)

    def test_every_entry_is_listed_in_the_checksums(self):
        del self.manifest["checksums"]["entries"]["payload.mrjun"]
        self.manifest["checksums"]["entries"]["media/carousel/02.png"] = "0" * 64
        self.write_manifest(checksums=False)
        errors = "\n".join(self.package_findings().errors)
        self.assertIn("payload.mrjun is not listed in the manifest's checksums", errors)
        self.assertIn("checksums name media/carousel/02.png, which the package does not have", errors)

    def test_a_package_without_its_graph_is_refused(self):
        os.remove(os.path.join(self.pkg, "graph.json"))
        self.write_manifest()
        self.assertIn("no graph.json — the platform refuses a package without its list of objects",
                      self.package_findings().errors)

    def test_the_payload_marker_comes_first_and_names_this_package(self):
        self.write_payload(marker={"format": "dokie-extension-payload", "formatVersion": 1, "extensionId": EXT,
                                   "version": "0.9.0", "kind": "EXTENSION"})
        self.write_manifest()
        errors = "\n".join(self.package_findings().errors)
        self.assertIn("extension-payload.json does not match the manifest", errors)

    # ------------------------------------------------------------------ the graph against the payload

    def test_every_graph_object_is_in_the_payload_and_every_edge_joins_two_objects(self):
        self.write_json("graph.json", {"graphVersion": 1, "nodes": [
            self.node("n1", "PAGE", "branches.json", "/0"),
            self.node("n2", "RULE", "rep-objects.json", "/rules/9999"),
            self.node("n3", "FILE", "tenant-files/img/logo.png"),
            dict(self.node("n4", "CRUD", "rep-objects.json", "/cruds/0", role="EXTERNAL")),
            self.node("n1", "QUERY", "rep-objects.json", ""),
            self.node("n6", "ROLE_GROUP", role="SELECTED")],
            "edges": [{"from": "n1", "to": "n2", "strength": "HARD", "dynamic": False, "scanner": "JsonFieldReferences"},
                      {"from": "n1", "to": "n9", "strength": "HARD", "dynamic": False, "scanner": "GroovyReferences"}]})
        self.write_manifest()
        errors = "\n".join(self.graph_findings().errors)
        self.assertIn("nodes[1] (RULE n2) is not in the payload where its entry points (rep-objects.json "
                      "/rules/9999)", errors)
        self.assertIn("nodes[2] (FILE n3) is not in the payload where its entry points (tenant-files/img/logo.png "
                      "(the whole file))", errors)
        self.assertIn("nodes[3] (CRUD n4): a EXTERNAL object is not in the payload - it has no entry", errors)
        self.assertIn("nodes[4]: id n1 repeats an earlier node's", errors)
        self.assertIn("nodes[5] (ROLE_GROUP n6): a SELECTED object has no entry", errors)
        self.assertIn("edges[1].to: 'n9' is no node of the graph - a reference to nowhere", errors)
        self.assertNotIn("nodes[0]", errors)
        self.assertNotIn("edges[0]", errors)

    def test_a_symbolic_link_is_refused(self):
        os.symlink(os.path.join(self.pkg, "graph.json"), os.path.join(self.pkg, "media", "carousel-link"))
        self.assertTrue(any("symbolic link" in e for e in self.package_findings().errors))

    # ------------------------------------------------------------------ what a payload never carries

    def test_the_payload_never_carries_processes_members_endpoints_system_mails_or_secrets(self):
        self.rep["userRoleGroupAssignments"] = [{"userEmail": "member@example.invalid"}]
        self.rep["apiExposures"] = []
        self.rep["mailTemplates"] = [{"alias": "passwordRecover", "name": "Password Recovery"}]
        # a credential stored in a shell is refused; code that merely names one is not a stored credential
        stored = "".join(["4", "2", ":", "x"])
        shells = {"messengers": [{"alias": "bot", "botToken": stored}],
                  "pubsub": [{"alias": "queue", "rule": "service.mail.send(context.clientSecret)"}]}
        web = {"format": "dokie-web-assets-v0", "storageId": "files-1"}
        self.write_payload({"processes.json": b'{"processes": []}', "favicon/favicon.ico": b"\x00",
                            "integration-shells.json": json.dumps(shells).encode("utf-8"),
                            "web-assets.json": json.dumps(web).encode("utf-8")})
        errors = "\n".join(self.payload_findings().errors)
        self.assertIn("carries processes.json", errors)
        self.assertIn("carries favicon/", errors)
        self.assertIn("userRoleGroupAssignments", errors)
        self.assertIn("apiExposures: []", errors)
        self.assertIn("system mail template 'passwordRecover'", errors)
        self.assertIn("'botToken' of bot carries a credential", errors)
        self.assertNotIn("clientSecret", errors, "code is not a stored credential")
        self.assertIn("format is 'dokie-web-assets-v0'", errors)
        self.assertIn("storageId 'files-1' is not dext-<n>", errors)

    def test_the_payload_holds_only_what_the_platform_reads(self):
        self.write_payload({"integrations.json": b"[]", "extensions.json": b"{}", "notes.txt": b"x",
                            "project-db-crm.dump": b"d", "tenant-files/img/a.png": PNG,
                            "tenant-files/tags/2026-12-01/project.zip": b"z", "tenant-files/Exports/x.mrjun": b"z",
                            "tenant-files/%73taging/db.dump": b"d", "tenant-files/project-db.dump": b"d"})
        errors = "\n".join(self.payload_findings().errors)
        self.assertIn("carries integrations.json — an extension never carries configured integrations", errors)
        self.assertIn("carries extensions.json — an extension never carries the project's installed extensions",
                      errors)
        self.assertIn("carries notes.txt, which an extension's payload does not have", errors)
        self.assertIn("carries project-db-crm.dump — an extension carries one database dump", errors)
        for private in ("tenant-files/tags/2026-12-01/project.zip", "tenant-files/Exports/x.mrjun",
                        "tenant-files/%73taging/db.dump", "tenant-files/project-db.dump"):
            self.assertIn("carries %s — a folder the platform keeps for its own services" % private, errors)
        self.assertNotIn("tenant-files/img/a.png", errors)

    def test_the_tabs_of_settings_are_ones_the_editor_would_store(self):
        """settings-tabs.json (doc 39 §6d): a clean tab passes; an entry without its uuid, a tab without a title, a tab
        with an extension mark and two tabs of one branch placing one plugin id as two plugins are refused."""
        def entry(uuid, tab):
            return {"branch": "master", "uuid": uuid, "tab": dict(tab, uuid=uuid) if uuid else tab, "children": []}
        clean = {"tabs": [entry("6d1f0c2a-3b4e-4f5a-8c7d-9e0f1a2b3c4d", {"titles": {"en_US": "Rates"}, "position": 2,
                                "html": '<plugin id="rates" name="nct.label.plugin"></plugin>'})]}
        self.write_payload({"settings-tabs.json": json.dumps(clean).encode("utf-8")})
        self.assertEqual([e for e in self.payload_findings().errors if "settings-tabs.json" in e], [])

        broken = {"tabs": [
            {"branch": "master", "tab": {"titles": {"en_US": "Lost"}}, "children": []},
            entry("a1", {"titles": {"en_US": ""}, "html": "<p>x</p>"}),
            entry("b2", {"titles": {"en_US": "Marked"}, "extension": {"extensionId": EXT, "uid": "b2"}}),
            entry("c3", {"titles": {"en_US": "Rates"}, "html": '<plugin id="rates" name="nct.label.plugin"></plugin>'}),
            entry("d4", {"titles": {"en_US": "Images"}, "html": '<plugin id="rates" name="nct.image.plugin"></plugin>'}),
        ]}
        self.write_payload({"settings-tabs.json": json.dumps(broken).encode("utf-8")})
        errors = "\n".join(self.payload_findings().errors)
        self.assertIn("entry 1 needs branch, uuid, tab and a list of children", errors)
        self.assertIn("the tab «a1» of «master» is not valid:", errors)
        self.assertIn("the tab «Marked» carries an extension mark", errors)
        self.assertIn("the tab «Images» of «master»: <plugin id='rates'>", errors)

        self.write_payload({"settings-tabs.json": b"[1, 2]"})
        self.assertIn('settings-tabs.json is not {"tabs": [...]}', "\n".join(self.payload_findings().errors))

    def test_a_payload_is_a_part_of_a_project_not_a_broken_one(self):
        """One page, its endpoint, a query read through a source of the target: the console, the front door and the
        sources a project must have are not asked of a package, and its endpoints are added to the target's. The same
        files as a project's archive are told all of it."""
        branches = json.loads(self.payload_entries["branches.json"])
        root = branches[0]["rootContent"]
        page = next(child for child in root["children"] if child.get("alias") == "profile")
        page.update(alias="orders", name="Orders", id=None)
        root["children"] = [page]
        root.get("properties", {}).pop("Redirect", None)
        branches[0]["virtualPlugins"] = [shared for shared in branches[0]["virtualPlugins"]
                                         if shared.get("name") != "Nct left nav"]  # none of its items is the package's
        self.payload_entries["branches.json"] = json.dumps(branches).encode("utf-8")
        source = "5e6a7440-5268-5e54-95ad-a23419ceeea4"
        self.rep["queries"] = [{"id": None, "identifier": "7a3f2c3d-0000-4000-8000-000000000002", "name": "orders",
                                "query": "select id from orders", "sourceIdentifier": source}]
        self.rep["apiExposures"] = [{"slug": "orders", "name": "Orders", "enabled": False}]
        self.manifest["requires"] = {"dataSources": [{"identifier": source, "name": "app", "carried": False}]}
        self.write_payload()
        self.write_manifest()

        of_a_project = ("BASE pages were REMOVED", "root/Home page has no Redirect", "not in sources[]",
                        "A build leaves this key out", "is not referenced by any quick link")
        res = run("validate", "--project", self.pkg)
        for said in of_a_project:
            self.assertNotIn(said, res.stdout)
        self.assertEqual(0, res.returncode, res.stdout)

        project = os.path.join(self.tmp, "project")
        with zipfile.ZipFile(os.path.join(self.pkg, "payload.mrjun")) as payload:
            payload.extractall(project)
        res = run("validate", "--project", project)
        for said in of_a_project:
            self.assertIn(said, res.stdout)
        self.assertNotEqual(0, res.returncode)

    def test_the_cli_fails_a_package_with_an_error(self):
        self.manifest["price"] = 5
        self.write_manifest()
        res = run("validate", "--project", self.pkg)
        self.assertNotEqual(0, res.returncode)
        self.assertIn("carries 'price'", res.stdout)


if __name__ == "__main__":
    unittest.main()
