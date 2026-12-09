# 38 · On-premises — the finished project as its own application on the customer's server

> **Scope.** A project built on the platform can also leave it: translated into an application of its own (C++), it is
> installed on the customer's server — from an installer for Linux or Windows, a Docker image, or the C++ sources —
> and later versions reach it as updates. Read it the moment a PRD says *"install it at the customer"*, *"on our own
> servers"*, *"no cloud"*, *"offline"*, *"air-gapped"*, *"an installer"*, *"a Docker image"*, *"hand over the source
> code"*. It says what the translation takes, what stops it, and how to build a project that goes through.
> **Not here:** the import into the platform → [00](00-export-format-and-import.md); dynamic vs static CRUDs →
> [11](11-business-logic-dynamic-crud.md) §"Dynamic vs static"; the connections a project talks through →
> [31](31-email-integration-and-mailbox.md), [33](33-pubsub-integration.md), [36](36-messenger-integration.md).

---

> ## ⛔ Read this before you plan anything: **none of this is in the `.mrjun`**
>
> No export key asks for an installer and no `mrjun.py` command makes one. The project is built, imported and tested on
> the platform as every other doc says; the installable application is made **live**, from what the project has
> **published**: the platform's operators allow the kinds this project may get, then a member of the project's
> **Author** role group presses **Check whether it can be built** and **Build a new version** in Settings →
> **On-premises**. `validate` knows nothing of the translator.
>
> **What you do offline:** build a project that translates — §2 says what stops it, §5 is the checklist — and write the
> handover note (§7). Changes after delivery are made on the platform and shipped as a new version: the installed
> application has no editors, no consoles and no development MCP.

| | |
|---|---|
| Where | Settings → **On-premises** — customer projects (`type == REPORT`), on a platform where the section is switched on |
| Who allows | the platform's **operators**, one switch per kind: Linux installer, Windows installer, Docker image, C++ sources |
| Who checks and builds | members of the project's **Author** role group — membership, not the "I am the author" switch; not Developer, not the admin role |
| What is read | the **published** branch, every page in every language of the project, on a copy — the project itself is not changed |
| What goes over | pages with their forms, tables, charts and studio components; rules (all three kinds); dynamic CRUDs and queries; workflows; schedulers; mail and PDF templates; role groups and access to features |
| What does not | the platform's authoring consoles; static (Java) integrations, which ship beside the application as their own service (§3) |
| Offline gate | none — the live check (§4) is the only one |

## 1 · What on-premises means

The installed application is the project on its own: the same pages in the same languages, the same rules, business
logic, workflows and schedules, over its own PostgreSQL database and its own sign-in server, run by the customer's
administrator. It needs the platform only for updates (§3 adds a licence check when a static integration ships).

| switch | what the customer receives |
|---|---|
| Linux installer | `.deb` and `.rpm` for x64 and arm64, each **light** (uses a PostgreSQL server and a sign-in server the customer already runs) and **full** (carries both, with the Java runtime the sign-in server needs — installs with no internet) |
| Windows installer | EXE and MSI for x64 — light only |
| Docker image | an image archive for amd64 and arm64 (loaded with `docker load`) and a compose file that can bring its own PostgreSQL and sign-in server; there is no image registry |
| C++ sources | a ZIP of the generated project and its runtime, which builds on a clean Ubuntu |
| macOS installer | not available — it needs a Mac to build on |

Every package installs through a setup wizard (in a terminal, in a browser, from an answers file, or inside the
container) that asks the administrator for what never leaves the platform: the database and sign-in server (theirs or
the bundled ones), the public address and TLS, the mail server, the installation's first Author account — and the
licence key when a static integration ships (§3).

**The switches.** *"Taking a switch off stops new builds and downloads of that kind; installed applications keep working
but get no updates."* **Build a new version** appears once at least one kind is allowed; the check works without. In an
environment the section acts for its project (the switches and the versions are the project's) and builds what that
environment has published.

**Updates.** A successful version is released to its channel — **stable**, or **test** when it was built as a test build
(only installations switched to *test* see it). **Publish to stable** promotes a version; **Set the channel back to this
version** offers installations the way back. An installed application registers when it first asks for updates and
appears under **Installations**; **Revoke** stops its updates. Inside it, a member of the installation's own Author group
installs an update from the application (the administrator can from the server); without internet, the version's
**For an update without the internet** file is uploaded there instead. An update replaces the application, moves its
database to the new structure (a backup first, rolled back on failure), and keeps the installation's people and its own
role-group changes.

## 2 · What translates, and what stops it

The translator refuses rather than guesses. Every line of its report says what, where (page and node, rule, CRUD method)
and a code — the codes below. §2.2–§2.4 are the translator's state on 2026-11-29 and shrink as it grows: the report of
the platform you build on is the authority.

### 2.1 Refused by every check and every version

| code | what it means | do this |
|---|---|---|
| `unsupported-plugin` | a calendar (`calendar.plugin`), a Gantt chart (`dynaform.form.gantt.chart.plugin`) or a mailbox (`nct.mailbox.plugin`) is on a page | leave them out of a project that must go on-premises — dates go into a table or a chart |
| `secret-in-ir` | a non-empty text under a key whose name contains `password`, `passwd`, `secret`, `token`, `apikey` / `api_key` / `api-key` or `credential` — in project settings, schedulers, contexts, forms and form groups, the settings of a form control, table or chart, a CRUD or query definition, a mail or PDF template. The key decides, not the text: a `passwordHint` holding a label is refused too | keep credentials out of the project — connections hold them and the installation asks for them. Never rename a key to get past the check: the value would ship inside every installer |
| `page-not-rendered` | a page failed to draw in one of the project's languages — the translator draws every page in every language | open every page in every language before the check |

### 2.2 Refused only when a version is built — the check lists them as warnings

| code | what it means | do this |
|---|---|---|
| `not-generated-yet` | a part the application does not draw yet: an action button (`action.button.plugin`), a CRUD tree (`crud.tree.plugin`), an Html Field (`dynaform.form.html.field.plugin`) | an action of the table or form instead of an action button; a CRUD table instead of a tree; a stock control instead of an Html Field |
| `table-import-not-generated` | a CRUD table with its import switched on | switch the import off |
| `rule-not-translated` | a rule that does not compile, is of a kind other than the three, or uses §2.3 — found only while a version is built | §2.3 |
| `crud-method-code-missing` | a CRUD method runs a rule or a query the project does not have | `validate` reports it offline — an ERROR for a missing query, a WARN for a missing rule: clear both |
| `listener-rule-missing` | a messenger, broker or mail listener names a rule the project does not have | keep the identifier of every rule a listener runs — a re-import keeps it, a rule deleted and re-created gets a new one |
| `static-alias-without-integration` | a context's CRUD alias, a table's or form's `crudAlias`, or a literal `service.crud.<alias>.` in a carried rule names no dynamic CRUD of the project, and the project has no static integration | fix or delete it — **also inside comments**: the rule's text is read as written |
| `static-aliases-unattributed`, `static-integration-without-image` | more than one static integration; a static integration the platform does not run itself (no image to ship) | §3 |
| `credential-in-setting` | a connection keeps something that looks like a credential in an ordinary field | move it into the connection's secret field, live |
| `integrations-unavailable`, `static-integrations-unavailable` | the platform could not read the project's connections or integrations just then | check again |

### 2.3 Groovy the translator does not write

Every carried rule is compiled when a version is built. Nothing offline compiles Groovy
([23 §4](23-distribution-and-known-gaps.md)), so a syntax error that never ran on the platform refuses the version.
Beyond that, write the plain form:

| not written | write instead |
|---|---|
| `finally` | the clean-up after the `try` / `catch` |
| a labelled `break` / `continue` | a flag, or the inner loop moved into a closure |
| `++`, `--`, `+=` or any compound assignment on a name never declared | declare it with `def` first |
| `def (a, b) = …` | two assignments |
| `*list` in a call or a list, `*:` in a map | pass the list or map whole; `addAll` / `putAll` |
| method pointers `.&`, method references `::` | a closure `{ x -> … }` |
| `.@field` | the property |
| an anonymous class, `super`, `this()` / `super()` | a closure or a map |
| `new int[2][3]` | a list of lists |
| `>>`, `>>>`, `&=`, `\|=`, `^=`, `>>=`, `?=` | a plain expression and `=` |
| `assert` | an `if` that throws |

A version refused this way names the rule — `rule-not-translated (rule <name> (<identifier>))` — not the line: search
that rule for the table above.

### 2.4 `service.*` in the installed application

The check reads the shape of a rule, not what it calls: a member the application does not offer fails only when the rule
runs, with *"… is not available in the on-prem application"*.

| offered | not offered yet — fails when called |
|---|---|
| `service.crud.<alias>.*` · `service.global.*` (the utility library, `rest`) · `service.security.user()`, `hasAnyRoleGroup` / `hasAllRoleGroups`, `users`, `roleGroups` · `service.notification.*` (mail through the installation's SMTP server, the bell) · `service.report.pdf.*` · `service.workflow.*` · `service.access.*` · `service.rule(…)` · `service.redirectPage(…)` · `service.actionName` / `actionId` | `service.rimm.*` · `service.quota.*` · `service.enums[…]` · `service.store.*` · `service.files.*` · `service.workflow.list()` / `startActions()` · `service.security.hasAnyRole` / `hasAllRoles` (role GROUPS work) · `service.global.locale.message(…)` · sending and reading through `service.messenger`, `service.pubsub`, `service.mailbox` (with no connection they answer as a platform project without one: empty lists, "no such integration") |

### 2.5 Warnings that never stop a version

`authoring-page` (a page holding a console plugin is left out — §5) · `dead-objects` (what nothing in the application
reaches is not carried) · `dynamic-reference` (a name built at run time — `service.rule("Step ${n}")` — carries every
object it could name) · `unresolved-reference`, `lookup-missing` (references already broken on the platform) ·
`find-rule-made` (a table without a fetch rule: the build writes the one the platform would — author it,
[04](04-crud-table-plugin.md)) · `cdn-bundled`, `external-resource` (§5) · `static-page-missing` (a static page whose file
is gone answers 404 there too).

## 3 · Integrations — dynamic ones become the application, static ones ship beside it

**Dynamic CRUDs are translated.** The Business Logic CRUDs — SQL and Groovy methods ([11](11-business-logic-dynamic-crud.md))
— and the project's queries become part of the application and run against its own database.

**A static integration is not translated: it ships as its own service.** Its CRUDs are compiled Java running beside the
platform; their code is not in the project. When the project calls one, every version carries that integration's image
unchanged — a service next to the application on Linux, a compose service in Docker. It connects to the application the
way it connects to the platform (over a WebSocket), keeps its own tables in the installation's database, and answers
every `service.crud.<alias>` call the project's own CRUDs do not.

- **Licence key.** The image is protected: the setup wizard asks for a licence key, which the project's owner gives the
  customer. The application checks the key every 15 minutes (after a failure every 20, without stopping); after 3 days
  without a successful check the installation's Author members are told once a day; after 7 days the application stops
  serving its pages, signing in included, and shows only the licence page, where a new key can be entered (or the
  administrator gives it to the setup). An installation without a static integration has no licence check.
- **Internet.** The integration's service gets its key from the licence server at every start, so the installation
  needs internet access — directly or through the proxy the wizard asks for. An *air-gapped* PRD that needs a static
  integration cannot be met.
- **One per project.** With more than one static integration, which owns which alias cannot be told and no version is
  built (`static-aliases-unattributed`); an integration its owner runs outside the platform has no image to ship
  (`static-integration-without-image`).

**Connections.** Messenger, broker and mail-account connections travel as definitions; their credentials never leave the
platform. The installed application sends the project's mail through the installation's own SMTP server (asked by the
wizard, changed later in the application's own Settings; a provider's mail API is not offered). `service.global.rest`
works, but the installation refuses private-network addresses until its administrator allows the host — tell the owner
when rules call the customer's internal services. Messengers, brokers and mailbox reading are not offered yet (§2.4).

**Public API.** **Public API endpoints** go into the installer as definitions, keys never; the installed application does
not answer the public API yet ([32](32-public-api.md)).

## 4 · The check, the report, a version

1. **Check whether it can be built** works on a copy of what is published and ends with *It can be built.* or *It cannot
   be built: see the report.* **Report** lists **Refused**, **Warnings** and **Counted**.
2. ⛔ **"It can be built." is not a promise.** The check is the lenient pass: every §2.2 item shows there as a warning,
   and it does not translate the rules at all. Clear every warning whose code is in §2.2 before calling the project ready.
3. **Build a new version** opens **What goes into the installer** — *"The installer is the application itself and what
   you tick below. Whoever downloads it gets all of it."* It opens with the previous version's choice:

| always | ticked at first | unticked at first — *"Goes to everyone who downloads this installer."* |
|---|---|---|
| Pages, forms and rules · Role groups and access to features · Business logic (CRUDs) · The database's structure | Mail and PDF templates · Public API endpoints · Schedulers · Workflows (deployed ones stay deployed) | Version history of the workflows → Running cases → Log of the cases · People in the role groups (accounts without passwords; each person sets one through an invitation link the installation's mail sends) · Data of the tables, with the files they link to → History of data changes |

An arrow is a dependency: the right-hand part can be ticked only while the left one is. **Data of the tables** is every
table or none. **Test build** releases the version to the *test* channel only.

4. The version shows its steps — copy of the project, pages, sign-in pages, roles and accesses, integrations, static
   integrations, business logic, chart filters, support check, C++ project, compilation, self-test, packages, files —
   and ends **ready** (the files to download, each with its checksum), **refused**, **failed** (*The build failed -
   details* opens the technical text; a §2.2 refusal reads `the support check refused it: <code> (<where>); …`), or
   **nothing to build** when nothing changed since an earlier version (download that one). Whoever started it gets a
   bell notification; a running build can be cancelled.

## 5 · Build it so it goes through — the checklist

- **Console pages.** Keep them: every page holding an authoring plugin (Business Logic, Rules, the Workflows editor,
  Queries, Schedulers, Sources, Database, Mail and PDF templates, Localization, the Form Groups editor…) is left out by
  itself (`authoring-page`); the screens that manage people, role groups and project settings are not consoles and go
  over. Never put a console plugin on a business page — the whole page is left out with it.
- **Parts.** No calendar, Gantt chart, mailbox, action button, CRUD tree or Html Field; CRUD tables with import off;
  every table with its own fetch rule.
- **Outside files.** A library from cdnjs, jsDelivr, unpkg or code.jquery **with a version in its address** is carried
  inside the application (`cdn-bundled`); any other outside address stays as it is and the installation must reach it
  (`external-resource`) — for an offline customer, vendor the file ([24](24-html-component-studio.md),
  [29](29-global-resources.md)).
- **Studio components.** `ctx.callRule` and `ctx.callBl` work; `ctx.include(…)` and `ctx.breadcrumb` do not answer yet —
  use `<include src>`, which is expanded when the page is drawn ([24d](24d-html-component-structure.md)).
- **Rules.** Nothing of §2.3; nothing of §2.4's right-hand column on a path the installation needs; no stale
  `service.crud.<alias>.`, not even in a comment.
- **Secrets.** No credential-named key holds text (§2.1). Before packing, in the unpacked export:
  `grep -noiE '(password|passwd|secret|token|api[_-]?key|credential)[A-Za-z_]*\\?"[[:space:]]*:[[:space:]]*\\?"[^"\\]+' rep-objects.json dynamic-cruds.json branches.json`
  — every hit outside a source's connection (never carried) is a refusal to come, or a secret that would ship.
- **Roles.** The installed application has **no Developer role group and no admin role**: give every audience its own
  role group and let nothing a user needs hang on Developer or the admin role. The setup creates the first Author;
  everyone else comes only with **People in the role groups**, or is added in the installation.
- **Workflows.** What the platform's workflow editor accepts runs ([07](07-workflows-and-tasks.md)). There is no workflow
  editor in the installation: an undeployed workflow stays undeployed, and starting it answers that it exists but is
  not deployed.
- **Data.** Decide with the owner what the installation starts with. Table data is all tables or none and goes to
  everyone who downloads — if it ships, the project holds only rows fit to ship; if not, every lookup and setting a rule
  reads needs a screen to enter it, and the handover says so.

## 6 · Limits to tell the PRD's owner

- A static integration needs a licence key and internet access from the server; with two or more, no version (§3).
- No messengers, brokers or mailbox reading in the installation yet; mail through SMTP only; the public API is not
  served (§3).
- Windows packages are light only and not yet proven on a Windows machine; macOS is not available.
- Once versions are installed, rename a shipped column with Database Management on the platform: an update keeps a
  renamed column's data only when the platform recorded the rename; any other rename is a removal plus an addition — a
  step that waits for the installation's Author and drops that column's data.
- An update that lacks a workflow version on which an installation's cases are running is not applied (the application
  stays in maintenance and the update rolls back): once installations run cases, keep **Version history of the
  workflows** ticked.
- A platform without a release signing key builds versions but offers them to no installation; the section says why.

## 7 · The handover note

Write it into the handover beside `test-scenarios.md` — copy this shape:

> This project can be installed on the customer's own server. First the platform's operators switch on, in Settings →
> **On-premises** of this project, **`<Linux installer / Windows installer / Docker image / C++ sources>`**. Then a member
> of the **Author** role group publishes the project, presses **Check whether it can be built** and opens **Report**:
> nothing may be refused, and every warning coded `not-generated-yet`, `table-import-not-generated`,
> `crud-method-code-missing`, `listener-rule-missing`, `credential-in-setting` or `static-…` must be fixed too, because
> it refuses the real build. Then **Build a new version**, tick **`<parts beyond the defaults — Data of the tables only
> if every row may go to everyone who downloads>`**, and download the files once the version is **ready**. The
> customer's administrator runs the setup wizard (database, sign-in server, public address, mail, first Author).
> `<If a static integration ships:>` They also need the licence key for **`<integration>`** and internet access from
> the server. Not in this delivery: **`<the §6 limits that apply>`**.
