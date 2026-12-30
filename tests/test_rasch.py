import unittest

from app.rasch import fit_rasch, score_rasch_cohort


class RaschScoringTests(unittest.TestCase):
    def test_fit_returns_finite_parameters_for_extreme_patterns(self):
        matrix = [
            [1, 1, 1, 1],
            [1, 1, 1, 0],
            [1, 1, 0, 0],
            [1, 0, 0, 0],
            [0, 0, 0, 0],
        ]
        fitted = fit_rasch(matrix)
        self.assertEqual(len(fitted["abilities"]), 5)
        self.assertEqual(len(fitted["difficulties"]), 4)
        self.assertTrue(all(-8 <= x <= 8 for x in fitted["abilities"]))
        self.assertTrue(all(-8 <= x <= 8 for x in fitted["difficulties"]))

    def test_cohort_scores_respect_section_caps_and_average(self):
        key = {str(q): "A" for q in range(1, 36)}
        key.update({str(q): "1" for q in range(36, 41)})
        key["41"] = ["1", "2", "3"]
        key["42"] = ["4", "5", "6", "7"]
        key["43"] = ["8", "9", "10"]

        answers_all = {str(q): "A" for q in range(1, 36)}
        answers_all.update({str(q): "1" for q in range(36, 41)})
        answers_all["41"] = ["1", "2", "3"]
        answers_all["42"] = ["4", "5", "6", "7"]
        answers_all["43"] = ["8", "9", "10"]

        answers_mixed = dict(answers_all)
        answers_mixed.update({str(q): "B" for q in range(1, 21)})
        answers_mixed["41"] = ["", "2", ""]
        answers_mixed["42"] = ["4", "", "6", ""]
        answers_mixed["43"] = ["", "9", ""]

        results, diagnostics = score_rasch_cohort(
            [
                {"user_id": 101, "answers": answers_all},
                {"user_id": 102, "answers": answers_mixed},
            ],
            key,
        )
        self.assertEqual(diagnostics["respondents"], 2)
        self.assertGreater(float(results[101]["final"]), float(results[102]["final"]))
        for result in results.values():
            test_score = float(result["test"])
            written_score = float(result["written"])
            final_score = float(result["final"])
            self.assertGreaterEqual(test_score, 0)
            self.assertLessEqual(test_score, 90)
            self.assertGreaterEqual(written_score, 0)
            self.assertLessEqual(written_score, 75)
            self.assertAlmostEqual(final_score, (test_score + written_score) / 2, places=2)
            self.assertEqual(result["scoring_method"], "rasch_jml_map")

    def test_wrong_answer_pattern_does_not_produce_infinite_ability(self):
        matrix = [[0] * 10, [1] * 10, [1, 0] * 5]
        fitted = fit_rasch(matrix)
        self.assertTrue(all(value == value for value in fitted["abilities"]))
        self.assertTrue(all(abs(value) < float("inf") for value in fitted["abilities"]))


if __name__ == "__main__":
    unittest.main()
