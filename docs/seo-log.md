# SEO Log

## Week 1 baseline audit (2026-12-23)

Site: https://www.rovirapropertymanagement.com/

This log records the Week 1 starting point, the changes shipped in this pull request, competitor observations, and the priorities for next week.

### GA4 baseline

Measurement ID: G-8JF20CE9X1. Tracking launched December 22, 2026. Window: December 16-23, 2026.

| Metric | Value |
| --- | --- |
| Sessions | 25 |
| Users | 22 |
| Pageviews | 48 |
| Engagement rate | 36.0% |

Lead events in the same window:

| Event | Count | Landing page |
| --- | --- | --- |
| apply_online_click | 2 | / |
| lead_cta_click | 1 | / |
| generate_lead | 0 | |
| click_to_call | 0 | |
| email_click | 0 | |

The first GA4 week is short because collection started on December 22. Treat these counts as a launch snapshot, not a full 7-day demand picture.

### Google Search Console baseline

| Window | Clicks | Impressions | CTR | Average position |
| --- | --- | --- | --- | --- |
| Last 7 days | 8 | 853 | 0.94% | 21.3 |
| Prior 7 days | 6 | 852 | 0.70% | 18.9 |
| Last 28 days | 39 | 4,026 | 0.97% | 19.9 |

Sitemap: 135 URLs submitted on December 22, 2026, with 0 errors.

Clicks rose week over week while average position slipped from 18.9 to 21.3. CTR improved from 0.70% to 0.94%, which is still low for the impression volume. Several location and blog URLs collected impressions with zero clicks.

High-impression, low-CTR pages used for this week's on-page work:

| Page | Notes |
| --- | --- |
| / | Homepage title and meta needed cleanup, including a missing space in the meta description. |
| /miami-property-management | Meta description contained a double space in "Miami  property". |
| /north-miami-property-management | 466 impressions, 0 clicks; position 14.3 on "north miami property management". |
| /miami-gardens-property-management | 185 impressions, 0 clicks; 164 impressions on "miami gardens property management". |
| /north-miami-beach-property-management | 148 impressions, 0 clicks; 107 impressions on "north miami beach property management" at position 15.6. |
| /blog/understanding-the-three-main-types-of-property-management | 379 impressions, 0 clicks, position 10.7. |
| /blog/10-questions-to-ask-while-interviewing-a-property-manager | 314 impressions, 0 clicks, position 21.7. |
| /blog | Meta description was 38 characters. |

### Changes in this pull request

1. Canonical tags
   - Confirmed `<link rel="canonical">` on public HTML pages.
   - Sitemap URLs already resolve to matching canonicals, including `https://www.rovirapropertymanagement.com/` for the homepage and `https://www.rovirapropertymanagement.com/miami-property-management` for `/miami-property-management/index.html`.
   - Redirect aliases keep canonicals pointed at the destination URL so UTM-tagged Google Business Profile visits consolidate on the preferred address.
   - Added a canonical on the new weekly post.

2. Homepage structured data
   - Added JSON-LD for RealEstateAgent, Organization, and WebSite on `site/index.html`.
   - NAP used from the published site: Rovira Property Management, (786) 758-3100, info@rovirapm.com, https://www.rovirapropertymanagement.com/.
   - Street address included because the site footer lists 12394 SW 82nd Ave, Pinecrest, FL 33156.
   - Service area set to Miami-Dade and South Florida, plus the cities already named on the homepage.

3. Title, meta, and internal-link updates
   - `site/index.html`: rewrote the title and meta description, fixed the homepage meta typo, and added body links to `/pricing` (Free Rental Analysis) and `/contact`.
   - `site/miami-property-management/index.html`: shortened the title, fixed the double space, rewrote the meta description, and added Free Rental Analysis and contact links.
   - `site/north-miami-property-management/index.html`: shortened the title, rewrote the meta description, and added Free Rental Analysis and contact links.
   - `site/miami-gardens-property-management/index.html`: shortened the title, rewrote the meta description, and added Free Rental Analysis and contact links.
   - `site/north-miami-beach-property-management/index.html`: shortened the title, rewrote the meta description, and added Free Rental Analysis and contact links.
   - `site/blog/understanding-the-three-main-types-of-property-management/index.html`: replaced the truncated meta description, tightened the title, and added Free Rental Analysis and contact links.
   - `site/blog/10-questions-to-ask-while-interviewing-a-property-manager/index.html`: rewrote the title and meta description for Miami intent and added Free Rental Analysis and contact links.
   - `site/blog/index.html`: expanded the meta description to about 150 characters focused on Miami and South Florida landlord guides, and added Free Rental Analysis and contact links.

4. New weekly blog post
   - Published `site/blog/2027-miami-dade-landlord-compliance-and-rental-prep-checklist/index.html`.
   - Title: 2027 Miami-Dade Landlord Compliance & Rental Prep Checklist.
   - Added BlogPosting JSON-LD and a canonical tag.
   - Covered insurance and flood-coverage review, preventative AC/HVAC maintenance, lease renewal and rent-comp timing, Florida notice and screening compliance, and year-end accounting prep.
   - Linked to `/miami-property-management`, `/north-miami-property-management`, `/miami-gardens-property-management`, `/maintenance-services`, `/pricing`, and `/contact`.
   - Added the post at the top of `site/blog/index.html` and added the URL to `site/sitemap.xml`. Sitemap URL count is now 136.

5. Tracking and forms
   - Left (786) 758-3100, G-8JF20CE9X1, and `site/assets/forms.js` in place on public pages.

### Competitor takeaways

- Alenley: The homepage leads with a flat monthly fee and an instant free rental analysis form. Owners see a price and a rent opinion before they talk to anyone. Rovira already offers a Free Rental Analysis on `/pricing`; this week we pointed high-impression pages at that offer instead of leaving it only in the nav.
- TrustHome: The pricing page uses a three-tier matrix (Basic, Complete, Premium) so owners can compare placement-only, full management, and added protection in one table. A later Rovira pricing pass should make package differences easier to scan without copying another firm's fee structure.
- Evernest: The homepage uses large trust counters (properties managed, markets served, homeowners represented) plus guarantee blocks. Rovira already has reviews and local service-area pages; next week can add clearer proof points near the Free Rental Analysis CTA if the numbers can be published accurately.

### Next-week priorities

1. Recheck GSC CTR on the eight rewritten URLs after Google recrawls the new titles and descriptions.
2. Watch GA4 for `generate_lead`, `click_to_call`, and `email_click` now that Free Rental Analysis and contact links sit in page bodies.
3. Add FAQ or HowTo markup only where the visible copy already answers the query.
4. Review `/pricing` layout against the competitor patterns above and keep the Free Rental Analysis form above the fold.
5. Confirm Search Console accepts the updated sitemap with the new blog URL and still reports 0 errors.
6. Publish the next weekly landlord post and keep internal links pointed at the location pages that still have impressions and no clicks.

## Week 2 audit (2026-12-30)

Reporting windows: current Dec 23-29, 2026; prior Dec 16-22, 2026; 28 days Dec 2-29, 2026. Search Console includes fresh, preliminary data. GA4 tracking started Dec 22, so the prior GA4 window contains only Dec 22.

### GA4

| Metric | Current | Prior | 28 days |
| --- | --- | --- | --- |
| Sessions | 199 | 20 | 219 |
| Users | 187 | 18 | 202 |
| Organic Search sessions | 17 | 0 | 17 |
| Pageviews | 231 | 43 | 274 |
| Engagement rate | 19.6% | 40.0% | 21.5% |

Leads, current vs prior: generate_lead 1 vs 0; click_to_call 0 vs 0; email_click 0 vs 0; apply_online_click 4 vs 2; lead_cta_click 12 vs 1.
- generate_lead: 1 on /contact/, direct.
- apply_online_click: 4 on /, direct (prior 2 on /, direct).
- lead_cta_click: 7 direct on /; 5 organic (3 on /, 1 on /miami-property-management/, 1 on /tenants/). Prior: 1 direct on /.
- form_name is sent by forms.js but is not registered as a GA4 custom dimension, so form type could not be reported.
- Direct traffic was 181 of 199 sessions. Visitors came from the United States (93 sessions), China (27), Singapore (16), and other countries.

### Google Search Console

| Window | Clicks | Impressions | CTR | Average position |
| --- | --- | --- | --- | --- |
| Current | 10 | 1,052 | 0.95% | 21.2 |
| Prior | 8 | 849 | 0.94% | 21.3 |
| 28 days | 41 | 4,127 | 0.99% | 20.2 |
| Previous 28 days (Nov 4-Dec 1) | 27 | 3,141 | 0.86% | 16.0 |

Top current queries by impressions: miami gardens property management (50, position 18.3), property management miami (32, 39.2), north miami beach property management (23, 13.3), questions to ask a property manager (22, 24.8), property management companies miami (21, 33.8), property management fees miami (20, 10.9), rovira property management (19, 3 clicks, 2.6).

High-impression, low-CTR pages, current week: / (307 impressions, 3 clicks), /north-miami-property-management (186, 0), background-check article (65, 0), 10-questions article (64, 0), /miami-gardens-property-management (55, 0), self-managing vs professional management (33 impressions at the old URL, 0).

Indexing: sitemap had 136 URLs, 0 errors, 0 warnings. Homepage, old North Miami URL, and Week 1 post are indexed. Several trailing-slash URLs (North Miami, Miami Gardens, North Miami Beach, pricing, background-check article) were last crawled before the Dec 27-28 canonical change and are recorded as alternates of the old non-slash URLs. Search Console access provides URL Inspection samples, not a sitewide coverage report.

Crawl: 136/136 sitemap URLs returned 200; all 175 crawled URLs and assets returned 200 with no broken internal links. Canonicals match the sitemap. /submit-maintenance-request/ had no meta description. Legacy 404s found through Search Console and GA4 are redirected in this release. Mobile check at 390px: no horizontal page scrolling; the black phone number on the dark red top bar has low contrast.

### Changes in this release

1. Added 20 noindex static redirect pages for legacy 404s. Each page uses a meta refresh, a canonical pointed at the destination, `location.replace`, a visible fallback link, the published phone number, GA4, and `forms.js`. Redirects stay out of `sitemap.xml`. Paths covered: `/blog/author/rovira-properties-group/`, the two old root blog URLs, `/resources/videos/`, `/resources/index.html`, the six `/areas-we-serve/` city aliases, the Miami about/contact/team aliases, and the `/2017/11/08/` and `/2023/12/14/` date archives.
2. Rewrote titles and meta descriptions on the background-check article, the self-managing article, the AC article, `/pricing/`, `/contact/`, `/accounting/`, and `/tenant-screening/`. Matching Open Graph and Twitter tags were updated on the three blog articles. Contact Open Graph tags were left unchanged because they did not duplicate the old title or meta description. Pricing, accounting, and tenant screening did not have duplicate Open Graph or Twitter tags to update.
3. Added FAQPage JSON-LD to the background-check and self-managing articles, matching the visible questions and answers already on those pages. No new FAQ blocks were added to those articles.
4. Expanded `/north-miami-property-management/`, `/north-miami-beach-property-management/`, and `/miami-gardens-property-management/` with local owner guidance, three visible FAQs each, FAQPage JSON-LD, and Service JSON-LD that references the existing homepage business `@id`. Current titles and meta descriptions were kept. Added Service JSON-LD to `/miami-property-management/` as well.
5. Added in-article links and a Free Rental Analysis call-to-action on the background-check article, plus the requested in-body links on the self-managing article, the AC article, `/pricing/`, `/miami-property-management/`, and the two existing condo articles.
6. Added a meta description to `/submit-maintenance-request/`. Changed the dark red top-bar phone color from black to white, including hover and focus, without changing the number or other header branding.
7. Published `/blog/renting-out-a-miami-condo-association-approval-checklist/` using the Week 1 post as the template. The post includes BlogPosting and FAQPage JSON-LD, cites Florida Statutes 718.112(2)(k) from the official statute page without quoting a fee amount, and links to the requested service and conversion pages. Added the post first on the blog index and added the trailing-slash URL to `sitemap.xml`. Sitemap URL count is now 137. The sitemap does not use lastmod, so lastmod was not added.
8. Left trailing-slash canonicals, FormSubmit `_template` basic, vendor HireAnyPro notices, form configuration, lead tracking, `(786) 758-3100`, and GA4 `G-8JF20CE9X1` unchanged.

This pull request does not deploy the site or submit the sitemap.

### Competitor takeaways

- Nadlan Management (Miami): separates owners, lenders, renters, and current residents on the homepage, offers distinct pages for condo rentals and switching managers, publishes local rent reports, and answers common contract questions in a side-by-side table.
- 24PropertyManagement.com (Orlando): puts a two-step rental analysis at the top, starting with the property address and then asking for contact details, and states what happens next.
- Roofstock (national; mynd.co now shows Roofstock): offers free investor tools such as rental return, cap rate, and eviction calculators that lead owners toward management.

Proposed upgrades (not built):
1. Add an address-first, two-step Free Rental Analysis block to both homepages (inspired by 24PropertyManagement.com). On a 390px mobile screen, both homepages show the first Free Rental Analysis link about 2,000px down. Expected impact: more rental analysis submissions.
2. Create a "Switching Property Managers" page and a dedicated condo-owner section explaining the handover process (inspired by Nadlan Management). Expected impact: capture owners who are comparing managers and already have a rental.
3. Add a self-managing vs. professional management cost calculator to the pricing pages (inspired by Roofstock's investor calculators). Expected impact: turn readers of the cost-comparison content into owner leads.

### Next-week priorities

1. Recheck indexing after Google recrawls the trailing-slash canonicals, especially North Miami, Miami Gardens, and North Miami Beach.
2. Measure CTR on this week's updated title and description pages, and pricing impressions for Miami fee queries.
3. Consider registering form_name as a GA4 event-scoped custom dimension and review low-engagement direct traffic.
4. Continue cleaning up duplicate H1s and missing image alt text on older blog posts.
5. Publish the next weekly landlord post and review the competitor proposals above.
