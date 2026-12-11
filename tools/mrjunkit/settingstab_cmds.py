"""Tabs of Settings — the project's own sections of its Settings screen, each one an html component (doc 40).

⚠️ WHERE. A tab is kept on the Settings page's OWN `project.settings.plugin` node — the first one in the page's tree, not
in a page under it — as the JSON text `{"tabs": [...]}` of its STRING property `settingsTabs`. That is the page's content:
a tab travels with the page (branches, the archive's "Pages, forms and rules" part, an environment's publish).

A tab:
  * `uuid` — what the platform's editor, a link (`?settingsSection=<uuid>`) and the MCP tools address it by;
  * `titles` {locale: text} — the menu's label and the tab's heading; required, 60 characters at most;
  * `icon` — a pe-7s-* (or fa fa-*) class; pe-7s-note2 when none;
  * `position` — its number in the menu, counted from 1: the tab becomes that item, the items from there move down one;
    a reader who sees fewer sections finds it at the same number, or last. Absent: after everything, whatever comes later;
  * `html` + `studioModel` — EXACTLY an nct.html.plugin's (doc 24): the same runtime ctx, <plugin> tags, ctx.callRule /
    ctx.callBl, scripts, libraries, per-theme CSS, ctx.t. Drawn under the tab's title, as wide as the Settings content;
    no form around it;
  * `roleAccess` — who sees it; absent: everyone who may open Settings. Administrators and authors see every tab.

The tabs' components are drawn on the Settings node and share its children: one <plugin id> must not be two plugins
among them; the same id placing the same plugin is ONE plugin with one configuration.

Commands:
  settingstab list [--page P]
  settingstab add  --title T [--title-loc hy_AM=…] [--icon pe-7s-…] [--position N|end] [--html H|@file]
                   [--studio JSON|@file] [--public | --authenticated | --role-group G …] [--page P] [--id UUID]
  settingstab set  --id ID (any add option — only what is given changes) [--page P]
  settingstab rm   --id ID [--page P]
`--page` names the page with the Settings screen (identifier, name or unique substring) when the project has more than
one; without it, the one there is.
"""

import copy
import re

from . import core
from .headerfooter_cmds import plugin_tags
from .quicklink_cmds import _resolve_page

# Names are data in the export and in the platform — never rename
PLUGIN = "project.settings.plugin"
PROPERTY = "settingsTabs"
PAGE_PLUGIN = "siteMapPage"
DEFAULT_ICON = "pe-7s-note2"
# The menu is 240 pixels wide
TITLE_LIMIT = 60
# An icon is the class of an icon font, written into a class attribute — these characters only
ICON_RE = re.compile(r"^[A-Za-z0-9 _-]{1,80}$")
TEXT_FIELDS = ("uuid", "icon", "html")


# ---------------------------------------------------------------------------
# the rules — the platform editor's own refusals, shared with `validate`
# ---------------------------------------------------------------------------


def tab_problems(tab):
    """Why the platform's editor (and its MCP tool) would refuse `tab`, or could not read it; [] when it would store it."""
    problems = []
    for field in TEXT_FIELDS:
        if tab.get(field) is not None and not isinstance(tab.get(field), str):
            problems.append("%s must be text, not %s" % (field, type(tab.get(field)).__name__))
    for field in ("titles", "roleAccess"):
        if tab.get(field) is not None and not isinstance(tab.get(field), dict):
            problems.append("%s must be an object, not %s" % (field, type(tab.get(field)).__name__))
    if tab.get("studioModel") is not None and not isinstance(tab.get("studioModel"), dict):
        problems.append("studioModel is a JSON string or another non-object — the platform reads an object")
    position = tab.get("position")
    if position is not None and (isinstance(position, bool) or not isinstance(position, int)):
        problems.append("position must be a whole number, not %r" % (position,))
    if problems:
        return problems
    titles = tab.get("titles") or {}
    if not any(isinstance(v, str) and v.strip() for v in titles.values()):
        problems.append("no title (titles) — it is the menu's label and the tab's heading")
    elif any(isinstance(v, str) and len(v.strip()) > TITLE_LIMIT for v in titles.values()):
        problems.append("a title is %d characters at most — the menu is narrow" % TITLE_LIMIT)
    icon = (tab.get("icon") or "").strip()
    if icon and not ICON_RE.match(icon):
        problems.append("icon %r is not the class of an icon (such as pe-7s-note2 or fa fa-file)" % tab.get("icon"))
    if position is not None and position < 1:
        problems.append("position counts from 1, the top of the menu — not %d" % position)
    return problems


def clash_problems(tab, beside):
    """The <plugin id>s `tab` places as ANOTHER plugin than a tab of `beside` does — refused by the platform: the tabs share
    the Settings node, where one id is one child."""
    ours = plugin_tags(tab)
    problems = []
    for other in beside:
        if other.get("uuid") == tab.get("uuid"):
            continue
        for pid, theirs in plugin_tags(other).items():
            if pid in ours and ours[pid] != theirs:
                problems.append("<plugin id=%r> is %s here and %s in tab %s — the tabs share one node, give it an id of "
                                "its own" % (pid, ours[pid][0], theirs[0], other.get("uuid")))
    return problems


# ---------------------------------------------------------------------------
# where tabs live
# ---------------------------------------------------------------------------


def host_of(project, page):
    """The page's OWN Settings node — the first project.settings.plugin node in its tree, not in a page under it; the
    content it links to when it is linked — or None."""
    queue = list(page.get("children") or [])
    while queue:
        node = queue.pop(0)
        if node.get("pluginName") == PAGE_PLUGIN:
            continue
        if node.get("pluginName") == PLUGIN:
            link = node.get("linkContentIdentifier")
            return (_linked(project, link) if link else None) or node
        queue.extend(node.get("children") or [])
    return None


def _linked(project, unique_identifier):
    tops = [project.root_content] + [vp["content"] for vp in project.branches[0].get("virtualPlugins") or []
                                     if isinstance(vp.get("content"), dict)]
    for top in tops:
        for n, _p, _pt in core.iter_nodes(top):
            if n.get("uniqueIdentifier") == unique_identifier:
                return n
    return None


def settings_pages(project):
    """[(page, its Settings node)] of every page that has a Settings screen of its own, in the tree's order."""
    found = []
    for node, _p, _pt in core.iter_nodes(project.root_content):
        if node.get("pluginName") == PAGE_PLUGIN:
            host = host_of(project, node)
            if host is not None:
                found.append((node, host))
    return found


def read_tabs(node):
    """The tabs kept on `node` — `{"tabs": [...]}`, or a bare array as a hand-written export may hold."""
    data = core.get_inner_json(node, PROPERTY) if node is not None else {}
    tabs = data.get("tabs") if isinstance(data, dict) else data
    return [tab for tab in (tabs or []) if isinstance(tab, dict)]


def _write_tabs(node, tabs):
    core.set_inner_json(node, PROPERTY, {"tabs": tabs})


class _Where:
    """The page with the Settings screen meant, and its Settings node."""

    def __init__(self, project, args):
        if getattr(args, "page", None):
            self.page = _resolve_page(project.root_content, args.page)
            self.node = host_of(project, self.page)
            if self.node is None:
                raise core.ToolError("page %r has no Settings screen (no %s node) — tabs are kept on one (doc 40)"
                                     % (self.page.get("name"), PLUGIN))
            return
        pages = settings_pages(project)
        if not pages:
            raise core.ToolError("no page of the project holds %s — tabs are added to Settings (doc 40)" % PLUGIN)
        if len(pages) > 1:
            raise core.ToolError("%d pages hold Settings: %s — name one with --page (doc 40)" % (
                len(pages), ", ".join("%r" % page.get("name") for page, _n in pages)))
        self.page, self.node = pages[0]


# ---------------------------------------------------------------------------
# commands
# ---------------------------------------------------------------------------


def cmd_list(args):
    p = core.Project(args.project)
    where = _Where(p, args)
    tabs = read_tabs(where.node)
    if not tabs:
        core.out("no tabs added to Settings (page %r)" % where.page.get("name"))
        return 0
    for i, tab in enumerate(tabs):
        title = next((v for v in (tab.get("titles") or {}).values() if v), "")
        place = "at the end" if tab.get("position") is None else "item %s" % tab.get("position")
        access = tab.get("roleAccess") if isinstance(tab.get("roleAccess"), dict) else {}
        groups = sorted(g for g, a in (access.get("roleGroupAccessors") or {}).items()
                        if isinstance(a, dict) and a.get("view"))
        who = ("everyone who opens Settings" if access.get("publicReadAccess") is not False
               else "signed-in users" if access.get("authenticatedUserAccess")
               else "role groups: " + ", ".join(groups) if groups else "authors only")
        core.out("%d. %s  %-14s %s  [%s; %s]" % (i, tab.get("uuid"), tab.get("icon") or DEFAULT_ICON, title, place, who))
    return 0


def cmd_add(args):
    p = core.Project(args.project)
    where = _Where(p, args)
    tabs = read_tabs(where.node)
    tab = {"uuid": args.id or core.new_uuid()}
    if not core.looks_uuid(tab["uuid"]):
        raise core.ToolError("--id must be a uuid, not %r" % tab["uuid"])
    if any(other.get("uuid") == tab["uuid"] for other in tabs):
        raise core.ToolError("there is a tab with id %s already" % tab["uuid"])
    tab["icon"] = DEFAULT_ICON
    _apply(p, args, tab)
    _refuse_problems(tab, tabs)
    tabs.append(tab)
    _write_tabs(where.node, tabs)
    p.mark(core.F_BRANCHES)
    _save(p, "added settings tab %s on page %r" % (tab["uuid"], where.page.get("name")))


def cmd_set(args):
    p = core.Project(args.project)
    where = _Where(p, args)
    tabs = read_tabs(where.node)
    at = _index(tabs, args.id, where)
    tab = copy.deepcopy(tabs[at])
    _apply(p, args, tab)
    _refuse_problems(tab, tabs)
    tabs[at] = tab
    _write_tabs(where.node, tabs)
    p.mark(core.F_BRANCHES)
    _save(p, "updated settings tab %s" % args.id)


def cmd_rm(args):
    p = core.Project(args.project)
    where = _Where(p, args)
    tabs = read_tabs(where.node)
    removed = tabs.pop(_index(tabs, args.id, where))
    _write_tabs(where.node, tabs)
    gone = _remove_children(where.node, removed, tabs)
    p.mark(core.F_BRANCHES)
    _save(p, "removed settings tab %s%s" % (args.id, ", with the plugins only its component placed (%s)" % ", ".join(gone)
                                            if gone else ""))


def _index(tabs, tab_id, where):
    for i, tab in enumerate(tabs):
        if tab.get("uuid") == tab_id:
            return i
    raise core.ToolError("no settings tab with id %r on page %r — `settingstab list` lists them"
                         % (tab_id, where.page.get("name")))


def _remove_children(node, removed, others):
    """Removes the children of `node` that `removed`'s component placed and no other tab's does; their identifiers."""
    ids = set(plugin_tags(removed))
    for other in others:
        ids -= set(plugin_tags(other))
    gone = [child for child in node.get("children") or []
            if child.get("identifier") in ids and not child.get("isBehaviour")]
    if gone:
        node["children"] = [child for child in node.get("children") or [] if child not in gone]
    return [child.get("identifier") for child in gone]


def _apply(project, args, tab):
    """Writes the options given onto `tab`; an option not given leaves its field as it is."""
    if args.title is not None or args.title_loc:
        titles = dict(tab.get("titles") or {})
        if args.title is not None:
            titles[project.default_locale()] = args.title
        for pair in args.title_loc or []:
            if "=" not in pair:
                raise core.ToolError("--title-loc takes LOCALE=TEXT, not %r" % pair)
            locale, text = pair.split("=", 1)
            titles[locale.strip()] = text
        tab["titles"] = {locale: text for locale, text in titles.items() if text and text.strip()}
    if args.icon is not None:
        tab["icon"] = args.icon.strip() or DEFAULT_ICON
    if args.position is not None:
        if args.position.strip().lower() == "end":
            tab.pop("position", None)
        else:
            try:
                tab["position"] = int(args.position)
            except ValueError:
                raise core.ToolError("--position takes a whole number from 1 (1 = the top of the menu) or end, not %r"
                                     % args.position)
    if args.html is not None:
        tab["html"] = core.read_value_arg(args.html)
    if args.studio is not None:
        studio = core.read_json_arg(args.studio)
        if not isinstance(studio, dict):
            raise core.ToolError("--studio must be a JSON object: {libs, docs, scripts, css} (doc 24)")
        tab["studioModel"] = studio
    if args.public:
        tab["roleAccess"] = {"publicReadAccess": True, "authenticatedUserAccess": False, "accessors": {},
                             "roleGroupAccessors": {}}
    elif args.authenticated:
        tab["roleAccess"] = {"publicReadAccess": False, "authenticatedUserAccess": True, "accessors": {},
                             "roleGroupAccessors": {}}
    elif args.role_group:
        tab["roleAccess"] = {"publicReadAccess": False, "authenticatedUserAccess": False, "accessors": {},
                             "roleGroupAccessors": {g: {"view": True, "edit": False, "advancedEdit": False}
                                                    for g in args.role_group}}


def _refuse_problems(tab, tabs):
    problems = tab_problems(tab) + clash_problems(tab, tabs)
    if problems:
        raise core.ToolError("the platform would refuse this settings tab: %s" % "; ".join(problems))


def _save(project, message):
    project.save()
    core.out(message)


def register(sub, add_project):
    """`settingstab list|add|set|rm` (doc 40); `add_project` adds the CLI's own --project option."""
    st = sub.add_parser("settingstab", help="tabs of Settings the project adds, each an html component (doc 40)"
                        ).add_subparsers(dest="sub", metavar="<sub>")

    def common(sp, tab_fields):
        add_project(sp)
        sp.add_argument("--page", help="the page with the Settings screen (identifier, name or unique substring) — only "
                                       "when the project has more than one")
        if tab_fields:
            sp.add_argument("--title", help="the title in the project's default language (the menu's label, the tab's "
                                            "heading)")
            sp.add_argument("--title-loc", action="append", metavar="LOCALE=TEXT", help="a title per locale")
            sp.add_argument("--icon", help="a pe-7s-* class (e.g. pe-7s-note2) or fa fa-*")
            sp.add_argument("--position", help="its number in the menu counted from 1, or end (after everything)")
            sp.add_argument("--html", help="the component's main document, or @file")
            sp.add_argument("--studio", help="the component's studioModel JSON {libs, docs, scripts, css}, or @file")
            who = sp.add_mutually_exclusive_group()
            who.add_argument("--public", action="store_true",
                             help="everyone who may open Settings sees it (the default for a new tab)")
            who.add_argument("--authenticated", action="store_true", help="every signed-in user who may open Settings")
            who.add_argument("--role-group", action="append", metavar="GROUP", help="only these role groups (+ authors)")

    sp = st.add_parser("list", help="the tabs added to Settings, as kept")
    common(sp, False)
    sp.set_defaults(func=cmd_list)
    sp = st.add_parser("add", help="add a tab (at the end of the menu unless --position)")
    common(sp, True)
    sp.add_argument("--id", help="the tab's uuid — to mirror one made live; a new one by default")
    sp.set_defaults(func=cmd_add)
    sp = st.add_parser("set", help="change the options given of one tab")
    common(sp, True)
    sp.add_argument("--id", required=True)
    sp.set_defaults(func=cmd_set)
    sp = st.add_parser("rm", help="remove one tab, with the plugins only its component placed")
    common(sp, False)
    sp.add_argument("--id", required=True)
    sp.set_defaults(func=cmd_rm)
