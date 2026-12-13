"""Port company pages from the prototype HTML into React. Run from the repo root."""

from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "design" / "Thankses_Workshop_Prototype_T&C.html"
CSS_TARGETS = [
    ROOT / "design" / "prototype.css",
    ROOT / "frontend" / "app" / "prototype.css",
]
OUT = ROOT / "frontend" / "components" / "company"

PAGES = ("about", "pricing", "contact", "terms", "privacy", "refund", "shipping", "transparency")
HASH_ROUTES = {
    "#about": "/about",
    "#pricing": "/pricing",
    "#contact": "/contact",
    "#terms": "/terms",
    "#privacy": "/privacy",
    "#refund": "/refund",
    "#shipping": "/shipping",
    "#transparency": "/transparency",
    "#landing": "/",
}
CLAUSE_9 = (
    "You agree to receive transactional messages about your payments, passes and account by email, SMS and WhatsApp."
)
CLAUSE_9_NEW = (
    "You agree to receive transactional messages about your payments, passes and account by email."
)
ATTRS = {
    "class": "className",
    "for": "htmlFor",
    "autocomplete": "autoComplete",
    "maxlength": "maxLength",
    "minlength": "minLength",
    "tabindex": "tabIndex",
    "rows": "rows",
    "novalidate": "noValidate",
    "crossorigin": "crossOrigin",
    "stroke-width": "strokeWidth",
    "stroke-linecap": "strokeLinecap",
    "stroke-linejoin": "strokeLinejoin",
    "stroke-opacity": "strokeOpacity",
    "fill-opacity": "fillOpacity",
    "fill-rule": "fillRule",
    "clip-rule": "clipRule",
    "stop-color": "stopColor",
    "stop-opacity": "stopOpacity",
    "font-size": "fontSize",
    "text-anchor": "textAnchor",
}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
BOOLS = {"disabled", "required", "hidden", "checked", "selected", "novalidate", "noValidate"}


def jsx_text(value: str) -> str:
    value = value.replace("{", "{'{'}" ).replace("}", "{'}'}")
    return value


def jsx_attr(name: str, value: str | None) -> str:
    key = ATTRS.get(name, name)
    if key in BOOLS or name in BOOLS:
        return key if value is None or value == "" or value == name else f"{key}={{{str(value != 'false').lower()}}}"
    if value is None:
        return key
    if key in {"maxLength", "minLength", "tabIndex", "rows"} and re.fullmatch(r"-?\d+", value):
        return f"{key}={{{value}}}"
    if name == "href" and value in HASH_ROUTES:
        value = HASH_ROUTES[value]
    escaped = value.replace("&", "&amp;").replace('"', "&quot;")
    return f'{key}="{escaped}"'


class JsxParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = dict(attrs)
        if tag == "i" and data.get("class") == "stk" and "data-stk" in data:
            kind, _, variant = data["data-stk"].partition("-")
            variant_attr = f' variant="{variant}"' if variant else ""
            self.parts.append(f'<Sticker kind="{kind}"{variant_attr} />')
            self.skip += 1
            return
        if self.skip:
            return
        rendered = " ".join(jsx_attr(name, value) for name, value in attrs)
        gap = " " if rendered else ""
        if tag in VOID:
            self.parts.append(f"<{tag}{gap}{rendered} />")
        else:
            self.parts.append(f"<{tag}{gap}{rendered}>")

    def handle_endtag(self, tag: str) -> None:
        if self.skip:
            self.skip -= 1
            return
        if tag not in VOID:
            self.parts.append(f"</{tag}>")

    def handle_data(self, data: str) -> None:
        if self.skip or not data:
            return
        self.parts.append(jsx_text(data))

    def handle_entityref(self, name: str) -> None:
        self.handle_data(html.unescape(f"&{name};"))

    def handle_charref(self, name: str) -> None:
        self.handle_data(html.unescape(f"&#{name};"))


def article_html(page: str, raw: str) -> str:
    match = re.search(
        rf'<section class="screen" id="{page}"[^>]*>.*?<article class="legal">(.*?)</article>',
        raw,
        re.S,
    )
    if not match:
        raise SystemExit(f"missing article for {page}")
    return apply_edits(page, match.group(1).strip())


def apply_edits(page: str, body: str) -> str:
    """Approved copy fixes and the public hides. The screenshot baseline uses the same edits."""
    body = body.replace(CLAUSE_9, CLAUSE_9_NEW, 1)
    body = body.replace("see clause 19 above", "see clause 19 below")
    body = body.replace("latest version, We will", "latest version. We will")
    body = body.replace(
        "college or institution name, its Google Maps link and, if we ask, proof of enrolment.",
        "college or institution name and its Google Maps link.",
    )
    body = body.replace("<li>Smart QR standees as print-ready digital files</li>", "")
    body = body.replace(
        "<div><dt>Smart QR standees</dt><dd>Supplied as print-ready digital files from your account. Printing and any physical standee are arranged by you.</dd></div>",
        "",
    )
    body = body.replace(
        "appreciation pages, smart QR standees and appreciation links",
        "appreciation pages and appreciation links",
    )
    body = body.replace("Share your link or print your QR standee at events", "Share your link at events")
    body = body.replace('through the <a href="#contact">contact form</a> or at ', "at ")
    body = body.replace('through our <a href="#contact">contact form</a> or by emailing ', "by emailing ")
    body = body.replace(
        "Use the “Refund request” topic on our <a href=\"#contact\">contact form</a>, or email ",
        "Email ",
    )
    body = body.replace("through the contact form or by email", "by email")
    body = body.replace(
        "Use the “Data request” topic on our <a href=\"#contact\">contact form</a>, or email ",
        "Email ",
    )
    if page == "contact":
        body = re.sub(r'<form id="contactForm".*?</form>', "", body, count=1, flags=re.S)
    if page == "pricing":
        plans = list(re.finditer(r'<section class="plan">.*?</section>', body, re.S))
        if len(plans) < 2:
            raise SystemExit("pricing page is missing the workshop seat card")
        seat = plans[1]
        body = body[: seat.start()] + body[seat.end() :]
    return body


def to_jsx(fragment: str) -> str:
    parser = JsxParser()
    parser.feed(fragment)
    parser.close()
    text = "".join(parser.parts)
    text = re.sub(r">\s+<", ">\n<", text)
    return text.strip()


def title_of(fragment: str) -> str:
    match = re.search(r"<h1>(.*?)</h1>", fragment, re.S)
    if not match:
        return "Thankses"
    plain = re.sub(r"<[^>]+>", "", match.group(1))
    return html.unescape(plain).replace("\n", " ").strip()


def description_of(fragment: str) -> str:
    for match in re.finditer(r"<p(?![^>]*class=\"upd\")(?:\s[^>]*)?>(.*?)</p>", fragment, re.S):
        plain = re.sub(r"<[^>]+>", "", match.group(1))
        plain = html.unescape(re.sub(r"\s+", " ", plain)).strip()
        if plain:
            return plain[:160]
    return "Thankses"


def main() -> None:
    raw = SOURCE.read_text(encoding="utf-8")
    css = raw.split("<style>", 1)[1].split("</style>", 1)[0].strip() + "\n"
    for target in CSS_TARGETS:
        target.write_text(css, encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    needs_sticker = False
    for page in PAGES:
        fragment = article_html(page, raw)
        jsx = to_jsx(fragment)
        jsx = jsx.replace(
            "<p className=\"upd\">Last updated: December 13, 2026</p>",
            "<p className=\"upd\">Last updated: {legalUpdatedLabel()}</p>",
        )
        if "<Sticker " in jsx:
            needs_sticker = True
        title = title_of(fragment)
        description = description_of(fragment)
        sticker_import = 'import { Sticker } from "./sticker";\n' if "<Sticker " in jsx else ""
        updated_import = (
            'import { legalUpdatedLabel } from "../../lib/site";\n' if "legalUpdatedLabel()" in jsx else ""
        )
        component = page.title() + "Page"
        (OUT / f"{page}-page.tsx").write_text(
            f"""import type {{ Metadata }} from "next";

{updated_import}import {{ CompanyFrame }} from "./frame";
{sticker_import}
export const metadata: Metadata = {{
  title: {title!r},
  description: {description!r},
  alternates: {{ canonical: "/{page}" }},
}};

export function {component}() {{
  return (
    <CompanyFrame id="{page}">
      {jsx}
    </CompanyFrame>
  );
}}
""",
            encoding="utf-8",
        )
        route = ROOT / "frontend" / "app" / page
        route.mkdir(parents=True, exist_ok=True)
        (route / "page.tsx").write_text(
            f"""import {{ {component} }} from "../../components/company/{page}-page";

export {{ metadata }} from "../../components/company/{page}-page";

export default function Page() {{
  return <{component} />;
}}
""",
            encoding="utf-8",
        )
    if not needs_sticker:
        raise SystemExit("pricing stickers were not ported")
    check_fidelity(raw)
    print("ported", ", ".join(PAGES))


def classes_of(fragment: str) -> list[str]:
    return re.findall(r'class="([^"]*)"', fragment)


def check_fidelity(raw: str) -> None:
    for page in PAGES:
        fragment = article_html(page, raw)
        expected = [name for name in classes_of(fragment) if name != "stk"]
        source = (OUT / f"{page}-page.tsx").read_text(encoding="utf-8")
        actual = re.findall(r'className="([^"]*)"', source)
        stickers = source.count("<Sticker ")
        prototype_stickers = fragment.count('class="stk"')
        if expected != actual or stickers != prototype_stickers:
            raise SystemExit(f"fidelity mismatch on {page}: classes {expected != actual}, stickers {stickers} vs {prototype_stickers}")
        if page == "terms" and "by email, SMS and WhatsApp" in source:
            raise SystemExit("clause 9 still mentions SMS and WhatsApp")
        if "December 13, 2026" in source:
            raise SystemExit(f"{page} still has a pasted last-updated date")
        if page != "contact" and "legalUpdatedLabel()" not in source:
            raise SystemExit(f"{page} is missing the shared last-updated date")
        if "Anjali" in source or "(demo)" in source:
            raise SystemExit(f"sample or demo text in {page}")
    frame = (OUT / "frame.tsx").read_text(encoding="utf-8")
    footer = (OUT / "footer.tsx").read_text(encoding="utf-8")
    for required in ("screen", "lg", "legal", "brand", "back"):
        if f'className="{required}"' not in frame and f'className="{required} ' not in frame:
            raise SystemExit(f"frame is missing {required}")
    for required in ("foot", "fgrid", "fcol fbrand", "lf-brand", "fbase"):
        if required not in footer:
            raise SystemExit(f"footer is missing {required}")
    joined = "\n".join((OUT / f"{page}-page.tsx").read_text(encoding="utf-8") for page in PAGES)
    for banned in (
        "clause 19 above",
        "latest version, We",
        "proof of enrolment",
        "Smart QR standees",
        "print your QR standee",
        "contact form",
        "early bird until",
        "cfSend",
    ):
        if banned in joined:
            raise SystemExit(f"public copy still contains {banned}")
    print("fidelity class structure matches the prototype")


if __name__ == "__main__":
    main()
