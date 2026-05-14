# Buyer Credit Landing Page

A mobile-first, single-file landing page connected to a yard-sign QR code for a
listing-specific 1% buyer credit opportunity.

- Loan Officer: **Cameron Lillibridge** — Canopy Mortgage (Washington State)
- File: `index.html` (HTML + CSS + JS inlined — no build step, no dependencies)
- Hosting: any static host (Netlify, Vercel, Cloudflare Pages, S3, GitHub Pages)

---

## Run it locally

This is a static file. Any of these work:

```bash
# Option A — Python
cd landing
python3 -m http.server 8080
# → open http://localhost:8080

# Option B — Node
cd landing
npx serve .
```

Or open `landing/index.html` directly in a browser. Test on an actual iPhone
(scan a QR pointed at your local URL via your dev machine's LAN IP, or just
open on the phone after deploying to a staging host).

---

## Customize it (single config block)

All listing- and LO-specific values live in one `CONFIG` object near the
bottom of `index.html` (inside the `<script>` tag). Edit only this object to
clone the page for a new listing:

```js
const CONFIG = {
  property: { address: "123 Main Street, Snohomish, WA", photoUrl: "" },
  agent:    { name: "Agent Name", brokerage: "Brokerage Name", headshotUrl: "" },
  cam:      { phone: "(555) 555-5555", email: "cam@example.com", nmls: "XXXXXXX" },
  canopy:   { licensingLine: "Canopy Mortgage, LLC — Corporate NMLS # XXXXXX. Licensed in WA. ..." },
  colors:   { gold: "", blue: "", ink: "" },   // optional brand overrides
  webhookUrl: ""                                // see "Webhook setup" below
};
```

### Per-listing URLs (no re-editing needed)

For high-volume use, deploy the file **once** and then point each yard sign's
QR code at the same URL with query parameters. The page reads them at load:

```
https://yourdomain.com/landing/?property=123-main-st-snohomish&agent=jane-smith&brokerage=acme-realty&utm_source=yard-sign&utm_medium=qr&utm_campaign=spring-2026
```

Supported params:

| Param          | Behavior                                                   |
|----------------|------------------------------------------------------------|
| `property`     | Overrides the displayed address (humanizes the slug)       |
| `agent`        | Overrides the displayed agent name                         |
| `brokerage`    | Overrides the displayed brokerage                          |
| `utm_source`   | Captured into a hidden form field                          |
| `utm_medium`   | Captured into a hidden form field                          |
| `utm_campaign` | Captured into a hidden form field                          |

The `propertyAddress` form field is auto-prefilled from whatever's shown.

---

## Webhook setup (where to connect leads)

Set `CONFIG.webhookUrl` to your inbound webhook URL. The form will `POST` the
lead as JSON when submitted. The page is safe with `webhookUrl` left blank —
it still validates, logs the payload to `console`, and shows the success
state.

### Recommended paths

- **Zapier** — Create a "Webhooks by Zapier → Catch Hook" trigger, paste the
  hook URL into `CONFIG.webhookUrl`. Then add downstream steps (Follow Up
  Boss, Gmail/Twilio notification to the agent, etc.).
- **Make.com** — Same pattern: "Webhooks → Custom webhook" → paste the URL.
- **n8n** — "Webhook" trigger node → paste the production URL.
- **GoHighLevel** — Workflow "Inbound Webhook" trigger → paste the URL → map
  fields inside the workflow.
- **Follow Up Boss** — Do **not** call the FUB API directly from the browser
  (your API key would be exposed). Either:
  1. Route through Zapier/Make/n8n (recommended), or
  2. Stand up a tiny backend endpoint that calls
     `POST https://api.followupboss.com/v1/events` with your private API key.

`index.html` includes inline `INTEGRATION TODOs` comments next to the
`fetch()` call describing exactly what to do for each of: Follow Up Boss,
GoHighLevel, Zapier/Make/n8n, automatic SMS follow-up, agent notification,
and lead tagging by property and source.

### Lead payload shape

```json
{
  "firstName": "Jordan",
  "lastName": "Smith",
  "phone": "555-555-5555",
  "email": "jordan@example.com",
  "contactPref": "Text",
  "preapproved": "Not sure",
  "downPayment": "5% – 10%",
  "workingWithAgent": "Yes",
  "propertyAddress": "123 Main Street, Snohomish, WA",
  "notes": "Want to know if a buydown is possible",
  "utm_source": "yard-sign",
  "utm_medium": "qr",
  "utm_campaign": "spring-2026",
  "property": "123-main-st-snohomish",
  "agent": "jane-smith",
  "pageUrl": "https://.../?property=...",
  "submittedAt": "2026-05-14T17:22:03.123Z",
  "source": "Buyer Credit Landing Page",
  "listingAddress": "123 Main Street, Snohomish, WA",
  "listingAgent": "Jane Smith",
  "brokerage": "Acme Realty"
}
```

---

## Compliance review checklist (do before publishing)

The page is written conservatively, but a licensed compliance reviewer must
sign off **before** it goes live. A top-of-file comment block in
`index.html` flags this as well.

- [ ] Confirm the "1% buyer credit" is a credit term that is **actually
      available** under the specific loan program(s) Cam intends to offer it
      under (Reg Z § 1026.24 — stated credit terms must be actually
      available).
- [ ] Confirm conditions of availability (program, property type, transaction
      structure) are accurately reflected in the body copy and FAQ.
- [ ] Replace the `NMLS # XXXXXXX` placeholder with Cam's actual NMLS number.
- [ ] Replace the Canopy Mortgage corporate NMLS / state licensing line with
      the company's approved licensing block for WA (and any other states the
      page is distributed in).
- [ ] Confirm the Equal Housing Lender treatment (text + symbol) meets
      Canopy's required usage.
- [ ] Confirm the page does **not** trigger Reg Z trigger-term disclosures
      (no rates, APRs, payments, terms, or specific cash amounts beyond the
      "1% credit" headline).
- [ ] Confirm the disclaimer in the footer (and the form disclaimer) match
      Canopy's approved disclaimer text.
- [ ] Confirm SMS/email consent language in the form disclaimer meets TCPA
      and CAN-SPAM requirements (and, where applicable, WA state law).
- [ ] Confirm any photo placeholders comply with Fair Housing photo guidance
      before swapping in real imagery.
- [ ] Confirm the form's data handling matches Canopy's privacy and records
      retention policies (where leads are stored, who can access them).
- [ ] Confirm the URL / domain the page is published under is approved for
      use in marketing.

---

## Self-critique (run before launch)

The page was reviewed against these standards during build:

| Standard                                       | Result |
|------------------------------------------------|--------|
| Feels trustworthy                              | Yes — serif headings, gold accents, EHL + licensing visible, no hype |
| Offer clear in first 5 seconds                 | Yes — H1 above the fold, "1%" highlighted |
| Mobile-first                                   | Yes — single-column at small widths, 16px+ inputs to prevent iOS zoom, ~50px touch targets |
| Compliance language conservative               | Yes — "may qualify," "subject to qualification," no rates / APR / payment / loan terms quoted |
| One obvious CTA                                | Yes — "Check Eligibility" is the only dark primary button in the hero |
| Form not too long                              | Required fields are minimal (first name + phone-or-email + contact pref); rest are optional |
| Easy to clone for different listings           | Yes — single `CONFIG` block, plus runtime URL-param override |
| Avoids promising qualification / savings / approval / rate / payment | Yes |

If any of these change during compliance review, update the table above so
the design intent stays in sync with what's actually deployed.
