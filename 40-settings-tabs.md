# 40 · Settings — its sections, and tabs of the project's own

> **The terms.** **Settings** is the project's administration screen: a page that holds the plugin
> `project.settings.plugin` — a menu of **sections** on the left, the open one on the right. The platform brings its own
> sections (Project, Layout, Accesses, Localization, …). A **tab** is a section the PROJECT adds: a title in the project's
> languages, an icon, a place in the menu, who sees it, and what it shows — an html component, exactly an
> `nct.html.plugin`'s. A company's own settings screen — rates, contract defaults, a contact sheet, a "how we work" page
> for administrators, a small form over a CRUD — is a tab.
>
> **Scope.** What each platform section configures and where that lives (in the `.mrjun`, or only live); where tabs live
> in the export, a tab's shape, its component, who sees it, the commands that write tabs, what `validate` checks, the MCP
> tools that change them live. **Not here:** building the component itself → [24](24-html-component-studio.md)
> (+ [24a](24a-theming-and-dark-mode.md) before any CSS, [24b](24b-html-composition-and-plugin-tags.md) for `<plugin>`
> tags); a screen for the app's users → a page ([01](01-content-model-and-pages.md)) in the left nav
> ([17](17-left-nav-quick-links.md)); an icon in the header or a popup in the footer → [37](37-header-actions-and-footer-popups.md).

| | |
|---|---|
| Where tabs live | the JSON text `{"tabs": [...]}` of the STRING property `settingsTabs` of the Settings page's OWN `project.settings.plugin` node |
| A tab | `uuid`, `titles`, `icon`, `position`, `html`, `studioModel`, `roleAccess` |
| Its component | `html` + `studioModel` — **exactly** an `nct.html.plugin`'s |
| Its place | `position` — its number in the menu, counted from 1; absent: after everything |
| Who sees it | `roleAccess` — everyone who may open Settings when absent; administrators and authors see every tab |
| Its link | `?settingsSection=<uuid>` on the Settings page opens it |

> **🔧 Tooling.** `settingstab add --title T [--title-loc hy_AM=…] [--icon pe-7s-…] [--position N|end] [--html @file]
> [--studio @file] [--public | --authenticated | --role-group G …]` creates a tab, `set --id …` changes only the options
> given, `rm --id …` removes one with the plugins only its component placed, `list` shows them; `--page P` only when the
> project has more than one Settings page. They refuse what the platform's editor refuses (§4). `validate` checks the list
> and runs every tab's component through the html component checks (§7). Live, after import: MCP
> `nct_ui_list_settings_tabs`, `nct_ui_get_settings_tab`, `nct_ui_save_settings_tab`, `nct_ui_delete_settings_tab` (§8).

---

## 1 · The platform's sections — what is configured where

A reader sees only the sections their role and the project allow; a tab's `position` counts the reader's own menu (§3).
Each row says where the section's data lives — and so whether a build writes it or the owner sets it live.

| Section | Who sees it | What it holds | In the `.mrjun` |
|---|---|---|---|
| **Project** | everyone who opens Settings; the favicon is CHANGED only by members of the **Author** or **Developer** role group (everyone else sees it); its **Import / Export** part administrators and authors only | **Branding**: the favicon. **Import / Export**: the project's Export and Import ([00](00-export-format-and-import.md)) | the favicon: `favicon/` ([00 §8](00-export-format-and-import.md#8-favicon-and-tenant-files)); Export / Import is an action |
| **Layout** | administrators, authors | the layouts pages are made from | yes — the layouts ([01](01-content-model-and-pages.md)) |
| **Accesses** | administrators, authors | which role groups may use which administrative feature | yes — `featureAccesses` in `rep-objects.json` ([00](00-export-format-and-import.md)); gates in rules: [16](16-groovy-service-api.md) |
| **Localization** | everyone who opens Settings | the project's languages | yes — `tenant.json` `locales` / `defaultLocale` ([20](20-localization.md)) |
| **Integrations** | where the execution platform is on | the project's integration services | yes — `integrations.json` ([00](00-export-format-and-import.md)) |
| **Appearance** | everyone who opens Settings | the reader's own skin | no — each user's choice ([24a](24a-theming-and-dark-mode.md)) |
| **Billing** | the project's billing audience | the plan, payments | no — live only |
| **AI** | where AI is on | rebuilds the AI search index | no — an action |
| **Developer** | members of the Author or Developer role group, customer projects | MCP tokens ([28](28-support-mode-over-mcp.md)); Global Resources ([29](29-global-resources.md)); Integrations → Email ([31](31-email-integration-and-mailbox.md)), PubSub ([33](33-pubsub-integration.md)), Messengers ([36](36-messenger-integration.md)); API ([32](32-public-api.md)) | as each doc says — connections with credentials are live only |
| **Extensions**, **Marketplace** | where extensions are on | installed extensions, the market | [39](39-extensions.md) |
| **On-premises** | where it is on | the installer of the project | no — live only ([38](38-onprem-distribution.md)) |
| Template Management, General, Zombie Integrations | the platform's operators | the platform's own | not part of a build |

The first section was two until 2026-12: **Branding** and **Import / Export** are the parts of **Project** now. An old
link `?settingsSection=BRANDING` or `?settingsSection=IMPORT_EXPORT` still opens Project.

## 2 · Where tabs live

On the Settings page's OWN `project.settings.plugin` node — the first one in the page's tree, not in a page under it —
as `properties.settingsTabs` = `{"tabs": [ … ]}` (a STRING property: the JSON text in its `stringValue`). That is the
page's content, so the tabs travel with the page: the archive's "Pages, forms and rules" part, Clone branch, publishing a
branch, an environment's publish. A project with several Settings pages keeps tabs on each of them, apart.

An **extension** carries a tab as an object of its own, never the Settings page ([39 §6d](39-extensions.md)): installed,
the tab gets the field `extension` — the installing extension's mark, addressed to the tab's own `uuid`. Update and
uninstall find the tab by it; editors and `settingstab set` keep it. A tab without it is the author's.

The property's `stringValue`, decoded:

```json
{"tabs": [
  {"uuid": "<uuid>", "titles": {"en_US": "Rates", "ru_RU": "Курсы"}, "icon": "pe-7s-cash", "position": 2,
   "html": "<div class=\"…\">…</div>", "studioModel": {"scripts": [], "libs": [], "docs": [], "css": {"byTheme": {}}},
   "roleAccess": {"publicReadAccess": false, "authenticatedUserAccess": false, "accessors": {},
                  "roleGroupAccessors": {"Finance": {"view": true, "edit": false, "advancedEdit": false}}}}
]}
```

Write it with `settingstab add` — it finds the node, writes the property slot the platform reads (the same slot shape as
every STRING property, [00](00-export-format-and-import.md)) and refuses what the editor refuses. A tab's `<plugin>`
children hang under the same node (§5).

## 3 · A tab

| Field | |
|---|---|
| `uuid` | its identity: the editor, a link (`?settingsSection=<uuid>`) and the MCP tools address it by it; unique among the node's tabs |
| `titles` | `{locale: text}` — the menu's label and the tab's heading; required, 60 characters at most; one per language of the project (a missing one shows another language's) |
| `icon` | a `pe-7s-*` class (`pe-7s-note2` when none), or `fa fa-*` — letters, digits, spaces, `-` and `_` only |
| `position` | its number in the menu, counted from 1 (whole, ≥ 1); absent: after everything |
| `html`, `studioModel` | the component (§5) |
| `roleAccess` | who sees it (§6) |

**A position is the tab's number in the menu.** The tab becomes that item, and the items from there on move down one:
`position: 2` puts it right after the first section. Tabs are placed in the order of their positions, each into the menu
as it stands with the ones before it — so two tabs asking for 3 and 4 are the third and the fourth item; two asking for
the same number stand one after the other, in the order the list keeps them. A reader who sees fewer sections finds the
tab at the same number, or last when their menu is shorter. No `position`: after everything, whatever sections come later
— the right choice for "at the end".

## 4 · What the editor refuses

No title in any language; a title over 60 characters; an icon that is no class (a quote, `<`, …); a position under 1;
fields of the wrong type (a `studioModel` as a JSON string, a position as text); a `<plugin id>` that another tab of the
same Settings screen places as ANOTHER plugin (§5); a component whose documents the studio refuses ([24](24-html-component-studio.md)).
`settingstab` and `nct_ui_save_settings_tab` refuse the same, with the same words.

## 5 · The component

`html` + `studioModel` are **exactly** an `nct.html.plugin`'s ([24](24-html-component-studio.md)) — the same runtime
`ctx`, `<plugin>` tags, `ctx.callRule` / `ctx.callBl`, scripts, libraries, per-theme CSS ([24a](24a-theming-and-dark-mode.md)),
`ctx.t` ([20](20-localization.md)). Where it is drawn decides the rest:

- **Under the tab's title**, as wide as the Settings content. The platform draws the title and the icon — give the
  component no heading of its own.
- **No form around it**: `ctx` has no form data. A component that edits something calls a rule or a business-logic
  method (`ctx.callRule` / `ctx.callBl`) — or places a plugin that edits (`<plugin>`, [24b](24b-html-composition-and-plugin-tags.md)).
- **One node for every tab.** The components of a Settings screen's tabs are drawn on its `project.settings.plugin` node,
  and a `<plugin>` tag's child hangs under that node: give each `<plugin>` an id no other tab uses. One id placing two
  different plugins is refused; the same id placing the same plugin is ONE plugin with one configuration (said as a
  warning). A plugin is made when the tab is first drawn — seed it with `<prop>` inside its tag
  ([24b](24b-html-composition-and-plugin-tags.md)); `settingstab rm` removes the children only the removed tab placed.
- A tab with no html and no studio model shows an empty state.

## 6 · Who sees a tab

`roleAccess` — the access shape pages, quick links and components use ([01](01-content-model-and-pages.md)): absent, or
`publicReadAccess: true` — everyone who may open Settings; `authenticatedUserAccess: true` — every signed-in user who
may open Settings; otherwise the role groups granted `view` in `roleGroupAccessors`. Administrators and authors see every
tab. Only readers who may open the Settings PAGE at all see any tab — the page's own access comes first. The menu leaves a
tab out for a reader who may not see it, and its component answers none of their calls; a link to it
(`?settingsSection=<id>`) opens the section the reader had open last instead.

⚠️ **A tab for a group is not enough — open the Settings page to that group too.** In a project made from the platform's
templates the Settings page is usually seen by the **Author** group (and administrators) alone, so a tab for `Finance`
shows to nobody in Finance until the page is opened to them (`validate` WARNs on such a tab). Check the page's access
(`roleaccess show <the Settings page's identifier>` — take it from `tree`; the page and its `project.settings.plugin`
node may share the name «Settings»), then add the group: `roleaccess set` adds it and keeps the others; live,
`nct_ui_set_page_access` with `roleGroups: {"<Group>": {"view": true}}` patches the same way. Such a reader sees Project
(the project's icon — only members of Author or Developer change it), Localization, Appearance and the tabs granted to
them — never the authors' sections.

```bash
settingstab add --title "Rates" --role-group Finance --html @rates.html
roleaccess set <the Settings page's identifier> --rolegroup "Finance:view"
```

## 7 · Build it

```bash
# a settings screen of the company's own — second in the menu, for everyone who opens Settings, in every language
mrjun.py settingstab add --title "Company" --title-loc ru_RU="Компания" --title-loc hy_AM="Ընկերություն" \
    --icon pe-7s-culture --position 2 --html @company.html --studio @company.studio.json

# a page of rules for the finance group only, at the end of the menu
mrjun.py settingstab add --title "Payment rules" --icon pe-7s-cash --role-group Finance --html @payment-rules.html

# move it to the top; then back to the end
mrjun.py settingstab set --id <uuid> --position 1
mrjun.py settingstab set --id <uuid> --position end

mrjun.py settingstab list
mrjun.py settingstab rm --id <uuid>
```

`validate` checks every list:

- ERROR — a list that is not `{"tabs": [...]}` of objects; a tab without a uuid, or with one another tab of the list has;
  a tab the editor refuses (§4); one `<plugin id>` as two plugins among the tabs; then every tab's component goes through
  the html component checks (scripts, includes, texts).
- WARN — the list on a node of another plugin (nothing reads it there); a title missing a language of the project; a tab
  with nothing to show; a `<plugin id>` placed by two tabs.

## 8 · Live — over MCP

| Tool | |
|---|---|
| `nct_ui_list_settings_tabs` | the tabs in short — id, title, icon, position, who sees it, plugin ids, the length of each part — and the platform's sections in their order |
| `nct_ui_get_settings_tab` | one in full: `about` (place, who sees it, link, its plugins with the uniqueIdentifier `nct_ui_set_plugin_properties` takes, parts, problems) then `tab`, the shape the save takes back; `part` (`html`, `doc:<name>`, `script:<name>`, `css:<theme>`) + `from` read a long part in pieces |
| `nct_ui_save_settings_tab` | creates (no id) or changes only the fields passed — `title` (the default language) / `titles`, `icon`, `position` (a number or `"end"`), `html`, `studioModel`, `accessConfig` `{publicReadAccess, authenticatedUserAccess, roleGroups: {group: {view: true}}}`; `edits` `[{part, find, replace}]` change text inside a part without sending the rest |
| `nct_ui_delete_settings_tab` | deletes one, with the plugins only its component placed |

`page` is needed only when more than one page holds Settings. A plugin a tab places is configured with
`nct_ui_set_plugin_properties` from whatever page the user is on — its uniqueIdentifier comes from
`nct_ui_get_settings_tab`. The tab list itself is never written with `nct_ui_set_plugin_properties` (it refuses
`settingsTabs`; clearing a list that cannot be read is allowed — its tabs are lost then).

## 9 · Gotchas

- ⛔ **Never a list anywhere but the Settings page's own node.** A `settingsTabs` property on another plugin's node, a
  layout or a page node is read by nothing (`validate` warns).
- ⛔ **A tab is not a page.** It is reached only through Settings, by readers who may open Settings. A screen for the
  app's ordinary users is a page in the left nav ([17](17-left-nav-quick-links.md)).
- **The menu counts the reader's sections.** Operators see sections authors do not (Template Management, General, Zombie
  Integrations); a position chosen against the full menu lands one or two items higher for an author. Place a tab by
  the sections every reader of it sees, or leave it at the end.
- **Title, not a heading in the html.** The tab's title is drawn above the component; a second heading inside repeats it.
- **One `<plugin id>` per plugin across ALL tabs** of one Settings screen — they share one node.
- A list that cannot be read in full is drawn as far as it can be and never changed by the platform until it is
  corrected (or cleared): write tabs with `settingstab`, not by hand.
- ⛔ **Never write or copy the `extension` field.** It is the installing extension's; a tab copied with it is still the
  author's (the mark names the other tab's `uuid`), and a new tab never gets one. To make an extension's tab your own,
  use «Forget this extension».
