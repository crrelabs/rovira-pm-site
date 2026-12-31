# Rovira Property Management

Static rebuild of [rovirapropertymanagement.com](https://www.rovirapropertymanagement.com) so the site can be self-hosted. The published files are in `site/`. Internal links are relative, so the same files work at `https://crrelabs.github.io/rovira-pm-site/` and, later, on the real domain.

`site/CNAME` is set to `www.rovirapropertymanagement.com` so GitHub Pages keeps the custom domain on each deploy.

## Preview

GitHub Pages project URL: `https://crrelabs.github.io/rovira-pm-site/`

Canonical tags and `sitemap.xml` already use `https://www.rovirapropertymanagement.com` so this preview does not try to take over the live rankings. `robots.txt` is written for the real domain. On `github.io` it does not govern the host, because a project site cannot place `robots.txt` at the host root.

`.github/workflows/pages.yml` publishes the `site/` folder when `main` is updated, if Pages is set to GitHub Actions. Until that is enabled, the `gh-pages` branch is the static preview.

Local check:

```bash
python3 -m http.server 8765 --directory site
```

Then open `http://127.0.0.1:8765/`.

## Rebuild

```bash
pip install beautifulsoup4 lxml pillow playwright
python3 scripts/mirror_site.py
```

`scripts/mirror_site.py` renders each live page, keeps the live HTML structure and the live stylesheets (`styles.css`, Bootstrap, and the layout CSS those pages depend on), and rewrites links so they work under the GitHub Pages subpath. It removes hosted form posts, call tracking, and `ion-app` scripts. Stock photos are replaced with the local files in `src/img/`.

## What moved

| Area | What the rebuild does |
| --- | --- |
| Pages and posts | Static HTML. Same public paths. Titles, meta descriptions, and H1s kept. |
| Rentals | The listings page keeps the RentEngine iframe. |
| Owner portal, tenant portal, Pay Rent, Apply | Still Buildium: `rovirapm.managebuilding.com`. |
| Maintenance | Residential and commercial requests both go to the Buildium resident maintenance form. Property Meld is not linked. |
| Forms | Same fields as the live forms. They post to `FORM_ENDPOINT` in `src/config.js` (copied to `site/assets/config.js`), currently `https://formsubmit.co/ajax/carlos@rovirapm.com`. Each submission includes `_honey`, `_subject`, `_template`, and `_replyto`. |
| Analytics | GA4 measurement ID `G-8JF20CE9X1` is loaded on each page. |
| Call tracking | The live "the-onyx" number swap is not reproduced. The published number `(786) 758-3100` is used. |
| Maps | Keyless Google Maps embed and a search link on the contact page. No Maps API key. |
| Office hours | Not shown on the live site (they exist only in an HTML comment next to a sample phone number), so they are not in the schema. |
| `/test`, `/pw-test` | Left out. |
| `/index` | Redirects to `/`. |
| `/success`, `/amp-success`, `/services-step-2` | Kept for the form flow, `noindex`, and omitted from the sitemap, matching the old `robots.txt`. |
| `/quickbooks-terms`, `/quickbooks-privacy`, `/quickbooks-disconnected` | Kept at the same paths with the same text. |
| `/miami-homes-for-sale`, `/sellers`, `/buyers`, `/closing`, `/choosing-an-agent`, `/starting-your-search`, `/inspections-and-appraisals` | These live URLs 404. Internal links now go to the closest live pages, and each old path serves a noindex redirect so the URL itself does not 404. |
| `/our-team` | Uses the real team from `/about`: Carlos Rovira, Isabel Rovira, Jennifer Lawson, Joclynn Feito, Vanessa Oviedo (logo mark; the live About page has no bio), and Cecelia Columbro, with the titles and bios published there. |

139 URLs are in `sitemap.xml`. Redirect aliases, `/index`, `/success`, `/amp-success`, `/services-step-2`, and `404.html` stay out of the sitemap.

Old in-content links that already redirect or that 404 were pointed at the current page: `/team/about-us` to `/about`, `/services/property-management` to `/miami-property-management`, `/services/leasing-services` to `/marketing`, `/services/coaching-and-consulting-services` to `/coaching-and-consulting`, and old `/blog/{uuid}/slug` links to `/blog/slug` when that post exists.

## Before DNS cutover

1. To change the inbox, edit `FORM_ENDPOINT` in `src/config.js` and copy it to `site/assets/config.js`.
2. GA4 is already set to `G-8JF20CE9X1`. Call tracking, if you still want it, is a separate setup.
3. Supply any property or team photos you want swapped in. See `IMAGES.md`. Vanessa Oviedo has no portrait on the live About page, so her photo is the company mark.
4. `site/CNAME` already contains `www.rovirapropertymanagement.com`. Point DNS at the host only after Carlos approves the domain change.

## Forms

Every form has a hidden `form` field (the form name) and a honeypot `company_website`. Required fields are marked.

### `services` — Residential Management Services

Used on the contact page ("I'm an Owner") and on service pages. Success path `/success`.

| Field | Name | Required |
| --- | --- | --- |
| Name | `name` | yes |
| Email | `email` | yes |
| Phone | `phone` | yes |
| Address | `address` | no |
| Comments | `comments` | no |
| SMS Consent | `sms-consent` | no |

SMS text: "By checking this box, you agree to receive SMS messages from Rovira Property Management regarding our services. Reply STOP at any time to opt-out of receiving any future messages. Reply HELP for customer care contact information. Messages and data rates may apply. Message frequency will vary. Please see our privacy policy for more information."

### `contact` — Contact

Contact page ("I'm a Renter") and the owners page. Success path `/success`.

| Field | Name | Required |
| --- | --- | --- |
| Name | `name` | yes |
| Email | `email` | yes |
| Phone | `phone` | yes |
| Inquiry Type | `inquiry-type` | no |
| Comment | `comment` | no |
| SMS Consent | `sms-consent` | no |

Inquiry Type options: General Inquiry, Vendor Request, Maintenance Request, Property Availability, Other.

### `vendor` — Vendor Contact

Contact page ("I'm a Vendor") and service pages. Success path `/success`. Each vendor form shows a notice that Rovira Property Management only works with Pro members of [HireAnyPro](https://hireanypro.com/).

| Field | Name | Required |
| --- | --- | --- |
| Name | `name` | yes |
| Email | `email` | yes |
| Phone | `phone` | no |
| Inquiry Type | `inquiry-type` | no |
| Comment | `comment` | no |
| SMS Consent | `sms-consent` | no |

Same inquiry options as `contact`.

### `agent-referral` — Agent Referral

`/agents`. Success path `/success`.

| Field | Name | Required |
| --- | --- | --- |
| Agent Information | heading | |
| Your Name | `your-name` | yes |
| Your Company | `your-company` | yes |
| Email | `email` | yes |
| Phone | `phone` | no |
| Property Information | heading | |
| Address | `address` | no |
| City | `city` | yes |
| State | `state` | yes |
| Zip Code | `zip-code` | no |
| Service Required | `service-required` | no |
| Client Information | heading | |
| Full Name | `full-name` | yes |
| Phone | `client-phone` | yes |
| Email | `client-email` | no |
| Comments | `comments` | no |

Service Required options: Property Management, Leasing, Tenant Placement, All.

### `analysis` step 1

On pricing and service heroes. GET to `/services-step-2` with `propertyAddress`. Placeholder: "Enter Your Rental Property Address For A Free Rental Analysis*".

The homepage hero uses a compact Free Rental Analysis form. The first field is `propertyAddress`. After the address is entered, the form reveals `contactName`, `contactEmail`, and `contactPhone`. It posts through the same FormSubmit AJAX path as the step 2 analysis form, with `_template` `basic`, the Free Rental Analysis Zapier CC, and the `/amp-success/` success path.

### `analysis-2` — Free rental analysis step 2

`/services-step-2` (noindex). Success path `/amp-success`. This replaces the hosted analysis widget. Beds are 1–10. Baths are 1–10 in half steps. Property Type is Single Family Home (`Single Family`) or Multi-Family (`Multi-Family`).

| Field | Name | Required |
| --- | --- | --- |
| Property Information | heading | |
| Property Address | `propertyAddress` | yes |
| Beds | `beds` | yes |
| Baths | `baths` | yes |
| Property Type | `propertyType` | yes |
| Square Feet | `area` | yes |
| Contact Information | heading | |
| Name | `contactName` | yes |
| Email | `contactEmail` | yes |
| Phone | `contactPhone` | yes |
| Comments | `comments` | no |
| Mailing Address | heading | |
| Address | `contactAddress` | yes |
| Unit/Suite/Apt # | `contactAddress2` | no |
| City | `contactCity` | yes |
| State | `contactStateID` | yes |
| Zip Code | `contactPostalCode` | yes |

### `mortgage-calculator`

`/mortgage-calculator`. Success path `/success`. The payment is calculated in the browser, then the same fields can be posted.

| Field | Name | Required |
| --- | --- | --- |
| Home Price | `price` | yes |
| Interest Rate | `ir` | yes |
| Interest Term | `term` | yes |
| Down Payment | `dp` | yes |
| First Name | `first-name` | yes |
| Last Name | `last-name` | yes |
| Email | `email` | yes |
| Phone | `phone` | no |
| Comments | `comments` | no |
| Mortgage Principle | `principle` | filled by the calculator |
| Total Payments | `payments` | filled by the calculator |
| Monthly Payment | `pmt` | filled by the calculator |

The blog search box filters posts in the browser. It is not a lead form.

The pricing page includes a self-managing vs. professional management cost calculator. It uses only the Economy, Full Service, and Premium fees published on that page. Outputs are labeled as estimates.

## Schema

Each page includes `LocalBusiness` and `RealEstateAgent` JSON-LD with the name, address, phone, email, social profiles, and service areas that are visible on the live site. Opening hours are omitted on purpose.
