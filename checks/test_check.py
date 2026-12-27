"""Mistakes that must never reach the app."""
import copy, json, unittest
from check import ROOT, problems

GOOD = json.loads((ROOT / "config/v1.json").read_text(encoding="utf-8"))


class Settings(unittest.TestCase):
    def bad(self, change):
        d = copy.deepcopy(GOOD); change(d)
        self.assertTrue(problems(json.dumps(d)))

    def test_published_file(self):
        self.assertEqual(problems(json.dumps(GOOD)), [])

    def test_new_parameters_are_allowed(self):
        d = copy.deepcopy(GOOD); d["later"] = {"x": 1}; d["onboarding"]["schemes"]["free-9"] = {"freeWorkouts": 9, "note": "x"}
        self.assertEqual(problems(json.dumps(d)), [])

    def test_unreadable(self):
        for text in ("", "[]", "{", json.dumps(GOOD)[:-1], json.dumps(GOOD).replace('"rating"', '"version": 1, "rating"', 1)):
            self.assertTrue(problems(text), text[:40])

    def test_schemes(self):
        self.bad(lambda d: d["onboarding"].update(active="free-2"))
        for v in (-1, 1001, 1.5, "3", True, None):
            self.bad(lambda d: d["onboarding"]["schemes"]["free-1"].update(freeWorkouts=v))

    def test_links(self):
        for v in ("", None, "http://yesgenius.github.io/custom-timer/privacy/", "https://yesgenius.github.io.evil.com/custom-timer/", "https://yesgenius.github.io/other/", "javascript:alert(1)"):
            self.bad(lambda d: d["links"].update(privacy=v))

    def test_forms(self):
        for v in ("", "https://forms.gle/abc", GOOD["feedback"]["settingsForm"].replace("viewform", "edit")):
            self.bad(lambda d: d["feedback"].update(lowRatingForm=v))
        self.bad(lambda d: d["feedback"]["fields"].pop("message"))
        self.bad(lambda d: d["feedback"]["fields"].update(name=d["feedback"]["fields"]["email"]))

    def test_missing_parts(self):
        for k in GOOD:
            self.bad(lambda d: d.pop(k))


class SettingsOfTheStoreVersion(unittest.TestCase):
    good = json.loads((ROOT / "config/v2.json").read_text(encoding="utf-8"))

    def bad(self, change):
        d = copy.deepcopy(self.good); change(d)
        self.assertTrue(problems(json.dumps(d), 2))

    def test_published_file(self):
        self.assertEqual(problems(json.dumps(self.good), 2), [])

    def test_the_versions_are_not_mixed_up(self):
        self.assertTrue(problems(json.dumps(self.good), 1))
        self.assertTrue(problems(json.dumps(GOOD), 2))

    def test_days(self):
        for owner, key in (("offer", "freeDays"), ("rating", "pauseDays")):
            for v in (0, 1, 7, 30, 60, 365):
                d = copy.deepcopy(self.good); d[owner][key] = v
                self.assertEqual(problems(json.dumps(d), 2), [])
            for v in (-1, 366, 1.5, "14", True, None):
                self.bad(lambda d: d[owner].update({key: v}))

    def test_missing_parts(self):
        for k in self.good:
            self.bad(lambda d: d.pop(k))
        self.bad(lambda d: d["feedback"].update(form="https://forms.gle/abc"))
        self.bad(lambda d: d["links"].update(privacy="https://apps.apple.com/app/id1"))


if __name__ == "__main__":
    unittest.main()
