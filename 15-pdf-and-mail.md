# 15 — PDF templates, Mail templates, and the Groovy flow "generate PDF → send by email"

> 📐 **Field evidence — PDF and mail in production:** [07-localization.md](references/07-localization.md) · [05-process-and-scheduling.md](references/05-process-and-scheduling.md). Measured across four delivered projects, domain removed; it says which of this doc's options production chose, and where it contradicted them.

## What it is / when to use

The platform can **generate PDFs from templates** and **send emails from HTML templates**, both directly from Groovy rules (`rep-objects.rules[]`, see [08-groovy-rules-and-context.md](08-groovy-rules-and-context.md)). This is a separate, heavy subsystem to reach for when a project needs:

- an email to a user/role/role-group triggered by an event (registration, invitation, "intake created");
- a receipt/invoice/certificate as PDF built from CRUD data;
- "generate a PDF from a template → attach it to an email → send it to a recipient" in a single call.

> ⛔ **A «PDF» / «Print» button a person presses is [Part 6](#part-6-a-persons-pdf--print-button--the-template-rendered-in-the-browser-the-print-dialog-at-once):**
> the same template rendered in the browser and printed at once. Never `window.print()` of the screen, never
> `service.report.pdf.download` — a rule gets no PDF bytes back, and `download` reaches the person seconds later as
> a file to find. Part 4 is for what has no person waiting: e-mail attachments, pushes, scheduled documents.

The subsystem consists of **three layers**:

| Layer | Plugin / object | Where stored | Reconstructible from export? |
|---|---|---|---|
| **PDF templates** (authoring) | `report.pdf.templates.plugin` (editor page, pdfme) | DB of the PDF service, table `pdf_templates` | **YES** — `rep-objects.pdfTemplates[]` (like mail templates); add via `pdftemplate add` |
| **PDF report (demo scaffold)** | `pdf.report.plugin` + `pdf.report.page.plugin` | content-tree in `branches.json` | Yes (these are page nodes) |
| **Mail templates** | `messaging.mail.templates.plugin` (editor page, GrapesJS) + object `rep-objects.mailTemplates[]` | Messaging-service DB `mail_templates`, **and exported** to `rep-objects.mailTemplates[]` | **YES** — mail templates are reconstructible |
| **Groovy API** | `service.report.pdf.*`, `service.notification.mail.*`, `service.notification.push.*` | built into the rule runtime | — (this is runtime, not data) |

> 📮 **Which ACCOUNT a message leaves through is a separate question, answered live.** Everything in this
> doc is about composing the message, and none of it changes when a project connects its own mail: the same
> templates, the same `service.notification.mail.<alias>` calls. What changes is the sender — a project with
> the **Email integration** switched on sends from its own address over its own SMTP or its provider's HTTP
> API, and the platform's daily e-mail quota stops applying to it. That integration, its accounts and their
> credentials are **not in the export** and are configured once after import. Reading mail, the Mailbox
> plugin and `service.mailbox.*` are all in [31](31-email-integration-and-mailbox.md).

> ✅ **Key fact for building an export.** **PDF templates ARE part of `.mrjun`** — carried in `rep-objects.json` under a `pdfTemplates[]` list, **exactly like mail templates** in `mailTemplates[]`. The platform exports them from the PDF service DB (`pdf_templates`) and, on import, saves each one back into the PDF service under the target realm/client. So a PDF template **is** reconstructible from the export — add one with `mrjun.py pdftemplate add --alias <a> --name <s> --template @file.json` (it appends to `rep-objects.pdfTemplates[]`, created in the PDF service on the next import). The template body itself is authored as a real **pdfme** JSON (`basePdf` + `schemas` with labels/values/tables); a bare scaffold renders blank. *(Older exports predating this feature have no `pdfTemplates` key — that's fine, it deserializes as an empty list.)* You can still create one manually via the browser authoring page or a REST POST, but that path is not portable.

---


# Part 0. Branding — templates must be POLISHED, not skeletal (READ FIRST)

Mail and PDF are the customer-facing face of the project. **A bare `<div>` email or a two-field PDF is a defect**
(`system_prompt.txt` Operating Principle 3). Two rules for every template you author:

**1. Match the quality of the STANDARD / SEED templates.** Do not hand-write a plain email or a blank pdfme
scaffold. START from a real one and re-skin it:
- **Mail:** copy the `htmlContent` of a stock template (e.g. `companyInvitation` — real structure below) and
  rewrite the text + `{{placeholders}}`, keeping its **table-based layout**: a centred 600px white card on a
  `#f4f6f9` page, a coloured **header band** with the logo, a body with a clear hierarchy, a call-to-action
  **button** (`<a>` styled as a button), and a muted **footer**. Inline all CSS (email clients strip `<style>`).
- **PDF:** copy the closest of the 15 pdfme SEEDS (§1.4) and re-skin — a header band with the logo `image` field,
  typographic hierarchy, rule lines, and a `table` field for any line items. Never ship the blank `scaffold`.

**2. BRAND it with the CUSTOMER's logo.** Get the logo in **Phase 0** (elicited — [19](19-build-decision-procedure.md)
/ `system_prompt.txt` Operating Principle 1): identify the customer from the PRD, find their logo on their website,
or ASK the user (a neutral placeholder mark is an acceptable fallback). Then embed it:

- **Simplest & self-contained — a `data:` URI** (no asset path to break on import; re-homes for free):
  - Mail: `<img src="data:image/png;base64,<...>" alt="<Customer>" height="40" style="display:block">` in the header band.
  - PDF: a pdfme `image` field whose `content` is the same `data:image/png;base64,<...>` string (field type `image`, §1.3).
- **Do NOT hand-author a `t/…` file-storage path for the logo — it is the one route that silently 404s.** A file
  you ship in `tenant-files/<relpath>` is re-homed on import to `t/<tenantId>/<relpath>`, where `<tenantId>` is a
  **number the platform assigns at import time** ([23](23-distribution-and-known-gaps.md) §1); the other shape,
  `t/<realm>-<client>/mail-templates/<file>`, exists only for images the **platform itself** uploaded — or for a
  file the archive carries in `template-files/mail-templates/<file>` (or `template-files/pdf-templates/`): the
  import copies those into the recipient's own folder and rewrites the `t/<realm>-<client>/mail-templates/<file>` path
  of each image it carried to it — a path to an image the archive does not carry stays as authored
  ([00](00-export-format-and-import.md) §13). Otherwise the `src` you typed points at a path
  nothing ever wrote, and at send time it is expanded verbatim
  (`src="t/…"` → `<storage-url>/t/…`), so the recipient gets a broken image and
  nothing offline can catch it. The `data:` URI above is self-healing instead: **saving** a mail template — which
  the import does for every `mailTemplates[]` entry — uploads the inline bytes to
  `t/<realm>-<client>/mail-templates/<uuid>.png` and rewrites the `src` to that path for you. Convert an SVG logo
  to PNG first (email/pdfme want a raster) and keep it small — email clients cap total message size.
  (`mrjun.py asset add <relpath> <localfile>` is for assets referenced **relative** to the tenant root, i.e.
  HTML-Studio libraries — [24](24-html-component-studio.md) — not for mail or PDF logos.)

If you cannot obtain any logo, **ASK** — do not ship un-branded and do not silently drop the header. Localize the
template per **recipient locale** by shipping one template alias per locale (mail templates have no per-locale
field — §3.2; [20](20-localization.md)); the `mail-defect-sender`-style verbatim bodies stay verbatim.

**Copyable branded mail skeleton** (re-skin the colours to the customer; drop in the logo + your body):

```html
<!DOCTYPE html><html><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0"></head>
<body style="margin:0;padding:0;background:#f4f6f9;font-family:'Helvetica Neue',Helvetica,Arial,sans-serif;">
 <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f4f6f9;"><tr>
  <td align="center" style="padding:40px 20px;">
   <table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;background:#fff;border-radius:8px;overflow:hidden;">
    <tr><td bgcolor="#0b2e59" style="background:#0b2e59;padding:28px 40px;text-align:center;">
      <img src="data:image/png;base64,REPLACE_WITH_LOGO" alt="{{customer}}" height="40" style="display:block;margin:0 auto 8px;">
      <h1 style="margin:0;color:#fff;font-size:22px;font-weight:700;">{{title}}</h1></td></tr>
    <tr><td style="padding:32px 40px;color:#333;font-size:15px;line-height:1.6;">
      <p style="margin:0 0 16px;">{{body}}</p>
      <p style="text-align:center;margin:28px 0;"><a href="{{link}}" style="background:#0b2e59;color:#fff;text-decoration:none;padding:12px 28px;border-radius:6px;font-weight:600;display:inline-block;">{{cta}}</a></p></td></tr>
    <tr><td style="padding:20px 40px;background:#f4f6f9;color:#8a94a6;font-size:12px;text-align:center;">{{footer}}</td></tr>
   </table></td></tr></table></body></html>
```

---

# Part 1. PDF templates (`report.pdf.templates.plugin`)

## 1.1 Authoring plugin

The `report.pdf.templates.plugin` page is an admin page with a list of PDF templates and an editor built on **pdfme**, the very same version as the renderer, served by the platform itself (it works on a site with no internet) with the same fonts as the PDF, so the preview shows the same letters in the same fonts (a character that no font has shows a placeholder there, and a placeholder box in the PDF). In the `empty` scaffold it is already present: a top-level `siteMapPage` **"Pdf Templates"** (`identifier: f443980f-a7d9-4ddd-86de-13870ac3c89d`), inside which sits a single plugin node:

```json
{
  "id": "29891beb-6e8d-45f0-8f8e-5dd098078bcc",
  "identifier": "4b0f178d-31c5-4ade-9606-2a024f29bb49",
  "name": "Pdf Templates",
  "pluginName": "report.pdf.templates.plugin",
  "order": 0,
  "children": [],
  "properties": { "className": {…}, "styleName": {…}, "tagProperties": {…} }
}
```
*(source: `empty/branches.json`, `jq '.. | select(.pluginName=="report.pdf.templates.plugin")'`)*

The plugin node has **neither** `settings` nor a `model` with its own configuration — all the work is done by the platform's PDF service. The slots are just the base ones (`className`/`styleName`/`tagProperties`). In other words, **the node itself "configures" nothing**: it merely renders the CRUD list of templates.

## 1.2 PDF template object

| Field | Type | Meaning | Required | Validation (in the editor) |
|---|---|---|---|---|
| `name` | `String` | Display name. **Unique** per (realm, client). | yes | required + name-uniqueness check; unique-index `idx_pdf_template_name` |
| `alias` | `String` | Technical alias — **Groovy calls the template by it** (`service.report.pdf.get.<alias>`). Unique. | yes | required + pattern `^[a-z][a-zA-Z0-9]*$` + alias-uniqueness check; unique-index `idx_pdf_template_alias` |
| `description` | `String` | Description (`TEXT`). | no | — |
| `active` | `Boolean` | Whether the template is active (defaults to `true`, also on "Create new template"). | no | checkbox |
| `templateJson` | `String` | **The entire pdfme template** as a JSON string (`{ basePdf, schemas }`). Stored in `TEXT`. | yes (otherwise there is nothing to render) | text area |
| `fields` | array of objects | Placeholder fields (name+type) extracted from `templateJson`. Populated by the PDF service, in the `jsonb` column `fields`. | generated | — |
| `previewImage` | `String` | Preview (data-URI / path). | no | — |

Base fields: `id`, `identifier`, `realmName`, `clientName`, `creationTime`, `modificationTime`, `active`.

## 1.3 Structure of `templateJson` (pdfme)

`templateJson` is a standard **pdfme Template**: an object `{ "basePdf": <object|base64>, "schemas": [ [field, field, …] ] }`, where `schemas` is an array of **pages**, each page an array of fields. **Multi-page**: `schemas` may hold more than one page; the editor supports add/duplicate/remove page. All 15 seeds are single-page (`[[ … ]]`). A real example from the seed template `pdftemplates/09-business-card.json`:

```json
{
  "basePdf": { … },
  "schemas": [
    [
      { "name": "leftBar", "type": "rectangle", "position": {"x":0,"y":0}, "width":4, "height":55,
        "rotate":0, "opacity":1, "color":"#2980ba", "borderColor":"#2980ba", "borderWidth":0 },
      { "name": "logo",    "type": "image", … },
      { "name": "company", "type": "multiVariableText", … },
      { "name": "name",    "type": "multiVariableText", … },
      { "name": "title",   "type": "multiVariableText", … },
      { "name": "divider", "type": "line",  … },
      { "name": "contact", "type": "multiVariableText", … },
      { "name": "qr",      "type": "qrcode", … }
    ]
  ]
}
```

Each field with a `name` becomes a **placeholder** that is filled at render time via `params` (see the Groovy flow below).

**The authoritative field-type set is the renderer's plugin map** — a type absent from that map does not render. It registers: `text`, `multiVariableText`, `image`, **`svg`**, `line`, `rectangle`, **`ellipse`**, `table`, the temporal/choice types `date`, `time`, `dateTime`, `checkbox`, `radioGroup`, `select`, and the 12 barcodes `qrcode`, `japanpost`, `ean13`, `ean8`, `code39`, `code128`, `nw7`, `itf14`, `upca`, `upce`, `gs1datamatrix`, `pdf417`. The editor exposes `svg`/`ellipse` in its palette.

- ⚠️ **`list` does NOT render.** The autocomplete hints and the input resolver acknowledge a `list` type (it is JSON-serialized like `multiVariableText`), but **no `list` plugin is registered in the renderer**. A `list` field makes the renderer refuse the whole template (see the next bullet). Prefer `table`.
- ⚠️ **A template the renderer refuses fails the WHOLE PDF — not just the field.** pdfme checks the template before it draws anything. `basePdf` must be a blank page (numbers `width` and `height`, and `padding` of exactly four numbers) or a PDF; `schemas` a list of pages, each a list of fields; every field an object with a text `name`, a `type` from the set above (exactly: `Text`, ` text`, `barcode` and `xyz` are all refused), a `position` with numbers `x` and `y`, numbers `width` and `height`, and, when present, `readOnly` true/false and `rotate` a number. `mrjun.py validate` reports each of these as an ERROR (`_pdf_template_problems`). What passes: an empty `name`, a negative size, duplicate names, keys the renderer does not know, and a `direction` that is not `auto`/`ltr`/`rtl` (it is read as `auto`, without a word).
- ⚠️ **Shapes take no `params`.** `line`, `rectangle`, `ellipse` are valid **schema** types but the field extractor **skips them**, so they never appear in `fields` and take no render-time value — they are pure decoration baked into `templateJson`.

Each entry of `fields` carries: `name`, `type`, `description`, `options` (for select/radio), `columns` (for table), `variables` + `variableDefaults` (for multiVariableText), `readOnly`, `content` (default value), `sampleRows` (for table).

> ⚠️ **`fields` is server-derived — never hand-author it.** On every save the PDF service re-extracts `fields` from `templateJson` and re-extracts again on read, so a `fields` array you write is overwritten. Author only `basePdf` + `schemas`. (`previewImage` is a passthrough column — client-supplied, currently unpopulated by the server; not server-derived.)

### Fonts, scripts and languages — `fontName`, `direction`, `lang`

**You do not have to pick a font to print a language.** The renderer carries one font set and draws each
character with the first font that has it, so a field set in the default font prints Armenian, Georgian,
Cyrillic, Greek, Latin with diacritics, Hebrew, Arabic, Devanagari/Bengali/Tamil and the other Indic scripts,
Thai/Lao/Khmer/Myanmar, Ethiopic, Chinese/Japanese/Korean and the currency and common symbols
(`₽ € £ ¥ ₸ ₾ ֏ № ✓`) — in one line, mixed freely. A base letter and its combining marks stay together, and
the scripts that need shaping (vowel signs that move, stacked letters, conjuncts: Devanagari, Bengali, Tamil, Thai,
Khmer, Myanmar, ...) come out as written.
A character that **no** bundled font has is drawn as a placeholder box (the font's own; never a crash) and is written to the
render log with the template alias, the field name and the code point (`MISSING_GLYPH`). That is every emoji, the rarest Han characters
(the four CJK faces together cover about 30,000 Han code points: the whole basic block and nearly all of Extension A, but only part of Extensions B and beyond), and every script the list above does not name: Thaana (Dhivehi), Tibetan and Dzongkha, Mongolian, Syriac, Cherokee, Canadian syllabics, Tifinagh, N'Ko, Yi, Javanese, Balinese, Sundanese, Ol Chiki, Meetei Mayek, Vai and the historic scripts (Coptic, runes, cuneiform ...). Do not promise a customer a language
whose script is not in that list.

`fontName` therefore only chooses the **look** of the text. The names that exist:

| Family | `fontName` values |
|---|---|
| Roboto (the default) | `Roboto`, `Roboto Bold`, `Roboto Italic`, `Roboto Bold Italic` |
| Noto Sans | `Noto Sans`, `Noto Sans Bold`, `Noto Sans Italic`, `Noto Sans Bold Italic` |
| Noto Serif | `Noto Serif`, `Noto Serif Bold`, `Noto Serif Italic`, `Noto Serif Bold Italic` |

```json
"fontName": ""              // ✅ the default (Roboto) — what all 15 seeds in pdftemplates/ use
"fontName": "Roboto Bold"   // ✅ a real bold face
"fontName": "Noto Serif"    // ✅ the serif look; Armenian/Georgian get their own serif cuts
"fontName": "Arial"         // ⚠️ not a font the renderer has — see below
```

- **Bold and italic are real faces** (the names above), so emphasis does not have to come from size or colour any
  more. Inline markdown (`textFormat: "inline-markdown"`, `**bold**`, `*italic*`) picks the bold/italic face of
  the field's own family. It works in a **read-only** `text` field whose markdown is its designed-in `content`, and in a
  `multiVariableText` template (`**{var}**`); a value passed in `params` to an ordinary text field prints its `**` as
  they are, so give such values a bold `fontName` instead. Only Roboto, Noto Sans and Noto Serif have a real italic: text in another script
  (Armenian, Georgian, Hebrew, Arabic, Indic, ...) in an italic name is drawn slanted. Chinese/Japanese/Korean (and
  a few symbol fonts) have no bold: bold is drawn by thickening the regular face.
- **A name the renderer does not have no longer kills the render.** It used to fail the whole document with a
  422 and no PDF at all; now the field is drawn in the default font and the render log says `UNKNOWN_FONT` with
  the alias, the field and the name. It still is a template that does not look as designed, so
  `mrjun.py validate` WARNs on it (`_check_pdf_template_fonts`) — field-level and in a `table`'s `headStyles`,
  `bodyStyles` and `columnStyles` alike. A template exported from pdfme's own online playground names
  `NotoSerifJP-Regular`/`NotoSerifJP-Bold` in every text field; clear them or start from a seed.
  (A deployment can switch on a strict mode that makes an unknown name fail the render again; do not rely on
  either behaviour — use the names in the table.)
- **Right-to-left text.** Hebrew and Arabic are laid out with the Unicode bidirectional algorithm: a Hebrew
  sentence containing numbers or Latin words reads correctly, brackets mirror, Arabic letters join. A field
  takes a schema property `"direction"`: `"auto"` (the default — the direction of the first strong letter of
  the field), `"ltr"` or `"rtl"`. Alignment `left`/`right` stays physical (`right` is the right edge of the field's box).
  The Designer's property panel has a **Direction** selector beside *Font Name*; in the schema JSON it is `"direction": "auto" | "ltr" | "rtl"`.
  A `multiVariableText` goes by its text with the variables filled in, not by the names of the variables. A `table`
  has one direction for all its cells; left on `auto`, each cell decides by its first strong letter (all the wrapped
  lines of one cell share it), so a table whose Hebrew or Arabic cells may start with a Latin word should say
  `"direction": "rtl"`. Inline-markdown text is always laid out left to right.
- **The language of the document.** `service.report.pdf.get.<alias>(fileName, params, "hy")` — the optional
  third argument is a BCP-47 tag. It is written into the PDF (`/Lang`, which screen readers use), it is the
  default language of `date`/`time`/`dateTime` fields that name no `locale`, and it orders the shared Han
  characters (`"ja"`, `"ko"`, `"zh-Hant"` pick the matching regional font). Without it a document is `en`. The platform's
  own locale keys (`"hy_AM"`, `"ru_RU"`) are accepted as tags; something that is no language tag at all is ignored.
- **Dates in any language.** A `date` field with `"locale": "hy"` or `"ka"` (or any language the platform's
  ICU knows) prints month and day names in that language; `"format"` may use the long styles (`PP`, `PPP`, `PPPP`),
  which are the language's own. A `locale` the platform does not know prints the date in
  English and logs `UNSUPPORTED_LOCALE`; a value that is no date prints as written and logs `INVALID_DATE`; none
  of it fails the PDF. (A `locale` may be written `hy-AM` or the platform's way, `hy_AM`. A field that has a `locale`
  keeps it whatever the language of the document is; that language is the default only for a field with none. A param
  that is null or an empty string is not passed on, so the field prints its designed-in `content` — a date field with
  no content and no value prints nothing; a value of only spaces prints today's date.) Dates are always Gregorian, whatever calendar the
  language uses at home. With no `"format"`, a `dateTime` prints 12-hour (`03:30 PM`) in `en` and `es` and 24-hour (`15:30`) in
  `en-GB` and `es-ES`: set `"format"` where the hours must be the same whichever way the language is written.
- **File names keep their letters.** `fileName` may be Armenian, Cyrillic, Chinese …; only characters a file
  system or a mail attachment cannot hold (`/ \ : * ? " < > |`, control characters, and the characters that turn
  text round) are replaced with `_`; a tab or a line break is a space, a run of ordinary spaces becomes one, spaces and dots at
  either end are dropped, and the name is cut so that with its `.pdf` it is at most 150 bytes of UTF-8 (about 73
  Armenian or Cyrillic letters, 48 Chinese characters); `.pdf` is added when it is not there. The browser's save dialog shows the name
  as written.
- **Known limits** (the renderer's engine, not something to fix in a template): the runs of an inline-markdown text
  are laid out left to right, one by one, also in Hebrew or Arabic (the words inside a run are right, the order of the
  runs is not right to left, and `direction` has no effect there); Chinese and Japanese line breaking uses an
  incomplete list of the characters that may not start or end a line; the Designer's preview is the browser drawing the
  same fonts, so it can differ from the PDF: in the finest details of complex scripts; in the height of a table row and
  the size `dynamicFontSize` picks for Malayalam, Tamil, Sinhala, Bengali, Telugu, Khmer and Lao (the PDF row can be a
  one to three lines taller: trust the PDF); in justified text (the preview widens the gaps between words, the PDF spreads
  the space over the letters); it shows a synthetic italic upright, shows Han characters in Simplified order whatever `lang` the PDF gets, and a date in Armenian, Georgian
  or Sinhala may show English month names there (the PDF has them right). Undo/Redo (Ctrl/Cmd+Z) in the Designer is not reported to the
  form until the next edit, so Save right after an undo stores the template as it was before it: make one more edit (a nudge will do) or
  reopen it. One word of many thousands of letters with no space in an inline-markdown text is slow to render (seconds); a plain `text` field is not.
- Every PDF is made by "Dokie" (author, creator, producer).

## 1.4 Standard (seed) templates

The editor has a "load standard template" button. The list comes from the PDF service. The templates themselves are 15 JSON files in `pdftemplates/` (`01-invoice-classic` … `15-name-tag`). These are ready-made pdfme `templateJson`s you can use as a starting point.

**To build a document PDF, COPY the closest seed file, don't author from a blank canvas.** ✅ **All 15 seeds ship with this library** in `doc/builder/pdftemplates/` — the same files the platform serves, so you can copy one, rename its fields and `pdftemplate add` it without any access to the platform codebase. (They are also reachable in a running instance from the editor's "Standard Templates" dropdown.) If you need a table of line items, start from a seed whose `has_table` shape you can see below — `01-invoice-classic`, `02-quotation`, `03-receipt-thermal`, `07-packing-slip`, `10-delivery-note` and `11-meeting-agenda` all carry a real `table` field.

| Seed file | Best fit for |
|---|---|
| `01-invoice-classic.json` | invoice, bill |
| `02-quotation.json` | quote, estimate, offer |
| `03-receipt-thermal.json` | receipt (POS/thermal) |
| `04-certificate.json` | certificate, diploma, award |
| `05-business-letter.json` | letter, formal notice |
| `06-report-cover.json` | report cover page |
| `07-packing-slip.json` | packing slip |
| `08-shipping-label.json` | shipping/address label |
| `09-business-card.json` | business card |
| `10-delivery-note.json` | delivery note, waybill |
| `11-meeting-agenda.json` | agenda, minutes |
| `12-employee-id.json` | employee ID / badge |
| `13-event-ticket.json` | ticket, pass |
| `14-product-label.json` | product/price label |
| `15-name-tag.json` | name tag |

Recipe: copy the closest file, **rename its field `name`s** (and, for `multiVariableText` fields, the inner `variables` — see 1.3) to your own placeholders, save it as `file.json`, then ship it into the project with `mrjun.py pdftemplate add --alias <a> --name <s> --template @file.json` (it lands in `rep-objects.pdfTemplates[]` and is created in the PDF service on import — see 1.5). `mrjun.py pdftemplate scaffold` is the **from-empty** alternative (a blank pdfme JSON you then flesh out) when no seed is close.

> ⛔ **`pdftemplate scaffold` output is a BARE SKELETON — it renders near-EMPTY, do NOT ship it as-is.** It emits
> only your named fields **stacked in a column with NO `content`, NO static labels, and NO design** (borders,
> title, table). A dynamic field with no param and no `content` prints blank, so a "template" made only of
> value-fields looks empty in the viewer — a real complaint. **A usable PDF template needs three things the raw
> scaffold lacks:** (1) **static-label text fields** — `{type:"text", content:"Customer", name:"lblCustomer"}`
> whose `name` is NOT a param key, so the label always shows (the render params only override the fields whose
> `name` matches a key); (2) **layout** — positioned `rectangle`/`ellipse` frames + a header/title, real
> `position`/`width`/`height`/`fontSize` per field (copy the numbers from the closest seed); (3) a **`table`
> field** for any list (`{type:"table", head:[…], headWidthPercentages:[…], content:"[[…]]"}` — the Groovy
> passes the rows as that param). **Either copy the closest seed and adapt it (preferred), or hand-author the
> full field list** (labels + values + shapes + table). Verify by rendering once — a template that's all
> value-fields is the tell.

### 1.4.1 Default templates — real structure

There is no single "default template" file — there are **three** distinct defaults, and to run the "copy a seed and rename" recipe you must see the real field shapes.

**(1) The editor's blank template** — what "Create new template" opens (the pdfme Designer is seeded with this when `templateJson` is empty):

```json
{ "basePdf": { "width": 210, "height": 297, "padding": [10, 10, 10, 10] }, "schemas": [[]] }
```

**(2) The `mrjun.py pdftemplate scaffold` default** (`tools/mrjunkit/pdf_cmds.py`: `_A4_BASE`, `sampledata` emitted via `_sampledata_for`) — same A4 blank base, one `title` text field, plus a top-level `sampledata` row **that the seeds do NOT have** (harmless — `generate` takes `inputs` separately and ignores `sampledata`, see gotcha 12):

```json
{
  "basePdf": { "width": 210, "height": 297, "padding": [10, 10, 10, 10] },
  "schemas": [[ { "name": "title", "type": "text", "position": {"x":10,"y":20}, "width":90, "height":8,
                 "rotate":0, "alignment":"left", "verticalAlignment":"top", "fontSize":12, "lineHeight":1,
                 "characterSpacing":0, "fontColor":"#000000", "backgroundColor":"", "opacity":1,
                 "content":"title" } ]],
  "sampledata": [ { "title": "title" } ]
}
```

**(3) The 15 seed templates** (`pdftemplates/01-invoice-classic.json` … `15-name-tag.json`) — the real "default templates", served by the platform (sorted by filename) and offered in the editor's "Standard Templates" dropdown (which strips the `NN-` ordering prefix for display). Their genuine structure, verbatim:

**`basePdf` is always the blank-object form (millimetres), never base64** — e.g. `09-business-card.json`:

```json
"basePdf": { "width": 85, "height": 55, "padding": [4, 4, 4, 4] }
```

**A full `text` field** (`03-receipt-thermal.json`):

```json
{ "name": "storeName", "type": "text", "content": "DOKIE STORE",
  "position": { "x": 5, "y": 8 }, "width": 70, "height": 8, "rotate": 0,
  "alignment": "center", "verticalAlignment": "middle", "fontSize": 14, "lineHeight": 1,
  "characterSpacing": 0, "fontColor": "#000000", "backgroundColor": "", "opacity": 1, "fontName": "" }
```

**A full `multiVariableText` field — the triad `text` / `content` / `variables`** (`14-product-label.json`). Note `text` uses **single-brace** `{var}` placeholders (the extractor's regex is `\{(\w+)}` — NOT `{{…}}`); `content` is a **JSON string of the default values**; `variables` is the array of names:

```json
{ "name": "footer", "type": "multiVariableText",
  "position": { "x": 2, "y": 35 }, "width": 56, "height": 4, "rotate": 0,
  "alignment": "center", "verticalAlignment": "middle", "fontSize": 6, "lineHeight": 1,
  "characterSpacing": 0, "fontColor": "#888888", "backgroundColor": "", "opacity": 1, "fontName": "",
  "text": "Batch: {batch}  Exp: {expiry}",
  "content": "{\"batch\":\"B-2026-0517\",\"expiry\":\"2027-05-17\"}",
  "variables": ["batch", "expiry"] }
```

→ at render, the `params` key is the **field name** `footer` and its value is a **Map of the inner variables** — `footer: [batch: "B-2026-0517", expiry: "2027-05-17"]` (serialized to the JSON string pdfme reads; see §4.1 and §4.9).

**A full `table` field — `content` is a JSON-stringified 2-D array** (`03-receipt-thermal.json`, abbreviated to the load-bearing keys):

```json
{ "name": "items", "type": "table", "position": {"x":5,"y":53}, "width":70, "height":60,
  "showHead": true, "head": ["Item", "Qty", "Price"], "headWidthPercentages": [55, 15, 30],
  "tableStyles": { "borderWidth": 0, "borderColor": "#000000" },
  "headStyles": { "fontSize": 8, "alignment": "left", "borderWidth": {"top":0,"right":0,"bottom":0.2,"left":0}, "padding": {"top":2,"right":2,"bottom":2,"left":2} },
  "bodyStyles": { "fontSize": 8, "alignment": "left" },
  "columnStyles": { "alignment": { "0": "left", "1": "center", "2": "right" } },
  "content": "[[\"Coffee\",\"2\",\"6.00\"],[\"Sandwich\",\"1\",\"8.50\"],[\"Cookie\",\"3\",\"4.50\"]]" }
```

→ `head` becomes the field's `columns`; at render, `params` accepts `items: [["Coffee","2","6.00"], …]` (positional) **or** `items: [[Item:"Coffee", Qty:"2", Price:"6.00"], …]` (keyed by column) — see §4.9.

**A full barcode field** (`03-receipt-thermal.json`; also `code128` in `12-employee-id.json`) — `content` is the encoded string, `barColor` the ink:

```json
{ "name": "qr", "type": "qrcode", "content": "https://dokie.example/r/R-2026-0001",
  "position": {"x":27,"y":160}, "width":26, "height":26, "rotate":0, "opacity":1,
  "backgroundColor": "", "barColor": "#000000" }
```

→ a barcode `params` value is a plain **String** (`qr: "https://…"`).

**Which seed has what** (verified by reading the files): every seed's `basePdf` is the `{width,height,padding}` object (none base64); `image` appears in `01`,`02`,`05`,`06`,`07`,`09`,`10`,`12`; the canonical `table` is `03-receipt-thermal`; barcodes — `12-employee-id` has `qrcode`+`code128`, `14-product-label` has `ean13`, `15-name-tag` has `qrcode`; `multiVariableText` appears in nearly all.

## 1.5 How to create a PDF template "from scratch"

> ✅ **PDF templates ARE carried in the `.mrjun`** — `rep-objects.json` has a `pdfTemplates[]` list
> that the platform exports (from the PDF service) and imports (saves back into the PDF service),
> **exactly like mail templates**. **So the PORTABLE way to
> ship one is `mrjun.py pdftemplate add --alias <a> --name <s> --template @file.json`** → it appends the template
> to `rep-objects.pdfTemplates[]`, and the next project import creates it in the PDF service (verify on
> `…/pdf-templates`). The three manual paths below are only for a **one-off load into a RUNNING PDF service without
> re-importing** — DON'T reach for a direct DB insert as a routine step (it's the no-browser-token fallback: the
> `save` REST requires an authenticated caller).

Beyond the **portable `rep-objects.pdfTemplates[]` path above** (the recommended way to ship a template inside a
`.mrjun`), a template can also be created/loaded **directly into a running PDF service** (one-off, not routine
authoring). The options are:

1. **Via the browser (the standard path).** Open the "Pdf Templates" page → "Create new template" → lay out the fields in the pdfme editor → set `name`, `alias` (`^[a-z][a-zA-Z0-9]*$`), save. The record lands in `pdf_templates` in the PDF service DB.

2. **Via REST** (the PDF service) — `POST /api/pdf-templates/tenant/{realm}/{client}/save` with a template-object body. **Save is create-or-update** — there is no separate create endpoint; it upserts by id, enforcing the name/alias unique indexes. Related paths: render at `POST …/tenant/{realm}/{client}/render`, the seed list at `GET …/tenant/{realm}/{client}/standard/names` and one seed's JSON at `…/standard/{name}`. Body shape (`templateJson`):
   ```json
   {
     "name": "Intake Receipt",
     "alias": "intakeReceipt",
     "description": "Receipt for a completed intake",
     "active": true,
     "templateJson": "{\"basePdf\":{...},\"schemas\":[[{\"name\":\"customerName\",\"type\":\"text\",...},{\"name\":\"total\",\"type\":\"text\",...}]]}"
   }
   ```
   You can take `basePdf`+`schemas` from any seed file `pdftemplates/*.json`, renaming the fields to your own placeholders.
3. **Direct DB insert** (turnkey / bulk / no browser token). PDF templates live in the PDF service DB — table
   **`nct_pdf.pdf_templates`** (DB `dokie`, `currentSchema=nct_pdf`). Not-null
   columns: `id`, `identifier` (both any UUID string), `realm_name`, `client_name`, `name`, `alias`, `active`,
   `creation_time`, `modification_time`; the pdfme JSON goes in **`template_json`** (TEXT); `fields`
   (jsonb)/`description`/`preview_image` may be null. The unique keys are `(realm_name, client_name, name)` and
   `(realm_name, client_name, alias)` — `DELETE … WHERE realm_name=… AND client_name=… AND alias=…` first for
   idempotency. Example (one template):
   ```sql
   INSERT INTO nct_pdf.pdf_templates
     (id, identifier, realm_name, client_name, name, alias, active, template_json, creation_time, modification_time)
   VALUES (gen_random_uuid()::text, gen_random_uuid()::text, '<realm>', '<client>',
     '<Entity> Certificate', '<entity>Certificate', true, '<the pdfme JSON, single-quotes doubled>', now(), now());
   ```
   Run via `psql -h <host> -U <user> -d <platform-db> -f inserts.sql` (substitute your own host / database /
   credentials — if the platform runs in a container, exec into it first). Then refresh the "Pdf
   Templates" page to confirm the rows appear. (`realm_name`/`client_name` are the TARGET project's — the
   realm/client the `.mrjun` was imported into, **not** whatever pair the source export happened to carry.)

> 🔧 **Tooling.** **Mail templates** — `mrjun.py mailtemplate add --name <s> --subject <s> --html @f|str [--alias <s>] [--placeholder <p>]...` / `mailtemplate list` / `mailtemplate rm` (placeholders `{{...}}` are auto-scanned from html+subject; Cyrillic/Armenian are preserved). **PDF templates are ALSO exportable** (`rep-objects.pdfTemplates[]`) — `mrjun.py pdftemplate add --alias <a> --name <s> --template @file.json [--desc <s>]` appends a **real pdfme template** (authored/copied from a seed) so it is created in the PDF service on import; `pdftemplate scaffold <alias> --out <file.json> [--field name:type]...` writes a **blank** pdfme JSON to flesh out first; `pdftemplate note` prints guidance. In Step-2, adding a PDF template is a normal build step (`pdftemplate add`), and the Groovy rule references its `alias`. Full index — [tools/README.md](tools/README.md).

---

# Part 2. PDF report `pdf.report.plugin` / `pdf.report.page.plugin` (demo scaffold)

This is a **separate, legacy scaffold** (it does not overlap with the pdfme templates from Part 1). ⚠️ **It is
no longer shipped**: the current `initialtemplates/empty.mrjun` has no `reports` page and no `pdf.report.*` node.
Older exports carry it as a demo on the page **`Home → reports → Pdf`**: a container node `html.plugin("Layout")`
contains a `pdf.report.plugin` with `identifier="pdf"`, and inside it a `pdf.report.page.plugin` with
`identifier="page-1"`. This is the "PDF report page" construct of the old mrjun report engine. It is documented
here so you can RECOGNISE it in an inherited project — never author a new one.

Shape of the `pdf.report.plugin` node (a real node from an older `empty/branches.json`):

```json
{
  "id": "b24613c8-22ed-481f-bd46-03f9cfe537fb",
  "identifier": "pdf",
  "uniqueIdentifier": "1ce2f2b4-bda7-45b0-9f06-51fe51f5f5e0",
  "name": "pdf",
  "pluginName": "pdf.report.plugin",
  "isBehaviour": false, "active": true, "order": 0,
  "properties": {
    "className":  { "propertyType":"STRING",  "stringValue":"" },
    "isParsis":   { "propertyType":"BOOLEAN", "booleanValue":false },
    "layout":     { "propertyType":"STRING",  "stringValue":"portrait",
                    "arguments":{ "choices":"[\"portrait\",\"landscape\"]" } },
    "pagesCount": { "propertyType":"INTEGER", "intValue":1 },
    "reuseItems": { "propertyType":"BOOLEAN", "booleanValue":false },
    "size":       { "propertyType":"STRING",  "stringValue":"A4",
                    "arguments":{ "choices":"[\"A1\",\"A2\",\"A3\",\"A4\",\"A5\"]" } },
    "styleName":  { "propertyType":"STRING",  "stringValue":"" },
    "tagProperties": { "propertyType":"STRING", "stringValue":"" }
  },
  "children": [ { "identifier":"page-1", "pluginName":"pdf.report.page.plugin", … } ]
}
```

Meaningful property slots of this node (all are direct typed properties, **not** a JSON string in `settings`):

| Slot | Type | Values | Meaning |
|---|---|---|---|
| `layout` | STRING (dropdown) | `portrait` \| `landscape` | Page orientation. |
| `size` | STRING (dropdown) | `A1`..`A5` | Sheet size. |
| `pagesCount` | INTEGER | `1` | Number of report pages. |
| `reuseItems` | BOOLEAN | `false` | Reuse of elements. |
| `isParsis` | BOOLEAN | `false` | Participation in the parsis mechanism (see [01-content-model-and-pages.md](01-content-model-and-pages.md)). |

`pdf.report.page.plugin` (`page-1`) has **the same set of slots**. Inside `page-1` you place ordinary content nodes (text/tables), which the old engine lays out onto the PDF.

> ⚠️ **UNVERIFIED (engine behaviour).** The node shape above is **verified against real exports** and is identical in every one of them; the engine behavior cannot be reconstructed from the data.

**Recommendation for building a project:** to generate PDFs in a new (dynamic) project **use pdfme templates (Part 1) + the Groovy API (Part 4)**, not this legacy scaffold. Keep `pdf.report.plugin` as is on the `reports/Pdf` demo page (or delete it together with the page if you don't need the demo). Do not create new `pdf.report.plugin` nodes by hand — the engine is undocumented.

---

# Part 3. Mail templates (`messaging.mail.templates.plugin` + `rep-objects.mailTemplates[]`)

## 3.1 Authoring plugin

The `messaging.mail.templates.plugin` page is an admin CRUD for mail templates with a **visual HTML editor, GrapesJS** (preset `grapesjs-preset-newsletter`). In the `empty` scaffold it is a top-level `siteMapPage` **"Mail Templates"**. The plugin node, like the PDF one, has only base slots (`className`/`styleName`/`tagProperties`) — the whole configuration lives not in the node but in the `mailTemplates[]` objects.

## 3.2 The `rep-objects.mailTemplates[]` object — full shape

**Like PDF templates, mail templates are exported** into `rep-objects.json` in the `mailTemplates[]` array (key `mailTemplates`). The `empty` baseline ships **5 templates**: `Company Invitation`, `Event Reminder`, `Password Recovery`, `sendIntakeInit`, `User Registration` (`jq '.mailTemplates | length'` → `5`). **Four** of those (`companyInvitation`, `eventReminder`, `passwordRecover`, `userRegistration`) are the auto-seeded **system** templates that exist in every project — deleting one from the export is pointless (the import re-creates it, §3.6), and your own templates must not reuse their names or aliases (§3.5). Only `sendIntakeInit` is a baseline extra.

The full object (the baseline's `sendIntakeInit`, the most compact one):

```json
{
  "id": null,
  "identifier": "28b15560-5da6-4c17-8059-0d8f9b663ee3",
  "realmName": "<realm>",
  "clientName": "<client>",
  "name": "sendIntakeInit",
  "alias": "sendIntakeInit",
  "subject": "Intake Init",
  "description": "Intake Init",
  "active": true,
  "placeholders": ["firstName", "lastName"],
  "htmlContent": "<body style=\"box-sizing: border-box; margin: 0;\">…Hi {{firstName}} {{lastName}},…</body>",
  "cssContent": "* { box-sizing: border-box; } body {margin: 0;}#itl3k{width:79px;height:78px;}",
  "gjsData": "{\"dataSources\":[],\"assets\":[{\"type\":\"image\",\"src\":\"t/<realm>-<client>/mail-templates/4c8d52c8-….png\",…}],\"styles\":[…],\"pages\":[…]}",
  "message": null,
  "errors": null,
  "creationTime": "…",
  "modificationTime": "…"
}
```

Fields:

| Field | Type | Meaning | Required | Validation (in the editor) |
|---|---|---|---|---|
| `name` | `String` | Display name. Unique per (realm, client). | yes | required + uniqueness |
| `alias` | `String` | **Technical alias — Groovy sends the email by it** (`service.notification.mail.<alias>`). Unique. | yes | required + pattern `^[a-z][a-zA-Z0-9]*$` + uniqueness |
| `subject` | `String` | Default email subject. May contain `{{placeholder}}` (e.g. `"You've been invited to {{companyName}}"`). | no | text field |
| `description` | `String` | Description. | no | text area |
| `active` | `Boolean` | Whether it is active (defaults to `true`; also on "Create new template"). | no | checkbox |
| `htmlContent` | `String` | **The final HTML of the email body** with `{{name}}` placeholders. This is exactly what is rendered + the placeholders are substituted. | yes | text area |
| `cssContent` | `String` | CSS extracted by GrapesJS. | no | text area |
| `gjsData` | `String` | The internal GrapesJS project JSON (to re-open in the editor): `{dataSources, assets, styles, pages, …}`. When sending it is **not used** — `htmlContent` is sent. | no | text area |
| `placeholders` | `List<String>` | List of placeholder names the template expects (for Groovy hints and as an insertion example). | no, but needed for UX | filled automatically from `{{…}}` |

Base fields: `id` (`null` in the export — linked by `identifier`), `identifier`, `realmName`, `clientName`, `creationTime`, `modificationTime`; plus the transport fields `message`, `errors` (always `null` in the export).

Placeholders of the baseline's templates (the four auto-seeded system ones + the extra `sendIntakeInit`) — list
your own with `jq -r '.mailTemplates[] | "\(.alias): \(.placeholders)"' rep-objects.json`:

```
companyInvitation: ["firstName","companyName","invitationLink"]
eventReminder:     ["guestName","eventName","eventTime","location","eventLink"]
passwordRecover:   ["firstName","resetLink"]
sendIntakeInit:    ["firstName","lastName"]
userRegistration:  ["firstName","activationLink"]
```

## 3.3 How placeholders get into the email

In `htmlContent` (and `subject`) placeholders are written as `{{name}}`. Example from the real `sendIntakeInit.htmlContent`:

```html
<h2 id="idk8a" …>Hi {{firstName}} {{lastName}},</h2>
<p id="i9b3n" …>You did intake init</p>
```

When sending, Groovy passes a `Map<String,String> placeholders` whose values are substituted into `{{firstName}}`, `{{lastName}}`. Localization here is done at the level of separate templates (its own alias per locale); a `localizedStringValue`/multilanguage field is **absent** from the mail template itself (unlike form controls).

## 3.4 How to create a mail template "from scratch" (in the export)

A mail template **is reconstructible** — it is added as an element of `rep-objects.mailTemplates[]`. Recipe:

1. Take any stock object as a skeleton (e.g. `sendIntakeInit` from the baseline's `rep-objects.json`).
2. Set `id: null`, a fresh `identifier` (uuid4), the project's `realmName`/`clientName`.
3. `name` (unique), `alias` (`^[a-z][a-zA-Z0-9]*$`, unique) — Groovy will call it by alias.
4. `subject` (may contain `{{…}}`), `description`, `active: true`.
5. `htmlContent` — the body HTML with `{{placeholder}}`. The easiest way is to take the `htmlContent` of a stock template and rewrite the text/placeholders. Image assets (logo) in the baseline's `sendIntakeInit` live at `t/<realm>-<client>/mail-templates/<uuid>.png` — that path is written **by the platform** when it processes an inline `data:` image on save, so do not copy or invent a `t/…` `src`: ship your own logo as a `data:` URI (Part 0) or drop the `<img>`.
6. `cssContent` — minimal (`* { box-sizing: border-box; } body {margin: 0;}`) or copy it from the skeleton.
7. `gjsData` — you can leave it `"{}"`, `null`/omit it, or copy it from the skeleton; it does not affect sending (only `htmlContent` matters). The `mailtemplate add` command leaves it `null`. Without valid `gjsData`, the visual editor will simply open the email as "raw" HTML.
8. `placeholders` — list all `{{…}}` occurring in `htmlContent`/`subject` so the Groovy hints know about them.

A minimal valid object:

```json
{
  "id": null,
  "identifier": "11111111-2222-3333-4444-555555555555",
  "realmName": "<realm>",
  "clientName": "<client>",
  "name": "Invoice Issued",
  "alias": "invoiceIssued",
  "subject": "Invoice {{invoiceNo}} is ready",
  "description": "Notify a counterparty that an invoice has been issued",
  "active": true,
  "placeholders": ["firstName", "invoiceNo", "dueDate"],
  "htmlContent": "<body><h2>Hi {{firstName}},</h2><p>Invoice <b>{{invoiceNo}}</b> is attached; payment is due on {{dueDate}}.</p></body>",
  "cssContent": "* { box-sizing: border-box; } body { margin: 0; }",
  "gjsData": "{}"
}
```

> 🔧 **Tooling.** Faster than by hand is a command (see the 🔧 Tooling callout at the end of Part 1 and [tools/README.md](tools/README.md)): `mrjun.py mailtemplate add --name <s> --subject <s> --html @f|str [--alias <s>] [--css @f|str] [--placeholder <p>]... [--desc <s>]` adds an exportable mail template to `rep-objects.mailTemplates[]` — `alias` is validated by `^[a-z][a-zA-Z0-9]*$` (or derived from `--name`), placeholders `{{…}}` are auto-scanned from html/subject (if not set explicitly), and `gjsData` is left `null` (it does not affect sending — `htmlContent` is what matters). Then `mrjun.py validate` and `pack`. Editing the JSON above by hand is a **fallback** (the same pattern as for other rep-objects: `id:null`, references by `identifier`), not the only path.

## 3.5 Modifying a filled project (adding a template to a working `.mrjun`)

Adding a template to an already-populated project is **append-only** and does not disturb the content tree:

- **Mail template.** `mrjun.py mailtemplate add …` appends one object to `rep-objects.mailTemplates[]` with `id:null` and a fresh `identifier` (`mail_cmds.py` via `core.new_rep_object`, which sets `id:None`, `core.py`); **nothing in `branches.json` changes**. First run `mrjun.py mailtemplate list` and **dedupe by `alias`** (and `name`) — both are unique per (realm, client), the platform save rejects a duplicate, and the tool itself raises `mailTemplate alias/name already exists` before writing (`mail_cmds.py`).
- **PDF printout.** A new PDF template **rides in `.mrjun`** via `pdftemplate add` (Part 1) and is created in the PDF service on import. Note the alias is unique per realm/client in the PDF service DB (`pdf_templates`); the import upserts by deleting the realm/client's existing PDF templates first, so a re-import replaces rather than collides. If a template with that alias already exists and you are NOT re-importing, the Groovy `service.report.pdf.get.<alias>` call already resolves — no new template needed.

## 3.6 Seed & auto-seeded mail templates

Mail templates have the same "start from a ready-made one" affordance as the PDF seeds — from **two** sources:

**(a) "Load standard template" seeds** — the mail-template editor has a **"load standard template"** picker listing five ready-made HTML bodies the platform ships: **`invoice`**, **`newsletter`**, **`welcome`**, **`password-reset`**, **`task-assignment`**. These are *editor starting points* — loading one only fills the editor HTML; nothing is saved until you save a template. They are **not** auto-created and do **not** appear in an export by themselves.

**(b) System templates — auto-seeded per (realm, client)** — four "stock" templates are created automatically the first time a realm/client is provisioned: the platform checks the four system definitions and creates any that are missing. The four definitions are `userRegistration`, `passwordRecover`, `companyInvitation`, `eventReminder` (`eventReminder` is the template `calendar.plugin` sends reminders through by default — [14](14-plugin-catalog-all.md)). Because they are auto-seeded, **every export contains them** as `rep-objects.mailTemplates[]` entries (shown in §3.2 as `Company Invitation` / `Event Reminder` / `Password Recovery` / `User Registration`). The seeding also runs **after every import**, so deleting one of the four from `rep-objects.mailTemplates[]` does not remove it from the target project — it comes back with the platform's own HTML.

This is why `jq '.mailTemplates|length'` on any export returns **at least 4**: every project carries the 4 auto-seeded system templates, and anything above that number is the project's own custom template (in the `empty` baseline that extra is `sendIntakeInit`). Placeholders are re-scanned from the HTML on seed with the same `\{\{(\w+)}}` pattern.

---

# Part 4. Groovy flow: generate a PDF → send by email / push

This is the runtime part. In any **EXECUTION_RULE** (see [08-groovy-rules-and-context.md](08-groovy-rules-and-context.md)) the `service` object is available with the branches `service.report.pdf.*`, `service.notification.mail.*`, `service.notification.push.*`. The full surface is authoritatively listed in the rule-editor hints (this is what also generates the autocomplete, [09-groovy-hints-and-live-context.md](09-groovy-hints-and-live-context.md)).

## 4.1 `service.report.pdf.get.<pdfAlias>(fileName, params[, lang])` → PDF reference

Builds a **reference to a PDF** (does not render immediately). `<pdfAlias>` is the `alias` of a PDF template (Part 1).

```groovy
def ref = service.report.pdf.get.intakeReceipt(
    "intake-42.pdf",
    [ customerName: "John Doe", total: "1250.00" ]   // keys = field names from templateJson
)
// -> PDF reference { alias:"intakeReceipt", fileName:"intake-42.pdf", params:[...] }

def armenian = service.report.pdf.get.intakeReceipt("intake-42.pdf", [ customerName: "Հայկ" ], "hy")   // + the language of the document
```

- Signature (hint): `PdfReferenceDto <alias>(String fileName, Map<String, Object> params)` and, with the language of the document, `PdfReferenceDto <alias>(String fileName, Map<String, Object> params, String lang)` — `lang` is a BCP-47 tag (`"hy"`, `"ka"`, `"ru"`, `"zh-Hant"`), see "Fonts, scripts and languages" in Part 1. Older platform builds offer only the two-argument hint.
- `params` — a map `field-name-from-templateJson → value`. For barcodes the value is a string; for `table`/`list` — nested lists, etc. (value examples are in the hints).
- Returns a PDF reference object (`alias`, `fileName`, `params`, `lang`). This is a "deferred" reference — rendering happens later, at `email`/`push`/`download`.

> ⚠️ **`params` is ALWAYS keyed by the field `name` — including `multiVariableText`; its value is a NESTED map of the field's inner variables.** The render side iterates `params`, resolves each **key against the field `name`**, and dispatches by that field's `type`: for `multiVariableText` the value is a `Map` of the inner variables, serialized to the JSON string pdfme reads. The autocomplete generator agrees (it emits `fieldName: [innerVar: "…"]`). So for `01-invoice-classic.json` field `info` (multiVariableText, `variables:["invoiceNumber","invoiceDate","dueDate"]`) and field `billTo` (`variables:["customerName",…]`) you pass **`[ info: [invoiceNumber:"INV-42", invoiceDate:"…", dueDate:"…"], billTo: [customerName:"John Doe", …] ]`** — keyed by the field names `info`/`billTo`, each value a nested variable map. **NOT** the flattened `[invoiceNumber:…, customerName:…]`. Per-type rules for the other kinds: a `table` field (`items`, `head:["Item","Qty","Unit Price","Total"]`) takes a **2-D list of rows** — positional `items:[["Widget","2","10.00","20.00"], …]` or column-keyed `items:[[Item:"Widget", Qty:"2", …], …]`; an `image` field takes a `data:` URL, a bare file-storage path, or `abs(<storage-url>)` — an arbitrary http URL renders blank; a barcode field takes a plain **String**. **Any field you omit renders its template `content` default, not blank** — see the Gotchas.

## 4.2 `service.report.pdf.email.<mailAlias>(recipients, [subject,] placeholders, pdfs)`

**The main "PDF → email" flow.** `<mailAlias>` is the `alias` of a mail template (Part 3). It renders each PDF reference in the PDF service (not merged), attaches it as an `application/pdf` attachment (`fileName`, `content`), and sends the mail by alias.

Two signatures (from the hints):

```
void <mailAlias>(List<String> recipients, Map<String, String> placeholders, List<PdfReferenceDto> pdfs)
void <mailAlias>(List<String> recipients, String subject, Map<String, String> placeholders, List<PdfReferenceDto> pdfs)
```

## 4.3 Full worked example — "generate a PDF from a template and email it to a recipient/role"

EXECUTION_RULE (e.g. invoked from a CRUD action "Send Receipt" or from a process):

```groovy
// 1) Gather the row data (see reference: context.<ctx>.<alias>.data.get())
def intake = context.app_context.intakes.data.get()

// 2) Build a PDF reference from the template alias 'intakeReceipt' with placeholder params
def pdf = service.report.pdf.get.intakeReceipt(
    "intake-${intake.id}.pdf",
    [
        customerName: intake.customerName,
        total:        intake.total as String,
        date:         intake.createdAt as String
    ]
)

// 3a) Send by email using the mail-template alias 'invoiceIssued' to a specific address,
//     with the PDF as an attachment, using the default subject from the template:
service.report.pdf.email.invoiceIssued(
    [ intake.customerEmail ],                 // recipients
    [ firstName: intake.customerName, invoiceNo: intake.number, dueDate: intake.dueDate as String ], // placeholders
    [ pdf ]                                   // pdfs (attachments)
)

return true
```

Sending **to everyone in a role-group** with the same PDF — via the push branch (see 4.5) or via an ordinary email send (`service.notification.mail.*` does not support attachments — attachments are only on `service.report.pdf.email.*`).

With a custom subject:

```groovy
service.report.pdf.email.invoiceIssued(
    [ intake.customerEmail ],
    "Receipt for intake #${intake.id}",       // subject override
    [ firstName: intake.customerName ],
    [ pdf ]
)
```

## 4.4 `service.report.pdf.download(fileName, pdfs)` — download in the browser

> ⛔ **Not for a person's «PDF» / «Print» button** — that is [Part 6](#part-6-a-persons-pdf--print-button--the-template-rendered-in-the-browser-the-print-dialog-at-once).
> `download` gives no feedback for up to 20 s and ends in a save dialog, not a print; keep it for the rare case where a
> file must land in the person's downloads without them waiting at the button.

Asynchronously renders+merges the PDF and puts it into the per-user inbox of the file storage; a UI timer (every 20 s) picks it up and triggers a save dialog, under the file's real name (any language). Signature: `void download(String fileName, List<PdfReferenceDto> pdfs)` — nothing is returned. The language of the document is each reference's own (`get.<alias>(fileName, params, lang)`); `download` itself has no language argument. Requires a user context (`userId`) — works from a rule launched by a user.

```groovy
service.report.pdf.download("report.pdf", [ pdf1, pdf2 ])   // merges into one file and offers it for download
```

## 4.5 `service.report.pdf.push.<method>(…, pdfs)` — push notification with a PDF

Renders the PDF, puts it into storage, sends a push with a download link. Full list of methods, each one being like the same-named push but with an extra `List<PdfReferenceDto> pdfs` parameter at the end:

| Method | Return | Parameters (before `pdfs`) |
|---|---|---|
| `sendText` | void | `String userEmail, String message` |
| `sendAlert` / `sendWarning` / `sendError` | void | `String userEmail, String title, String message` |
| `sendReminder` | void | `String userEmail, String title, String description, LocalDateTime dueDate` |
| `sendTextToRoleGroup` | int | `String roleGroupName, String message` |
| `sendAlertToRoleGroup` / `sendWarningToRoleGroup` / `sendErrorToRoleGroup` | int | `String roleGroupName, String title, String message` |
| `sendReminderToRoleGroup` | int | `String roleGroupName, String title, String description, LocalDateTime dueDate` |
| `sendTextToRole` / `sendAlertToRole` / `sendWarningToRole` / `sendErrorToRole` / `sendReminderToRole` | int | as above, but `String roleName` |

```groovy
service.report.pdf.push.sendAlertToRoleGroup(
    "Reviewers", "New intake receipt", "Receipt is ready",
    [ pdf ]
)   // returns the number of recipients
```

## 4.6 `service.notification.mail.<alias>(recipients, [subject,] placeholders)` — email WITHOUT an attachment

Just sending a mail template without a PDF. Two signatures:

```groovy
// default subject from the template:
service.notification.mail.userRegistration(
    [ user.email ],
    [ firstName: user.firstName, activationLink: link ]
)
// custom subject:
service.notification.mail.userRegistration(
    [ user.email ], "Welcome!", [ firstName: user.firstName, activationLink: link ]
)
```

> **Inviting a person is not this.** The `userRegistration` template's `activationLink` points at the platform's
> *set-password* page and carries a token that only the platform can write to its own store — so a link a rule
> builds by hand does not work. To invite somebody, call `service.security.users.create(…)` (no
> `password:`) or `service.security.users.invite(email)` ([16](16-groovy-service-api.md) §2.3.1): the platform
> creates the account, writes the token and sends THIS template with the real link.

## 4.7 `service.notification.push.<method>(…)` — push WITHOUT a PDF

The same set of methods as in 4.5, but without `pdfs`. A rule body (`ruleType: EXECUTION_RULE`) that sends one personal and one group notification:

```groovy
service.notification.push.sendAlert(service.security.user().email, 'Intake registered',
                                    'Intake #1042 has been registered and is awaiting review')
service.notification.push.sendAlertToRoleGroup('Reviewers', 'New intake to review',
                                    'Intake #1042 is waiting in the review queue')
```

Note how rarely this surface is used in practice: most projects never call `service.notification`/`service.report` at all, so treat the hint list — not another project's rules — as the authority on what exists.

## 4.8 How the alias wiring works (important for building)

```
Groovy: service.report.pdf.get.<pdfAlias>(...)         ─── pdfAlias = the PDF template's alias  (rep-objects.pdfTemplates[], IN the export; stored in the PDF service DB after import)
Groovy: service.report.pdf.email.<mailAlias>(...)      ─┐
Groovy: service.notification.mail.<mailAlias>(...)      ├─ mailAlias = the mail template's alias (rep-objects.mailTemplates[], IN the export)
                                                        ─┘
```

- `<pdfAlias>` is resolved **dynamically** — the rule compiles even if the PDF template does not exist; the error surfaces at runtime during render. So ship both together: put the rule in the export AND add the matching PDF template with `pdftemplate add` (or, if it is not in the `.mrjun`, create it in the PDF service beforehand via browser/REST) so the alias resolves at render time.
- `<mailAlias>` — also resolved dynamically; a mail template with this alias goes into `rep-objects.mailTemplates[]`, so the wiring is fully reconstructible from the export.
- The hints pull the aliases from the PDF and messaging services — if there are no templates, the branch is simply empty in the autocomplete, but the call will still be invoked.

## 4.9 How `params` become render inputs (by field type)

This is the actual runtime contract of `service.report.pdf.get.<alias>(fileName, params[, lang])`. When a PDF is finally rendered (inside `email`/`push`/`download`), the PDF service walks the `params` map and transforms **each value according to that field's type**:

- The map is keyed by field **`name`**. Each key is looked up by field name among the server-derived `fields`; the value is then serialized per that field's type.
- **`null` / empty-string values are skipped** — the designed-in default fills in instead (see backfill below).

| Field type | `params` value shape | Serialization |
|---|---|---|
| `text`, barcodes, `date`/`time`/`dateTime`, `checkbox`, `select`, `radioGroup` | plain `String` | value as-is |
| `multiVariableText` | **`Map`** of the field's inner variables | serialized to a JSON string |
| `table` | `List<Map>` (keyed by column) **or** `List<List>` (positional) **or** a JSON string | JSON of a 2-D string array |
| `list` | `Map`/`List` | serialized to JSON — **but `list` has no renderer plugin, so it fails to render** (see §1.3) |
| `image` | `data:` URL, bare file-storage path, or `abs(<storage-url>/…)` | resolved to an inline image |

**`table`.** A `List<Map>` is projected onto the field's `columns` (from the template's `head`); key matching is exact first, then whitespace/case-tolerant (`"Unit Price"`, `"UnitPrice"`, `"unitprice"` all hit the same cell). A `List<List>` is taken positionally and padded to column count. An already-serialized JSON string passes through.

**`image`.** A `data:` URL passes through unchanged. A bare relative path (`t/realm-client/uploads/x.png`) or an `abs(<storage-base>/x)` / absolute-URL-inside-the-storage-base is fetched from file storage and inlined as a base64 data URL. **Anything else — e.g. an arbitrary `http(s)://` URL — returns blank**; the renderer never fans out arbitrary HTTP. The autocomplete hint suggests the `abs(...)` form. The bare-path forms only work for a file the **platform** stored (a runtime upload, or an editor upload under `t/<realm>-<client>/…`) — a file you shipped in `tenant-files/` lands under the numeric tenant id assigned at import, which you cannot know while authoring, so for anything you ship yourself pass a `data:` URL (same trap as the mail logo, Part 0).

**Designed-in `content` backfill.** After that, the renderer backfills every field's template `content` default for any key the rule **omitted**. So an omitted field renders the seed's sample value, **not** blank — this is the copy-a-seed footgun in gotcha 11.

**`fields` drive all of the above and are server-derived.** The per-type branch keys off the field's `type`; `fields` is auto-extracted from `templateJson` on every save and re-extracted on read. You never author `fields` by hand — but if extraction fails (invalid JSON, unknown shape), the type is `null` and serialization silently degrades to "value as-is".

---

# Part 5. Triggering the send (wiring the EXECUTION rule)

The Groovy flow above is just a rule body. Its script text is stored at `rep-objects.rules[].rule.ruleScriptStr` (the nested path in the file is `.rule.rule.ruleScriptStr`), the rule reads its row via `context.<ctx>.<alias>.data.get()` (see [08](08-groovy-rules-and-context.md)). To make it actually fire, wire that rule from one of **three** places:

1. **CRUD table/tree action-rule** — a per-action `EXECUTION_RULE` on a `crud.table.plugin` / `crud.tree.plugin` action (e.g. a "Send Receipt" button). The action carries the `ruleIdentifier`; on click the row is loaded and the rule runs with `context.<ctx>.<alias>.data.get()` bound to that row. See [04-crud-table-plugin.md](04-crud-table-plugin.md) / [05-crud-tree-and-process-table.md](05-crud-tree-and-process-table.md).
2. **Workflow user/service-task rule** — an `EXECUTION_RULE` attached to a BPMN user-task or service-task; runs when the process reaches that step, with the process/task context bound. See [07-workflows-and-tasks.md](07-workflows-and-tasks.md).
3. **Scheduler** — a cron schedule (`admin.schedulers.plugin`) that on cron checks a predicate and runs the rule. See [12-queries-sources-schedulers-and-rest.md#3-schedulers](12-queries-sources-schedulers-and-rest.md). **Headless**: the scheduler passes its `serviceUserId` as the executor `userId`; if `serviceUserId` is blank there is **no user context**, so `service.report.pdf.download` is silently skipped (gotcha 10). Use `get` + `email`/`push` from a scheduler (those need no userId); `download` only works from a user-launched rule (path 1/2) or a scheduler with a `serviceUserId` set.

# Part 6. A person's «PDF» / «Print» button — the template rendered in the browser, the print dialog at once

> ⛔ **This is THE way to build a «PDF», «Print», «Export PDF» or «Download as PDF» button that a person presses on a page.**
> Not `window.print()` of the screen, and not `service.report.pdf.download`. Reach for Part 4 only for what has no person
> waiting at a button: an e-mail attachment (`email`), a push with the file (`push`), a document made by a schedule.

**Why neither of the obvious answers works.**

| What was tried | What the person gets |
|---|---|
| `window.print()` of the page | the screen on paper: navigation, buttons, theme colours (a dark skin prints dark), tables cut at the page edge, no letterhead, no page numbers, nothing in the language of the document — a screenshot, not a document |
| `service.report.pdf.download(fileName, refs)` | nothing visible for 0–20 s (the file is rendered asynchronously into the per-user inbox and a UI timer offers a save dialog later), then a file to find and open before it can be printed; a hung PDF service holds that user's whole session, because one session's requests run one after another |
| a rule that returns the PDF bytes | impossible: `service.report.pdf.get` returns a **reference**, and `download` / `email` / `push` consume it — no `service.report.pdf.*` call hands a rule the rendered bytes |

**The answer.** The platform's own PDF templates are **pdfme** documents (§1.3), and pdfme runs in the browser. So
the page renders the **same template** the platform stores (`rep-objects.pdfTemplates[]`) with the same engine,
turns it into a Blob and prints it from a hidden frame — the print dialog opens a second or two after the press,
with a real document in it: letterhead, page numbers, the session's language, tables that break onto pages.
The template stays the one source: the platform renders it for the e-mail, the browser for the print, and both
print the same thing.

## 6.1 The shape

```
«PDF» pressed
  ├─ (A) the page already holds the data  → the page builds the values itself
  └─ (B) the data needs the server       → an EXECUTION rule builds them and RETURNS them: { pdf: { alias, pages, fileName } }
                     │
                     ▼
  template JSON by alias + the session's language   (a rule that serves the templates — §6.3 — cached for the page's life)
  pdfme generate(template, inputs, fonts)            (the engine and two fonts, loaded on the first press — §6.2)
  Blob → hidden <iframe> → contentWindow.print()     (no PDF viewer in this browser → the same Blob in a new tab — §6.5)
```

- **The values are the `params` map you would pass to `service.report.pdf.get.<alias>`** — keyed by field `name`,
  `multiVariableText` as a nested map, `table` as rows — and the browser maps them exactly as the platform does (§6.4).
  So one Groovy closure can build a document for BOTH consumers: `pages` for the browser, and
  `pages.collect { service.report.pdf.get."${alias}"(fileName, it, lang) }` for an e-mail. Write that closure once
  and let the print action and the e-mail action share it; two builders drift.
- **One value map per page** (`pages`), when the rule already cuts long content into pages by a row capacity —
  keep that: the browser then prints exactly the pages the platform would. Or **one map** with a dynamic table that
  pdfme breaks onto pages itself (§6.6) — then the letterhead and the page numbers go into `basePdf.staticSchema`.
- **The rule still checks who may print**, logs the export, and refuses what it must — it simply returns the values
  instead of calling `download`. A refusal comes back as a refusal; the browser shows it and prints nothing.
- **Per-language templates** (`<alias><Lang>`, labels baked in) are picked by the session's language; a template that
  takes its labels from the values needs no suffix.

## 6.2 The engine and the fonts — both served by the project, both pinned

- **pdfme 5, ONE exact version of every package.** The platform's templates are pdfme 5 documents (`schemas` is a list
  of pages, each a list of fields); pdfme 4 rejects them: `schemas.0 Expected object, received array`.
  ⛔ **Never load pdfme from a CDN `+esm` URL.** pdfme's packages name each other as `"latest"`, so
  `…/@pdfme/generator@5.4.6/+esm` imports `@pdfme/common`, `@pdfme/schemas` and `@pdfme/pdf-lib` **at their newest
  version** (observed: 6.2.8 under a 5.4.6 generator), and the version you pinned is not the one that runs. The mix
  lays out differently from the platform: fields placed in the page's top margin were pushed down onto the content,
  and a footer in the bottom margin moved to a page of its own — every document one page longer. And it changes
  again with the next pdfme release, with nothing in the project changed.
  **Bundle the set yourself and serve it from the project:** a `package.json` with exact versions (and `overrides`
  for the inner `@pdfme/*` packages), an entry that re-exports `generate` and the field plugins your templates use
  (`text`, `multiVariableText`, `image`, `line`, `rectangle`, `ellipse`, `table`, the barcodes if used), one
  `esbuild --bundle --format=esm --minify --platform=browser` into ONE file (~1.3 MB for 5.4.6: pdf-lib, fontkit,
  common), committed beside the generator, and served as a **static page** ([34](34-static-pages.md)) with
  `Content-Type: text/javascript`. The page imports it by a URL relative to itself
  (`import(new URL('<alias>.js', location.href).href)`) — same origin, no third party at print time.
  Render one template with the bundle in Node before shipping (`import()` works there too) and compare with the
  platform's own PDF of the same values: same page count, the letterhead where it was designed.
- **Fonts: measure like the platform, or the pages differ.** The platform's renderer draws a field in its face
  (`""` = Roboto, `Noto Sans`, `Noto Serif`, their Bold / Italic) and every character that face lacks with the first
  font of its set that has it (§1.3). pdfme in the browser draws a field with ONE font — the field's `fontName`, else
  the one marked `fallback` — with no per-character fallback. Two consequences:
  1. a character the loaded font lacks prints as an empty box;
  2. **a font with other widths wraps text elsewhere** — and when the rule cuts the rows into pages by a row
     capacity, a cell that wraps in the browser but not on the server grows the table, and a document the platform
     prints on one page spills onto two. (DejaVu Sans, the usual "covers every script" font, is ~12 % wider than
     Roboto.)
  So build, at build time, **one file per face the templates use, merged in the platform's order**: the template's
  face (Roboto Regular for `""`, Noto Sans Bold for `Noto Sans Bold`, …) + the Noto face of each script the documents
  print (`Noto Sans Armenian`, `Noto Sans Georgian`, `Noto Sans Hebrew`, …) + a symbol font for the signs neither
  has (DejaVu Sans: ✓ ✗ ↦ …). With fontTools: subset each source to the code points the earlier ones lack
  (`hinting = False`, keep the `kern` feature, drop `MATH`, `BASE`, `JSTF` — the merger cannot join them), scale it to
  the first font's units per em (`fontTools.ttLib.scaleUpem.scale_upem`), then `fontTools.merge.Merger().merge(…)`
  (~200 KB a face for Latin + Cyrillic + one script + symbols). Commit the merged files, serve them as static pages
  (`font/ttf`), and map the template's face names onto them (a bold name → the bold file, the rest → the regular).
  Roboto is Apache 2.0, Noto and DejaVu are free to redistribute — keep their licence note beside the files.
- **Load on the first press, not with the page.** Keep the promise on `window` so every component of the page shares
  one load, and drop it when it fails so the next press tries again.

## 6.3 Getting the template to the browser

The browser needs the template JSON. **Never retype it into the page** — generate it from the same source that
writes `rep-objects.pdfTemplates[]` (a template a person authored in the editor is in the export; take it from there).

- **A rule that serves templates (the default when more than one page prints).** One small EXECUTION rule holds
  every template as a string constant and returns the one asked for by alias: the page fetches it on the first press
  and keeps it. Its access is everyone who may print anything; a template holds labels and a logo, no data.
  ⚠️ A Groovy string literal is one JVM constant: **at most 65 535 bytes** (modified UTF-8 — a non-Latin letter
  takes 2–3), so one literal per template and language, never one blob of all of them. A logo repeated in every
  template is kept ONCE in the rule and put back by a placeholder (`template.replace('<logo-placeholder>', LOGO)`).
  Escape the JSON for a single-quoted Groovy string: `\` → `\\`, `'` → `\'`.
- **Embedded at build time** into the one component that prints it — acceptable for a single page; it costs every
  load of that page the template's size (5–15 KB plus the logo per language).

## 6.4 The values → pdfme inputs, the way the platform maps `params`

Mirror §4.9 exactly, or the same values print differently on the two sides:

| Field type | the value the page / rule gives | what pdfme gets |
|---|---|---|
| `text` (and the plain types) | a string | the string |
| `multiVariableText` | a map of the field's variables | `JSON.stringify(map)` — an empty variable as `' '` (§6.6 rule 5: one empty variable drops the whole field) |
| `table` | a list of rows — positional lists (padded to the head) or maps keyed by the head (exact key, then whitespace/case-insensitive) — or a JSON string | `JSON.stringify` of a 2-D string array |
| any | `null`, `''` or the key missing | the field's template `content` (the platform's backfill — so a field meant to print empty gets `' '`, never `''`) |
| `readOnly` fields | — | not inputs: their text is baked into the template |

Every plain value of the map also becomes an input of its own name, so a read-only text of `basePdf.staticSchema` can
read it as `{name}` (§6.6).

## 6.5 Printing at once

- `generate(...)` → `new Blob([bytes], {type: 'application/pdf'})` → an object URL → a hidden `<iframe>`
  (0 × 0, `visibility: hidden`) whose `title` is the file name → on `load`, ~250 ms later,
  `frame.contentWindow.focus(); frame.contentWindow.print()`. Remove the frame and revoke the URL a few minutes
  later, never at once — the dialog is still reading it.
- **A browser without a built-in PDF viewer never loads a PDF frame** — it downloads the file instead (headless
  Chromium, some locked-down or mobile browsers). If `load` has not fired within ~5 s, open the same object URL in a
  new tab; the person prints from there. Guard the two paths with one flag so a slow `load` and the timer never both fire.
- **The button says what is happening**: disabled, with «Preparing the PDF…» as its text until the dialog opens.
- **A render failure falls back to the page's own print** (`window.print()`) with a message saying so — the person
  still gets something on paper. A rule's refusal is NOT a render failure: show it, print nothing.
- Log the export on the server (the rule that built the values, or a one-line logging rule called before the print
  for a page-built document) — the print dialog itself tells the page nothing.

## 6.6 Laying out a template for pdfme 5 (the rules that move fields)

These bite only once content grows or shrinks, so they slip past a template that was looked at with sample data.
pdfme 5 lays out EVERY template on a blank `basePdf`, table or not. Its algorithm (5.4.6, `getDynamicTemplate`):

- **Rule A — what lies below a table's declared box moves by the difference.** A table's height becomes the height of
  its real rows; every field whose `position.y` is **at or below the table's declared bottom** (`y + height`) moves by
  `real − declared` — **down when it grows, up when it shrinks**. A field that overlaps the declared box is not moved
  (and a grown table is drawn over it).
- **Rule B — a field whose bottom passes the bottom padding goes to the next page.** Any field with
  `y + height > page height − padding bottom` is moved to a new page — a footer drawn in the bottom margin becomes a
  page of its own even when nothing grew.
- In a newer `@pdfme/common` (6.x) a field above the top padding is also pushed down into it — see rule 0.

So decide, per template, which of two layouts it is:

| | **Fixed layout** — the rule cuts the rows into pages by a capacity (one value map per page) | **Flow layout** — one value map; the table grows and pdfme breaks it onto pages |
|---|---|---|
| `basePdf.padding` | `[0, 0, 0, 0]` — nothing ever reaches the bottom padding (rule B), the page never overflows (the rule's capacity sees to it) | the margins of every page, e.g. `[30, 12, 18, 12]` — continuation pages start below the letterhead |
| the table's declared box | from its `y` **down below the footer** (e.g. to 290 on A4): the totals, the notes and the footer overlap it, so they stay where they are drawn whatever the number of rows (rule A) | the height of ONE row; everything after the table lies below that box and follows the table down |
| letterhead, footer, page number | ordinary fields at their place (`page: "1 / 3"` comes from the values) | `basePdf.staticSchema` — drawn unmoved on every page; read-only text there reads `{currentPage}`, `{totalPages}` and any `{name}` of the page's values |
| use it for | invoices, receipts, a card with a long history the server pages | a card or a report built by the page, whose rows the page does not count |

0. **Run the version the platform runs, and keep it.** The layout changed between pdfme majors (rule B's sibling above
   the top padding); §6.2's pinned bundle is what keeps the browser agreeing with the platform. Render each template
   with the bundle and the platform's real values — a full page, a page with ONE row, the first row of a second page.
1. **Fixed blocks and a growing table go on DIFFERENT template pages.** `schemas` may hold more than one page layout,
   and every value map renders all of them in turn (each laid out on its own). A dashboard-like document —
   tiles and lists of a fixed size, plus a table of every row — puts the fixed part on `schemas[0]` and the table (with
   what follows it) on `schemas[1]`, where it grows and breaks onto as many pages as it needs. On ONE page the grown
   table pushes the blocks below it down until rule B sends a block's text to the next page without its label.
   (The browser's mapping must read the fields of EVERY template page, not only `schemas[0]`.)
2. **pdfme 5 does not repeat the table head on a continuation page** (a split part has `showHead` turned off). When a
   repeated head matters, use the fixed layout — every page its own table.
3. **A server-side page capacity counts rows, so wrap long text into rows first**: cut a long cell into lines of a fixed
   number of characters (break at spaces, hard-cut a word longer than the line), one table row per line, the other
   cells empty on the continuation rows. Use the same width in the browser and in Groovy, or the two disagree on the page count.
4. **A text field is a fixed box** — pdfme does not grow it; more lines than its height overflow onto whatever is below.
   Cap a list printed into a text box (show N and «… +M»).
5. **A `multiVariableText` with ANY empty variable is not drawn at all** (pdfme's `validateVariables`: an empty variable
   of a non-required field drops the whole field) — a buyer whose address is empty loses the whole buyer block, on
   the platform's render as in the browser. Give every variable a value: `' '` where nothing should print, `'—'` where
   a reader should see that it is empty. Do it where the values are built (the Groovy builder, so the e-mail is right
   too), and let the browser's mapping (§6.4) do the same as a safety net.

## 6.7 The code (domain-neutral — copy it into the project's shared component library)

```js
// --- PDF print kit -------------------------------------------------------------------------------------------
// the engine (one pinned bundle, §6.2) and the faces (merged to measure like the platform) are the project's static pages
var ENGINE = '<engine>.js', FONTS = { Regular: '<face>-regular.ttf', Bold: '<face>-bold.ttf' };
var TEMPLATE_RULE = '<identifier of the rule that serves templates>';   // §6.3

function pdfEngine() {   // one load per page, shared by every component; dropped on failure so the next press retries
  if (!window.__pdfEngine) {
    var at = function (u) { return new URL(u, window.location.href).href; };   // relative to the page (34 §4)
    var buf = function (u) { return fetch(at(u), { credentials: 'same-origin' }).then(function (r) { if (!r.ok) { throw new Error(u + ' ' + r.status); } return r.arrayBuffer(); }); };
    window.__pdfEngine = Promise.all([import(at(ENGINE)), buf(FONTS.Regular), buf(FONTS.Bold)])
      .then(function (x) { var m = x[0]; return { generate: m.generate,
        font: { Regular: { data: x[1], fallback: true }, Bold: { data: x[2] } },
        plugins: { text: m.text, multiVariableText: m.multiVariableText, image: m.image, line: m.line,
                   rectangle: m.rectangle, ellipse: m.ellipse, table: m.table } }; });
    window.__pdfEngine.catch(function () { window.__pdfEngine = null; });
  }
  return window.__pdfEngine;
}
function pdfTemplate(ctx, alias) {   // by alias (with the language suffix if the templates are per language), cached
  var box = window.__pdfTemplates || (window.__pdfTemplates = {});
  if (!box[alias]) {
    box[alias] = Promise.resolve(ctx.callRule(TEMPLATE_RULE, { alias: alias }))
      .then(function (r) { if (!r || r.ok === false) { throw new Error((r && r.message) || 'no template ' + alias); }
                           return typeof r.template === 'string' ? JSON.parse(r.template) : r.template; });
    box[alias].catch(function () { delete box[alias]; });
  }
  return box[alias];
}
function pdfText(v) { return String(v == null ? '' : v); }   // the merged faces carry every sign the documents print (§6.2)
function pdfInputs(fields, page) {   // §6.4 — the platform's mapping of params
  var o = {}, norm = function (x) { return String(x).replace(/\s+/g, '').toLowerCase(); };
  Object.keys(page).forEach(function (k) { var v = page[k]; if (v != null && typeof v !== 'object') { o[k] = pdfText(v); } });
  fields.forEach(function (f) {
    if (f.readOnly) { return; }
    var v = page[f.name];
    if (v == null || v === '') { o[f.name] = f.content || ''; return; }
    if (f.type === 'table') {
      var head = f.head || [], rows = typeof v === 'string' ? JSON.parse(v) : v;
      o[f.name] = JSON.stringify(rows.map(function (r) {
        if (Array.isArray(r)) { var a = r.map(pdfText); while (a.length < head.length) { a.push(''); } return a; }
        var keys = Object.keys(r);
        return head.map(function (h) { var k = keys.indexOf(h) >= 0 ? h : keys.filter(function (x) { return norm(x) === norm(h); })[0];
                                       return k == null ? '' : pdfText(r[k]); });
      }));
    } else if (f.type === 'multiVariableText' && typeof v === 'object') {
      var m = {}; Object.keys(v).forEach(function (k) { var x = pdfText(v[k]); m[k] = x.trim() ? x : ' '; }); o[f.name] = JSON.stringify(m);   // §6.6 rule 5
    } else { o[f.name] = typeof v === 'object' ? JSON.stringify(v) : pdfText(v); }
  });
  return o;
}
async function pdfPrint(ctx, tpl, pages, fileName) {   // tpl: a template object or its alias; pages: one value map per page
  var got = await Promise.all([pdfEngine(), typeof tpl === 'string' ? pdfTemplate(ctx, tpl) : tpl]);
  var e = got[0], t = JSON.parse(JSON.stringify(got[1])), fixed = (t.basePdf && t.basePdf.staticSchema) || [];
  var fields = [].concat.apply([], t.schemas);   // the fields of EVERY template page (§6.6 rule 1)
  var fm = function (n) { return /bold/i.test(n || '') ? 'Bold' : 'Regular'; };   // the template's font names → the fonts loaded
  t.schemas.forEach(function (pg) { pg.concat(fixed).forEach(function (f) {
    if ('fontName' in f) { f.fontName = fm(f.fontName); }
    if (f.headStyles) { f.headStyles.fontName = fm(f.headStyles.fontName); }
    if (f.bodyStyles) { f.bodyStyles.fontName = fm(f.bodyStyles.fontName); } }); });
  var bytes = await e.generate({ template: t, inputs: pages.map(function (p) { return pdfInputs(fields, p); }),
                                 options: { font: e.font }, plugins: e.plugins });
  var url = URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' })), fr = document.createElement('iframe');
  fr.title = fileName || 'document.pdf';
  fr.style.cssText = 'position:fixed;right:0;bottom:0;width:0;height:0;border:0;visibility:hidden';
  var shown = false, tab = function () { if (!shown) { shown = true; window.open(url, '_blank'); } };   // §6.5: no PDF viewer
  fr.onload = function () { if (shown) { return; } shown = true;
    setTimeout(function () { try { fr.contentWindow.focus(); fr.contentWindow.print(); } catch (x) { shown = false; tab(); } }, 250); };
  setTimeout(tab, 5000);
  fr.src = url; document.body.appendChild(fr);
  setTimeout(function () { fr.remove(); URL.revokeObjectURL(url); }, 180000);
}
// the button: spec() gives { alias | template, pages, fileName } — built by the page, or a rule's answer `.pdf`
async function pdfRun(ctx, btn, spec, fallback) {
  var was = btn.textContent; btn.disabled = true; btn.textContent = 'Preparing the PDF…';   // localize it
  try {
    var p; try { p = await spec(); } catch (x) { ctx.toast.error(String(x.message || x)); return; }   // a refusal: no fallback
    if (!p) { return; }
    try { await pdfPrint(ctx, p.template || p.alias, p.pages, p.fileName); }
    catch (x) { console.error('pdf', x); ctx.toast.warning('The PDF could not be made — printing the page'); if (fallback) { fallback(); } }
  } finally { btn.disabled = false; btn.textContent = was; }
}
// usage — (B) the server builds the values:
//   pdfRun(ctx, btn, () => ctx.callRule(RULE, { action: 'pdf', id }).then(r => r.pdf), () => window.print());
// usage — (A) the page builds them:
//   pdfRun(ctx, btn, () => ({ alias: 'docCard', pages: [{ docNo: '…', rows: [[…]] }], fileName: 'Card 42.pdf' }), () => window.print());
```

And the Groovy side of (B) — the same values the e-mail uses:

```groovy
// ONE builder: a document = [alias, lang, fileName, pages] — every page a params map of the template
def docOf = { String id, String lang -> /* read the data, cut the rows into pages … */ [alias: 'docCard', lang: lang, fileName: "Card ${id}.pdf", pages: pages] }
// a person's «PDF»: return the pages — the browser renders and prints them
if (action == 'pdf') { def d = docOf(id, lang); /* access check, audit */ return [ok: true, pdf: [alias: d.alias, fileName: d.fileName, pages: d.pages]] }
// the e-mail: the platform renders the same pages
def d = docOf(id, lang)
service.report.pdf.email.mailCard(recipients, placeholders, d.pages.collect { service.report.pdf.get."${d.alias}"(d.fileName, it, d.lang) })
```

## 6.8 Testing a print button

A test of a print button checks the DOCUMENT, not that a dialog appeared. With Playwright, before the press:

```js
() => { window.__pdf = { blobs: [], frames: [], prints: 0, tabs: [] };
  window.open = u => { window.__pdf.tabs.push(String(u)); return null; };                   // the no-viewer path (§6.5)
  const cu = URL.createObjectURL; URL.createObjectURL = function (b) { const u = cu.apply(this, arguments);
    if (b && b.type === 'application/pdf') { window.__pdf.blobs.push(b); } return u; };
  new MutationObserver(ms => ms.forEach(m => m.addedNodes.forEach(n => { if (n.tagName !== 'IFRAME') { return; }
    window.__pdf.frames.push(n.title);
    n.addEventListener('load', () => { n.contentWindow.print = () => { window.__pdf.prints += 1; }; }); })))
    .observe(document.body, { childList: true }); }
```

Then press, wait for the Blob, read its bytes in the page (`await blob.arrayBuffer()` → base64 → the test), and
assert: it starts with `%PDF-`; the frame's title is the expected file name; it went to print (`prints == 1`, or
— in headless Chromium, which has no PDF viewer — exactly one tab with a `blob:` URL); and its TEXT (pypdf
`extract_text()`) holds the document's own values: the title, the number, every row the screen shows, the
language of the session, `1 / N`; and never what the person may not see. Compare text without whitespace —
the layout breaks lines and words where it wraps. The page count is `len(reader.pages)`. Keep the file under the
run's results for a person to look at; the eye-check of the layout is still a person's. Where the rule cuts
rows into pages, assert the page count the rule's capacity gives (`ceil(rows / capacity)`) — it is the test that
catches a wider font (§6.2) or a drifted engine version (§6.6 rule 0).

## 6.9 Done when

- [ ] no «PDF» / «Print» button calls `window.print()` of the page or `service.report.pdf.download` — `grep` the components and the rules
- [ ] every printed document is a template in `rep-objects.pdfTemplates[]`, and the browser gets that same JSON (generated, never retyped)
- [ ] a document both printed and e-mailed is built by ONE closure (pages for the browser, references for the e-mail)
- [ ] the engine is ONE pinned bundle served by the project (no `cdn…/@pdfme/…/+esm`), the fonts are the project's own static pages
- [ ] the fonts measure like the platform's (the template's face + the script's Noto face + symbols, merged) and cover every
      character the documents print, in every language of the project (render one with real data in each)
- [ ] a page filled to the rule's row capacity prints on ONE page in the browser, as on the platform; a page with ONE row
      keeps its totals and footer where a full page has them (fixed layout: padding 0, the table's box down below the footer)
- [ ] no `multiVariableText` variable is ever empty (a data row with an empty address, a missing name — render one)
- [ ] a growing document was rendered with enough rows for 2+ pages: nothing overlaps, the letterhead and `N / M` are on every page
- [ ] the rule that builds the values checks access and logs the export; its refusal reaches the person as a refusal
- [ ] the print path and the no-viewer tab path both work (a headed browser and headless Chromium)

---

## Gotchas

1. **PDF templates ARE in the export** (`rep-objects.pdfTemplates[]`), like mail templates — append one with `mrjun.py pdftemplate add … --template @file.json` and it is created in the PDF service on import. Two caveats: (a) the `--template` JSON must be a **real pdfme layout** (a bare scaffold renders a blank PDF); (b) `pdfTemplates` is null/absent in older exports that predate the feature — harmless, it loads as an empty list. The browser/REST path still works for a one-off load into a running PDF service but is not portable.

2. **The alias pattern is strict.** Both PDF and mail aliases are validated by `^[a-z][a-zA-Z0-9]*$`: starts with a lowercase letter, then letters/digits, **no** underscores/hyphens/dots. `intake_receipt` — invalid, `intakeReceipt` — OK.

3. **Uniqueness of name and alias** per (realm, client) — unique indexes (similarly for `mail_templates`). Two templates with the same alias will not save.

4. **PDF attachments are only on `service.report.pdf.email.*` and `service.report.pdf.push.*`.** `service.notification.mail.<alias>(...)` does **not** accept attachments (there is no `pdfs` parameter). To attach a PDF to an email — only `service.report.pdf.email.<alias>(recipients, placeholders, pdfs)`.

5. **PDF `params` ≠ email `placeholders`.** PDF `get` takes `Map<String,Object> params` (keys = field `name`s from `templateJson`). The email takes `Map<String,String> placeholders` (keys = `{{…}}` from `htmlContent`). These are two different maps; in the "PDF→email" combination both are filled.

6. **`get` renders nothing.** `service.report.pdf.get.<alias>(...)` only returns a PDF reference. The actual render (call to the PDF service) happens only inside `email`/`push`/`download`. If a rule assembled a PDF reference and never passed it anywhere — no PDF is generated.

7. **`gjsData` is not sent.** `htmlContent` is sent. `gjsData` is only needed so the visual editor (GrapesJS) can re-open the email in the builder. You can set `"{}"`, and the email will still go out correctly.

8. **`{{placeholder}}` without spaces.** In the stock templates it is exactly `{{firstName}}`. The list in `placeholders[]` must match what actually appears in `htmlContent`/`subject`, otherwise the hint inserts a wrong key, and an unfilled `{{x}}` stays in the email as is.

9. **`pdf.report.plugin` — legacy, not for new projects.** This is the old mrjun report engine. For new dynamic projects use pdfme (`report.pdf.templates.plugin`) + the Groovy API. Keep the demo node `reports/Pdf` as is or delete it together with the page.

10. **`download`/per-user push require a user context** (`userId`): from a rule launched by the system/scheduler without a user, `download` is silently skipped. Sending an email (`email`) does not require a userId and works from background rules too.

11. **Omitting a PDF `param` renders the seed's sample, not blank (copy-a-seed footgun).** The renderer backfills every field's designed-in template `content` for any key the rule didn't supply. So if you copy a seed and forget a field, you ship the seed's demo value (`company:"Dokie Ltd"`, `name:"Maria Johnson"`, …). To blank a field or use your own value you must **pass the param** or **clear that field's `content`** in the template. Passing `null`/`""` also falls back to the default (such values are skipped).

12. **`pdftemplate scaffold` writes a `sampledata` key the seeds don't have.** `mrjun.py pdftemplate scaffold` emits a top-level `sampledata` row (`pdf_cmds.py`, helper `_sampledata_for`); the 15 seeds have none. Harmless — the render request sends `inputs` separately and `sampledata` is ignored — but don't treat it as part of the pdfme contract. The scaffold's blank base (`_A4_BASE = {210,297,[10,10,10,10]}`, `pdf_cmds.py`) matches the editor's blank default (§1.4.1).

13. **Per-user push Alert/Warning/Error/Reminder have no download chip — the URL goes into the message body.** `service.report.pdf.push.sendAlert/sendWarning/sendError/sendReminder` (the per-user, non-`ToRole*` variants) render+store the PDF but then **append the download URL into the message text** because those push types lack a downloadable slot. **Only the `sendText` family** — per-user `sendText`, `sendTextToRole`, `sendTextToRoleGroup` — carries a proper downloadable payload. The Alert/Warning/Error/Reminder **role and role-group** variants also append the URL into the message body, exactly like their per-user counterparts.

14. **Mail `{{placeholder}}` allows only `[A-Za-z0-9_]`.** Both placeholder matchers (send and seeding) use `\{\{(\w+)}}`: no dots, hyphens, or spaces inside the braces. `{{first.name}}` / `{{first-name}}` are never substituted and stay literal in the email.

15. **A person's «PDF» button is not `download` and not `window.print()`.** Render the template in the browser and print
    from a hidden frame ([Part 6](#part-6-a-persons-pdf--print-button--the-template-rendered-in-the-browser-the-print-dialog-at-once)).
    Lay the template out for pdfme 5's rules (§6.6: padding 0 and a table box down below the footer for a document
    the rule pages; `staticSchema` for one that flows). Two things make the browser's copy differ from the platform's: pdfme from a CDN `+esm` URL (its packages pull each
    other at `latest` — bundle one pinned set and serve it yourself), and fonts with other widths (merge the template's
    face with the script's Noto face so lines and pages break where the platform breaks them) — §6.2.

> ℹ️ **Localization.** The PDF engine does **not** localize values — it fills placeholders with whatever strings the rule passes. Localized text in a PDF (or email) comes only from the producing page/model choosing the locale-appropriate value before calling `get`/`email`. See [localization](20-localization.md).

---

## See also

- [08-groovy-rules-and-context.md](08-groovy-rules-and-context.md) — rule types, `EXECUTION_RULE`, reading `context.<ctx>.<alias>.data.get()`.
- [09-groovy-hints-and-live-context.md](09-groovy-hints-and-live-context.md) — the rule-editor hints as the source of autocomplete (including `service.report.pdf.*`, `service.notification.*`).
- [12-queries-sources-schedulers-and-rest.md](12-queries-sources-schedulers-and-rest.md) — other `rep-objects` (sources/queries/settings) next to `mailTemplates`.
- [01-content-model-and-pages.md](01-content-model-and-pages.md) — the content-node model, `properties` slots, `siteMapPage` (the "Pdf Templates"/"Mail Templates"/`reports/Pdf` pages).
- [00-export-format-and-import.md](00-export-format-and-import.md) — anatomy of `.mrjun`, where `rep-objects.json` lives.
