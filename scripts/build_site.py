#!/usr/bin/env python3
"""Rebuild rovirapropertymanagement.com as a static site from the live pages."""

import html
import json
import os
import re
import shutil
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

from bs4 import BeautifulSoup, Comment
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from launch_fixes import apply_launch_fixes

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
OUT = ROOT / "site"
CACHE = Path("/tmp/rovira/cache")
UA = "Mozilla/5.0 (compatible; RoviraSiteMigration/1.0)"
ORIGIN = "https://www.rovirapropertymanagement.com"
PREVIEW = "https://crrelabs.github.io/rovira-pm-site"
SITEMAP_URL = ORIGIN + "/sitemap.xml"

SKIP = {"/test", "/pw-test"}
NOINDEX = {"/services-step-2", "/success", "/amp-success"}

OWNER_PORTAL = "https://rovirapm.managebuilding.com/manager/public/authentication/login"
RESIDENT_PORTAL = "https://rovirapm.managebuilding.com/resident/portal/login"
APPLY_URL = "https://rovirapm.managebuilding.com/Resident/rental-application/new"
RENTALS_URL = "https://rentengine.io/listings?accounts=a7d5d555-bf06-4653-bc96-1dca0d178a78&embed=true&utm_source=website_widget"
MAINT_URL = "https://rovirapm.managebuilding.com/Resident/portal/requests/new/maintenance-request?fromDashboard=true"

SMS = (
    "By checking this box, you agree to receive SMS messages from Rovira Property Management "
    "regarding our services. Reply STOP at any time to opt-out of receiving any future messages. "
    "Reply HELP for customer care contact information. Messages and data rates may apply. "
    "Message frequency will vary. Please see our privacy policy for more information"
)

AREAS = [
    ("Miami", "/miami-property-management"),
    ("Miami Beach", "/miami-beach-property-management"),
    ("Miami Gardens", "/miami-gardens-property-management"),
    ("North Miami", "/north-miami-property-management"),
    ("North Miami Beach", "/north-miami-beach-property-management"),
    ("Coral Gables", None),
    ("Doral", None),
    ("Hialeah", None),
    ("Broward", None),
    ("Palm Beach", None),
]
SUBNAV = [
    ("Overview", "/miami-property-management"),
    ("Marketing", "/marketing"),
    ("Tenant Screening", "/tenant-screening"),
    ("Rent Collection", "/rent-collection"),
    ("Maintenance", "/maintenance-services"),
    ("Financial Reporting", "/accounting"),
    ("Eviction Protection", "/eviction"),
    ("Pricing", "/pricing"),
]
STATES = [
    ("AL", "Alabama"), ("AK", "Alaska"), ("AZ", "Arizona"), ("AR", "Arkansas"),
    ("CA", "California"), ("CO", "Colorado"), ("CT", "Connecticut"), ("DE", "Delaware"),
    ("DC", "District of Columbia"), ("FL", "Florida"), ("GA", "Georgia"), ("HI", "Hawaii"),
    ("ID", "Idaho"), ("IL", "Illinois"), ("IN", "Indiana"), ("IA", "Iowa"),
    ("KS", "Kansas"), ("KY", "Kentucky"), ("LA", "Louisiana"), ("ME", "Maine"),
    ("MD", "Maryland"), ("MA", "Massachusetts"), ("MI", "Michigan"), ("MN", "Minnesota"),
    ("MS", "Mississippi"), ("MO", "Missouri"), ("MT", "Montana"), ("NE", "Nebraska"),
    ("NV", "Nevada"), ("NH", "New Hampshire"), ("NJ", "New Jersey"), ("NM", "New Mexico"),
    ("NY", "New York"), ("NC", "North Carolina"), ("ND", "North Dakota"), ("OH", "Ohio"),
    ("OK", "Oklahoma"), ("OR", "Oregon"), ("PA", "Pennsylvania"), ("RI", "Rhode Island"),
    ("SC", "South Carolina"), ("SD", "South Dakota"), ("TN", "Tennessee"), ("TX", "Texas"),
    ("UT", "Utah"), ("VT", "Vermont"), ("VA", "Virginia"), ("WA", "Washington"),
    ("WV", "West Virginia"), ("WI", "Wisconsin"), ("WY", "Wyoming"),
]

# file -> catalog record. Slots are filled during the build.
CATALOG = {
    "img/logo.webp": {
        "kind": "owned",
        "source": ORIGIN + "/images/logo.webp",
        "why": "Company logo used in the live header and footer.",
        "alt": "Rovira Property Management Logo",
    },
    "img/favicon.png": {
        "kind": "owned",
        "source": ORIGIN + "/favicon.png",
        "why": "Site icon. Same R mark as the company logo.",
        "alt": "Rovira Property Management",
    },
    "img/mark.png": {
        "kind": "owned",
        "source": ORIGIN + "/images/people/rovira-logo_1.png",
        "why": "Brand mark. The live About page uses this logo file where Vanessa Oviedo is named. It is not a portrait, so it is not presented as her photo.",
        "alt": "Rovira Property Management logo",
    },
    "img/og.webp": {
        "kind": "owned",
        "source": "Composed in this repo from img/logo.webp plus the live tagline “Less Stress, More Profit”.",
        "why": "Social preview graphic made from the company logo. It is not a photograph of a property.",
        "alt": "Rovira Property Management",
    },
    "img/team/carlos-rovira.webp": {
        "kind": "owned",
        "source": ORIGIN + "/images/people/carlos-rovira.webp",
        "why": "Headshot shown on the live About page beside the Carlos Rovira biography.",
        "alt": "Picture of Carlos Rovira",
    },
    "img/team/isabel-rovira.webp": {
        "kind": "owned",
        "source": ORIGIN + "/images/people/isabel-rovira.webp",
        "why": "Headshot shown on the live About page beside Isabel Rovira.",
        "alt": "Picture of Isabel Rovira",
    },
    "img/team/jennifer-lawson.webp": {
        "kind": "owned",
        "source": ORIGIN + "/images/people/jennifer-lawson.webp",
        "why": "Headshot shown on the live About page beside Jennifer Lawson.",
        "alt": "Picture of Jennifer Lawson",
    },
    "img/team/joclynn-feito.webp": {
        "kind": "owned",
        "source": ORIGIN + "/images/people/joclynn-feito.webp",
        "why": "Headshot shown on the live About page beside Joclynn Feito.",
        "alt": "Picture of Joclynn Feito",
    },
    "img/team/cecelia-columbro.webp": {
        "kind": "owned",
        "source": ORIGIN + "/images/people/Cecelia%20Columbro.webp",
        "why": "Headshot shown on the live About page beside Cecelia Columbro.",
        "alt": "Picture of Cecelia Columbro",
    },
    "img/photos/hero-living.webp": {
        "kind": "ai",
        "prompt": "Photorealistic bright living room, light gray sofa on the right with a mustard waffle-knit throw and patterned pillows, small wood side table on the left, woven basket, hanging plant, line drawing on a warm off-white wall, soft daylight, no people, no text, no logos.",
        "alt": "Bright living room with a light sofa and mustard throw",
        "depicts": "Generic living room. Not a Rovira property.",
    },
    "img/photos/living-room.webp": {
        "kind": "ai",
        "prompt": "Bright airy living room interior with a light gray sofa, linen throw, and a large window, pale walls, soft daylight, no people, no text, no logos.",
        "alt": "Bright living room with a light sofa",
        "depicts": "Generic living room. Not a Rovira property.",
    },
    "img/photos/house-exterior.webp": {
        "kind": "ai",
        "prompt": "Daytime photograph of a generic single-family suburban house with light stucco, a small lawn, and a palm tree, no readable address numbers, no people, no logos, no text.",
        "alt": "Single-story house with a palm tree",
        "depicts": "Generic house exterior. Not a Rovira-managed property.",
    },
    "img/photos/keys.webp": {
        "kind": "ai",
        "prompt": "Close-up of a metal house key and keyring on a light oak table, natural window light, no people, no text, no logos.",
        "alt": "House key on a wooden table",
        "depicts": "Generic keys.",
    },
    "img/photos/tools.webp": {
        "kind": "ai",
        "prompt": "Home maintenance tools, including a wrench, screwdriver, and tape measure, on a clean workbench, no people, no text, no logos.",
        "alt": "Hand tools on a workbench",
        "depicts": "Generic maintenance tools.",
    },
    "img/photos/documents.webp": {
        "kind": "ai",
        "prompt": "Clipboard, black pen, and blank sheets of paper on a white desk, no readable words, no names, no logos, no people.",
        "alt": "Clipboard and pen on a desk",
        "depicts": "Generic paperwork.",
    },
    "img/photos/apartment.webp": {
        "kind": "ai",
        "prompt": "Daytime mid-rise apartment building with balconies and palm landscaping, no readable signs or address numbers, no logos, no text.",
        "alt": "Mid-rise apartment building",
        "depicts": "Generic apartment building. Not a Rovira-managed property.",
    },
    "img/photos/kitchen.webp": {
        "kind": "ai",
        "prompt": "Clean modern kitchen with white cabinets, a wood countertop, and daylight, no people, no text, no logos.",
        "alt": "Kitchen with white cabinets",
        "depicts": "Generic kitchen. Not a Rovira property.",
    },
    "img/photos/desk-laptop.webp": {
        "kind": "stock",
        "source": "https://unsplash.com/photos/yC-Yzbqy7PY",
        "photographer": "Alejandro Escamilla",
        "license": "Unsplash License (commercial use without attribution required)",
        "license_url": "https://unsplash.com/license",
        "via": "https://picsum.photos/id/0",
        "alt": "Laptop on a wooden desk",
        "depicts": "Desk and laptop. Not Rovira staff.",
    },
    "img/photos/coffee.webp": {
        "kind": "stock",
        "source": "https://unsplash.com/photos/ZJsseAxEcqM",
        "photographer": "Justin Leibow",
        "license": "Unsplash License (commercial use without attribution required)",
        "license_url": "https://unsplash.com/license",
        "via": "https://picsum.photos/id/63",
        "alt": "Cup of coffee on a red table",
        "depicts": "Coffee cup. Not Rovira staff or a property.",
    },
    "img/photos/beach.webp": {
        "kind": "stock",
        "source": "https://unsplash.com/photos/QxkBP3A9XmU",
        "photographer": "Rafael Souza",
        "license": "Unsplash License (commercial use without attribution required)",
        "license_url": "https://unsplash.com/license",
        "via": "https://picsum.photos/id/92",
        "alt": "Sandy shoreline",
        "depicts": "Beach. Not a Rovira property.",
    },
    "img/photos/palms.webp": {
        "kind": "stock",
        "source": "https://unsplash.com/photos/t1mqA3V3-7g",
        "photographer": "Florian Klauer",
        "license": "Unsplash License (commercial use without attribution required)",
        "license_url": "https://unsplash.com/license",
        "via": "https://picsum.photos/id/108",
        "alt": "Palm trees along a beach",
        "depicts": "Palm trees and beach. Not a Rovira property.",
    },
    "img/photos/skyline.webp": {
        "kind": "stock",
        "source": "https://unsplash.com/photos/xS_RzdD5CFE",
        "photographer": "Vadim Sherbakov",
        "license": "Unsplash License (commercial use without attribution required)",
        "license_url": "https://unsplash.com/license",
        "via": "https://picsum.photos/id/122",
        "alt": "City skyline at dusk",
        "depicts": "City skyline. Not identified as Miami or a Rovira property.",
    },
    "img/photos/harbor.webp": {
        "kind": "stock",
        "source": "https://unsplash.com/photos/GDvSktiPIQQ",
        "photographer": "Martin Wessely",
        "license": "Unsplash License (commercial use without attribution required)",
        "license_url": "https://unsplash.com/license",
        "via": "https://picsum.photos/id/211",
        "alt": "Boats in a harbor",
        "depicts": "Harbor and boats. Not a Rovira property.",
    },
}

SLOTS = []
KEEP_CLASS = {
    "video", "row", "team", "team-member", "team-member__image", "team-member__content",
    "team-member__name", "team-member__title", "team-member__bio", "btn",
}
KEEP_TAG = {
    "p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "a", "strong", "em", "b",
    "br", "img", "iframe", "table", "thead", "tbody", "tr", "th", "td", "blockquote",
    "div", "span", "section", "header", "figure", "figcaption", "hr", "small", "sup", "sub", "address",
}


def fetch(url, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 400:
        return
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    last = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                dest.write_bytes(response.read())
            return
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(1 + attempt)
    raise RuntimeError(f"failed {url}: {last}")


def load_sitemap():
    dest = CACHE / "sitemap.xml"
    fetch(SITEMAP_URL, dest)
    text = dest.read_text(encoding="utf-8", errors="replace")
    locs = re.findall(r"<loc>\s*(.*?)\s*</loc>", text)
    mods = re.findall(r"<lastmod>\s*(.*?)\s*</lastmod>", text)
    items = []
    for loc, mod in zip(locs, mods):
        path = urlparse(loc).path.rstrip("/") or "/"
        items.append((path, loc, mod))
    return items


def cache_file(path):
    safe = "home" if path == "/" else path.strip("/").replace("/", "__")
    return CACHE / f"{safe}.html"


def download_all(items):
    jobs = []
    paths = []
    for path, loc, _mod in items:
        if path in SKIP or path == "/index":
            continue
        paths.append(path)
        jobs.append((loc, cache_file(path)))
    jobs.append((ORIGIN + "/", cache_file("/")))
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(fetch, url, dest): url for url, dest in jobs}
        for future in as_completed(futures):
            future.result()
    return paths


def prefix(path):
    if path in ("/", ""):
        return ""
    depth = len([part for part in path.strip("/").split("/") if part])
    return "../" * depth


def site_href(from_path, target):
    if target in ("", "/"):
        return prefix(from_path) + "index.html"
    return prefix(from_path) + target.strip("/") + "/"


def asset(from_path, rel):
    return prefix(from_path) + rel


def esc(value):
    return html.escape(value or "", quote=True)


def record(page, role, file_key, display, original=""):
    info = CATALOG[file_key]
    SLOTS.append({
        "page": page,
        "role": role,
        "file": file_key,
        "display": display,
        "depicts": info.get("depicts") or info.get("why") or info.get("alt"),
        "alt": info.get("alt", ""),
        "original": original,
        "kind": info["kind"],
    })


def category_for(blob):
    blob = blob.lower()
    rules = [
        ("hurricane", "img/photos/house-exterior.webp"),
        ("storm", "img/photos/house-exterior.webp"),
        ("squatter", "img/photos/keys.webp"),
        ("evict", "img/photos/keys.webp"),
        ("lock", "img/photos/keys.webp"),
        ("sheriff", "img/photos/keys.webp"),
        ("maintenance", "img/photos/tools.webp"),
        ("repair", "img/photos/tools.webp"),
        ("plumb", "img/photos/tools.webp"),
        ("lease", "img/photos/documents.webp"),
        ("law", "img/photos/documents.webp"),
        ("legal", "img/photos/documents.webp"),
        ("amendment", "img/photos/documents.webp"),
        ("statute", "img/photos/documents.webp"),
        ("deposit", "img/photos/documents.webp"),
        ("tax", "img/photos/documents.webp"),
        ("1031", "img/photos/documents.webp"),
        ("cap rate", "img/photos/documents.webp"),
        ("roi", "img/photos/desk-laptop.webp"),
        ("account", "img/photos/desk-laptop.webp"),
        ("mortgage", "img/photos/desk-laptop.webp"),
        ("condo", "img/photos/apartment.webp"),
        ("screening", "img/photos/apartment.webp"),
        ("tenant", "img/photos/apartment.webp"),
        ("renter", "img/photos/apartment.webp"),
        ("marketing", "img/photos/living-room.webp"),
        ("kitchen", "img/photos/kitchen.webp"),
        ("beach", "img/photos/palms.webp"),
        ("ocean", "img/photos/beach.webp"),
        ("tourism", "img/photos/palms.webp"),
        ("harbor", "img/photos/harbor.webp"),
        ("skyline", "img/photos/skyline.webp"),
        ("consult", "img/photos/coffee.webp"),
        ("coaching", "img/photos/coffee.webp"),
    ]
    for needle, key in rules:
        if needle in blob:
            return key
    return "img/photos/house-exterior.webp"


OWNED_SRC = (
    ("carlos-rovira", "img/team/carlos-rovira.webp"),
    ("isabel-rovira", "img/team/isabel-rovira.webp"),
    ("jennifer-lawson", "img/team/jennifer-lawson.webp"),
    ("joclynn-feito", "img/team/joclynn-feito.webp"),
    ("cecelia", "img/team/cecelia-columbro.webp"),
    ("rovira-logo_1", "img/mark.png"),
    ("placeholder-female", "img/mark.png"),
    ("placeholder-male", "img/mark.png"),
    ("logo.webp", "img/logo.webp"),
    ("favicon", "img/favicon.png"),
)


def choose_image(src, alt, page, role):
    base = unquote(urlparse(src).path).lower()
    name = os.path.basename(base)
    for needle, key in OWNED_SRC:
        if needle in name or needle in base:
            info = CATALOG[key]
            use_alt = info["alt"]
            if key.startswith("img/team/") and alt:
                use_alt = alt
            record(page, role, key, "content image", src)
            return key, use_alt
    if not src or src.startswith("data:"):
        return "", ""
    key = category_for(f"{page} {src} {alt}")
    record(page, role, key, "content image, replaced PMW or stock artwork", src)
    return key, CATALOG[key]["alt"]


KNOWN_PATHS = set()
ALIASES = {
    "/services/property-management": "/miami-property-management",
    "/services/leasing-services": "/marketing",
    "/services/coaching-and-consulting-services": "/coaching-and-consulting",
    "/team/about-us": "/about",
    "/sellers": "/owners",
    "/buyers": "/blog/what-should-first-time-buyers-look-for-in-miami-investment-properties",
    "/closing": "/contact",
    "/miami-homes-for-sale": "/contact",
    "/choosing-an-agent": "/agents",
    "/starting-your-search": "/miami-homes-for-rent",
    "/inspections-and-appraisals": "/contact",
}


def rewrite_href(href, page):
    if not href:
        return href
    raw = href.strip()
    if raw.lower().startswith("javascript:"):
        return "#"
    if "propertymeld.com" in raw.lower():
        return MAINT_URL
    path = raw
    for host in (ORIGIN, "https://rovirapropertymanagement.com", "http://www.rovirapropertymanagement.com"):
        if path.startswith(host):
            path = path[len(host):] or "/"
            break
    if not path.startswith("/"):
        return raw
    frag = ""
    if "#" in path:
        path, frag = path.split("#", 1)
        frag = "#" + frag
    path = path.split("?")[0]
    path = path.rstrip("/") or "/"
    uuid_post = re.match(r"^/blog/[0-9a-fA-F-]{36}/(.+)$", path)
    if uuid_post:
        path = "/blog/" + uuid_post.group(1).strip("/")
    path = ALIASES.get(path, path)
    if path not in KNOWN_PATHS and path.startswith("/blog/"):
        path = "/blog"
    if path not in KNOWN_PATHS and path.startswith("/services/"):
        path = "/miami-property-management"
    if path in SKIP:
        return site_href(page, "/")
    if path in ("", "/"):
        return site_href(page, "/") + frag
    return site_href(page, path) + frag


def mark_tag(soup, kind, label):
    span = soup.new_tag("span")
    span["class"] = ["mark", kind]
    span.string = label
    return span


def clean_tree(node, page, role):
    soup = node if node.name == "[document]" else node
    root_soup = node if isinstance(node, BeautifulSoup) else node
    # BeautifulSoup element .new_tag needs the soup. Find it via parents or pass later.
    for child in list(getattr(node, "children", []) or []):
        if isinstance(child, Comment):
            child.extract()
            continue
        name = getattr(child, "name", None)
        if not name:
            continue
        if name in ("script", "style", "noscript", "form", "footer", "aside"):
            child.decompose()
            continue
        classes = child.get("class") or []
        if "side-content" in classes or child.get("id") in ("areas", "sub-nav", "secondary-banner"):
            child.decompose()
            continue
        if child.get("data-ion") in ("form", "amp", "listing-widget"):
            child.decompose()
            continue
        if "video-wrapper" in classes:
            vid = child.get("data-video-id") or ""
            if re.fullmatch(r"[\w-]{6,}", vid):
                replacement = BeautifulSoup(
                    f'<div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{vid}" '
                    f'title="YouTube video" loading="lazy" allowfullscreen="allowfullscreen"></iframe></div>',
                    "lxml",
                ).div
                child.replace_with(replacement)
            else:
                child.decompose()
            continue
        clean_tree(child, page, role)
        if not getattr(child, "name", None):
            continue
        name = child.name
        classes = " ".join(child.get("class") or [])
        if name == "i":
            parent_soup = child
            builder = BeautifulSoup("", "lxml")
            if "fa-check" in classes and "fa-times" not in classes:
                child.replace_with(mark_tag(builder, "yes", "Included"))
                continue
            if "fa-times" in classes or "fa-xmark" in classes:
                child.replace_with(mark_tag(builder, "no", "Not included"))
                continue
            if not child.get_text(strip=True):
                child.decompose()
                continue
        if name == "button":
            child.decompose()
            continue
        if name == "iframe":
            src = child.get("src") or child.get("data-src") or ""
            if "key=" in src or "maps.googleapis" in src or src.strip() == "":
                child.decompose()
                continue
            if "youtube.com/embed" in src or "youtube-nocookie.com/embed" in src:
                src = src.split("?")[0]
                child["src"] = src.replace("https://www.youtube.com/embed/", "https://www.youtube-nocookie.com/embed/")
                child["loading"] = "lazy"
                child["title"] = child.get("title") or "YouTube video"
                child["allowfullscreen"] = "allowfullscreen"
                wrap = BeautifulSoup("<div class='video'></div>", "lxml").div
                child.wrap(wrap)
            elif "google.com/maps" in src:
                child["loading"] = "lazy"
                child["title"] = child.get("title") or "Map"
            else:
                child.decompose()
                continue
        if name == "img":
            src = child.get("data-src") or child.get("src") or ""
            alt = child.get("alt") or ""
            key, new_alt = choose_image(src, alt, page, role)
            if not key:
                child.decompose()
                continue
            child["src"] = asset(page, key)
            child["alt"] = new_alt
            child["loading"] = "lazy"
        if name == "a" and child.get("href"):
            child["href"] = rewrite_href(child["href"], page)
            if child.get("target") == "_blank":
                child["rel"] = ["noopener", "noreferrer"]
        keep_cls = [item for item in (child.get("class") or []) if item in KEEP_CLASS]
        attrs = {}
        for key in ("href", "src", "alt", "title", "colspan", "rowspan", "loading", "allowfullscreen", "id"):
            if child.has_attr(key):
                attrs[key] = child[key]
        if keep_cls:
            attrs["class"] = keep_cls
        if name == "input":
            child.decompose()
            continue
        child.attrs = attrs
        if name not in KEEP_TAG:
            child.unwrap()


def sanitize(fragment_html, page, role):
    if not fragment_html:
        return ""
    soup = BeautifulSoup(fragment_html, "lxml")
    body = soup.body or soup
    clean_tree(body, page, role)
    parts = []
    for child in body.contents:
        text = str(child).strip()
        if text:
            parts.append(str(child))
    return "\n".join(parts)


def text_of(node):
    return node.get_text(" ", strip=True) if node else ""


def meta_of(soup, path):
    title = soup.title.get_text(strip=True) if soup.title and soup.title.string is None else (soup.title.get_text(strip=True) if soup.title else "")
    if soup.title:
        title = soup.title.get_text(strip=True)
    desc_tag = soup.find("meta", attrs={"name": "description"})
    description = (desc_tag.get("content") or "").strip() if desc_tag else ""
    h1 = soup.find("h1")
    h1_text = text_of(h1)
    canon = soup.find("link", rel="canonical")
    canonical = ""
    if canon and canon.get("href") and "rovirapropertymanagement.com" in canon["href"]:
        canonical = canon["href"].split("?")[0]
        canon_path = urlparse(canonical).path or "/"
        if canon_path in ("", "/"):
            canonical = ORIGIN + "/"
        elif "." not in canon_path.rstrip("/").rsplit("/", 1)[-1]:
            canonical = ORIGIN + canon_path.rstrip("/") + "/"
        else:
            canonical = ORIGIN + canon_path
    else:
        canonical = ORIGIN + "/" if path == "/" else ORIGIN + path.rstrip("/") + "/"
    forms = []
    amp = None
    for node in soup.find_all(attrs={"data-ion": True}):
        kind = node.get("data-ion")
        if kind == "form" and node.get("data-name"):
            forms.append(node.get("data-name"))
        if kind == "amp":
            amp = node.get("data-step") or amp
    # preserve order, unique
    seen = []
    for name in forms:
        if name not in seen:
            seen.append(name)
    videos = []
    for node in soup.select("[data-video-id]"):
        vid = node.get("data-video-id")
        if vid and vid not in [item[0] for item in videos]:
            heading = node.find_previous(["h4", "h3", "h2"])
            videos.append((vid, text_of(heading) or "Video"))
    for frame in soup.find_all("iframe"):
        src = frame.get("src") or frame.get("data-src") or ""
        match = re.search(r"youtube\.com/embed/([\w-]+)", src)
        if match and match.group(1) not in [item[0] for item in videos]:
            videos.append((match.group(1), frame.get("title") or "Video"))
    hero_lead = text_of(soup.select_one(".hero__lead"))
    hero_sub = text_of(soup.select_one(".hero__sub"))
    return {
        "title": title,
        "description": description,
        "h1": h1_text,
        "canonical": canonical,
        "forms": seen,
        "amp": amp,
        "videos": videos[:6],
        "subnav": soup.select_one("#sub-nav") is not None,
        "testimonials": soup.select_one("#pm-testimonials") is not None or soup.select_one("#home-testimonials") is not None,
        "areas": soup.select_one("#areas") is not None,
        "hero_lead": hero_lead,
        "hero_sub": hero_sub,
    }


def content_html(soup, path):
    if path.startswith("/blog/") and soup.select_one("article.blog-post"):
        pieces = []
        featured = soup.select_one(".post-featured")
        if featured:
            for frame in featured.find_all("iframe"):
                pieces.append(str(frame))
        body = soup.select_one(".post-body")
        if body:
            pieces.append(str(body))
        return sanitize("".join(pieces), path, "post body")
    intro = soup.select_one("section.intro .col-lg-7") or soup.select_one("section.intro .col-lg-8")
    if intro:
        return sanitize(str(intro), path, "intro")
    if soup.select_one("#pricing"):
        return sanitize(str(soup.select_one("#pricing")), path, "pricing")
    if soup.select_one("#rentals"):
        return sanitize(str(soup.select_one("#rentals")), path, "listings")
    column = soup.select_one(".body-container .col-lg-8")
    if column:
        return sanitize(str(column), path, "column")
    container = soup.select_one(".body-container")
    if container:
        return sanitize(str(container), path, "body")
    main = soup.find("main")
    if not main:
        return ""
    chunks = []
    for child in main.find_all(recursive=False):
        if child.name in ("script", "style", "footer"):
            continue
        if child.get("id") in ("hero", "areas", "pm-testimonials", "pm-services", "pm-insights", "secondary-banner"):
            continue
        if child.select_one("#secondary-banner") and child.get_text(" ", strip=True) == "":
            continue
        piece = sanitize(str(child), path, "section")
        if piece and text_len(piece) > 0:
            chunks.append(piece)
    return "\n".join(chunks)


def text_len(fragment):
    return len(BeautifulSoup(fragment, "lxml").get_text(" ", strip=True))


def reviews_from(soup):
    found = []
    for quote in soup.select("blockquote"):
        body = quote.select_one("[itemprop='reviewBody']") or quote.find("p")
        author = quote.select_one("[itemprop='name']")
        # prefer the author footer name, not the hidden organization name
        footer = quote.select_one("footer")
        name = text_of(footer) if footer else text_of(author)
        text = body.get_text("\n", strip=True) if body else ""
        if not text or "lorem ipsum" in text.lower():
            continue
        stars = len(quote.select(".fa-star"))
        found.append({"name": name, "text": text, "stars": stars})
    return found


def parse_post(soup, path):
    article = soup.select_one("article.blog-post")
    header = text_of(article.select_one(".post-header")) if article else ""
    author, date = "", ""
    match = re.search(r"By\s+(.+?)\s+[-–—]\s+([A-Za-z]+,\s+[A-Za-z]+\s+\d{1,2},\s+\d{4})", header)
    if match:
        author, date = match.group(1).strip(), match.group(2).strip()
    tags = [text_of(a) for a in soup.select(".blog-tag-list a") if text_of(a)]
    return author, date, tags


def field(ftype, label, name, required=False, placeholder="", options=None, text="", maxlength=""):
    return {
        "type": ftype, "label": label, "name": name, "required": required,
        "placeholder": placeholder, "options": options or [], "text": text,
        "maxlength": maxlength,
    }


def form_defs():
    inquiry = ["General Inquiry", "Vendor Request", "Maintenance Request", "Property Availability", "Other"]
    services_needed = ["Property Management", "Leasing", "Tenant Placement", "All"]
    beds = [str(n) for n in range(1, 11)]
    baths = []
    value = 1.0
    while value <= 10:
        baths.append(str(int(value)) if value == int(value) else str(value))
        value += 0.5
    return {
        "services": {
            "title": "Residential Management Services",
            "success": "/success",
            "fields": [
                field("text", "Name", "name", True, "Name *"),
                field("email", "Email", "email", True, "Email *"),
                field("tel", "Phone", "phone", True, "Phone *"),
                field("text", "Address", "address", False, "Address"),
                field("textarea", "Comments", "comments", False, "Describe your property management goals"),
                field("checkbox", "SMS Consent", "sms-consent", text=SMS),
            ],
        },
        "contact": {
            "title": "Contact",
            "success": "/success",
            "fields": [
                field("text", "Name", "name", True, "Name *"),
                field("email", "Email", "email", True, "Email *"),
                field("tel", "Phone", "phone", True, "Phone"),
                field("select", "Inquiry Type", "inquiry-type", False, "Inquiry Type", inquiry),
                field("textarea", "Comment", "comment", False, "Comments"),
                field("checkbox", "SMS Consent", "sms-consent", text=SMS),
            ],
        },
        "vendor": {
            "title": "Vendor Contact",
            "success": "/success",
            "fields": [
                field("text", "Name", "name", True, "Name *"),
                field("email", "Email", "email", True, "Email *"),
                field("tel", "Phone", "phone", False, "Phone"),
                field("select", "Inquiry Type", "inquiry-type", False, "Inquiry Type", inquiry),
                field("textarea", "Comment", "comment", False, "Comments"),
                field("checkbox", "SMS Consent", "sms-consent", text=SMS),
            ],
        },
        "agent-referral": {
            "title": "Agent Referral",
            "success": "/success",
            "fields": [
                field("section", "Agent Information", "agent-information"),
                field("text", "Your Name", "your-name", True, "Your Name*"),
                field("text", "Your Company", "your-company", True, "Your Company*"),
                field("email", "Email", "email", True, "Email*"),
                field("tel", "Phone", "phone", False, "Phone"),
                field("section", "Property Information", "property-information"),
                field("text", "Address", "address", False, "Address"),
                field("text", "City", "city", True, "City*"),
                field("state", "State", "state", True, "State*"),
                field("text", "Zip Code", "zip-code", False, "Zip Code"),
                field("select", "Service Required", "service-required", False, "Service Required", services_needed),
                field("section", "Client Information", "client-information"),
                field("text", "Full Name", "full-name", True, "Full Name*"),
                field("tel", "Phone", "client-phone", True, "Phone*"),
                field("email", "Email", "client-email", False, "Email"),
                field("textarea", "Comments", "comments", False, "Comments"),
            ],
        },
        "analysis-2": {
            "title": "Free rental analysis",
            "success": "/amp-success",
            "fields": [
                field("section", "Property Information", "property-information"),
                field("text", "Property Address", "propertyAddress", True, "Property Address"),
                field("select", "Beds", "beds", True, options=beds),
                field("select", "Baths", "baths", True, options=baths),
                field("select", "Property Type", "propertyType", True, options=[
                    ("Single Family", "Single Family Home"),
                    ("Multi-Family", "Multi-Family"),
                ]),
                field("text", "Square Feet", "area", True, maxlength="20"),
                field("section", "Contact Information", "contact-information"),
                field("text", "Name", "contactName", True),
                field("email", "Email", "contactEmail", True),
                field("tel", "Phone", "contactPhone", True),
                field("textarea", "Comments", "comments", False),
                field("section", "Mailing Address", "mailing-address"),
                field("text", "Address", "contactAddress", True),
                field("text", "Unit/Suite/Apt #", "contactAddress2", False),
                field("text", "City", "contactCity", True),
                field("state", "State", "contactStateID", True),
                field("text", "Zip Code", "contactPostalCode", True),
            ],
        },
    }


FORMS = form_defs()


def render_fields(form_name, page):
    spec = FORMS[form_name]
    chunks = []
    for item in spec["fields"]:
        fid = f"{form_name}-{item['name']}"
        label = item["label"]
        req = " required" if item["required"] else ""
        star = " *" if item["required"] and not label.endswith("*") else ""
        if item["type"] == "section":
            chunks.append(f"<h3>{esc(label)}</h3>")
            continue
        if item["type"] == "checkbox":
            privacy = site_href(page, "/privacy-policy")
            text = item["text"].replace("privacy policy", f"<a href=\"{esc(privacy)}\">privacy policy</a>")
            chunks.append(
                f"<label class=\"check\" for=\"{esc(fid)}\"><input type=\"checkbox\" id=\"{esc(fid)}\" name=\"{esc(item['name'])}\">"
                f"<span>{text}</span></label>"
            )
            continue
        chunks.append(f"<label for=\"{esc(fid)}\">{esc(label + star)}</label>")
        placeholder = f" placeholder=\"{esc(item['placeholder'])}\"" if item["placeholder"] else ""
        maxlen = f" maxlength=\"{esc(item['maxlength'])}\"" if item.get("maxlength") else ""
        address_attr = " data-address-field" if item["name"] == "propertyAddress" else ""
        if item["type"] == "textarea":
            chunks.append(f"<textarea id=\"{esc(fid)}\" name=\"{esc(item['name'])}\"{placeholder}{req}></textarea>")
        elif item["type"] == "select":
            options = ["<option value=\"\">Select</option>"]
            for option in item["options"]:
                if isinstance(option, tuple):
                    options.append(f"<option value=\"{esc(option[0])}\">{esc(option[1])}</option>")
                else:
                    options.append(f"<option value=\"{esc(option)}\">{esc(option)}</option>")
            chunks.append(f"<select id=\"{esc(fid)}\" name=\"{esc(item['name'])}\"{req}>{''.join(options)}</select>")
        elif item["type"] == "state":
            options = ["<option value=\"\">State*</option>" if item["required"] else "<option value=\"\">State</option>"]
            for code, name in STATES:
                options.append(f"<option value=\"{code}\">{esc(name)}</option>")
            chunks.append(f"<select id=\"{esc(fid)}\" name=\"{esc(item['name'])}\"{req}>{''.join(options)}</select>")
        else:
            chunks.append(
                f"<input type=\"{esc(item['type'])}\" id=\"{esc(fid)}\" name=\"{esc(item['name'])}\"{placeholder}{maxlen}{address_attr}{req}>"
            )
    return "\n".join(chunks)


def honeypot():
    return (
        "<label class=\"hp\" for=\"company-website\">Company website</label>"
        "<input class=\"hp\" type=\"text\" id=\"company-website\" name=\"company_website\" tabindex=\"-1\" autocomplete=\"off\" aria-hidden=\"true\">"
    )


def render_form(form_name, page, heading=None):
    spec = FORMS[form_name]
    success = site_href(page, spec["success"])
    title = heading or spec["title"]
    # unique honeypot id per form
    trap = honeypot().replace("company-website", f"company-website-{form_name}")
    return f"""
<form data-form="{esc(form_name)}" data-success="{esc(success)}" method="post" action="#">
  <h2>{esc(title)}</h2>
  <input type="hidden" name="form" value="{esc(form_name)}">
  {trap}
  {render_fields(form_name, page)}
  <p><button class="btn" type="submit">Send</button></p>
  <p class="form-status" role="status"></p>
</form>"""


def render_who(page):
    return f"""
<div class="who-forms">
  <p>Owner or Renter?</p>
  <input class="who" type="radio" name="who" id="who-owner" checked>
  <input class="who" type="radio" name="who" id="who-renter">
  <input class="who" type="radio" name="who" id="who-vendor">
  <div class="tabs">
    <label for="who-owner">I'm an Owner</label>
    <label for="who-renter">I'm a Renter</label>
    <label for="who-vendor">I'm a Vendor</label>
  </div>
  <div class="who-panel who-owner">{render_form("services", page, "I'm an Owner")}</div>
  <div class="who-panel who-renter">{render_form("contact", page, "I'm a Renter")}</div>
  <div class="who-panel who-vendor">{render_form("vendor", page, "I'm a Vendor")}</div>
</div>"""


def render_analysis_step1(page):
    action = site_href(page, "/services-step-2")
    return f"""
<form class="analysis" method="get" action="{esc(action)}">
  <label for="analysis-address">Property Address</label>
  <input id="analysis-address" name="propertyAddress" required placeholder="Enter Your Rental Property Address For A Free Rental Analysis*">
  <p><button class="btn" type="submit">Free Rental Analysis</button></p>
</form>"""


def json_ld():
    data = {
        "@context": "https://schema.org",
        "@type": ["LocalBusiness", "RealEstateAgent"],
        "name": "Rovira Property Management",
        "url": ORIGIN + "/",
        "telephone": "+1-786-758-3100",
        "email": "info@rovirapm.com",
        "image": PREVIEW + "/img/logo.webp",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": "12394 SW 82nd Ave",
            "addressLocality": "Pinecrest",
            "addressRegion": "FL",
            "postalCode": "33156",
            "addressCountry": "US",
        },
        "areaServed": [name for name, _href in AREAS],
        "sameAs": [
            "https://www.facebook.com/rovirapm",
            "https://www.instagram.com/rovirapm",
            "https://www.youtube.com/channel/UCn9D77sDYpJE-npoejAtdiQ",
            "https://www.linkedin.com/company/rovirapm",
        ],
    }
    return json.dumps(data, indent=2)


def nav_html(page):
    p = page["path"]

    def a(target, label, cls=""):
        return f"<a class=\"{cls}\" href=\"{esc(site_href(p, target))}\">{esc(label)}</a>"

    return f"""
<nav id="site-nav" aria-label="primary">
  <div class="mobile-actions">
    <a class="btn" href="{esc(RESIDENT_PORTAL)}">Login</a>
    <a class="btn light" href="{esc(RESIDENT_PORTAL)}">Pay Rent</a>
    <a class="btn light" href="{esc(site_href(p, '/maintenance'))}">Repair Request</a>
  </div>
  <div class="nav-item home-link">{a("/", "Home")}</div>
  <div class="nav-item">
    {a("/miami-property-management", "Services")}
    <div class="dropdown wide">
      <div>
        <a class="group-title" href="{esc(site_href(p, '/miami-property-management'))}">Residential</a>
        {a("/miami-property-management", "Overview")}
        {a("/marketing", "Marketing")}
        {a("/tenant-screening", "Tenant Screening")}
        {a("/rent-collection", "Rent Collection")}
        {a("/maintenance-services", "Maintenance")}
        {a("/accounting", "Accounting")}
        {a("/eviction", "Eviction")}
      </div>
      <div>
        {a("/coaching-and-consulting", "Coaching & Consulting")}
        {a("/pricing", "Pricing")}
      </div>
    </div>
  </div>
  <div class="nav-item">
    {a("/owners", "Owners")}
    <div class="dropdown">
      {a("/owners", "Owner Resources")}
      {a("/owner-faq", "Owner FAQs")}
      <a href="{esc(OWNER_PORTAL)}" target="_blank" rel="noopener noreferrer">Owner Portal</a>
    </div>
  </div>
  <div class="nav-item">
    {a("/tenants", "Tenants")}
    <div class="dropdown">
      {a("/tenants", "Tenant Resources")}
      {a("/tenant-faq", "Tenant FAQs")}
      {a("/maintenance", "Maintenance")}
      <a href="{esc(RESIDENT_PORTAL)}" target="_blank" rel="noopener noreferrer">Tenant Portal</a>
    </div>
  </div>
  <div class="nav-item">{a("/agents", "Agents")}</div>
  <div class="nav-item">{a("/miami-homes-for-rent", "Properties")}</div>
  <div class="nav-item">
    {a("/about", "About")}
    <div class="dropdown">
      {a("/about", "Our Company")}
      {a("/testimonials", "Testimonials")}
      {a("/blog", "Blog")}
      {a("/contact", "Contact")}
      {a("/video-library", "Video Library")}
    </div>
  </div>
  <div class="nav-item">
    <a href="{esc(RESIDENT_PORTAL)}">Login</a>
    <div class="dropdown">
      <a href="{esc(OWNER_PORTAL)}" target="_blank" rel="noopener noreferrer">Owner Portal</a>
      <a href="{esc(RESIDENT_PORTAL)}" target="_blank" rel="noopener noreferrer">Tenant Portal</a>
    </div>
  </div>
</nav>"""


def footer_html(page):
    p = page["path"]

    def a(target, label):
        return f"<a href=\"{esc(site_href(p, target))}\">{esc(label)}</a>"

    areas = []
    # footer does not repeat areas; keep the live footer groups
    return f"""
<footer class="site-footer">
  <div class="wrap-wide foot-grid">
    <div>
      <a class="foot-logo" href="{esc(site_href(p, '/'))}"><img src="{esc(asset(p, 'img/logo.webp'))}" alt="Rovira Property Management Logo"></a>
      <p><a class="btn" href="{esc(site_href(p, '/contact'))}">Contact Us</a></p>
    </div>
    <div>
      <h2>Owners</h2>
      <ul>
        <li>{a("/owners", "Owner Resources")}</li>
        <li>{a("/owner-faq", "Owner FAQs")}</li>
        <li>{a("/miami-property-management", "Services")}</li>
        <li><a href="{esc(OWNER_PORTAL)}" target="_blank" rel="noopener noreferrer">Owner Portal</a></li>
      </ul>
    </div>
    <div>
      <h2>Tenants</h2>
      <ul>
        <li>{a("/tenants", "Tenant Resources")}</li>
        <li>{a("/tenant-faq", "Tenant FAQs")}</li>
        <li>{a("/maintenance", "Maintenance")}</li>
        <li><a href="{esc(RESIDENT_PORTAL)}" target="_blank" rel="noopener noreferrer">Tenant Portal</a></li>
      </ul>
    </div>
    <div>
      <h2>Contact</h2>
      <address>
        12394 SW 82nd Ave<br>
        Pinecrest, FL 33156
      </address>
      <p><a href="tel:+17867583100">(786) 758-3100</a><br>
      <a href="mailto:info@rovirapm.com">info@rovirapm.com</a></p>
      <div class="social">
        <a href="https://www.facebook.com/rovirapm" target="_blank" rel="noopener noreferrer">Facebook</a>
        <a href="https://www.instagram.com/rovirapm" target="_blank" rel="noopener noreferrer">Instagram</a>
        <a href="https://www.youtube.com/channel/UCn9D77sDYpJE-npoejAtdiQ" target="_blank" rel="noopener noreferrer">YouTube</a>
        <a href="https://www.linkedin.com/company/rovirapm" target="_blank" rel="noopener noreferrer">LinkedIn</a>
      </div>
    </div>
  </div>
  <div class="wrap legal">
    <p>Copyright 2026 Rovira Property Management. All Rights Reserved.
      <a href="{esc(site_href(p, '/sitemap'))}">Sitemap</a> ·
      <a href="{esc(site_href(p, '/privacy-policy'))}">Privacy Policy</a>
    </p>
    <p>Rovira Property Management is committed to ensuring that its website is accessible to people with disabilities. All the pages on our website will meet W3C WAI's Web Content Accessibility Guidelines 2.0, Level A conformance. Any issues should be reported to <a href="mailto:info@rovirapm.com">info@rovirapm.com</a>. <a href="{esc(site_href(p, '/w3c-policy'))}">Website Accessibility Policy</a></p>
  </div>
</footer>"""


def head_html(page):
    p = page["path"]
    robots = "noindex, follow" if page.get("noindex") else "index, follow"
    desc = f'<meta name="description" content="{esc(page["description"])}">' if page.get("description") else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(page["title"])}</title>
{desc}
<link rel="canonical" href="{esc(page["canonical"])}">
<meta name="robots" content="{robots}">
<meta property="og:title" content="{esc(page["title"])}">
<meta property="og:description" content="{esc(page.get("description") or page["title"])}">
<meta property="og:url" content="{esc(page["canonical"])}">
<meta property="og:image" content="{PREVIEW}/img/og.webp">
<link rel="icon" href="{esc(asset(p, 'img/favicon.png'))}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Nunito:wght@500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{esc(asset(p, 'assets/site.css'))}">
<script type="application/ld+json">
{json_ld()}
</script>
<!-- GA4 measurement ID: paste the real ID and uncomment before launch.
<script async src="https://www.googletagmanager.com/gtag/js?id=GA4_MEASUREMENT_ID"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', 'GA4_MEASUREMENT_ID');
</script>
-->
</head>
<body>
<a class="skip" href="#main">Skip to main content</a>
<header class="site-header">
  <div class="header-bar">
    <a class="logo" href="{esc(site_href(p, '/'))}"><img src="{esc(asset(p, 'img/logo.webp'))}" alt="Rovira Property Management Logo"></a>
    {nav_html(page)}
    <a class="header-phone" href="tel:+17867583100">(786) 758-3100</a>
    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
  </div>
</header>
"""


def end_html(page):
    return footer_html(page) + f'<script src="{esc(asset(page["path"], "assets/config.js"))}"></script><script src="{esc(asset(page["path"], "assets/site.js"))}"></script></body></html>'


def page_hero(page, image_key="img/photos/house-exterior.webp"):
    record(page["path"], "page banner", image_key, "Full-width header, about 240px tall, cover crop of a 16:9 image")
    style = f"background-image:url('{asset(page['path'], image_key)}')"
    kicker = f"<p>{esc(page['hero_sub'])}</p>" if page.get("hero_sub") else ""
    banner_title = page.get("hero_lead") or ("" if "<h1" in (page.get("html") or "").lower() else page.get("h1") or "")
    heading = f"<h1>{esc(banner_title)}</h1>" if banner_title else ""
    lead = ""
    if page.get("hero_lead") and page.get("hero_sub"):
        lead = f"<p>{esc(page['hero_sub'])}</p>"
    elif page.get("hero_sub") and page.get("hero_sub") != banner_title:
        lead = f"<p>{esc(page['hero_sub'])}</p>"
    return f'<section class="page-hero" style="{style}"><div class="wrap">{heading}{lead}</div></section>'


def subnav_html(page):
    if not page.get("subnav"):
        return ""
    links = "".join(
        f"<li><a href=\"{esc(site_href(page['path'], target))}\">{esc(label)}</a></li>"
        for label, target in SUBNAV
    )
    return f'<nav class="subnav" aria-label="services"><div class="wrap-wide"><ul>{links}</ul></div></nav>'


def areas_html(page):
    if not page.get("areas") and page["path"] != "/":
        return ""
    items = []
    for name, target in AREAS:
        if target:
            items.append(f"<li><a href=\"{esc(site_href(page['path'], target))}\">{esc(name)}</a></li>")
        else:
            items.append(f"<li><span>{esc(name)}</span></li>")
    return f'<section class="section center"><div class="wrap"><h2>Areas We Serve</h2><ul class="areas">{"".join(items)}</ul></div></section>'


def videos_html(page):
    if not page.get("videos"):
        return ""
    frames = []
    for vid, title in page["videos"]:
        frames.append(
            f'<div><h3>{esc(title)}</h3><div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{esc(vid)}" title="{esc(title)}" loading="lazy" allowfullscreen></iframe></div></div>'
        )
    more = site_href(page["path"], "/video-library")
    return (
        '<section class="section"><div class="wrap"><h2>Expert insights & tips: watch our videos</h2>'
        f'<div class="row">{"".join(frames)}</div>'
        f'<p><a class="btn" href="{esc(more)}">Watch More</a></p></div></section>'
    )


def reviews_html(page, reviews):
    if not reviews:
        return ""
    cards = []
    for review in reviews:
        stars = "★" * review["stars"] if review["stars"] else ""
        paragraphs = "".join(f"<p>{esc(part)}</p>" for part in review["text"].split("\n") if part.strip())
        star_html = f'<div class="stars" aria-label="{review["stars"]} stars">{stars}</div>' if stars else ""
        cards.append(f'<blockquote class="review">{star_html}{paragraphs}<footer>{esc(review["name"])}</footer></blockquote>')
    return f'<section class="section gray"><div class="wrap-wide"><h2>Testimonials</h2><div class="reviews">{"".join(cards)}</div></div></section>'


def cta_sidebar(page):
    cards = [
        ("c1", "Property Management", [("/miami-property-management", "Our Services"), ("/pricing", "Our Pricing")]),
        ("c2", "Search Properties", [("/miami-homes-for-rent", "Available Rentals"), (APPLY_URL, "Apply Now"), ("/tenant-faq", "Qualifications")]),
        ("c3", "Current Owners", [(OWNER_PORTAL, "Portal"), ("/owners", "Resources"), ("/owner-faq", "FAQ")]),
        ("c4", "Current Tenants", [(RESIDENT_PORTAL, "Portal"), ("/tenants", "Resources"), ("/tenant-faq", "FAQ")]),
    ]
    blocks = []
    for color, title, links in cards:
        items = []
        for target, label in links:
            href = target if target.startswith("http") else site_href(page["path"], target)
            extra = ' target="_blank" rel="noopener noreferrer"' if target.startswith("http") else ""
            items.append(f'<a href="{esc(href)}"{extra}>{esc(label)}</a>')
        blocks.append(f'<article class="card {color}"><h3>{esc(title)}</h3>{"".join(items)}</article>')
    return f'<aside class="side-cards">{"".join(blocks)}</aside>'


def aside_for(page):
    forms = page.get("forms") or []
    blocks = []
    path = page["path"]
    if page.get("amp") == "1":
        blocks.append(render_analysis_step1(path))
    if set(forms) >= {"services", "contact", "vendor"}:
        blocks.append("<h2>Schedule Your Free Consultation</h2>" + render_who(path))
    else:
        for name in forms:
            if name in FORMS and name != "mortgage-calculator":
                blocks.append(render_form(name, path))
    if page.get("amp") == "2":
        blocks.append(
            '<p>Your property address</p><p data-address-text></p>'
            + render_form("analysis-2", path, "Almost There!")
        )
    if not blocks:
        return ""
    return f'<aside class="form-card">{"".join(blocks)}</aside>'


def shell(page, main, reviews):
    extra = ""
    if page.get("areas") and page["kind"] not in ("home",):
        extra += areas_html(page)
    if page.get("videos") and page["kind"] not in ("post", "video"):
        # video library already has embeds in the body
        if page["path"] != "/video-library":
            extra += videos_html(page)
    if page.get("show_reviews"):
        extra += reviews_html(page, reviews)
    doc = head_html(page) + f'<main id="main">{main}{extra}</main>' + end_html(page)
    return doc


def strip_emoji(text):
    return "".join(ch for ch in text if ord(ch) < 0x2300 or ch in "–—’“”…★")


def write_page(path, html_doc):
    if path == "/":
        dest = OUT / "index.html"
    else:
        dest = OUT / path.strip("/") / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    html_doc = (
        strip_emoji(html_doc).replace("(888) 669-0096", "(786) 758-3100")
        .replace("888-669-0096", "786-758-3100")
        .replace("tel:+18886690096", "tel:+17867583100")
        .replace("tel:+1-888-669-0096", "tel:+1-786-758-3100")
        .replace("+1-888-669-0096", "+1-786-758-3100")
    )
    dest.write_text(html_doc, encoding="utf-8")


def render_home(page, home, reviews):
    record(page["path"], "home hero", "img/photos/hero-living.webp", "Full-bleed hero, about 100vh, 16:9 cover")
    cards = [
        ("c1", "Property Management", [
            ("/miami-property-management", "Our Services"),
            ("/pricing", "Our Pricing"),
        ]),
        ("c2", "Search Properties", [
            ("/miami-homes-for-rent", "Available Rentals"),
            (APPLY_URL, "Apply Now"),
            ("/tenant-faq", "Qualifications"),
        ]),
        ("c3", "Current Owners", [
            (OWNER_PORTAL, "Portal"),
            ("/owners", "Resources"),
            ("/owner-faq", "FAQ"),
        ]),
        ("c4", "Current Tenants", [
            (RESIDENT_PORTAL, "Portal"),
            ("/tenants", "Resources"),
            ("/tenant-faq", "FAQ"),
        ]),
    ]
    card_html = []
    for color, title, links in cards:
        link_html = []
        for target, label in links:
            href = target if target.startswith("http") else site_href("/", target)
            extra = ' target="_blank" rel="noopener noreferrer"' if target.startswith("http") else ""
            link_html.append(f'<a href="{esc(href)}"{extra}>{esc(label)}</a>')
        card_html.append(f'<article class="card {color}"><h3>{esc(title)}</h3>{"".join(link_html)}</article>')
    services = []
    for item in home["services"]:
        services.append(
            f'<a class="service" href="{esc(site_href("/", item["href"]))}"><h3>{esc(item["title"])}</h3><p>{esc(item["text"])}</p></a>'
        )
    why = []
    for title, text in home["why"]:
        why.append(f"<h3>{esc(title)}</h3><p>{esc(text)}</p>")
    record("/", "why choose photo", "img/photos/house-exterior.webp", "About 16:10 beside the why-choose copy. Generic house, not a managed property.")
    welcome_btn = ""
    if home.get("welcome_href"):
        href = rewrite_href(home["welcome_href"], "/")
        welcome_btn = f'<p><a class="btn" href="{esc(href)}">{esc(home.get("welcome_label") or "Contact Us")}</a></p>'
    paras = "".join(f"<p>{esc(p)}</p>" for p in home["welcome"])
    cta = ""
    if home.get("cta_href"):
        cta = (
            f'<section class="section cta"><div class="wrap"><h2><a href="{esc(rewrite_href(home["cta_href"], "/"))}">'
            f'{esc(home["cta_text"])}</a></h2></div></section>'
        )
    hero_style = f"background-image:url('{asset('/', 'img/photos/hero-living.webp')}')"
    main = f"""
<section class="hero" style="{hero_style}">
  <div class="hero-inner">
    <h1><span class="hero-kicker">Miami</span> Property Management</h1>
    <h2>Less Stress, More Profit</h2>
  </div>
  <div class="cards">{''.join(card_html)}</div>
</section>
<section class="section welcome">
  <div class="wrap-wide">
    <h2><span class="kicker">Welcome to</span> Rovira Property Management</h2>
    <div class="welcome-row">
      <div class="welcome-copy">
        {paras}
        {welcome_btn}
      </div>
      <div class="video welcome-video"><iframe src="https://www.youtube-nocookie.com/embed/so3-qomqLIc" title="Why it Pays" loading="lazy" allowfullscreen></iframe></div>
    </div>
  </div>
</section>
<section class="section gray">
  <div class="wrap-wide">
    <h2>{esc(home["services_heading"])}</h2>
    <div class="services">{''.join(services)}</div>
  </div>
</section>
{cta}
<section class="section">
  <div class="wrap-wide why">
    <div>
      <h2>{esc(home["why_heading"])}</h2>
      {''.join(why)}
      <p><a class="btn" href="{esc(site_href('/', home.get('why_href') or '/miami-property-management'))}">{esc(home.get('why_label') or 'Schedule a Call')}</a></p>
    </div>
    <img src="{esc(asset('/', 'img/photos/house-exterior.webp'))}" alt="{esc(CATALOG['img/photos/house-exterior.webp']['alt'])}">
  </div>
</section>
{reviews_html(page, reviews)}
{areas_html(page)}
"""
    return head_html(page) + f'<main id="main">{main}</main>' + end_html(page)


def render_blog(page, posts):
    cards = []
    for post in posts:
        label = f"{post['title']} {post.get('date','')} {post.get('author','')}"
        img = post.get("image") or "img/photos/house-exterior.webp"
        cards.append(
            f'<a class="post-card" data-post="{esc(label)}" href="{esc(site_href("/blog", post["path"]))}">'
            f'<img src="{esc(asset("/blog", img))}" alt="{esc(post.get("image_alt") or "")}">'
            f'<div><p class="meta">{esc(post.get("date") or "")}</p><h2>{esc(post["h1"] or post["title"])}</h2>'
            f'<p class="meta">{esc(post.get("author") or "")}</p></div></a>'
        )
    main = f"""
{page_hero(page, "img/photos/house-exterior.webp")}
<section class="section"><div class="wrap-wide">
  <label for="blog-search">Search</label>
  <input class="search" id="blog-search" type="search" data-blog-search placeholder="Search">
  <p data-search-empty hidden>No posts match that search.</p>
  <div class="posts">{''.join(cards)}</div>
</div></section>
"""
    return shell(page, main, [])


def strip_h1(fragment, also=""):
    if not fragment:
        return fragment
    if "<h1" not in fragment.lower() and not also:
        return fragment
    soup = BeautifulSoup(fragment, "lxml")
    heading = soup.find("h1")
    if heading:
        heading.decompose()
    if also:
        for tag in soup.find_all(["h1", "h2", "h3"]):
            if tag.get_text(" ", strip=True) == also:
                tag.decompose()
                break
    body = soup.body or soup
    return "".join(str(child) for child in body.contents)


def render_post(page, posts):
    recent = [item for item in posts if item["path"] != page["path"]][:5]
    links = "".join(
        f'<li><a href="{esc(site_href(page["path"], item["path"]))}">{esc(item["h1"] or item["title"])}</a></li>'
        for item in recent
    )
    img = page.get("image")
    figure = ""
    if img:
        figure = f'<img class="feature" src="{esc(asset(page["path"], img))}" alt="{esc(page.get("image_alt") or "")}">'
    tags = ""
    if page.get("tags"):
        tags = "<p class=\"meta\">" + esc(", ".join(page["tags"])) + "</p>"
    body = strip_h1(page.get("html") or "")
    main = f"""
<article class="section"><div class="wrap layout">
  <div class="content">
    <p class="meta"><a href="{esc(site_href(page['path'], '/blog'))}">Miami Property Management Blog</a></p>
    <h1>{esc(page["h1"] or page["title"])}</h1>
    <p class="meta">By {esc(page.get("author") or "Rovira Properties Group")}{(" - " + esc(page["date"])) if page.get("date") else ""}</p>
    {figure}
    {body}
    {tags}
    <p><a href="{esc(site_href(page['path'], '/blog'))}">Back</a></p>
  </div>
  <aside class="form-card">
    <h2>Recent Posts</h2>
    <ul>{links}</ul>
  </aside>
</div></article>
"""
    return shell(page, main, [])


def render_listings(page):
    record(page["path"], "listings embed", "img/photos/apartment.webp", "No photo in the page body. Buildium search is embedded. Banner is 16:9 apartment exterior, not a listed Rovira property.")
    main = f"""
{page_hero(page, "img/photos/apartment.webp")}
<section class="section"><div class="wrap">
  <div class="content">{strip_h1(page.get("html") or "")}</div>
  <p><a class="btn" href="{esc(RENTALS_URL)}">View rentals on Buildium</a>
     <a class="btn light" href="{esc(APPLY_URL)}">Apply Now</a></p>
  <iframe class="listings-frame" title="Rovira Property Management rentals on Buildium" src="{esc(RENTALS_URL)}" loading="lazy"></iframe>
</div></section>
"""
    return shell(page, main, [])


def render_contact(page):
    main = f"""
{page_hero(page, "img/photos/house-exterior.webp")}
<section class="section"><div class="wrap layout">
  <div class="content">
    <h2>Rovira Property Management</h2>
    <address>12394 SW 82nd Ave<br>Pinecrest, FL 33156</address>
    <p><a href="tel:+17867583100">(786) 758-3100</a><br>
    <a href="mailto:info@rovirapm.com">info@rovirapm.com</a></p>
    <iframe class="map" title="Map showing Rovira Property Management, 12394 SW 82nd Ave, Pinecrest, FL 33156" loading="lazy" src="https://www.google.com/maps?q=12394+SW+82nd+Ave,+Pinecrest,+FL+33156&amp;output=embed"></iframe>
    <p><a href="https://www.google.com/maps/search/?api=1&amp;query=12394+SW+82nd+Ave,+Pinecrest,+FL+33156">Open in Google Maps</a></p>
  </div>
  <div class="form-card">
    <h2>Drop Us a Line!</h2>
    {render_who(page["path"])}
  </div>
</div></section>
"""
    return shell(page, main, [])


def render_mortgage(page):
    disclaimer = page.get("disclaimer") or ""
    steps = page.get("instructions") or []
    items = "".join(f"<li>{esc(re.sub(r'^[0-9]+\\.\\s*', '', line))}</li>" for line in steps)
    main = f"""
{page_hero(page)}
<section class="section"><div class="wrap">
  <form data-form="mortgage-calculator" data-calculator data-success="{esc(site_href(page['path'], '/success'))}" method="post">
    <input type="hidden" name="form" value="mortgage-calculator">
    {honeypot().replace("company-website", "company-website-mortgage")}
    <details>
      <summary>Instructions</summary>
      <ol>{items}</ol>
    </details>
    <div data-step="1">
      <h2>Financial Information</h2>
      <label for="mc-price">Home Price *</label>
      <input id="mc-price" name="price" type="number" min="1" step="1" required>
      <label for="mc-ir">Interest Rate *</label>
      <input id="mc-ir" name="ir" type="number" min="0" step="0.01" required>
      <label for="mc-term">Interest Term *</label>
      <input id="mc-term" name="term" type="number" min="1" step="1" required>
      <label for="mc-dp">Down Payment</label>
      <input id="mc-dp" name="dp" type="number" min="0" step="1" required>
      <p><button class="btn" type="button" data-next>Next</button></p>
    </div>
    <div data-step="2" hidden>
      <h2>Personal Information</h2>
      <label for="mc-first">First Name *</label>
      <input id="mc-first" name="first-name" required>
      <label for="mc-last">Last Name *</label>
      <input id="mc-last" name="last-name" required>
      <label for="mc-email">Email *</label>
      <input id="mc-email" name="email" type="email" required>
      <label for="mc-phone">Phone</label>
      <input id="mc-phone" name="phone" type="tel">
      <label for="mc-comments">Comments</label>
      <textarea id="mc-comments" name="comments"></textarea>
      <p>
        <button class="btn light" type="button" data-prev>Previous</button>
        <button class="btn" type="submit">Get Results!</button>
      </p>
    </div>
    <div data-results hidden>
      <h2>Results</h2>
      <label for="mc-principal">Mortgage Principle</label>
      <input id="mc-principal" name="principle" readonly>
      <label for="mc-payments">Total Payments</label>
      <input id="mc-payments" name="payments" readonly>
      <label for="mc-pmt">Monthly Payment</label>
      <input id="mc-pmt" name="pmt" readonly>
      <p><a href="{esc(site_href(page['path'], '/contact'))}">Search Homes for Sale</a></p>
      <p><button class="btn light" type="button" data-restart>Restart Calculator</button></p>
    </div>
    <p class="form-status" role="status"></p>
    <p>{esc(disclaimer)}</p>
  </form>
</div></section>
"""
    return shell(page, main, [])


def render_standard(page, reviews):
    aside = aside_for(page)
    if not aside and page["path"] not in ("/blog", "/sitemap"):
        aside = cta_sidebar(page)
    layout = "layout" if aside else ""
    html = page.get("html") or ""
    banner_has_h1 = not page.get("hero_lead") and "<h1" not in html.lower()
    if banner_has_h1 and page.get("h1"):
        content = strip_h1(html, page.get("strip_matching_heading") or "")
    elif page.get("strip_matching_heading"):
        content = strip_h1(html, page.get("strip_matching_heading") or "")
    else:
        content = html
    # h1 stays in the body when the live page puts it there
    main = f"""
{page_hero(page)}
{subnav_html(page)}
<section class="section"><div class="wrap {layout}">
  <div class="content">{content}</div>
  {aside}
</div></section>
"""
    return shell(page, main, reviews)


def render_sitemap_page(page, pages):
    groups = {"Pages": [], "Blog": []}
    for item in pages:
        if item.get("noindex") or item["kind"] == "post":
            (groups["Blog"] if item["kind"] == "post" else groups["Pages"])
        if item["kind"] == "post":
            groups["Blog"].append(item)
        elif not item.get("noindex"):
            groups["Pages"].append(item)
    blocks = []
    for title, items in groups.items():
        links = "".join(
            f'<li><a href="{esc(site_href("/sitemap", item["path"]))}">{esc(item.get("h1") or item["title"])}</a></li>'
            for item in items
        )
        blocks.append(f"<h2>{esc(title)}</h2><ul>{links}</ul>")
    page = dict(page)
    page["html"] = "".join(blocks)
    page["h1"] = page.get("h1") or "Sitemap"
    return render_standard(page, [])


def post_image(path, title, html_doc):
    key = category_for(f"{path} {title} {html_doc[:500]}")
    record(path, "blog featured image", key, "16:9 feature, up to 1120px wide. Generic topic image, not a company property or staff photo.")
    return key, CATALOG[key]["alt"]


def copy_static():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(SRC / "img", OUT / "img")
    assets = OUT / "assets"
    assets.mkdir()
    for name in ("site.css", "site.js", "config.js"):
        shutil.copy(SRC / name, assets / name)
    shutil.copy(SRC / "img" / "favicon.png", OUT / "favicon.png")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")


def write_sitemap(pages):
    rows = []
    for page in pages:
        if page.get("noindex") or page["path"] == "/index":
            continue
        last = f"<lastmod>{esc(page['lastmod'])}</lastmod>" if page.get("lastmod") else ""
        rows.append(f"<url><loc>{esc(page['canonical'])}</loc>{last}</url>")
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(rows)
        + "\n</urlset>\n"
    )
    (OUT / "sitemap.xml").write_text(xml, encoding="utf-8")
    robots = (
        "User-agent: *\n"
        "Disallow: /services-step-2\n"
        "Disallow: /success\n"
        "Disallow: /amp-success\n"
        f"Sitemap: {ORIGIN}/sitemap.xml\n"
    )
    (OUT / "robots.txt").write_text(robots, encoding="utf-8")


def write_images_md(pages):
    def bullets(kind):
        lines = []
        for key, info in CATALOG.items():
            if info["kind"] != kind:
                continue
            lines.append(f"### `{key}`")
            if kind == "owned":
                lines.append(f"- Source: {info['source']}")
                lines.append(f"- Why it is Rovira's: {info['why']}")
            elif kind == "stock":
                lines.append(f"- Source page: {info['source']}")
                lines.append(f"- Photographer: {info['photographer']}")
                lines.append(f"- License: {info['license']} ({info['license_url']})")
                lines.append(f"- Download used: {info['via']}")
                lines.append(f"- Depicts: {info['depicts']}")
            else:
                lines.append(f"- Prompt: {info['prompt']}")
                lines.append(f"- Depicts: {info['depicts']}")
            lines.append(f"- Alt text used: {info['alt']}")
            used = [slot for slot in SLOTS if slot["file"] == key]
            lines.append(f"- Slots ({len(used)}):")
            # group identical roles
            grouped = {}
            for slot in used:
                grouped.setdefault((slot["role"], slot["display"]), []).append(slot["page"])
            for (role, display), paths in grouped.items():
                sample = ", ".join(paths[:12])
                more = f" (+{len(paths) - 12} more)" if len(paths) > 12 else ""
                lines.append(f"  - {role}; {display}; pages: {sample}{more}")
            lines.append("")
        return "\n".join(lines)

    counts = {kind: sum(1 for info in CATALOG.values() if info["kind"] == kind) for kind in ("owned", "stock", "ai")}
    text = f"""# Images

Counts: **{counts['owned']} owned**, **{counts['stock']} Unsplash stock**, **{counts['ai']} AI-generated**. AI slots left for Carlos to generate: **0**.

No PMW, Bigstock, or NestHub artwork is in this repo. Stock and AI photos are generic. They are not labeled as Rovira properties or staff. Team headshots are the photos already published on the live About page.

The live site used `rovira-logo_1.png` as the picture next to Vanessa Oviedo. That file is the logo mark, so the rebuild shows the mark and does not pair a stock face with her name.

## Owned

{bullets("owned")}
## Unsplash stock

{bullets("stock")}
## AI-generated

{bullets("ai")}
## AI slots still open

None. Every non-owned slot is filled with a file in this list.
"""
    (ROOT / "IMAGES.md").write_text(text, encoding="utf-8")
    return counts


def scan(text, label):
    problems = []
    for needle in ("AIza", "propertymeld.com", "G-XXXXXXXXXX", "zapier.com", "jquery", "nesthub.com", "bigstock"):
        if needle.lower() in text.lower():
            problems.append(f"{label} contains {needle}")
    return problems


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    items = load_sitemap()
    lastmods = {}
    for path, _loc, mod in items:
        lastmods[path] = mod
    print(f"sitemap urls: {len(items)}")
    global KNOWN_PATHS
    KNOWN_PATHS = {"/", "/index"}
    for path, _loc, _mod in items:
        if path not in SKIP:
            KNOWN_PATHS.add(path if path != "/index" else "/")
    download_all(items)
    home_soup = BeautifulSoup(cache_file("/").read_text(encoding="utf-8", errors="replace"), "lxml")
    reviews = reviews_from(home_soup)
    testimonial_path = CACHE / "testimonials.html"
    if testimonial_path.exists():
        extra = reviews_from(BeautifulSoup(testimonial_path.read_text(encoding="utf-8", errors="replace"), "lxml"))
        # prefer testimonials page if it has at least as many
        if len(extra) >= len(reviews):
            reviews = extra
    print(f"reviews: {len(reviews)}")

    home_services = []
    for heading in home_soup.select("#home-services h4"):
        anchor = heading.find_parent("a")
        paragraph = heading.find_next("p")
        href = anchor.get("href") if anchor else ""
        home_services.append({
            "title": text_of(heading),
            "href": href if href.startswith("/") else "/" + href.lstrip("/"),
            "text": text_of(paragraph),
        })
    welcome = home_soup.select_one("#home-welcome")
    why_nodes = []
    for heading in home_soup.select("#home-why h4"):
        paragraph = heading.find_next("p")
        why_nodes.append((text_of(heading), text_of(paragraph)))
    why_link = home_soup.select_one("#home-why a")
    cta = home_soup.select_one("#cta-banner a")
    welcome_link = None
    if welcome:
        anchors = welcome.find_all("a")
        welcome_link = anchors[-1] if anchors else None
    home = {
        "welcome_heading": text_of(welcome.find(["h2", "h1"])) if welcome else "Welcome to Rovira Property Management",
        "welcome": [text_of(p) for p in (welcome.find_all("p") if welcome else [])],
        "welcome_href": welcome_link.get("href") if welcome_link else "/miami-property-management",
        "welcome_label": text_of(welcome_link) if welcome_link else "Contact Us",
        "services_heading": text_of(home_soup.select_one("#home-services h3")) or "Discover What We Do As Your Miami Property Manager",
        "services": home_services,
        "why_heading": text_of(home_soup.select_one("#home-why h3")) or "Why Choose Rovira Property Management Vs. Self-Managing",
        "why": why_nodes,
        "why_href": (why_link.get("href") if why_link else "/miami-property-management"),
        "why_label": text_of(why_link) if why_link else "Schedule a Call",
        "cta_text": text_of(cta),
        "cta_href": cta.get("href") if cta else "",
    }

    pages = []
    failed = []
    for path, _loc, mod in items:
        if path in SKIP:
            continue
        if path == "/index":
            continue
        try:
            soup = BeautifulSoup(cache_file(path).read_text(encoding="utf-8", errors="replace"), "lxml")
        except Exception as exc:  # noqa: BLE001
            failed.append((path, str(exc)))
            continue
        meta = meta_of(soup, path)
        kind = "page"
        if path == "/":
            kind = "home"
        elif path == "/blog":
            kind = "blog"
        elif path.startswith("/blog/"):
            kind = "post"
        elif path == "/miami-homes-for-rent":
            kind = "listings"
        elif path == "/contact":
            kind = "contact"
        elif path == "/mortgage-calculator":
            kind = "mortgage"
        elif path == "/sitemap":
            kind = "sitemap"
        elif path == "/pricing":
            kind = "pricing"
        page = {
            "path": path,
            "kind": kind,
            "lastmod": mod,
            "noindex": path in NOINDEX,
            "html": "" if kind in ("home", "contact", "sitemap") else content_html(soup, path),
            **meta,
        }
        if kind == "post":
            author, date, tags = parse_post(soup, path)
            page["author"] = author
            page["date"] = date
            page["tags"] = tags
            video_only = "youtube" in page["html"] and text_len(page["html"]) < 160
            if video_only:
                page["image"] = ""
                page["image_alt"] = ""
            else:
                page["image"], page["image_alt"] = post_image(path, page["h1"] or page["title"], page["html"])
        if not page.get("h1"):
            scope = soup.find("main") or soup
            heading = scope.find(["h2", "h3"])
            if heading and text_of(heading):
                page["h1"] = text_of(heading)
                page["strip_matching_heading"] = page["h1"]
        if kind == "mortgage":
            block = soup.select_one("#mortgage-calculator")
            raw = block.get_text("\n", strip=True) if block else ""
            page["instructions"] = [line for line in raw.split("\n") if re.match(r"^[1-4]\.\s", line)]
            index = raw.find("Disclaimer")
            page["disclaimer"] = raw[index:].strip() if index >= 0 else ""
        if kind == "page":
            page["show_reviews"] = page["testimonials"] and path != "/testimonials"
        pages.append(page)

    # home record uses fetched /
    home_meta = meta_of(home_soup, "/")
    home_page = {
        "path": "/",
        "kind": "home",
        "lastmod": lastmods.get("/index") or lastmods.get("/"),
        "noindex": False,
        "html": "",
        "show_reviews": True,
        "areas": True,
        **home_meta,
    }
    # replace if / was also in the list
    pages = [item for item in pages if item["path"] != "/"]
    pages.insert(0, home_page)

    posts = [item for item in pages if item["kind"] == "post"]

    def post_key(item):
        try:
            return datetime.strptime(item.get("date") or "", "%A, %B %d, %Y")
        except ValueError:
            return datetime.min

    posts.sort(key=post_key, reverse=True)
    order = {item["path"]: index for index, item in enumerate(posts)}
    pages.sort(key=lambda item: (item["kind"] != "home", item["kind"] == "post", order.get(item["path"], 0), item["path"]))

    about_page = next(item for item in pages if item["path"] == "/about")
    team_page = next(item for item in pages if item["path"] == "/our-team")
    about_tree = BeautifulSoup(about_page["html"], "lxml")
    meet = next(
        tag for tag in about_tree.find_all(["h2", "h3"])
        if tag.get_text(" ", strip=True) == "Meet the Team"
    )
    team_page["html"] = "".join([str(meet)] + [str(sib) for sib in meet.next_siblings])
    team_page["h1"] = "Meet the Team"
    team_page["strip_matching_heading"] = "Meet the Team"
    for image in BeautifulSoup(team_page["html"], "lxml").find_all("img"):
        src = image.get("src") or ""
        key = "img/" + src.split("img/", 1)[-1] if "img/" in src else ""
        if key in CATALOG:
            record("/our-team", "team member", key, "Same headshot and role as on the About page")

    copy_static()
    record("/", "header logo", "img/logo.webp", "Header, about 52px tall")
    record("/", "footer logo", "img/logo.webp", "Footer on a white pad, about 46px tall")
    record("/", "favicon", "img/favicon.png", "Browser icon, 227×227")
    record("/", "social image", "img/og.webp", "Open Graph image, 1200×630")

    for page in pages:
        if page["kind"] == "home":
            doc = render_home(page, home, reviews)
        elif page["kind"] == "blog":
            doc = render_blog(page, posts)
        elif page["kind"] == "post":
            doc = render_post(page, posts)
        elif page["kind"] == "listings":
            doc = render_listings(page)
        elif page["kind"] == "contact":
            doc = render_contact(page)
        elif page["kind"] == "mortgage":
            doc = render_mortgage(page)
        elif page["kind"] == "sitemap":
            doc = render_sitemap_page(page, pages)
        else:
            doc = render_standard(page, reviews)
        write_page(page["path"], doc)

    # /index alias
    index_doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<link rel="canonical" href="{ORIGIN}/">
<meta http-equiv="refresh" content="0; url=../">
<title>{esc(home_page['title'])}</title>
</head><body><p><a href="../">Rovira Property Management</a></p></body></html>
"""
    (OUT / "index" / "index.html").parent.mkdir(parents=True, exist_ok=True)
    (OUT / "index" / "index.html").write_text(index_doc, encoding="utf-8")

    not_found = shell(
        {
            "path": "/",
            "title": "Page not found | Rovira Property Management",
            "description": "",
            "canonical": ORIGIN + "/",
            "h1": "Page not found",
            "noindex": True,
            "hero_lead": "",
            "hero_sub": "",
        },
        '<section class="section"><div class="wrap"><h1>Page not found</h1><p><a class="btn" href="index.html">Home</a></p></div></section>',
        [],
    )
    (OUT / "404.html").write_text(not_found, encoding="utf-8")

    write_sitemap(pages)
    apply_launch_fixes(OUT)
    counts = write_images_md(pages)

    problems = []
    blob = "\n".join(path.read_text(encoding="utf-8", errors="replace") for path in OUT.rglob("*.html"))
    problems.extend(scan(blob, "html"))
    problems.extend(scan((OUT / "sitemap.xml").read_text(encoding="utf-8"), "sitemap"))
    if "FORM_ENDPOINT" not in (OUT / "assets" / "config.js").read_text(encoding="utf-8"):
        problems.append("missing FORM_ENDPOINT")
    missing_h1 = [page["path"] for page in pages if page["kind"] != "home" and not page.get("h1") and page["path"] != "/sitemap"]
    print("pages", len(pages), "posts", len(posts), "failed", failed)
    print("image counts", counts, "slots", len(SLOTS))
    print("missing h1", missing_h1)
    print("problems", problems)
    short = [page["path"] for page in pages if page["kind"] in ("page", "post", "pricing", "listings") and text_len(page.get("html") or "") < 40]
    print("short content", short)
    (ROOT / "src" / "build-summary.json").write_text(json.dumps({
        "pages": len(pages),
        "posts": len(posts),
        "failed": failed,
        "missing_h1": missing_h1,
        "short": short,
        "problems": problems,
        "counts": counts,
        "dropped": sorted(SKIP),
        "noindex": sorted(NOINDEX),
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
