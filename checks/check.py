"""Checks the settings files and the pages before they are published. The app applies the same rules to the file it downloads.
v1.json is read by the first version of the app, v2.json by the one being made for the App Store."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = {1: {"message", "name", "email", "rating", "appVersion", "iosVersion", "iphoneModel", "appLanguage"}}
FIELDS[2] = FIELDS[1] - {"rating"}
FORMS = {1: ("settingsForm", "lowRatingForm"), 2: ("form",)}
DAYS = 365
FORM = r"https://docs\.google\.com/forms/d/e/[A-Za-z0-9_-]{20,100}/viewform"
REST = r"[A-Za-z0-9/._?=&%-]*"
SITE = r"https://yesgenius\.github\.io/custom-timer/" + REST
LINKS = {2: {"privacy": SITE, "terms": SITE}}
LINKS[1] = dict.fromkeys(("privacy", "terms", "shareApp"), SITE + r"|https://apps\.apple\.com/" + REST)


def whole(v, low, high):
    return type(v) is int and low <= v <= high


def problems(text, version=1):
    """What is wrong with the settings of this version, in plain words; an empty list means they are fine."""
    def once(pairs):
        keys = [k for k, _ in pairs]
        for k in keys:
            if keys.count(k) > 1:
                raise ValueError(f'"{k}" is written twice')
        return dict(pairs)
    try:
        d = json.loads(text, object_pairs_hook=once)
    except ValueError as e:
        return [f"the file cannot be read: {e}"]
    out = []
    def part(owner, key, kind):
        v = owner.get(key) if isinstance(owner, dict) else None
        if not isinstance(v, kind):
            out.append(f'"{key}" is missing or has the wrong kind of value')
            return kind()
        return v
    if not isinstance(d, dict):
        return ["the file must be one object in { }"]
    if type(d.get("version")) is not int or d["version"] != version:
        out.append(f'"version" must stay {version}')
    if version == 1:
        onboarding = part(d, "onboarding", dict)
        schemes, active = part(onboarding, "schemes", dict), part(onboarding, "active", str)
        if active not in schemes:
            out.append(f'"active" names the scheme "{active}", but there is no such scheme')
        for name, s in schemes.items():
            if not isinstance(s, dict) or not whole(s.get("freeWorkouts"), 0, 1000):
                out.append(f'scheme "{name}": "freeWorkouts" must be a whole number from 0 to 1000')
        if not whole(part(d, "rating", dict).get("askReasonUpToStars"), 0, 5):
            out.append('"askReasonUpToStars" must be a whole number from 0 to 5')
    else:
        for owner, key in (("offer", "freeDays"), ("rating", "pauseDays")):
            if not whole(part(d, owner, dict).get(key), 0, DAYS):
                out.append(f'"{key}" must be a whole number of days from 0 to {DAYS}')
    links = part(d, "links", dict)
    for k, place in LINKS[version].items():
        if not re.fullmatch(place, str(links.get(k))):
            out.append(f'link "{k}" must lead to this site' + (" or to the App Store" if version == 1 else ""))
    feedback = part(d, "feedback", dict)
    for k in FORMS[version]:
        if not re.fullmatch(FORM, str(feedback.get(k))):
            out.append(f'"{k}" must be the link for filling in a Google Form')
    fields = part(feedback, "fields", dict)
    for k in sorted(FIELDS[version]):
        if not whole(fields.get(k), 1, 2**53):
            out.append(f'field number "{k}" is missing or wrong')
    if len(set(map(str, fields.values()))) != len(fields):
        out.append("two fields have the same number")
    return out


def main():
    bad = [f"v{v}.json: {p}" for v in (1, 2) for p in problems((ROOT / f"config/v{v}.json").read_text(encoding="utf-8"), v)]
    for page in ("privacy", "terms"):
        f = ROOT / page / "index.html"
        if not f.is_file() or "</html>" not in f.read_text(encoding="utf-8"):
            bad.append(f"page {page} is missing or cut off")
    for b in bad:
        print("PROBLEM:", b)
    print("Not published." if bad else "Everything is fine.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
