# 24 · HTML Component Studio — `nct.html.plugin` as a real component (libraries, isolated JS, rule/BL calls, per-theme CSS, breadcrumb actions)

> 📐 **Field evidence — when a hand-built console is justified, and the anatomy of one that works:** [09-studio-components.md](references/09-studio-components.md) · [10-visual-design.md](references/10-visual-design.md). Measured across four delivered projects, domain removed; it says which of this doc's options production chose, and where it contradicted them.

> **Scope.** Everything you need to ship a hand-authored interactive component inside a `.mrjun`: the
> `properties.studioModel` schema, the complete `ctx` runtime surface (including the **breadcrumb-button API**
> and **`ctx.include`**), which scripts a component actually runs,
> how author JS reaches rules and business logic, lifecycle/teardown, wait UX, localization,
> **per-role behaviour** (any requirement phrased "for role X…" → §9a), vendoring library
> files, and a full worked example. **Read it before** you decide to hand-build a screen — §1 is the
> decision, not the syntax. This EXTENDS [14 §1.1](14-plugin-catalog-all.md) (the classic raw-HTML plugin and
> the `<plugin>` tag): the Studio is **purely additive** — a node with no `studioModel` renders byte-for-byte
> as before (the plugin hands back the raw `html` property untouched, with no wrapper and no runtime).
> **Not here:** a component kept in a HEADER ACTION's popup or a FOOTER POPUP (the same `html` + `studioModel`, in an
> item — a page's or the branch's — instead of on a node of its own) → [37](37-header-actions-and-footer-popups.md); the theme/CSS
> token contract → [24a](24a-theming-and-dark-mode.md); the `<plugin>` embedding
> grammar and component reuse → [24b](24b-html-composition-and-plugin-tags.md); server-paged tables inside a
> component → [24c](24c-html-data-tables-and-paging.md); the `<include>`/`<plugin>` tag grammar →
> [24b](24b-html-composition-and-plugin-tags.md); how to lay a component out across documents and scripts and
> when splitting is worth it → [24d](24d-html-component-structure.md); the same component as the INPUT of a form
> field — `dynaform.form.html.field.plugin`, its value types and `ctx.field` → [24e](24e-html-field-control.md).

| | |
|---|---|
| Plugin name | `nct.html.plugin` (display name "Html") — the same node type as a plain HTML block; it becomes a *component* the moment `properties.studioModel` is present |
| Config slots | `properties.html.stringValue` (STRING) — the **"main" document**;  `properties.studioModel.stringValue` (STRING holding JSON) — the component project (libs/docs/scripts/css) |
| Editor | a tabbed authoring panel (documents · scripts · libraries · CSS) reached from the node's gear icon as author/admin |
| Runtime | one small runtime is loaded once per page and mounts every component on it — after a **full page render and after an ajax re-render**, so a component delivered inside a tab or a re-rendered panel still mounts; a component whose mount runs before the runtime has finished loading is mounted as soon as it is ready |
| UI group | `Common` |

> **🔧 Tooling.** For these entities run the [`tools/mrjun.py`](tools/mrjun.py) commands instead of hand-editing JSON:
> `node add --parent <slot> --plugin nct.html.plugin --name "<Screen> UI" --identifier <symbolic>`,
> `node set-studio <id> --json @studioModel.json` (writes `properties.studioModel`; same STRING-holds-JSON
> mechanism as `set-model`), `asset add <relpath> <localfile>` / `asset ls` (vendor a library file through
> `tenant-files/`), `find --plugin nct.html.plugin`, `show node <id>`,
> `rule add --name "<Screen> Data" --type EXECUTION_RULE --context <ctx> --script @screen.groovy`.
> Every entity command takes `--project <unpacked-dir>` (`unpack`/`pack` take positional paths instead).
> ⚠️ `show node` decodes only the `settings`/`model` slots — `studioModel` prints as
> one escaped string, so read it back with `python3 -c 'import json,sys;print(json.loads(...))'` or keep the
> `studioModel.json` you fed to `set-studio` as the source of truth.
> Full index and rules — [`tools/README.md`](tools/README.md);
> before re-importing — `mrjun.py validate`, then `mrjun.py pack <dir> out.mrjun`.

**Philosophy.** This is the platform's **escape hatch for the 10 %** (visual builders for the 90 %, code for the
10 %). Author JS runs **first-party** — the runtime header says so verbatim: *"Trust model is FIRST-PARTY: this is
NOT a security sandbox"*. Libraries are CDN-first (no npm); uploaded files ride
`tenant-files/`. Author JS reaches the server **only** through the sanctioned Wicket channel
(author JS → the plugin bridge → a server-side service) — never a direct browser REST call.

---

## 1 · What this is, and when to reach for it instead of the visual builder

### 1.1 The 90/10 rule

The stock plugins already answer the overwhelming majority of screens, and each one you use for free carries a
long tail of behaviour you would otherwise have to write yourself:

| Need | Stock answer | What you get for free |
|---|---|---|
| List / create / edit / delete one entity | `crud.table.plugin` + a form group → [04](04-crud-table-plugin.md), [06](06-form-groups-and-mapping.md) | server paging, filters, row+header actions, role gating, per-locale column captions, drafts, validation, audit |
| A hierarchy | `crud.tree.plugin` → [05](05-crud-tree-and-process-table.md) | lazy children, same action model |
| A chart / KPI / dashboard | `chart.js.plugin` (+ `global.replacement.plugin` filter bar) → [22](22-charts-params-and-filters.md) | query params, cross-filter, theme-safe rendering |
| Page layout, cards, grid | a **classic** `nct.html.plugin` (no `studioModel`) + `nct.parsis.plugin` slots → [01](01-content-model-and-pages.md), [24b](24b-html-composition-and-plugin-tags.md) | server-rendered children, authoring UI, reuse |
| Process/task workbench | `process.table.pluin`, workflows → [07](07-workflows-and-tasks.md) | BPMN, user tasks, history |

**Reach for a studio component only when at least one of these is true:**

1. **One screen must fuse several entities into a non-tabular workspace** — e.g. a KPI strip + a list + a
   lifecycle timeline + an inline create form, all from ONE server call. Stock plugins cannot do that on one
   page: the ⛔ *one table per page* rule ([04](04-crud-table-plugin.md), enforced by `mrjun.py validate`)
   forbids stacking two tables, and each stock plugin fetches independently.
2. **The interaction is not "row → form"** — a board, a canvas, a map, a calendar-like grid, a wizard, a
   drag-and-drop planner, a diff viewer.
3. **You need a JS library** (d3/echarts/…) or a bespoke rendering that no plugin config can express.
4. **You need page-level actions whose behaviour is code**, not a CRUD action — see §7.

**Do NOT reach for it when** the ask is really "list + CRUD one entity" (you will spend a week reimplementing
paging, filters, validation, localization and role gating, badly), or when it is a chart (→ [22](22-charts-params-and-filters.md)),
or when it is only layout (a classic html plugin with no `studioModel` is the right tool — §12).

### 1.2 The cost you take on

Everything the platform did for you becomes yours: **paging and filtering** ([24c](24c-html-data-tables-and-paging.md)),
**validation**, **localization** (§9 — every text written as `ctx.t('…')` or `data-i18n`), **theming across 5 skins** ([24a](24a-theming-and-dark-mode.md)),
**empty/loading/error states** (§4.4), **teardown of your own listeners** (§6), and **accessibility**. Offline
`validate` checks that the `studioModel` *parses*, that every `libNames` entry is declared, that asset
paths are relative, that the component's `<include>` graph resolves (§3.2), in a multilingual project it WARNs on a
`ctx.t(…)` whose text is not one literal and on a `data-i18n` mark in a plain html block (§9), and it WARNs on bare
colour literals in the **all-themes** `css.byTheme["*"]` block only
(per-skin blocks and every chart's CSS are never scanned — [24a](24a-theming-and-dark-mode.md) §9). It can
**not** tell you that
`ctx.callRule('<Screen> Data')` names a rule that exists, and — beyond the include graph it now walks (§3.2) — it
does not expand a single include, so nothing that only exists *after* expansion is checked.
And a customer can no longer change the screen from
the authoring UI: every future field is a code edit.

> **Good default.** Keep the entity's normal `crud.table.plugin` page **and** its form group. Add the studio
> component as a *cockpit/console* page on top: read-optimised, action-rich, fed by one EXECUTION rule.
> If the component breaks, the boring page still runs the business.

---

## 2 · Export schema — `properties.studioModel.stringValue`

The value is a JSON string; the platform reads it as JSON, coalescing a stored
`null`/`""` to an empty model. Shape:

```jsonc
{
  "libs": [                      // named, reusable asset bundles
    {
      "name": "d3",              // the key you use as ctx.libs.d3. REQUIRED, unique per component
      "enabled": true,           // default true; disabled libs are dropped from the mount payload
      "order": 0,                // sorts the libs array server-side. NOT a load barrier — see §12
      "globalVar": null,         // for a JS_CLASSIC (UMD) lib: window[globalVar] becomes ctx.libs[name]
      "assets": [
        { "kind": "JS_ESM",      // JS_ESM | JS_CLASSIC | CSS | FONT; default JS_ESM
          "url": "https://cdn.jsdelivr.net/npm/d3@7/+esm",  // absolute CDN url
          "path": null,          // OR a vendored file, RELATIVE to the tenant root: "studio/<lib>/<file>".
                                 //    url WINS when both are set.
          "fileName": null,      // original upload name; stored, never rendered
          "entry": true,         // the ESM module whose namespace becomes ctx.libs[name]
          "order": 0 }           // assets of ONE lib load strictly sequentially in this order
      ]
    }
  ],
  "docs": [                      // ADDITIONAL documents. "main" is the html property, NOT listed here
    { "name": "detail",          // stored WITHOUT an extension; addressed as "detail.html" by includes.
                                 //    a doc literally named "main" is DROPPED from the mount
      "html": "<div class=\"x-detail\"></div>" }   // no enabled flag, no order; duplicate names collapse
  ],
  "scripts": [                   // author JS; ALL scripts that RUN share ONE scope — which ones run: §3.2
    {
      "name": "main",            // stored WITHOUT an extension; included as "main.js".
                                 //    appears only as a `//# script: main` comment in the compiled body
      "code": "…",
      "enabled": true,
      "order": 0,                // concatenation order in legacy mode (§3.2)
      "libNames": ["d3"]         // libs that must resolve BEFORE this script runs
    }
  ],
  "css": {                       // per-theme CSS, auto-scoped to this instance's wrapper
    "byTheme": {
      "*": ".x-card{padding:8px}",     // ALL_THEMES, emitted first
      "Dark Blue": ".x-card{…}"        // an exact Skin display name; only the ACTIVE skin's block is emitted
    }
  }
}
```

**Names are STORED bare and DISPLAYED with an extension.** `docs[].name` and `scripts[].name` keep holding
`detail`, `charts/bar`, `main` — exactly as they always did. **There is no schema change and no migration:** every
existing `.mrjun`, every `ctx.showHtml('detail')` call and every folder path keeps working untouched. What changed
is presentation — the studio now *shows* those names as `main.html`, `charts/bar.html`, `boot.js` in the document
and script navigators and in the rename field, and rename accepts either spelling and stores the bare one. A `/`
in a name is a **display folder** in the navigator, not a path: no traversal, no `..`, no relative resolution.

> ⚠️ **`<include src="…">` and `ctx.include(…)` REQUIRE the extension — a bare name is refused, not guessed.**
> Documents and scripts are two independent name spaces, so one component may legitimately hold a document
> `report` **and** a script `report`; an extension-less `src` cannot choose between them. `.html`/`.htm` selects a
> document, `.js`/`.mjs` a script, and `main.html` addresses the plugin's own `html` property. Symptom of getting
> it wrong in markup: the tag leaves only an HTML comment in the page source and the studio reports a warning —
> no exception, no console error, just a section missing from the screen. From
> `ctx.include` the same mistake **rejects**. `ctx.include` is §3.1, script selection is §3.2, the tag's full
> grammar is [24b §2.7](24b-html-composition-and-plugin-tags.md), the file layout is
> [24d](24d-html-component-structure.md).

Wrapped as an ordinary content property in `branches.json`:

```json
"studioModel": {
  "key": "studioModel", "propertyType": "STRING", "required": false, "hidden": false,
  "stringValue": "{\"libs\":[],\"docs\":[],\"scripts\":[{\"name\":\"main\",\"code\":\"const d=await ctx.callRule('Screen Data',{});\",\"enabled\":true,\"order\":0,\"libNames\":[]}],\"css\":{\"byTheme\":{\"*\":\".x-page{padding:12px}\"}}}",
  "localizedStringValue": {}, "arguments": {}
}
```

**Defaults and emptiness.** The model is "empty" when `libs`, `docs`, `scripts` are all empty **and** every
`css.byTheme` value is blank. It deliberately does **not** look at the `html` property. *Studio-active* is simply
"not empty" — that single boolean decides wrapper, runtime, head CSS, mount payload **and** whether the breadcrumb
bridge answers at all (§7.5). A trivial `{"libs":[],"docs":[],"scripts":[],"css":{"byTheme":{}}}` is therefore
*classic* — harmless, but noise; it accumulates by the dozen on auto-generated `gen_row_*`/`gen_slot_*`
form-layout nodes.

> ⛔ **A studio-active node whose `html` property is unset renders EMPTY.** The two modes differ in their default:
> a *classic* node with no `html` falls back to the platform placeholder `<div>Html content here</div>`, while a
> studio-active node falls back to `""` (so `docs["main"]` is empty too). Symptom: you add scripts, reload, and the
> component is an invisible empty wrapper with no console error — your JS then fails on the first
> `ctx.root.querySelector('.x-…')` returning `null`. **Always author the main markup in `properties.html`**, even
> if it is only the containers your JS fills (§11 step 2). `validate` does not catch it.

**Skin keys for `css.byTheme`** are the exact `Skin` display names — `Standard`, `Dracula`, `Forest`,
`Dark`, `Dark Blue` (space!) — or `"*"`. Only `"*"` **plus the currently active skin's** block is emitted (the
active skin is the logged-in user's stored `skin` preference, defaulting to `Dark`); an unmatched key is
silently ignored. Four of the five skins are dark. **Prefer one `"*"` block written against theme tokens** — the
full token contract, the `:root/html/body` rewrite and the `@keyframes` exemption are in
[24a](24a-theming-and-dark-mode.md).

---

## 3 · The runtime API — the complete `ctx` surface

Each **selected** script (§3.2 — by default that is every enabled one) runs **after the host HTML and its
server-rendered `<plugin>` children have rendered**, in ONE shared `AsyncFunction` body per component instance. The runtime calls it as
`fn.call(ctx, ctx, ctx.libs, ctx.contextData, D)` — so the injected parameters are
`(ctx, libs, contextData, dokie)` and **`this === ctx`**. `AsyncFunction` means **top-level `await` is legal**.

This table is the whole surface — `ctx` has nothing else:

| `ctx.*` | Meaning |
|---|---|
| `ctx.id` / `ctx.name` | the content **identifier** of this node (both are the same string) — see the ⛔ below when it is unset |
| `ctx.root` | this instance's wrapper element `#dokie-plug-<markupId>` — scope every DOM query to it |
| `ctx.contextData` | frozen projection of the live form/CRUD context; `{}` standalone — §5 |
| `ctx.libs[name]` | resolved library value (ESM entry namespace, or `window[globalVar]`, else `null`) |
| `ctx.bus` | page-global event target shared by every component (usually an `EventTarget` — see the shim note below) |
| `ctx.byName(n)` / `ctx.all()` | another component's exported `ctx.api`, keyed by **identifier** |
| `ctx.getHtml()` / `ctx.setHtml(html)` | read / **replace** `root.innerHTML` — destructive, see §6.4 |
| `ctx.showHtml(docName)` | swap in a `docs[]` document via `innerHTML` — **client-side only**; takes `'detail'` or `'detail.html'`; unknown name → `console.warn`; §6.4 |
| **`await ctx.include(doc, sel[, opts])`** | insert a **server-rendered** document — its own includes expanded, its `<plugin>` tags live — into a target element; §3.1 |
| `ctx.docNames()` | `["main", …]` |
| `ctx.activeDoc` | writable string; `showHtml` sets it |
| `ctx.on(evt, fn)` | bus listener, **auto-removed at teardown** (and refused after teardown — §6.3) |
| `ctx.emit(evt, detail)` | dispatch a `CustomEvent` on the bus |
| `ctx.onCleanup(fn)` | register a teardown callback — §6 |
| `await ctx.callRule(rule, input)` | run an EXECUTION rule — §4 |
| `await ctx.callBl(alias, method, args)` | run a dynamic-CRUD method — §4 |
| **`ctx.breadcrumb.*`** | declare page-title-bar buttons — §7 |
| **`ctx.addBreadcrumbButton(def)`** | alias of `ctx.breadcrumb.add(def)` |
| **`ctx.busy(elOrSelector, {block})`** | show the platform wait indicator, returns `done()` — §8 |
| `ctx.api` | your export object; published as `window.Dokie.plugins[ctx.name]` |
| `ctx.field` | the form value of an **Html Field** component (`value`, `set`, `type`, …) — [24e](24e-html-field-control.md) §3; `null` in an html block |
| `ctx.settings` | an **Html Field**'s own settings — read in the field, read/written in its settings sections (`get`, `set`, `values`, `onChange`) — [24e](24e-html-field-control.md) §5; `null` in an html block |
| `ctx.catalog` | in an Html Field's settings section only: the project's rules, CRUDs, fields, methods, contexts to bind the field to — [24e](24e-html-field-control.md) §5.2; `null` elsewhere |
| `ctx.locale` / `ctx.lang` | the reader's locale key (`ru_RU`) and language (`ru`) — the value a rule this component calls reads as `service.global.locale.getKey()` — §9 |
| `ctx.locales` / `ctx.defaultLocale` | the project's locale keys, the default first, and the default itself — the language your texts are written in — §9 |
| **`ctx.t(text, ...args)`** | the text in the reader's language, **synchronously** (no `await`) — §9 |
| `ctx.translate([elOrSelector])` | apply the `data-i18n` marks inside markup a script inserted (default: the root) — §9 |
| `ctx.user` | the signed-in reader `{id, email, firstName, lastName, name, roleGroups, roles}`, frozen; `null` for an anonymous visitor — and for every component whose scripts never mention `user` or `security` (the page only carries the reader to a component that reads it) — §9a |
| `ctx.toast.success/info/warning/error(text[, title])` | the platform's toasts; the text is shown as text, never as markup |
| **`ctx.service.*`** | the Groovy rule's `service`, as far as a browser can offer it — §3.3 |
| **`ctx.socket.*`** | the project's live channels — `on(channel, fn)` / `off` / `send(channel, data, to)` / `state` / `available` — §3.4; `available` is `false` for a visitor, on-prem, or when the scripts never name `socket` |

Page-global registry:

```js
window.Dokie.__v        // runtime version marker — 3 since ctx.include, 4 since ctx.field, 5 since ctx.settings/ctx.catalog, 6 since ctx.t/ctx.locale/ctx.user/ctx.service, 7 since ctx.socket; guard on it, see below
window.Dokie.plugins    // identifier -> the ctx.api of the most recent instance of that component
window.Dokie.libs       // lib name -> the loaded library, page-wide (first requester wins)
window.Dokie.bus        // the cross-component event bus behind ctx.bus / ctx.emit / ctx.on
```

Everything else on the object is runtime bookkeeping (per-instance mount state, asset de-duplication,
breadcrumb sync) — do not read or write it: it is not part of the author surface and changes without
notice.

`__v` exists so author code can survive a browser holding a **cached older runtime**: without a guard the first
`ctx.<new thing>` is a bare `TypeError`, and because all of an instance's scripts share ONE `AsyncFunction` that
aborts the whole author program, not just the new call. Compare against the feature you need: a runtime reporting
`2` has the breadcrumb API (§7) but **no `ctx.include`**; `3` has `ctx.include` but **no `ctx.field`**; `4` has
`ctx.field` but **no `ctx.settings` / `ctx.catalog`**; `5` has those but **no `ctx.t` / `ctx.locale` / `ctx.user` /
`ctx.toast` / `ctx.service`**; `6` has those but **no `ctx.socket`**. The idiom
the runtime itself documents:

```js
if ((window.Dokie.__v || 0) < 3) {          // old cached runtime: ctx.include may be missing
  ctx.root.querySelector('.x-body').textContent = 'Please reload this page (Ctrl+F5).';
} else {
  await ctx.include('detail.html', '.x-body');
  syncBar();
}
```

> ⛔ **`ctx.el` and `ctx.data` do not exist.** The DOM root is **`ctx.root`** and the context projection is
> **`ctx.contextData`**. `ctx.el` is simply `undefined`, so the first
> `ctx.el.querySelector(…)` throws `TypeError: Cannot read properties of undefined` inside the AsyncFunction;
> the runtime catches it and logs
> `[Dokie] runtime error in "<identifier>"` — **the component renders its static HTML and then does
> nothing**, with no server-side error. `mrjun.py validate` does not catch it (it never parses your JS).

> ⛔ **Always give the node an identifier.** `ctx.id`/`ctx.name` is the content **identifier**, but when the node
> has none the plugin falls back to the numeric content **id** (e.g. `"10473"`) — which is assigned by the
> database and differs after every re-import. Consequences: `ctx.byName('<entity>_ui')` in a sibling component
> returns `undefined` (no error, just a dead integration), and `window.Dokie.plugins` is keyed by a number nobody
> can predict. Set it once at creation: `mrjun.py node add … --identifier <entity>_ui` (§11).

> ⚠️ **`ctx.bus` is not guaranteed to be a real `EventTarget`.** On engines where `new EventTarget()` throws
> (older Safari/WebViews) the runtime falls back to a minimal shim with only `addEventListener` /
> `removeEventListener` / `dispatchEvent`. The shim ignores the options bag, so `{ once: true }`,
> `{ signal }` and capture do **nothing** — a `once` listener keeps firing. Use `ctx.on()` (auto-removed at
> teardown) and unregister explicitly rather than relying on listener options.

Also absent by construction, so do not plan around them: **no tenant / skin** on the mount payload (it carries
`id, domId, activeDoc, docs, libs, scripts, contextData`, the reader's language with the component's texts already
translated, the signed-in reader (when the scripts read it), the socket ticket (when the scripts name `socket`), and the page-path prefix — and `field` / `settings` on an Html Field and its
settings sections, [24e](24e-html-field-control.md));
no DOM-query or event-delegation helper; no way to ask Wicket to re-render anything (the plugin's server-side
refresh is not reachable from author JS); no `onMount`/`onDestroy` hooks other than
`ctx.onCleanup`.

### 3.1 `ctx.include(doc, selector[, opts])` — pull in a document, server-rendered

```js
const el = await ctx.include('detail.html', '#host');           // REPLACES the target's content
await ctx.include('row.html', '#list', { mode: 'append' });     // appends instead
```

* **It renders on the server**, exactly like the static `<include>` tag: the document's own includes are expanded
  and its `<plugin>` tags come back as **real, live child components**. That is the whole point — and it is the
  only way to bring a `<plugin>` into the page after mount, because `ctx.showHtml` cannot (§6.4).
* **The document name must carry `.html`** — `'detail.html'`, never `'detail'` (§2).
* **`selector`** may be a CSS selector string — resolved **inside `ctx.root` first, then document-wide** — or a
  jQuery object, or an element.
* **Replace is the default**; `{ mode: 'append' }` adds instead of replacing.
* It **resolves with the inserted element** and **rejects with an `Error`** — missing document, no matching
  element, a cycle, a limit. It **always settles**, so `await` it inside `try/catch` like any bridge call (§4.4).
* **Runtime cycle guard:** a document that is already open *above* the target element is refused. Nesting is
  capped at **10**, and at **50** included documents per component instance.
* **Cleanup is automatic:** the nodes it inserted are removed when the component re-renders, so a Wicket AJAX
  refresh leaves no orphaned copies (§6.2).

> ⛔ **Including OVER server-rendered components destroys them — same failure as §6.4.** Replace mode overwrites
> whatever the target holds, and if that includes live `<plugin>` children their DOM goes while Wicket still tracks
> them server-side: the embedded table/chart/form vanishes and later ajax updates land nowhere. The runtime warns
> **only** when the target holds another *studio* HTML component. Replacing over an embedded **stock** plugin — a
> chart, a table, a form — is completely **silent**: no warning, no error, the component simply disappears until a
> full page reload. **Fix:** include into an **empty** container, or use `{ mode: 'append' }`.

### 3.2 Which scripts run — legacy mode and include mode

A component is in exactly one of two selection modes, and the mode is decided by the documents, not by a setting:

* **Legacy — the default, and unchanged.** If **no** document reachable from `main.html` contains an
  `<include src="….js">`, **every enabled script runs**, in the studio's own up/down ordering (`scripts[].order`).
  This is exactly how it worked before includes existed: **nothing built before this changes behaviour.**
* **Include mode.** As soon as one document declares a script include, **only included scripts run**, in the order
  the `<include src="….js">` tags appear, depth-first from `main.html`. The `enabled` switch still wins — an
  included-but-disabled script stays off. What declares the mode is the **extension**, not the resolution: a
  `src` ending `.js` that names **no** script of the component still flips it, so one misspelt include in a
  component whose whole manifest is that tag leaves the program **empty** — markup renders, no JS runs
  ([24d](24d-html-component-structure.md) §3.2).
* **Reachability is a fixpoint.** A document reached only through a **literal** `ctx.include('x.html')` in a
  script contributes its own script includes too.
* Unchanged in both modes: **all selected scripts of one instance are still ONE program in one shared scope**
  (§12). Includes decide *which* scripts run, never *how* they run.

> ⚠️ **Switching modes is a cliff, not a slope.** The first `<include src="boot.js"/>` you add *anywhere* in the
> component silently demotes every script you did not include: they stay `enabled` in the model and simply never
> execute. Symptom: half the screen stops working the moment you split one document, with a clean console. The
> studio warns about an enabled script that nothing includes (§12), and so does `validate`, as a WARN — read it.

> ⛔ **`mrjun.py validate` CHECKS THE INCLUDE GRAPH — AND NOTHING THAT NEEDS EXPANSION.**
> **Mechanism:** it walks every studio component from `main.html`, resolving each `<include src>` and each
> **literal** `ctx.include('…')` by the same extension rule the platform uses. An include **cycle** is an
> **ERROR** (printed as the loop path, `main.html -> a.html -> a.html`); an extension-less `src`, an `src` that
> names no document/script of the component, an enabled script nothing includes (in include mode), and an include
> mode in which **no** script include resolves at all — an empty program — are **WARNings**.
> **Symptom when it stays silent:** it never expands anything, so an `<include>` inside a `<plugin>`, a
> `<plugin id>` that only collides after expansion, the depth-20 / 500-tag / 2 000 000-character limits, and a
> computed `ctx.include(name + '.html')` are all invisible offline — each renders an HTML comment
> (`<!-- dokie: … -->`) or silently drops content, never an exception.
> **Caught by `validate`?** **Cycle: yes (ERROR). Dangling / extension-less / never-run script: yes (WARN).
> Everything above: no.**
> **Fix:** run `validate` before every pack; then live-render and search the page source for `dokie:`.
> **Rule: `validate` green means the graph resolves, not that the expansion is what you meant.**

### 3.3 `ctx.service` — the rule's `service.*`, in the browser

The same names, arguments and results as in a Groovy rule ([16](16-groovy-service-api.md)), so a line written for
a rule — a date pattern, a rounding, a role check — means the same in a component (a TEXT is the exception: write it
with `ctx.t`, §9). Everything answers **at once**, except the two that go to the server, which answer a `Promise`.
Anything not in this table is not there:

| `ctx.service.*` | What it does |
|---|---|
| `global.locale.getKey()` / `getLanguage()` / `getLocale()` | `'ru_RU'` / `'ru'` / `{language, country, toLanguageTag()}` — the reader's |
| `global.locale.message(text, ...args)` | **is `ctx.t`** (§9) |
| `global.locale.localized(row, '<field>'[, localeKey])` | a CRUD row's localized field in the reader's language: `row.localize[field][locale]`, then its language, then any key of that language, else `row[field]` (§9) |
| `global.formatting.date.format(date, pattern)` | Java pattern letters (`dd.MM.yyyy HH:mm`, `d MMMM yyyy`, `EEE`, `LLLL`, `'quoted'`); month and day names in the **reader's** language; no pattern = the reader's medium date. Takes a `Date`, epoch millis or ISO text (`'2025-03-01'` is that day locally) |
| `global.formatting.date.parse(text, pattern)` / `now()` / `addDays(date, n)` | the same letters read back — **throws** on text that does not fit, like the rule's |
| `global.formatting.number.format(value[, decimals])` | grouped the reader's way (`1 234,50`); with `decimals`, exactly that many |
| `global.formatting.number.formatCurrency(amount, '<ISO>')` / `formatPercent(v)` / `round(v, d)` | as in the rule, but in the reader's language |
| `global.formatting.text.*`, `global.validation.*`, `global.conversion.*`, `global.collection.*` | as in the rule — except that `collection.transform.sortBy` / `unique` return a **copy** (the rule's change the list itself), and `aggregate.sum` of an empty list is `0` |
| `security.user()` | `ctx.user` |
| `security.hasAnyRoleGroup(...)` / `hasAllRoleGroups(...)` / `hasAnyRole(...)` / `hasAllRoles(...)` | the reader's groups and roles — names or one array; for **drawing** per person, never as the protection (§9a) |
| `await rule(name, input)` | `ctx.callRule` (§4) — unlike the rule's one-argument `service.rule(name)`, it takes the input object the called rule reads |
| `await crud.<alias>.<method>(...args)` | `ctx.callBl` with each argument as one argument of the method: `crud.<alias>.find({active: true})`. Like `ctx.callBl` it carries **no locale**: a method reached this way answers `message('…')` as written and `localized(…)` with the base field — use `rule(…)` for a locale-aware answer |
| `redirectPage('<projectAlias>/<page>')` | opens a page of this project — the path a rule's `service.redirectPage` takes, refused the same way (a full URL, `..`, a scheme); the browser goes there at once |

**Not here, on purpose — call a rule for these:** `service.global.rest` (the browser has `fetch`; a server-side
proxy would hand every visitor of a public page an outbound HTTP client), `service.store` (a store the browser could
write is a store no rule could trust again), and everything that acts on OTHER people or on the platform:
`notification`, `access`, `pubsub`, `security.users` / `security.roleGroups`, `rimm`, `workflow`, `report`,
`mailbox`, `enums`, `actionName` / `actionId`.

> ⚠️ **Formatting speaks the reader's language here, and the server's in a rule** — except a rule's
> `number.format`, which follows the caller's locale too. The same `formatCurrency(1234.5, 'EUR')` answers in the
> server's locale in a rule (`€1,234.50` on an English server) and `1 234,50 €` in a Russian reader's component. For
> display that is what you want; never compare or parse a formatted string. Digits are always Latin.
>
> ⚠️ **`ctx.locale` is a locale KEY (`ru_RU`), not a language tag.** `new Intl.NumberFormat('ru_RU')` throws. A
> library that wants a tag gets `ctx.lang` (`'ru'`) or `ctx.service.global.locale.getLocale().toLanguageTag()`
> (`'ru-RU'`).
>
> ⚠️ **`date.format` reads Java's letters** — `G y Y M L w W D d F E u a H k K h m s S z Z X`, `'quoted'` text,
> `''` for a quote — and an unquoted letter outside that list throws, as in Java (write `'T'`, not `T`). `Y`/`w`/`W`
> are ISO weeks here (Monday first); a rule's follow its server's locale and can differ around New Year. A month
> written alone (`MMMM`) takes its standalone form (Russian «январь»), inside a date its date form («15 января»).
> `date.parse` reads from the start and ignores what follows; a year of exactly two digits under `y`/`yy` lands
> within 80 years before and 20 after now.

---

### 3.4 `ctx.socket` — live channels (the project's WebSocket)

One WebSocket per PAGE, opened by the first `on`/`send` of any component (and by the header bell), closed when nothing
needs it; it reconnects by itself and listens again. The page needs no key and no address: the server put a ticket of
the signed-in reader into the payload — **only for a component whose scripts name `socket`**, and only for a signed-in
reader (a visitor gets `ctx.socket.available === false`, and a send is `login_required`). The on-premises application
serves no live channels: there `available` is false too, `on` listens to nothing and a send answers `unavailable` — check
`ctx.socket.available` before offering a live feature.

```js
// listen — what is addressed to this reader (e-mail, role group, everyone) on the channel; ends with the component
const off = ctx.socket.on('orders.changed', (data, message) => {
  // message = {id, channel, data, from: {kind: 'user'|'rule'|'key'|'platform', email, name, key, rule}, sentAt}
  reloadRow(data.id);
});

// send — ONLY on a channel the author DECLARED (Settings → Developer → API → WebSocket channels) for senders like
// this reader; a Promise of the channel's listener rule's value (undefined where the channel relays)
try {
  const answer = await ctx.socket.send('chat.room-7', { text }, { users: [peerEmail] });   // or {roleGroups: [...]}, {everyone: true}
} catch (e) {
  // e.code: channel_not_declared | not_allowed | validation_failed (the rule's own words in e.message) |
  //         rule_failed | rate_limited | too_large | unavailable | login_required | timeout | closed | bad_request
  ctx.toast.error(e.message);
}
ctx.socket.state       // 'idle' | 'connecting' | 'open' | 'closed' | 'signed-out' | 'unavailable'
```

Rules the server enforces, so the script never has to: the sender is stamped by the server (`message.from`), never what
the script says; recipients are inside the project; the socket that sent a message never gets it back (the sender's
other tabs do); **live only** — a reader who is not on the page misses it, so load the data on mount and let a message
only say "look now"; a message may very rarely arrive twice — `message.id` tells. A channel name is lower-case words
joined by `.` or `-` (2–64 characters); `on` throws at once for a bad one. Listening is free on any channel; a rule
sends with `service.socket.send` ([16](16-groovy-service-api.md) §2.20) on any channel, declared or not. The listeners
of a component end with it (§6.3) — no `onCleanup` needed.

## 4 · Calling rules and business logic

Both go **author JS → the plugin bridge → a server-side service** and both return a `Promise`. All three
listeners (`dokieCallRule`, `dokieCallBl`, `dokieBreadcrumb`) are added **unconditionally**, even on a classic
node — but only the first two do work there; the breadcrumb one refuses unless the studio is active (§7.5).

### 4.1 `ctx.callRule(ruleNameOrIdentifier, inputObject)` — the workhorse

```js
const data = await ctx.callRule('<Screen> Data', { entityId: 42, mode: 'open' });
```

* **Resolution**: the server tries `findByIdentifier` first; otherwise a fuzzy
  `findAll(ruleName=…)` from which **only an exact case-insensitive NAME match** is accepted. It never
  falls back to "first row" — an unresolvable token returns `{"ok":false,"error":"Rule not found: <token>"}`.
  Prefer the **identifier**; a display name is fine but renaming the rule in the UI silently breaks the
  component.
* **Marshalling**: every top-level field of the input object becomes its own
  attr, **then** the whole object is set under the reserved key `input` — in that order, so a field literally
  named `input` cannot clobber the whole-payload contract.
* **Locale**: the server stamps the session locale onto the rule context before executing (the value is the
  page's locale as `language_COUNTRY`, e.g. `en_US`/`hy_AM`) — the same value the component itself has as
  `ctx.locale` (§9). Read it in Groovy with **`service.global.locale.getKey()`** ([16](16-groovy-service-api.md)) —
  it holds for the rule's whole body, including the rules and methods it calls — and answer sentences with
  **`service.global.locale.message('…')`**, which translates exactly as `ctx.t` does. ⛔ **`context.data.localeKey`
  returns `null`** —
  `context.data.<x>` is an *attribute* lookup (it asks for the attribute `"localeKey"`)
  and nothing ever writes an attr by that name. The raw field is reachable as
  `context.contextData.localeKey` if you prefer it.
* **Return value** = the rule's `returnValue` — the value of an **explicit `return`**. The executor appends
  its own `return null` after your body, so a bare final expression is discarded and the component silently
  receives `null` ([08](08-groovy-rules-and-context.md)). Use an **EXECUTION_RULE** (a PREDICATE only ever
  returns a boolean).
* **Access**: the call passes the RULE's execution access, checked by the executor for the viewer
  ([08 §"Execution access"](08-groovy-rules-and-context.md)). Absent = signed-in users, so ⛔ on a **public** page an
  anonymous visitor is refused until the rule is `anyone` (`mrjun.py rule access '<Screen> Data' --access anyone`) —
  the promise rejects with the `ACCESS_DENIED` message ("Not authorized to run this rule"). What the rule then calls
  (`service.crud…`, `service.rule…`) is not re-checked, so its CRUD methods stay at their default. `validate` flags a
  `ctx.callRule('<literal>')` — and a string literal naming an EXECUTION rule — on a public page whose rule is not
  `anyone`.

```groovy
// '<Screen> Data' — EXECUTION_RULE
def input   = context.data.getAttr('input')       // the whole object: [entityId:42, mode:'open']
def entityId = context.data.getAttr('entityId')   // per-field convenience: 42
def rows    = service.crud.<alias>.findAll([rowsInPage: 500, pageNumber: 0])
// the reader's language is already in the rule — NOT context.data.localeKey (always null)
return [ok: true, rows: rows, note: service.global.locale.message('Data refreshed')]
```

### 4.2 `ctx.callBl(alias, method, argsObjectOrArray)` — the direct dynamic-CRUD call

```js
await ctx.callBl('<alias>', 'create', { name: 'X' });   // one object -> a ONE-element positional list
await ctx.callBl('<alias>', 'findAll', [{ rowsInPage: 50, pageNumber: 0 }]);
```

The runtime wraps a non-array into `[args]`; the server parses the JSON array into
positional parameters and calls the dynamic-CRUD executor on behalf of the **viewer** (the signed-in user, or an
anonymous visitor) — never on the platform's authority.

**Access** — the call passes the METHOD's execution access, checked at the executor's method door: the method's own
access, or the CRUD's when it inherits ([11 §"Execution access"](11-business-logic-dynamic-crud.md)). The default is
signed-in users, so `callBl` now works for a signed-in non-author whenever the method allows them (before execution
access it was effectively author-only); a refused call rejects with HTTP 403 "Not authorized to run
`<alias>.<method>`". ⛔ From a **public** page an anonymous visitor needs the method open to **anyone** — and an open
method is callable by every visitor with devtools, with any arguments. Don't: call a rule opened to anyone instead
(§4.3).

> ⚠️ Positional args must match the CRUD method's declared `parameters[].parameterOrder`
> ([11](11-business-logic-dynamic-crud.md)). A scaffolded `findAll` declares `rowsInPage` + `pageNumber`;
> calling it with `[]` sends unbound parameters and Postgres fails with
> `operator is not unique: unknown * unknown`. Paging contract → [24c](24c-html-data-tables-and-paging.md).

### 4.3 Which to use

| | `callRule` | `callBl` |
|---|---|---|
| Reads several CRUDs in one round-trip | ✅ the reason it exists | ❌ one call per entity |
| Business logic / validation / side effects before the write | ✅ | ❌ raw method only |
| Shapes the payload for the UI (KPIs, joins, localized labels) | ✅ | ❌ raw rows |
| Reusable from workflows, schedulers, table fetch | ✅ same rule | ➖ |
| Trivial single-entity write with no logic | ➖ | ✅ shortest path |
| On a **public** page (anonymous visitors) | ✅ open the RULE to `anyone`; its methods stay default | ⛔ needs the METHOD open to anyone — any visitor can call it from devtools |

**Default: one `<Screen> Data` EXECUTION rule per component for reads, one rule per mutating action** — i.e.
a `… Screen Data` rule plus `Save …`/`Activate …`/`Delete …`. `callBl` is gated by the METHOD's execution access
(default: signed-in users — §4.2), so it is fine for a signed-in screen whose methods allow the viewer; but the rule
is the one place that can check *this* caller and *this* record before the write (§9a.4), and opening a method to
widen a `callBl` widens it for every caller. **On a public page always use `callRule`**: open the rule to `anyone`
(`mrjun.py rule access '<Form> Submit' --access anyone`) and keep the methods it calls at their default — a rule's
nested calls are not re-checked ([08 §"Execution access"](08-groovy-rules-and-context.md)).

### 4.4 The envelope, the timeout, and error handling

Every server path returns a JSON envelope: `{"ok":true,"result":…}` or
`{"ok":false,"error":"…"}`. The bridge resolves `result` and **rejects** with `new Error(error)`.
Belt and braces: the support service catches everything, and all three listener bodies catch again into an error
envelope — because the richwicket ajax callback has no error channel.

> ⛔ **A bridge call rejects after exactly 30 s** (hard-coded in the runtime, no cancel, no retry).
> Cause: an unknown handler name or a lost twin makes the server return HTTP 200 with **no callback at all**, so
> without the timer `await` would hang forever. Symptom the user sees: the screen sits on "Loading…" for half a
> minute, then your `catch` fires with `Error: dokieCallRule timed out`. `validate` cannot catch it. **Always
> `try/catch` every bridge call and render the message.**

> ⛔ **Return only plain maps / lists / scalars from a rule.** The envelope is built as JSON, and a value it
> cannot write — the classic case being an object graph with a **cycle** — does **not** come back as `null`: the
> server converts the failure into `{"ok":false,"error":"result is not serializable: …"}`, so
> `await ctx.callRule(...)` **rejects**. Note there are *two* distinct origins of "works in the rule editor
> preview, fails from the component": this envelope error, and a value the rule executor itself cannot marshal
> back (a Groovy `Closure`, a live JDBC/Hibernate handle, a lazy proxy) — that one fails earlier, at the executor
> boundary, and surfaces as an ordinary rule-execution error with a different message. Both have the same fix, in
> the rule: project into `[key: value]` maps and lists of maps before you `return`, and convert dates/enums to
> strings. Same rule for `callBl` results.

```js
async function load() {
  try {
    const d = await ctx.callRule('<Screen> Data', {});
    if (!d || d.ok === false) { return fail(d && d.message || 'No data'); }
    render(d);
  } catch (e) {
    fail(String(e && e.message || e));   // rule-not-found, rule exception, or the 30s timeout
  }
}
function fail(msg) {
  ctx.root.querySelector('.x-body').innerHTML =
    '<div class="alert alert-danger mb-0"></div>';
  ctx.root.querySelector('.alert').textContent = msg;   // textContent — never innerHTML with server text
}
```

Two more shape rules that pay off: make the rule return `[ok:false, message:…]` instead of throwing (you get a
readable message instead of a stack trace), and tolerate both list shapes on the JS side —
`const arr = x => Array.isArray(x) ? x : (x && Array.isArray(x.content) ? x.content : []);` — because a rule that
returns a paged envelope and one that returns a bare list are equally likely.

**Concurrency — the bridge is SYNCHRONOUS and blocks the page.** `callRule`/`callBl` post through `twin.ajax`
**without** `async: true`, and that twin call defaults to `async: false`, which selects the *synchronous* ajax
supporter — a **blocking XHR**. The whole browser tab is frozen for the duration of the call: no paint, no
scroll, no click. Design around it:

* `Promise.all([ctx.callRule(a), ctx.callRule(b)])` does **not** parallelise. It serialises *and* freezes the page
  twice. **Fetch everything in ONE rule**, and never fire bridge calls from inside a loop (`rows.forEach(r =>
  ctx.callBl(...))` locks the UI for rows × round-trip).
* A DOM write made in the same task as the call is **not painted** before the freeze — the user sees the old
  screen, then the new one, and your "Loading…" state never appears. **Yield one macrotask between showing the
  wait state and making the call**:

  ```js
  const paint = () => new Promise(r => setTimeout(r, 0));
  showLoading();                    // write the DOM
  await paint();                    // let the browser paint it
  const d = await ctx.callRule('<Screen> Data', {});   // now block
  ```
* The 30 s guard above cannot fire *while* the thread is blocked; it exists for the case where the server never
  invokes the callback at all (an unknown handler name, a lost twin).

The same truth, with the paging/table consequences worked through, is in
[24c §2.5](24c-html-data-tables-and-paging.md).

**Security posture.** Tenancy is server-derived and cannot be spoofed (realm/client come from the tenant, the
user from the page), and the transport is the authenticated Wicket session. The bridge itself has **no
allowlist and no role check**, but the executor behind it does: every `callRule` passes the rule's execution access
and every `callBl` the method's, for the viewer ([08 §"Execution access"](08-groovy-rules-and-context.md),
[11](11-business-logic-dynamic-crud.md)). That is still not a per-component gate — author JS (and any XSS on that
page) can invoke every rule and every CRUD method the viewer may run, from ANY component. ⚠️ With the default
(signed-in users) that is every rule and method of the project for any signed-in user — `ctx.callBl('<alias>',
'delete', …)` from devtools included — so restrict the write / delete methods of sensitive CRUDs, and the sensitive
rules, to role groups (`mrjun.py crud method-access <alias> delete --role-group '<Group>'`). Gate the component itself
with node `roleAccess` (`mrjun.py roleaccess set`, or the component's own context menu → **Role access** in the
authoring UI) and put the per-record authorization in the rule. ⚠️ An HTML component does **not** access-check the `<plugin>` children it
hosts — each child is gated only by its own resolved node, so for a linked common component only the shared
node's access counts here (see [01](01-content-model-and-pages.md) §"Hidden content").

---

## 5 · `ctx.contextData` — the read-only projection

Acquisition: the enclosing form's context data first (it also
*publishes* the page attribute as a side effect), else the page attribute
`"nct.live.form.contextData"`, else `null`.

The projection mirrors the Groovy binding of [09](09-groovy-hints-and-live-context.md):

```js
ctx.contextData.data.<attr>            // GLOBAL attrs
ctx.contextData.<contextAlias>.data.<attr>   // per-context attrs
ctx.contextData.<contextAlias>.<crudAlias>   // the whole entity, as raw JSON
```

* Context **identifiers** are translated to **aliases**; an unmapped identifier passes through.
* A context whose alias is literally `data` is skipped, null attrs are dropped, and the
  internal markers `_crudAlias, _crudEntityId, __actionId, __actionName, __methodParams, __currentItem__,
  __currentItemIndex__, __listItem__, __localize__` are stripped from attrs **and** crud aliases.
* **Never projected:** the rule `returnValue`, the ACL, and **the locale key** — the projection only reads
  `attrs` + `contextDataMap`.

> ⛔ **It is `{}` on a standalone page and it never refreshes.** The server projects `null` outside a
> form context, and the runtime coalesces that to `{}`. It is a **render-time snapshot**,
> deep-frozen recursively — writes are silently dropped in sloppy mode and throw in strict mode,
> and there is no `ctx.reloadContext()`. Symptom of assuming otherwise: `Cannot read properties of undefined` on
> `ctx.contextData.<alias>` and a dead component. **Always guard:**
> `const cd = ctx.contextData || {}; const row = (cd.<alias> || {}).<crudAlias>;`
> If your component needs live entity state, fetch it with `ctx.callRule` — do not read it from `contextData`.

---

## 6 · Lifecycle — mount, re-render, teardown

### 6.1 Mount

The twin's `_mountStudio()` looks up the wrapper by its **exact** id (`dokie-plug-<markupId>`, never "the first
`.dokie-plug` inside me" — a classic html plugin may contain a studio-active one), reads
`window.__dokieMounts[<domId>]` and calls `window.Dokie.mount(payload, this)`, retrying every 60 ms up to 50 times
while the runtime script is still loading. It runs on **`onDomReady` and
`onAjaxReady`** — i.e. on a full page render *and* on every Wicket AJAX re-render.

`Dokie.mount`, in order:

1. resolve the root element first (a missing node aborts *before* anything is torn down);
2. bump a **monotonic generation** for this `domId` and **synchronously tear down** the currently active
   instance — before any async work;
3. resolve the **wanted lib set** = union of every script's `libs`; **if that union is empty, fall back to ALL
   declared libs**;
4. `Promise.all` over the libs through the **page-global** cache `D.libs[name]` — first requester wins across all
   instances on the page;
5. re-check the generation and abandon if superseded; on lib failure, log and **still run the author code
   with `{}` libs**;
6. build `ctx`, re-check the generation once more, register `D._inst[domId]` and `D.plugins[name]`,
   then compile+run the concatenated scripts.

### 6.2 What a Wicket AJAX re-render does

A refresh re-initialises the plugin's content and re-renders it. Re-init rebuilds the whole document list, so
**every server-rendered `<plugin>` child is recreated with a new markupId**; the plugin component itself
survives — its wrapper `domId` is **unchanged**, which is exactly why the post-ajax re-mount lands on the same
registered instance and tears the old one down cleanly. Your author code **runs again from scratch**:
module-level state is lost, and anything you attached must be re-attached. Write scripts to be idempotent —
they are effectively a `render()` function, not an `init()`. Anything `ctx.include` inserted is removed as part of
the same cycle, so a refresh leaves no orphaned copies of an included document behind (§3.1).

### 6.3 Teardown — the leak

When an instance is torn down the runtime, in this order: marks the instance dead **first**, then runs every
cleanup you registered (each in its own `try`, so one failure cannot block the rest), then empties the cleanup
list so nothing can run twice, and finally unpublishes your `ctx.api` from the page registry — but only if the
registry still points at *this* instance. Teardown is idempotent: a second call does nothing.

Marking the instance dead **before** draining has two consequences author code can observe, and both bite the
same shape of script — one that
registers its listeners *after* its first `await`:

* **After teardown, `ctx.on(evt, fn)` silently refuses to register** and returns `ctx`. It does not throw and it
  does not warn. A dead instance must not keep answering bus events, so this is correct — but a script written as
  `const d = await ctx.callRule(…); ctx.on('<entity>:changed', reload);` loses its subscription entirely whenever a
  Wicket AJAX re-render lands before that continuation resumes — every `await` is a point where a re-mount can
  tear this instance down. Symptom: "the component stops reacting to events after the first refresh", with a clean
  console.
* **After teardown, `ctx.onCleanup(fn)` runs `fn` IMMEDIATELY** and does not store it (queueing onto a drained
  array would leak). That is the right call for a dead instance, but it means a *late* registration undoes the
  thing it was meant to protect: `const t = setInterval(poll, 30000); ctx.onCleanup(() => clearInterval(t));`
  written after an `await` clears the interval the moment it is registered, so the poller never ticks — again with
  a clean console.

> ✅ **Rule: register every `ctx.on` and `ctx.onCleanup` BEFORE the first `await`.** Do the wiring
> synchronously at the top of the script, then load data. The worked example in §11.1 is written in that order on
> purpose.

> ⛔ **Teardown fires ONLY when a new mount claims the same `domId`.** There is no
> `beforeunload` hook and no DOM-removal observer. If an ancestor re-render gives the node a **new** markupId, or
> the node is removed from the page, the old instance's cleanup **never runs**: its `setInterval`s keep firing,
> its `document`-level listeners keep matching, its library state keeps growing. Symptom: after a few navigations
> the page fires the same handler 3–4× per click, or a poller keeps hammering a rule for a screen that is no
> longer visible. `validate` cannot see it.
> **Mitigation:** register EVERY timer and every non-bus listener through `ctx.onCleanup`, and prefer **one
> delegated listener on `ctx.root`** over per-element handlers.

```js
const t = setInterval(refresh, 30000);
ctx.onCleanup(() => clearInterval(t));

const onKey = e => { if (e.key === 'Escape') closePanel(); };
document.addEventListener('keydown', onKey);
ctx.onCleanup(() => document.removeEventListener('keydown', onKey));

// ctx.on(...) is auto-removed at teardown; a raw addEventListener is NOT.
// Register it BEFORE the first await (§6.3) — after teardown ctx.on() silently refuses.
ctx.on('<entity>:changed', () => load());
```

### 6.4 `setHtml` / `showHtml` destroy server-rendered children

> ⛔ **`ctx.setHtml(...)` and `ctx.showHtml(...)` assign `root.innerHTML`.**
> `root` is the wrapper that contains the **main** document — including every `<plugin id=…>` child the server
> rendered inside it ([24b](24b-html-composition-and-plugin-tags.md)). The assignment deletes their DOM while
> Wicket still holds the components server-side: the embedded chart/table/form vanishes, and any later AJAX
> update targeting it updates nothing. Symptom: "my embedded plugin disappears the moment the component loads
> its data", and only a full page reload brings it back. `validate` does not catch it.
> **Rule: if the main document contains `<plugin>` tags, never call `setHtml`/`showHtml`.** Render into a *child*
> container instead — `ctx.root.querySelector('.x-body').innerHTML = …` — and keep the `<plugin>` slots outside
> `.x-body`.

> ✅ **To swap in a document that itself contains `<plugin>` tags, use `ctx.include` (§3.1).** It is the supported
> way: `await ctx.include('detail.html', '.x-body')` renders the document **server side**, so its `<plugin>` tags
> arrive as live components instead of inert markup, and the runtime removes what it inserted on the next
> re-render. Aim it at an **empty** container (or pass `{ mode: 'append' }`) — including *over* live components
> destroys them exactly as `setHtml` does.

`ctx.showHtml` remains a plain **client-side `innerHTML` swap and nothing more**: it does not expand `<include>`,
it does not server-render `<plugin>` (such a tag in the document it swaps in stays inert markup), and it does not
run an inline `<script>` — its `console.warn` says so and points at `ctx.include`. It now accepts **both
spellings** of the name, `ctx.showHtml('detail')` and `ctx.showHtml('detail.html')` (§2); an unknown name still
only warns.

---

### 6.5 Redraw only the region an action changed (contract Operating Principle 5j)

A component is a set of REGIONS — a header, a tab strip, a tab body, a list, a panel — and every user action has
exactly one region it changes. Draw each region with its own function and redraw only that one:

| Action | Redraw | Never |
|---|---|---|
| switch a tab whose data is already loaded | the tab strip (the `on` class) and the tab body — no rule call | re-fetch the component's data |
| step a period / page arrow inside a tab, filter inside a tab | re-fetch, then the tab body only (and the strip if its counters changed) | the header and the other tabs |
| open / close a row's panel, show a secret, start an inline edit | that row or that tab body | the whole component |
| save a sub-record in a tab | re-fetch, then that tab | the header (unless the save changed what the header shows) |
| a change that touches the header (a status, a total shown on top) | re-fetch, then the whole component — keeping scroll and open state | a blank "Loading…" |

The idiom:

```js
// first load: a placeholder; every later load: keep the content, dim the region being refreshed, swap it in
async function load(part) {
  const first = !state.data || !state.data.ok;
  const region = part === 'tab' && q('.x-tab') ? '.x-tab' : '.x-body';
  if (first) { state.data = null; render(); } else dim(region, true);
  state.data = await ctx.callRule('<Read rule>', state.args);
  dim(region, false);
  keepScroll(!first && region === '.x-tab' ? renderTab : render);   // keepScroll restores every scroll position
}
```

* `dim(region, on)` = a visual busy state on that region only (opacity, `aria-busy`, no pointer events) — never
  replacing its content. `keepScroll(fn)` records `scrollTop` of the component's ancestors and `window`, runs
  `fn`, and restores them: an `innerHTML` swap otherwise jumps the page when the region's height changes.
* Typed text survives a redraw only if the redraw does not own that input: keep the search box / form fields
  OUTSIDE the redrawn region, or restore value, focus and caret after it.
* A pattern to grep for in review: `state.data = null; render()` anywhere but the first load is this defect.
* The test (doc 30): after the action, the header's DOM node is the SAME node as before (`isSameNode` / a marker
  attribute set before the action is still there), and the scroll position is unchanged.

## 7 · Breadcrumb actions — page-level buttons declared from author JS

### 7.1 Where page actions belong

A screen has two kinds of action. **Row/record actions** (edit this line, delete this line) belong *in* the
component, next to the thing they act on. **Page actions** — "New <Entity>", "Activate", "Export", "Back to list" —
belong in the **breadcrumb bar**, the strip under the page title where every stock plugin already puts its
Create/Import buttons (`crud.table.plugin`, `crud.tree.plugin`, the rule editor, the BPMN modeler…). Putting them
there is not cosmetic: it is the only place a user's eye already goes for "what can I do on this page", and it
keeps your component's own markup free of a home-grown toolbar that will never match the theme.

Until now only built-in plugins could contribute there. `ctx.breadcrumb.*` opens it to author JS.

### 7.2 The mechanism (why it is cheap)

1. Author JS calls `ctx.breadcrumb.add({...})`. Only a **descriptor** is stored; the handler stays a JS closure.
2. Every mutation arms ONE debounce timer (`Dokie.BREADCRUMB_DEBOUNCE_MS`, default **200 ms**; a mutation stream
   faster than the debounce is force-published once the window has been open for 5× that). N calls in a burst ⇒
   **one** round-trip carrying the **complete desired set** — declarative, never incremental.
3. The flush posts `{buttonsJson}` through `twin.ajax → dokieBreadcrumb` — the same sanctioned channel as
   `callRule`, and therefore the same blocking transport (§4.4): keep the set small and do not publish in a loop.
4. The server sanitizes the set and fires the platform's `Add_Breadcrumb_Buttons` event with this plugin's
   component path as the contribution identifier. The breadcrumb keys contributions by that identifier and
   **replaces**, so publishing swaps *your* buttons and leaves every other plugin's alone.
5. Each button renders as a real `<button>` with an inline
   `onclick="window.Dokie&&window.Dokie.bcClick('<domId>','<key>',this,event)"`.
   **A click costs ZERO round-trips** — `D.bcClick` resolves the handler on
   the **current** instance and runs it in the browser.

Rendered markup:

```html
<button type="button" id="link1"
        class="mb-2 me-2 btn-icon btn-hover-shine btn-shadow btn-outline-2x btn btn-danger"
        title="Remove it"
        onclick="window.Dokie&amp;&amp;window.Dokie.bcClick('dokie-plug-idA','delete-plan',this,event)">
  <i class="pe-7s-trash btn-icon-wrapper"></i>Delete plan
</button>
```

### 7.3 The API

```js
ctx.breadcrumb.add(def)            // add, or REPLACE the button already registered under the same key
ctx.breadcrumb.set([def, …])       // replace the WHOLE set in one shot (best after a re-render)
ctx.breadcrumb.update(key, patch)  // patch one registered button; no-op if the key is unknown
ctx.breadcrumb.remove(key)
ctx.breadcrumb.clear()             // publishes [] -> clears THIS plugin's contribution only
ctx.breadcrumb.has(key)  -> bool
ctx.breadcrumb.keys()    -> [key,…]  // in render order
ctx.breadcrumb.flush()             // publish now, skipping the debounce
ctx.addBreadcrumbButton(def)       // alias of .add()
```
(Every mutator returns the api, so they chain.)

`def` fields:

| field | type | default | meaning |
|---|---|---|---|
| `key` | string | slug of `label`, else `btn<N>` | identity **inside this plugin instance**; re-adding the same key REPLACES and keeps the slot. Charset `[A-Za-z0-9_.:-]`, max 64 — sanitized identically in the browser and again on the server |
| `label` | string \| function | `key` | button text, rendered **HTML-escaped**, capped at 120 chars. A **function is called once, at declaration time**, and only its result travels — see below |
| `icon` | string | — | icon class, e.g. `pe-7s-trash`, `lnr-plus-circle`, `fa fa-plus`. Sanitized to `[A-Za-z0-9_ -]` (max 200) |
| `variant` | string | `primary` | `primary\|secondary\|success\|info\|warning\|danger\|light\|dark\|link`; anything else falls back to `primary` |
| `cssClass` | string | — | full class override; when set, `variant` is ignored |
| `title` | string | — | tooltip, capped at 200 |
| `order` | number | 0 | ascending; equal `order` keeps declaration order (stable) |
| `disabled` | bool | false | renders `disabled` and emits **no** `onclick` at all |
| `onClick` | function | — | `(evt) => …` with `evt = {key, el, event, ctx}` and `this === ctx`; **never leaves the browser** |
| `wait` | bool | **true** | when `onClick` returns a Promise, spin the button until it settles |
| `block` | string | — | CSS selector to cover with the blockUI overlay while that Promise is pending (document-wide — scope it, §8) |

**`label` may be a function** — `{ key: 'save', label: () => ctx.t('Save'), … }` — which is convenient when the
label depends on state. But it is resolved **once, when you declare the
button**, and only the resulting string is stored: a function cannot survive `JSON.stringify`, so an unresolved one
would leave the button rendering its *key*. Practical consequence: a label function is **not** a live binding. When
the locale (or any state it closes over) changes, you must re-declare the set — which is what `syncBar()` in §7.4
does anyway. If the function throws, the label falls back to the key.

### 7.4 The replace-by-key idiom (master → detail navigation)

This is what makes the feature worth having: **the same key re-declared swaps the button in place**, keeping its
slot (the original declaration sequence is preserved on replace, so a relabelled button does not jump). So the bar
can follow the user as they drill in — without ever accumulating stale buttons.

```js
// ONE function that describes the bar for the CURRENT state. Call it after every state change.
function syncBar() {
  if (state.mode === 'list') {
    ctx.breadcrumb.set([
      { key: 'new',  label: ctx.t('New <entity>'), icon: 'pe-7s-plus',  variant: 'primary',
        onClick: () => openForm(null) },
      { key: 'sel',  label: ctx.t('Edit selected'), icon: 'pe-7s-pen',  variant: 'secondary',
        disabled: !state.selectedId, onClick: () => openForm(state.selectedId) }
    ]);
  } else {
    ctx.breadcrumb.set([
      // SAME keys, different labels/handlers -> the buttons morph, they do not stack.
      { key: 'new',  label: ctx.t('Save'),   icon: 'pe-7s-diskette', variant: 'success',
        onClick: async () => { await save(); state.mode = 'list'; await load(); syncBar(); } },
      { key: 'sel',  label: ctx.t('Cancel'), icon: 'pe-7s-back',     variant: 'secondary',
        onClick: () => { state.mode = 'list'; render(); syncBar(); } },
      { key: 'del',  label: ctx.t('Delete'), icon: 'pe-7s-trash',    variant: 'danger',
        title: ctx.t('Delete this <entity>'), block: '#' + ctx.root.id,   // scope it: `block` is document-wide (§8)
        onClick: async () => { await ctx.callRule('Delete <Entity>', { id: state.selectedId });
                               state.mode = 'list'; await load(); syncBar(); } }
    ]);
  }
}
```

Use `.set([...])` when you own the whole bar (the normal case — it is atomic and cannot leave a stale key);
use `.add()`/`.update(key, {...})` for a single toggle, e.g.
`ctx.breadcrumb.update('sel', { disabled: !state.selectedId })` after a row click.

### 7.5 Traps

> ⛔ **Requires studio mode — and the server enforces it.** The API lives on `ctx`, and `ctx` only exists when
> `studioModel` is non-empty, so on a classic HTML plugin there is no runtime to call it from. The bridge itself
> is **inert** on such a node as well: the `dokieBreadcrumb` listener exists but answers
> `{"ok":false,"error":"studio is not active for this component"}` and draws nothing — deliberately, because
> without a mounted instance every rendered button's `onclick` would point at a mount that does not exist
> (permanently dead buttons in the title bar). Give the node at least one script.

> ⛔ **Requires `site.breadcrumb.plugin` on the page.** The platform's event trigger walks the page and its
> children, so a page whose layout lacks the breadcrumb node **silently swallows** the
> contribution: the round-trip succeeds, `{"ok":true,"result":N}` comes back (N = the number of buttons the
> server accepted), and no button is ever drawn. The standard page scaffold created by `mrjun.py page add`
> includes it; a hand-built layout may not. `validate` does not check this. Confirm live.

> ⛔ **The handler is a closure, not a server action.** `onClick` runs entirely in the browser. Reaching the
> server is your job: `onClick: async () => { await ctx.callRule('<Action>', {id}); await load(); }`. A button
> that "does nothing" almost always has an `onClick` that forgot to `await` (or was never given one — a `def`
> without `onClick` renders a button that is inert by design).

> ⚠️ **Return the Promise.** `wait` defaults to `true`, but the spinner only arms when `onClick` **returns** a
> thenable. A fire-and-forget `onClick: () => { save(); }` gives the user no feedback for the whole
> round-trip. Make handlers `async`.

> ⚠️ **An icon-less button can never show a spinner.** The platform's wait helper anchors the spinner to the
> button's first `<i>` and, finding none, only applies `[disabled]`; the breadcrumb link emits an `<i>` only when
> `icon` is set. **Always pass an `icon`.**

> ⚠️ **Always pass an explicit ASCII `key` when the label is localized.** The auto-key is the label with
> everything outside `[A-Za-z0-9_.:-]` stripped — a
> fully non-Latin label reduces to `""` and falls back to a positional `btn<N>`, so re-declaring "the same"
> button after a language switch produces a *different* key and a duplicate slot.

> ⚠️ **Ordering across plugins is by publication order, not by `order`.** The breadcrumb plugin keeps one
> insertion-ordered map keyed by contributing plugin and flattens the values; `order` only sorts *within* your own
> set. If a `crud.table.plugin` on the same page also contributes, whoever publishes first sits first.

> ⚠️ **Caps and hardening.** Max **20** buttons per plugin instance (the excess is truncated with a server-side
> warning); duplicate keys collapse to the last declaration; unknown JSON fields are ignored on purpose so a
> version-skewed cached runtime cannot wipe the set; a button with a blank key after sanitization is dropped.

> ⛔ **Hard payload cap of 64 KB, checked BEFORE parsing — and an oversize publish yields an EMPTY set.** The
> server rejects an over-long `buttonsJson` outright (so a runaway loop cannot be deserialized into hundreds of
> MB of transient objects), and a rejected payload parses to *no buttons*, which then **replaces** your
> contribution — every button vanishes from the title bar. `{"ok":true,"result":0}` still comes back, so nothing
> in the browser looks wrong. You only reach 64 KB by putting bulk data where a descriptor belongs (a giant
> `title`, a data-URI icon, hundreds of generated buttons). Keep descriptors to labels and keys; ≤ 20 buttons of
> ordinary text is roughly 2 KB.

**Publishing is single-in-flight, and "synced" means the server said so.** Only one publish is in the air at a
time; a mutation made while one is pending simply re-arms the debounce, so the *newest* set goes out once the
current call settles. The runtime records a set as synced **only after the server's acknowledgement** — a
dropped or failed request leaves it un-synced so the next flush retries it, instead of the browser believing the
server holds a set it never received. Because richwicket's ajax has no error channel, an in-flight publish that
never gets a reply is released after **~30 s** (the same window as the rule/BL bridge); until then further
publishes only re-arm. Two authoring consequences: after a page action that also triggers a Wicket re-render,
give the bar a beat before asserting "my buttons are wrong" — and if you must publish synchronously at a known
moment, call `ctx.breadcrumb.flush()`.

**Zero-cost guarantees worth knowing:** several `add()` in one tick ⇒ one ajax; a re-mount declaring an
*identical* set ⇒ **zero** ajax, because the sync record is page-global per `domId` and the server still holds the
set — clicks keep working because `bcClick` resolves against the live instance; a
superseded mount never publishes its dead set; a component that never touches `ctx.breadcrumb` costs
nothing at all.

---

## 8 · Wait / blocking UX — which mechanism when

Three mechanisms, and picking the wrong one is the classic "spinner that never stops".

| Situation | Use | Why |
|---|---|---|
| A button **inside your HTML** whose click triggers a Wicket/bridge round-trip | markup attributes `icon-wait="true"` (+ `block-wait-selector=".sel"`) | handled globally by `common-d.js`, zero JS; auto-clears on the next `ajaxComplete` |
| A **breadcrumb** button | nothing — `wait: true` is the default | `bcClick` arms the same busy helper when the handler returns a Promise |
| Any **JS-driven** work: several bridge calls, a client-side recompute, an `await` chain | `ctx.busy(el, {block})` → call the returned `done()` | you control both ends |

**Markup attributes** (`common-d.js`): the delegated binding is
`WAIT_MARKER_SELECTOR = '[block-wait-selector], [icon-wait="true"], [icon-wait="yes"]'` with the trigger-event
whitelist `click change input blur focus keyup keydown submit`; `wait-event="change"` overrides the
default `click`. `icon-wait` overlays a spinner on the element's first `<i>` (sized from that icon's own box),
defers `[disabled]` one macrotask and starts the top `DokieProgress` bar; `block-wait-selector` raises a jQuery
blockUI overlay over **every** match of its selector. Both clear on the next global `ajaxComplete` + 200 ms.

```js
// ctx.busy: explicit start/end — the only correct choice when there may be zero ajax calls.
// FIRST arg: resolved inside ctx.root.   opts.block: resolved against the WHOLE document -> prefix it.
const done = ctx.busy('.x-refresh', { block: '#' + ctx.root.id + ' .x-body' });
try { await load(); } finally { done(); }
```

> ⛔ **Only the first argument is root-scoped; `opts.block` is not.** `ctx.busy(target)` resolves a string
> `target` with `ctx.root.querySelector(...)` — no fallback to `document`, so a selector matching something
> outside your wrapper resolves to `null` and **the button half is skipped** (no spinner, no disable). Note that
> this is *not* a full no-op: the `block` overlay is still raised and the top progress bar still starts, so a
> typo'd `target` gives you blocking visuals with no button feedback — and you must still call `done()` to clear
> them. But the `block` selector is handed to jQuery and
> matched **across the entire page**, so a generic `'.x-body'` blocks *every* component on the page that happens
> to use that class — two studio components built from the same starter markup will grey each other out, and the
> overlay of the one that is not loading never clears until its own next `done()`. **Scope the block selector to
> your instance**: either prefix it with your wrapper id as above, or give the blocked element a
> component-unique class (`<pfx>-body`, where `<pfx>` is chosen per component — the same discipline that keeps
> your CSS from leaking, [24a](24a-theming-and-dark-mode.md)).

`ctx.busy` drives the very same platform helpers by hand — `addAjaxWait`, `showTheBlockPanel`, `DokieProgress` —
and every dependency is optional, so on a page without them it degrades to a no-op instead of throwing. The
returned `done()` is idempotent: calling it twice is harmless, which is why `finally { done(); }` is safe.

> ⛔ **`icon-wait` on an element whose click makes NO ajax request hangs forever.** The cleanup is a one-shot
> `ajaxComplete` listener; with no request there is no event, and the button
> stays greyed with a spinning ring until the next unrelated ajax on the page. Symptom: "the button locks up".
> Use `ctx.busy` for pure client-side work.

> ⚠️ **Never point `block-wait-selector` (or `ctx.busy`'s `block`) at a `<table>`.** blockUI appends its overlay
> `<div>`s **into** the target; inside a table that is invalid markup and the browser hoists them out, so the
> overlay lands in the wrong place. Block a wrapping `<div>`.

---

## 9 · Localization inside a component

**Write every text once, in the project's DEFAULT language, as `ctx.t('…')` in a script or as a `data-i18n` mark
in a document. Each reader gets it in their language — no locale to fetch, no per-language map to keep.**

```js
title.textContent = ctx.t('<Entity> register');                     // a text
count.textContent = ctx.t('{0} of {1} shown', rows.length, total);  // {0}, {1}… from the arguments
note.textContent  = ctx.t('{who} approved {what}', {who: name, what: number});   // {name} from ONE plain object
ctx.addBreadcrumbButton({key: 'new', label: ctx.t('New <entity>'), onClick: openNew});
```

```html
<h2 data-i18n>[Entity] register</h2>
<button data-i18n="text title" title="Search the register"><i class="pe-7s-search"></i> Search</button>
<input data-i18n="placeholder" placeholder="Number or [customer]">
```

(`<Entity>` / `[entity]` stand for your words — inside markup write plain words: `<h2 data-i18n><Entity> …</h2>`
would be read as a tag and leave the heading with no text to translate.)

**How it works — and the rules that follow from it.** Before the page is sent, the platform reads the component's
own source: every call of the text function whose first argument is **one string literal**, and every `data-i18n`
mark in its documents. The calls it reads are exactly these: `ctx.t('…')`, `ctx.service.global.locale.message('…')`,
and a bare `t('…')` through `const t = ctx.t` or `const { t } = ctx` — **any other name is not seen**
(`const tr = ctx.t; tr('…')`, `const loc = ctx.service.global.locale; loc.message('…')`, `this.t('…')`): write
`ctx.t('…')` in full and nothing can go wrong. A component that makes its **own function** named `t` or `message` — the
`const t = k => MSG[lang][k]` key lookup of components written before `ctx.t` — means that function by the bare name:
those calls are left alone, only its `ctx.t(…)` calls are read (a `t` that is no function — an element, a loop's item
— changes nothing). A call on anything else (`i18n.t(…)`) is that library's. To move such a component over, replace its
keys with `ctx.t('<the default-language text>')` and drop the maps.
Each such text is machine-translated into the reader's language once — then remembered by the platform, for every
project that writes the same words in the same language — and travels with the page. So `ctx.t` answers
**synchronously**, and marked markup is translated the moment the component mounts, before your first script line runs
and before its libraries load (until then the browser shows the markup as written — a page in another language can
flash its default-language words). A page waits for the translations of its components **at most about two seconds in
all**: a reader who comes first in a new language, when the translator is slower than that, sees the default language
— the translation still arrives and the next page view has it. `data-i18n` works only in a studio component (an
`nct.html.plugin` with a studio model, an Html Field, a settings section): a plain html block runs no runtime, and
`validate` WARNs on a mark there.

1. **One literal per text.** A text built at run time — `ctx.t('Status: ' + s)`, a template literal with
   `${…}`, `ctx.t(labelVariable)` — cannot be found in the source and is shown **as written** (logged at the
   browser console's *debug* level, and only for a reader who was sent translations). Put the value in a
   placeholder: `ctx.t('Status: {0}', s)`. The placeholder survives the translation and is filled after it.
2. **The default language, and only it.** Every text is sent to the translator as written in
   `tenant.json.defaultLocale` ([20](20-localization.md) §ii): a reader of that language sees it exactly as written,
   everyone else gets a translation FROM that language. A text written in another language is treated as the default
   language anyway, and typically comes back unchanged — so it is shown untranslated to everybody. Write every text
   in the default language.
3. **A reader of a language the project does not offer reads the default** — as forms do. Asking for a language by
   `?lang=` or the language switch never machine-translates a component into a language missing from
   `tenant.json.locales`; `ctx.locale` then reports the default. (The rules the component calls keep running in the
   reader's session locale, as a form's rules do.)
4. **Your own words where the machine's will not do** — a legal term, a brand, a word with two meanings: give a
   map instead of a text. It is used as given, never machine-translated, and resolved reader's locale → its
   language → another key of that language → the default → the first non-blank:
   `ctx.t({en_US: '<Entity> statement', ru_RU: '…', hy_AM: '…'})`. Placeholders work the same.
5. **`data-i18n` translates text nodes and named attributes, nothing else.** An empty `data-i18n` takes the
   element's OWN text nodes — an icon or nested element beside the words is left alone, and a nested element's
   words need their own mark. Words split by a nested element are separate texts: `<p data-i18n>Pay <b>now</b> or
   later</p>` is translated as "Pay" and "or later" — rephrase, or put the whole sentence in one text node. `data-i18n="placeholder title"` takes those attributes; add `text` to take the
   words as well. The attributes that can be named are the ones words live in: `title`, `placeholder`, `alt`,
   `label`, the `aria-*` labels, the tooltip/popover `data-(bs-)title` / `data-(bs-)content` / `data-original-title`
   / `data-tooltip` / `data-placeholder`, and `value` where it is the caption of an `<input type="button|reset">`
   or an unnamed `<input type="submit">` — never a value the form sends (a `<button>`'s `value`, a named submit's).
   A `<textarea>`'s text is its value and is never translated; an `<option>` without a `value` keeps submitting its
   original words. Marks inside a `<template>` are translated in its content. What `ctx.t` returns is TEXT: put it into
   `textContent` (or through your `esc()` into markup) — a placeholder value is filled in as given, never escaped.
6. **Markup inserted later.** `ctx.setHtml`, `ctx.showHtml` and `ctx.include` re-apply the marks to what they
   insert, and `ctx.translate(target)` does it for markup a script builds — an element, a fragment, a list of
   elements or a selector; called with nothing, the whole root; given an element that was not found, nothing. Only a
   text the platform found in the source has a translation: a text that also appears under a `data-i18n` mark in a
   document (a `<template>` is the natural place) or as a `t('…')` literal. A string a script assembles is not one:
   put `ctx.t('…')` into it. A text the binder translated stays the author's once a script writes something else
   there — a later `ctx.translate` never puts the translation back — and a translation is never translated again,
   even in a copy (a cloned template, markup set again from `getHtml()`): a translated element carries
   `data-i18n-done`.
7. **Limits.** At most 500 texts per component (scripts first, then documents) and 5 000 characters per text;
   anything beyond is shown as written.

> ⚠️ **Nothing of this is checked offline beyond `validate`'s two checks.** `validate` WARNs on a `t(…)` /
> `message(…)` call whose text is not one literal and on a `data-i18n` mark in a plain html block; it cannot tell
> whether a text is in the default language, and translations exist only on a live platform. Check every language
> live (§12a) — over MCP, `nct_ui_get_component_texts` makes the missing translations and lists every text the
> platform found with its translation per project language, plus the calls that stay as written and
> `ownTextFunctions` (a `t` the component makes its own); a sentence the machine got wrong gets the map of rule 4.
> Right after a component is published, ask the tool first: a page viewed while the first translation was still being
> made shows the default language.

**Numbers and dates** in the reader's language — `ctx.service.global.formatting` (§3.3), never a hand-made month
table: `formatting.date.format(d, 'd MMMM yyyy')` (the month in the reader's language, in the case a date needs),
`formatting.date.format(d)` (their medium date), `formatting.number.format(v, 2)`,
`formatting.number.formatCurrency(v, '<ISO>')`. For a library's own locale option pass `ctx.lang`, or
`ctx.service.global.locale.getLocale().toLanguageTag()` — never `ctx.locale` (`ru_RU` is not a language tag). The
week letters `w` / `W` / `Y` follow the reader's week (Sunday-first in en_US, ISO in ru_RU), as Java's do. Month,
weekday, AM/PM and era names, the medium date and the digits come from the SERVER (Java's own), not from the browser —
so a component writes a date exactly as a rule does, and an Armenian reader in Chrome (which has no Armenian date names)
still reads `երկուշաբթի, 15 հունվարի 2024`. Numbers follow the same rule where the browser does not know the
reader's language at all (Chrome: Armenian, Georgian, Kazakh, …): the server's marks and patterns write `1 234,50`,
`1 234,50 ֏`, `12%`, never the browser's English `1,234.50`; a currency other than the language's own is then written
with its code (`1 234,50 USD`). `parse` reads `z` as an offset (`GMT+03:00`, `UTC`) or as the name the
browser writes for its own zone, and refuses any other zone NAME (`PST` far from America) — parse those in a rule.

**Row data** is localized separately: a CRUD with a `localizationField` carries `{field: {locale: text}}` in a
`jsonb` column, so display values come from the row, not from `ctx.t`. Read it with
`ctx.service.global.locale.localized(row, '<field>')` — the reader's locale, then its language, then the main
field. ⛔ **It lives under `row.localize`, never under the DB column name.** Whatever the author called the column
(`localized`, `translations`, …), the dynamic-CRUD executor renames the CRUD's configured `localizationField` to the
canonical wire key `localize` on every read — a hand-rolled `row.<yourColumnName>` yields `undefined` and silently
falls through to the untranslated value.

**A reader of Persian (`fa_IR`) gets the component from right to left.** Its CSS pane is mirrored like every other
stylesheet, so write it once, for left-to-right; what the mirror cannot see — `style="…"`, arrows typed as characters,
coordinates and `scrollLeft` in your script, a library that draws — is listed in [20](20-localization.md) §(vi). In a
script the direction is `document.documentElement.dir === 'rtl'`, never a list of languages.

**The rules your component calls** answer in the reader's language too: a rule called with `ctx.callRule` /
`ctx.service.rule` runs in the reader's session locale (`service.global.locale.getKey()`) — exactly as a form's rules
do, and the same as `ctx.locale` whenever the project offers the reader's language — and there
`service.global.locale.message('…')` translates the rule's own literals through the same translation memory, with the
same placeholders ([16](16-groovy-service-api.md)). It is not the same translation of the same words to the letter: a
rule does not know the project's default language, so the translator detects it. `ctx.callBl` / `ctx.service.crud`
carry no locale. ⛔ **Never read
it as `context.data.localeKey`** — that is an attribute lookup and always `null` (§4.1).

> ⛔ **Do not hand-roll what this replaces.** A per-language message map, `data-<lang>="…"` attributes swapped at
> runtime, `L('English', '<other>')` helpers, month tables, sniffing `?lng` / the `lang` cookie / `<html lang>`, a
> locale field sent along with every rule call, a rule that returns the locale so the script can pick a map — every
> one of them is bilingual by construction (a third language means editing every component), hides which texts are
> untranslated, and can disagree with the server about the reader's language. `ctx.locale` / `ctx.lang` are there
> when you genuinely need the language (a library's own locale option, a locale-specific asset).

---

## 9a · Per-role behaviour — "for role X, show/allow Y"

Almost every PRD contains a line of this shape: *"an approver sees the Approve button"*, *"only a
supervisor may re-open a closed record"*, *"the export button is for auditors"*. This section is the
whole recipe.

### 9a.0 Recognising the requirement — the PRD often never says "role"

Most requirements of this kind are written as **behaviour per persona**, with no permission vocabulary
at all. Learn to see them:

| What the PRD says | What it actually asks for |
|---|---|
| "the clerk sees only what concerns them, the manager sees everything" | role groups **+ row scoping** — two mechanisms, §9a.5 |
| "the manager can filter by clerk" | a filter control that exists **only** for the manager's group |
| "an approver can send it back" | one action gated by a group |
| "this screen is for the back office" | the whole page gated by a group |
| "supervisors also see the cost column" | a **field dropped from the projection** for everyone else, §9a.5 |
| "everyone can read, only the owner edits" | no group at all — an **ownership** check on the row |

> ✅ **Any noun that names a kind of person — clerk, manager, approver, inspector, auditor, cashier,
> dispatcher — is an actor, and an actor becomes a ROLE GROUP.** Two personas doing different things on
> the same screen always means: one rule that answers "what may THIS user do here", plus data that is
> already scoped before it reaches the browser.

The last row matters: "only the owner may edit" is **not** a role group. Ownership is a property of the
row (who created it, who it is assigned to), so it is checked against the current user's identity, not
their groups. A requirement can need both at once — "a clerk edits their own drafts, a supervisor edits
any".

### 9a.1 The vocabulary rule — "role" in a PRD means ROLE GROUP here

> ✅ **A requirement that says "role", "user role", "role group", "group" or "permission group" is
> implemented against a ROLE GROUP.** Read them all as the same instruction. Role groups are the unit the
> platform gives you for this: they are per-project, an administrator manages them in the project's
> security screens, and a user may hold several at once.
>
> Do not try to branch on the individual low-level roles behind them, and do not invent your own
> permission table in a CRUD — a hand-rolled table drifts from the real membership the moment an
> administrator changes something, and it is not what the rest of the platform checks.

### 9a.2 The reader is known to your JS — for DRAWING, never as the protection

The page carries who is reading: `ctx.user` (`{id, email, firstName, lastName, name, roleGroups, roles}`,
`null` for an anonymous visitor) and the rule's own checks under `ctx.service.security`:

```js
ctx.service.security.hasAnyRoleGroup('<GroupA>', '<GroupB>')    // AT LEAST ONE of them
ctx.service.security.hasAllRoleGroups('<GroupA>', '<GroupB>')   // EVERY one of them
```

They answer from the same membership the page's own access checks use, at once and without a call, comparing names
case-blind as the rule does. The platform's "I am author" switch does not change these answers: switched off, it hides
only the author's tools on the page (the quick links, the plugins' settings, the right panel), never who the reader is.
`roles` are the roles the reader holds through their groups.

That is a UI convenience and nothing more. Author JS runs in the visitor's browser: anything checked there can be
edited in the console, and a hidden button's `ctx.callBl(...)` can still be typed. **The decision is made on the
server, by the rule or method the action calls** — §9a.4.

### 9a.3 The recipe — draw from `ctx.service.security`, decide in the rule

Draw per person straight from the groups:

```js
const sec = ctx.service.security;
approveBtn.hidden = !sec.hasAllRoleGroups('<Approver>', '<Trained>');   // both required
if (!sec.hasAnyRoleGroup('<Editor>', '<Supervisor>')) {
  form.querySelectorAll('input,select,textarea').forEach(el => el.disabled = true);
}
```

…and put the same question where the action happens. Inside any rule (EXECUTION, PREDICATE and VALIDATION all get
the same object) `service.security` answers for **the user the request is executed as**:

```groovy
if (!service.security.hasAnyRoleGroup("<Editor>", "<Supervisor>")) {
    throw new RuntimeException(service.global.locale.message('You may not edit this <entity>'))
}
```

When a flag depends on the RECORD — "the author of the draft", "the clerk it is assigned to" — the browser cannot
know it: let the rule that loads the screen return it beside the data (`[rows: …, canEdit: …]`, one call at mount)
and scope the data itself (§9a.5).

> ⚠️ The same pair exists for the low-level roles behind the groups (`hasAnyRole` / `hasAllRoles`, in a rule and in
> `ctx.service.security`) — **use the roleGroup pair.** Groups are what an administrator actually manages per
> project; branching on raw roles couples your screen to internals.
>
> ⚠️ In a rule there is no bare `hasAnyRoleGroup(...)` — always write the `service.security.` prefix, or the script
> fails with a missing-method error. And do not confuse it with `service.global.*` (the YAML global functions,
> doc 16): different namespace, different thing.
>
> ⚠️ **The browser and the rule answer from the same groups** — for an author too, whatever the "I am author" switch
> says. Draw from the browser's answer; decide with the rule's (the browser's copy can be edited by its reader). A
> group check that fails inside the rule answers a plain `false`, never an error — so smoke-test the groups you gate
> on once on your platform
> (`return [g: service.security.hasAnyRoleGroup('<a group you hold>'), me: service.security.user()]`).

### 9a.4 Hiding the control is not the protection

A hidden button is still callable: the visitor can invoke the same `ctx.callBl(...)` from the console.
Whatever the button does must ALSO be gated where it happens:

| The action | Where the real gate goes |
|---|---|
| a business-logic method (`ctx.callBl`) | the method's **execution access** restricted to the group (`mrjun.py crud method-access <alias> <method> --role-group '<Group>'`) **and** a check inside that method's own rule — refuse when the group is missing |
| a rule the component calls (`ctx.callRule`) | the rule's **execution access** restricted to the group (`mrjun.py rule access '<Rule>' --role-group '<Group>'`) **and** its own `hasAnyRoleGroup` check |
| a CRUD row action / table action | the action's visibility **and** its execution rule |
| a whole page or menu entry | ⛔ there is **no** page-level gate by role group ([19](19-build-decision-procedure.md) Phase 6) — gate every action on the page **and** scope its data, and leave the quick link out of the nav for everyone else |
| a breadcrumb action button (§7) | the rule the button calls, same as any other action |

Treat the JS check as *cosmetic*: it stops an authorised user from seeing clutter, nothing more. Execution access
([08 §"Execution access"](08-groovy-rules-and-context.md)) is the platform-level gate — the executor refuses the
call before any code runs, whoever calls — and its default is *any signed-in user*, so it protects nothing until you
narrow it. The in-rule check stays: it is the one that can look at the record (§9a.5).

### 9a.5 "Sees only their own" — scope the DATA, never the drawing

This is the half that is easy to get wrong. *"A clerk sees only their own records; a manager sees all of
them and can filter by clerk"* is **two** requirements:

1. **who may do what** — role groups, §9a.3;
2. **which rows exist for this user** — decided on the server, in the fetch.

> ⛔ **Never fetch everything and hide rows in JS.** Every row still travelled to the browser, so the
> "restriction" is a `Ctrl+U` away — and the page pays for data it does not show. This is the single most
> common mistake in this pattern.

Scope it where the rows are produced. The current user is available to the rule:

```groovy
// EXECUTION rule — "<Screen> Rows"
def me      = service.security.user()                                  // id / email / firstName / lastName
def seesAll = service.security.hasAnyRoleGroup("<Manager>", "<Supervisor>")

def filter = [:]
if (!seesAll) {
    filter.assignedTo = me.email                          // a clerk: only their own, decided HERE
} else {
    def picked = context.data.getAttr('assignedTo')       // a manager: the filter THEY chose
    if (picked) { filter.assignedTo = picked }
}
return service.crud.<entity>.find(filter)
```

> ⚠️ Two things this snippet depends on. **(a)** A conditionally-populated filter map only works when the
> CRUD method's SQL type-guards its placeholders — otherwise a partial map fails with *"could not determine
> data type of parameter $1"* and nothing renders; the `COALESCE` / cast forms are in
> [24c §2.4](24c-html-data-tables-and-paging.md). **(b)** On a dynamic CRUD, `assignedTo` must be a declared
> parameter used in **both** `findAll` and `count`, or the key is silently dropped and every row comes back
> ([04](04-crud-table-plugin.md)).

and the component simply draws what it is given, plus the filter control when allowed:

```js
const seesAll = ctx.service.security.hasAnyRoleGroup('<Manager>');   // drawing only — the rule decides again
const rows = await ctx.callRule('<Screen> Rows', { assignedTo: seesAll ? picked : null });
clerkFilter.hidden = !seesAll;    // the manager's "filter by clerk" control
```

Three consequences worth stating plainly:

- **The same rule serves both personas.** Do not write two screens; write one whose data rule knows who
  is asking. A second screen doubles every future change.
- **The manager's filter is an input, the clerk's scope is not.** A clerk's restriction must not be
  expressible as a parameter — if the browser can pass `assignedTo`, a clerk can pass someone else's.
  Note in the snippet above that the parameter is only consulted when `seesAll` is true.
- **Ownership is a column, so name it.** "Their own" has to map to something real on the row — the
  assignee, the author, the owning unit. If the PRD does not say which, that is a question for the
  customer, not a guess. Compare against `service.security.user().email` unless the column really stores
  the platform's internal user id (`user().id`).
- **A FIELD nobody-but-X may see is the same problem one level down.** "Supervisors also see the cost
  column" is not a JS `hidden` — the value would still be in the bridge response, one devtools tab away.
  Drop the field from the rule's projection for everyone else, exactly as you drop rows; see
  [24c](24c-html-data-tables-and-paging.md) §3.

### 9a.6 Traps

- ⛔ **Group names are data, not code.** They must name a role group that exists in the project (matching is
  case-insensitive, but nothing else is forgiven) — a wrong name is not an error, it is a silent `false`, and
  the feature disappears for everyone. Keep the names in one place
  in the rule, and use the project's real group names, not prose from the PRD.
- ⚠️ **Answers are cached per (user, group set).** A membership change is not necessarily visible on the
  next click; do not build a screen that expects an instant flip after an administrator edits groups.
- ⚠️ **An anonymous / public page has no user**, so every check answers `false`. If a screen is meant to
  be public, drive it from something other than role groups.
- ✅ **Default to hidden.** Write the JS so a failed rule call, or a reader the page does not know, leaves privileged
  controls *off* rather than on — a rule that fails to run must not open a door.

---

## 10 · Vendoring a library file

Prefer CDN `url`s. When you must ship an actual file (offline/private lib), it rides the **`tenant-files/`**
channel of the `.mrjun` — there is no separate upload step.

* **Export:** everything in file-storage under `t/<tenantId>/…` is copied into the zip as `tenant-files/…` with the
  `t/<tenantId>/` prefix stripped. `t/42/studio/echarts/echarts.esm.js` ⇒ `tenant-files/studio/echarts/echarts.esm.js`.
* **Import:** everything under `tenant-files/…` is re-uploaded at `t/<NEW tenantId>/…`.
* **Reference:** store the asset `path` **relative** — `studio/<lib>/<file>` — and the plugin prepends the current
  tenant id at render time, producing
  `<siteContext>/dokie-asset?p=t/<tenantId>/studio/<lib>/<file>`. A legacy absolute `t/<id>/…` path is used as-is
  and therefore **breaks after import** — `validate` WARNs on it.
* **Serving:** the platform serves `/dokie-asset`. Guard: the path must match
  `t/<digits>/studio/<something>`, must not contain `..`, and its extension must be whitelisted — otherwise
  **HTTP 403**. The whitelist is exactly:

  ```
  js  mjs  css  json  map  svg  html  htm
  woff  woff2  ttf  otf  eot
  png  jpg  jpeg  gif  webp
  ```

  Correct MIME per extension so `<script type="module">` / dynamic `import()` accept it;
  `Cache-Control` 1 hour. A path that exists but is unreadable returns 404, not 403.

> ⛔ **Only the `studio/` subtree is servable, and only with a whitelisted extension.** `mrjun.py asset add`
> accepts *any* clean relative path (it is a generic `tenant-files/` tool), so nothing stops you from shipping
> `libs/foo/foo.js` or `studio/foo/foo.wasm` — the file imports into file-storage perfectly and then **403s** on
> every page load. The browser reports it as a failed module import; the runtime logs
> `[Dokie] library load failed for "<identifier>"` and — by design — still runs your author code with `{}` libs,
> so the symptom is "my chart library is `undefined`", not "my file is missing". `validate` cannot catch this
> (it only checks that the path is relative). **Always vendor under `studio/<lib>/<file>` with an extension from
> the list above**, and confirm the asset actually loads on a live render (§11 step 7).

> ⚠️ **File and library names are sanitized.** When a library file is uploaded through the editor UI, every
> character outside `[A-Za-z0-9._-]` in the library name and in each path segment is replaced with `_`, and the
> stored path becomes `studio/<safeLibName>/<safeRelPath>`. So a lib named `my lib` lands under `studio/my_lib/`
> and a file `Chart Data.min.js` under `Chart_Data.min.js`. If you author the `studioModel` by hand, use the
> sanitized spelling — a hand-written `path` that disagrees with the bytes' real location resolves to a valid-looking
> url that 404s.

```bash
# 1) put the file into the bundle (it is uploaded to the project file storage on import)
python3 mrjun.py asset add studio/echarts/echarts.esm.js ./echarts.esm.js --project ./app
python3 mrjun.py asset ls --project ./app       # verify what will round-trip

# 2) reference it with a RELATIVE path in the studioModel:
#    { "kind": "JS_ESM", "path": "studio/echarts/echarts.esm.js", "entry": true, "order": 0 }
```

Multi-file libs: add each file under the same `studio/<lib>/…` prefix and give each an `order`; assets **inside one
lib** load strictly sequentially. A `.woff2` alone does nothing — a `FONT` asset is loaded as a
`<link rel="stylesheet">`, so fonts must arrive through a `CSS` asset containing `@font-face`.

---

## 11 · How to create one from scratch in `.mrjun`

1. **Node.** Add an `nct.html.plugin` in the page's content container (or in a `nct.parsis.plugin` slot), with a
   **symbolic identifier** you will recognise in `ctx.name`:
   ```bash
   python3 mrjun.py node add --parent "<Page name>" --plugin nct.html.plugin \
       --name "<Screen> UI" --identifier <entity>_ui --project ./app
   ```
2. **Main markup** → `properties.html.stringValue`. **Never leave it empty** — a studio-active node with no `html`
   renders nothing at all (§2). Give every element you drive from JS a stable class under **one prefix you choose
   per component** (`<pfx>-page`, `<pfx>-body`, … — the examples below use `x-`): the same prefix keeps your CSS,
   your `ctx.busy` block selectors and your query selectors from colliding with any other component on the page.
   Keep server-rendered `<plugin>` children *outside* any container you will rewrite (§6.4).
3. **The fetch rule** — one EXECUTION rule per screen, returning `[ok, …lists]`:
   ```bash
   python3 mrjun.py rule add --name "<Screen> Data" --type EXECUTION_RULE \
       --context <context-alias> --script @screen-data.groovy --project ./app
   ```
   Action rules (`Save <Entity>`, `Delete <Entity>`, …) the same way. The Studio **calls** rules, it never
   creates them → [08](08-groovy-rules-and-context.md), [11](11-business-logic-dynamic-crud.md).
4. **(only if vendoring)** `mrjun.py asset add …` (§10). Prefer CDN urls and skip this.
5. **studioModel.** Write the project JSON (§2) to a file and set it:
   ```bash
   python3 mrjun.py node set-studio <node-id-or-name> --json @studioModel.json --project ./app
   ```
6. **Validate + pack.**
   ```bash
   python3 mrjun.py validate --project ./app
   python3 mrjun.py pack ./app app.mrjun
   ```
   `validate` checks the studioModel parses, that every `libNames` entry is declared, and that asset paths are
   relative — and, in a multilingual project, WARNs on a `ctx.t(…)` whose text is not one literal (§9). It does **not** resolve rule names or CRUD methods — grep them by hand:
   `mrjun.py list rules --project ./app | grep '<Screen> Data'` — it *does* resolve the include graph and ERRORs
   on a cycle (§3.2), but it never expands it.
7. **Live-render.** Import, open the page, and check: the component draws, the breadcrumb buttons appear, the
   browser console is clean, the page source contains no `<!-- dokie: … -->` comment (a failed include — §3.2),
   and the screen still reads correctly on a **dark** skin ([24a](24a-theming-and-dark-mode.md)).

### 11.1 Worked example — an `<Entity>` console

**`properties.html.stringValue`** (the main document):

```html
<div class="x-page">
  <div class="x-head">
    <h2 class="x-title" data-i18n>Records console</h2>
    <!-- NO icon-wait here: the script drives this button with ctx.busy (§8). Both would arm the
         platform spinner on the same <i> and stack two rings. Pick ONE. -->
    <button type="button" class="btn btn-sm btn-secondary x-refresh">
      <i class="pe-7s-refresh-2"></i><span data-i18n>Refresh</span>
    </button>
  </div>
  <div class="x-kpis"></div>
  <div class="x-body"><div class="x-empty" data-i18n>Loading…</div></div>
</div>
```

**`css.byTheme["*"]`** — tokens only, no literal hex (see [24a](24a-theming-and-dark-mode.md)):

```css
.x-page   { padding: 12px; color: var(--bs-body-color); }
.x-head   { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.x-kpis   { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; }
.x-kpi    { background: var(--current-line, var(--bs-light));
            border: 1px solid var(--bs-border-color); border-radius: .5rem; padding: 12px; }
.x-kpi b  { display: block; font-size: 1.5rem; line-height: 1.2; }
.x-kpi span { color: var(--comment, var(--bs-secondary)); font-size: .8rem; }
.x-body   { margin-top: 16px; overflow-x: auto; }
.x-empty  { color: var(--comment, var(--bs-secondary)); padding: 24px; text-align: center; }
```

**`scripts[0].code`** (`name:"main"`, `libNames: []`):

```js
// ---- state + helpers -----------------------------------------------------
const state = { rows: [], selectedId: null, busy: false };
const q  = sel => ctx.root.querySelector(sel);
const esc = s => String(s == null ? '' : s);
const arr = x => Array.isArray(x) ? x : (x && Array.isArray(x.content) ? x.content : []);
// Every visible text is ONE ctx.t('…') literal or a data-i18n mark, in the project's default language (§9).

// ---- render --------------------------------------------------------------
function render() {
  q('.x-kpis').innerHTML = '';
  [[ctx.t('Total'), state.rows.length],
   [ctx.t('Open'),  state.rows.filter(r => r.status === 'open').length]
  ].forEach(([label, value]) => {
    const d = document.createElement('div');
    d.className = 'x-kpi';
    d.innerHTML = '<b></b><span></span>';
    d.querySelector('b').textContent = value;
    d.querySelector('span').textContent = label;
    q('.x-kpis').appendChild(d);
  });

  const body = q('.x-body');
  body.innerHTML = '';
  if (!state.rows.length) {
    const e = document.createElement('div'); e.className = 'x-empty';
    e.textContent = ctx.t('No <entity> yet'); body.appendChild(e); return;
  }
  const table = document.createElement('table');
  table.className = 'table table-hover mb-0';
  table.innerHTML = '<thead><tr></tr></thead><tbody></tbody>';
  ['#', ctx.t('Name'), ctx.t('Status')].forEach(label => {
    const th = document.createElement('th'); th.textContent = label; table.querySelector('thead tr').appendChild(th);
  });
  const tb = table.querySelector('tbody');
  state.rows.forEach(r => {
    const tr = document.createElement('tr');
    tr.dataset.id = esc(r.id);
    if (String(r.id) === String(state.selectedId)) { tr.classList.add('table-active'); }
    ['id', 'name', 'status'].forEach(f => {
      const td = document.createElement('td'); td.textContent = esc(r[f]); tr.appendChild(td);
    });
    tb.appendChild(tr);
  });
  body.appendChild(table);
}

function fail(msg) {
  const b = q('.x-body'); b.innerHTML = '';
  const a = document.createElement('div'); a.className = 'alert alert-danger mb-0';
  a.textContent = msg; b.appendChild(a);
}

// ---- server --------------------------------------------------------------
const paint = () => new Promise(r => setTimeout(r, 0));   // let the browser draw before we block (§4.4)

async function load() {
  if (state.busy) { return; }
  state.busy = true;
  // First arg is resolved inside ctx.root; `block` is NOT — scope it to this instance (§8).
  const done = ctx.busy('.x-refresh', { block: '#' + ctx.root.id + ' .x-body' });
  await paint();
  try {
    const d = await ctx.callRule('<Screen> Data', {});      // ONE call for the whole screen — and it BLOCKS
    if (!d || d.ok === false) { return fail((d && d.message) || ctx.t('No data')); }
    state.rows = arr(d.rows);
    if (!state.rows.some(r => String(r.id) === String(state.selectedId))) { state.selectedId = null; }
    render(); syncBar();
  } catch (e) {
    fail(String((e && e.message) || e));                    // incl. "dokieCallRule timed out" after 30s
  } finally {
    done(); state.busy = false;
  }
}

// ---- breadcrumb (page-level actions) ------------------------------------
function syncBar() {
  ctx.breadcrumb.set([
    { key: 'new', label: ctx.t('New <entity>'), icon: 'pe-7s-plus', variant: 'primary', order: 0,
      onClick: async () => { await ctx.callRule('Create <Entity>', {}); await load(); } },
    { key: 'del', label: ctx.t('Delete'), icon: 'pe-7s-trash', variant: 'danger', order: 1,
      disabled: !state.selectedId, block: '#' + ctx.root.id,   // scoped: `block` is document-wide (§8)
      onClick: async () => {
        await ctx.callRule('Delete <Entity>', { id: state.selectedId });
        state.selectedId = null; await load();
      } }
  ]);
}

// ---- wiring — BEFORE the first await (§6.3): after a teardown ctx.on() silently refuses ----
const onClick = e => {
  const tr = e.target.closest('tr[data-id]');
  if (tr && ctx.root.contains(tr)) {
    state.selectedId = tr.dataset.id;
    render(); ctx.breadcrumb.update('del', { disabled: false });
    return;
  }
  if (e.target.closest('.x-refresh')) { load(); }
};
ctx.root.addEventListener('click', onClick);
ctx.onCleanup(() => ctx.root.removeEventListener('click', onClick));

ctx.on('<entity>:changed', () => load());        // auto-removed at teardown
ctx.api.reload = load;                           // other components: ctx.byName('<entity>_ui').reload()

render();
await load();
```

**`<Screen> Data` (EXECUTION_RULE):**

```groovy
def page = [rowsInPage: 500, pageNumber: 0]
try {
    return [ok: true, rows: service.crud.<alias>.findAll(page) ?: []]
} catch (Throwable ex) {
    return [ok: false,
            message: service.global.locale.message('The <entity> list could not be loaded: {0}',
                    ex.getMessage() ?: ex.getClass().getSimpleName())]
}
```

---

## 12 · Constraints & gotchas

* **Empty `studioModel` ⇒ classic plugin.** Omit the property entirely for pure layout/markup nodes; a trivial
  `{"libs":[],"docs":[],"scripts":[],"css":{"byTheme":{}}}` counts as empty and buys nothing — while a
  *non*-empty one with an empty `html` property renders a blank component (§2).
* **All SELECTED scripts of one instance are ONE program.** (Which ones are selected is legacy-vs-include mode —
  §3.2.) They are concatenated with `\n;\n` into a single
  `AsyncFunction` body, so they share a scope — and a syntax error or a throw in one
  aborts all of them (`[Dokie] compile error …` / `[Dokie] runtime error …` in the console). Script names survive
  only as `//# script: <name>` comments, with no `sourceURL`, so stack traces show one anonymous VM frame.
* **No ES-module syntax in author code.** The body is a `Function`, so static `import`/`export` are syntax errors;
  dynamic `import(url)` works.
* **A «PDF» / «Print» button prints a TEMPLATE, never the component.** `window.print()` puts the screen on paper —
  navigation, buttons, the skin's colours, cut tables. Render the project's PDF template in the browser (a pinned pdfme 5
  bundle by dynamic `import()` and two fonts, all served by the project — never a CDN `+esm`) and print it from a hidden frame: [15 Part 6](15-pdf-and-mail.md#part-6-a-persons-pdf--print-button--the-template-rendered-in-the-browser-the-print-dialog-at-once)
  has the whole kit, domain-neutral, to put into the project's shared component library.
* **Script ↔ lib is by NAME**, and the linkage is fragile: if a script declares **no** libs, the runtime loads
  **all** declared libs; but as soon as *one* script declares any, libs nobody declared are **never loaded**.
  Renaming a lib does not update the `libNames` referencing it —
  `validate` ERRORs on the dangling reference.
* **Lib `order` is not a load barrier.** Libs are started concurrently; only
  the assets *inside* one lib are sequential. Two classic libs where B needs A's global can race —
  put both files in ONE lib, ordered.
* **The lib cache is page-global, first-wins.** Two components declaring the same lib name with different
  assets share whichever resolved first.
* **A failed library does not stop your code.** The runtime logs `[Dokie] library load failed …` and runs the
  author body anyway with `ctx.libs = {}` — so guard (`if (!ctx.libs.d3) { … }`) instead of assuming.
* **`ctx.byName()` cannot address a specific placement.** The plugin registry is keyed by content **identifier**
  while instances are keyed by `domId` — placing the same reusable content twice on
  a page leaves the second mount owning `Dokie.plugins[identifier]` ([24b](24b-html-composition-and-plugin-tags.md)).
* **The wrapper id is not stable across page instances.** `dokie-plug-<markupId>`
  is derived from a session-scoped Wicket sequence: page-unique and stable for the life of one component instance
  (a `refresh()` keeps it — §6.2), but different on every fresh page instance and whenever an ancestor re-render
  recreates the node. Read it at runtime as `ctx.root.id` when you need it (§8); never persist it, never write
  CSS against a literal `#dokie-plug-…`.
* **Bridge calls are synchronous and block the page** (§4.4) and reject after 30 s.
* **`ctx.contextData` is a frozen snapshot** and `{}` standalone (§5).
* **Secondary `docs[]` are no longer client-only.** A document pulled in by `<include src="x.html">` or by
  `await ctx.include('x.html', …)` is **server-rendered**, `<plugin>` tags and all (§3.1) — only `ctx.showHtml()`
  is still a bare client-side `innerHTML` swap with no `<include>` expansion, no `<plugin>` and no `<script>`
  execution (§6.4). Unchanged for every document either way: no templating, no interpolation, no escaping helper,
  no `enabled`/`order` fields, and duplicate names collapse.
* **Splitting a component does not shrink what the server parses.** The platform's HTML parse cache is keyed by
  the **whole expanded** document string, so ten small includes cost the same one large cache entry per render as
  the same markup written inline. Includes buy you structure, not a cheaper render — keep component bodies small
  for exactly the reasons you always did.
* **CSS is auto-scoped and specificity-raising.** Every selector is prefixed with the `#dokie-plug-…` id, so your
  rules outrank most host CSS but a library that portals to `document.body` (tooltips, modals, dropdowns) renders
  *outside* the scope and your CSS never reaches it. Details, the `:root/html/body` rewrite and the
  fail-open-on-malformed behaviour → [24a](24a-theming-and-dark-mode.md).
* **NOTHING checks your include graph while you hand-author it.** The rules below are enforced when a human
  saves the component in the authoring UI — which you are not using. Author them correctly yourself, and run
  `mrjun.py validate`, which now reports the three that are decidable offline: an include target that does not
  exist, an `src` with no extension, and an **enabled script that nothing includes** (so it never runs, §3.2). It
  also ERRORs on a **document→document include cycle** — the one shape that cannot be rendered at all.
  Two more are real and offline-invisible, because nothing offline expands the documents, so treat them as your
  own pre-flight list: an `<include>` written inside a `<plugin>` tag (whatever it brings in is dropped by the
  nesting rule), and a `<plugin id>` that appears more than once across the documents that can reach the screen
  (all of them bind ONE child node — and if they name different plugins, every render clears that node's stored
  configuration).
  A loop that runs *through a script* (`page.html` declares `<include src="router.js">` and `router.js` renders
  `page.html`) is legal and not an error: expansion stops at a script, so nothing can recurse, and at runtime the
  browser refuses to open a document that is already open above the target.
* **First-party trust only.** The author body shares the page's global scope (`$`, `bootstrap`, `Wicket`,
  `CodeMirror` are all reachable) and the bridge has no rule/CRUD allowlist (§4.4).

---

## 12a · Testing a component — by the PRD, like any screen

A studio component is the builder's own code, and no offline gate runs it — `validate` resolves its includes and
nothing more. So every component gets its own scenarios in `test-scenarios.md` (the contract's step 7, family r)
and its own tests in `test/` (step 7a, [30](30-live-test-bugfix-and-autotest.md) §7), written from what the PRD
says the screen does — and a red one is fixed like any other defect (30 §5):

| what the PRD says | the scenario proves | how the suite proves it (`pages/studio_page.py`) |
|---|---|---|
| it shows <data> | real values render — not an empty wrapper, the usual failure (a dropped document, a script that threw before drawing, a rule name that does not resolve — often with a clean console) | `with StudioComponent(page, "<root you authored>") as c: c.open(path, ready="<a selector only real data produces>")` waits for CONTENT inside the root — `text=` / `ready=`, never "some child exists" (a spinner is one); compare the values with the register they come from, or through `helpers/db.py` |
| a control does <action> | the action's effect — the record written, the number moved — read back after re-opening, and ONE click = ONE effect, also after an ajax re-render re-mounted the component (§6.2) | `click(...)` is a real click, never a synthetic event; `count_effect(...) == 1` |
| it pages, sorts, filters | across the server's pages, not within the first one ([24c](24c-html-data-tables-and-paging.md)) | read page 2 after paging; a filter value that matches nothing shows zero rows |
| empty, loading, error | each state drawn — the bridge REJECTS on a broken rule (§4.4), and the component must show that | provoke each (a filter that matches nothing, a role with no data) and `wait_text(...)` the state |
| role X sees / may do Y (§9a) | the control is drawn from `ctx.service.security`; a role without the right sees no control AND is refused by the rule if it calls anyway | as a test user holding the role (`as_user(...)`), and as one without it |
| it is localized (§9) | each locale's labels; no text of one language in another | the test file's `LOCALE`; a caption in another language is the platform's machine translation, not yours — read it from `nct_ui_get_component_texts` (or the live page) instead of writing it into `helpers/locales.py` |
| it works on a dark skin ([24a](24a-theming-and-dark-mode.md)) | readable on `Standard` and on a dark skin | `{manual}` — a person looks; the suite cannot judge contrast |
| always | no page error, no console error, no failed request while it works | `problems()` is empty at the end of each test |

⛔ **Give every component a stable ROOT hook in its main document** — an id or a component-unique class on its top
element (§2's prefix rule) — because that is what its tests locate. Never the platform's generated wrapper id: it
changes on every mount.

---

## 13 · Done when

**Done when:** every include resolves, and `test-scenarios.md` carries the component's scenarios — every claim the
PRD makes about this screen (§12a), including that it renders with an empty browser console — each automated in
`test/` with `StudioComponent`; and
the component's script-selection mode (§3.2) is the one you intended; one `<Screen> Data` rule
feeds the whole screen; every bridge call is inside `try/catch` and renders its error; page-level actions live in
the breadcrumb bar and morph by key as the user drills in; every timer/listener is registered through
`ctx.onCleanup`; the screen is readable on a dark skin; and `mrjun.py validate` exits 0.

- [ ] §1 answered honestly — a stock `crud.table.plugin` + form group genuinely cannot do this screen
- [ ] Node added with a **symbolic identifier** (`mrjun.py node add --identifier <entity>_ui`)
- [ ] `properties.html` is **not empty** (§2) and every JS-driven element has a stable class under one
      component-unique prefix
- [ ] `properties.studioModel` set with `node set-studio`; `libs`/`docs` omitted when unused
- [ ] Every `scripts[].libNames` entry names a declared lib (`validate` ERRORs otherwise)
- [ ] Vendored assets use a **relative** `path` under `studio/<lib>/<file>` with a whitelisted extension, and were
      seen to load on a live page — anything else 403s and `validate` cannot tell (§10)
- [ ] One EXECUTION rule per screen for reads; one per mutating action — all confirmed to exist by name
      (`mrjun.py list rules`)
- [ ] Every rule returns **plain maps/lists/scalars** — a non-serializable value makes the call reject (§4.4)
- [ ] Every visible text is ONE `ctx.t('…')` literal or a `data-i18n` mark, written in the project's default
      language — no hand-made per-language message maps (a `ctx.t({…})` map only for words the machine gets
      wrong), no `data-<lang>` attributes, no locale returned by a rule; values go in
      placeholders; each project language checked **live** (§9). Rules read the locale with
      `service.global.locale.getKey()` / answer with `service.global.locale.message('…')`, never
      `context.data.localeKey` (always `null`)
- [ ] Every `ctx.callRule`/`ctx.callBl` is wrapped in `try/catch`; empty and error states are rendered
- [ ] On a **public** page: only `ctx.callRule`, every rule it calls has access `anyone` (`mrjun.py rule access
      '<Rule>' --access anyone`), the CRUD methods behind them stay at their default, and `validate` shows none of
      the "runs for ANONYMOUS visitors" / `ctx.callBl` public-page warnings (§4.1–§4.3)
- [ ] **One** bridge call per interaction, never in a loop; a `paint()` yield before the call (the transport is
      blocking — §4.4)
- [ ] No `setHtml`/`showHtml` if the main document contains `<plugin>` tags — a document that carries them is
      brought in with `ctx.include`, into an empty container or with `{mode:'append'}` (§6.4, §3.1)
- [ ] Includes: every `src` carries its **extension** and resolves, and one `.js` include anywhere means **only**
      included scripts run — `validate` resolves both and ERRORs on a cycle; it never expands, so post-expansion
      duplicates stay yours (§3.1, §3.2)
- [ ] `ctx.on(...)` / `ctx.onCleanup(...)` registered **before the first `await`** (§6.3)
- [ ] Timers / non-bus listeners registered via `ctx.onCleanup`; one delegated listener on `ctx.root`
- [ ] Every `block` selector (`ctx.busy`, breadcrumb `block`) is scoped to this instance — it is matched
      document-wide (§8)
- [ ] Breadcrumb buttons: explicit ASCII `key`, an `icon`, an `async` `onClick`, ≤ 20 per instance; the page's
      layout really contains `site.breadcrumb.plugin`
- [ ] `css.byTheme` uses `"*"` + theme tokens (no literal hex); checked on `Standard` **and** a dark skin
- [ ] `mrjun.py validate --project ./app` exits 0, then `mrjun.py pack`
- [ ] Its scenarios (§12a) are in `test-scenarios.md` and automated in `test/`; the main document's top element
      carries the stable root hook the tests locate
- [ ] **Live-rendered**: component draws, buttons appear and act, console clean

---

**See also:** [24a](24a-theming-and-dark-mode.md) (theme tokens, CSS scoping, dark mode) ·
[24b](24b-html-composition-and-plugin-tags.md) (`<plugin>`/`<include>` grammar, slots, reuse) ·
[24c](24c-html-data-tables-and-paging.md) (server-paged tables in a component) ·
[24d](24d-html-component-structure.md) (splitting one component into documents and scripts — `<include>`,
`ctx.include`, when to split) ·
[24e](24e-html-field-control.md) (the component as a form field's input — `ctx.field`, value types) ·
[14 §1.1](14-plugin-catalog-all.md) (the classic html plugin) ·
[14a](14a-plugin-config-reference.md) (field-level config reference) ·
[01](01-content-model-and-pages.md) (content tree, pages, roleAccess) ·
[04](04-crud-table-plugin.md) (the stock table — and the one-table-per-page rule) ·
[08](08-groovy-rules-and-context.md) (rule types, context) ·
[09](09-groovy-hints-and-live-context.md) (live context data shape) ·
[11](11-business-logic-dynamic-crud.md) (dynamic CRUD methods and paging) ·
[16](16-groovy-service-api.md) (`service.*` API) ·
[19](19-build-decision-procedure.md) (when a custom component enters the plan) ·
[20](20-localization.md) (project locales and per-locale text) ·
[22](22-charts-params-and-filters.md) (charts — reach for these first) ·
[23](23-distribution-and-known-gaps.md) (what `validate` still cannot check) ·
[`tools/README.md`](tools/README.md) (`node set-studio`, `asset add`, `validate`, `pack`)
