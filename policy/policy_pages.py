#!/usr/bin/env python3
"""Policy pages of a studio site: a game's privacy policy, data-deletion page and terms of use (English, then
Spanish), generated from the game's policy facts; the landing page's list of games; and the check that refuses to
publish a site that is not ready.

  policy_pages.py build --studio studio.json --out _site    copy the static files, generate, fill the landing page
  policy_pages.py check --studio studio.json --site _site   exit 1 when a rule fails, so nothing is deployed

Standard library only. Facts are never inferred: a missing, unknown or unsupported fact stops the build (exit 2).
The templates are written for a game that collects nothing, shows no ads, sells nothing and uses no network. A game
that does any of these gets hand-written pages, listed in studio.json with "hand_written": true.
"""
import argparse, datetime, html, json, os, re, shutil, string, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = ("privacy", "delete-data", "terms")
PLACEHOLDER = "CONTACT_EMAIL"
UNSET_DATE = "EFFECTIVE_DATE"  # the owner sets the date on the day the pages go live, with the address
EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
FAKE_ENDINGS = (".invalid", ".test", ".example", "@example.com", "@example.org", "@example.net")
MONTHS = {"en": "January February March April May June July August September October November December".split(),
          "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()}
MARK = "<!-- policy:{0} -->", "<!-- /policy:{0} -->"


class Refuse(Exception):
    pass


def text(v):  # a sentence in both languages
    return isinstance(v, dict) and set(v) == {"en", "es"} and all(isinstance(x, str) and x.strip() for x in v.values())


def texts(v):
    return isinstance(v, list) and all(text(x) for x in v)


def date(v):
    if v == UNSET_DATE:
        return True
    try:
        return isinstance(v, str) and bool(datetime.date.fromisoformat(v))
    except ValueError:
        return False


# fact -> (shape check, value the templates support or None for any, what to write)
FACTS = {
    "schema": (lambda v: v == 1, None, "1"),
    "app_name": (lambda v: isinstance(v, str) and v.strip(), None, "the name shown in the store"),
    "slug": (lambda v: isinstance(v, str) and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", v), None, "the site folder"),
    "package_id": (lambda v: isinstance(v, str) and re.fullmatch(r"[A-Za-z]\w*(\.[A-Za-z]\w*)+", v), None,
                   "the application id"),
    "platform": (lambda v: isinstance(v, str), "android", "the platform"),
    "store": (lambda v: isinstance(v, str), "Google Play", "the store"),
    "engine": (lambda v: isinstance(v, dict) and set(v) == {"name", "services"} and isinstance(v["name"], str)
               and v["name"].strip(), None, '{"name": ..., "services": "off"}'),
    "effective_date": (date, None, f"YYYY-MM-DD, or {UNSET_DATE} until the day the pages go live"),
    "languages": (lambda v: isinstance(v, list) and v and set(v) <= {"en", "es"}, None,
                  "the game's languages; the pages are written in en and es only"),
    "summary": (text, None, '{"en": ..., "es": ...}, one line for the landing page'),
    "accounts": (lambda v: isinstance(v, bool), False, "true or false"),
    "data_collected": (lambda v: isinstance(v, str), "none", '"none" or what leaves the device'),
    "ads": (lambda v: isinstance(v, bool), False, "true or false"),
    "purchases": (lambda v: isinstance(v, bool), False, "true or false"),
    "analytics": (lambda v: isinstance(v, bool), False, "true or false"),
    "network": (lambda v: isinstance(v, str), "none", '"none" or what the game sends'),
    "stored_on_device": (lambda v: texts(v) and v, None, "a list of {en, es}: what the game saves"),
    "also_on_device": (texts, None, "a list of {en, es}, may be empty: what it reads or logs without saving"),
    "permissions": (lambda v: isinstance(v, list) and all(isinstance(p, dict) and set(p) == {"name", "reason"}
                    and isinstance(p["name"], str) and text(p["reason"]) for p in v), None,
                    'a list of {"name", "reason": {en, es}} read from the released artefact'),
    "runtime_permissions": (lambda v: isinstance(v, list), [], "the permissions asked at run time"),
    "player_sharing": (texts, None, "a list of {en, es}, may be empty: what the player can send out himself"),
    "target_audience": (lambda v: v == "undecided" or (isinstance(v, dict) and set(v) == {"min_age"}
                        and isinstance(v["min_age"], int) and 3 <= v["min_age"] <= 18), None,
                        '{"min_age": N} or "undecided"'),
    "sources": (lambda v: isinstance(v, dict) and v and all(isinstance(x, str) and x for x in v.values()), None,
                "where each fact was read: file and line, or the artefact"),
}
# optional fact -> the same; absent = the default the pages always had
OPTIONAL = {
    "publisher": (lambda v: isinstance(v, str) and v.strip(), None,
                  "the developer name the store shows, when it is not studio_name"),
    "launcher_name": (lambda v: isinstance(v, str) and v.strip(), None,
                      "the installed app's name in Android Settings, when it is not app_name"),
    "save_folder": (lambda v: v in ("private", "app_external"), None,
                    '"private" (internal storage) or "app_external" (Android/data, readable by some apps before Android 11)'),
    "ios": (lambda v: isinstance(v, bool), None,
            "true when the game is also on the App Store with the same id (the iOS build asks for no permission): "
            "the privacy page names both stores"),
}
STORAGE = {
    "private": {"en": ("in its own private storage on your phone or tablet",
                       "Game data stays in the app's private storage on your device, which Android protects from other apps."),
                "es": ("en su almacenamiento privado, en tu móvil o tableta",
                       "Los datos del juego permanecen en el almacenamiento privado de la aplicación en tu dispositivo, que Android "
                       "protege frente a otras aplicaciones.")},
    "app_external": {"en": ("in its own folder on your phone or tablet",
                            "Game data stays in the app's own folder on your device. From Android 11 on, Android protects that folder "
                            "from other apps; on older versions, an app to which you gave access to your files could read it."),
                     "es": ("en su propia carpeta, en tu móvil o tableta",
                            "Los datos del juego permanecen en la carpeta propia de la aplicación en tu dispositivo. Desde Android 11, "
                            "Android protege esa carpeta frente a otras aplicaciones; en versiones anteriores, una aplicación a la que "
                            "hayas dado acceso a tus archivos podría leerla.")},
}
SOURCED = ("stored_on_device", "permissions", "network", "ads", "purchases", "data_collected")


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        raise Refuse(f"{path}: cannot read: {e}")


def load_facts(path):
    f = load_json(path)
    errs = []
    for k in sorted(set(FACTS) - set(f)):
        errs.append(f"missing fact '{k}': {FACTS[k][2]}")
    for k in sorted(k for k in f if k not in FACTS and k not in OPTIONAL and not k.startswith("_")):
        errs.append(f"unknown fact '{k}' (a note goes in a key starting with '_')")
    for k, (shape, supported, what) in {**FACTS, **OPTIONAL}.items():
        if k not in f:
            continue
        if not shape(f[k]):
            errs.append(f"fact '{k}' is malformed: expected {what}")
        elif supported is not None and f[k] != supported:
            errs.append(f"fact '{k}' = {json.dumps(f[k])} is not supported by these templates (they need "
                        f"{json.dumps(supported)}): write this game's pages by hand, list it as hand_written")
    if not errs:
        errs += [f"fact 'sources' has no entry for '{k}'" for k in SOURCED if k not in f["sources"]]
        if f["network"] == "none" and any(p["name"].endswith(".INTERNET") for p in f["permissions"]):
            errs.append("network is \"none\" but the permissions include INTERNET: re-read the released manifest")
    if errs:
        raise Refuse(f"{path}: facts are never inferred; fix them and run again:\n  " + "\n  ".join(errs))
    return f


def load_studio(path):
    s = load_json(path)
    need = ("studio_name", "contact_email", "base_url", "site_repo", "static", "games")
    miss = [k for k in need if k not in s]
    if miss:
        raise Refuse(f"{path}: missing studio setting(s): {', '.join(miss)}")
    if not str(s["base_url"]).startswith("https://") or not s["base_url"].endswith("/"):
        raise Refuse(f"{path}: base_url must start with https:// and end with /")
    base = os.path.dirname(os.path.abspath(path))
    for g in s["games"]:
        if g.get("hand_written"):
            if not all(k in g for k in ("slug", "name", "summary")) or not text(g["summary"]):
                raise Refuse(f"{path}: a hand-written game needs slug, name and summary {{en, es}}: {g}")
        elif "facts" in g:
            g.update(facts_path=os.path.join(base, g["facts"]))
        else:
            raise Refuse(f"{path}: each game has \"facts\": <path> or \"hand_written\": true: {g}")
    s["_dir"] = base
    return s


def placeholder(email):  # not an address yet: the marker, a malformed value or a reserved example domain
    e = str(email or "")
    return not EMAIL.match(e) or PLACEHOLDER in e.upper() or e.lower().endswith(FAKE_ENDINGS)


def esc(v, lang=None):  # safe in text and in double-quoted attributes; apostrophes stay readable
    return html.escape(v[lang] if lang else v, quote=False).replace('"', "&quot;")


def long_date(iso, lang):
    d = datetime.date.fromisoformat(iso)
    m = MONTHS[lang][d.month - 1]
    return f"{d.day} {m} {d.year}" if lang == "en" else f"{d.day} de {m} de {d.year}"


def values(f, s):
    app, email = f["app_name"], s["contact_email"]
    v = {"studio": esc(s["studio_name"]), "app": esc(app), "package": esc(f["package_id"]),
         "publisher": esc(f.get("publisher") or s["studio_name"]), "launcher": esc(f.get("launcher_name") or app),
         "engine": esc(f["engine"]["name"]), "contact": f'<a href="mailto:{esc(email)}">{esc(email)}</a>'}
    age = f["target_audience"]
    for lang in ("en", "es"):
        v["where_" + lang], v["security_" + lang] = (esc(x) for x in STORAGE[f.get("save_folder", "private")][lang])
        v["date_" + lang] = UNSET_DATE if f["effective_date"] == UNSET_DATE else long_date(f["effective_date"], lang)
        v["stored_" + lang] = "\n".join(f"    <li>{esc(x, lang)}</li>" for x in f["stored_on_device"])
        v["also_" + lang] = "".join(f"\n  <p>{esc(x, lang)}</p>" for x in f["also_on_device"])
        v["share_" + lang] = "".join(f"\n  <p>{esc(x, lang)}</p>" for x in f["player_sharing"])
        rows = "".join(f'\n    <tr><td><code>{esc(p["name"])}</code></td><td>{esc(p["reason"], lang)}</td></tr>'
                       for p in f["permissions"])
        head = ("<tr><th>Permission</th><th>Why it is there</th></tr>" if lang == "en"
                else "<tr><th>Permiso</th><th>Para qué está</th></tr>")
        v["perms_" + lang] = f'<div class="table"><table>\n    {head}{rows}\n  </table></div>' if rows else ""
        v["perm_line_" + lang] = {("en", True): "Its manifest declares these install-time permissions:",
                                  ("en", False): "Its manifest declares no permission.",
                                  ("es", True): "Su manifiesto declara estos permisos de instalación:",
                                  ("es", False): "Su manifiesto no declara ningún permiso."}[lang, bool(rows)]
    if age == "undecided":
        v["children_en"] = (f"{v['app']} does not collect personal information from anyone, children included. If "
                            "you believe a child has given us personal information (for example by e-mail), contact "
                            "us and we will delete it.")
        v["children_es"] = (f"{v['app']} no recoge información personal de nadie, tampoco de menores. Si crees que un "
                            "menor nos ha facilitado información personal (por ejemplo, por correo electrónico), "
                            "escríbenos y la borraremos.")
    else:
        n = age["min_age"]
        v["children_en"] = (f"{v['app']} is intended for players aged {n} and over and is not directed to children "
                            f"under {n}. The game does not knowingly collect personal information from anyone, "
                            "children included. If you believe a child has given us personal information (for "
                            "example by e-mail), contact us and we will delete it.")
        v["children_es"] = (f"{v['app']} está pensado para jugadores de {n} años o más y no se dirige a menores de "
                            f"{n} años. El juego no recoge a sabiendas información personal de nadie, tampoco de "
                            "menores. Si crees que un menor nos ha facilitado información personal (por ejemplo, por "
                            "correo electrónico), escríbenos y la borraremos.")
    return v


def template(name):
    with open(os.path.join(HERE, "templates", name + ".html"), encoding="utf-8") as fh:
        return string.Template(fh.read())


def fill(page, start, end, body):
    a, b = page.find(start), page.find(end)
    if a < 0 or b < a:
        raise Refuse(f"the landing page lacks the markers {start} … {end}")
    return page[:a + len(start)] + body + page[b:]


def build(studio_path, out):
    s = load_studio(studio_path)
    games = [load_facts(g["facts_path"]) if "facts_path" in g else g for g in s["games"]]
    if os.path.exists(out) and os.listdir(out):
        raise Refuse(f"{out} exists and is not empty: this script never deletes; remove it yourself")
    os.makedirs(out, exist_ok=True)
    for rel in s["static"]:
        src = os.path.join(s["_dir"], rel)
        if not os.path.exists(src):
            raise Refuse(f"static path {rel} does not exist")
        (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, os.path.join(out, rel))
    entry, items = template("game-entry"), []
    for g in games:
        slug, name = g["slug"], g.get("app_name") or g["name"]
        items.append(entry.substitute(slug=slug, name=esc(name), summary_en=esc(g["summary"], "en"),
                                      summary_es=esc(g["summary"], "es")))
        if "app_name" not in g:
            continue
        if os.path.exists(os.path.join(out, slug)):
            raise Refuse(f"{slug}/ is already in the static files: a game is either hand-written or generated")
        v = values(g, s)
        for p in PAGES:
            os.makedirs(os.path.join(out, slug, p))
            name = "privacy-ios" if p == "privacy" and g.get("ios") else p
            with open(os.path.join(out, slug, p, "index.html"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(template(name).substitute(v))
    landing = os.path.join(out, "index.html")
    with open(landing, encoding="utf-8") as fh:
        page = fh.read()
    page = fill(page, *[m.format("games") for m in MARK], "\n" + "".join(items) + "  ")
    email = esc(s["contact_email"])
    page = fill(page, *[m.format("contact") for m in MARK], f'<p>Questions about a game or about your privacy / '
                f'Preguntas sobre un juego o sobre tu privacidad: <a href="mailto:{email}">{email}</a></p>')
    with open(landing, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page)
    for g in games:
        print(f"{g['slug']}: privacy policy URL {s['base_url']}{g['slug']}/privacy/")
    if placeholder(s["contact_email"]) or any(g.get("effective_date") == UNSET_DATE for g in games):
        print("WARNING: a contact address or an effective date is not set; 'check' will refuse to deploy",
              file=sys.stderr)


def check(studio_path, site):
    s, fails = load_studio(studio_path), []
    if placeholder(s["contact_email"]):
        fails.append(f"contact_email in {studio_path} is a placeholder ({s['contact_email']!r}): set the studio's "
                     "real address")
    need = ["index.html"] + [f"{g['slug']}/{p}/index.html" for g in s["games"] for p in PAGES]
    fails += [f"required page missing: {r}" for r in need if not os.path.isfile(os.path.join(site, r))]
    landing = os.path.join(site, "index.html")
    if os.path.isfile(landing):
        page = open(landing, encoding="utf-8").read()
        fails += [f"the landing page does not link to {g['slug']}/privacy/" for g in s["games"]
                  if f'href="{g["slug"]}/privacy/"' not in page]
    pages = 0
    for root, _, files in os.walk(site):
        for n in (x for x in files if x.endswith(".html")):
            p, pages = os.path.join(root, n), pages + 1
            rel, body = os.path.relpath(p, site), open(p, encoding="utf-8").read()
            if UNSET_DATE in body:
                fails.append(f"{rel}: the effective date is not set (effective_date in the game's facts)")
            if PLACEHOLDER in body or (placeholder(s["contact_email"]) and s["contact_email"] and
                                       s["contact_email"] in body):
                fails.append(f"{rel}: still holds the contact placeholder")
            for link in re.findall(r'(?:href|src|action)\s*=\s*["\']([^"\']*)["\']', body, flags=re.I):
                low = link.strip().lower()
                if low.startswith("//") or (re.match(r"^[a-z][a-z0-9+.-]*:", low)
                                            and not low.startswith(("https://", "mailto:"))):
                    fails.append(f"{rel}: link outside the site without https: {link}")
    if fails:
        print("REFUSED: nothing is deployed until these are fixed:\n  " + "\n  ".join(fails))
        return 1
    print(f"OK: {pages} pages, every required page present, no placeholder, every outside link https")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("build", "check"))
    ap.add_argument("--studio", required=True, help="the studio config (studio.json)")
    ap.add_argument("--out", help="build: an empty or missing folder")
    ap.add_argument("--site", help="check: the built folder")
    a = ap.parse_args(argv)
    try:
        if a.action == "build":
            if not a.out:
                ap.error("build needs --out")
            build(a.studio, a.out)
            return 0
        if not a.site:
            ap.error("check needs --site")
        return check(a.studio, a.site)
    except Refuse as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
