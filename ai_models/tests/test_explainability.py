import unittest

from ai_models.explainability import baseline_feature_evidence


class FeatureEvidenceTests(unittest.TestCase):
    def test_feature_evidence_is_bounded_signed_and_deterministic(self):
        class Model:
            weights = [0.1, -0.8, 0.03] + [0.0] * 33

        first = baseline_feature_evidence(Model(), limit=6)
        second = baseline_feature_evidence(Model(), limit=6)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 6)
        self.assertEqual(first[0]["direction"], "bonafide")
        self.assertEqual(first[0]["weight"], -0.8)
        self.assertIn("feature", first[0])


if __name__ == "__main__":
    unittest.main()
