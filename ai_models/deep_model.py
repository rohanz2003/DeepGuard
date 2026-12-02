"""Optional CNN-GRU runtime for local research audio classification."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np


SAMPLE_RATE = 16_000
WINDOW_SECONDS = 5
MAX_INFERENCE_WINDOWS = 24
MIN_WINDOW_SECONDS = 1
N_FFT = 512
HOP_LENGTH = 160
MEL_BINS = 64
CNN_CHANNELS = 32
GRU_HIDDEN = 64


class DeepModelUnavailable(RuntimeError):
    """Raised when an optional deep-model runtime or artifact is unavailable."""


def _require_torch():
    try:
        import torch
    except (ImportError, OSError) as exc:
        raise DeepModelUnavailable(
            "PyTorch is unavailable or blocked by the operating-system policy."
        ) from exc
    return torch


def _mel_filterbank(torch, mel_bins: int):
    frequency_count = N_FFT // 2 + 1
    mel_max = 2595.0 * math.log10(1.0 + (SAMPLE_RATE / 2) / 700.0)
    mel_points = torch.linspace(0.0, mel_max, mel_bins + 2)
    hz_points = 700.0 * (torch.pow(10.0, mel_points / 2595.0) - 1.0)
    frequencies = torch.linspace(0.0, SAMPLE_RATE / 2, frequency_count)
    lower = hz_points[:-2, None]
    center = hz_points[1:-1, None]
    upper = hz_points[2:, None]
    rising = (frequencies[None, :] - lower) / (center - lower).clamp_min(1e-8)
    falling = (upper - frequencies[None, :]) / (upper - center).clamp_min(1e-8)
    return torch.minimum(rising, falling).clamp_min(0.0)


def CnnGruDeepfakeModel(
    mel_bins: int = MEL_BINS,
    cnn_channels: int = CNN_CHANNELS,
    gru_hidden: int = GRU_HIDDEN,
):
    """Create the trainable torch module without requiring torch at import time."""

    torch = _require_torch()
    if any(type(value) is not int or value < 1 for value in (mel_bins, cnn_channels, gru_hidden)):
        raise ValueError("CNN-GRU dimensions must be positive integers.")

    class _CnnGruNetwork(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.register_buffer("window", torch.hann_window(N_FFT))
            self.register_buffer("mel_filter", _mel_filterbank(torch, mel_bins))
            self.cnn = torch.nn.Sequential(
                torch.nn.Conv1d(mel_bins, cnn_channels, kernel_size=5, padding=2),
                torch.nn.BatchNorm1d(cnn_channels),
                torch.nn.ReLU(),
                torch.nn.Conv1d(cnn_channels, cnn_channels, kernel_size=5, padding=2),
                torch.nn.BatchNorm1d(cnn_channels),
                torch.nn.ReLU(),
                torch.nn.MaxPool1d(kernel_size=2, stride=2),
            )
            self.gru = torch.nn.GRU(
                input_size=cnn_channels,
                hidden_size=gru_hidden,
                num_layers=1,
                batch_first=True,
                bidirectional=True,
            )
            self.classifier = torch.nn.Linear(gru_hidden * 2, 1)

        def forward(self, waveforms, lengths):
            spectrum = torch.stft(
                waveforms,
                n_fft=N_FFT,
                hop_length=HOP_LENGTH,
                window=self.window,
                center=True,
                return_complex=True,
            )
            power = spectrum.abs().square()
            mel = torch.einsum("mf,bft->bmt", self.mel_filter, power)
            mel = mel / mel.amax(dim=(1, 2), keepdim=True).clamp_min(1e-8)
            features = (torch.log10(mel.clamp_min(1e-8)).clamp(-8.0, 0.0) + 8.0) / 8.0
            encoded = self.cnn(features).permute(0, 2, 1)
            frame_lengths = torch.div(lengths, HOP_LENGTH, rounding_mode="floor") + 1
            encoded_lengths = torch.clamp(frame_lengths // 2, min=1, max=encoded.size(1))
            packed = torch.nn.utils.rnn.pack_padded_sequence(
                encoded,
                encoded_lengths.cpu(),
                batch_first=True,
                enforce_sorted=False,
            )
            _, hidden = self.gru(packed)
            representation = torch.cat((hidden[-2], hidden[-1]), dim=1)
            return self.classifier(representation).squeeze(-1)

    return _CnnGruNetwork()


def preprocess_audio(wav_bytes: bytes, _feature_contract: dict[str, Any] | None = None) -> np.ndarray:
    """Decode validated PCM WAV bytes into a mono 16 kHz waveform."""

    from .preprocess import decode_and_resample

    return np.asarray(decode_and_resample(wav_bytes), dtype=np.float32)


def _windowed_samples(samples: np.ndarray) -> list[np.ndarray]:
    values = np.asarray(samples, dtype=np.float32)
    if values.ndim != 1 or values.size < SAMPLE_RATE * MIN_WINDOW_SECONDS:
        raise ValueError("CNN-GRU input must be at least one second of mono audio.")
    window_size = SAMPLE_RATE * WINDOW_SECONDS
    starts = list(range(0, values.size, window_size))
    windows = [
        values[start : min(start + window_size, values.size)]
        for start in starts
        if values.size - start >= SAMPLE_RATE * MIN_WINDOW_SECONDS
    ]
    if len(windows) > MAX_INFERENCE_WINDOWS:
        indices = {
            round(index * (len(windows) - 1) / (MAX_INFERENCE_WINDOWS - 1))
            for index in range(MAX_INFERENCE_WINDOWS)
        }
        windows = [windows[index] for index in sorted(indices)]
    return windows


class DeepModelRuntime:
    """Bounded adapter used by the existing JSON-artifact inference loader."""

    def __init__(self, network):
        self.network = network

    def predict(self, samples: np.ndarray, _feature_contract: dict[str, Any] | None = None) -> float:
        torch = _require_torch()
        windows = [
            torch.from_numpy(np.ascontiguousarray(window, dtype=np.float32))
            for window in _windowed_samples(samples)
        ]
        lengths = torch.tensor([window.numel() for window in windows], dtype=torch.long)
        batch = torch.nn.utils.rnn.pad_sequence(windows, batch_first=True)
        self.network.eval()
        with torch.inference_mode():
            logits = self.network(batch, lengths)
            scores = torch.sigmoid(logits).cpu().tolist()
        score = float(sum(scores) / len(scores))
        if not math.isfinite(score) or not 0.0 <= score <= 1.0:
            raise ValueError("CNN-GRU returned an invalid score.")
        return score

    predict_proba = predict


def load_deep_model(path: str | Path):
    """Load a verified state-dict checkpoint and its architecture metadata."""

    metadata_path = Path(path)
    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise DeepModelUnavailable("CNN-GRU metadata could not be read.") from exc
    if (
        not isinstance(metadata, dict)
        or metadata.get("artifact_type") != "deepguard-cnn-gru"
        or metadata.get("schema") != "deepguard-model"
        or metadata.get("version") != 1
    ):
        raise DeepModelUnavailable("unsupported CNN-GRU artifact.")
    architecture = metadata.get("architecture")
    if not isinstance(architecture, dict):
        raise DeepModelUnavailable("CNN-GRU architecture metadata is missing.")
    dimensions = []
    for key, default in (
        ("mel_bins", MEL_BINS),
        ("cnn_channels", CNN_CHANNELS),
        ("gru_hidden", GRU_HIDDEN),
    ):
        value = architecture.get(key, default)
        if type(value) is not int or value < 1 or value > 512:
            raise DeepModelUnavailable("CNN-GRU architecture metadata is invalid.")
        dimensions.append(value)
    weights_path = metadata_path.with_suffix(".pt")
    expected_hash = metadata.get("weights_sha256")
    if not isinstance(expected_hash, str) or len(expected_hash) != 64:
        raise DeepModelUnavailable("CNN-GRU weights checksum is missing.")
    try:
        digest = hashlib.sha256(weights_path.read_bytes()).hexdigest()
    except OSError as exc:
        raise DeepModelUnavailable("CNN-GRU weights file is missing.") from exc
    if digest != expected_hash:
        raise DeepModelUnavailable("CNN-GRU weights checksum does not match.")

    torch = _require_torch()
    network = CnnGruDeepfakeModel(*dimensions)
    try:
        state = torch.load(weights_path, map_location="cpu", weights_only=True)
        network.load_state_dict(state["state_dict"], strict=True)
    except (OSError, KeyError, TypeError, RuntimeError, ValueError) as exc:
        raise DeepModelUnavailable("CNN-GRU weights are invalid.") from exc
    network.eval()
    return DeepModelRuntime(network)


load_model = load_deep_model


__all__ = [
    "CNN_CHANNELS",
    "GRU_HIDDEN",
    "MEL_BINS",
    "DeepModelRuntime",
    "DeepModelUnavailable",
    "CnnGruDeepfakeModel",
    "load_deep_model",
    "load_model",
    "preprocess_audio",
]
