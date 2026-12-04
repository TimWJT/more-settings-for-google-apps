"""Load dist/chrome in Playwright's Chromium and check the popup and the pages.

    python tools/build.py && python tools/test_chrome.py [--headed]

Uses public files that open without signing in (Docs, Sheets, Slides). Gmail and private files
need a signed-in profile and are not covered here.
"""
import pathlib
import sys
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXT = ROOT / 'dist' / 'chrome'
PAGES = {
    'appDocs': 'https://docs.google.com/document/d/1KRojiWCAnhdsMItPaN_whV7e5InfaeGbqpHGkspf02I/edit',
    'appSheets': 'https://docs.google.com/spreadsheets/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms/edit',
    'appSlides': 'https://docs.google.com/presentation/d/1EAYk18WDjIG-zp_0vLm3CsfQh_i8eXc67Jo2O9C6Vuc/edit',
}
fails = []


def check(name, ok, extra=''):
    print(('PASS ' if ok else 'FAIL ') + name + (f'  ({extra})' if extra and not ok else ''))
    if not ok:
        fails.append(name)


def load_ext(ctx):
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    return ctx.new_cdp_session(pg).send('Extensions.loadUnpacked', {'path': str(EXT)})['id']


def attrs(pg):
    return pg.evaluate("""() => Object.fromEntries([...document.documentElement.attributes]
        .filter(a => a.name.startsWith('data-msgd')).map(a => [a.name, a.value]))""")


def html_filter(pg):
    return pg.evaluate("getComputedStyle(document.documentElement).filter")


def main():
    headed = '--headed' in sys.argv
    with tempfile.TemporaryDirectory() as prof, sync_playwright() as p:
        # Installed Google Chrome with a throwaway profile. Chrome no longer takes --load-extension,
        # so the unpacked build is loaded over the DevTools protocol (Extensions.loadUnpacked).
        ctx = p.chromium.launch_persistent_context(
            prof, channel='chrome', headless=not headed, viewport={'width': 1280, 'height': 800},
            ignore_default_args=['--disable-extensions'],
            args=['--enable-unsafe-extension-debugging'])
        eid = ctx.browser.new_browser_cdp_session().send('Extensions.loadUnpacked', {'path': str(EXT)})['id']             if ctx.browser else load_ext(ctx)
        print('extension id', eid)

        errors = []
        pop = ctx.new_page()
        pop.on('pageerror', lambda e: errors.append(str(e)))
        pop.on('console', lambda m: m.type == 'error' and errors.append(m.text))
        pop.set_viewport_size({'width': 780, 'height': 600})
        pop.goto(f'chrome-extension://{eid}/popup.html')
        pop.wait_for_selector('.tab')
        store = lambda: pop.evaluate('chrome.storage.local.get(null)')

        doc = ctx.new_page()
        doc.on('pageerror', lambda e: errors.append('doc: ' + str(e)))
        doc.goto(PAGES['appDocs'], wait_until='domcontentloaded')
        doc.wait_for_timeout(4000)
        a = attrs(doc)
        check('Docs: dark on by default', 'data-msgd-off' not in a and a.get('data-msgd-app') == 'appDocs', a)
        check('Docs: html has the filter', 'invert' in html_filter(doc), html_filter(doc))
        check('Docs: hide Gemini / Help me / side panel on by default',
              all(k in a for k in ('data-msgd-nogemini', 'data-msgd-nohelpme', 'data-msgd-noside')), a)
        doc.screenshot(path=str(ROOT / 'dist' / 'test-docs-dark.png'))

        def live(name, action, want):
            action()
            doc.wait_for_timeout(400)
            got = attrs(doc)
            check(name, want(got), got)

        pop.bring_to_front()
        # Master switch
        master = pop.locator('#master input')
        live('Dark mode switch off -> page light', lambda: master.click(force=True), lambda g: 'data-msgd-off' in g)
        check('Docs: filter gone when off', 'invert' not in html_filter(doc), html_filter(doc))
        live('Dark mode switch on -> page dark', lambda: master.click(force=True), lambda g: 'data-msgd-off' not in g)

        # Docs tab selects
        for key, values in (('level', ['soft', 'grey', 'black', 'charcoal']),
                            ('docPage', ['dim', 'white', 'dark']),
                            ('imageMode', ['dim', 'flip', 'real'])):
            attr = {'level': 'data-msgd-level', 'docPage': 'data-msgd-page', 'imageMode': 'data-msgd-img'}[key]
            for v in values:
                live(f'{key} = {v}', lambda: pop.select_option(f'#sel-{key}', v), lambda g, v=v: g.get(attr) == v)

        # Swatches -> custom page
        sw = pop.locator('.swatch')
        check('7 colour swatches', sw.count() == 7, sw.count())
        for i in range(sw.count()):
            live(f'swatch {i + 1} -> My colours', lambda: sw.nth(i).click(),
                 lambda g: g.get('data-msgd-page') == 'custom')
            check(f'swatch {i + 1} pressed', sw.nth(i).get_attribute('aria-pressed') == 'true')
        check('SVG filter added', doc.evaluate("!!document.getElementById('msgd-page-map')"))
        doc.screenshot(path=str(ROOT / 'dist' / 'test-docs-custom.png'))
        hexbg = pop.locator('#hex-pageBg')
        hexbg.fill('zzz'); hexbg.press('Enter')
        check('bad hex shows error', pop.locator('#hex-err').is_visible())
        hexbg.fill('123456'); hexbg.press('Enter')
        pop.wait_for_timeout(200)
        check('good hex saved', store()['pageBg'] == '#123456' and not pop.locator('#hex-err').is_visible())

        # Dark in: per app
        for key in ('appDocs', 'appSheets', 'appSlides', 'appForms'):
            box = pop.locator('.check', has_text=key[3:]).locator('input')
            box.click(force=True)
            pop.wait_for_timeout(150)
            off = store()[key] is False
            if key == 'appDocs':
                doc.wait_for_timeout(300)
                check('untick Docs -> this doc light', 'data-msgd-off' in attrs(doc))
            box.click(force=True)
            pop.wait_for_timeout(150)
            check(f'Dark in {key[3:]} toggles', off and store()[key] is True)
        check('Docs dark again', 'data-msgd-off' not in attrs(doc))

        # Hide switches
        for key, attr in (('Gemini', 'data-msgd-nogemini'), ('"Help me" chips', 'data-msgd-nohelpme'),
                          ('Meet button', 'data-msgd-nomeet'), ('Side panel', 'data-msgd-noside')):
            sw_ = pop.locator('#panel-docs .row').filter(has=pop.locator('.name', has_text=key)).locator('input')
            before = attr in attrs(doc)
            live(f'Hide {key} toggles', lambda: sw_.click(force=True), lambda g: (attr in g) != before)
            live(f'Hide {key} back', lambda: sw_.click(force=True), lambda g: (attr in g) == before)

        # Gmail tab (settings only; Gmail itself needs sign-in)
        pop.click('#tab-gmail')
        check('Gmail tab shows', pop.locator('#panel-gmail').is_visible())
        pop.locator('#panel-gmail .row', has_text='Dark emails').locator('input').click(force=True)
        pop.wait_for_timeout(150)
        check('Dark emails toggles', store()['appGmail'] is False)
        pop.locator('#panel-gmail .row', has_text='Dark emails').locator('input').click(force=True)
        for v in ('charcoal', 'black', 'gmail'):
            pop.select_option('#sel-mailLevel', v); pop.wait_for_timeout(100)
            check(f'mailLevel = {v}', store()['mailLevel'] == v)
        pop.select_option('#sel-mailImages', 'flip'); pop.wait_for_timeout(100)
        check('mailImages = flip', store()['mailImages'] == 'flip')
        pop.select_option('#sel-mailImages', 'real')
        pop.locator('#panel-gmail .row').filter(has=pop.locator('.name', has_text='Gemini')).locator('input').click(force=True)
        pop.wait_for_timeout(150)
        check('Gmail hide Gemini toggles', store()['mailHideGemini'] is True)
        pop.locator('#panel-gmail .row').filter(has=pop.locator('.name', has_text='Gemini')).locator('input').click(force=True)

        # General tab
        pop.click('#tab-general')
        live('Thin scrollbars on', lambda: pop.locator('#panel-general input').click(force=True),
             lambda g: 'data-msgd-thin' in g)
        live('Thin scrollbars off', lambda: pop.locator('#panel-general input').click(force=True),
             lambda g: 'data-msgd-thin' not in g)

        # Keyboard tabs
        pop.focus('#tab-general'); pop.keyboard.press('ArrowRight')
        check('Arrow keys move tabs', pop.locator('#panel-docs').is_visible())

        # Power button
        live('Power off -> page untouched', lambda: pop.click('#power'),
             lambda g: list(g) == ['data-msgd-off'])
        check('Power off card shown', pop.locator('#off-bar').is_visible())
        pop.wait_for_timeout(100)
        pop.screenshot(path=str(ROOT / 'dist' / 'test-popup-off.png'))
        live('Power on -> dark again', lambda: pop.click('#power'), lambda g: 'data-msgd-off' not in g)

        # Settings survive a reload
        doc.reload(wait_until='domcontentloaded'); doc.wait_for_timeout(3000)
        check('After reload still dark with custom colours', attrs(doc).get('data-msgd-page') == 'custom')

        # Other apps
        for app in ('appSheets', 'appSlides'):
            pg = ctx.new_page()
            pg.on('pageerror', lambda e: errors.append(app + ': ' + str(e)))
            pg.goto(PAGES[app], wait_until='domcontentloaded'); pg.wait_for_timeout(4000)
            a = attrs(pg)
            check(f'{app[3:]}: dark', a.get('data-msgd-app') == app and 'data-msgd-off' not in a, a)
            pg.screenshot(path=str(ROOT / 'dist' / f'test-{app[3:].lower()}.png'))
            pg.close()

        # A site the add-on must not touch
        other = ctx.new_page()
        other.goto('https://example.com'); other.wait_for_timeout(500)
        check('example.com untouched', attrs(other) == {})

        pop.click('#tab-docs')
        pop.screenshot(path=str(ROOT / 'dist' / 'test-popup.png'), full_page=True)
        ext_errors = [e for e in errors if 'chrome-extension' in e or 'msgd' in e.lower() or e.startswith(('doc:',)) is False]
        check('No popup errors', not [e for e in errors if not e.startswith(('doc:', 'appS'))], errors)
        print('page errors (Google\'s own included):', len(errors))
        ctx.close()
    print(f'\n{len(fails)} failed' if fails else '\nall passed')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
