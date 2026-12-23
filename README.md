# First Steps – Garment Pre-Costing

Costing system for First Steps (FSB): master data, style creation, BOM and
costing, price log and customer reports. React (Vite + TypeScript) frontend,
Python/FastAPI backend, with AI features to come for design-pack reading and
consumption/SAM prediction.

## Status

| Area | State |
|---|---|
| Costing engine (`backend/app/engine/costing.py`) | Done. Reproduces all 5 legacy AW-26 costings line by line |
| Master data API: customers + commercial terms, yarn, fabric processes, process templates, trims, CPM | Done. Append-only versions |
| Styles with FSB reference, document upload | Done |
| Costing preview, saved revisions (price log), status | Done |
| React frontend: styles, live costing editor, fabric rate calculator, price log, documents, master data | Done (first version) |
| Users and access: maker / checker / admin roles, users see only their customers, admin-only master changes | Done. Sign-in is by email and password (see below); company single sign-on is not connected |
| Costing approval: draft → submitted → approved or rejected (with reason) → released, checked by someone other than the maker | Done |
| Style enquiry type: costing enquiry, 3D submission, sample development checkboxes | Done |

The signed SOW (23 Nov 2026 – 26 May 2027, 11 sprints) sets the scope. The project plan is the Claude Doc
"First Steps – Project Plan (Sprint Plan)". The following SOW features exist in a first version:

| SOW item | State |
|---|---|
| Block master: attributes, BOM components (grams), operations template; admin editing; manual search | Done. Three `SMP-` sample blocks until the ERP extract arrives |
| Block identification (UC1): blocks ranked by matching garment attributes, with a confidence score | Done for typed attributes. AI reading of attributes from the design is sprint 4 |
| Block → BOM and operations (UC2, UC4): "Fill from block" on the costing screen; CMT = sum of operation costs (fixed cost, or minutes × CPM) | Done |
| Colour/shade costing (UC3): rate = base rate + bleaching/dyeing rate for the shade; shade rates master | Done. Medium, dark and extra dark rates are placeholders until First Steps sends its table |
| Clone a style as a variant (UC6), compare with the original | Done |
| Inquiries (UC7): inquiry date, customer reference, block, status Draft / Sent / Confirmed / Lost, filter by status | Done |
| Customer-ready cost sheet (UC8): Excel download and a printable page (save as PDF) | Done in a neutral layout. Customer formats are pending |
| Addendum 1: cost comparison across products, within or between customers | Done (Compare page) |
| Addendum 2: cost sheet in other currencies at the currency master's season rate | Done. EUR and GBP rates are placeholders |
| ERP SQL read-only integration (Phase 2) | Sprints 8–9 |

First Steps' costing flow (CostingFlow.docx and the 27 Nov 2026 walkthrough) is how an inquiry moves through the app.
The style page shows each step and its state:

| Flow step | In the app |
|---|---|
| Upload tech pack | Documents tab |
| Extract product data; prompt for missing information | Product data tab, following the checklist sections A–H (pack, product, fabric, AOP / yarn dyed, finishes, construction, embellishment, trims). Missing fields are listed and block the next step. AI extraction from the tech pack comes later |
| Search existing products; similar found? | Closest 3 costed products with match %, differences and their existing cost; or "Continue as a new product" |
| Fetch price from masters; prepare costing sheet | "Use as base" copies the matched costing and refreshes trims, CPM and terms from the masters (shades are always live) |
| Show old cost vs proposed new cost | Old and new side by side on the cost sheet |
| Change proposed cost with reason, or confirm | A revised price needs a reason, which is kept on the revision; maker/checker approval follows |
| Block master images | Reference pictures per block, shown when finding a block |

The required fields and the matching criteria (`backend/app/product_data.py`) are a first proposal to confirm with First Steps.

### Reading the tech pack with AI

On the Product data tab, "Read from tech pack" sends the inquiry's tech pack, design and artwork files to
Claude (`claude-opus-5-5`, structured output; `backend/app/extraction.py`). The images or PDF come back as a
proposal for the form:

- the pack type
- each garment with the checklist fields
- the header (customer style no., season, country of origin)
- every fabric line (fabric code, composition, construction, GSM, colour, print reference and technique)

The reading runs in the background on the server, as a large deck takes minutes: `POST /api/styles/{id}/extract`
starts it, `GET` on the same address says how it is going, and the result is kept as the style's draft. Restarting the
API stops a running reading; the screen then says to read again.

Customers send many formats, so `backend/app/documents.py` converts each upload before the call:

| Upload | Sent to the AI as |
|---|---|
| PDF up to 20 MB and 100 pages | the PDF itself (text and pages) |
| Larger PDF, Illustrator (.ai, PDF-compatible) | each page rendered to a 1568 px JPEG |
| PNG / JPG / WebP / GIF up to 4.5 MB | the image itself |
| TIFF, BMP, larger images | resized JPEG (every TIFF frame) |
| Excel (.xlsx), CSV, text | text, sheet by sheet |
| PowerPoint (.pptx), Word (.docx) | slide or document text plus the pictures |
| Zip (nested up to 2 levels) | each file inside, converted as above; repeated files once |

One request holds up to 60 pages or pictures and 24 MB; anything beyond is left out and listed under
"Files read" with the result. Pattern CAD files (.dxf, .mdl, .rul) are not read.

Values outside First Steps' lists are dropped and flagged; anything the document doesn't state stays blank,
so the missing-information prompt asks for it. Nothing is saved until the user saves the product data.
On the Costing tab, "Fill fabric lines from tech pack" turns the fabric lines into costing lines, with the shade
where the product data gives one.

The server needs an Anthropic API key: set `ANTHROPIC_API_KEY` (or `EXTRACTION_MODEL` to change the model)
before starting uvicorn. Without one, the button reports that the API isn't configured. Under the SOW,
LLM costs are First Steps' (assumption b).

## Run the backend

```bash
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m app.seed
.venv/Scripts/python -m uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs. Tests: `.venv/Scripts/python -m pytest`.

There are no migrations yet. After a schema change, delete `backend/costing.db` and run the seed again.

### Users (development)

The seed creates sample users. Sign in with `<username>@firststeps.biz` and the development password in
`backend/app/auth.py` (`SAMPLE_PASSWORD`; set the environment variable of that name before the first start to use
another). Sample users of an existing database get the same at the next start.

**Before go-live:** this repository is public, so change the sample users' passwords or make them inactive.

Passwords are stored hashed (scrypt). A session lasts 12 hours, in an HttpOnly cookie; serve the app over https. An
admin sets each user's email and password under Admin → Users & access; a new password signs that user out everywhere.

| Username | Role | Customers |
|---|---|---|
| `admin` | Admin: master data and users | All |
| `maker1` / `checker1` | Maker / checker | H&M, Next, George |
| `maker2` / `checker2` | Maker / checker | Primark, Target |

Makers save revisions and submit them. Checkers approve, reject (with a reason) and release, but never
a revision they made themselves. Admins add and edit users and their customers under Admin → Users & access.

## Run the frontend

Requires Node.js 20+ (installed: 24 LTS). With the backend running on port 8000:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Vite proxies `/api` to the backend. `npm run build` type-checks and builds.

## Costing rules (from the legacy exports)

- **Wastage is divisive:** `qty / (1 − w%)`, for fabric, trims and every process step.
- **Fabric rate** = yarn + process chain. Starting from 1 kg of finished fabric and
  working backwards, each process needs `output / (1 − loss%)` input and is charged per
  kg of input (some steps per kg of output). Quantities are rounded to 5 decimals per step.
  Loss % comes from the process template; rates vary per fabric.
- **CMT** = total SAM × CPM.
- **Total production cost** = fabric (with wastage) + applique/emb + trims + packing
  + CMT + print + testing + CMT special + misc.
- **Markup customers (H&M, Next, George):** overhead % and profit % on production
  cost; freight % on cost + profit; commission, trade discount and retro discount
  each on the running total; admin % on FOB.
- **Margin customers (Primark, Target):** `FOB = production cost / (1 − Σ%)`; the
  legacy sheet shows each % line against the final price.
- **Round off** = quoted price × FX − calculated price, so landed equals the quote.

`backend/tools/import_legacy.py` turns legacy "Costing Structure" exports into JSON.
It was used to build the test fixtures and can import full history later.

## Open questions for the client

1. Process names inferred from short codes: PS and PC (marked `(?)` in seed data).
2. Whether process rates should be keyed by fabric quality / colour depth
   (the samples show knitting ₹11–30/kg and dyeing ₹75–250/kg).
3. Yarn prices are not in the export, so seed yarn prices are needed.
4. CPM is seeded as implied CMT ÷ SAM per sample; actual CPM and efficiency levels are needed.
5. Commission and handling lines: basis assumed (running total / FOB). No sample uses them.
6. Customer open-costing report layouts.
7. A full history export from the legacy system, for prediction and comparison.

From the revised requirements (05 Nov 2026):

8. The Excel cost-working sheet the SOW says will be shared before development. It defines
   the cost working screen.
9. Machine revenue: the exact formula and which efficiency figure it uses.
10. Fabric price per metre and yard: confirm the conversion from kg (width and GSM?).
11. MOQ surcharges for fabric and CMT: thresholds and amounts, and where they are maintained.
12. Wastages master: the order-quantity bands, and whether they apply to fabric, trims or both.
13. Currency master: whether rates are per season only, or per season and customer.
    Today the FX rate is held on each customer's commercial terms.
14. Road transport per carton CBM: how a style's carton count is derived (pieces per carton, order quantity).
15. FPT, GPT and audit prices: how they become a per-piece cost (per style, per colour, per order).
16. Pattern area and soft patterns: how they are stored, and how area converts to consumption
    (fabric width, marker efficiency, wastage).
17. Costing comparison: how a comparable style is chosen (customer, department, product, pattern reference).
18. Amendments in cost working: how adding or removing an item is shown and recalculated.
19. Trackers: sample development and fit sample statuses are marked "TBC", so the stages and due dates are needed.
20. Email notifications: who is notified, for what, and through which mail server.
21. Development progress: how screens and calculations are reviewed and approved at each stage.

Clarified in the SOW final discussion (11 Nov 2026):

- **Currency:** a master of rates per season, updated about every two months. It is not a
  conversion feature (narrows 13).
- **Masters:** First Steps shares the master data and owns its updating. Whether Quadrant builds
  master entry screens is still to be confirmed.
- **Style checkboxes** (costing enquiry, 3D submission, sample development): flags only, no workflow.
- **BOM:** generated from whatever the uploaded documents contain, in a fixed format, then
  completed manually before costing.
- **Access:** two levels, maker and checker, plus a user-to-customer mapping (users cost only
  their own customers). Master edits are restricted.
- **Notifications:** an email reminder when a style enquiry's due date arrives (narrows 20).
- **Management reports:** one per costing phase (2-month phases), showing profit and total
  business value. Vijay to send the count and formats.
- **Points of contact:** Sathish for technical and database questions, Vijay for business.
- **Dates:** SOW sign-off by Fri 13 Nov 2026; kickoff Mon 16 Nov 2026. The cost-working
  sheet (question 8) is to come from Vijay.
