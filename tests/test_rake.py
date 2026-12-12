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

    def test_repeated_phrases_keep_frequency_and_degree_without_retokenizing(self):
        with patch.object(rake, "separate_words", wraps=rake.separate_words) as split:
            scores = rake.calculate_word_scores(["sky sky", "blue sky", "red", "red sky"] * 100)
            self.assertEqual(scores, {"sky": 2.0, "blue": 2.0, "red": 1.5})
            self.assertEqual(split.call_count, 4)

    def test_equivalent_accents_and_spacing_count_together(self):
        extractor = rake.Rake("data/stoplists/FrenchStoplist.txt", min_keyword_frequency=2)
        self.assertEqual(extractor.run_with_counts("École publique. E\u0301cole   publique."),
                         [("école publique", 4.0, 2)])

    def test_adjoined_candidates_span_only_intervening_stop_words(self):
        sentence = "the red sky over the blue sea of stars and"
        stop = {"the", "over", "of", "and"}
        self.assertEqual(rake.adjoined_candidates_from_sentence(sentence, stop, 1, 3), [
            "sky over the blue", "sea of stars",
            "red sky over the blue", "sky over the blue sea", "blue sea of stars",
        ])
        self.assertEqual(rake.extract_adjoined_candidates([sentence], stop, 1, 2, 2), [])
        self.assertEqual(rake.extract_adjoined_candidates([sentence] * 2, stop, 2, 2, 2),
                         ["sky over the blue", "sea of stars"] * 2)
