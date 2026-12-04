"""Chrome Web Store screenshots (1280x800) and the 440x280 promo tile, taken from the real Chrome popup.

    python tools/build.py && python tools/store_shots.py

Writes screenshots/chrome/1-docs.png, 2-gmail.png, 3-hide.png and promo-440x280.png.
Same layout as more-settings-for-youtube/tools/store_shots.py, with this add-on's blue background.
"""
import base64
import pathlib
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXT = ROOT / 'dist' / 'chrome'
OUT = ROOT / 'screenshots' / 'chrome'
SHOTS = [  # file, popup tab, only show this card title (None = whole tab), headline
    ('1-docs', 'docs', None, 'Fast dark mode for<br>Docs, Sheets<br>and Slides'),
    ('2-gmail', 'gmail', None, 'Dark emails in Gmail,<br>not just the inbox'),
    ('3-hide', 'docs', 'Hide', 'Hide the buttons<br>you never use'),
]
BG = 'radial-gradient(ellipse at 25% 30%, #1c2a5c 0%, #151c33 55%, #121212 100%)'
MAX_H = 710

ONLY_CARD = '''(title) => {
  for (const p of document.querySelectorAll('.panel')) for (const c of p.children) {
    p.style.columns = title ? '1' : '';
    const h = c.querySelector('h2');
    c.style.display = !title || (h && h.textContent.trim().toLowerCase() === title.toLowerCase()) ? '' : 'none';
  }
}'''


def page(headline, img, w, h):
    return f'''<html><body style="margin:0;width:1280px;height:800px;background:{BG};font-family:'Segoe UI',sans-serif;
      display:flex;align-items:center;overflow:hidden">
      <div style="flex:0 0 560px;padding-left:100px;box-sizing:border-box;color:#f4f4f4;font-size:42px;font-weight:700;line-height:1.22">{headline}</div>
      <div style="margin-left:auto;margin-right:{max(60, (660 - w) // 2)}px;width:{w}px;height:{h}px;border-radius:16px;overflow:hidden;
        box-shadow:0 20px 60px rgba(0,0,0,.55);position:relative">
        <img src="data:image/png;base64,{img}" style="display:block;width:{w}px">
      </div></body></html>'''


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as prof, sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            prof, channel='chrome', headless=True, device_scale_factor=1,
            ignore_default_args=['--disable-extensions'], args=['--enable-unsafe-extension-debugging'])
        eid = ctx.browser.new_browser_cdp_session().send('Extensions.loadUnpacked', {'path': str(EXT)})['id']
        pop = ctx.new_page()
        pop.set_viewport_size({'width': 620, 'height': 1400})
        pop.goto(f'chrome-extension://{eid}/popup.html')
        pop.wait_for_selector('.tab')
        pop.wait_for_timeout(500)
        comp = ctx.new_page()
        comp.set_viewport_size({'width': 1280, 'height': 800})
        for name, tab, only, headline in SHOTS:
            pop.click('#tab-' + tab)
            pop.evaluate(ONLY_CARD, only)
            pop.mouse.move(0, 0)
            pop.wait_for_timeout(300)
            box = pop.locator('.main').bounding_box()
            h = min(MAX_H, int(box['height']))
            png = pop.screenshot(clip={'x': box['x'], 'y': box['y'], 'width': box['width'], 'height': h})
            comp.set_content(page(headline, base64.b64encode(png).decode(), int(box['width']), h))
            comp.screenshot(path=str(OUT / f'{name}.png'))
            print(name, int(box['width']), 'x', h)
        icon = base64.b64encode((ROOT / 'icons' / 'icon-128.png').read_bytes()).decode()
        comp.set_viewport_size({'width': 440, 'height': 280})
        comp.set_content(f'''<html><body style="margin:0;width:440px;height:280px;background:{BG};display:flex;align-items:center;
          gap:18px;padding:0 30px;box-sizing:border-box;font-family:'Segoe UI',sans-serif;color:#fff">
          <img src="data:image/png;base64,{icon}" style="width:84px;height:84px">
          <div><div style="font-size:30px;font-weight:700;line-height:1.1">More Settings for Google Apps</div>
          <div style="font-size:16px;opacity:.8;margin-top:8px;line-height:1.3">Fast dark mode for Docs, Sheets, Slides and Gmail</div></div>
          </body></html>''')
        comp.screenshot(path=str(OUT / 'promo-440x280.png'))
        # Marquee promo tile (1400x560): name on the left, the Docs popup on the right.
        pop.click('#tab-docs')
        pop.evaluate(ONLY_CARD, None)
        pop.wait_for_timeout(300)
        box = pop.locator('.main').bounding_box()
        shot = base64.b64encode(pop.screenshot(clip={'x': box['x'], 'y': box['y'], 'width': box['width'], 'height': 470})).decode()
        comp.set_viewport_size({'width': 1400, 'height': 560})
        comp.set_content(f'''<html><body style="margin:0;width:1400px;height:560px;background:{BG};display:flex;align-items:center;
          padding:0 90px;box-sizing:border-box;font-family:'Segoe UI',sans-serif;color:#fff;overflow:hidden">
          <div style="flex:1"><img src="data:image/png;base64,{icon}" style="width:96px;height:96px">
          <div style="font-size:54px;font-weight:700;line-height:1.1;margin-top:18px">More Settings for Google Apps</div>
          <div style="font-size:26px;opacity:.8;margin-top:14px;line-height:1.35">Fast dark mode for Docs, Sheets, Slides and Gmail</div></div>
          <div style="width:{int(box['width'])}px;height:470px;border-radius:16px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.55);margin-left:60px">
          <img src="data:image/png;base64,{shot}" style="display:block"></div>
          </body></html>''')
        comp.screenshot(path=str(OUT / 'marquee-1400x560.png'))
        ctx.close()


if __name__ == '__main__':
    main()
