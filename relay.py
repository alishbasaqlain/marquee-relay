"""Run a JSON batch in Chromium against the bundled local calendars."""
import json
import os
import sqlite3
from pathlib import Path

from playwright.sync_api import TimeoutError as BrowserTimeout, sync_playwright

from calendar_site import calendars
from ledger import CALENDARS, Journal, Show


def submit(page, port, board, show):
    try:
        page.goto(f'http://127.0.0.1:{port}/{board}')
        page.get_by_label('Reference').fill(show.code)
        page.get_by_label('Title').fill(show.title)
        page.get_by_label('Doors').fill(show.start)
        page.get_by_role('button', name='List performance').click()
        result = page.locator('output, #conflict')
        return result.inner_text(timeout=1500)
    except BrowserTimeout as exc:
        raise TimeoutError from exc


def run(items, folder, lose_first=False):
    tasks = []
    for item in items:
        destinations = item['boards']
        if not isinstance(destinations, list) or not destinations or not all(
                board in CALENDARS for board in destinations):
            raise ValueError('Choose City, Campus or both')
        show = Show(item['code'], item['title'], item['start'])
        tasks.extend((board, show) for board in destinations)

    folder.mkdir(parents=True, exist_ok=True)
    site = folder / 'calendars.db'
    journal = Journal(folder / 'journal.db')
    try:
        with calendars(site, lose_first) as port, sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv('CHROME_BIN'))
            page = browser.new_page()
            page.set_default_timeout(5000)

            def publish(board, show):
                return submit(page, port, board, show)

            for board, show in tasks:
                journal.deliver(board, show, publish)
            browser.close()
        log = journal.db.execute(
            'SELECT board,code,action,detail FROM history ORDER BY seq').fetchall()
        db = sqlite3.connect(site)
        try:
            rows = db.execute('SELECT * FROM listings ORDER BY start,board,code').fetchall()
        finally:
            db.close()
        result = dict(listings=rows, history=log)
        (folder / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        return result
    finally:
        journal.db.close()


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', type=Path)
    parser.add_argument('--out', type=Path, default=Path('out'))
    parser.add_argument('--lose-first', action='store_true')
    args = parser.parse_args()
    print(json.dumps(run(json.loads(args.batch.read_text(encoding='utf-8')),
                         args.out, args.lose_first), indent=2))
