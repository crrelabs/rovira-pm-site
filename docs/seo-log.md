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
