#!/usr/bin/env python3
"""
Compare one screen of the reference prototype with the same screen in your app.

It loads both pages in a real browser at several widths, walks every visible element
inside the screen, and reports: missing or extra elements, text differences, position
and size differences, and computed-style differences (font, spacing, colour, radius,
shadow...). It also screenshots both and reports the percentage of different pixels at
each scroll position.

Usage (example for the landing page):
  pip install playwright pillow && playwright install chromium
  python3 fidelity_check.py \
      --ref "file:///abs/path/Thankses_Workshop_Prototype_T_C.html#landing" --ref-root "#landing" \
      --app "http://localhost:3000/w/claude-workshop" --app-root "#landing" \
      --out fidelity-out

--ref-root / --app-root are CSS selectors of the screen's root element (the
<section class="screen" id="landing"> in the prototype). Use --scroller to name the
element that scrolls (defaults to the root).
NOTE: run it on a machine with internet access so the Google Fonts (Inter, Inter Tight, Instrument Serif) load in the reference; if fonts fail to load the comparison is not meaningful.
Exit code is 1 when differences are found, so it can run in CI.
"""
import argparse, json, os, sys
from playwright.sync_api import sync_playwright

VIEWPORTS = [(375, 812), (406, 860), (768, 1024), (1024, 768), (1280, 800), (1440, 900), (1920, 1080)]
STYLE_PROPS = [
    "display", "position", "flexDirection", "justifyContent", "alignItems", "gap", "rowGap", "columnGap",
    "gridTemplateColumns", "fontFamily", "fontSize", "fontWeight", "fontStyle", "lineHeight", "letterSpacing",
    "textTransform", "textAlign", "color", "backgroundColor", "backgroundImage", "opacity",
    "paddingTop", "paddingRight", "paddingBottom", "paddingLeft", "marginTop", "marginRight", "marginBottom",
    "marginLeft", "borderTopWidth", "borderTopColor", "borderRadius", "boxShadow", "width", "height",
    "maxWidth", "minHeight", "overflow", "zIndex", "transform",
]
DISABLE_MOTION = "*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}"

COLLECT = """
([rootSel, props]) => {
  const root = document.querySelector(rootSel);
  if (!root) return {error: 'root not found: ' + rootSel};
  const rr = root.getBoundingClientRect();
  const out = [];
  const sig = el => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') +
      (el.classList.length ? '.' + [...el.classList].filter(c => !/^(css-|_|jsx-|__)/.test(c)).slice(0, 2).join('.') : '');
  function walk(el, path) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = el.getBoundingClientRect();
    const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join(' ').replace(/\\s+/g, ' ').trim();
    const style = {}; props.forEach(p => style[p] = cs[p]);
    out.push({path, tag: el.tagName.toLowerCase(), text: own.slice(0, 120),
      x: Math.round(r.left - rr.left), y: Math.round(r.top - rr.top + root.scrollTop),
      w: Math.round(r.width * 10) / 10, h: Math.round(r.height * 10) / 10, style});
    const seen = {};
    [...el.children].forEach(ch => {
      if (['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(ch.tagName)) return;
      const s = sig(ch); seen[s] = (seen[s] || 0) + 1;
      walk(ch, path + ' > ' + s + '[' + seen[s] + ']');
    });
  }
  walk(root, sig(root));
  return {items: out, scrollHeight: root.scrollHeight, clientHeight: root.clientHeight};
}
"""


def load(page, url, root, scroller, hide_bar=False):
    page.goto(url, wait_until="networkidle")
    page.add_style_tag(content=DISABLE_MOTION + ("#bar{display:none!important}" if hide_bar else ""))
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(400)
    return page.evaluate(COLLECT, [root, STYLE_PROPS])


def num(v):
    try:
        return float(str(v).replace("px", ""))
    except Exception:
        return None


def diff_items(a, b, tol):
    A = {i["path"]: i for i in a}
    B = {i["path"]: i for i in b}
    res = {"missing_in_app": [], "extra_in_app": [], "text": [], "box": [], "style": []}
    for p, ia in A.items():
        ib = B.get(p)
        if not ib:
            res["missing_in_app"].append(p); continue
        import re
        live = re.search(r"\d{1,2}:\d{2}:\d{2}", ia["text"] + ib["text"])  # countdown timers tick; ignore
        if ia["text"] != ib["text"] and not live:
            res["text"].append({"path": p, "ref": ia["text"], "app": ib["text"]})
        bd = {k: (ia[k], ib[k]) for k in ("x", "y", "w", "h") if abs(ia[k] - ib[k]) > tol}
        if bd:
            res["box"].append({"path": p, "diff": bd})
        sd = {}
        for k, va in ia["style"].items():
            vb = ib["style"][k]
            if va != vb:
                na, nb = num(va), num(vb)
                if na is not None and nb is not None and abs(na - nb) <= tol:
                    continue
                sd[k] = (va, vb)
        if sd:
            res["style"].append({"path": p, "diff": sd})
    for p in B:
        if p not in A:
            res["extra_in_app"].append(p)
    return res


def shots(pr, pa, ref_root, app_root, ref_scroll, app_scroll, vp, out, tag):
    from PIL import Image, ImageChops
    rows = []
    h = vp[1]
    mh = max(pr.evaluate("s=>document.querySelector(s).scrollHeight", ref_scroll),
             pa.evaluate("s=>document.querySelector(s).scrollHeight", app_scroll))
    y, n = 0, 0
    while y < mh and n < 12:
        for pg, sel in ((pr, ref_scroll), (pa, app_scroll)):
            pg.evaluate("([s,y])=>{document.querySelector(s).scrollTop=y}", [sel, y])
        pr.wait_for_timeout(120)
        f1, f2 = os.path.join(out, f"{tag}_ref_{n}.png"), os.path.join(out, f"{tag}_app_{n}.png")
        pr.screenshot(path=f1); pa.screenshot(path=f2)
        i1, i2 = Image.open(f1).convert("RGB"), Image.open(f2).convert("RGB")
        if i1.size != i2.size:
            i2 = i2.resize(i1.size)
        d = ImageChops.difference(i1, i2).convert("L").point(lambda v: 255 if v > 24 else 0)
        pct = 100 * sum(1 for v in d.tobytes() if v) / (d.size[0] * d.size[1])
        d.save(os.path.join(out, f"{tag}_diff_{n}.png"))
        rows.append({"scrollTop": y, "different_pixels_pct": round(pct, 3)})
        y += int(h * 0.85); n += 1
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True); ap.add_argument("--app", required=True)
    ap.add_argument("--ref-root", default="#landing"); ap.add_argument("--app-root", default="#landing")
    ap.add_argument("--ref-scroller"); ap.add_argument("--app-scroller")
    ap.add_argument("--out", default="fidelity-out"); ap.add_argument("--tol", type=float, default=1.0)
    ap.add_argument("--chrome", help="path to a Chrome/Chromium executable (optional)")
    ap.add_argument("--max-pct", type=float, default=0.1)
    ap.add_argument("--ref-bar", choices=["hide", "keep"], default="hide",
                    help="The prototype shows a 37px black demo bar above 768px wide, which makes its app area 37px shorter than the real browser window and changes cqh-based sizes. Default hides it so both sides have the same height.")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    bad = False
    report = {}
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=a.chrome) if a.chrome else p.chromium.launch()
        for vp in VIEWPORTS:
            tag = f"{vp[0]}x{vp[1]}"
            ctx1 = br.new_context(viewport={"width": vp[0], "height": vp[1]})
            ctx2 = br.new_context(viewport={"width": vp[0], "height": vp[1]})
            pr, pa = ctx1.new_page(), ctx2.new_page()
            ra = load(pr, a.ref, a.ref_root, a.ref_scroller, hide_bar=(a.ref_bar == "hide"))
            rb = load(pa, a.app, a.app_root, a.app_scroller)
            if "error" in ra or "error" in rb:
                print(tag, "ERROR", ra.get("error"), rb.get("error")); bad = True; continue
            d = diff_items(ra["items"], rb["items"], a.tol)
            px = shots(pr, pa, a.ref_root, a.app_root, a.ref_scroller or a.ref_root,
                       a.app_scroller or a.app_root, vp, a.out, tag)
            worst = max(r["different_pixels_pct"] for r in px)
            report[tag] = {"counts": {k: len(v) for k, v in d.items()}, "pixels": px, "details": d}
            flag = any(d[k] for k in d) or worst > a.max_pct
            bad = bad or flag
            print(f"[{tag}] {'DIFF' if flag else 'OK  '} missing={len(d['missing_in_app'])} extra={len(d['extra_in_app'])} "
                  f"text={len(d['text'])} box={len(d['box'])} style={len(d['style'])} worst_pixels={worst}%")
            for k in ("missing_in_app", "extra_in_app"):
                for x in d[k][:5]: print("   ", k, x)
            for x in d["text"][:5]: print("    text", x)
            for x in d["style"][:8]: print("    style", x["path"], x["diff"])
            for x in d["box"][:8]: print("    box  ", x["path"], x["diff"])
            ctx1.close(); ctx2.close()
        br.close()
    json.dump(report, open(os.path.join(a.out, "report.json"), "w"), indent=1)
    print("\nFull report:", os.path.join(a.out, "report.json"), "| images in", a.out)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
