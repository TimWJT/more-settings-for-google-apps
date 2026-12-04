// Chrome names the extension API `chrome`, Firefox `browser`; both return promises in MV3.
globalThis.browser ??= chrome;

// Default settings, shared by content.js and popup.js.
const MSG_DEFAULTS = {
  enabled: true,          // power button: false = the add-on changes nothing anywhere
  // Dark mode
  darkMode: true,
  level: 'charcoal',      // charcoal (like Claude's dark mode) | soft | grey | black
  docPage: 'dark',        // dark | dim | white | custom  (the page you type on in Docs)
  pageBg: '#000000',      // custom: what white on the page becomes
  pageText: '#ffffff',    // custom: what black text becomes
  imageMode: 'real',      // real | dim | flip  (photos and profile pictures)
  // Apps
  appDocs: true,
  appSheets: true,
  appSlides: true,
  appForms: true,
  appGmail: true,
  // Gmail (only the opened email is darkened; Gmail's own theme does the rest)
  mailLevel: 'gmail',     // gmail (like Gmail's unread rows, #2c2c2c) | charcoal (Claude) | soft | grey | black
  mailImages: 'real',
  mailHideGemini: false,
  // Clean up (Docs apps)
  hideGemini: true,
  hideHelpMe: true,
  hideMeet: false,
  hideSidePanel: true,
  thinScrollbars: false,
};

// Ready-made page colour pairs for the custom Docs page: [name, background, text].
const MSG_PAGE_PRESETS = [
  ['Charcoal', '#181818', '#ebebeb'],
  ['Black', '#000000', '#ffffff'],
  ['Graphite', '#1e1e1e', '#e6e6e6'],
  ['Night blue', '#0f1729', '#d6e2ff'],
  ['Sepia night', '#1f1a14', '#eadbc0'],
  ['Green', '#0c1410', '#b8f5c8'],
  ['Paper', '#f4ecd8', '#3b2f22'],
];
const MSG_HEX = /^#[0-9a-f]{6}$/i;

// Which app a URL belongs to (null = not one we handle).
function msgAppFor(url) {
  let u;
  try { u = new URL(url); } catch { return null; }
  if (u.hostname === 'mail.google.com') return 'appGmail';
  if (u.hostname !== 'docs.google.com') return null;
  // Strip optional Google Workspace domain prefix (/a/<domain>/...).
  const path = u.pathname.replace(/^\/a\/[^/]+(?=\/|$)/, '');
  if (path.startsWith('/spreadsheets')) return 'appSheets';
  if (path.startsWith('/presentation')) return 'appSlides';
  if (path.startsWith('/forms')) return 'appForms';
  if (path === '/' || path.startsWith('/document') || path.startsWith('/u/')) return 'appDocs';
  return null;
}
