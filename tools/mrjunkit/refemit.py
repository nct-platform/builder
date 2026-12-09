"""validate --emit-references: every reference a check resolves, as one JSON line each.

A line is ``{"check": <the check's function>, "from": {"kind", "key"}, "to": {"kind", "key"}, "resolved": bool,
"literal": bool}``. Kinds are the platform's object kinds (RULE, CRUD, PAGE, ...); keys are the keys the platform's
object graph gives those objects:

- a rep-object (rule, query, context, form, form group, workflow, scheduler, data source) - its ``identifier``;
- a CRUD, a mail or PDF template - its alias; a role group, an enum - its name;
- a page - its ``uniqueIdentifier``; a content node inside a page belongs to the nearest page above it (a page is
  every ``siteMapPage`` node, the root included);
- a header or footer item - ``header:<uuid>`` / ``footer:<uuid>``; an item of the left menu - ``Nct left nav:<uuid>``.

A resolved reference names its target by that key; an unresolved one names it by what the reference says (the
identifier or the name it could not find). ``literal`` - the reference was read from a string in code (Groovy, JS,
SQL), not from a structural field. Written only when the flag is given: without it nothing here runs and the output
of validate is the same as ever. Only the first branch is read (as every validate check does).
"""

import json

_SINK = None
_SEEN = None


def start(path):
    """Opens the file the references go to (replacing it)."""
    global _SINK, _SEEN
    _SINK = open(path, "w", encoding="utf-8")
    _SEEN = set()


def stop():
    global _SINK, _SEEN
    if _SINK is not None:
        _SINK.close()
    _SINK = None
    _SEEN = None


def active():
    return _SINK is not None


def emit(check, from_kind, from_key, to_kind, to_key, resolved, literal=False):
    """One reference; the same one from the same check again is written once. Blank keys are skipped."""
    if _SINK is None:
        return
    if not _text(from_key) or not _text(to_key):
        return
    line = (check, from_kind, str(from_key), to_kind, str(to_key), bool(resolved), bool(literal))
    if line in _SEEN:
        return
    _SEEN.add(line)
    _SINK.write(json.dumps({"check": check, "from": {"kind": from_kind, "key": str(from_key)},
                            "to": {"kind": to_kind, "key": str(to_key)},
                            "resolved": bool(resolved), "literal": bool(literal)},
                           ensure_ascii=False, sort_keys=True) + "\n")


def _text(value):
    return isinstance(value, str) and value.strip() != "" and value != "null"


def page_owners(root):
    """{id(node): uniqueIdentifier of its page} for every node of the branch: a page owns itself and every node below
    it up to the next page."""
    owners = {}

    def walk(node, page_uid):
        if not isinstance(node, dict):
            return
        if node.get("pluginName") == "siteMapPage" and node.get("uniqueIdentifier"):
            page_uid = node.get("uniqueIdentifier")
        if page_uid:
            owners[id(node)] = page_uid
        for child in node.get("children") or []:
            walk(child, page_uid)

    if root is not None:
        walk(root, None)
    return owners


def pages_by_key(root):
    """{identifier or uniqueIdentifier: uniqueIdentifier} of every page of the branch."""
    found = {}

    def walk(node):
        if not isinstance(node, dict):
            return
        if node.get("pluginName") == "siteMapPage" and node.get("uniqueIdentifier"):
            uid = node.get("uniqueIdentifier")
            found[uid] = uid
            if node.get("identifier"):
                found.setdefault(node.get("identifier"), uid)
        for child in node.get("children") or []:
            walk(child)

    if root is not None:
        walk(root)
    return found
