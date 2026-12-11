# doc/builder — Dynamic-CRUD Project Construction Library

A reference library that lets you **assemble an entire platform project (Dokie / NCT) directly in
`.mrjun` export files** — with no browser — and then re-import it. Focused on **dynamic CRUD integration**
(business logic inside the project: SQL/Groovy over its own DB) — whatever the domain: banking, customs,
ERP, CRM, any document-flow system.

Each file describes one platform entity: which component of the platform owns it (by class/plugin NAME, so you can
talk to the platform team — not by source line number, which goes stale on the next build), what its **exact schema
in the export** is (real JSON from actual exports), and **how to build it from scratch** (a recipe that yields the
exact JSON/HTML). The audience is a builder — human or AI — who reads these docs, **without the platform
codebase**, and **writes the export files**.

---

## Start here

| file | what it is |
|---|---|
| **[GETTING-STARTED.md](GETTING-STARTED.md)** | the human on-ramp — read this first if you have never run a build |
| **[prmpt.txt](prmpt.txt)** | the RUN PROMPT: fill in the PRD path and paste it as the task |
| **[system_prompt.txt](system_prompt.txt)** | the OPERATING CONTRACT the builder must read in full and follow — how to work, and what "done" means |
| **[references/](references/README.md)** | **what four delivered projects actually did** — the shapes that survived production, the ones the deliveries contradicted each other about, and the documented mechanisms nobody ever used. Domain-neutral by construction |

A finished build is **three deliverables, not one**: the export `project.mrjun`; beside it a `test-scenarios.md`
that lets whoever imports it test the running application without the builder — every register, form, rule,
BPMN path, calculation and dependency, studio component and role of the PRD; and `test/`, the automated suite
(Python + Playwright + pytest) of **every** one of those scenarios, written in the same session, without asking,
from the scenarios' expected values ([30](30-live-test-bugfix-and-autotest.md)). By default nothing in this library
imports or drives a platform — the offline gates prove the files are right (`mrjun.py autotest check` proves
every scenario is cited by a test and every plan row by a scenario — a count of citations; what each test
asserts is the builder's review, not the gate's); the suite runs when the owner fills `test/.env` and runs
`test/start.sh`, or asks the builder to **test and fix**, which runs it against the live project and repairs what
fails over the project's MCP connection. **Optionally** — an MCP token for the target project,
pasted on the `MCP:` line of `prmpt.txt` — the builder performs the **import** itself (contract step 6b: snapshot,
push, every part and option of the import stated, the per-object failure report). Nothing else changes: it still builds offline, still
passes the same four gates first, and still drives nothing. An import is not a run.
⚠️ **Not yet, anywhere.** As of CONTRACT-VERSION 2 no platform serves those import tools, so a session given a
token checks, finds them missing, says so and hands over the file — exactly like an offline one. The option is
documented because both halves are being built against it; pasting a token today changes nothing.

---

## How to use this — two steps

**Step 1 — planning (a separate Claude session).**
1. Give Claude the PRD (business requirements) + this library.
2. Claude works through **[19-build-decision-procedure.md](19-build-decision-procedure.md)** — the deterministic
   decision spine: detect the scenario (Phase 0), decompose the PRD into the full entity inventory (Phase 1), and
   make each phase's **Decide** choices. The filled-in Phase-1 inventory + per-phase decisions **are** the
   project's instruction document — there is no separate template to fill in: doc 19's own Phase-1 inventory
   table and its per-phase Decide lists **are** the format, and [26](26-orchestration-and-testing.md) gives the
   machine-checkable `plan.json` ledger that tracks it. Each phase links into the "how to do X" files below.
3. Make Claude re-check the inventory/decisions against doc 19's **Done-when** gates (what it might have missed).

**Step 2 — assembly (a different Claude session).**
1. Give Claude the **empty baseline**, which ships with this library: the packed
   `initialtemplates/empty.mrjun` (or the same project already unpacked into a folder). It is a
   REPORT-typed project skeleton — see [13 §1](13-master-playbook-empty-to-dynamic-project.md). Use it; do not
   hunt for an export elsewhere unless you are taking it from the very platform you will import
   into (see [23 §3](23-distribution-and-known-gaps.md) on version coupling).
2. Claude unpacks it into a folder.
3. Step by step, following the instruction document + [`13-master-playbook`](13-master-playbook-empty-to-dynamic-project.md),
   Claude **writes** `branches.json`, `rep-objects.json`, `dynamic-cruds.json`, `project-db.dump`.
4. ⛔ **Before typing the FIRST line of authored CSS — or any HTML component, chart CSS, layout HTML or inline
   `style=` — read [24a-theming-and-dark-mode.md](24a-theming-and-dark-mode.md).** The platform's five skins are a
   whole-stylesheet swap: there is **no theme class to select on**, so CSS that names a colour literally is
   correct on one skin and unreadable on the other four, and neither the import nor `validate` will tell you. 24a
   gives the two-level token fallback that *is* correct, the traps (`h-100` = `100vh`, inline `style=`, a global
   `<style>` block) and a copy-paste starter. Reading it costs minutes; skipping it has cost whole projects a
   re-do of every screen. Then continue into [24](24-html-component-studio.md) /
   [24b](24b-html-composition-and-plugin-tags.md) / [24c](24c-html-data-tables-and-paging.md) /
   [24d](24d-html-component-structure.md) for the component work — and [24e](24e-html-field-control.md) when the
   component is a form field's input.
5. The user re-imports the `.mrjun` and gets an implementation of their requirements. (With an MCP token Claude
   will import it and report the per-object result — once the platform serves those tools; today it does not,
   see the note above.) The *driving* stays the user's either way.

**This library is reusable; your project's knowledge is not part of it.** The docs here teach the platform for
**any** domain, so nothing case-specific may be written into them. Everything you learn while building **one**
project — its entities in the customer's own words, its screen inventory, why this CRUD became a tree, its
realm/client and schema names, the gotchas that only bite this data set — goes next to that project's export:

```
mrjun.py case init --project ./app                       # creates ./app-case/ with a README
mrjun.py case add  --project ./app --name 01-domain-model # one note (body from --from or stdin)
mrjun.py case ls   --project ./app
```

`./app-case/` is a **sibling** of the unpacked project, so `mrjun.py pack` — which walks only the project dir —
never sweeps those notes into the `.mrjun` you ship. (You can move the folder with `--dir`; if you do, keep it
**outside** the project directory, or `pack` will pick it up.) The test for where something belongs: if it would be true
for the *next* project too, it is a library change (written with placeholders, not this customer's names); if it
is only true here, it is a case note. Full flags — [`tools/README.md`](tools/README.md) § *Case notes*.

> **Start reading here → [19-build-decision-procedure.md](19-build-decision-procedure.md)** (the decision spine:
> which scenario, what to decide in what order, when each phase is done), then
> **[13-master-playbook-empty-to-dynamic-project.md](13-master-playbook-empty-to-dynamic-project.md)** (build
> order, dependency graph, checklist, pitfalls). The rest of the files are references the two link into —
> except **[24a](24a-theming-and-dark-mode.md)**, which is not a reference to look things up in but a
> **prerequisite to read before you author any CSS at all**.

---

## 📐 `references/` — what four delivered projects actually did

The numbered docs tell you what the platform **can** do and which slot each thing lives in.
[`references/`](references/README.md) tells you what **survived contact with production**: four delivered
systems were unpacked and read end to end — 757 pages, 244 dynamic CRUDs, 2 115 CRUD methods, 1 405 rules,
3 047 `nct.html.plugin` nodes, 185 charts, 21 workflows, 43 schedulers — and every finding was re-checked by a
second pass whose only job was to refute it. The exports were then deleted; only the technique remains.

**⛔ Nothing in that folder names an industry, a customer or a business domain.** Not for confidentiality
alone: a named domain turns a technique into a template, and an assistant that has read "how the X system did
it" will reach for X's entity names on a brief that has nothing to do with X. Sources are letters (**A**–**D**)
and sizes; every entity in every example is `document` / `documentLine`, `case`, `task`, `item`, `unit`,
`partner`. **Hold that line if you add to it.**

| file | what it settles |
|---|---|
| [references/01-solution-shapes.md](references/01-solution-shapes.md) | which shape a brief becomes, the artefact budget that comes with it, and what to refuse to build |
| [references/02-navigation-and-front-door.md](references/02-navigation-and-front-door.md) | the nav three deliveries converge on, the front door, and the two silent ways a nav grant dies |
| [references/03-dynamic-crud-conventions.md](references/03-dynamic-crud-conventions.md) | the five entity kinds and the method skeleton each one needs to survive real data |
| [references/04-forms-actions-validation.md](references/04-forms-actions-validation.md) | what real forms are built from — and the long list of documented mechanisms nobody used |
| [references/05-process-and-scheduling.md](references/05-process-and-scheduling.md) | when a process earns a BPMN, how a case is really opened, and idempotent sweeps |
| [references/06-security-and-roles.md](references/06-security-and-roles.md) | the disjunction that defeats persona gating, row scope that fails closed, and the review checklist |
| [references/07-localization.md](references/07-localization.md) | the slots that carry locales, the dead zones, and the escape hatch for each |
| [references/08-charts-and-dashboards.md](references/08-charts-and-dashboards.md) | the label+code+measure contract, per-theme palettes, and how a board is composed |
| [references/09-studio-components.md](references/09-studio-components.md) | when a hand-built console is justified, and the anatomy of one that works |
| [references/10-visual-design.md](references/10-visual-design.md) | how three deliveries looked finished with **zero authored CSS**, and what to do when they cannot |
| [references/knowledge-graph.json](references/knowledge-graph.json) | the same knowledge as data — 425 nodes, 937 edges: every pattern with its rule, its artefact, how many of the four showed it, the library doc it belongs beside, and the anti-pattern it replaces |
| [references/INGEST-NEW-REFERENCE.md](references/INGEST-NEW-REFERENCE.md) | **the prompt to paste when you have a new reference project (a PRD + a `project.mrjun`)** — it folds the new evidence into the existing documents instead of adding a per-project file |

**How to weigh a finding.** A pattern seen in one delivery is an idea; in three, a convention; contradicted
between two, a decision you must make consciously — and the document says which way to jump.

**When to read it.** Doc 19 Phase 1 (which shape) → `references/01`. Before any CSS → `references/10` with 24a.
Before hand-building a console → `references/09` §1, which will usually tell you not to. Every numbered doc
carries a 📐 banner pointing at its own field evidence, except those written after the study (24e, 29–35).

```bash
# every pattern that governs charts, strongest evidence first
jq '[.nodes[] | select(.type=="pattern" and (.artefact|test("chart";"i")))]
    | sort_by(-(.evidenceCount // 0))' references/knowledge-graph.json

# where the library is contradicted by delivery evidence
jq '[.edges[] | select(.rel=="corrects")]' references/knowledge-graph.json
```

⚠️ The graph is an index, not the knowledge: it points at a rule, the document explains why it exists and
what breaks without it.

---

## 🔧 Tooling: `tools/mrjun.py` (run instead of generating JSON by hand)

To **avoid writing JSON by hand** (and breaking it), the set includes a standalone `python3` CLI
[`tools/mrjun.py`](tools/mrjun.py) (stdlib, no dependencies) — it edits an **unpacked** export and
encodes all the "hard rules" (settings vs model, `id=null` + relations by `identifier`, fresh uuids,
`ruleType→executor`, preserving the typo `process.table.pluin`, atomic writes, `ensure_ascii=False`).
**Index of every command + a "doc → commands" mapping → [`tools/README.md`](tools/README.md).**
(The toolkit grows; `python3 tools/mrjun.py --help` is always the authority for what exists and what it takes.)

```
python3 tools/mrjun.py unpack app.mrjun ./app     # unpack
python3 tools/mrjun.py inspect --project ./app     # what's inside (counts for everything)
python3 tools/mrjun.py page add --parent root --name "Invoices" --auth --project ./app
python3 tools/mrjun.py roleaccess set <id> --authenticated true --role "admin:*" --role "user_view:view" --project ./app
python3 tools/mrjun.py source add --name app_schema --dbtype POSTGRESQL --host <host> --port 5432 --db <db> --schema app_schema --user <user> --password <placeholder> --project ./app
python3 tools/mrjun.py crud add --alias invoices --name "Invoices" --source app_schema --schema app_schema --context app_context --scaffold-methods --project ./app
python3 tools/mrjun.py workflow add --name "Declaration Review" --user-task "Intake:Declaration Forms" --project ./app  # needs the form group to exist first
python3 tools/mrjun.py mailtemplate add --name "Order Shipped" --subject "Order {{orderNo}} shipped" --html @body.html --project ./app
python3 tools/mrjun.py pdftemplate scaffold intakeReceipt --out intake.json --field counterpartyName:text  # skeleton pdfme JSON to fill in
python3 tools/mrjun.py pdftemplate add --alias intakeReceipt --name "Intake Receipt" --template @intake.json  # → rep-objects.pdfTemplates[] (portable in .mrjun)
python3 tools/mrjun.py validate --project ./app    # integrity checklist before re-import
python3 tools/mrjun.py pack ./app app.mrjun         # pack back up
```

**Rule:** if an entity is created/changed/deleted, first check whether there is a command for it in
[`tools/README.md`](tools/README.md); run it. There are commands for e.g. `workflow`/`mailtemplate`/
`pdftemplate` (`workflow add`, `mailtemplate add`, `pdftemplate scaffold`+`add` — `add` is what ships it in the `.mrjun`). Hand-written JSON is only for when there is no
command: e.g. complex workflow gateway logic (multiple conditional outgoing flows +
`conditionExpression` — `workflow add --gateway` gives only a one-to-one placeholder, the split branches
are written by hand, see [07](07-workflows-and-tasks.md)) or fine-tuning schedulers. Each doc
below contains a **"🔧 Tooling"** block with commands specific to its entity. After edits, always run
`validate`.

---

## Table of contents

| # | File | About |
|---|---|---|
| — | [Glossary](#glossary--platform-words-used-from-page-one) | **Platform words** (parsis, kicker, virtual plugin, branch, content alias, RIMM, twin, IRefreshable, REPORT project) — read once before the docs |
| 19 | [19-build-decision-procedure.md](19-build-decision-procedure.md) | **Decision spine — start here.** The deterministic procedure: which scenario (empty / wire-existing / modify-filled), then what to DECIDE, in what order, and when each phase is DONE — routing into the docs below |
| — | [13-master-playbook-empty-to-dynamic-project.md](13-master-playbook-empty-to-dynamic-project.md) | **Main playbook:** empty project → dynamic-CRUD project, step by step, with links to everything below |
| 00 | [00-export-format-and-import.md](00-export-format-and-import.md) | Anatomy of `.mrjun`; schema of each file; export/import; the `type==REPORT` gate; static vs dynamic at the file level |
| 01 | [01-content-model-and-pages.md](01-content-model-and-pages.md) | Content tree, nodes, `properties`, pages (`siteMapPage`), tabs, layout HTML, `roleAccess`/hidden, virtualPlugins |
| 02 | [02-form-controls-reference.md](02-form-controls-reference.md) | All form controls: settings JSON + HTML + mapping/validation/events/default/prohibited/between |
| 03 | [03-generate-fields-from-crud.md](03-generate-fields-from-crud.md) | "Generate fields from CRUD": generation of each field, the exact HTML wrapper, all dialog columns |
| 04 | [04-crud-table-plugin.md](04-crud-table-plugin.md) | CRUD Table plugin: settings (`model`), columns, filters, actions (default/custom, direct/non-direct), import, fetch-rule |
| 05 | [05-crud-tree-and-process-table.md](05-crud-tree-and-process-table.md) | CRUD Tree + Process Table (deltas relative to CRUD Table); ProcessTable settings, indexSettings, filterExpression |
| 06 | [06-form-groups-and-mapping.md](06-form-groups-and-mapping.md) | Form Groups, landing, predicate→form mapping, Create Default Actions, rule naming |
| 07 | [07-workflows-and-tasks.md](07-workflows-and-tasks.md) | Workflows, BPMN, elements, user task settings, all task types, processes |
| 08 | [08-groovy-rules-and-context.md](08-groovy-rules-and-context.md) | The 3 types of Groovy rules + templates + context model; how a rule reads context in crud/process/form/list |
| 09 | [09-groovy-hints-and-live-context.md](09-groovy-hints-and-live-context.md) | Groovy hints (server-side) vs live context-data hints — what the difference is |
| 10 | [10-database-management.md](10-database-management.md) | Database Management plugin + `project-db.dump` (schema/table/column/index/constraint/sequence/trigger); auto-generation |
| 11 | [11-business-logic-dynamic-crud.md](11-business-logic-dynamic-crud.md) | Business Logic plugin: dynamic CRUD, dtoFields, filterFields, methods (SQL/Groovy), sources; **dynamic vs static** |
| 12 | [12-queries-sources-schedulers-and-rest.md](12-queries-sources-schedulers-and-rest.md) | Queries, sources, schedulers, roleGroups, settings, mailTemplates, project settings |
| 14 | [14-plugin-catalog-all.md](14-plugin-catalog-all.md) | **Full plugin catalog** — each `pluginName` one by one: HTML (`nct.html`), label/image/link/help/tab, `action.button`, `chart.js`, `global.replacement`, all `admin.*`/system plugins (deep chart data-binding + params + filters → [22](22-charts-params-and-filters.md)) |
| 14a | [14a-plugin-config-reference.md](14a-plugin-config-reference.md) | **Field-level config reference for every plugin name except two** (`calendar.plugin` is covered in doc 14 only; `nct.mailbox.plugin` in doc 31) — each one's settings panel + editor + JSON config slot + **field-by-field** table, source-grounded (plugin class + editor + config DTO). The chart-doc depth, for every plugin — use to hand-author any node's config exactly |
| 15 | [15-pdf-and-mail.md](15-pdf-and-mail.md) | **PDF templates** (`report.pdf.templates`/`pdf.report`) + **Mail templates** + the Groovy flow "PDF from template → send by email" |
| 16 | [16-groovy-service-api.md](16-groovy-service-api.md) | **The full Groovy `service.*` capability surface** — what you can actually do in a script (crud/global/security — **incl. adding, inviting, re-grouping and disabling the project's people and role groups from a rule**/rimm/report/notification/enums/**workflow.start**/**store**/**mailbox**/…) + notifications + cross-flows + the session- and user-scoped key/value stores, and the namespaces that only LOOK like they exist |
| 17 | [17-left-nav-quick-links.md](17-left-nav-quick-links.md) | **Left-nav quick links** — how to add a quick link / group to the sidebar by authoring the `modelGroups` quick-links tree on `site.kicker.plugin` (`left-nav`) in the export, and on a LIVE project through the platform's left-nav editor |
| 18 | [18-existing-schema-to-dynamic-wiring.md](18-existing-schema-to-dynamic-wiring.md) | **Reverse scenario:** wiring an EXISTING populated schema + complete UI to dynamic CRUDs (the static→dynamic conversion). CHECK/NOT NULL/audit/single-company handling, enum-dropdown option snapshots, document lines + delete cascade, and verifying against **real rows** (the bug classes an empty-table smoke test misses) |
| 20 | [20-localization.md](20-localization.md) | **Localization hub:** the L0–L5 layer model, the export-key inventory, key-based UI strings + the localization microservice, entity-data `localize`, runtime resolution + Groovy locale, auto-translate + the hand-authoring coverage rule |
| 21 | [21-homepage-and-redirect.md](21-homepage-and-redirect.md) | **Homepage & redirect** — the project front door: how the bare root URL resolves + the `Redirect` content-alias path; never ship an empty Home |
| 22 | [22-charts-params-and-filters.md](22-charts-params-and-filters.md) | **Charts, params & filtering-through-params** — `chart.js.plugin` (config in `properties.Javascript`), `$$()` data binding + replacement queries, query params, the `global.replacement` filter bar, click-to-cross-filter, theme-safe rendering |
| 23 | [23-distribution-and-known-gaps.md](23-distribution-and-known-gaps.md) | **Distribution, the live-debug loop & known gaps** — what's bundled vs what a recipient still needs (platform/codebase/PRD), where bugs surface (UI vs `log/ui.log`), version pinning docs↔platform, and the runtime-bug classes `validate` can't catch yet (drive them live) |
| 24 | [24-html-component-studio.md](24-html-component-studio.md) | **HTML Component Studio** — `nct.html.plugin` extended into a component project: a **JS-library + isolated-script + per-theme-CSS** unit that **calls the project's rules & business logic from JS** (`ctx.callRule`/`ctx.callBl`), reads a frozen `ctx.contextData`, promotes page actions into the **breadcrumb** (`ctx.breadcrumb`), and vendors lib files via `tenant-files/studio/…`, pulls further documents in server-rendered with `await ctx.include('<doc>.html', sel)`, and decides **which** scripts run (legacy = every enabled one; include mode = only the included ones). Toolkit: `node set-studio`, `asset add`. Purely additive (no `studioModel` ⇒ classic raw HTML) |
| 24a | [24a-theming-and-dark-mode.md](24a-theming-and-dark-mode.md) | **Theming & dark mode — read this before writing ANY authored CSS.** The five skins are a whole-stylesheet swap (no theme class to select on), so the only correct tools are the platform's own classes and a **two-level token fallback** (`var(--current-line, var(--bs-light))`). Token census per skin, the real palette in hex, `css.byTheme` + what the scoper does to your selectors, the `h-100`/`!important`/inline-`style=` traps, and a copy-paste starter CSS block. The doc that stops white cards on a black page |
| 24b | [24b-html-composition-and-plugin-tags.md](24b-html-composition-and-plugin-tags.md) | **Composition** — embedding plugins in authored HTML (`<plugin id name vp>` + `<prop>`/`<behavior>` grammar), the ⛔ tag-id ↔ child-`identifier` binding, `<prop>` being a **seed** not a setting, why nested `<plugin>` is dropped (and why `<include>` is what composes *documents*, while node depth is what nests *plugins*), and the four ways to **reuse a whole component** across pages (shared VP / clone VP / duplicate node / `ctx.byName`) with what each really does to identity |
| 24c | [24c-html-data-tables-and-paging.md](24c-html-data-tables-and-paging.md) | **Data tables in an HTML component** — when NOT to hand-build one, the paged CRUD contract (`rowsInPage`/`pageNumber` → `{content,totalElements,…}`), the reference page-rule + fetch/render/pager/sort JS with an in-flight guard, pushing sort/filter down to SQL (and the sort-column whitelist), row vs page actions, and the performance budget that a 5 000-row fetch blows |
| 24d | [24d-html-component-structure.md](24d-html-component-structure.md) | **Component structure** — how to split ONE `nct.html.plugin` into documents and scripts: `<include src="detail.html">` (substituted **server side, before parsing**, so an included document's `<plugin>` tags are real child nodes) and `<include src="boot.js">` (which author scripts run), `ctx.include` at runtime vs the client-only `ctx.showHtml`, names stored without an extension but addressed with one, and when a component is worth splitting at all |
| 24e | [24e-html-field-control.md](24e-html-field-control.md) | **Html Field** — `dynaform.form.html.field.plugin`, the form control whose input is a studio component you author: when no stock control can draw the input, the value contract (`properties.fieldModel` — which value types the script handles, which `dataClass` it may bind), `ctx.field` (`value` / `set` / `commit` / `onChange` / `readOnly` / `errors`), how the value is submitted, strictly converted, validated and fired as `change` for field events, its own **settings sections** (drawer items you build like the component, `data-setting` / `data-catalog` controls, `ctx.settings` / `ctx.catalog`, binding the field to rules, CRUDs and business logic), and the traps of the seam. Toolkit: `node set-field-model`, `node set-section-model` |
| 25 | [25-form-settings-validation-and-events.md](25-form-settings-validation-and-events.md) | **Form settings, validations & field events** — the control **Config accordion** (Prohibited/Default/Mandatory/Validations/Events) + the **Form Settings** panel. Deep-dives **"Create Validation from Template"** (the 51 templates' generated `GroovyPredicate` bodies, params, the 10 regex presets, ERROR/WARNING), **field events** (event → Execute-Rules-Before-Refresh → refresh fragment; several targets = several mappings), **Hidden Content Configuration**, **Global vs Action-Based validation** (`validation.addFieldError(control-name,…)`), **Allow Drafts**, and **Get context data** (read what the live form would actually send) — with decision guidance so a PRD phrase routes to the right knob |
| 26 | [26-orchestration-and-testing.md](26-orchestration-and-testing.md) | **Orchestration & testing — how NOT to finish a big PRD fast-and-shallow.** Decompose a PRD (epics→stories→small units) into a **`plan.json` coverage ledger**; build + TEST each unit; the **`mrjun.py coverage` gate** that FAILS (non-zero) on any missing/untested item (the machine-checkable "constitution" that catches "shipped zero workflows / half the forms"); the **live-import acceptance loop**; the working folder; parallelism (Workflow tool) where it helps and the sequential-build limit; and **graphify** for the comprehension layer (`tools/setup-graphify.sh`). Grounded in Replit-agent + spec-driven-development practice |
| 27 | [27-event-driven-process-start.md](27-event-driven-process-start.md) | **When the SYSTEM opens the case — the process nobody clicks Start on.** Read it the moment the PRD says "nightly", "if no response within N days", "N days before expiry" or "when the record is approved": that process has **no start form**, and giving it one is the default failure. The recognition test + a PRD-phrase → trigger table; the **three system triggers** (scheduler tick / CRUD GROOVY method / service task) and what each rule does and does NOT get — the first two are HEADLESS (`contextDataMap` is null), while a service task receives the running case's real document; the build order (workflow → process group → worklist → context aliases → claim → EXECUTION rule → trigger); the worked rule that **gathers rows from business logic → shapes a context-data document → `service.workflow.start` → marks the row**; **idempotency as the author's own job** (nothing anywhere asks whether a case already exists, so an unguarded sweep opens a new case on every tick, forever); the five option keys that decide who ever sees the case; and the live acceptance run — nothing offline can execute this chain |
| 28 | [28-support-mode-over-mcp.md](28-support-mode-over-mcp.md) | **Support mode — changing a LIVE project over MCP.** The delta to `system_prompt.txt` for a project that already RUNS: how `.dokie/project.json` picks the mode and the CHANNEL (files-only vs dual-write); what an MCP token is and — decisively — what it is NOT (one project, no branch, no scope, so **every write lands on the PUBLISHED branch with no draft and no undo**); the working folder; the one order a dual write may go in (edit → `validate` → ONE live write → read it back) and the four ways it can half-happen; a per-object table of which change travels down which channel; **page layouts over MCP** (§5b) — why `create_page` leaves a page with nothing in it and `apply_layout_to_page` is the second half of it, why applying a layout COPIES it so an edit never reaches a built page, and why renaming or deleting one is the dangerous edit; and the **honest-limits list** — PDF templates, locales, assets, free enums and seed data have no live channel at all and still need a re-import, which REPLACES the project |
| 29 | [29-global-resources.md](29-global-resources.md) | **Global resources: the project's own files — js, css, html, fonts, images, in ONE tree, loaded on EVERY page.** Read it the moment a requirement says "on all pages" (a brand stylesheet, an analytics tag, a vendored widget) — and read §1 first, because a script that belongs to ONE screen is [24](24-html-component-studio.md), not this. The optional `globalAssets` key on each branch in `branches.json`; ONE folder tree holding every kind of file, because that is the only arrangement in which a stylesheet's relative `url(../fonts/…)` resolves; what a file's kind decides — only a script or a stylesheet has a SWITCH, an html fragment and a font are served and never loaded; folders as entities, so a whole vendored kit switches off as a unit without rewriting the flags underneath; **nothing ever arrives switched on**; one storage subtree per BRANCH, so an edit in a draft cannot rewrite what the published site serves; a stylesheet limited to particular skins (empty = all, the default); the single load order and how an uploaded archive is ordered; the dependency suggestions ("you switched this on — it still needs jQuery"); and the gaps worth saying out loud (environment PUBLISH does not carry them; every file rides in every future archive and tag). Toolkit: `globalresource add`, `add-zip`, `mkdir`, `ls`, `set`, `rm`. Not a sandbox, and the doc says so |
| 30 | [30-live-test-bugfix-and-autotest.md](30-live-test-bugfix-and-autotest.md) | **The automated suite, and the test-and-bugfix loop.** The suite is the build's THIRD deliverable: `mrjun.py autotest scaffold` lays down the library's proven harness in `test/` beside the export (runner, the only reader of `.env`, Wicket-aware page objects incl. HTML Studio components, exact-number helpers with database rounding, a read-only database cross-check, test users the suite creates for every role a scenario has, a trap that fails any test in which a user saw a technical error, the coverage map), the builder writes one test per scenario FROM THE SCENARIOS' EXPECTED VALUES — never from a screen, which is why writing it before anything ran cannot encode a bug — and `mrjun.py autotest check` gates it offline (every scenario cited by a test or `{manual: reason}`, every plan row by a scenario). §5: every red test is triaged as a defect of the product, the test or the scenario, and the one forbidden fix is changing an expected value to what the screen shows. §7: one test pattern per scenario family (registers, forms, rules in action, BPMN paths, calculations and dependencies, studio components, access, prohibitions, locales, reports, printouts, API). Then the loop once the user asks: import (yours to drive from the project's own `/settings` page — but only after the user's explicit yes, because it replaces the project's data; every fix that has a live channel goes over MCP instead), deploy the workflows, the owner fills `test/.env`, run, triage, fix over MCP and in the export, re-run. Also: **author mode** (the toggle's label states the ACTION; sticky per user), the 14 inherited admin paths, an author sets the password of a user they create — no invitation — and addresses on reserved names (`@autotest.invalid`) are never mailed, which is what the suite's test users are made of (§2.4), and the defect classes a walkthrough misses (§2.5) |
| 31 | [31-email-integration-and-mailbox.md](31-email-integration-and-mailbox.md) | **Email — the project sending as ITSELF, and a mailbox on a page.** Read it the moment a PRD says "from our domain", "the support inbox", or "when a customer emails us, open a case". ⛔ Opens with the fact that decides the whole plan: the mail ACCOUNTS, their credentials and the on/off switch are **not in the `.mrjun`** — they are configured live after import, so a build that assumes an inbox produces a page that is correct and empty. What you DO author: the `nct.mailbox.plugin` node (field-by-field), the Groovy rules, the templates. The model at the centre of it: a message has **two independent read states**, one for people and one for rules, so a colleague glancing at a message cannot make an importer skip it and an overnight importer cannot empty somebody's unread count. Then: how the sender is chosen and why every failure falls back to the platform account; the outbox's retries and its permanent-vs-transient split; the three policy switches (whether the project's OWN mail leaves from its account at all — off makes the integration receive-only; platform fallback — leave it ON, the same queue carries password resets; and whether the platform's own system mail uses the customer's address); transports, from SMTP through ten shipped provider APIs to a **custom HTTP API the customer describes themselves** (placeholders, per-recipient and per-attachment repeaters, escaping that is the engine's job and never the template author's, and a preview rendered by the code that actually sends); what a polled mailbox does about folders, history, duplicates and retention; and `service.mailbox.*` in a rule with the canonical inbox-to-records rule — including the `markRead()` that is the only thing standing between it and reprocessing the same message forever |
| 32 | [32-public-api.md](32-public-api.md) | **Public API — another system calling the project.** Read it the moment a PRD says "the partner's system submits …", "our app shows the customer their requests", "approve from the mobile app" or "integrate with `<system>` over an API". ⛔ Opens with the facts that decide the plan: API **keys** never travel in a `.mrjun`, and the **endpoints** are configured live in Settings → Developer → API after import — so a builder never writes `rep-objects.apiExposures` (absent = the target's endpoints untouched; a list REPLACES them; `[]` DELETES every endpoint and every key binding on import), and deletes the key from a base exported from a live project (`mrjun.py api-exposures drop`; `validate` refuses `[]` and a list). What you DO author: the process tables, records tables, actions, forms, filter forms and rules the endpoints expose — and the rules a **rule-call** endpoint runs (an endpoint grouping operations, each an HTTP method + path running one rule: inputs = declared typed query parameters as `attrs.<name>` + no body / context data / a form's fields; answer = `{"result": …, "meta": …}`; no page in front of it unless its body is a form, §3.15) — written so they answer a machine exactly as they answer a person — field keys are BINDINGS not labels, preconditions are VALIDATION rules (a deliberate `throw new RuntimeException('<words>')` refuses the whole call with `422` and its words, but names no field; anything else that escapes a rule is a `500`), predicates admit the API identity (a signed-in person, or a named service account that is never Author/Developer), every global action has a predicate, a direct start takes no data, the page's filter form IS the API's filter list, a records table needs an id filter its fetch rule honours, validated controls stay out of tabs. Then: who a call acts as, the wire contract in brief and why the generated reference is the authority, the lifecycle table, the handover note, one test call per operation plus the refusals — and the edge that refuses a few HTTP libraries' default user agents before the API sees them. **When an AI assistant is a caller (§3.16):** a key is marked for the **API**, for **AI assistants (MCP)**, or both, and each operation of an endpoint carries a written description (≤ 2000 characters, shared by every key) saying what it is for — set live on the key's page, never authored into the `.mrjun`: the builder DRAFTS them in the handover (§8). A key marked MCP also CONNECTS an assistant — at the base URL with `/mcp` added, with the key in the same header, the configuration to paste shown once when the key is made — and offers it one tool per switched-on operation of the endpoints that key opens (§3.16); an endpoint whose callers sign in answers such a tool `login_required`, so give an assistant service-account endpoints (§4) |
| 33 | [33-pubsub-integration.md](33-pubsub-integration.md) | **PubSub — the project talking to message brokers (MQTT, RabbitMQ, Kafka, ActiveMQ).** Read it the moment a PRD says "the devices report to an MQTT broker", "we publish to our RabbitMQ / Kafka / ActiveMQ", "when another system sends an event, create …", "IoT", "telemetry", "message queue" or "integrate with `<system>` over a bus". ⛔ Opens with the fact that decides the plan: the CONNECTIONS (kind, host, credentials, certificate) and the LISTENERS (what each listens to, which rules it runs) are configured LIVE in Settings → Developer → Integrations → PubSub and are **not in the `.mrjun`** — there is no key and no `mrjun.py` command for them — so what a builder authors is the **rules**: the ones that PUBLISH (`service.pubsub.<alias>.publish(destination, payload[, options])`, EXECUTION rules and CRUD GROOVY methods only — a predicate or validation rule gets a namespace whose every member refuses) and the ones a LISTENER runs (read the message with `context.data.getAttr('message')`, not `attrs.get`); plus a handover note naming kind, alias, source and rule. Then: which broker the customer's words mean and what "version" is (a protocol, not a release: only MQTT 3.1.1 / 5.0 and ActiveMQ Classic / Artemis are choices); the **at-least-once** delivery contract — a retry, a redelivery and the other system's duplicate all run the rule again, so the rule must be idempotent (business id + unique index + do-nothing-on-conflict); what "reads as" turns the payload into; the one MQTT switch (Clean session) that decides whether messages sent while the platform restarts are lost; the limits; the lifecycle table (connections survive every re-import and are never exported); what `validate` checks, and the traps |
| 34 | [34-static-pages.md](34-static-pages.md) | **Static pages — a page that answers with a file, not with plugins.** Read it the moment a PRD says "robots.txt", "sitemap", "a manifest", "a verification file", "publish this document / logo / PDF at a link", "a script other sites embed" or "an endpoint that returns this JSON". The node is an ordinary `siteMapPage` with `pageType: "static"` and no children; it answers with its `staticBody` text (≤ 1 MiB) or an uploaded file (`staticFilePath` = `static-pages/<sha256>/<name>`, tenant-relative, bytes in `tenant-files/`, ≤ 25 MiB — the hash is verified before serving) and a `staticContentType` (empty = decided by the file name, else the alias). Then: how the served type is chosen (and why a script served as text is refused by the browser), the URL on the shared host vs the project's own domain (crawlers read `robots.txt` only at a domain root), access through the page's `roleAccess`, what publish/export carry, the `.js`/`.png`/`.txt`… trap for NORMAL pages, and what `validate` checks. Toolkit: `page add-static`, `page set-static`; live: `nct_ui_set_static_page` |
| 35 | [35-semantic-types-and-field-decisions.md](35-semantic-types-and-field-decisions.md) | **Semantic types and the per-field decision — read before the schema and before every form.** Nine semantic types (closed enum, open classifier, reference, key the logic reads, series code, document number, person, typed scalar, free text) and, for each, the control, where the allowed values live and whether the value may change; the ONE-ROW-PER-FIELD decision table you fill before generating a form (control · binding · types agree end to end · who writes it · the filter follows the field); «data, not code» — no categories, prefixes, codes, role names or label maps in a rule body, every setting read at run time and every read key seeded; helper closures defined where called; the {field: {locale}} shape of translated DATA; a classifier with no table (group, colour, person) is an autocomplete over the values in use; five defects every gate passes (the business day is the customer's time zone, a yes/no flag is not text, markup inside a Groovy literal, one spelling of a reference's aliases, a derived value computed on save). Eleven `validate` checks back it; every dropdown searches by containment |
| 36 | [36-messenger-integration.md](36-messenger-integration.md) | **Messengers — the project talking to people on Telegram, WhatsApp, Viber, Messenger, Instagram, VK, VK Teams, Teams, Google Chat, Slack, Discord, Mattermost, Rocket.Chat, Matrix, Zulip.** Read it the moment a PRD says "Telegram bot", "customers write to us on WhatsApp", "notify the team in Slack / Teams", "chatbot", "post to the channel". ⛔ The CONNECTIONS (kind, credentials, alias, how it receives) and the LISTENERS (events, chats, commands, the rules each runs) are configured LIVE in Settings → Developer → Integrations → Messengers and are **not in the `.mrjun`**; offline you author the **rules**: sending (`service.messenger.<alias>.send(to, text[, [buttons:…]])`, `sendFile`, `edit`, `answer`, `reply(message, text)` — EXECUTION rules and CRUD GROOVY methods only) and the ones a listener runs (read `context.data.getAttr('message')`, idempotent — delivery is at-least-once), plus a handover note. Which messenger the customer's words mean and what they must create first; webhook kinds need the platform's public address; 24-hour windows and WhatsApp templates; Markdown is portable; per-kind options and capabilities; live work through the `nct_messaging_*Messenger*` MCP tools; what `validate` checks; traps |
| 37 | [37-header-actions-and-footer-popups.md](37-header-actions-and-footer-popups.md) | **Header actions and footer popups — the project's own pieces of the site chrome.** Read it the moment a PRD says "a help / support / quick-create button in the header", "an icon that opens <page>", "cookie consent", "an announcement banner", "a chat button in the corner". An item is a PAGE's (the `headerActions` / `footerPopups` list `{"items": [...]}` of that page's own header / footer node — every page has its own copy) or GLOBAL (the branch's, every page: an entry of `site-chrome.json`, by branch name; its `<plugin>` children on the hidden virtual plugin `Nct header actions` / `Nct footer popups`). Both are drawn together, by `order`. A header action is an icon left of the notifications bell — `kind` POPUP (the item's own html component, drawn on first opening, in a panel under the icon or a side panel along the left / right of the screen, with its animation), PAGE (a page + params, or a link) SCRIPT (its own JavaScript, with an html component's ctx, run on a click / double click / hover / right click) or HTML (no icon: its own html component in the header, doing what its scripts do); a standard icon has a look (palette or own colors, style, shape, size, title beside it, badge, pulse until used); a footer popup is a component drawn with the footer, always shown, placed by `side` / `edge` / `positioning` (ABSOLUTE = by the footer, FIXED = by the screen, beside the menu). An item's `html` + `studioModel` are exactly an `nct.html.plugin`'s; one `<plugin id>` is one plugin among the items drawn on one node. Toolkit: `headerfooter add --scope global|page / set / rm / mv / list`; live: `nct_ui_*_header_footer_item(s)` |
| 38 | [38-onprem-distribution.md](38-onprem-distribution.md) | **On-premises — the finished project as its own application on the customer's server.** Read it the moment a PRD says "install it at the customer", "on our own servers", "no cloud", "offline / air-gapped", "an installer", "a Docker image" or "hand over the source code". ⛔ **Nothing of it is in the `.mrjun`:** the platform's operators allow the kinds per project (Linux installer, Windows installer, Docker image, C++ sources) and a member of the **Author** role group runs **Check whether it can be built** and **Build a new version** LIVE in Settings → On-premises, from what the project has published; offline you build a project that translates. What every check refuses (a calendar / Gantt / mailbox plugin; a non-empty text under a password- / token- / key-named key; a page that fails to draw in one of the languages) and what refuses only a real version while the check calls it a warning (action button, CRUD tree, Html Field, CRUD-table import, Groovy the translator does not write, a CRUD method or a listener naming a missing rule, a CRUD alias that is no dynamic CRUD — even in a comment); the `service.*` members the installed application does not offer yet; static (Java) integrations ship beside the application with a licence key and need internet; what the "What goes into the installer" window offers; channels, updates and installations; the limits to tell the owner; the handover note |
| 39 | [39-extensions.md](39-extensions.md) | **Extensions — a part of a project as a `.dext`, installed into another project by merging.** Read it the moment a PRD says "install the … extension / module from the market", or a project you support shows objects marked as coming from an extension: what a `.dext` holds, what travels and what never, how an install resolves overlaps (and makes tabs of two pages) and rewrites references, how installed objects behave on edit, export, publish, uninstall and update (header items, menu entries and tabs of Settings included), where the market is managed, the read-only MCP tools |
| 40 | [40-settings-tabs.md](40-settings-tabs.md) | **Settings — its sections, and tabs of the project's own.** Read it the moment a PRD says "a settings screen for the company / rates / contract defaults", "an admin page in Settings", "a section of Settings for <group>", or the owner asks where something is configured. §1 maps every platform section of Settings (Project = Branding + Import / Export, Layout, Accesses, Localization, Integrations, Appearance, Billing, AI, Developer, Extensions, Marketplace, On-premises) to where its data lives — in the `.mrjun` or only live — and the doc that owns it. A **tab** is a section the project adds: kept as `{"tabs": [...]}` in the STRING property `settingsTabs` of the Settings page's OWN `project.settings.plugin` node (it travels with the page); `titles` (≤ 60 characters), `icon`, `position` (its number in the menu counted from 1 — it becomes that item; absent = at the end), `roleAccess` (who sees it; everyone who may open Settings by default, administrators and authors always), and `html` + `studioModel` exactly an `nct.html.plugin`'s, drawn under the tab's title with no form around it; the tabs share one node, so one `<plugin id>` per plugin across all of them; an extension carries a tab as an object of its own and marks it (`extension`, never written by hand). Toolkit: `settingstab add / set / rm / list`; live: `nct_ui_*_settings_tab(s)` |

---

## Glossary — platform words used from page one

These are platform coinages. They appear all over the library (and in conversations with the platform team), so
learn them once here; each one has an owning doc that goes deeper.

| Term | What it means | Owning doc |
|---|---|---|
| **parsis** | A content **slot**. A `parsis.plugin` / `nct.parsis.plugin` node renders its child nodes in place — it is the container you drop a table, form or component into. A page's real content always hangs off one. | [01](01-content-model-and-pages.md) |
| **kicker** | The platform's side chrome. `site.kicker.plugin` is the **left navigation** on a rendered page (the quick-links tree lives in its `modelGroups` property), `site.right.kicker.plugin` the right panel. In authoring, the same word names the settings panels that slide in beside a selected node. | [17](17-left-nav-quick-links.md), [01](01-content-model-and-pages.md) |
| **virtual plugin** / **VP** | A reusable content subtree registered on the branch (`branches.json` → `virtualPlugins`) rather than on one page. A `<plugin vp="…">` tag instantiates it, so one definition can appear on many pages. | [01](01-content-model-and-pages.md), [24b](24b-html-composition-and-plugin-tags.md) |
| **branch** | A versioned content tree inside the project. `branches.json` carries them; exactly one is the **published** branch that the site renders. | [00](00-export-format-and-import.md), [01](01-content-model-and-pages.md) |
| **content alias** | The URL segment of a page node (its top-level `alias` field). A slash-separated path of aliases addresses a page — which is exactly what the root `Redirect` property holds. | [01](01-content-model-and-pages.md), [21](21-homepage-and-redirect.md) |
| **RIMM** | The platform's own shared/lookup data source, living in a per-project schema named `rimm_<realm>_<client>` (platform users, reference lists). Groovy reaches it through `service.rimm.*`. ⛔ A RIMM source is **recreated on import** — never put it in the export. | [12](12-queries-sources-schedulers-and-rest.md) |
| **twin** | The browser-side JS object paired with a server-side component: the server emits a per-component init script that creates the twin, and your JS calls back through it (`twin.ajax(…)`). You only meet the word when writing component JS. | [24](24-html-component-studio.md) |
| **IRefreshable** | The interface a component implements to be re-rendered on demand (`refresh()`). Field events and list actions target one by its `uniqueIdentifier`, which is why "refresh target" fields want that id and not `identifier`. | [02](02-form-controls-reference.md), [25](25-form-settings-validation-and-events.md) |
| **REPORT project** | The project **type** recorded in `tenant.json`. Dynamic-CRUD projects are REPORT-typed, and several import steps run only for that type — which is why you build on the REPORT-typed `empty` baseline. | [00](00-export-format-and-import.md), [13](13-master-playbook-empty-to-dynamic-project.md) |
| **extension** (`.dext`) | A PART of a project (pages and everything they depend on) released as a `.dext` file or into the platform's market, and **installed into another project by merging** next to its own objects; the platform remembers what each installation owns (update, repair, restore, uninstall). Never a project archive. | [39](39-extensions.md) |
| **settings tab** | A section of the project's Settings screen added by the PROJECT, not the platform: a title, an icon, a place in the menu, who sees it, and an html component (an `nct.html.plugin`'s `html` + `studioModel`). Kept on the Settings page's own `project.settings.plugin` node as `settingsTabs`. | [40](40-settings-tabs.md) |
| **dynamic CRUD** | Business logic defined **inside the project** (SQL/Groovy methods stored in `dynamic-cruds.json`) instead of compiled Java in a separate service. This library is about the dynamic path. | [11](11-business-logic-dynamic-crud.md) |

---

## Key facts (common to the whole library)

- **`.mrjun` = ZIP.** Files: `tenant.json`, `branch-metadata.json`, `branches.json` (the content tree),
  `rep-objects.json` (backend objects, 14 collections — plus the optional `apiExposures`, which only an export
  of a live project writes and a builder leaves OUT, [32](32-public-api.md) §6), `project-db.dump` (`nct-jdbc-dump-v1`),
  `project-db-meta.json`, `integrations.json` (the pinned Business Logic integration — without it the dynamic
  CRUDs have nothing to bind to), `dynamic-cruds.json` (dynamic only), `favicon/`, `tenant-files/`.
- **Content tree:** each node = `{pluginName, properties, children, roleAccess, identifier, order, …}`.
  A form control's config is a JSON string in `properties.settings.stringValue`; a table's config is in
  `properties.model.stringValue`.
- **Relations are by `identifier` (UUID).** In rep-objects `id = null` (relations by `identifier`). In content-tree
  nodes `id` is a non-empty surrogate UUID, distinct from `identifier` (see [01](01-content-model-and-pages.md)
  §"id vs identifier"). When creating nodes the mrjun tool sets `id=null`, relying on assignment at import time.
- **Static vs dynamic:** a **static** project's business logic is compiled Java `@Crud` in a separate service — no
  `dynamic-cruds.json`, a DB dump without the business schema, and it is **not** reconstructable from the export.
  A **dynamic** project keeps the logic inside the project (`dynamic-cruds.json` + the real business schema in the
  dump + queries + source; fully reconstructable). **We document dynamic.**
- **3 types of rules:** `PREDICATE/GroovyPredicate`, `EXECUTION_RULE/GroovyExecutionRule`,
  `VALIDATION_RULE/GroovyValidationRule`. The body is in `rule.ruleScriptStr`.
- **Choices rules (dropdown / autocomplete / tree-picker options) MUST convert rows to option pairs:** the
  EXECUTION rule behind a `settings.ruleIdentifier` ends in
  `return service.global.conversion.toSelectOptions(list,"<key>","<display>")` (dropdown/tree-picker;
  localized display field → `toSelectOptionsLocalized`, else labels stay in the project's base locale) or
  `toAutoCompleteOptions(list,"<display>")` (autocomplete). Returning a raw `service.crud.X.findAll(...)`/`find(...)`
  entity list makes the picker show **"No results found"** AND hides the **Show Nav** affordance (`validate` now
  ERRORs on this). Call `findAll([:])` (ALL keys absent) — never a PARTIAL param map, whose unbound `:col` first
  appears as `$1 IS NULL` → Postgres *"could not determine data type of parameter $1"*; a searchable dropdown uses
  the `acFindAllBy<X>Like` pipeline. **Full recipe + naming table → [02 §4a](02-form-controls-reference.md).**
- **Plugin catalog — 66 `pluginName` in the plugin registry** (see [01](01-content-model-and-pages.md);
  a real project's export typically uses ≈60 of them); the typo `process.table.pluin` is real.

---

## ⛔ The defects that pass every offline gate

`validate`, `crud verify --db` and `coverage` read the export against itself. These six are correct
**as JSON** and wrong **on screen** — each one shipped in a delivered project, and each was found by a
human clicking, not by a gate. Read them before you build, not after the owner calls.

| What the user sees | Why nothing caught it | Where |
|---|---|---|
| A line added to a document shows BLANK reference columns until the document is saved and reopened | the picker stores `{"id": …}`; the grid column reads another table, which `json_agg` fills only on READ — so a test against a SAVED document is green either way | [02 §7.0b](02-form-controls-reference.md) |
| A dependent dropdown inside a LINE form never populates | events attach only on a regular form, not a line form, so a line form's controls get no behaviour at all — the mapping exports, validates, displays, and nothing fires | [02 §eventComponentMappings](02-form-controls-reference.md), [25](25-form-settings-validation-and-events.md) |
| A queue filter "works" but returns the whole table | `ignoreNull` evaluates TRUE when the value does not resolve, so a filter that was never applied looks exactly like one that matched everything — testing with a value that matches every row proves nothing | [05 §0c](05-crud-tree-and-process-table.md) |
| The queue COLUMN shows the new status while the FILTER still finds the old one | the index is written from a snapshot taken before the user task completes; the column renders from the document archived after the engine ran | [05 §0d](05-crud-tree-and-process-table.md) |
| A header total disagrees with its own lines — but only on some documents | the invariant was written as `(header, line, amount)` while the recompute method carries a CONDITION (`CASE WHEN qty_returned > 0 THEN …`); the wrong invariant reads green until that condition first fires, and hides the real defect meanwhile | [19 Phase 1b](19-build-decision-procedure.md) |
| A saved-but-unsent document shows a DERIVED column that contradicts its own numbers | the recompute is wired into `submit`/`post` only, so until the document is sent the register renders the column's DEFAULT next to the inputs it is supposed to summarise — and every test that reads a register judges seeded or already-sent rows, where the number happens to be right | [19 Phase 1c](19-build-decision-procedure.md), [30 §2.5 #14](30-live-test-bugfix-and-autotest.md) |

Two of the six carry a **runnable check** over your own export — the blank reference columns and
the duplicate headings in [02 §7.0b](02-form-controls-reference.md), and the un-recomputed derived
column in [19 Phase 1c](19-build-decision-procedure.md). Both are stdlib-only and both must print an
empty list; prove each one non-vacuous by breaking the export on purpose and watching it fail. The
other four have no offline check at all — they need one scenario each in `test-scenarios.md`
([26 §5](26-orchestration-and-testing.md), [30 §2.5](30-live-test-bugfix-and-autotest.md)), driven
against a running tenant.

---

## Provenance

Every statement in this library was cross-checked against the platform source (the Dokie application, the mrjun
CMS library and the richwicket UI framework) and against real, working project exports. The build the library was
last verified against is stamped in [23 §3](23-distribution-and-known-gaps.md). Where older platform documentation
diverges from the code or from what an export actually contains, the code/export takes priority — the prose docs
are outdated in places (wrong paths, invented plugins, a `.dokie` extension instead of `.mrjun`).

When you need ground truth for your own project, the authority is **your** unpacked export: `jq` over
`branches.json` / `rep-objects.json` / `dynamic-cruds.json` answers "what does this really look like" faster than
any prose, and `python3 tools/mrjun.py inspect --project ./app` prints the counts for everything in it.
