#!/usr/bin/env python3
"""Launch-readiness fixes that must survive a site rebuild."""

import os
import re
import struct
import zlib
from pathlib import Path
from urllib.parse import urlparse, urlunparse

ORIGIN = "https://www.rovirapropertymanagement.com"
CNAME = "www.rovirapropertymanagement.com"
PREVIEW_IMAGE = "https://crrelabs.github.io/rovira-pm-site/img/photos/hero-living.webp"
LIVE_IMAGE = ORIGIN + "/img/photos/hero-living.webp"

# Old paths that 404 on the live site. Internal links should use the destination.
DEAD_LINKS = {
    "/sellers": "/owners",
    "/buyers": "/blog/what-should-first-time-buyers-look-for-in-miami-investment-properties",
    "/closing": "/contact",
    "/miami-homes-for-sale": "/contact",
    "/choosing-an-agent": "/agents",
    "/starting-your-search": "/miami-homes-for-rent",
    "/inspections-and-appraisals": "/contact",
}

GA = """<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-8JF20CE9X1"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-8JF20CE9X1');
</script>"""

NOT_FOUND = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Page not found | Rovira Property Management</title>
  <link rel="stylesheet" href="css/styles.css">
<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-8JF20CE9X1"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());
  gtag('config', 'G-8JF20CE9X1');
</script>
</head>
<body>
  <main class="container" style="padding:80px 20px;text-align:center">
    <h1>Page not found</h1>
    <p><a href="index.html">Back to Rovira Property Management</a></p>
  </main>
  <script src="assets/config.js"></script>
  <script src="assets/forms.js"></script>
</body>
</html>
"""


def prefix_for(path):
    if path in ("/", ""):
        return ""
    return "../" * len([part for part in path.strip("/").split("/") if part])


def local_href(page, target):
    if target in ("", "/"):
        return prefix_for(page) + "index.html"
    return prefix_for(page) + target.strip("/") + "/"


def trailing_slash_url(url):
    """Return the GitHub Pages URL that serves HTTP 200 for this site page."""
    if not url:
        return url
    parsed = urlparse(url)
    host = (parsed.netloc or "").lower()
    if parsed.scheme not in ("http", "https") or host not in (
        "www.rovirapropertymanagement.com",
        "rovirapropertymanagement.com",
    ):
        return url
    path = parsed.path or ""
    if path in ("", "/"):
        new_path = "/"
    else:
        last = path.rstrip("/").rsplit("/", 1)[-1]
        if "." in last:
            new_path = path
        elif path.endswith("/"):
            new_path = path
        else:
            new_path = path + "/"
    return urlunparse(("https", "www.rovirapropertymanagement.com", new_path, "", parsed.query, parsed.fragment))


def canonical_for(path):
    if path in ("", "/"):
        return ORIGIN + "/"
    clean = path if str(path).startswith("/") else "/" + str(path)
    last = clean.rstrip("/").rsplit("/", 1)[-1]
    if "." in last:
        return ORIGIN + clean
    return ORIGIN + clean.rstrip("/") + "/"


CANONICAL_HREF_FIRST_RE = re.compile(
    r'(<link\b[^>]*\bhref=["\'])([^"\']+)(["\'][^>]*\brel=["\']canonical["\'])',
    re.I,
)
CANONICAL_REL_FIRST_RE = re.compile(
    r'(<link\b[^>]*\brel=["\']canonical["\'][^>]*\bhref=["\'])([^"\']+)(["\'])',
    re.I,
)
OG_TWITTER_CONTENT_FIRST_RE = re.compile(
    r'(<meta\b[^>]*\bcontent=["\'])([^"\']+)(["\'][^>]*\b(?:property|name)=["\'](?:og:url|twitter:url)["\'])',
    re.I,
)
OG_TWITTER_PROP_FIRST_RE = re.compile(
    r'(<meta\b[^>]*\b(?:property|name)=["\'](?:og:url|twitter:url)["\'][^>]*\bcontent=["\'])([^"\']+)(["\'])',
    re.I,
)
JSON_LD_PAGE_URL_RE = re.compile(
    r'("(?:url|mainEntityOfPage)"\s*:\s*")([^"]+)(")'
)


def _replace_attr_url(match):
    return match.group(1) + trailing_slash_url(match.group(2)) + match.group(3)


def normalize_html_urls(html):
    html = CANONICAL_HREF_FIRST_RE.sub(_replace_attr_url, html)
    html = CANONICAL_REL_FIRST_RE.sub(_replace_attr_url, html)
    html = OG_TWITTER_CONTENT_FIRST_RE.sub(_replace_attr_url, html)
    html = OG_TWITTER_PROP_FIRST_RE.sub(_replace_attr_url, html)
    html = JSON_LD_PAGE_URL_RE.sub(_replace_attr_url, html)
    return html


def normalize_sitemap(xml):
    def replace_loc(match):
        return "<loc>" + trailing_slash_url(match.group(1).strip()) + "</loc>"

    return re.sub(r"<loc>\s*(.*?)\s*</loc>", replace_loc, xml)


def redirect_html(src, dest):
    href = local_href(src, dest)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, follow">
<link rel="canonical" href="{canonical_for(dest)}">
<meta http-equiv="refresh" content="0; url={href}">
<title>Rovira Property Management</title>
{GA}
</head>
<body>
<p><a href="{href}">Continue to Rovira Property Management</a></p>
<script src="{prefix_for(src)}assets/config.js"></script>
<script src="{prefix_for(src)}assets/forms.js"></script>
</body>
</html>
"""


def _png(path, width, height, rgba=(122, 25, 28, 255)):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    red, green, blue, alpha = rgba
    row = b"\x00" + bytes([red, green, blue, alpha]) * width
    raw = row * height
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def _gif(path):
    gif = (
        b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff"
        b"!\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gif)


def write_missing_assets(out):
    _png(out / "css" / "buttons.png", 168, 132)
    _png(out / "images" / "listing" / "close.png", 16, 16)
    _png(out / "images" / "listing" / "next.png", 32, 32)
    _png(out / "images" / "listing" / "prev.png", 32, 32)
    _gif(out / "images" / "listing" / "loading.gif")


def write_redirects(out):
    for src, dest in DEAD_LINKS.items():
        dest_dir = out / src.strip("/")
        dest_dir.mkdir(parents=True, exist_ok=True)
        (dest_dir / "index.html").write_text(redirect_html(src, dest), encoding="utf-8")


def page_path_for(html_file, out):
    rel = html_file.relative_to(out)
    if rel.name == "404.html":
        return "/404.html"
    if rel.name == "index.html":
        if str(rel.parent) == ".":
            return "/"
        return "/" + str(rel.parent).replace(os.sep, "/")
    return "/" + str(rel).replace(os.sep, "/")


def script_prefix(page):
    if page in ("/", "/404.html", ""):
        return ""
    return prefix_for(page)


def stamp_form_names(html, page):
    replacements = (
        ('id="form__services"', "Owner Inquiry"),
        ('id="form__vendor"', "Vendor Contact"),
        ('id="form__agent-referral"', "Agent Referral"),
    )
    for needle, name in replacements:
        html = html.replace(
            f'<form action="#" class="ion-form" data-rovira-form="1" {needle}',
            f'<form action="#" class="ion-form" data-rovira-form="1" data-form-name="{name}" {needle}',
        )
    contact_name = "Owners Contact" if page.rstrip("/") == "/owners" else "Renter Contact"
    html = html.replace(
        '<form action="#" class="ion-form" data-rovira-form="1" id="form__contact"',
        f'<form action="#" class="ion-form" data-rovira-form="1" data-form-name="{contact_name}" id="form__contact"',
    )
    if 'data-name="mortgage-calculator"' in html:
        html = html.replace(
            '<form action="#" data-rovira-form="1" method="post">',
            '<form action="#" data-rovira-form="1" data-form-name="Mortgage Calculator" method="post">',
        )
    html = html.replace(
        '<form action="#" data-rovira-form="1" method="post">\n<div class="tipue_search_group">',
        '<form action="#" data-form-name="Blog Search" method="post">\n<div class="tipue_search_group">',
    )
    return html


def ensure_tracking(html, page):
    prefix = script_prefix(page)
    if "G-8JF20CE9X1" not in html and "</head>" in html:
        html = html.replace("</head>", GA + "\n</head>", 1)
    snippets = []
    if "assets/config.js" not in html:
        snippets.append(f'<script src="{prefix}assets/config.js"></script>')
    if "assets/forms.js" not in html:
        snippets.append(f'<script src="{prefix}assets/forms.js"></script>')
    if snippets and "</body>" in html:
        html = html.replace("</body>", "".join(snippets) + "</body>", 1)
    return html


VENDOR_NOTICE = (
    '<aside class="vendor-pro-notice" role="note">'
    '<p class="vendor-pro-notice__title">Vendor notice</p>'
    "<p>Rovira Property Management only works with Pro members of "
    '<a href="https://hireanypro.com/" rel="noopener noreferrer" target="_blank">HireAnyPro</a>. '
    "Please review this before you submit a vendor inquiry.</p>"
    "</aside>"
)
VENDOR_PANEL = 'id="vendor-contact-form" role="tabpanel">'


def stamp_vendor_notice(html):
    if VENDOR_PANEL not in html or "vendor-pro-notice" in html:
        return html
    return html.replace(VENDOR_PANEL, VENDOR_PANEL + VENDOR_NOTICE, 1)


def rewrite_html(html, page):
    html = html.replace(PREVIEW_IMAGE, LIVE_IMAGE)
    if 'data="/images/social-sharing.jpg"' in html:
        html = html.replace(
            'data="/images/social-sharing.jpg"',
            f'data="{prefix_for(page)}img/og.webp"',
        )
        html = html.replace('type="image/jpg"', 'type="image/webp"')
    html = stamp_form_names(html, page)
    html = stamp_vendor_notice(html)
    html = ensure_tracking(html, page)
    html = normalize_html_urls(html)
    return html


def apply_html_fixes(out):
    for html_file in out.rglob("*.html"):
        page = page_path_for(html_file, out)
        original = html_file.read_text(encoding="utf-8")
        updated = rewrite_html(original, page)
        if updated != original:
            html_file.write_text(updated, encoding="utf-8")


VENDOR_NOTICE_CSS = """
.vendor-pro-notice {
  margin: 0 0 18px;
  padding: 14px 16px 12px;
  background: var(--pale-rose, #eed9da);
  border-left: 4px solid var(--primary, #7a191c);
  border-radius: 12px;
  color: var(--secondary, #450d10);
}
.form-swap .vendor-pro-notice__title,
.vendor-pro-notice__title {
  margin: 0 0 6px;
  font-family: var(--secondary-font, "Nunito", sans-serif);
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--primary, #7a191c);
}
.form-swap .vendor-pro-notice p,
.vendor-pro-notice p {
  margin: 0;
  font-size: 15px;
  font-weight: 500;
  line-height: 1.5;
  color: inherit;
}
.form-swap .vendor-pro-notice .vendor-pro-notice__title {
  margin: 0 0 6px;
  font-weight: 700;
  color: var(--primary, #7a191c);
}
.form-swap .vendor-pro-notice a,
.vendor-pro-notice a {
  color: var(--primary, #7a191c) !important;
  font-weight: 700;
  text-decoration: underline;
  text-underline-offset: 2px;
}
.form-swap .vendor-pro-notice a:hover,
.form-swap .vendor-pro-notice a:focus-visible,
.vendor-pro-notice a:hover,
.vendor-pro-notice a:focus-visible {
  color: var(--secondary, #450d10) !important;
}
@media (max-width: 599px) {
  .vendor-pro-notice {
    padding: 12px 14px 10px;
    border-radius: 10px;
  }
  .form-swap .vendor-pro-notice p,
  .form-swap .vendor-pro-notice__title,
  .vendor-pro-notice p,
  .vendor-pro-notice__title {
    font-size: 14px;
  }
}
"""


def ensure_vendor_notice_css(out):
    css_path = Path(out) / "css" / "mirror.css"
    if not css_path.exists():
        return
    css = css_path.read_text(encoding="utf-8")
    if ".vendor-pro-notice" in css:
        return
    css_path.write_text(css.rstrip() + "\n" + VENDOR_NOTICE_CSS, encoding="utf-8")


def apply_launch_fixes(out):
    out = Path(out)
    root = out.parent
    src_forms = root / "src" / "forms.js"
    dest_forms = out / "assets" / "forms.js"
    dest_forms.parent.mkdir(parents=True, exist_ok=True)
    if src_forms.exists():
        dest_forms.write_text(src_forms.read_text(encoding="utf-8"), encoding="utf-8")
    (out / "CNAME").write_text(CNAME + "\n", encoding="utf-8")
    write_missing_assets(out)
    write_redirects(out)
    apply_html_fixes(out)
    sitemap_path = out / "sitemap.xml"
    if sitemap_path.exists():
        sitemap_path.write_text(normalize_sitemap(sitemap_path.read_text(encoding="utf-8")), encoding="utf-8")
    ensure_vendor_notice_css(out)
    if not (out / "404.html").exists():
        (out / "404.html").write_text(NOT_FOUND, encoding="utf-8")
    else:
        html = (out / "404.html").read_text(encoding="utf-8")
        (out / "404.html").write_text(ensure_tracking(html, "/404.html"), encoding="utf-8")
    index_alias = out / "index" / "index.html"
    if index_alias.exists():
        html = index_alias.read_text(encoding="utf-8")
        index_alias.write_text(ensure_tracking(html, "/index"), encoding="utf-8")
    if not (out / ".nojekyll").exists():
        (out / ".nojekyll").write_text("", encoding="utf-8")
