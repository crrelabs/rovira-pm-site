#!/usr/bin/env python3
"""Mirror the live Rovira site HTML/CSS, removing PMW backend calls and stock photos."""

import os
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

from bs4 import BeautifulSoup, Comment
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from launch_fixes import DEAD_LINKS, apply_launch_fixes, rewrite_html

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site"
SRC_IMG = ROOT / "src" / "img"
MIRROR = Path("/tmp/mirror")
ORIGIN = "https://www.rovirapropertymanagement.com"
SKIP = {"/test", "/pw-test"}
MAINT = "https://rovirapm.managebuilding.com/Resident/portal/requests/new/maintenance-request?fromDashboard=true"
RENTALS = "https://rentengine.io/listings?accounts=a7d5d555-bf06-4653-bc96-1dca0d178a78&embed=true&utm_source=website_widget"

OWNED = (
    ("carlos-rovira", "img/team/carlos-rovira.webp"),
    ("isabel-rovira", "img/team/isabel-rovira.webp"),
    ("jennifer-lawson", "img/team/jennifer-lawson.webp"),
    ("joclynn-feito", "img/team/joclynn-feito.webp"),
    ("cecelia", "img/team/cecelia-columbro.webp"),
    ("rovira-logo", "img/mark.png"),
    ("logo.webp", "img/logo.webp"),
    ("favicon", "img/favicon.png"),
)


def prefix_for(path):
    if path in ("/", ""):
        return ""
    return "../" * len([p for p in path.strip("/").split("/") if p])


def local_href(page, target):
    if target in ("", "/"):
        return prefix_for(page) + "index.html"
    return prefix_for(page) + target.strip("/") + "/"


def category(blob):
    blob = blob.lower()
    rules = [
        ("banner-1", "img/photos/hero-living.webp"),
        ("hero", "img/photos/hero-living.webp"),
        ("hurricane", "img/photos/house-exterior.webp"),
        ("key", "img/photos/keys.webp"),
        ("lock", "img/photos/keys.webp"),
        ("maintenance", "img/photos/tools.webp"),
        ("tool", "img/photos/tools.webp"),
        ("lease", "img/photos/documents.webp"),
        ("document", "img/photos/documents.webp"),
        ("law", "img/photos/documents.webp"),
        ("condo", "img/photos/apartment.webp"),
        ("apartment", "img/photos/apartment.webp"),
        ("tenant", "img/photos/apartment.webp"),
        ("kitchen", "img/photos/kitchen.webp"),
        ("beach", "img/photos/palms.webp"),
        ("palm", "img/photos/palms.webp"),
        ("ocean", "img/photos/beach.webp"),
        ("account", "img/photos/desk-laptop.webp"),
        ("laptop", "img/photos/desk-laptop.webp"),
    ]
    for needle, key in rules:
        if needle in blob:
            return key
    return "img/photos/house-exterior.webp"


def map_image(src, page):
    if not src or src.startswith("data:"):
        return src
    raw = unquote(src)
    low = raw.lower()
    name = os.path.basename(urlparse(raw).path).lower()
    for needle, key in OWNED:
        if needle in name or needle in low:
            return prefix_for(page) + key
    if "logo" in name:
        return prefix_for(page) + "img/logo.webp"
    if "social-sharing" in name or "social-sharing" in low:
        return prefix_for(page) + "img/og.webp"
    key = category(f"{page} {raw}")
    return prefix_for(page) + key


def rewrite_url(url, page):
    if not url:
        return url
    raw = url.strip()
    if "propertymeld.com" in raw.lower():
        return MAINT
    path = raw
    for host in (ORIGIN, "https://rovirapropertymanagement.com", "http://www.rovirapropertymanagement.com"):
        if path.startswith(host):
            path = path[len(host):] or "/"
            break
    if path.startswith("/images/") or path.startswith("/img/"):
        return map_image(path, page)
    if not path.startswith("/"):
        return raw
    frag = ""
    if "#" in path:
        path, frag = path.split("#", 1)
        frag = "#" + frag
    path = path.split("?")[0]
    clean = path.rstrip("/") or "/"
    if clean in SKIP:
        return local_href(page, "/")
    if clean in ("/", "/index"):
        return local_href(page, "/") + frag
    if clean in DEAD_LINKS:
        return local_href(page, DEAD_LINKS[clean]) + frag
    return local_href(page, clean) + frag


def strip_emoji(text):
    return "".join(ch for ch in text if ord(ch) < 0x2300 or ch in "–—’“”…★")


def sitemap_paths():
    import urllib.request
    req = urllib.request.Request(ORIGIN + "/sitemap.xml", headers={"User-Agent": "Mozilla/5.0"})
    text = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")
    paths = []
    for loc in re.findall(r"<loc>\s*(.*?)\s*</loc>", text):
        path = urlparse(loc).path.rstrip("/") or "/"
        if path == "/index":
            path = "/"
        if path not in SKIP and path not in paths:
            paths.append(path)
    if "/" not in paths:
        paths.insert(0, "/")
    return paths


def render_all(paths):
    rendered = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        for path in paths:
            url = ORIGIN + ("/" if path == "/" else path)
            last = None
            for _ in range(2):
                try:
                    page.goto(url, wait_until="networkidle", timeout=60000)
                    page.wait_for_timeout(1200)
                    rendered[path] = page.content()
                    last = None
                    break
                except Exception as exc:  # noqa: BLE001
                    last = exc
            if last:
                raise RuntimeError(f"{path}: {last}")
            print("rendered", path, flush=True)
        browser.close()
    return rendered


def clean(html, path):
    soup = BeautifulSoup(html, "lxml")
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()
    for tag in soup.find_all(["script", "noscript"]):
        src = tag.get("src") or ""
        text = tag.string or ""
        drop = (
            tag.name == "noscript"
            or "ion-app" in src
            or "recaptcha" in src
            or "googletagmanager" in src
            or "google-analytics" in src
            or "G-XXXXXXXXXX" in text
            or "GTM-" in text
            or "html5shiv" in src
            or "respond.min" in src
            or "svg4everybody" in src
            or "object-fit-images" in src
            or "ie11CustomProperties" in src
        )
        if drop:
            tag.decompose()
    for link in soup.find_all("link"):
        href = link.get("href") or ""
        if "ion-app.min.css" in href:
            link["href"] = prefix_for(path) + "css/ion-app.min.css"
        elif "bootstrap" in href and href.endswith(".css") or "bootstrap" in href and ".css" in href:
            link["href"] = prefix_for(path) + "css/bootstrap.min.css"
        elif "animate" in href:
            link["href"] = prefix_for(path) + "css/animate-v2.min.css"
        elif "styles.css" in href:
            link["href"] = prefix_for(path) + "css/styles.css"
        elif "favicon" in href:
            link["href"] = prefix_for(path) + "img/favicon.png"
        elif href.startswith("/") or ORIGIN in href:
            link["href"] = rewrite_url(href, path)
    for tag in soup.find_all(True):
        if tag.has_attr("data-src") and tag.name in ("img", "iframe", "source"):
            if not tag.get("src"):
                tag["src"] = tag["data-src"]
        if tag.name == "img":
            src = tag.get("src") or tag.get("data-src") or ""
            tag["src"] = map_image(src, path)
            if tag.has_attr("srcset"):
                del tag["srcset"]
            if tag.has_attr("data-src"):
                del tag["data-src"]
        if tag.name == "object" and tag.get("data"):
            data = tag["data"]
            if "social-sharing" in data or data.startswith("/images/") or data.startswith("/img/"):
                tag["data"] = map_image(data, path)
                tag["type"] = "image/webp"
        if tag.name == "iframe":
            src = tag.get("src") or ""
            if "key=" in src or "maps.googleapis.com" in src:
                tag.decompose()
                continue
        if tag.has_attr("style") and "url(" in tag["style"]:
            tag["style"] = re.sub(
                r"url\((['\"]?)([^)'\"]+)\1\)",
                lambda m: "url('" + map_image(m.group(2), path) + "')" if not m.group(2).startswith("data:") else m.group(0),
                tag["style"],
            )
        if tag.name == "a" and tag.get("href"):
            tag["href"] = rewrite_url(tag["href"], path)
        if tag.name == "form":
            tag["data-rovira-form"] = "1"
            tag["action"] = "#"
            tag["method"] = "post"
    widget = soup.select_one("[data-ion='listing-widget'], #nh-props")
    if widget and path == "/miami-homes-for-rent":
        frame = soup.new_tag("iframe")
        frame["id"] = "rentengine-listings"
        frame["class"] = "rentengine-rentals"
        frame["title"] = "Rovira Property Management rental listings"
        frame["src"] = RENTALS
        frame["style"] = "width:100%;border:0;display:block;min-height:900px"
        frame["loading"] = "lazy"
        script = soup.new_tag("script")
        script.string = (
            'window.addEventListener("message", function (e) {'
            'if (e.origin !== "https://rentengine.io") return;'
            'if (e.data && e.data.type === "IFRAME_HEIGHT_UPDATE" && e.data.height) {'
            'var el = document.getElementById("rentengine-listings");'
            "if (!el) return;"
            'el.style.height = Math.max(e.data.height, 600) + "px";'
            'if (e.data.scrollToTop) el.scrollIntoView({ behavior: "smooth" });'
            "}});"
        )
        widget.replace_with(frame)
        frame.insert_after(script)
    # local runtime scripts
    body = soup.body
    if body:
        for src in ("js/jquery.min.js", "js/bootstrap.bundle.min.js", "js/master-v3.js", "assets/config.js", "assets/forms.js"):
            script = soup.new_tag("script", src=prefix_for(path) + src)
            body.append(script)
    html_out = str(soup)
    html_out = re.sub(
        r'Property Manager Website powered by\s*<a href="https?://(?:www\.)?propertymanagerwebsites\.com/?">PMW</a>',
        'Website by <a href="https://crrelabs.com/">CRRE Labs LLC</a>',
        html_out,
        flags=re.I,
    )
    html_out = html_out.replace("(888) 669-0096", "(786) 758-3100").replace("888-669-0096", "786-758-3100")
    html_out = html_out.replace("tel:+18886690096", "tel:+17867583100").replace("tel:+1-888-669-0096", "tel:+1-786-758-3100")
    html_out = rewrite_html(html_out, path)
    return strip_emoji(html_out)


def replace_team(our_html, about_html):
    our = BeautifulSoup(our_html, "lxml")
    about = BeautifulSoup(about_html, "lxml")
    src_team = about.select_one(".team")
    dst_team = our.select_one(".team")
    if src_team and dst_team:
        dst_team.replace_with(BeautifulSoup(str(src_team), "lxml").select_one(".team"))
    # drop leftover sample contact lines if the sample cards remain outside .team
    text = str(our)
    if "Jane Smith" in text or "John Doe" in text:
        raise SystemExit("sample team text still present")
    return str(our)


def write_page(path, html):
    dest = OUT / "index.html" if path == "/" else OUT / path.strip("/") / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")


def copy_assets():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(SRC_IMG, OUT / "img")
    (OUT / "css").mkdir()
    (OUT / "js").mkdir()
    (OUT / "assets").mkdir()
    for name in ("ion-app.min.css", "bootstrap.min.css", "animate-v2.min.css", "styles.css"):
        shutil.copy(MIRROR / "css" / name, OUT / "css" / name)
    css = (OUT / "css" / "styles.css").read_text(encoding="utf-8", errors="replace")
    css = css.replace("/images/banner-1-sm.webp", "../img/photos/hero-living.webp")
    css = css.replace("/images/guarantee-badge.webp", "../img/logo.webp")
    (OUT / "css" / "styles.css").write_text(css, encoding="utf-8")
    for name in ("jquery.min.js", "bootstrap.bundle.min.js", "master-v3.js"):
        shutil.copy(MIRROR / "js" / name, OUT / "js" / name)
    shutil.copy(ROOT / "src" / "config.js", OUT / "assets" / "config.js")
    forms_src = ROOT / "src" / "forms.js"
    if forms_src.exists():
        shutil.copy(forms_src, OUT / "assets" / "forms.js")
    else:
        (OUT / "assets" / "forms.js").write_text(FORMS_JS, encoding="utf-8")
    (OUT / "favicon.png").write_bytes((SRC_IMG / "favicon.png").read_bytes())
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    (OUT / "css" / "mirror.css").write_text(
        ".rentengine-rentals{width:100%;min-height:900px;border:0;display:block;background:#fff;}\n",
        encoding="utf-8",
    )


FORMS_JS = r"""
(function () {
  document.querySelectorAll("form[data-rovira-form]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var trap = form.querySelector("[name='middle_name'], [name='company_website']");
      if (trap && trap.value) return;
      var address = form.querySelector("[name='propertyAddress']");
      if (address && !form.querySelector("[name='contactEmail'], [name='email']")) {
        var next = form.getAttribute("data-next") || "";
        window.location.href = next + (next.indexOf("?") >= 0 ? "&" : "?") + "propertyAddress=" + encodeURIComponent(address.value);
        return;
      }
      var endpoint = window.FORM_ENDPOINT || "";
      var note = form.querySelector(".ion-form-messages, .form-status");
      if (!endpoint || /example\.com|placeholder/i.test(endpoint)) {
        if (!note) {
          note = document.createElement("p");
          note.className = "form-status";
          form.appendChild(note);
        }
        note.textContent = "The form endpoint is not configured.";
        return;
      }
      fetch(endpoint, { method: "POST", body: new FormData(form) }).catch(function () {});
    });
  });
})();
"""


def main():
    paths = sitemap_paths()
    print("paths", len(paths), flush=True)
    rendered = render_all(paths)
    copy_assets()
    cleaned = {}
    for path, html in rendered.items():
        cleaned[path] = clean(html, path)
    if "/our-team" in cleaned and "/about" in cleaned:
        cleaned["/our-team"] = replace_team(cleaned["/our-team"], cleaned["/about"])
    for path, html in cleaned.items():
        # add mirror css
        html = html.replace("</head>", '<link rel="stylesheet" href="' + prefix_for(path) + 'css/mirror.css"></head>', 1)
        write_page(path, html)
    # sitemap + robots
    rows = []
    for path in paths:
        if path in ("/success", "/amp-success", "/services-step-2"):
            continue
        loc = ORIGIN + ("/" if path == "/" else path.rstrip("/") + "/")
        rows.append(f"<url><loc>{loc}</loc></url>")
    (OUT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows) + "\n</urlset>\n",
        encoding="utf-8",
    )
    (OUT / "robots.txt").write_text(
        "User-agent: *\nDisallow: /services-step-2\nDisallow: /success\nDisallow: /amp-success\n"
        f"Sitemap: {ORIGIN}/sitemap.xml\n",
        encoding="utf-8",
    )
    (OUT / "index" / "index.html").parent.mkdir(parents=True, exist_ok=True)
    (OUT / "index" / "index.html").write_text(
        f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><link rel="canonical" href="{ORIGIN}/">'
        f'<meta http-equiv="refresh" content="0; url=../"><title>Rovira Property Management</title></head>'
        f'<body><p><a href="../">Rovira Property Management</a></p></body></html>',
        encoding="utf-8",
    )
    apply_launch_fixes(OUT)
    print("wrote", len(cleaned), "pages")


if __name__ == "__main__":
    main()
