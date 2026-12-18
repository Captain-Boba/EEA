"""Focused main-table browser regression against a read-only local Atlas.

Run with PYTHONPATH=src; requires the existing Playwright installation.
Community writes and browser logs are isolated; no external requests/imports.
"""
from __future__ import annotations

import argparse
import os
import tempfile
import threading
from datetime import date
from pathlib import Path

from playwright.sync_api import sync_playwright

from electricity_atlas.server import create_server


def check(db: Path, artifacts: Path) -> None:
    artifacts.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="eea-summary-") as directory:
        server = create_server(db.resolve(), "127.0.0.1", 0,
                               community_path=Path(directory) / "community.sqlite3", require_existing_db=True)
        server.RequestHandlerClass.log_message = lambda *args: None
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True, env={**os.environ,
                    "CHROME_LOG_FILE": str((artifacts / "chromium.log").resolve())})
                context = browser.new_context(viewport={"width": 1920, "height": 1080}, reduced_motion="reduce")
                context.route("https://**/*", lambda route: route.abort())
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                base = f"http://127.0.0.1:{server.server_port}"

                def ready():
                    page.wait_for_function("document.querySelectorAll('#summary-body tr').length > 0 && timeseriesData?.countries?.length > 0")

                def period(year, month=None):
                    page.evaluate("""async ([year,month]) => {
                        document.getElementById('year').value=year;
                        document.getElementById('period-type').value=month ? 'month' : 'year';
                        if(month) document.getElementById('month').value=month;
                        await loadSummary();
                    }""", [year, month])

                page.goto(base + "/?lang=de")
                ready()
                period(2025)
                assert page.locator("#summary-head th").count() == 13  # leading header spans rank + country
                assert page.locator("#summary-body tr").count() == 10
                page.locator("#summary-toggle").click()
                assert page.locator("#summary-body tr").count() == 31
                page.wait_for_function("!document.querySelector('#summary-table-region.table-disclosure-animating')")
                household = 'household_electricity_price_eur_mwh'
                for metric in ('wind_share_pct', 'solar_share_pct', household):
                    for direction in ('1', '-1'):
                        page.locator(f'#summary-head [data-sort-key="{metric}"][data-sort-direction="{direction}"]').click()
                        assert page.evaluate("""([key,direction]) => {
                            const actual=[...document.querySelectorAll('#summary-body tr')].map(row=>row.dataset.countryRow);
                            return JSON.stringify(actual)===JSON.stringify(sortRows(data,key,Number(direction)).map(row=>row.country_code));
                        }""", [metric, direction])
                    # Missing values must not acquire an ordinal rank.
                    assert page.evaluate("""key=>data.filter(row=>row[key]==null).every(row=>
                        document.querySelector(`[data-country-row="${row.country_code}"] .table-rank`).textContent==='—')""", metric)
                missing = page.evaluate("key=>data.filter(row=>row[key]==null).map(row=>row.country_code)", household)
                for code in missing:
                    assert page.locator(f'[data-country-row="{code}"] [data-metric="{household}"]').inner_text() == '—'
                # No second EUR/MWh -> ct/kWh conversion in the table.
                de_value = page.evaluate("data.find(row=>row.country_code==='DE').household_electricity_price_eur_mwh")
                assert page.locator(f'[data-country-row="DE"] [data-metric="{household}"]').inner_text() == f'{de_value:.2f}'.replace('.', ',')
                print(f"PASS annual: 12 metrics, 31 countries, household DE {de_value:.2f} ct/kWh, missing: {missing}", flush=True)

                for lang in ('de', 'en'):
                    if lang == 'en':
                        page.locator('[data-language="en"]').click()
                        ready()
                        page.wait_for_function("summaryExpanded && sortKey==='household_electricity_price_eur_mwh'")
                        # Let the language-switch viewport restoration finish before screenshots.
                        page.wait_for_timeout(1000)
                    for width in (1280, 1536, 1920, 2560):
                        page.set_viewport_size({"width": width, "height": 1080})
                        page.evaluate("window.scrollTo({top:document.querySelector('#summary-section').getBoundingClientRect().top+window.scrollY-document.querySelector('.controls').offsetHeight-12,behavior:'instant'})")
                        page.wait_for_timeout(200)
                        # The visible actions and values must fit their own cells.
                        overflow = page.locator('#summary-table').evaluate("""table => [...table.querySelectorAll('th,td')].filter(cell=>
                            cell.scrollWidth>cell.clientWidth+1).map(cell=>cell.textContent)""")
                        assert not overflow, (width, lang, overflow)
                        buttons = page.locator('#summary-table .map-column-action').evaluate_all("buttons=>buttons.map(button=>({text:button.textContent,width:button.clientWidth,scroll:button.scrollWidth,padding:getComputedStyle(button).padding,font:getComputedStyle(button).font}))")
                        assert all(button['scroll'] <= button['width'] + 1 for button in buttons), (width, lang, buttons)
                        alignment = page.evaluate("""() => {
                            const heads=[...document.querySelectorAll('#summary-head th')];
                            const cells=[...document.querySelector('#summary-body tr').children];
                            return heads.every((head,i)=>Math.abs(head.getBoundingClientRect().x-cells[i ? i+1 : 0].getBoundingClientRect().x)<1);
                        }""")
                        assert alignment, (width, lang, page.evaluate("[...document.querySelectorAll('#summary-head th')].map(el=>el.getBoundingClientRect().x)"), page.evaluate("[...document.querySelector('#summary-body tr').children].map(el=>el.getBoundingClientRect().x)"))
                        page.screenshot(path=str(artifacts / f'summary-{lang}-{width}.png'), animations="disabled")
                    # Sticky header must remain below, not underneath, global controls.
                    page.evaluate("window.scrollTo(0,document.querySelector('#summary-table').getBoundingClientRect().top+window.scrollY+200)")
                    assert page.locator('#summary-head th').first.evaluate("el=>getComputedStyle(el).position") == 'sticky'
                    assert page.locator('#summary-head th').first.bounding_box()['y'] >= page.locator('.controls').bounding_box()['y'] + page.locator('.controls').bounding_box()['height'] - 2
                print("PASS DE/EN state retention and table geometry at 1280/1536/1920/2560", flush=True)

                period(2025, 7)
                assert page.locator('#summary-head th').count() == 11
                assert page.locator(f'#summary-head [data-sort-key="{household}"]').count() == 0
                assert page.evaluate("sortKey") == 'generation_twh'
                for metric in ('wind_share_pct', 'solar_share_pct'):
                    # Source revisions can fill historical gaps. Check every rendered cell against the loaded data.
                    assert page.evaluate("""key=>data.every(row=>{
                        const cell=document.querySelector(`[data-country-row="${row.country_code}"] [data-metric="${key}"]`);
                        const expected=row[key]==null ? '—' : row[key].toLocaleString('en-GB',
                            {minimumFractionDigits:1, maximumFractionDigits:1});
                        return cell?.textContent.trim()===expected;
                    })""", metric), metric
                    page.locator(f'#summary-head [data-map-metric="{metric}"]').click()
                    page.wait_for_function('metric=>mapMetricId===metric', arg=metric)
                page.locator('#summary-section').screenshot(path=str(artifacts / 'summary-monthly.png'))
                print("PASS monthly: 10 metrics, no annual-only columns, sort reset, wind/solar values, new map actions", flush=True)

                period(date.today().year)
                assert page.locator('#summary-body .table-rank').all_text_contents() == ['—'] * 31
                assert page.evaluate("data.every(row=>Array.isArray(row.generation_months))")
                assert page.locator('.summary-period').count() == 31
                page.locator('#summary-section').screenshot(path=str(artifacts / 'summary-ytd.png'))
                period(date.today().year, date.today().month)
                assert page.locator('#summary-body .table-rank').all_text_contents() == ['—'] * 31
                assert not errors, errors
                print("PASS YTD observed generation months and provisional month without misleading ranks; no browser errors", flush=True)
                browser.close()
        finally:
            server.shutdown()
            worker.join(timeout=5)
            server.server_close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=Path('data/atlas.sqlite3'))
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    check(args.db, args.artifacts)
