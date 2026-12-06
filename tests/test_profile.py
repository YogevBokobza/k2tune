"""Run: python -m unittest discover tests"""
import os
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from k2tune import experiments, profile, userdata


class ProfileTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {"K2TUNE_HOME": self.tmp.name})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_data_folder_follows_env(self):
        self.assertEqual(userdata.home(), Path(self.tmp.name))
        self.assertEqual(userdata.log_path(), Path(self.tmp.name) / "experiments" / "log.jsonl")

    def test_missing_profile_says_how_to_fix(self):
        with self.assertRaises(profile.MissingProfile) as e:
            profile.load()
        self.assertIn("k2tune init", str(e.exception))

    def test_update_creates_then_merges(self):
        path, _ = profile.update({"url": "http://p:7125", "model": "K2 Plus", "upgrades": ["dxc2"],
                                  "measured": {"rotation_distance": 7.15}, "hardware": {"dryer": 'X4 "two"'}})
        self.assertEqual(path, userdata.profile_path())
        _, prof = profile.update({"firmware": "1.1.5.5", "measured": {"other": 1.0}, "url": None})
        self.assertEqual(prof["url"], "http://p:7125")
        self.assertEqual(prof["measured"], {"rotation_distance": 7.15, "other": 1.0})
        self.assertEqual(tomllib.loads(path.read_text(encoding="utf-8")), prof)
        self.assertEqual(prof["hardware"]["dryer"], 'X4 "two"')

    def test_own_expects_survive_a_rewrite(self):
        profile.save({"url": "u", "upgrades": [], "expect": [{"section": "printer", "key": "max_accel", "le": 20000,
                                                             "why": "mine"}]})
        _, prof = profile.update({"model": "K2"})
        self.assertEqual(profile.expects(prof)[0]["why"], "mine")

    def test_unknown_upgrade_and_missing_url_are_rejected(self):
        with self.assertRaises(ValueError):
            profile.update({"url": "u", "upgrades": ["warp_drive"]})
        with self.assertRaises(ValueError):
            profile.update({"model": "K2"})
        self.assertFalse(userdata.profile_path().exists())

    def test_catalog_entries_are_complete(self):
        from k2tune.drift import OPS
        for uid, u in profile.catalog().items():
            self.assertTrue({"name", "category"} <= set(u), uid)
            for e in u.get("expect", []):
                self.assertEqual(len([k for k in OPS if k in e]), 1, (uid, e))
                self.assertIn("why", e)

    def test_describe_flags_untested_models(self):
        self.assertTrue(profile.describe({"model": "K2 Plus"})["model_tested"])
        self.assertFalse(profile.describe({"model": "K2 Pro"})["model_tested"])

    def test_experiment_log_lands_in_data_folder(self):
        self.assertEqual(experiments.append(job="a"), 1)
        self.assertTrue(userdata.log_path().exists())


if __name__ == "__main__":
    unittest.main()
