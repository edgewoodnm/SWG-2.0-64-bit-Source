"""Run with python -B test_titles.py in this directory."""
import unittest

from titles import additions, mapping


class TestTitles(unittest.TestCase):
    def test_all(self):
        entries = list(mapping())
        self.assertEqual(len(entries), 40)
        labels = {source: "Example " + source for _, source, _ in entries}
        self.assertEqual(len(labels), 40)
        names = [target for target, _, _ in entries]
        result = additions(labels, names)
        self.assertEqual(len(result), 40)
        self.assertEqual(result["old_flurry_elder_level_phase4_master"],
                         "Classic Example class_forcesensitive_phase4_master")
        self.assertEqual(result["old_flurry_elder_archive_force_title_jedi_rank_02"],
                         "Force-Sensitive Example force_title_jedi_rank_02")
        self.assertEqual(result["old_flurry_elder_archive_jedi_padawan_healing_04"],
                         "Legacy Example jedi_padawan_healing_04")
        self.assertEqual(result["old_flurry_teras_kasi_speed_04"],
                         "Classic Example combat_unarmed_speed_04")
        self.assertFalse(additions({**labels, **result}, names))

    def test_preservation(self):
        key = "old_flurry_brawler_master"
        labels = {"combat_brawler_master": "Example"}
        self.assertEqual(additions(labels, [key, "unrelated"]), {key: "Classic Example"})
        self.assertNotIn(key, labels)
        self.assertFalse(additions({key: "Custom"}, [key]))
        for invalid in ({}, {"combat_brawler_master": "  "}):
            with self.assertRaises(ValueError):
                additions(invalid, [key])


if __name__ == "__main__":
    unittest.main()
