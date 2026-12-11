"""A `.dext` — an extension package (doc 39) — and a project archive's installed extensions (doc 00 §14): what `inspect`
prints of them and what `validate` checks. Read only; standard library only.

A `.dext` is a zip: `manifest.json`, `payload.mrjun` (a PARTIAL export), `graph.json`, `media/…`, and in a restore point
`backup/ledger.json`. Unpacked into a directory (`unpack <file>.dext <dir>`), the directory is recognised by its
`manifest.json` carrying `formatVersion`; its payload is read the way a partial project archive is.
"""

import hashlib
import json
import os
import re
import tempfile
import urllib.parse
import zipfile

from . import core

DEXT_FORMAT = "dokie-extension"
SUPPORTED_FORMAT_VERSION = 1
WEB_ASSETS_FORMAT = "dokie-web-assets-v1"
MANIFEST = "manifest.json"
PAYLOAD = "payload.mrjun"
GRAPH = "graph.json"
BACKUP_LEDGER = "backup/ledger.json"
KINDS = ("EXTENSION", "BACKUP")
REQUIRED_MANIFEST_FIELDS = ("format", "formatVersion", "kind", "extensionId", "version", "name")
# A price is the market's, set only in the platform's organizations console: a package never carries one.
PRICE_FIELDS = ("price", "prices", "pricing", "priceModel")

# The platform's own limits (a package that breaks one is refused before anything is read)
LIMITS = {
    "package_bytes": 45 * 1024 * 1024,
    "unpacked_bytes": 200 * 1024 * 1024,
    "entries": 5000,
    "name_bytes": 255,
    "logo_bytes": 512 * 1024,
    "carousel_bytes": 2 * 1024 * 1024,
    "carousel_count": 8,
}
LOGO = re.compile(r"^media/logo\.(png|jpg|jpeg|webp)$")
CAROUSEL = re.compile(r"^media/carousel/0([1-8])\.(png|jpg|jpeg|webp)$")
STORAGE_ID = re.compile(r"^dext-\d+$")

# What a payload may hold - these names, and files under these folders; the platform refuses any other name
PAYLOAD_MARKER = "extension-payload.json"
PAYLOAD_FORMAT = "dokie-extension-payload"
PAYLOAD_ENTRIES = (PAYLOAD_MARKER, "tenant.json", "branches.json", "branch-metadata.json", "site-chrome.json",
                   "rep-objects.json", "dynamic-cruds.json", "project-db-meta.json", "project-db.dump",
                   "integration-shells.json", "web-assets.json", "settings-tabs.json")
PAYLOAD_PREFIXES = ("template-files/mail-templates/", "template-files/pdf-templates/", "tenant-files/")
# The tabs of Settings a package carries (doc 39 §6d)
SETTINGS_TABS = "settings-tabs.json"
# What a payload never carries (doc 39 §3): processes, their history and audits, integrations with their tokens, RIMM
# data, the favicon, a second database's dump, the project's own installed extensions
NEVER_ENTRIES = ("processes.json", "process-audit-logs.json", "data-audit-logs.json", "workflow-history.json",
                 "integrations.json", "rimm-data.json", "extensions.json")
NEVER_PREFIXES = ("favicon/", "project-db-", "extension-packages/")
NEVER_WHY = {
    "processes.json": "an extension never carries processes, their history or audits",
    "process-audit-logs.json": "an extension never carries processes, their history or audits",
    "data-audit-logs.json": "an extension never carries processes, their history or audits",
    "workflow-history.json": "an extension never carries processes, their history or audits",
    "integrations.json": "an extension never carries configured integrations — only their shells",
    "rimm-data.json": "an extension never carries RIMM data",
    "extensions.json": "an extension never carries the project's installed extensions",
    "favicon/": "an extension never carries the favicon",
    "project-db-": "an extension carries one database dump, project-db.dump",
    "extension-packages/": "an extension never carries other extensions' packages",
}
# A project's files the platform keeps for its own services (version-tag snapshots, exports waiting to be fetched,
# staged dumps, mail attachments): a package file there is refused - the install would plant a snapshot or a dump the
# project later restores. The same rule as the storage's own, compared folded and once percent-decoded.
PRIVATE_TENANT_PATH = re.compile(r"^(?:(?:exports|tags|staging|mailbox)(?:/.*)?|project-db(?:-[^/]*)?\.dump)$",
                                 re.DOTALL)
# graph.json (format 1): node ids, roles, and the roles whose objects ARE in the payload (they alone carry an entry)
GRAPH_VERSION = 1
NODE_ID = re.compile(r"^n[1-9][0-9]{0,8}$")
GRAPH_ROLES = ("SELECTED", "PLACEHOLDER", "CARRIER", "NOT_INCLUDED", "EXTERNAL", "LOCKED")
IN_PAYLOAD = ("SELECTED", "PLACEHOLDER", "CARRIER")
SYSTEM_MAIL_ALIASES = ("userRegistration", "passwordRecover", "companyInvitation", "eventReminder")
SECRET_FIELDS = ("serviceToken", "password", "secret", "clientSecret", "apiKey", "apiSecret", "accessToken",
                 "refreshToken", "privateKey", "webhookSecret", "botToken", "appSecret", "signingSecret")
CODE_FIELDS = ("rule", "script", "html")

CARRIED_WHOLE = "WHOLE"
CARRIED_REFERENCE = "REFERENCE"
SOURCES = ("MARKET", "UPLOAD", "BUILT_IN")
UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+([-+][0-9A-Za-z.+-]+)?$")


# ---------------------------------------------------------------------------
# recognising and reading a package
# ---------------------------------------------------------------------------


def is_dext(directory):
    """True for an unpacked `.dext`: a `manifest.json` that carries `formatVersion`."""
    path = os.path.join(directory, MANIFEST)
    if not os.path.isfile(path):
        return False
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and "formatVersion" in data


def _json(path):
    """(data, None) or (None, why) — a missing file is (None, None)."""
    if not os.path.isfile(path):
        return None, None
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh), None
    except (OSError, ValueError) as exc:
        return None, str(exc)


def image_type(head):
    """The picture's type by the signature of its first bytes: png, jpeg, webp, svg — or None."""
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    text = head.lstrip()[:64].lower()
    if text.startswith(b"<svg") or text.startswith(b"<?xml"):
        return "svg"
    return None


def _entries(directory):
    """Every file of the unpacked package, relative, with its size — symbolic links reported apart."""
    files, links = [], []
    for base, dirs, names in os.walk(directory):
        for name in dirs + names:
            full = os.path.join(base, name)
            rel = os.path.relpath(full, directory).replace(os.sep, "/")
            if os.path.islink(full):
                links.append(rel)
        for name in names:
            full = os.path.join(base, name)
            if os.path.islink(full):
                continue
            rel = os.path.relpath(full, directory).replace(os.sep, "/")
            files.append((rel, os.path.getsize(full)))
    files.sort()
    return files, links


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


class Payload:
    """`payload.mrjun` unpacked into a temporary folder, removed on exit — read as a partial project archive."""

    def __init__(self, directory):
        self.archive = os.path.join(directory, PAYLOAD)
        self._tmp = None
        self.path = None

    def __enter__(self):
        if not os.path.isfile(self.archive):
            return self
        if not zipfile.is_zipfile(self.archive):
            raise core.ToolError("%s is not a zip" % PAYLOAD)
        self._tmp = tempfile.TemporaryDirectory(prefix="dext-payload-")
        root = os.path.realpath(self._tmp.name)
        with zipfile.ZipFile(self.archive) as zf:
            for member in zf.namelist():
                target = os.path.realpath(os.path.join(root, member))
                if not target.startswith(root + os.sep) and target != root:
                    raise core.ToolError("unsafe path in %s: %s" % (PAYLOAD, member))
            zf.extractall(root)
        self.path = root
        return self

    def __exit__(self, *exc):
        if self._tmp is not None:
            self._tmp.cleanup()
        return False


def package_facts(directory):
    """What the payload's own files do not say and its manifest does: the data sources a package reads through and asks
    the target for. Handed to the usual checks, it also tells them they read a PART of a project - an extension has no
    management console and no front door, and its endpoints are added to the target's, never put in their place."""
    manifest, _why = _json(os.path.join(directory, MANIFEST))
    requires = manifest.get("requires") if isinstance(manifest, dict) else None
    sources = requires.get("dataSources") if isinstance(requires, dict) else None
    return {"sources": {s.get("identifier") for s in sources or [] if isinstance(s, dict) and s.get("identifier")}}


def private_tenant_file(path):
    """Whether a payload file `tenant-files/<path>` lies in a folder the platform keeps for its own services
    (PRIVATE_TENANT_PATH) - as written and once percent-decoded; a `..` segment counts as private."""
    for candidate in (path, _percent_decoded(path)):
        normal = "/".join(seg for seg in candidate.strip().replace("\\", "/").split("/") if seg and seg != ".")
        if ".." in normal.split("/") or PRIVATE_TENANT_PATH.match(normal.upper().lower()):
            return True
    return False


def _percent_decoded(path):
    try:
        return urllib.parse.unquote(path, errors="strict")
    except UnicodeDecodeError:
        return path


def _localized(texts):
    if not isinstance(texts, dict) or not texts:
        return ""
    english = texts.get("en")
    return english if english else next((v for v in texts.values() if v), "")


# ---------------------------------------------------------------------------
# inspect
# ---------------------------------------------------------------------------


def inspect_lines(directory):
    """What `inspect` prints of an unpacked `.dext`: the manifest, the media, a restore point's ledger, the web assets,
    the checksums, then the payload's parts (the usual «Carries») and the graph's counts by kind."""
    manifest, why = _json(os.path.join(directory, MANIFEST))
    manifest = manifest if isinstance(manifest, dict) else {}
    lines = ["Extension package (.dext): %s %s — %s" % (_localized(manifest.get("name")) or "(no name)",
                                                         manifest.get("version"), manifest.get("extensionId"))]
    if why:
        lines.append("  ! manifest.json cannot be read: %s" % why)
    lines.append("  format: %s, formatVersion %s, kind %s" % (manifest.get("format"), manifest.get("formatVersion"),
                                                              manifest.get("kind")))
    if manifest.get("kind") == "BACKUP":
        lines.append("  restore point of: %s" % json.dumps(manifest.get("backupOf"), ensure_ascii=False))
    names = manifest.get("name") if isinstance(manifest.get("name"), dict) else {}
    lines.append("  name by language: %s" % (", ".join("%s=%s" % kv for kv in sorted(names.items())) or "(none)"))
    requires = manifest.get("requires") if isinstance(manifest.get("requires"), dict) else {}
    lines.append("  requires: capabilities %s; extensions %d; integrations %d; layouts %d" % (
        ", ".join(requires.get("capabilities") or []) or "none", len(requires.get("extensions") or []),
        len(requires.get("integrations") or []), len(requires.get("layouts") or [])))
    contents = manifest.get("contents") if isinstance(manifest.get("contents"), dict) else {}
    chrome = contents.get("chrome") if isinstance(contents.get("chrome"), list) else []
    lines.append("  header actions and footer panels: %d" % len(chrome))
    lines.append("  price: none in a package (the market's, set in the organizations console)")
    files, _links = _entries(directory)
    media = [(rel, size) for rel, size in files if rel.startswith("media/")]
    lines.append("  media: %s" % ("none" if not media else ""))
    for rel, size in media:
        with open(os.path.join(directory, rel), "rb") as fh:
            kind = image_type(fh.read(64)) or "unknown"
        lines.append("    %s  %d bytes  %s" % (rel, size, kind))
    if manifest.get("kind") == "BACKUP":
        ledger, why = _json(os.path.join(directory, BACKUP_LEDGER))
        if why:
            lines.append("  ! backup/ledger.json cannot be read: %s" % why)
        elif ledger is None:
            lines.append("  backup/ledger.json: absent")
        else:
            rows = ledger.get("objects") if isinstance(ledger, dict) else None
            lines.append("  backup/ledger.json: %s object row(s)" % (len(rows) if isinstance(rows, list) else "?"))
    lines.extend(_checksum_lines(directory, manifest))
    with Payload(directory) as payload:
        if payload.path is None:
            lines.append("  payload.mrjun: absent")
        else:
            web, why = _json(os.path.join(payload.path, "web-assets.json"))
            if web is not None or why:
                lines.append("  web-assets.json: %s" % (("cannot be read: " + why) if why else "format %s, storageId %s"
                                                        % (web.get("format"), web.get("storageId"))
                                                        if isinstance(web, dict) else "not an object"))
            lines.append("")
            lines.append("Payload (payload.mrjun, a partial export):")
            project = core.Project(payload.path)
            for heading, label, importable, count, words in core.archive_parts(project):
                if heading == "!":
                    lines.append("  ! %s %s" % (label, words))
                    continue
                state = "yes" if importable else "no"
                if importable and count is not None:
                    state += " (%d)" % count
                lines.append("  %-13s %-23s %-9s %s" % (heading, label, state, words))
    graph, why = _json(os.path.join(directory, GRAPH))
    if why:
        lines.append("  ! graph.json cannot be read: %s" % why)
    elif isinstance(graph, dict):
        counts = {}
        for node in graph.get("nodes") or []:
            kind = node.get("kind") if isinstance(node, dict) else None
            ref = node.get("ref") if isinstance(node, dict) and isinstance(node.get("ref"), dict) else {}
            kind = kind or ref.get("kind")
            counts[kind or "?"] = counts.get(kind or "?", 0) + 1
        edges = graph.get("edges") if isinstance(graph.get("edges"), list) else graph.get("references") or []
        lines.append("Graph (graph.json): %d object(s), %d reference(s)%s" % (
            sum(counts.values()), len(edges),
            ": " + ", ".join("%s %d" % kv for kv in sorted(counts.items())) if counts else ""))
    return lines


def _checksums(manifest):
    """{entry: sha256} the manifest declares — whatever its grouping."""
    sums = manifest.get("checksums")
    if isinstance(sums, dict) and isinstance(sums.get("entries"), dict):
        return sums["entries"]
    if isinstance(sums, dict) and isinstance(sums.get("entries"), list):
        return {e.get("name"): e.get("sha256") for e in sums["entries"] if isinstance(e, dict)}
    if isinstance(sums, dict):
        return {k: v for k, v in sums.items() if isinstance(v, str) and len(v) == 64}
    return {}


def _checksum_lines(directory, manifest):
    declared = _checksums(manifest)
    if not declared:
        return ["  checksums: none declared"]
    bad = [name for name, sha in declared.items()
           if not os.path.isfile(os.path.join(directory, name)) or _sha256(os.path.join(directory, name)) != sha]
    return ["  checksums: %d declared, %s" % (len(declared), "all match" if not bad else
                                                "%d do not match: %s" % (len(bad), ", ".join(sorted(bad))))]


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------


def check_package(directory, r, package_bytes=None):
    """The checks of a `.dext` before its payload is validated as a partial archive (doc 39 §2–§3): every finding goes
    to `r.err` / `r.warn`. `package_bytes` - the size of the packed file, when known."""
    manifest, why = _json(os.path.join(directory, MANIFEST))
    if why or not isinstance(manifest, dict):
        r.err("manifest.json cannot be read%s" % (": " + why if why else " (not an object)"))
        return
    for field in REQUIRED_MANIFEST_FIELDS:
        if manifest.get(field) in (None, "", {}):
            r.err("manifest.json has no %r" % field)
    if manifest.get("format") not in (None, DEXT_FORMAT):
        r.err("manifest format is %r, not %r" % (manifest.get("format"), DEXT_FORMAT))
    if manifest.get("formatVersion") != SUPPORTED_FORMAT_VERSION:
        r.err("formatVersion %r is not the supported %d" % (manifest.get("formatVersion"), SUPPORTED_FORMAT_VERSION))
    kind = manifest.get("kind")
    if kind not in KINDS:
        r.err("kind %r is neither EXTENSION nor BACKUP" % kind)
    if kind == "BACKUP":
        if not manifest.get("backupOf"):
            r.err("a BACKUP has no backupOf")
        if not os.path.isfile(os.path.join(directory, BACKUP_LEDGER)):
            r.err("a BACKUP has no backup/ledger.json")
    for field in PRICE_FIELDS:
        if field in manifest:
            r.err("manifest.json carries %r — a package never has a price (the market sets it)" % field)
    extension_id = manifest.get("extensionId")
    if extension_id and not UUID.match(str(extension_id)):
        r.err("extensionId %r is not a UUID" % extension_id)
    version = manifest.get("version")
    if version and not SEMVER.match(str(version)):
        r.err("version %r is not a semantic version" % version)

    files, links = _entries(directory)
    for rel in links:
        r.err("%s is a symbolic link" % rel)
    if package_bytes is not None and package_bytes > LIMITS["package_bytes"]:
        r.err("the package is %d bytes, over the %d limit" % (package_bytes, LIMITS["package_bytes"]))
    if len(files) > LIMITS["entries"]:
        r.err("%d entries, over the %d limit" % (len(files), LIMITS["entries"]))
    unpacked = sum(size for _rel, size in files)
    if unpacked > LIMITS["unpacked_bytes"]:
        r.err("%d bytes unpacked, over the %d limit" % (unpacked, LIMITS["unpacked_bytes"]))
    carousel = 0
    for rel, size in files:
        if len(rel.encode("utf-8")) > LIMITS["name_bytes"]:
            r.err("entry name over %d bytes: %s" % (LIMITS["name_bytes"], rel[:80]))
        if ".." in rel.split("/") or rel.startswith("/"):
            r.err("unsafe entry name: %s" % rel)
        if not rel.startswith("media/"):
            continue
        with open(os.path.join(directory, rel), "rb") as fh:
            kind_of = image_type(fh.read(64))
        if kind_of in (None, "svg"):
            r.err("%s is not a PNG, JPEG or WebP picture%s" % (rel, " (SVG is refused)" if kind_of == "svg" else ""))
        if LOGO.match(rel):
            if size > LIMITS["logo_bytes"]:
                r.err("%s is %d bytes, over the logo's %d" % (rel, size, LIMITS["logo_bytes"]))
        elif CAROUSEL.match(rel):
            carousel += 1
            if size > LIMITS["carousel_bytes"]:
                r.err("%s is %d bytes, over a carousel picture's %d" % (rel, size, LIMITS["carousel_bytes"]))
        else:
            r.err("%s is not media/logo.* or media/carousel/01…08.*" % rel)
    if carousel > LIMITS["carousel_count"]:
        r.err("%d carousel pictures, over %d" % (carousel, LIMITS["carousel_count"]))
    declared = _checksums(manifest)
    for rel, _size in files:
        if rel != MANIFEST and rel not in declared:
            r.err("%s is not listed in the manifest's checksums — the platform refuses the file" % rel)
    for name, sha in declared.items():
        path = os.path.join(directory, name)
        if not os.path.isfile(path):
            r.err("checksums name %s, which the package does not have" % name)
        elif _sha256(path) != sha:
            r.err("the sha256 of %s does not match the manifest's" % name)
    graph, why = _json(os.path.join(directory, GRAPH))
    if why:
        r.err("graph.json cannot be read: %s" % why)
    elif graph is None:
        r.err("no graph.json — the platform refuses a package without its list of objects")
    if not os.path.isfile(os.path.join(directory, PAYLOAD)):
        r.err("no payload.mrjun")
    else:
        _check_marker(directory, manifest, r)


def _check_marker(directory, manifest, r):
    """The payload's first entry is its marker, and the marker names this package (the platform's reader refuses the
    file otherwise): exactly format, formatVersion, extensionId, version and kind - the manifest's."""
    try:
        with zipfile.ZipFile(os.path.join(directory, PAYLOAD)) as zf:
            names = [n for n in zf.namelist() if not n.endswith("/")]
            if not names or names[0] != PAYLOAD_MARKER:
                r.err("%s is not the first entry of payload.mrjun" % PAYLOAD_MARKER)
                if PAYLOAD_MARKER not in names:
                    return
            marker = json.loads(zf.read(PAYLOAD_MARKER))
    except (zipfile.BadZipFile, OSError, ValueError, KeyError) as exc:
        r.err("payload.mrjun: %s cannot be read: %s" % (PAYLOAD_MARKER, exc))
        return
    expected = {"format": PAYLOAD_FORMAT, "formatVersion": SUPPORTED_FORMAT_VERSION,
                "extensionId": manifest.get("extensionId"), "version": manifest.get("version"),
                "kind": manifest.get("kind")}
    if not isinstance(marker, dict) or marker != expected:
        r.err("%s does not match the manifest (it must be exactly %s)" % (PAYLOAD_MARKER,
                                                                          json.dumps(expected, ensure_ascii=False)))


def check_payload(payload_dir, r):
    """What a payload never carries (doc 39 §3) — then the payload goes through the usual checks of a partial archive."""
    said_folders = set()
    for rel in _payload_names(payload_dir):
        if rel in PAYLOAD_ENTRIES or any(rel.startswith(p) and len(rel) > len(p) for p in PAYLOAD_PREFIXES):
            if rel.startswith("tenant-files/") and private_tenant_file(rel[len("tenant-files/"):]):
                r.err("the payload carries %s — a folder the platform keeps for its own services; an extension "
                      "never writes there" % rel)
            continue
        never = rel if rel in NEVER_ENTRIES else next((p for p in NEVER_PREFIXES if rel.startswith(p)), None)
        if never is None:
            r.err("the payload carries %s, which an extension's payload does not have" % rel)
        elif never.endswith("/"):
            if never not in said_folders:
                said_folders.add(never)
                r.err("the payload carries %s — %s" % (never, NEVER_WHY[never]))
        else:
            r.err("the payload carries %s — %s" % (rel, NEVER_WHY[never]))
    rep, why = _json(os.path.join(payload_dir, core.F_REP))
    if why:
        r.err("rep-objects.json of the payload cannot be read: %s" % why)
        rep = None
    if isinstance(rep, dict):
        if rep.get("userRoleGroupAssignments"):
            r.err("the payload carries userRoleGroupAssignments — members never travel")
        if "apiExposures" in rep and rep.get("apiExposures") == []:
            r.err("the payload carries apiExposures: [] — it would delete the target's endpoints")
        for template in rep.get("mailTemplates") or []:
            alias = template.get("alias") if isinstance(template, dict) else None
            if alias in SYSTEM_MAIL_ALIASES:
                r.err("the payload carries the platform's system mail template %r — extensions never replace it" % alias)
    web, why = _json(os.path.join(payload_dir, "web-assets.json"))
    if why:
        r.err("web-assets.json cannot be read: %s" % why)
    elif isinstance(web, dict):
        if web.get("format") != WEB_ASSETS_FORMAT:
            r.err("web-assets.json format is %r, not %r" % (web.get("format"), WEB_ASSETS_FORMAT))
        storage = web.get("storageId")
        if storage is not None and not STORAGE_ID.match(str(storage)):
            r.err("web-assets.json storageId %r is not dext-<n>" % storage)
    check_settings_tabs(payload_dir, r)
    said = set()
    for name in (core.F_REP, core.F_CRUDS, core.F_SITE_CHROME, "integration-shells.json", SETTINGS_TABS):
        data, _why = _json(os.path.join(payload_dir, name))
        _secrets(data, name, r, said)


def check_settings_tabs(payload_dir, r):
    """settings-tabs.json (doc 39 §6d): {"tabs": [{branch, uuid, tab, children}]} - each tab one the Settings editor
    would store (doc 40 §4), the tabs of one branch never one `<plugin id>` as two plugins (they share one node)."""
    path = os.path.join(payload_dir, SETTINGS_TABS)
    if not os.path.exists(path):
        return
    data, why = _json(path)
    if why:
        r.err("%s cannot be read: %s" % (SETTINGS_TABS, why))
        return
    entries = data.get("tabs") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        r.err('%s is not {"tabs": [...]}' % SETTINGS_TABS)
        return
    from . import settingstab_cmds  # the editor's rules, one copy
    beside_by_branch = {}
    for at, entry in enumerate(entries, 1):
        if not isinstance(entry, dict) or not entry.get("branch") or not entry.get("uuid") \
                or not isinstance(entry.get("tab"), dict) or not isinstance(entry.get("children", []), list):
            r.err("%s: entry %d needs branch, uuid, tab and a list of children" % (SETTINGS_TABS, at))
            continue
        tab = entry["tab"]
        label = next((v for v in (tab.get("titles") or {}).values() if isinstance(v, str) and v.strip()), entry["uuid"])
        if tab.get("uuid") not in (None, entry["uuid"]):
            r.err("%s: the tab «%s» has the uuid %s, its entry %s" % (SETTINGS_TABS, label, tab.get("uuid"), entry["uuid"]))
        if "extension" in tab:
            r.err("%s: the tab «%s» carries an extension mark - the install writes its own" % (SETTINGS_TABS, label))
        for problem in settingstab_cmds.tab_problems(tab):
            r.err("%s: the tab «%s» of «%s» is not valid: %s" % (SETTINGS_TABS, label, entry["branch"], problem))
        beside = beside_by_branch.setdefault(entry["branch"], [])
        for problem in settingstab_cmds.clash_problems(dict(tab, uuid=entry["uuid"]), beside):
            r.err("%s: the tab «%s» of «%s»: %s" % (SETTINGS_TABS, label, entry["branch"], problem))
        beside.append(dict(tab, uuid=entry["uuid"]))


def _payload_names(payload_dir):
    """The payload's files, relative, `/`-separated, sorted."""
    names = []
    for base, _dirs, files in os.walk(payload_dir):
        for name in files:
            names.append(os.path.relpath(os.path.join(base, name), payload_dir).replace(os.sep, "/"))
    return sorted(names)


def check_graph(directory, payload_dir, r):
    """graph.json against format 1 and against the payload (what the platform refuses): node ids unique, a known role, an
    entry exactly on the nodes in the payload, every edge between two nodes of the graph - never to nowhere - and every
    node in the payload found where its entry points (else «its list of objects does not match what it carries»)."""
    graph, why = _json(os.path.join(directory, GRAPH))
    if why or graph is None:
        return  # said by check_package
    if not isinstance(graph, dict) or graph.get("graphVersion") != GRAPH_VERSION \
            or not isinstance(graph.get("nodes"), list) or not isinstance(graph.get("edges"), list):
        r.err("graph.json is not a format-%d graph (graphVersion, nodes, edges)" % GRAPH_VERSION)
        return
    ids = set()
    documents = {}
    for index, node in enumerate(graph["nodes"]):
        where = "graph.json nodes[%d]" % index
        if not isinstance(node, dict):
            r.err("%s is not an object" % where)
            continue
        node_id, role = node.get("id"), node.get("role")
        label = "%s (%s %s)" % (where, node.get("kind"), node_id)
        if not isinstance(node_id, str) or not NODE_ID.match(node_id):
            r.err("%s: id %r is not n<number>" % (where, node_id))
        elif node_id in ids:
            r.err("%s: id %s repeats an earlier node's" % (where, node_id))
        else:
            ids.add(node_id)
        if role not in GRAPH_ROLES:
            r.err("%s: role %r is not one of %s" % (label, role, ", ".join(GRAPH_ROLES)))
            continue
        entry = node.get("entry")
        if role not in IN_PAYLOAD:
            if "entry" in node or "fingerprint" in node:
                r.err("%s: a %s object is not in the payload - it has no entry and no fingerprint" % (label, role))
            continue
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            r.err("%s: a %s object has no entry - where in the payload it is" % (label, role))
            continue
        if payload_dir is not None and not _resolves(payload_dir, entry, documents):
            r.err("%s is not in the payload where its entry points (%s %s) - the platform refuses the file: its "
                  "list of objects does not match what it carries" % (label, entry.get("path"),
                                                                     entry.get("pointer") or "(the whole file)"))
    for index, edge in enumerate(graph["edges"]):
        if not isinstance(edge, dict):
            r.err("graph.json edges[%d] is not an object" % index)
            continue
        for end in ("from", "to"):
            if edge.get(end) not in ids:
                r.err("graph.json edges[%d].%s: %r is no node of the graph - a reference to nowhere" % (
                    index, end, edge.get(end)))


def _resolves(payload_dir, entry, documents):
    """Whether the payload holds the entry: the file, and with a JSON pointer, the value it points at."""
    rel = entry["path"]
    if ".." in rel.split("/") or rel.startswith("/"):
        return False
    path = os.path.join(payload_dir, *rel.split("/"))
    pointer = entry.get("pointer") or ""
    if not pointer:
        return os.path.isfile(path)
    if not pointer.startswith("/"):
        return False
    if rel not in documents:
        data, why = _json(path)
        documents[rel] = None if why else data if data is not None else _MISSING
    value = documents[rel]
    if value is None or value is _MISSING:
        return False
    for token in pointer.split("/")[1:]:
        token = token.replace("~1", "/").replace("~0", "~")
        if isinstance(value, dict) and token in value:
            value = value[token]
        elif isinstance(value, list) and token.isdigit() and (token == "0" or not token.startswith("0")) \
                and int(token) < len(value):
            value = value[int(token)]
        else:
            return False
    return True


_MISSING = object()


def _secrets(node, entry, r, said, owner=""):
    if isinstance(node, dict):
        label = str(node.get("name") or node.get("alias") or node.get("identifier") or owner)
        for key, value in node.items():
            if key in CODE_FIELDS:
                continue
            if key in SECRET_FIELDS and isinstance(value, str) and value.strip() and (key, label) not in said:
                said.add((key, label))
                r.err("%s: %r of %s carries a credential — a package never does" % (entry, key, label or "an object"))
            _secrets(value, entry, r, said, label)
    elif isinstance(node, list):
        for item in node:
            _secrets(item, entry, r, said, owner)


# ---------------------------------------------------------------------------
# a project archive's installed extensions (extensions.json, doc 00 §14)
# ---------------------------------------------------------------------------


def _installations(p):
    data, why = _json(p.path(core.F_EXTENSIONS))
    if why:
        return None, "cannot be read: " + why
    if data is None:
        return None, None
    if not isinstance(data, dict) or not isinstance(data.get("installations"), list):
        return None, "is not an object with an installations list"
    return data, None


def extensions_lines(p):
    """`inspect` of a project archive: the installed extensions the file carries, one line each."""
    if not p.carries(core.F_EXTENSIONS):
        return []
    data, why = _installations(p)
    if why:
        return ["Installed extensions: extensions.json %s" % why]
    packages = {pkg.get("sha256") for pkg in data.get("packages") or [] if isinstance(pkg, dict)}
    lines = ["Installed extensions (%d, %s):" % (len(data["installations"]), data.get("format"))]
    for one in data["installations"]:
        if not isinstance(one, dict):
            lines.append("  ? an entry that is not an object")
            continue
        carried = one.get("carried")
        how = "whole" if carried == CARRIED_WHOLE else (
            "by reference — installed again from the market on import" if carried == CARRIED_REFERENCE else carried)
        kinds = {}
        for row in one.get("objects") or []:
            if isinstance(row, dict):
                kinds[row.get("kind")] = kinds.get(row.get("kind"), 0) + 1
        package = one.get("packageSha256")
        lines.append("  %s %s (%s, %s) — %s; objects: %s; package: %s" % (
            _localized(one.get("name")) or one.get("extensionId"), one.get("version"), one.get("source"),
            one.get("status"), how, ", ".join("%s %d" % kv for kv in sorted(kinds.items(), key=str)) or "none",
            "in the file" if package and package in packages else "none" if carried == CARRIED_REFERENCE
            else "MISSING"))
    return lines


def check_extensions(p, r):
    """`validate` of a project archive's extensions.json (doc 00 §14): each installation's line, version, source and
    how it travels; a WHOLE one's objects and package; a REFERENCE one's objects never in the file."""
    if not p.carries(core.F_EXTENSIONS):
        return
    data, why = _installations(p)
    if why:
        r.err("extensions.json %s" % why)
        return
    packages = {pkg.get("sha256") for pkg in data.get("packages") or [] if isinstance(pkg, dict)}
    for index, one in enumerate(data["installations"]):
        if not isinstance(one, dict):
            r.err("extensions.json installations[%d] is not an object" % index)
            continue
        label = "%s %s" % (_localized(one.get("name")) or one.get("extensionId"), one.get("version") or "")
        if not UUID.match(str(one.get("extensionId") or "")):
            r.err("extensions.json: %s — extensionId is not a UUID" % label)
        if not SEMVER.match(str(one.get("version") or "")):
            r.err("extensions.json: %s — version is not a semantic version" % label)
        if one.get("source") not in SOURCES:
            r.err("extensions.json: %s — source %r is not one of %s" % (label, one.get("source"), ", ".join(SOURCES)))
        carried = one.get("carried")
        if carried not in (CARRIED_WHOLE, CARRIED_REFERENCE):
            r.err("extensions.json: %s — carried %r is neither WHOLE nor REFERENCE" % (label, carried))
        elif carried == CARRIED_WHOLE:
            if not one.get("packageSha256") or one.get("packageSha256") not in packages:
                r.warn("extensions.json: %s travels whole without its package — Repair will need the market" % label)
        else:
            if one.get("packageSha256") in packages:
                r.err("extensions.json: %s travels by reference but its package is in the file" % label)
            leaks = _marked(p, one.get("extensionId"))
            if leaks:
                r.err("extensions.json: %s is a paid extension carried by reference, but %d of its object(s) travel in "
                      "the archive (%s)" % (label, len(leaks), ", ".join(leaks[:5])))


def _marked(p, extension_id):
    """Nodes and items of the archive marked as the extension's own (its `extension` mark) - shells excepted."""
    if not extension_id:
        return []
    found = []
    branches, _why = _json(p.path(core.F_BRANCHES))

    def walk(node, path):
        if not isinstance(node, dict):
            return
        props = node.get("properties") if isinstance(node.get("properties"), dict) else {}
        mark = props.get("extension")
        mark = _parse(mark)
        if isinstance(mark, dict) and mark.get("extensionId") == extension_id:
            # a shell the export left around your blocks keeps only the mark (its children are yours)
            others = [k for k in props if k not in ("extension", "extensionTabs")]
            if others:
                found.append(path + "/" + str(node.get("alias") or node.get("pluginName") or "?"))
        for child in node.get("children") or []:
            walk(child, path + "/" + str(node.get("alias") or node.get("pluginName") or ""))

    for branch in branches if isinstance(branches, list) else []:
        if isinstance(branch, dict):
            walk(branch.get("rootContent"), str(branch.get("name") or ""))
    chrome, _why = _json(p.path(core.F_SITE_CHROME))
    for item in (chrome.get("items") if isinstance(chrome, dict) else None) or []:
        mark = _parse(item.get("extension")) if isinstance(item, dict) else None
        if isinstance(mark, dict) and mark.get("extensionId") == extension_id:
            found.append("site-chrome " + str(item.get("uuid") or item.get("name") or "?"))
    return found


def _parse(mark):
    if isinstance(mark, str):
        try:
            return json.loads(mark)
        except ValueError:
            return None
    return mark
