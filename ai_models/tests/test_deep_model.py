import unittest


class DeepModelTests(unittest.TestCase):
    def test_pytorch_runtime_is_optional_and_explicit(self):
        from ai_models.deep_model import CnnGruDeepfakeModel, DeepModelUnavailable

        try:
            import torch
        except (ImportError, OSError):
            with self.assertRaisesRegex(DeepModelUnavailable, "PyTorch"):
                CnnGruDeepfakeModel()
            return

        model = CnnGruDeepfakeModel(mel_bins=16, cnn_channels=8, gru_hidden=8)
        model.eval()
        waveforms = torch.randn(2, 16000)
        lengths = torch.tensor([16000, 8000], dtype=torch.long)
        with torch.inference_mode():
            logits = model(waveforms, lengths)
        self.assertEqual(tuple(logits.shape), (2,))
        self.assertTrue(torch.isfinite(logits).all().item())


if __name__ == "__main__":
    unittest.main()
