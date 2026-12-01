"""Check report fidelity and controls, and save desktop/mobile screenshots."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote, urlparse
from playwright.sync_api import sync_playwright


def main(run):
    run = Path(run).resolve()
    target = run / "report.html"
    folder = run / "visual_qa"
    folder.mkdir(exist_ok=True)
    cases = json.loads((run / "cases.json").read_text())
    arms = json.loads((run / "manifest.json").read_text())["arms"]
    checks = []
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1100})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(target.as_uri())
        for case in cases:
            person = page.locator('article[data-person-id="' + case["id"] + '"]')
            assert person.count() == 1
            for arm in arms:
                path = run / "arms" / arm / "profiles" / (case["id"] + ".json")
                if not path.exists():
                    continue
                profile = json.loads(path.read_text())
                for field, text in profile["texts"].items():
                    element = person.locator('[data-field="' + field + '"] [data-arm="' + arm + '"] [data-text]')
                    assert element.text_content() == text, (case["id"], arm, field)
                    checks.append("exact text " + case["id"] + "/" + arm + "/" + field)
                for field in ("skills_and_expertise_list", "hobbies_and_interests_list"):
                    element = person.locator('[data-field="' + field + '"] [data-arm="' + arm + '"] li')
                    assert element.all_text_contents() == profile[field]
                    checks.append("exact list " + case["id"] + "/" + arm + "/" + field)
        for href in page.locator("a[href]").evaluate_all("nodes => nodes.map(n => n.getAttribute('href'))"):
            if not href.startswith(("http:", "https:", "#")):
                assert (run / unquote(urlparse(href).path)).exists(), href
        checks.append("local links resolve")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.screenshot(path=str(folder / "desktop.png"))
        page.select_option("#person-filter", cases[0]["id"])
        page.select_option("#field-filter", "persona")
        assert page.locator("article.person:visible").count() == 1
        assert page.locator("article.person:visible .field:visible").count() == 1
        assert page.locator("#visible-count").text_content() == "1 person"
        page.locator("article.person:visible").evaluate("node => node.scrollIntoView({block: 'start'})")
        page.screenshot(path=str(folder / "desktop_portrait.png"))
        checks.append("person and field filters")
        page.close()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(target.as_uri())
        page.select_option("#person-filter", cases[0]["id"])
        page.select_option("#field-filter", "persona")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("article.person:visible").evaluate("node => node.scrollIntoView({block: 'start'})")
        page.screenshot(path=str(folder / "mobile_portrait.png"))
        page.select_option("#person-filter", "all")
        page.select_option("#field-filter", "all")
        assert page.locator("article.person:visible").count() == len(cases)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        checks.append("filter reset and mobile overflow")
        assert errors == [], errors
        browser.close()
    bindings = json.loads((run / "report_sources.json").read_text())
    for relative, digest in bindings["sources"].items():
        assert hashlib.sha256((run / relative).read_bytes()).hexdigest() == digest
    report_sha = hashlib.sha256(target.read_bytes()).hexdigest()
    assert report_sha == bindings["report_sha256"]
    result = {"passed": True, "checks": len(checks), "check_details": checks,
              "page_errors": errors, "report_sha256": report_sha,
              "bound_source_count": len(bindings["sources"]),
              "screenshots": ["desktop.png", "desktop_portrait.png", "mobile_portrait.png"],
              "scope": "Exact display and UI checks; screenshots still need visual inspection. Not literary acceptance."}
    (folder / "qa.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "check_details"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True)
    main(parser.parse_args().run)
