# FulanoGames

Static site for FulanoGames: the studio landing page and the policy pages Google Play asks for to publish
**Festival Runner** (`com.festivalrunner.game`). Hand-written HTML and one CSS file. No build step, no scripts,
no external fonts, no trackers, no `noindex`. `.nojekyll` makes GitHub Pages serve the files as they are.

## Files

| File | What it is |
|---|---|
| `index.html` | Studio landing page with links to the policies |
| `festival-runner/privacy/index.html` | Privacy policy, English then Spanish (`#es`), effective 2026-12-02 |
| `festival-runner/delete-data/index.html` | Data deletion page (no account; how local data is removed) |
| `festival-runner/terms/index.html` | Plain terms of use (not reviewed by a lawyer) |
| `assets/site.css` | The only stylesheet |

## URLs under GitHub Pages

Pattern: `https://<user>.github.io/<repo>/...`. This checkout's remote is `git@github.com:hugobarzano/FulanoGames.git`,
so with Pages enabled on that repository the URLs are:

- Landing: `https://hugobarzano.github.io/FulanoGames/`
- Privacy policy: `https://hugobarzano.github.io/FulanoGames/festival-runner/privacy/`
  (Spanish: add `#es`)
- Data deletion: `https://hugobarzano.github.io/FulanoGames/festival-runner/delete-data/`
- Terms: `https://hugobarzano.github.io/FulanoGames/festival-runner/terms/`

If the repository is published from another account, or renamed, replace `<user>` / `<repo>` accordingly. All links
inside the site are relative, so they keep working under any path or a custom domain.

## Enable Pages

1. Replace the placeholder first (see below), then commit and push to `main`.
2. On GitHub: repository ▸ **Settings ▸ Pages**.
3. **Build and deployment ▸ Source**: "Deploy from a branch". **Branch**: `main`, folder `/ (root)`. Save.
4. Wait for the "Your site is live at ..." line (a minute or two), then open the four URLs above on a phone.
5. Tick **Enforce HTTPS** on the same screen if it is not already ticked.

The repository must be public for Pages on a free GitHub plan. A private repository needs a paid plan.

## Which URL goes where in Play Console

| Play Console field | URL |
|---|---|
| Policy ▸ App content ▸ **Privacy policy** | `.../festival-runner/privacy/` |
| App content ▸ Data safety ▸ **Delete account URL** — only shown if you answer that the app lets users create an account. The drafted answer is that it does not, so the field should not appear. If the form asks for a data deletion link anyway, use this one | `.../festival-runner/delete-data/` |
| Grow ▸ Store presence ▸ Store settings ▸ **Website** (optional) | `https://hugobarzano.github.io/FulanoGames/` |
| Store settings ▸ **Email** (required, public) | the same address that replaces `CONTACT_EMAIL` |

The terms page has no Play Console field. It is linked from the landing page only.

## Placeholders to replace before publishing

- Contact address: set to festivalrunnergame@gmail.com on 2026-12-02 (was the `CONTACT_EMAIL` marker; README mentions of the marker below are historical).
  repository (the store listing draft and the old web page both still hold a placeholder). From this folder:
  `grep -rl CONTACT_EMAIL --include=index.html . | xargs sed -i 's/CONTACT_EMAIL/you@example.com/g'`
  Then remove the yellow highlight if you like: the address sits in `<span class="todo">`.

## To confirm

1. **Developer name.** The pages say "FulanoGames". It must match the developer name shown on Google Play. No legal
   entity, postal address or country is given, because none is in the docs. A personal Play account shows the
   owner's legal name and country on the listing; consider adding the same here.
2. **"No network request" has not been observed on a real build.** It is proven by reading the code only
   (`docs/RELEASE_READINESS.md` blocker 5, checklist I-10). Unity "hardware statistics" (`submitAnalytics`) is forced
   off in the release build as best effort and its effect is unverified. If traffic to a Unity host shows up, section
   6 of the policy and the Data safety form must declare it.
3. **Permissions.** The table lists `INTERNET`, `VIBRATE`, `ACCESS_NETWORK_STATE` and
   `DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`, taken from the 0.2.0 (1) bundle. Re-check against a dump of the bundle
   that goes to the closed track (0.2.5 (6) or later). The docs do not say which library adds `ACCESS_NETWORK_STATE`;
   the page attributes it to the switched-off online features.
4. **Target audience 13+.** This is the drafted recommendation (`DATA_SAFETY_AND_RATING.md` §5), not yet submitted
   in Play Console. If another band is chosen, change section 7 of the policy.
5. **Play gate / "AD BREAK" card.** Internal-test bundles ship the mock card ON (ADR-053); production is undecided
   (blocker 11). The policy describes the card as a placeholder in test versions. If production ships a real ad
   network, the policy, the Data safety form and the "Contains ads" declaration must all be rewritten first.
6. **Motion sensor.** The policy says some versions may read the motion sensor in the finale (RND-008 prototype
   code exists; no permission). Confirm whether the published build has it on, and drop the sentence if not.
7. **Local counters.** `fr.playGateMock` (cards shown, dismissals, tap times) stays on the device and is read only
   from the device log. If testers are ever asked to send logs, say so to them.
8. **Data safety answers** stay "No data collected, no account" only while the look pool file has no address, the
   backend has no base URL and the ads network is `None`. Any of those switched on changes this site first.
9. **Old provisional page.** `http://94.143.143.32/festivalweb/privacy.html` (draft, plain HTTP, `noindex`) still
   exists on the VPS and says "draft". Give Play only the GitHub Pages URL, and retire or redirect the old one.
10. **Terms of use** and the privacy text are not legal advice and were not reviewed by a lawyer.
