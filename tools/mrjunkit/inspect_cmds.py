"""Read-only inspection: inspect, tree, find, list, show."""

import json
import os
from collections import Counter

from . import core
from . import dext


# ---------------------------------------------------------------------------
# inspect — counts across every file
# ---------------------------------------------------------------------------


def _files_under(p, folder):
    """How many files the archive holds under `folder`, or None when it has no such folder."""
    top = p.path(folder)
    if not os.path.isdir(top):
        return None
    return sum(len(names) for _base, _dirs, names in os.walk(top))


def _carries_lines(p):
    """What an import of this file offers, part by part — the platform's own rules (doc 00 §"Which parts a file
    carries"), so the Import dialog's "Not in this file" can be read here before anything is uploaded."""
    lines = ["Carries — an import offers these parts; every part it does not carry stays in the target as it is:"]
    for heading, label, importable, count, words in core.archive_parts(p):
        if heading == "!":
            lines.append("  ! %s %s" % (label, words))
            continue
        state = "yes" if importable else "no"
        if importable and count is not None:
            state += " (%d)" % count
        lines.append("  %-13s %-23s %-9s %s" % (heading, label, state, words))
    lines.append("  (a project that is not a REPORT project is offered only: %s)" % core.listed_parts(
        label for _h, label, _n in core.ARCHIVE_PARTS if label not in core.REPORT_ONLY_PARTS))
    return lines


def _rep_count(rep, coll):
    """A collection's count — or "absent": an export that left the key's part out wrote no key, and an import then
    leaves that part of the target as it is, which is not the same as carrying an empty list."""
    if coll not in rep:
        return "absent"
    value = rep.get(coll)
    if value is None:
        return "null (= absent)"
    return str(len(value)) if isinstance(value, list) else "not a list (%s)" % type(value).__name__


def cmd_inspect(args):
    # an unpacked .dext (its manifest carries formatVersion) is an extension package, not a project archive (doc 39)
    if dext.is_dext(args.project):
        core.out("\n".join(dext.inspect_lines(args.project)))
        return
    p = core.Project(args.project)
    # An archive that carries no pages, or no database, is a valid export of its other parts — read it as such.
    absent = p.stand_in_absent_parts()
    root = p.root_content

    plugin_hist = Counter()
    pages = 0
    for node, _parent, _path in core.iter_nodes(root):
        pn = node.get("pluginName")
        plugin_hist[pn] += 1
        if pn == "siteMapPage":
            pages += 1

    rep = p.rep
    rules = rep.get("rules", []) or []
    rules_by_type = Counter(r.get("ruleType") for r in rules)

    contexts = rep.get("contexts", []) or []
    ctx_lines = []
    for c in contexts:
        ctx_lines.append("    %s (alias=%s) crudAliases=%d"
                         % (c.get("name"), c.get("alias"), len(c.get("crudAliases", []) or [])))

    cruds_file = p.cruds_file
    cruds = (cruds_file.data.get("cruds", []) if cruds_file else []) or []
    crud_lines = []
    for c in cruds:
        crud_lines.append("    %s (%s) methods=%d" % (c.get("alias"), c.get("name"),
                                                      len(c.get("methods", []) or [])))

    db = p.db
    schemas = db.get("schemas", []) or []
    schema_lines = []
    for s in schemas:
        schema_lines.append("    %s: %d tables, %d sequences"
                            % (s.get("name"), len(s.get("tables", []) or []),
                               len(s.get("sequences", []) or [])))

    lines = []
    lines.append("Project: %s (%s)" % (p.tenant.get("name"), p.tenant.get("alias")))
    lines.append("Locales: %s" % ", ".join(p.locales()))
    lines.append("")
    lines.extend(_carries_lines(p))
    extension_lines = dext.extensions_lines(p)
    if extension_lines:
        lines.append("")
        lines.extend(extension_lines)
    lines.append("")
    if core.F_BRANCHES in absent:
        lines.append("Content tree: not in this archive (no branches.json) — an import leaves the target's pages, "
                     "its languages and its files as they are")
    else:
        lines.append("Content tree:")
        lines.append("  pages (siteMapPage): %d" % pages)
        lines.append("  total nodes: %d" % sum(plugin_hist.values()))
        lines.append("  pluginName histogram (top 25):")
        for pn, n in plugin_hist.most_common(25):
            lines.append("    %5d  %s" % (n, pn))
    files = [(folder, _files_under(p, folder)) for folder in ("tenant-files", "favicon", "template-files")]
    lines.append("  files: " + ", ".join("%s/ %s" % (folder, "absent" if n is None else "%d file(s)" % n)
                                         for folder, n in files))
    lines.append("")
    lines.append("rep-objects:")
    for coll in core.REP_COLLECTIONS:
        if coll == "apiExposures":
            # A count would read absent, null and [] alike — and only the first two are safe to import.
            lines.append("  %-24s %s" % (coll, core.api_exposures_state(rep)[2]))
            continue
        lines.append("  %-24s %s" % (coll, _rep_count(rep, coll)))
    lines.append("  rules by type:")
    for t, n in rules_by_type.items():
        lines.append("    %-16s %d" % (t, n))
    lines.append("  contexts:")
    lines.extend(ctx_lines or ["    (none)"])
    lines.append("")
    if cruds_file is None:
        lines.append("dynamic cruds: not in this archive (no dynamic-cruds.json)")
    else:
        lines.append("dynamic cruds: %d" % len(cruds))
        lines.extend(crud_lines[:60])
        enums = cruds_file.data.get("enums") if isinstance(cruds_file.data, dict) else None
        lines.append("  enums: %s" % ("absent — an import leaves the target's enumerations as they are"
                                      if enums is None else "%d" % len(enums) if isinstance(enums, list)
                                      else "not a list"))
    lines.append("")
    if core.F_DB_DUMP in absent:
        lines.append("database: no project-db.dump in this archive")
    else:
        lines.append("database (%s):" % db.get("database"))
        lines.extend(schema_lines or ["    (none)"])
    lines.extend(_meta_lines(p))
    core.out("\n".join(lines))


def _meta_lines(p):
    """What project-db-meta.json says (doc 00 §4): the `database` mark the import trusts over any other evidence, the
    donor's prefix and RIMM source, and the re-linking hints it carries whatever parts the archive does."""
    try:
        meta = core.load_json_file(p.path(core.F_DB_META), required=False)
    except core.ToolError as exc:
        return ["  project-db-meta.json: cannot be read (%s)" % exc]
    if meta is None:
        return ["  project-db-meta.json: absent"]
    data = meta.data if isinstance(meta.data, dict) else {}
    if "database" in data:
        mark = "database=%s" % ("true" if data.get("database") is True else "false")
    else:
        mark = "no \"database\" mark (an older file: its dump, rimm-data.json or own sources decide)"
    business = data.get("businessSchemas")
    bindings = data.get("integrationSources")
    return ["  project-db-meta.json: %s; schemaPrefix=%s rimmSourceIdentifier=%s; businessSchemas=%s; "
            "integrationSources=%s" % (mark, data.get("schemaPrefix"), data.get("rimmSourceIdentifier"),
                                       ", ".join(business) if isinstance(business, list) and business else "absent",
                                       "%d" % len(bindings) if isinstance(bindings, list) else "absent")]


# ---------------------------------------------------------------------------
# tree — siteMapPage hierarchy
# ---------------------------------------------------------------------------


def cmd_tree(args):
    p = core.Project(args.project)
    root = p.root_content
    start = root
    if args.page:
        start = core.find_node(root, args.page)

    def show(node, depth):
        indent = "  " * depth
        core.out("%s%s  [%s]  <%s>"
                 % (indent, node.get("name") or "?", node.get("pluginName"),
                    node.get("identifier")))
        for c in node.get("children", []) or []:
            show(c, depth + 1)

    if args.all:
        show(start, 0)
    else:
        # only show siteMapPage nodes for a compact site map
        def show_pages(node, depth):
            if node.get("pluginName") == "siteMapPage":
                indent = "  " * depth
                core.out("%s%s  (alias=%s)  <%s>"
                         % (indent, node.get("name") or "?", node.get("alias"),
                            node.get("identifier")))
                depth += 1
            for c in node.get("children", []) or []:
                show_pages(c, depth)
        show_pages(start, 0)


# ---------------------------------------------------------------------------
# find — locate content nodes
# ---------------------------------------------------------------------------


def cmd_find(args):
    p = core.Project(args.project)
    root = p.root_content
    matches = []
    nl = (args.name or "").lower()
    for node, _parent, path in core.iter_nodes(root):
        if args.plugin and node.get("pluginName") != args.plugin:
            continue
        if args.name and nl not in (node.get("name") or "").lower():
            continue
        if args.id and node.get("identifier") != args.id and node.get("uniqueIdentifier") != args.id:
            continue
        matches.append((node, path))
    if not matches:
        core.out("(no matches)")
        return
    for node, path in matches:
        full = "/".join(path + (node.get("name") or "?",))
        core.out("%s\n    plugin=%s identifier=%s"
                 % (full, node.get("pluginName"), node.get("identifier")))
    core.out("\n%d match(es)" % len(matches))


# ---------------------------------------------------------------------------
# list <kind>
# ---------------------------------------------------------------------------

_LIST_REP = {
    "rules": ("rules", "name"),
    "forms": ("forms", "name"),
    "formgroups": ("formGroups", "name"),
    "contexts": ("contexts", "name"),
    "queries": ("queries", "name"),
    "sources": ("sources", "name"),
    "rolegroups": ("roleGroups", "name"),
    "workflows": ("workflows", "name"),
    "settings": ("settings", "name"),
}


def cmd_list(args):
    p = core.Project(args.project)
    kind = args.kind.lower()
    if kind == "pages":
        for node, _parent, path in core.iter_nodes(p.root_content):
            if node.get("pluginName") == "siteMapPage":
                core.out("%-40s alias=%-20s %s"
                         % (node.get("name"), node.get("alias"), node.get("identifier")))
        return
    if kind == "plugins":
        hist = Counter(n.get("pluginName") for n, _p, _pt in core.iter_nodes(p.root_content))
        for pn, n in hist.most_common():
            core.out("%5d  %s" % (n, pn))
        return
    if kind == "cruds":
        cf = p.cruds_file
        cruds = (cf.data.get("cruds", []) if cf else []) or []
        for c in cruds:
            core.out("%-30s %-30s methods=%d"
                     % (c.get("alias"), c.get("name"), len(c.get("methods", []) or [])))
        return
    if kind in ("schemas",):
        for s in p.db.get("schemas", []) or []:
            core.out("%-30s tables=%d sequences=%d"
                     % (s.get("name"), len(s.get("tables", []) or []),
                        len(s.get("sequences", []) or [])))
        return
    if kind == "tables":
        for s in p.db.get("schemas", []) or []:
            for t in s.get("tables", []) or []:
                core.out("%s.%s  (%d cols)" % (s.get("name"), t.get("name"),
                                               len(t.get("columns", []) or [])))
        return
    if kind in _LIST_REP:
        coll, name_field = _LIST_REP[kind]
        for o in p.rep.get(coll, []) or []:
            extra = ""
            if coll == "rules":
                extra = "  type=%s" % o.get("ruleType")
            elif coll == "contexts":
                extra = "  alias=%s" % o.get("alias")
            core.out("%-45s %s%s" % (o.get(name_field), o.get("identifier"), extra))
        return
    raise core.ToolError("unknown list kind: %s" % args.kind)


# ---------------------------------------------------------------------------
# show <kind> <id-or-name>
# ---------------------------------------------------------------------------


def _pp(obj):
    core.out(json.dumps(obj, ensure_ascii=False, indent=2))


def cmd_show(args):
    p = core.Project(args.project)
    kind = args.kind.lower()
    key = args.key
    if kind in ("node", "page"):
        node = core.find_node(p.root_content, key)
        # For readability, replace deep children with a count summary.
        shallow = {k: v for k, v in node.items() if k != "children"}
        shallow["_childCount"] = len(node.get("children", []) or [])
        shallow["_childPlugins"] = [c.get("pluginName") for c in node.get("children", []) or []]
        # decode inner JSON slots for convenience
        for slot in ("settings", "model"):
            inner = core.get_inner_json(node, slot)
            if inner:
                shallow["_%s_decoded" % slot] = inner
        _pp(shallow)
        return
    if kind == "rule":
        _pp(core.resolve_rep(p, "rules", key))
        return
    if kind == "form":
        _pp(core.resolve_rep(p, "forms", key))
        return
    if kind == "formgroup":
        _pp(core.resolve_rep(p, "formGroups", key))
        return
    if kind == "context":
        _pp(core.resolve_context(p, key))
        return
    if kind == "query":
        _pp(core.resolve_rep(p, "queries", key))
        return
    if kind == "source":
        _pp(core.resolve_rep(p, "sources", key))
        return
    if kind == "crud":
        cf = p.cruds_file
        cruds = (cf.data.get("cruds", []) if cf else []) or []
        match = [c for c in cruds if c.get("alias") == key or c.get("name") == key]
        if not match:
            raise core.ToolError("crud not found: %s" % key)
        _pp(match[0])
        return
    raise core.ToolError("unknown show kind: %s" % args.kind)
