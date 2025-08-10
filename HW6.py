# python
import json
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
from axe_playwright_python.sync_playwright import Axe

def run_lighthouse(url: str, out_dir: Path, preset: str = "desktop") -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    out_json = out_dir / f"lighthouse-{preset}.json"
    out_html = out_dir / f"lighthouse-{preset}.html"
    cmd = [
        "lighthouse", url,
        f"--preset={preset}",
        f"--output=json", f"--output=html",
        f"--output-path={out_dir/'lighthouse'}",
        "--quiet", "--chrome-flags=--headless=new"
    ]
    subprocess.run(cmd, check=True)
    return json.loads(out_json.read_text(encoding="utf-8"))

def audit_accessibility(page) -> list:
    axe = Axe(page)
    axe_results = axe.run()
    return axe_results["violations"]

def crawl_basic(page, base_url: str, max_links: int = 50) -> dict:
    page.goto(base_url, wait_until="networkidle")
    # базовые мета-данные
    meta = {
        "title": page.title(),
        "description": page.locator('meta[name="description"]').get_attribute("content") or "",
        "robots": page.locator('meta[name="robots"]').get_attribute("content") or "",
    }
    # сбор ссылок
    hrefs = page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
    hrefs = [h for h in hrefs if h.startswith(base_url)]
    return {"meta": meta, "links": hrefs[:max_links]}

def check_links(page, links: list) -> list:
    bad = []
    for href in links:
        resp = page.request.get(href)
        if not (200 <= resp.status <= 399):
            bad.append({"url": href, "status": resp.status})
    return bad

def prioritize(lh: dict, a11y: list, bad_links: list) -> dict:
    issues = []
    # Примеры правил (упростим)
    perf = lh["categories"]["performance"]["score"]
    if perf < 0.9:
        issues.append({"priority": "P1", "area": "perf", "msg": f"Performance score {perf:.2f} < 0.90"})
    # CLS пример
    items = lh["audits"].get("cumulative-layout-shift", {}).get("numericValue")
    if items and items > 0.25:
        issues.append({"priority": "P0", "area": "web-vitals", "msg": f"High CLS {items:.2f} (>0.25)"})
    # Доступность
    for v in a11y:
        impact = v.get("impact", "minor")
        prio = "P0" if impact in ("critical", "serious") else "P1"
        issues.append({"priority": prio, "area": "a11y", "msg": f"{v['id']}: {v['help']}"})
    # Битые ссылки
    for b in bad_links:
        issues.append({"priority": "P0", "area": "links", "msg": f"{b['url']} -> {b['status']}"})
    return {"issues": issues}

def main(url: str, out_dir: str = "reports"):
    out = Path(out_dir)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        base = crawl_basic(page, url)
        a11y = audit_accessibility(page)
        bad_links = check_links(page, base["links"])
        lh_desktop = run_lighthouse(url, out / "lh" / "desktop", "desktop")
        # lh_mobile = run_lighthouse(url, out / "lh" / "mobile", "mobile")  # опционально

        result = {
            "url": url,
            "meta": base["meta"],
            "a11y_violations": a11y,
            "bad_links": bad_links,
            "lighthouse": {"desktop": lh_desktop["categories"]},
            "prioritized": prioritize(lh_desktop, a11y, bad_links),
        }
        (out / "summary.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Готово! Итог в:", out / "summary.json")

        context.close()
        browser.close()

if __name__ == "__main__":
    main(url="https://example.com")