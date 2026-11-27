// More Settings for Google Apps - content script.
// Only sets attributes on <html> (and builds one tiny SVG filter for "My colours"); dark.css does all the work.
// No MutationObservers, no per-element JS, so the page runs as fast as it does without the add-on.
(() => {
  'use strict';
  const root = document.documentElement;
  const app = msgAppFor(location.href);
  if (!app) { root.setAttribute('data-msgd-off', ''); return; }
  // [a, b] pairs matching dark.css so "My colours" undoes :root's filter without changing the UI shell.
  const LEVELS = {
    gmail: [0.8528, 1.1725],
    charcoal: [0.9074, 1.016],
    soft: [0.82, 1],
    grey: [0.88, 1],
    black: [1, 1],
  };
  // Slides "present" pages show slides full size: never darken them. Checked again on each change and
  // page move, in case Slides switches between editing and presenting without loading a new page.
  const isPresenting = () => app === 'appSlides' && /\/present(\/|$)/.test(location.pathname);
  let presenting = isPresenting();
  let s = { ...MSG_DEFAULTS };
  let sidePanelWas = null;

  // dark.css is dark by default so there's no white flash. If dark mode was off here last time, switch it off
  // before the first paint too (page localStorage is synchronous; storage.local isn't).
  const OFF_KEY = 'msgd-off-' + app;
  try { if (presenting || localStorage.getItem(OFF_KEY) === '1') root.setAttribute('data-msgd-off', ''); } catch { /* blocked */ }
  root.setAttribute('data-msgd-app', app);

  // ---------- "My colours" for the Docs page ----------
  // Everything on screen goes through the page-wide filter F = invert(a), hue-rotate(180°), brightness(b).
  // So the page gets G = F⁻¹ ∘ T, where T maps white -> background and black -> text. One SVG filter, 4 steps:
  //   [hue 180° if the background is darker than the text, so coloured text keeps its colour]
  //   T per channel: out = text + (bg - text) · in
  //   hue 180° (undoes F's hue turn)
  //   per channel: out = (in / b - a) / (1 - 2a) (undoes F's brightness and invert, keeping :root's UI darkness intact)
  const NS = 'http://www.w3.org/2000/svg';
  let svgParts = null;
  function buildFilter() {
    if (svgParts?.svg.isConnected) return true;
    try {
      const el = (tag, attrs = {}) => {
        const n = document.createElementNS(NS, tag);
        for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
        return n;
      };
      const svg = el('svg', { 'aria-hidden': 'true', width: '0', height: '0' });
      svg.style.cssText = 'position:absolute!important;width:0!important;height:0!important;overflow:hidden!important';
      const filter = el('filter', { id: 'msgd-page-map', 'color-interpolation-filters': 'sRGB', x: '0', y: '0', width: '1', height: '1' });
      const preHue = el('feColorMatrix', { type: 'hueRotate', values: '180' });
      const target = el('feComponentTransfer');
      const midHue = el('feColorMatrix', { type: 'hueRotate', values: '180' });
      const undo = el('feComponentTransfer');
      const fT = ['R', 'G', 'B'].map((c) => target.appendChild(el('feFunc' + c, { type: 'linear' })));
      const fU = ['R', 'G', 'B'].map((c) => undo.appendChild(el('feFunc' + c, { type: 'linear' })));
      filter.append(preHue, target, midHue, undo);
      svg.appendChild(filter);
      (document.body || root).appendChild(svg);
      svgParts = { svg, preHue, fT, fU };
      return true;
    } catch {
      svgParts = null;
      return false;
    }
  }
  const channels = (hex) => [0, 1, 2].map((i) => parseInt(hex.slice(1 + i * 2, 3 + i * 2), 16) / 255);
  const lum = ([r, g, b]) => 0.2126 * r + 0.7152 * g + 0.0722 * b;

  function applyCustom() {
    const bg = channels(s.pageBg), text = channels(s.pageText);
    const [a, b] = LEVELS[s.level] || LEVELS.charcoal;
    // Coloured text keeps its hue only if the filter flips light/dark: skip the first hue turn for light backgrounds.
    svgParts.preHue.setAttribute('values', lum(bg) < lum(text) ? '180' : '0');
    svgParts.fT.forEach((f, i) => {
      f.setAttribute('slope', String(bg[i] - text[i]));
      f.setAttribute('intercept', String(text[i]));
    });
    const d = 1 - 2 * a;
    svgParts.fU.forEach((f) => {
      f.setAttribute('slope', String(1 / (b * d)));
      f.setAttribute('intercept', String(-a / d));
    });
  }

  // Gmail: is an email open? Gmail puts the email's id at the end of the address (#inbox/FMfcgz…, #search/x/FMfcgz…;
  // pop-outs use ?th=…). Single-segment views like #label/longlabelname or #search/longsearchquery are lists, not open emails.
  const mailOpen = () => {
    if (/[?&]th=/.test(location.search)) return true;
    const parts = location.hash.replace(/^#/, '').split('?')[0].split('/').filter(Boolean);
    if (parts.length < 2) return false;
    if (/^(?:label|search|category|settings|advanced-search)$/i.test(parts[0]) && parts.length < 3) return false;
    return /^[A-Za-z0-9]{16,}$/.test(parts[parts.length - 1]);
  };
  const syncMail = () => {
    if (s.enabled === false) return;
    const open = mailOpen();
    if (root.hasAttribute('data-msgd-mailopen') !== open) root.toggleAttribute('data-msgd-mailopen', open);
  };

  const EXTRA_ATTRS = [
    'data-msgd-app', 'data-msgd-level', 'data-msgd-page', 'data-msgd-img',
    'data-msgd-nogemini', 'data-msgd-nohelpme', 'data-msgd-nomeet',
    'data-msgd-noside', 'data-msgd-thin', 'data-msgd-mailopen', 'data-msgd-fs',
  ];

  function apply() {
    // Power button off: leave only data-msgd-off (to suppress dark.css), clean up all other attributes, SVG, and localStorage.
    const on = s.enabled !== false;
    if (!on) {
      root.setAttribute('data-msgd-off', '');
      for (const attr of EXTRA_ATTRS) root.removeAttribute(attr);
      if (svgParts?.svg.isConnected) svgParts.svg.remove();
      try { localStorage.removeItem(OFF_KEY); } catch { /* blocked */ }
      if (sidePanelWas === true) {
        requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
      }
      sidePanelWas = false;
      return;
    }

    if (root.getAttribute('data-msgd-app') !== app) root.setAttribute('data-msgd-app', app);
    presenting = isPresenting();
    const dark = !presenting && s.darkMode && s[app] !== false;
    root.toggleAttribute('data-msgd-off', !dark);
    // Present pages are always light: don't let them save "off" for the next Slides editor load (white flash).
    // Only "off" needs remembering (dark is the default), so nothing is left in the page's storage while dark is on.
    if (!presenting) try { if (dark) localStorage.removeItem(OFF_KEY); else localStorage.setItem(OFF_KEY, '1'); } catch { /* blocked */ }
    const mail = app === 'appGmail';
    const level = mail ? s.mailLevel : s.level;
    if (root.getAttribute('data-msgd-level') !== level) root.setAttribute('data-msgd-level', level);

    let page = s.docPage;
    const custom = page === 'custom' && dark && app === 'appDocs'
      && MSG_HEX.test(s.pageBg) && MSG_HEX.test(s.pageText) && buildFilter();
    // Only point the CSS at the filter once it exists: a missing filter would hide the page.
    if (custom) applyCustom();
    else if (page === 'custom') page = 'dark';
    if (root.getAttribute('data-msgd-page') !== page) root.setAttribute('data-msgd-page', page);

    const img = mail ? s.mailImages : s.imageMode;
    if (root.getAttribute('data-msgd-img') !== img) root.setAttribute('data-msgd-img', img);
    root.toggleAttribute('data-msgd-nogemini', !!(mail ? s.mailHideGemini : s.hideGemini));
    root.toggleAttribute('data-msgd-nohelpme', !!s.hideHelpMe);
    root.toggleAttribute('data-msgd-nomeet', !!s.hideMeet);
    // Side panel is a Docs-tab setting: Docs, Sheets, Slides and Forms only, not Gmail.
    const sideHidden = !mail && !!s.hideSidePanel;
    root.toggleAttribute('data-msgd-noside', sideHidden);
    root.toggleAttribute('data-msgd-thin', !!s.thinScrollbars);
    root.toggleAttribute('data-msgd-fs', !!document.fullscreenElement);
    if (mail) syncMail();
    // Docs sizes the editor in JS; nudge it to re-measure when the side panel appears or goes.
    if (sidePanelWas !== null && sidePanelWas !== sideHidden) {
      requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
    }
    sidePanelWas = sideHidden;
  }

  // Changes that arrive before the first load are kept, not overwritten by the older stored values.
  const early = {};
  let loaded = false;
  // If the read fails, carry on with the defaults rather than stay on the first-paint guess.
  browser.storage.local.get(MSG_DEFAULTS).catch(() => ({})).then((got) => { s = { ...s, ...got, ...early }; loaded = true; apply(); });
  browser.storage.onChanged.addListener((changes, area) => {
    if (area !== 'local') return;
    for (const k in changes) {
      s[k] = changes[k].newValue ?? MSG_DEFAULTS[k];
      if (!loaded) early[k] = s[k];
    }
    if (loaded) apply();
  });

  if (app === 'appGmail') {
    syncMail();
    window.addEventListener('hashchange', syncMail);
    window.addEventListener('popstate', syncMail);
    if (window.navigation) window.navigation.addEventListener('navigatesuccess', syncMail);
  }

  if (app === 'appSlides') {
    let slideTimer = 0;
    const syncSlides = () => { if (loaded && s.enabled !== false && isPresenting() !== presenting) apply(); };
    const scheduleSlideSync = () => {
      if (!loaded || s.enabled === false) return;
      clearTimeout(slideTimer);
      slideTimer = setTimeout(syncSlides, 200);
    };
    window.addEventListener('popstate', syncSlides);
    window.addEventListener('hashchange', syncSlides);
    document.addEventListener('visibilitychange', syncSlides);
    window.addEventListener('click', scheduleSlideSync, true);
    window.addEventListener('keydown', scheduleSlideSync, true);
    if (window.navigation) window.navigation.addEventListener('navigatesuccess', syncSlides);
  }

  // Presenting in Slides / fullscreen video: show true colours.
  document.addEventListener('fullscreenchange', () => {
    if (s.enabled === false) return;
    root.toggleAttribute('data-msgd-fs', !!document.fullscreenElement);
  });
})();
