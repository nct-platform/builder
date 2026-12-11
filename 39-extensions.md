# 39 · Extensions — a part of a project as a `.dext`, installed into another project by merging

## 1. What an extension is, and when this doc applies

An **extension** is a PART of a project — pages with their subtree and everything they depend on (forms, rules, the
business logic they call, tables, workflows, header actions and footer popups, components) — that an author releases
as a file (`.dext`) or into the platform's **market**. Another project installs it: its objects are **merged into**
that project, next to the project's own, and the platform remembers what each installation owns, so the extension can
later be updated, repaired, restored or uninstalled cleanly.

Read this doc when:

- a PRD says «install the X extension», «a module from the market», «add the CRM pages to this project»;
- a project you support shows objects marked as coming from an extension (a badge «from extension X» in the editors,
  a tab of an extension on one of its pages, an entry in Settings → Extensions);
- you are about to export, move or publish a project that has extensions installed.

An extension is never a project archive: a `.dext` and a `.mrjun` are different files (§9).

## 2. What a `.dext` holds

A `.dext` is a zip with these entries:

| Entry | What it is |
|---|---|
| `manifest.json` | who, what, which version — format `dokie-extension`, `formatVersion` 1 |
| `payload.mrjun` | a PARTIAL export in today's record shapes (see [00](00-export-format-and-import.md) «Export shape»), with `extension-payload.json`, `integration-shells.json` and `web-assets.json` (format `dokie-web-assets-v1`) next to the usual entries |
| `graph.json` | what depends on what inside the package — references and facts, never the objects |
| `media/logo.(png\|jpg\|jpeg\|webp)` | the logo |
| `media/carousel/01…08.(png\|jpg\|jpeg\|webp)` | up to 8 pictures of the market page |
| `backup/ledger.json` | only in a restore point (a package of kind `BACKUP`): what the installation owned |

**The manifest** (names as written in the file): `format`, `formatVersion`, `kind` (`EXTENSION`, or `BACKUP` with
`backupOf` — a restore point installs only into the project it was taken from), `extensionId` (the line — one id for
all versions), `version` (semantic version), localized `name`, `summary`, `description`, `changelog`, `publisher`,
`createdAt`, `source` (the project alias it was exported from, the purpose), `siteTemplate`, `locales`, `requires`
(capabilities, other extensions, integrations, layouts and platform pages the target must have), `credentialsNeeded`, `contents` (what
is inside by kind, `chrome[]` — the header actions and footer panels), `dataTables` (tables that carry rows), `warnings`,
`media`, `checksums`.

⛔ **There is no price in a `.dext`.** A price belongs to the market and is set only in the platform's organizations
console (§6a).

**Limits** (a package that breaks one is refused before anything is read): the file ≤ 45 MiB (below the 50 MiB upload
limit), unpacked ≤ 200 MiB, ≤ 5 000 entries, entry names ≤ 255 bytes, a compression ratio ≤ 100 (checked from 1 MiB),
the manifest ≤ 1 MiB, the graph ≤ 32 MiB. Pictures: PNG, JPEG or WebP (no SVG); the logo ≤ 512 KiB and at least 96 px
on a side; a carousel picture ≤ 2 MiB and at least 640 px wide; no side over 4 096 px.

## 3. What travels and what never

| | Objects |
|---|---|
| **Chosen by the author** | pages (each with its subtree) |
| **Travel because a chosen object needs them** | forms and form groups, rules, contexts, queries, the dynamic CRUDs the pages call and their tables (structure; rows only for tables the author ticks), enumerations, workflows and process groups, shared components, page header actions and footer popups, files the pages use |
| **Offered, unticked by default** | layouts, global header actions and footer popups, schedulers, mail and PDF templates, global resources (scripts, stylesheets, files), integrations, public-API endpoints |
| **Never** | the platform's own pages (`users`, `queries`, `settings` … — every project has them), the favicon, languages, branding, members and their accounts, processes and their history, the rule key-value store, drafts, keys and secrets, AI assistants, the four system mail templates |
| **Must already exist in the target** | integrations it names (it brings only a shell), static CRUDs, other extensions it requires, the platform page its pages stand under (a project that deleted it: the install stops and names it) |

An integration travels as a **shell without credentials** — no host, no password, no token; the install lists it under
«needs setup». A scheduler is installed switched off, global scripts and stylesheets switched off.

A **WebSocket channels endpoint** (doc 32 §3.17) is offered with a page whose script talks on one of its channels —
`ctx.socket.send('x')` or `ctx.socket.on('x')` with the name written as a literal (a name built at run time is not seen,
the platform's `dokie.*` channels belong to no endpoint). A page that SENDS on it is said to need it: left out, the
page's sends are refused `channel_not_declared` in the target. It installs switched off; its card asks only to switch
it on — no key. A channel the target already declares in an endpoint of its own is never declared twice: the package's
endpoint is **not added**, the review says so under «Worth knowing» («… is not added: your endpoint «…» already declares
…»), the pages talk on the target's endpoint, and a removal leaves that endpoint alone. A channel of the package's
endpoint that the target's lacks is named in the same place — add it there, or the pages cannot send on it.

## 4. How an install merges into a project

The install is two steps: an **analysis** that writes nothing (the package is checked, both projects are read, every
package object is matched with the target) and, after the author's **review**, the **install** itself — ordered steps,
each safe to run again; a step that fails stops the install and «Retry» continues from it.

The review is its author's and waits for them for an hour. Starting another analysis meanwhile — another install, an
export, a removal — opens on «Your review of «X» is waiting» with «Open it» and «Discard it…» (asked first): a review is
never closed unseen, and «Upload .dext» is refused while one waits. A check that refuses the package (installed already,
refused by the scan) ends with its reason only — a check is not retried, it is started again.

A **file** (not the market) that brings its own database code — views, functions, triggers — asks a decision in the
review: «Trust its database code» (the extension's name typed exactly) or «Install without its database code»;
«Install» waits until one is taken. A package from the market is trusted as it is - also one uploaded as a file, when it is byte
for byte a published version («From the Marketplace»).

A project **in production** (billed) asks for its name typed before an install, an update, a restore, a repair or a
removal — the review says it changes the project for its people at once; while the project's billing cannot be read,
nothing is installed or removed («try again in a minute»).

**Identity rules**, per object of the package:

| In the target | What happens |
|---|---|
| no object with any of its keys | it is added, keys kept |
| the same object of the same extension | an update (§6) |
| an equal object (same keys, same content) | the target's is used as it is («already in your project») |
| only technical keys taken (a node uid, a page identifier, a menu entry uuid, a file path, the key of a process) | added with those keys made anew — no question |
| a visible key taken by a different object | an **overlap**: the author chooses a way out |

**Ways out of an overlap**: install the incoming one under another name — or beside yours under its own, where names may
repeat (forms, form groups, workflows, contexts) — rename yours, replace yours with it, merge into yours, use yours (don't
install): each kind offers the ones that make sense for it, and the review says why one is not offered. Pages have their
own section (§4a).

- ⛔ The target's CRUD alias is **never** renamed — live process data is keyed by it. An incoming CRUD that collides is
  renamed, with its derived names (`crud_<alias>_<method>`, `RIMM_FILT_<alias>_*`, `<alias> Persist …`).
- The query and the rule kept for a CRUD's method (`crud_<alias>_<method>`) are a part of the CRUD: the review says and asks
  about the CRUD alone, they go where it goes.
- Rules go by name and identifier; tables by schema and table; a workflow by identifier and name. The key of its process
  (`<process id>`) is the engine's: every new diagram has the same one, and the engine calls the last process deployed under
  a key — beside yours of that key the incoming process gets its own, its call activities follow. A workflow that is
  deployed in the author's project is deployed by the install; a draft stays a draft.
- A context of the same name and alias is joined to yours: its CRUDs go into your context, and leave it with the extension.
- A **new name typed** for «under another name» is checked as it is typed: the kind's rule (a page's alias —
  lowercase letters, digits, `-`, `_`; a CRUD's — a letter, then letters, digits, `_`), the platform's own first URL
  segments for a first-level page (`api`, `auth`, `404`, …), and what already takes it — the project, another part of
  the extension, the name chosen for another overlap, and for a CRUD the rule names its alias would generate. «Install»
  waits until every typed name can be used; the install checks again against the project as it is when it starts.
- **References are rewritten** after a rename: Groovy (by its syntax tree), the JS and HTML of components, SQL, BPMN,
  plugin models, navigation, `redirectPage('<project alias>/…')`. Under «install it under another name» the review says
  how many places follow the new name and lists them on «Show»; a place where the old name only appears as text the
  scan cannot tell from a reference is asked one by one («Also replace «old» here?») and rewritten only when ticked. A
  reference computed at run time (a name built from strings) cannot be followed — the review warns about each one
  instead of guessing.
- **Rename yours**: your object gets the new name and every link of the project to it follows (for a page: redirects,
  menu entries, buttons, `redirectPage`); the incoming one takes the name. **Replace yours**: yours is kept, whole, in
  the installation's journal; removing the extension puts it back.
- **The review stays true to the project**: the install reads again what the review relied on — an object of yours
  changed or gone since, or a name taken meanwhile, stops it before anything is written («analyse again», naming the
  object). The database structure the extension brings is checked by the platform's safe door during the analysis — a
  refusal is said in the review, never half-way through the install.
- **Price**: a paid extension installed into a project in production asks «I accept this price»; the price is read
  again when «Install» is pressed — changed since, the install stops («review it again»). An extension sold in the
  market and not offered to this project cannot be installed here, an uploaded `.dext` of it neither.
- After the install: a summary and a setup checklist (integrations to configure, schedulers to switch on, access to
  give).

## 4a. When a page of the extension meets a page of yours

Two pages meet when the target has, in the same branch under the same parent, a page with the same alias. The ways out:

- **Horizontal tabs** (the default) or **vertical tabs** (a column of tabs on the left, 3 of 12 columns wide): your
  page's content and the extension's page become tabs of one tab set in the root content area of YOUR page (with
  several areas — the first one). The tab names come from both pages' titles in every language of the project (when
  they are the same, the extension's name is added to its tab); your content's tab is first and open. The review shows
  the tabs as they will be and lets the author name them in each language, reorder them and choose the area, the side and
  the width; after the install the tabs editor does the same.
- A tab choice that no longer fits your page (its area or its tabs changed) is refused with the reason («Tabs for
  «…»: …») — choose the tab look again; a reinstall after an import puts such a line by its default and lists it to
  check.
- A next extension with the same page adds one more tab to the same tabs.
- Your page already has tabs of its own: by default they go, whole, into the first tab of the new tabs; the second
  choice adds the extension's tab to your tabs.
- A form page gets no tabs. For any page there are also: install the incoming one under another name, rename yours,
  replace yours, don't install. «Replace» is not offered when your page already carries other extensions' content.
- The extension page's own child pages: when it is kept out, made tabs or replaces yours, they go under YOUR page (an
  overlap with one of your child pages is asked the same way); when it goes in under another name, they go under it.
- ⛔ An extension's blocks never land next to yours on one page without tabs.
- ⛔ The mark of the tab set (`extensionTabs`) and the `extension` mark of a tab are written ONLY by the install — never by
  hand, never copied to another page (a next install adds its tab to any tab set that carries `extensionTabs`).

The tabs plugin's own keys (`orientation`, `side`, `navColumns`, phones) — [14](14-plugin-catalog-all.md) and
[14a](14a-plugin-config-reference.md).

## 5. A project that has extensions installed

- **How to tell**: the editors show «from extension X» on a node the extension placed; the tabs editor shows an
  extension's tab; Settings → Extensions lists the installations.
- **The mark**: every node an extension placed is marked — its pages and their plugins, nodes of layouts and shared
  components, html fields, the page's header and footer items, global items, menu entries, its tab on your page and
  the tab's content, its tabs of Settings (§6d) and their plugins. ⛔ A COPY of a marked page or block is yours (a mark
  addressed to another node does not count).
- Editing an installed object is a local change that **the next update replaces**. Put your own blocks in your own
  tab or next to the extension's blocks, never inside them; your block inside an extension's tab stays yours (an
  uninstall leaves the tab with it).
- ⛔ Never delete installed objects by hand — uninstall. After an import or a revert the platform checks the
  installations against the project; «Repair» brings back what is missing, «Forget» ends an installation without
  removing anything.

## 6. Uninstall, restore, update

- **Uninstall** removes what the extension owns. A table the extension made goes by itself only when it is empty and
  nothing of yours uses it; a table with rows stays with them (the review says how many rows) unless you choose to
  remove it and type the extension's name — its rows are kept in the restore point, «Restore» brings them back. A table
  goes with the id sequence only it uses; the extension's views go too. A schema the extension made goes, with its
  data source, once nothing is left in it. Something of the extension you keep (say, a CRUD a rule of yours uses) keeps what it needs: the review shows
  «stays if you keep …» next to such tables, queries and schemas, and a line something staying needs has nothing to choose until that one goes
  («It stays: without it … would not work»).
  What stays by default: tables with their data, integrations you configured, workflows with processes; you are asked about objects you changed since the install and objects
  something of yours uses (kept unless you say otherwise). A paid extension's «keep» covers only tables with data,
  configured integrations and your own pages. Your objects the extension only used are never touched.
- A **restore point** is taken first (before an uninstall and before an update); «Restore…» brings the extension back
  as it was, until the point expires.
- **Update is replacement**: everything the extension placed (by its record and its marks) is replaced by the new
  version, changed or not; your unmarked blocks stay. Before it the review lists «you changed these N objects — they
  will be replaced», and a restore point is taken. What you run stays yours: an endpoint stays on or off with its
  service account, a scheduler stays switched on or off, running as whom it ran, a workflow's running processes go on
  in the version they started in.
- **What the new version no longer has** goes with the update — except what something of yours uses, a table with rows, a workflow with processes,
  and all that those need: they stay as yours, and the review says why. «Also delete …» with the extension's name typed takes such a table
  with its rows, or such a workflow with its processes.
- The uninstall review names how many processes (running and finished) a workflow takes with it; «Restore…» does not bring processes back. A configured
  connection you keep loses the extension's listeners (their rules go with the extension); a listener of yours stays.
- Pages that met yours: with «Replace» your blocks went away and come back on uninstall; with tabs an uninstall takes
  the extension's tab away — tabs that installs made and that keep one tab are removed and its content is again right
  in the page's area, as before the install; your own tabs that got a tab stay yours. An update replaces the tab's
  content; its name, icon and place stay yours. «Repair» and «Restore» put the tab back where it was (no tabs any
  more — they are made again, your content in the first tab).

## 6a. Where the market lives

The market is managed **only from the platform's organizations console** (its Settings → Marketplace): listings, uploads
of `.dext` versions, packages sent for review, descriptions per language, category, tags, pictures, the rules of who may
install and at what price (for everyone, for organizations, for projects of an organization; free, a one-time price,
a monthly price per project or per user, or both), publication, withdrawal, versions.

In a customer project an author searches and installs (Settings → Marketplace), uploads their own `.dext`, and makes
«Export as extension» (Settings → Extensions) — there is no price there for anybody. The platform's two configured
accounts also see «Send to marketplace»: the package goes, without a price, to the console for review - the wizard asks
before it sends, and «Also download the file» keeps a copy. A built file downloads by itself, once, on whichever page you
are when the build ends. An e-mail address written in a rule, an HTML block or a template travels to every project that
installs the extension: the package warns about it (the address shown masked). ⛔ No role or role
group of a customer project or of the projects console gives management of the market. Authors share `.dext` files
between themselves.

An extension the project may no longer install (a rule for it says «No», or no rule lets it) is not found in the
project's marketplace any more. If it is installed, its card in Settings → Extensions has «View in Marketplace»: the
page says «No longer offered to this project — what you installed keeps working» and has no «Install». What is
installed keeps working and can still be removed or restored.

## 6b. Moving a project that has extensions

- **Export / import of a `.mrjun`**: free and uploaded extensions travel whole (the part «Installed extensions»).
  **Paid market extensions travel only by reference** — none of their pages, plugins, rules, nor their tab on your page
  (the tabs stay) is in the file; the data in their tables travels with the database. The import installs them again
  from this platform's market with the same choices where they still apply (the tab back in its place; a new name
  taken meanwhile gets a free one) and bills them in the new project at the CURRENT price. An overlap the first install
  did not meet goes by its safe default, and the extension's card lists such overlaps under «Needs attention». Changes
  made to a paid extension do not travel by export. When it cannot be done (no market, no such version, a blocking
  requirement) the extension waits in Settings → Extensions with the reason and a button.
- **Templates** — the same, by reference.
- **Environments** (creating one, and publish from any to any) and **version tags** carry paid extensions whole, with
  the project's changes. A publish never removes an extension installed only in the target and never touches its
  blocks, header items, tabs or menu entries.
- ⛔ An older platform does not understand the reference — it gets no paid extensions.

## 6c. Header actions, footer popups and HTML Studio components are part of an extension

An extension carries and installs header actions of **all four kinds** with what they do — a window with a component;
a page of the project with parameters, or an external address; a script on an event (click, double click, hover,
right click); an item that draws itself — footer panels (a component; side, edge, position), and HTML Studio
components on every surface: pages, html fields of forms and settings sections, layouts and shared components, inside
header and footer items. A page's items travel with their page; global ones are offered one by one under «Optional»
(unticked by default; a ticked one pulls in everything its HTML, JS and script use). On install they go after the
existing ones; overlaps of an item's identifier and of its plugins' ids are resolved like any other; references are
rewritten; access goes by role group names; each is marked. Update and uninstall go by the marks; your items are never
touched. See also [37](37-header-actions-and-footer-popups.md).

## 6d. Tabs of Settings are part of an extension

An extension carries the tabs the author added to Settings ([40](40-settings-tabs.md)) — each with its component and the
plugins the component places. The Settings page itself never travels (every project has its own): tabs are offered one
by one under «Optional» (unticked by default); a ticked tab pulls in the role groups who see it and what its component
uses. In the package a tab is an entry of `settings-tabs.json` in the payload, not part of a page.

- **Install**: the tab goes to the target's Settings screen at the place it asks for (`position`); its plugins go under
  the Settings node, under ids of their own where the target already uses an id. A tab whose id a tab of yours holds
  (the two came from one template) goes beside yours under an id of its own — the review says so before the install.
  A tab running scripts is listed under «Run its own scripts on pages» («in Settings of …»).
- **Update** rewrites the extension's tab and leaves its place to you: a tab you moved stays where you put it.
- **Uninstall** takes the tab away with the plugins only it placed; **Forget this extension** leaves the tab yours.
- A **paid** extension's tabs are left out of the project's export and come back with its install; publishing an
  environment keeps the tabs of an extension installed in the target only.

## 7. Over MCP

Three READ-ONLY tools (an Author or a Developer of the project — by role group membership; offered while extensions
are switched on):

| Tool | Answers |
|---|---|
| `nct_ui_extensions_list` | the installed extensions: version, source, state (installed, partial, failed, waiting to be installed again), objects by kind, missing or changed since the install, what it placed (`marked`: its pages, its blocks in your pages, its tabs, header/footer items, menu entries, its tabs of Settings — counted on the first page; `null` when the project takes too long to read), price, what still needs setting up — in pages |
| `nct_ui_extensions_market_search` | the market as this project's rules offer it: name, description, category, tags, latest version, price, installs, installed here — in pages |
| `nct_ui_extensions_preview_selection` | what an export of the given pages would carry: counts by kind, every object with its reason (`detail: full`), locked blocks of paid extensions (with the name of a paid extension's tab on that page), warnings, requirements, an estimate of the data it would carry (tables, rows and their size from the database's statistics; the package's own size is not guessed) — nothing is written; a project too large for the time budget is refused |

There is **no install, uninstall, update or export over MCP** — that is a person, in Settings → Extensions.

## 8. With the toolkit

- `mrjun.py unpack <file>.dext <dir>` unpacks a package; `inspect` and `validate --project <dir>` read it (the
  manifest, the parts, the graph) — see [00](00-export-format-and-import.md) and the toolkit's README. `validate`
  refuses what the platform refuses: an entry missing from the checksums, no `graph.json`, a payload entry the platform
  does not read, a graph object that is not where its entry points or a reference to an object not in the graph, and a
  `tenant-files/` file in the platform's own folders (version-tag snapshots, exports, staged dumps, mail attachments).
  Then the payload goes through the usual checks as a **part** of a project: the management console, a front door and
  the data sources a whole project must have are not asked of it, and its API endpoints are no threat to the target's
  (they are added, switched off). What is left is about the extension itself - a menu item without its translations,
  a method nobody calls - and is corrected in the source project before the next export.
- A project export carries `extensions.json` (the installed extensions) — [00](00-export-format-and-import.md) §14.

## 9. Gotchas

- ⛔ `payload.mrjun` is never imported as a project — the import replaces the parts of the target it carries.
- ⛔ The same identifiers in two projects made from one template do not mean «the same object».
- Pages above a chosen page travel as empty shells (they hold the place, not the content).
- Layouts do not travel by default — an installed page may take the target's layout of the same name.
- Global scripts and stylesheets arrive switched off; schedulers switched off, running as the installer.
- The target's languages are not extended: texts in a language the target does not have stay unused.
- A paid extension that came with an imported project waits to be installed again; until then the objects of the
  project that use it do not fully work - its card lists them on «Show your objects that use it». When the market no
  longer offers the version it had, the card offers «Install the current version» (a normal install with a review).
- An extension that uses tables of an integration (not of the project's business logic) asks for that integration:
  the install waits until the project runs one that gives those tables. An external data source arrives without its
  password - the extension's card asks for it until it is entered.
- Pictures of a mail or PDF template travel with it and land in the project's template folder; a picture of the same
  name with other content stays the project's, the incoming one gets a new name and the template points at it.
- While a project's business logic does not answer (its service restarting), its CRUDs are «not read», never «none»:
  sending or exporting an extension that uses them refuses («The business logic could not be read…»), and an install,
  a removal or a restore point stops with «… cannot be read just now … in a minute» — nothing is half-written.
