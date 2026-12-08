# FulanoGames

Static site for FulanoGames: the studio landing page and the policy pages Google Play asks for — **Festival Runner**
(`com.festivalrunner.game`, hand-written) and **Orugami** (`com.orugami.game`, generated from its facts). No external
fonts, no trackers, no cookies, no `noindex`.

Published by a GitHub Actions workflow (`.github/workflows/policy-pages.yml`): on every push to `main` (or by hand,
"Run workflow") it copies the hand-written files, generates each game's pages from its facts, **checks** the result
and only then deploys with the official Pages actions. No secret is involved: the deploy uses the workflow's own
OIDC token. The generator, templates and workflow come from the Game Software Factory's `github-pages` adapter;
change wording there and copy it here, so every game keeps the same pages.

## Files

| File | What it is |
|---|---|
| `studio.json` | the studio config: name, **the one studio contact address for every generated game**, base URL, the static files to publish, the list of games |
| `games/<slug>.json` | a game's policy facts (what it stores, reads, permissions with reasons, network, ads, purchases, audience, languages, effective date, and where each fact was read). Orugami's real home is its own repository, `docs/release/policy.json`; this is the site's copy |
| `policy/policy_pages.py` | `build` and `check` (Python 3 standard library only) |
| `policy/templates/*.html` | the privacy, delete-data and terms pages (English then Spanish `#es`) and the landing entry |
| `index.html` | landing page; the list of games and the contact line sit between `<!-- policy:… -->` markers and are filled by `build` |
| `festival-runner/privacy/index.html` | Festival Runner privacy policy, English then Spanish (`#es`), effective 2026-12-02 — **hand-written, published byte for byte** |
| `festival-runner/delete-data/index.html` | Festival Runner data deletion page — hand-written |
| `festival-runner/terms/index.html` | Festival Runner terms of use (not reviewed by a lawyer) — hand-written |
| `assets/site.css` | the only stylesheet |

Festival Runner's pages are not generated: their URLs are already in Play Console, so they are copied as they are,
and they keep their own address (festivalrunnergame@gmail.com).

## Build and check locally

```bash
python3 policy/policy_pages.py build --studio studio.json --out _site     # _site must be missing or empty
python3 policy/policy_pages.py check --studio studio.json --site _site    # exit 0 = the workflow would deploy
```

`build` refuses (exit 2) a missing, unknown or unsupported fact: facts are never guessed. `check` refuses (exit 1)
a contact placeholder, a link out of the site that is not `https://` (or `mailto:`), and a missing page. `_site/` is
git-ignored; open `_site/index.html` in a browser to look at the result.

## The studio contact address and Orugami's date — the two things left to do

On the day the studio address exists, in one commit:
- `studio.json`, line 4: replace `CONTACT_EMAIL` in `"contact_email": "CONTACT_EMAIL"` with the address;
- `games/orugami.json`: replace `EFFECTIVE_DATE` in `"effective_date": "EFFECTIVE_DATE"` with that day (`YYYY-MM-DD`).

Until both are set every workflow run stops at the check and deploys nothing, and the site that is live today stays
exactly as it is.

## Moving Pages from "Deploy from a branch" to the workflow

Today Pages serves the `main` branch as it is ("Deploy from a branch", `/ (root)`). That keeps serving Festival
Runner's pages unchanged while the workflow refuses to deploy. In order:

1. Set the address and the date (above), push. Wait for the "Policy pages" run's **check** step to be green.
2. With `gh` logged in by the owner himself (`gh auth login`; never run a command that prints a token):

   ```bash
   gh api -X PUT repos/hugobarzano/FulanoGames/pages -f build_type=workflow   # Pages source: GitHub Actions
   gh workflow run policy-pages.yml                                          # the first deployment by the workflow
   gh run watch                                                              # follow it to the end
   ```
3. Open the URLs below on a phone. **Enforce HTTPS** stays ticked.

The repository must be public for Pages on a free GitHub plan.

## URLs

- Landing: `https://hugobarzano.github.io/FulanoGames/`
- Festival Runner: `.../festival-runner/privacy/`, `.../festival-runner/delete-data/`, `.../festival-runner/terms/`
- Orugami (after step 3 above): `https://hugobarzano.github.io/FulanoGames/orugami/privacy/`,
  `.../orugami/delete-data/`, `.../orugami/terms/` (Spanish: add `#es`)

All links inside the site are relative, so they keep working under another path or a custom domain.

## Which URL goes where in Play Console

| Play Console field | URL |
|---|---|
| Policy ▸ App content ▸ **Privacy policy** | `.../<game>/privacy/` |
| App content ▸ Data safety ▸ **Delete account URL** — only shown if the app lets users create an account; neither game does. If the form asks for a data deletion link anyway, use this one | `.../<game>/delete-data/` |
| Grow ▸ Store presence ▸ Store settings ▸ **Website** (optional) | `https://hugobarzano.github.io/FulanoGames/` |
| Store settings ▸ **Email** (required, public) | Festival Runner: its own address; Orugami: the studio address |

The privacy URL also goes into the game itself (its privacy link in the settings screen). The terms page has no Play
Console field; it is linked from the landing page.

## Adding a game

1. In the game's repository, write `docs/release/policy.json` from its code and its **release** build's manifest
   (the adapter's README lists every fact). Copy it here as `games/<slug>.json`.
2. Add `{"slug": "<slug>", "facts": "games/<slug>.json"}` to `games` in `studio.json`.
3. Build and check locally, read the three pages, commit, push. The run prints the privacy URL.
4. At every release of the game, re-read its facts against the new build; a changed fact changes the file, its
   `effective_date` and the pages before the build goes to Play.

A game that collects data, uses the network, shows ads or sells anything is refused by the generator: its pages are
written by hand, put in a folder listed under `static`, and the game is listed with `"hand_written": true`.

## Orugami: open points

1. **Contact address**: the studio address (above).
2. **Target audience**: 13 and over (owner, 2026-12-08). Declare the same band in Play Console.
3. **Languages**: the facts say ES + EN (owner's decision); the game is Spanish only until its English lane lands.
4. **Permissions** were read from release builds r002/r003 (VIBRATE and the AndroidX receiver permission; no
   INTERNET). Re-read them from the build that goes to the closed track.
5. **Effective date**: set on the day the studio address is set (above).

## Festival Runner: to confirm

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
