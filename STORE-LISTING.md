# Store listing: More Settings for Google Apps

Copy these into the fields on addons.mozilla.org when you submit.

## Name
More Settings for Google Apps

## Summary (max 250 characters)
Fast dark mode for Google Docs, Sheets, Slides, Forms and Gmail (emails included), with your own page colours, plus clean-up options like hiding Gemini and the side panel.

## Description
(AMO joins plain lines into one paragraph, so the list uses Markdown "- " bullets with blank lines around it.)

A dark mode for Google Docs that doesn't lag. Most dark-mode add-ons recolour the page bit by bit while you type. This one uses a single colour filter, so typing stays as fast as normal.

- **Dark mode** for Docs, Sheets, Slides and Forms, with a choice of darkness (charcoal, soft, dark grey or black)
- **Your own page colours**, like white text on black. Only what you see changes: the file, other people and printing keep the real colours
- **Dark emails in Gmail**: Gmail's own dark theme leaves opened emails white, so this darkens just the email itself
- **Pictures keep their real colours**, or dim them, or make them dark too
- **Hide clutter**: Gemini, "Help me" chips and the side panel
- **Turn it off per app** for Docs, Sheets, Slides or Forms, or use the power button to pause the add-on everywhere

It only runs on docs.google.com and mail.google.com.

No data collected. Not affiliated with Google.

## Categories
Appearance

## Tags
dark mode, google docs, gmail, sheets, slides, night mode

## License
All Rights Reserved (matches the LICENSE file in the repo).

## Support website
https://github.com/TimWJT/more-settings-for-google-apps

## Privacy policy
Leave "This add-on has a Privacy Policy" unticked. It collects nothing.

## Notes for the reviewer
- No build step and no minified code. The files you upload are the source.
- Dark mode is one CSS filter on `<html>` (`dark.css`). `content.js` only sets a few `data-msgd-*` attributes on `<html>` when settings change, adds one hidden SVG filter (only for the "My colours" Docs page), dispatches a synthetic `resize` event when toggling the Docs side panel so Docs re-measures the editor width, and has no MutationObservers. It also keeps a one-character on/off flag (`msgd-off-<app>`) in the page's localStorage when dark mode is off (removed when dark mode is on or the add-on is powered off) so a page with dark mode off doesn't flash dark before settings load. Nothing is sent anywhere.
- Permissions: `storage` for settings, and access to docs.google.com and mail.google.com only. No network requests, no remote code.

---

# Chrome Web Store

Paste these into the Chrome Web Store developer dashboard (https://chrome.google.com/webstore/devconsole). Upload `dist/chrome.zip` (build it with `python tools/build.py`).

## Store listing tab

**Description** (plain text, no Markdown; paste as is)

A dark mode for Google Docs that doesn't lag. Most dark-mode extensions recolour the page bit by bit while you type. This one uses a single colour filter, so typing stays as fast as normal.

What it does:
• Dark mode for Docs, Sheets, Slides and Forms, with a choice of darkness (charcoal, soft, dark grey or black)
• Your own page colours, like white text on black. Only what you see changes: the file, other people and printing keep the real colours
• Dark emails in Gmail: Gmail's own dark theme leaves opened emails white, so this darkens just the email itself
• Pictures keep their real colours, or dim them, or make them dark too
• Hide clutter: Gemini, "Help me" chips and the side panel
• Turn it off per app, or use the power button to pause the extension everywhere

It only runs on docs.google.com and mail.google.com. No data is collected and nothing is sent anywhere.

Unofficial. Not made by or affiliated with Google. Google Docs, Sheets, Slides, Forms and Gmail are trademarks of Google LLC.

Source code: https://github.com/TimWJT/more-settings-for-google-apps

**Category:** Functionality & UI
**Language:** English

**Store icon (128x128):** `icons/icon-128.png`
**Screenshots (1280x800):** `screenshots/chrome/1-docs.png`, `2-gmail.png`, `3-hide.png`
**Small promo tile (440x280):** `screenshots/chrome/promo-440x280.png`
**Marquee promo tile:** leave empty

**Official URL:** none
**Homepage URL:** https://github.com/TimWJT/more-settings-for-google-apps
**Support URL:** https://github.com/TimWJT/more-settings-for-google-apps/issues
**Mature content:** No

## Privacy practices tab

**Single purpose description**

Changes how Google Docs, Sheets, Slides, Forms and Gmail look: a dark mode, your own page colours for Docs, and options to hide buttons like Gemini and the side panel.

**Permission justification: storage**

Saves the user's settings (dark mode on or off, darkness, page colours, which buttons to hide) in the browser so they stay the same next time. Nothing is synced or sent anywhere.

**Permission justification: host permission (docs.google.com, mail.google.com)**

The extension adds one stylesheet and a small script to Google Docs, Sheets, Slides, Forms and Gmail pages to make them dark and hide the buttons the user picked. It needs access to these two sites only, and does not read or send page content.

**Are you using remote code?** No, I am not using remote code.

**Data usage:** tick nothing (it collects none of the listed kinds of data).

Tick all three certifications:
- I do not sell or transfer user data to third parties, outside of the approved use cases
- I do not use or transfer user data for purposes that are unrelated to my item's single purpose
- I do not use or transfer user data to determine creditworthiness or for lending purposes

**Privacy policy URL:** https://github.com/TimWJT/more-settings-for-google-apps#privacy (only asked for if you tick a data type; leave empty otherwise)

## Distribution tab

**Visibility:** Public
**Distribution:** All regions

## Test instructions tab (optional, for the reviewer)

No login needed to see it work: open any public Google Doc (for example the Google Sheets API sample sheet https://docs.google.com/spreadsheets/d/1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms/edit). The page turns dark. Click the extension icon to change the darkness or turn it off. No build step: the zip is plain, unminified source.
