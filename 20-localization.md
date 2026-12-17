# 20 — Localization (the hub)

> 📐 **Field evidence — the slots that really carry locales, and the dead zones:** [07-localization.md](references/07-localization.md). Measured across four delivered projects, domain removed; it says which of this doc's options production chose, and where it contradicted them.

**What this is.** The single entry point for *"how localization works"* across the platform (Dokie / NCT /
mrjun) and, more usefully for a builder, **what you must author per locale in the export and what you cannot**.
Localization is genuinely cross-cutting: ~15 of the other docs each carry their own slice. This doc gives the
**layer model**, the **complete per-locale export-key inventory** (linking into the doc that owns each exact
JSON), and the one rule that is missing everywhere else — **hand-authoring the export gets you no
auto-translation, so you must fill every `tenant.json.locales` key yourself.**

Every claim below is stated as **behaviour you can observe in a running project or in the export JSON**.
Claims about the export shape were checked against real, working project
exports — you can re-check any of them with `jq` against your own bundle.

---

## (i) The layer model — L0 to L5

Localization is six distinct concerns. A builder editing `.mrjun` touches **L0, L2, L3** directly; **L1, L4, L5**
are runtime/platform behaviour you author *toward* but cannot fully set from the export.

| Layer | Concern | Where it lives | Author from the export? |
|---|---|---|---|
| **L0** | The **locale set** (which languages exist) | `tenant.json.locales` | **Yes** — the `locales` array (only) |
| **L1** | **Key-based UI strings** (buttons, menu chrome, framework messages) | the platform's localization-service DB (`translation` table) | **No** — not in the export at all |
| **L2** | **Content maps** — per-locale *authored* text (names, captions, labels) | `branches.json` / `rep-objects.json` (`localizedNames`, `localizedStringValue`, …) | **Yes** — you write every map |
| **L3** | **Entity data** — per-locale *row values* | `localize[field][locale]` inside a jsonb column, in `project-db.dump` | **Yes** (+ runtime bulk auto-fill) |
| **L4** | **Runtime resolution & rendering** — session locale → tables/forms/Groovy | runtime (session / cookie / `?lng`) | **Partially** — the `multiLanguage`/`localized` flags author the behaviour |
| **L5** | **Auto-translate** — an external MT service fills empty locales | live UI only (never on import) | **No** — understand it, then hand-fill |
| **L5′** | **Texts written in CODE** — a studio component's `ctx.t('…')` / `data-i18n`, a rule's `service.global.locale.message('…')` | the platform's translation memory, addressed by the text — made at run time, per reader's language | **Yes, as code** — write each text ONCE in the default language; nothing to fill ([24 §9](24-html-component-studio.md), [16](16-groovy-service-api.md)) |

**The one thing to remember:** L2/L3 maps are keyed by the full locale string (`en_US`, `hy_AM`, …). Resolvers
fall back **full-key → language-only (`en`) → first non-blank → legacy scalar** (where a deprecated scalar still
exists). Empty target-locale slots are auto-filled **only inside the live UI (L5)** — on **import there is no
translation**, so a blank locale stays blank. Author every locale.

---

## (ii) L0 — the locale set

`tenant.json.locales` is a JSON array of Java `Locale.toString()` keys — one entry per language the project
offers, in your chosen order:

```
["en_US"]                      a single-language project
["en_US","fr_FR"]              two languages
["en_US","ru_RU","hy_AM"]      three; the first is the fallback when defaultLocale is unset
```

- Stored per project on the tenant: the locale list and the default locale. An empty list falls back to the
  platform's single built-in default locale.
- **DEFAULT language — `tenant.json.defaultLocale` (round-trips; SET IT).** The project has a DEFAULT/authoritative
  locale, chosen in the settings plugin ("Default language" dropdown; it auto-resets to `locales[0]` if the chosen
  default leaves the selected set). It is what base-column values, the form default-locale write, choices-label
  fallback, and `locale fill`'s source all key off. **It round-trips in the `.mrjun` as `tenant.json.defaultLocale`**
  (a `Locale.toString()` string, e.g. `"hy_AM"`): export copies it, and import applies it on both paths —
  the content-import path sets it too, guarded to `defaultLocale ∈ locales`.
  ⚠️ *Older exports omit it* (it was null when they were made, and gson skips nulls — do not conclude it "can't be
  set"). **Author it:** `mrjun.py locale set-default --locale <loc>` (must be one of `locales`). The toolkit's
  `default_locale()` = `tenant.json.defaultLocale` when set-and-valid, else `locales[0]`
  (`tools/mrjunkit/core.py`). If you don't set it, consumers fall back to `locales[0]` — so **put your authoritative
  language FIRST in `locales` AND set `defaultLocale` to it** (belt and braces).
- **Which languages there are to choose from:** `en_US`, `ru_RU`, `hy_AM`, `fr_FR`, `fa_IR` (Persian — read from right
  to left, see §(vi)). Use exactly these keys. ⛔ The import takes any key and nothing warns, but a language the
  installation does not have is offered to nobody — and an installation from before 2026-12 then answers 500 wherever it
  reads the project, the organization's whole projects console included. `fr_FR` and `fa_IR` are as new as that: before
  you deliver a project with one of them, the installation it goes to must list it in Settings → Localization. A PRD that
  asks for a language outside this list is a question for the user, not a key to invent.
- The screens' own texts (L1) need nothing from you in any of them: a language a project has just chosen gets them all
  from the machine translator by itself, within about a minute.

**Builder rule:** decide `locales` in **Phase 0** ([19](19-build-decision-procedure.md)); it is a
high-blast-radius parameter — every `localizedNames`/`localizedButtonNames`/nav `localizedMap`/enum `displayName`/
caption/label you write later must cover exactly this set. ⚠️ **ASK the user (AskUserQuestion) — do NOT pick a
default** (`system_prompt.txt` Operating Principle 1). "Ask *or* record an assumption" is too weak here: a wrong
locale set re-touches every downstream entity, and — just as bad — **a single-language project that was
mistakenly built multilingual carries dead `localized` machinery** (see the single-language rule in §iv). Get the
exact set, then honour it everywhere. **Also decide WHICH of the chosen locales is the DEFAULT** (authoritative)
language — the one the PRD is written in / base values are authored in — then set it: put it **first** in
`tenant.json.locales` AND run `mrjun.py locale set-default --locale <loc>` (§ii). For a single-language project the
default is trivially that one language.

---

## (iii) L1 — key-based UI strings (understand, do NOT author)

Static UI text (button captions, menu chrome, framework messages — the strings a `<wicket:message>` or
`getString(key)` resolves) is **not** stored in locale-suffixed `.properties` files (there are **none**)
and **is not in the export**. UI string resolution is bridged to a **localization
microservice**:

```
UI string lookup by key / <wicket:message>
   └─ platform string loader
        └─ localization microservice (base `/api/localization`)
             └─ translation table (unique on key, target language)
                  └─ external MT service (en → target)
```

- The platform talks to the localization microservice through internal, service-role-only endpoints (base
  `/api/localization`): `GET /internal/message`, `GET /internal/keys`, `POST /internal/setmessage`,
  `POST /internal/translatePure`. `GET /internal/message` returns the supplied default
  **verbatim for `en_US`**; for any other locale it translates from `en` into that locale's language part
  (the segment before the `_`).
- Storage = table **`translation`**, unique on `(kkey, target_lang)`. Engine = an **external machine-translation service** configured per deployment
  (DB-cached lookups, uncached `translatePure`). No
  LLM in the path.
- The admin UI to edit these key translations = plugin **`admin.localization.plugin`**,
  catalogued in [14-plugin-catalog-all.md](14-plugin-catalog-all.md).

> **Builder relevance.** These strings live in the localization-service DB, **not** in `branches.json`. A builder
> editing `.mrjun` **cannot** set them and should not hunt for them in the export. The line to keep straight:
> **UI-chrome text = L1, out of reach; content/data text = L2/L3, editable.**
>
> The real base path is `/api/localization` with every method under `/internal/…` (service-role only).

---

## (iv) L2 — content / authoring per-locale maps (editable in the export)

Everything with per-locale *authored* text that you write into `branches.json` / `rep-objects.json`. The shared
editor shows one text field per project locale.

### The export-key inventory

Each row links (file-level) to the doc that owns the exact JSON shape — do not duplicate it here.

| Export key | On what | Documented in |
|---|---|---|
| `localizedStringValue` (slot `propertyType:LOCALIZED_STRING`) | content-property text: page `pageTitle`/`pageDescription`, label `text`, link `name`/`link`/`params`, localized HTML (`html.localized.plugin`) | [01](01-content-model-and-pages.md), [03](03-generate-fields-from-crud.md), [14](14-plugin-catalog-all.md) |
| `localizedNames` | CRUD table/tree **column** captions & **action** names; process-table columns; List columns; **subform** names; **tab** names; user-task actions | [04](04-crud-table-plugin.md), [05](05-crud-tree-and-process-table.md), [06](06-form-groups-and-mapping.md), [07](07-workflows-and-tasks.md), [01](01-content-model-and-pages.md) |
| `localizedButtonNames` | in-form SUBMIT-button label for a **non-direct** action; CRUD import button | [04](04-crud-table-plugin.md), [06](06-form-groups-and-mapping.md), [07](07-workflows-and-tasks.md) |
| `localizedLabels` | Dynaform **action button** plugin label | [02](02-form-controls-reference.md), [14](14-plugin-catalog-all.md) |
| `defaultValueLocalized` | form-control static default value, per locale (for `localized:true` fields) | [02](02-form-controls-reference.md), [03](03-generate-fields-from-crud.md) |
| `localizedHeaderLabel` | List form-control heading | [02](02-form-controls-reference.md) |
| `infoText` | generated-field help/tooltip text (map) | [03](03-generate-fields-from-crud.md) |
| `mandatoryValidationMessages` / `validationMessages` | localized "required" / validation error texts | [02](02-form-controls-reference.md), [08](08-groovy-rules-and-context.md) |
| `helpSettings.localizedMap.message` | `nct.help.plugin` message per locale | [03](03-generate-fields-from-crud.md), [14](14-plugin-catalog-all.md) |
| `localizedMap` (nested `field → locale → value`) | left-nav quick links (`linkModel.localizedMap`); tab legacy `localizedMap.name`; any localized-map bean | [01](01-content-model-and-pages.md), [14](14-plugin-catalog-all.md), [17](17-left-nav-quick-links.md) |
| ⛔ **none — no per-locale key exists** | **chart text**: everything typed into a `chart.js.plugin`'s JS / HTML / Css tabs (title, axis titles, legend, dataset labels, tooltip strings, the HTML heading) | ⛔ see "Chart text has NO per-locale slot" below + [22](22-charts-params-and-filters.md) |

Two per-**form**/per-**control** flags gate L3 (not maps themselves), covered under L4 below:
`multiLanguage` (on the form) and `localized` (on the control).

### ⚠️ Load-bearing rule — no legacy `name` on a CRUD action → the action renders **blank**

A CRUD table action has **no** `name` field — its declared fields are exactly `id`, `localizedNames`,
`localizedButtonNames`, `icon`, `formGroupIdentifier`, `direct`, `predicateIdentifier`,
`onBeforeStartRuleIdentifier`, `onBeforeCompleteRuleIdentifier`, `submitForm`, and the label is read from
`localizedNames` only. So an action authored with only a top-level `name` **renders with an empty label**. Columns and tabs
*do* keep a deprecated `name` fallback — actions do
not. **Author `localizedNames` (and `localizedButtonNames` for non-direct actions), covering every locale.**

### The coverage rule

**Author every `tenant.json.locales` key in every L2/L3 map.** Blank target-locale slots are auto-filled **only
in the live UI** (L5) — on **import there is no translation**. This is exactly the
[13 §5](13-master-playbook-empty-to-dynamic-project.md) checklist item "`localizedNames`/`localizedButtonNames`
cover all `tenant.json.locales`" and the [19](19-build-decision-procedure.md) Done-when gate.

### ⚠️ Two failure modes authors hit (both were live bugs — check them every build)

**1. Same string in every locale → that language shows under ALL locales.** A per-locale map filled with one
value — `{"en_US":"Ստորաբաժանումներ","ru_RU":"Ստորաբաժանումներ","hy_AM":"Ստորաբաժանումներ"}` — is **not** localized:
the English UI shows Armenian (covering all keys is necessary but **not sufficient** — the *values* must differ per
language). Two toolkit paths silently produce exactly this and MUST be corrected:

- **Nav quick links.** `quicklink add --label <one string>` fans that single label across every locale
  (`quicklink_cmds.py._localized_map` = `{loc: name for loc in locales}` — one string → all keys). For a
  multilingual project, pass **per-locale labels**: `quicklink add --page X --label-loc en_US=Employees
  --label-loc ru_RU=Сотрудники --label-loc hy_AM=Աշխատակիցներ …` (repeatable; the toolkit now warns if you pass a
  single `--label` on a 2+-locale project). Use the single `--label` only for a **single-language** project. See
  [17](17-left-nav-quick-links.md). (`validate` also WARNs when a multilingual project has an authored per-locale
  name map whose values are identical across locales.)
- **Enum dropdowns.** An `enumValues` snapshot carries ONE `displayName` per value — a single string, shown under
  every locale. For a MULTILINGUAL project, localize the options via a **choices rule** over a `localized` lookup
  table ending in `toSelectOptionsLocalized(list,"<key>","<display>",null,"<localizationField>")`
  ([02](02-form-controls-reference.md) §4a, [08](08-groovy-rules-and-context.md)) — NOT a one-string snapshot.
  A snapshot is acceptable **only** for a single-language project or a genuinely code-only value the user never
  reads in prose. (An enum backed only by a CHECK constraint that must be multilingual ⇒ promote it to a small
  `localized` lookup table + a choices rule.)

**2. SINGLE-LANGUAGE project (locales has exactly ONE entry) — author NONE of this machinery.** `localized:true`,
entity `localize`/`localized` jsonb, `multiLanguage:true`, and multi-key per-locale maps all exist to serve **2+**
locales; with one locale they are pure overhead and the very source of the "same string everywhere" confusion.
Author **plain values**: single-key maps (or the deprecated `name`/base column where allowed), **no**
`localized:true` on any field, **no** `localize` jsonb, **no** `multiLanguage:true`. This is decided by the
Phase-0 language elicitation — do not stamp `localized` reflexively.

### ⛔ Chart text has NO per-locale slot — the one dead zone in this doc

Every other authored string above has a per-locale map. **A chart does not.** A `chart.js.plugin` node keeps its
whole configuration in `properties.Javascript.stringValue`, and in that model the `js`, `html`, `css` and each
per-theme `cssByTheme` block are **plain strings** — there is no `localizedJs`, no `localizedMap`, no
`LOCALIZED_STRING` property slot anywhere in the chart model (see the [22](22-charts-params-and-filters.md) field
list). So every word typed into the JS tab — `title.text`, axis titles, legend and dataset `label`s, tooltip
callbacks — and every word in the HTML tab renders **identically under all locales**. There is nothing for
`mrjun.py locale fill` to fill and nothing for `validate` to warn about: **the gap is invisible to every offline
gate** (also listed in [23 §4](23-distribution-and-known-gaps.md)).

What *is* localized without any authoring: the platform's own chart chrome. The click-to-filter badge ("Click to
filter" / "Clear filter") is resolved through the **L1** key path (§iii), so it follows the viewer's language.

**Workarounds, best first.** Each moves the words out of the chart's own string slots:

1. **Put the wording OUTSIDE the chart.** A heading/caption authored as an `nct.label.plugin` sibling above the
   chart carries a real `LOCALIZED_STRING` `text` property (row 1 of the inventory), so it is per-locale like
   everything else. Keep the chart itself wordless: no `title` in the JS, series identified by the data. This is
   the cheapest correct answer and it is what a multilingual dashboard should do by default.
2. **Bind the remaining text as DATA, through a replacement query.** A `$$('<name>', <default>, 'String[]')`
   placeholder whose replacement uses the **Query** strategy takes its value from a SQL column — so a query that
   selects the per-locale text (e.g. the `localize`/`localized` jsonb key of §v) feeds translated category labels,
   series names and axis captions into the chart. ⚠️ **Nothing injects the session locale into a chart query.** A
   replacement query is executed with the parameter values the shared filter bar put in the session
   ([22](22-charts-params-and-filters.md)), so there is no automatic `:locale` — the locale has to arrive as an
   ordinary query parameter (a filter-bar param, with a default), or the SQL has to pick a locale itself. That
   makes this workaround good for *data-derived* labels and awkward for anything else.
3. **Build the visual as an HTML Component Studio component instead** ([24](24-html-component-studio.md)). Its
   texts are written once, in the default language, as `ctx.t('…')` / `data-i18n` and arrive translated
   ([24 §9](24-html-component-studio.md)); `ctx.lang` (not `ctx.locale` — `ru_RU` is no language tag) feeds a chart library's own locale option, and
   `ctx.service.global.formatting.*` formats numbers and dates the reader's way. This is the only path on which a
   chart's *static* text genuinely follows the language. A rule it calls gets the reader's locale too
   (`service.global.locale.getKey()`, §vi) — ⚠️ `ctx.callBl` carries **no** locale, so use `ctx.callRule` for a
   server-side answer that must be locale-aware.

For a **single-language** project none of this matters: type the text in that language and move on — one more
reason to settle `locales` in Phase 0 before any dashboard work starts.

### ⛔ A GROOVY RULE often has no locale — then every sentence it shows carries all of them at once

**Where a session locale reached the rule** — a component's `ctx.callRule`, a form's validation rule, a dropdown's
choices rule ([16](16-groovy-service-api.md) ⛔ lists which) — write the sentence ONCE, in the default language,
with placeholders for its values, and let the platform translate it:

```groovy
throw new RuntimeException(service.global.locale.message('A record in status {0} cannot be edited', row.status))
```

Only the rule's own literals are translated — a sentence glued from values (`'… ' + row.status`, a `"${…}"` string)
comes back as written, so keep values in placeholders.

**Everywhere else a rule cannot ask which language the caller is reading in.** `service.global.locale.getKey()`
answers only where a session context reached the rule (§vi); a persist hook, an action engine, a workflow
complete-rule and a scheduler sweep have none — and there `message('…')` hands the text back as written. So every
string such a rule hands a user —

* `throw new RuntimeException('…')` → the red toast,
* `return [ok: true, message: '…']` → the green toast,
* an audit `note: '…'` → the register,

— must carry **every project language in the one string**, conventionally separated by ` / `:

```groovy
throw new RuntimeException('Այս կարգավիճակում փոփոխությունն արգելված է'
    + ' / Изменение в этом статусе запрещено'
    + ' / A record in this status cannot be edited')
```

When the sentence is built from values, repeat the value per language rather than appending it once:

```groovy
message: 'Ստեղծվեց ' + n + ' խմբաքանակ'
       + ' / Создано партий: ' + n
       + ' / Lots created: ' + n
```

**Why this is the most-missed layer.** Everything visible on a happy path is L2 content with a real
per-locale map, so the screens look perfect in all three languages. Rule strings only appear when
something is **refused** — a wrong status, a missing right, a blocked close — and a walkthrough that
completes successfully never sees one. Measured on a delivered MES: **170 monolingual user-facing
sentences** shipped behind screens that had been reviewed in all three languages.

Two more places the same blindness hits:

* **`hy / ru` but no `en`.** A partially translated string passes the eye of a reviewer who speaks
  the first two. Count the segments, do not read them.
* **Latin words inside the other languages.** `Պատվերը փակված է։ Պատրաստի lot՝ …` reads as unfinished
  in Armenian; so does an Armenian sentence pasted into the Russian segment.

`mrjun.py validate` reports a user-facing rule expression written in one script — it reads the whole
`+`-chain, so a message assembled per language is correctly seen as multilingual. A sentence passed to
`service.global.locale.message('…')` is NOT judged: the platform translates it wherever a reader's locale reaches the
rule, and validate cannot see whether THIS rule gets one. In a persist hook, a register row action, a workflow task
or a scheduler such a sentence shows one language — and passes validate silently. Use `message` only in rules a
screen calls (a component's `ctx.callRule`, a validation rule, a choices rule); write every language in the others.
`validate` does WARN when a `message(…)` call's text is not one literal (glued from values): that one is never
translated anywhere.

### ⛔ An enum column shows its raw CODE unless you point at the translated twin

`WAITING_MATERIALS`, `RAW_MATERIAL`, `BOX` — the same text in every language. Enum localisation
is **three** edits and the middle one is the one that gets skipped:

1. join the vocabulary in the crud's SQL and select the code as `<field>_label`;
2. publish the translation: `'<field>Label', COALESCE(rl.localize->'label', '{}'::jsonb)` inside the
   row's `localize` object;
3. **point the table column's `fieldExpression` at `<field>Label`** — the step that is forgotten,
   because after (1) and (2) the data is right and the screen still is not.

The same applies to a **joined** entity's name: the parent's `localize` needs the nested key
(`'item', jsonb_build_object('name', COALESCE(j1.localize->'name', '{}'::jsonb))`) or the column over
`item.name` prints whatever the base column holds.

### ⛔ A REPORT does not inherit any of this

A report crud is SQL over a join, so it has no `localize` column of its own and nothing localises it.
It will happily select `s.name_hy` and print Armenian to an English reader. Build the map in the
SELECT and declare it:

```sql
SELECT …,
       jsonb_strip_nulls(jsonb_build_object(
           'skuName', s.localize -> 'nameHy',
           'status',  (SELECT rl.localize -> 'label' FROM ref_label rl
                        WHERE rl.vocabulary = 'order_status' AND rl.code = po.status
                          AND rl.deleted = false LIMIT 1)
       )) AS localize
FROM …
```

then set the crud's `localizationField` to `localize` and add `localize` to its `dtoFields`. The keys
are the **DTO field names the report's columns use** — `skuName`, not `sku_name`.

### ⛔ Four platform slots have no per-locale variant at all

Beyond charts (above), these render one fixed string under every locale:

| What | Where it comes from | Remedy |
|---|---|---|
| the breadcrumb's page name | the page's `name` field | derive it from the page's localized `<title>` / a generated alias→title map, in a global script |
| a crud table's card title | the dynamic CRUD's `name` for the author — but its `alias` for every other role (platform 2026-11) | it duplicates the breadcrumb or the tab label on a tabbed page — hide it; a script that localizes it keys BOTH the name and the alias, and is checked signed in as a business role, not as the author |
| the filter submit button | `settings.buttonName`, a plain STRING | swap the caption per `document.documentElement.lang` |
| the row-actions column header | platform-rendered | same |
| a process table's card title | the workflow's `name` | a name→caption table in the same script |

All five are display-only text, so the honest fix is one small **global resource**
([29-global-resources.md](29-global-resources.md)) that reads `document.documentElement.lang` and
rewrites them. Keep it to captions the platform genuinely cannot localise — a global script that
starts rewriting *data* is a maintenance trap.

---

## (v) L3 — entity DATA localization (per-locale row values)

The value inside a data row, per locale. Structure: `localize[fieldName][localeKey] = value` (nested variant
`localize[field][jsonPath][locale]` for ObjectNode fields).

- **Canonical wire key = `localize`.** Every UI consumer sends/reads this key.
- **Built-in (static) CRUD** satisfies it by convention: its localization field is literally named `localize`
  and holds a JSON object. The platform enforces **exactly one** such JSON-object field per CRUD.
- **Dynamic CRUD** has no fixed data class, so the author picks the underlying **jsonb column** name, stored in
  the CRUD's `localizationField`. The
  platform **aliases that column to the canonical `localize`** on read and accepts it back under `localize` on
  write. So a dynamic
  CRUD behaves identically to a built-in CRUD to every UI consumer.
- **Column spelling differs by project style** — projects in the wild spell the jsonb column either **`localized`**
  or **`localize`**, consistently across their CRUDs (check yours with
  `jq '.cruds[].localizationField' dynamic-cruds.json`; a CRUD with no localized data at all carries `null`).
  Both alias to the same wire key — see [10](10-database-management.md) §column style.
  Keep whichever spelling the sibling CRUDs use.

**What the stored jsonb looks like** (the map keys are the *DTO/camelCase* field names, e.g. `zoneType`, not the
DB column `zone_type`):

```json
{"name": {"en_US": "Wire Transfer", "hy_AM": "Փոխանցում"}, "termDays": {"en_US": "30", "hy_AM": "30"}, "categoryLabel": {"en_US": "Payment", "hy_AM": "Վճարում"}}
{"zoneType": {"en_US": "Bonded warehouse", "hy_AM": "Մաքսային պահեստ"}}
{"zoneType": {"en_US": "Logistics", "hy_AM": "Լոգիստիկա"}}
```

The column is `null` until localization is run for that row.

#### ⚠️ Load-bearing: a seeded value keyed by LOCALE at the top is a translation that never applies

`{"en_US": "Fabric", "ru_RU": "Ткань"}` has no field level: the resolver asks `localize["label"]["ru_RU"]` and finds
nothing. A delivered project seeded every label and name this way and showed them in the authoring language in every
session for two months — while the rows its users created through the forms (which write `{"label": {…}}`) translated.
Write `{"<dtoField>": {"<locale>": …}}` always; `validate` ERRORs on the flat shape
([35](35-semantic-types-and-field-decisions.md) §5).

#### ⚠️ Load-bearing: a seeded key that is the COLUMN name is a translation that never applies

The camelCase note above is not cosmetic. The resolver looks the key up under the **DTO field name** the CRUD
exposes (`dtoFields[].fieldName`), so seeding the jsonb straight from the database column names produces a
column that never translates — and it fails **selectively**, which is what makes it expensive: single-word
fields (`name`, `node`, `detail`) spell the same in both conventions and work, so the register shows some
columns in the user's language and others in the authoring language, with a complete translation sitting in
the same jsonb on the same row. Nothing logs. It reads as "the translation is missing" and sends you to
look at coverage instead of at the key.

    seeded from the column      resolver looks for       result
    "main_node":     {…}        localize["mainNode"]     never applied, column stays in the authoring language
    "semi_finished": {…}        localize["semiFinished"] never applied
    "name":          {…}        localize["name"]         works — the two spellings coincide

`validate` now ERRORs on this (`_check_localize_keys`): it reads the jsonb keys out of `project-db.dump`, maps
each table to its CRUD via that CRUD's `findAll`, and reports any key that is a `displayName` (column) whose
`fieldName` is spelled differently, naming the key it should be. A key matching no field at all is a WARN —
dead weight, but harmless.

⚠️ When probing seeded coverage, remember the shape is `{field: {locale: value}}` — `localize ? 'en_US'` tests
the TOP level and reports 0 % on fully-translated data. Test `localize->'<field>' ? 'en_US'`, and see
[11](11-business-logic-dynamic-crud.md) for why that `?` cannot go in a CRUD method.

- **Per-field bulk Localize** (populate every row's `localize[field][locale]` across all locales by
  auto-translation, as a background task): it pages the rows, translates via
  the MT service, writes `entity["localize"][fieldExpression][localeKey]`, and persists via the
  CRUD's `update`. Driven from the DynamicCruds "Business Logic" plugin and the CRUD-table column
  "Localize" button. This is the main way real data gets translated at scale — see
  [11](11-business-logic-dynamic-crud.md).

**Builder note:** you can hand-seed the jsonb `localize`/`localized` values directly in `project-db.dump`
(matching the shape above, covering every locale), or leave it null and localize in the live UI post-import.
There is no toolkit command for it.

### The `localized:true` form-field flag — author the per-locale INPUT

L3 above is the *data*; this is the *form control* that writes it. A text/textarea/dropdown/… control reads &
writes per-locale values into `localize[fieldExpression][locale]` **only** when its settings carry
`"localized": true` (UI label "Localized" / "Store localized values for this field"). Three prerequisites, **all required**, or the
control silently reads/writes the base column → it is an ordinary one-language field:

1. **The field:** add `"localized": true` to `properties.settings.stringValue`. (Nothing else changes: a
   localized "Name" field is ordinary text-field settings **plus** that one flag.)
2. **The form:** `multiLanguage: true` on the form (`rep-objects.json → forms[]`) — turns every `localized` field of
   it into a field with one value per project language (below).
3. **The CRUD + tenant:** the CRUD has a `localizationField` jsonb (L3 above) and the tenant
   has >1 locale.

**How the screen behaves (what an acceptance test drives).** The form has **no language switch**. A localized field
shows ONE language — the viewer's (session) language when the project has it, else the default — and falls back to the
default language's text while the viewer's is empty; a small half-transparent badge in the field names that language
and how many languages are filled (the control's `showLanguageBadge: false` hides it, [02](02-form-controls-reference.md)).
The field cannot be typed into: a click (or Enter/Space on it) opens a **languages panel** next to
it with the same field once per project language, the default first, and **Save** / **Cancel** (Esc cancels;
Ctrl/Cmd+Enter, or Enter in a one-line input, saves). Save applies the values to the form — the record is saved by the
form's own submit, as always. For a **text** field (a `java.lang.String` value — not a dropdown, autocomplete or tree
pick), a value entered in one language machine-translates into the languages still empty (marked "machine translation"
until edited); a text a language already had, or one the user typed or cleared, is never overwritten; the panel also
has "Translate the empty ones". A test that fills a localized field therefore: clicks the field, fills the row of each
language it cares about (or one, and waits for the others to fill), clicks Save, then submits the form. Hooks: the
panel is the `role="dialog"` element that opens next to the field; each language's row carries
`data-language="<locale>"` (`hy_AM`); a row being machine-translated is read-only until its text lands, so a fill that
waits for an editable input never races the translation.

**Write behaviour (unchanged data):** the default language writes both `localize[field][defaultLocale]` **and** the
base column; another language writes only its slot. Nothing is translated on read — a language with no value reads as
empty in the panel and as the default language's text on the form.

> **Observed failure.** A form was already `multiLanguage:true`, but its "Name" field lacked `localized:true`,
> so it stayed an ordinary one-language field over the base column `<entity>.name`. Fix = add
> `"localized":true` to that one field's settings. A localized CRUD also wants its **dropdowns** on
> `toSelectOptionsLocalized` ([02](02-form-controls-reference.md) §4a) so the picker shows the viewer-locale label.

---

## (vi) L4 — runtime locale resolution & rendering

**The session locale is the render locale.** Everything below reads the session locale.

- **Session locale resolution** — order `?lng=` param → `?lang=` param → the language picked for THIS project in this
  browser → the one this person picked for it in another browser → the project's default language. **Language selector**
  in the header, and in the corner of the sign-in, registration and new-password pages (list = the project locales). A
  language is picked per project, like the theme: picking one in a project leaves every other project as it was.
- **Render consumers** (CRUD table, CRUD tree, process table, List form control) read
  `row["localize"][field][locale]`, nested fallback, then the raw field. (Enum projection takes priority over value
  localization in table columns — [04](04-crud-table-plugin.md).)
- **Forms** show a localized field in the viewer's language and edit every language in the field's languages panel
  (above). A control stores localized values only when the **form** is `multiLanguage` **and** the **control** is
  `localized`.
  Shown language = session locale (exactly, or by language) → project default locale → first project locale.
  Write-back sets `localize[field][locale]`; GLOBAL/CONTEXT-scope fields use `attrs.__localize__[field][locale]` instead;
  missing locales are auto-translated on change.
- **Groovy rules** get the locale of the calling session, set before each rule runs.
  Exposed to scripts as **`service.global.locale.getKey()`** (→ `en_US`/`ru_RU`; [16](16-groovy-service-api.md)).

  > ⛔ **`context.data.localeKey` is ALWAYS `null` — do not use it.** `context.data.<name>` reads **only** the
  > context's attribute map. The locale key is a separate property of the context, never mirrored into that
  > map, so the lookup misses every time.
  > **Symptom:** a rule returns `locale: null`, the UI silently keeps whatever default it already had, and the
  > project looks "mostly translated". It is copy-paste-prone: one author writes it, every later rule is pasted
  > from that one, and the project papers over the result by sniffing the browser language in JS.
  > `validate` does not catch this. **Fix:** `def loc = service.global.locale.getKey()`.

  Localized dropdown
  options: `service.global.conversion.toSelectOptionsLocalized(list, key, display[, localeKey,
  localizationFieldName='localize'])` (reads `item[localize][display][localeKey]` with fallback —
  [16](16-groovy-service-api.md)).
- **PDF** — the PDF engine does **no** value localization/translation. Any localized text in a PDF comes from the page/model that produced it. **Do not
  expect a PDF template to localize data values** — resolve the localized value in the Groovy that fills the
  template's `params`. (⚠️ UNVERIFIED that any specific PDF-producing page passes already-localized model text.)
- **Mail** — localized by **separate template per locale** (its own `alias`), **not** a per-locale field:
  a mail template has no `multiLanguage`/localized field —
  [15](15-pdf-and-mail.md) §3.3. The mail's locale is set from params → project default locale; CMS
  localized-map mail text is routed to the localization microservice (cache-first, else translated on demand).

### A language read from right to left (`fa_IR`)

The page turns by itself: it is laid out from right to left, and every stylesheet is served as its mirror image — the
platform's, the project's global CSS files ([29](29-global-resources.md)), the CSS pane of a studio component and of a
chart. **Write CSS once, as for a left-to-right page, with plain `left` / `right`.** No second set of rules, no
`direction: rtl` of your own. Pages in the other languages stay exactly as they are.

What the mirror cannot see, and what to write from the start when the project has such a language:

| You wrote | Its reader gets | Write |
|---|---|---|
| `style="margin-left:8px"`, or a `<style>` inside the html | the space on the wrong side — only stylesheets are mirrored | a class in the CSS pane; in an attribute `margin-inline-start`, `inset-inline-end`, `text-align:start` |
| an arrow as a character: `→`, `‹`, `»` | it still points right | an icon that has an opposite (`fa-arrow-right`, `fa-angle-left`) — those two change places |
| a phone, an IBAN, a code, a formula in the middle of a sentence | its pieces in the opposite order: `+374 10 …` ends with the plus | `<bdi>…</bdi>` around it, or `dir="ltr"` on its element |
| `el.style.left = x + 'px'`, `scrollLeft`, "next" on the right arrow key | `left` stays a distance from the left edge while the mirrored rule set `right`; `scrollLeft` is 0 at the RIGHT end and negative before it | branch on `document.documentElement.dir === 'rtl'`; clear the other side (`right: 'auto'`) |
| an element hidden at `left: -9999px` | the page scrolls sideways for 9 999 px | `inset-inline-start: -9999px` |
| a library that draws by coordinates (a chart, a map, a diagram, an editor) | its script and the mirrored page disagree | the library's own switch (`rtl: true`, `direction: 'rtl'`), or `dir="ltr"` on its container |

- A rule that must not turn says so: `/* rtl:ignore */`, alone in a comment right before the rule, or inside one
  declaration after its value. A rule whose selector names a direction (`[dir="rtl"] .x`) is left as written.
- Numbers keep ordinary digits and dates the Gregorian calendar.
- A PDF template is laid out by hand: one for this language ([15](15-pdf-and-mail.md)), its texts aligned to the right.
- Accept it live, at one wide and one phone width: the page is the mirror image of the same page in another language, and
  it does not scroll sideways.

---

## (vii) L5 — the auto-translate mechanism (one engine, six entry points)

All auto-translation goes through the **external MT service**, reached the same way: through the localization
microservice (the L1 engine). The six places it fires:

1. **The per-locale text editor** — on **blur of the default-locale row**, fills every still-empty target-locale
   slot. This is the L2-map editor (no button).
2. **Name-map seeding** — builds a full name map, default slot
   verbatim + the rest machine-translated. Used seeding CRUD/tree **Create Default Actions**
   and generated field labels.
3. **Form controls** — fill the other locales when a form field value changes (L3).
4. **Bulk column Localize** — localizes a whole column's data across all rows (L3).
5. **The translation cache** + the key-based default-message path — mail + UI chrome
   (L1/L4).
6. **Texts written in code** (L5′) — a studio component's `ctx.t('…')` literals and `data-i18n` marks, a rule's
   `service.global.locale.message('…')` literals: translated when a reader of another language first needs them,
   then kept for every project that writes the same words. This is the one L5 path that DOES cover a hand-authored
   export — because the text lives in code, not in a map you would have to fill.

> **Critical builder consequence (the reason for the coverage rule).** Auto-translate runs **only inside the live
> UI**. When you **hand-author the export you get NO translation** — you must write every `tenant.json.locales`
> key yourself in every L2/L3 map. A blank locale imported stays blank (it is only auto-filled if a human later
> edits it in the browser). This is why [13 §5](13-master-playbook-empty-to-dynamic-project.md) and
> [19](19-build-decision-procedure.md) demand full locale coverage.

---

## (viii) Toolkit + checklist

The `mrjun.py` toolkit reflects "no translation on import" — it never calls a translate service:

- **`quicklink`** copies the **same** text into every tenant locale (`tools/mrjunkit/quicklink_cmds.py`
  `{loc: name for loc in locales}` — verbatim copy, not translation). This *does* satisfy the coverage rule
  (every locale present), but every locale shows the default-language text until edited.
- **`workflow`** user-task actions copy the default text into **every** tenant locale
  (`tools/mrjunkit/workflow_cmds.py`, `{loc: name for loc in project.locales()}` for both
  `localizedNames` and `localizedButtonNames` — like `quicklink`).
- **`content`** page title/description write **only the default slot**
  (`tools/mrjunkit/content_cmds.py`, `loc = p.default_locale()`) — intentionally, page meta is EN-only baseline.
- `default_locale()` = `locales[0]` (`tools/mrjunkit/core.py`).

So `workflow add` and `quicklink` already cover all locales; after **`page add`** (and any hand-authored map) the
non-default locales may be **absent**. Two tools close *part* of the gap: **`mrjun.py locale fill`** (`locale_cmds.py`) copies
each flat per-locale map's default value into every missing tenant locale (content-node settings/model + crud-mirror
re-sync + structured rep-object maps; NOT `localize` jsonb, and NOT workflow actions embedded in `bpmnContent` —
those are seeded at `workflow add` time), and **`validate`** warns on any flat locale map (or workflow action map)
that misses a tenant locale (`validate_cmds.py:_FLAT_LOCALE_MAP_KEYS` + `_check_workflow_locales`).

⛔ **Neither tool touches LOCALIZED_STRING *property slots*** — `properties.pageTitle`/`pageDescription` on every
`page add`ed page, and `properties.text` on every `nct.label.plugin` (i.e. every form-field label,
[03 §4](03-generate-fields-from-crud.md)). They are filled by NOBODY and checked by NOBODY: `locale fill` reports
0 and `validate` stays green. Author every locale of those maps **by hand**. A missing locale is not a fallback:
a page title simply does not render in that language, and a label falls back to whichever language does have a
value — the "one language under all locales" bug at the top of this section.

**Localization pre-import checklist** (folds into the [13 §5](13-master-playbook-empty-to-dynamic-project.md)
and [19 Phase 14](19-build-decision-procedure.md) gates):

- [ ] Every L2 map (`localizedNames`, `localizedButtonNames`, `localizedStringValue`, `localizedLabels`,
      `defaultValueLocalized`, `localizedHeaderLabel`, `infoText`, `mandatoryValidationMessages`/
      `validationMessages`, `helpSettings.localizedMap.message`, `localizedMap`) covers **every**
      `tenant.json.locales` key. ⛔ `localizedStringValue` (page titles, labels) is neither filled by
      `locale fill` nor checked by `validate` — verify it by hand.
- [ ] No CRUD action relies on a top-level `name` — each has `localizedNames` (else it renders blank).
- [ ] Each `localized:true` control lives on a `multiLanguage:true` form.
- [ ] Dynamic CRUD `localizationField` matches the sibling style (whichever of `localized` / `localize` the
      project's other CRUDs use) and the jsonb column exists in `project-db.dump`.
- [ ] Any hand-seeded `localize`/`localized` jsonb data covers every locale (nothing gets translated on import).
- [ ] With `fa_IR` among the locales: no `left`/`right` in a `style="…"` attribute or a `<style>` inside html, no arrow
      typed as a character, phones and codes inside sentences isolated (§vi "A language read from right to left").
- [ ] ⛔ **Charts:** on a 2+-locale project, no user-facing wording is typed into a `chart.js.plugin`'s JS/HTML
      (there is no per-locale slot — it would show one language to everyone). Headings live on an
      `nct.label.plugin`, labels arrive from the replacement query, or the visual is an HTML Studio component
      whose texts are `ctx.t('…')` / `data-i18n` (§iv "Chart text has NO per-locale slot").

_Related: locale set + `tenant.json` → [00](00-export-format-and-import.md); the L2 shapes live in
[01](01-content-model-and-pages.md)/[02](02-form-controls-reference.md)/[03](03-generate-fields-from-crud.md)/
[04](04-crud-table-plugin.md)/[05](05-crud-tree-and-process-table.md)/[06](06-form-groups-and-mapping.md)/
[07](07-workflows-and-tasks.md); L3 in [10](10-database-management.md)/[11](11-business-logic-dynamic-crud.md)/
[18](18-existing-schema-to-dynamic-wiring.md); Groovy locale in [16](16-groovy-service-api.md); PDF/mail in
[15](15-pdf-and-mail.md); the chart dead zone in [22](22-charts-params-and-filters.md) and the HTML-studio
`ctx.t` / `data-i18n` escape hatch in [24 §9](24-html-component-studio.md)._
