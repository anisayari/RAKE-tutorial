import unittest
from unittest.mock import patch

import rake


class RakeTests(unittest.TestCase):
    def test_accents_are_part_of_the_word(self):
        self.assertEqual(rake.separate_words("École, garçon, España, año, 2025", 0),
                         ["école", "garçon", "españa", "año"])

    def test_literal_stop_words_respect_boundaries(self):
        regex = rake.build_stop_word_regex(["a.b", "et", "c++"])
        self.assertEqual(regex.sub("|", "axb a.b Et cet été C++"), "axb | | cet été |")
        self.assertEqual(rake.build_stop_word_regex([]).sub("|", "été"), "été")

    def test_repeated_candidates_are_scored_once_without_changing_frequency(self):
        with patch.object(rake, "separate_words", wraps=rake.separate_words) as split:
            scores = rake.generate_candidate_keyword_scores(
                ["école", "fête", "école"] * 100, {"école": 3, "fête": 2}, 120)
            self.assertEqual(scores, {"école": 3})
            split.assert_called_once_with("école", 0)

    def test_reusing_a_french_extractor_preserves_the_scores(self):
        extractor = rake.Rake("data/stoplists/FrenchStoplist.txt")
        text = "École et école. Français."
        result = extractor.run(text)
        self.assertIn(("école", 1.0), result)
        self.assertEqual(result, extractor.run(text))
