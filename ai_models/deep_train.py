"""Train and evaluate the local CNN-GRU research model."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from .deep_model import (
    CNN_CHANNELS,
    GRU_HIDDEN,
    MEL_BINS,
    SAMPLE_RATE,
    WINDOW_SECONDS,
    CnnGruDeepfakeModel,
)
from .model import (
    GROUPING_VERSIONS,
    LABEL_MAPPING,
    dataset_fingerprint,
    fingerprint_payload,
    membership_fingerprint,
)
from .preprocess import decode_and_resample
from .train import DatasetError, collect_dataset, prepare_records, split_records


def _class_counts(records) -> dict[str, int]:
    return {
        name: sum(record.label == label for record in records)
        for name, label in LABEL_MAPPING.items()
    }


def _training_data(torch, records, *, seed: int, max_samples: int):
    class WaveformDataset(torch.utils.data.Dataset):
        def __init__(self, dataset_records):
            self.records = dataset_records
            self.epoch = 0

        def __len__(self):
            return len(self.records)

        def __getitem__(self, index):
            record = self.records[index]
            samples = decode_and_resample(record.audio_bytes).astype(np.float32)
            if samples.size > max_samples:
                rng = random.Random(seed + self.epoch * 1_000_003 + index)
                start = rng.randrange(samples.size - max_samples + 1)
                samples = samples[start : start + max_samples]
            if not np.isfinite(samples).all():
                raise DatasetError("dataset audio produced non-finite waveform samples")
            return torch.from_numpy(np.ascontiguousarray(samples)), record.label

    def collate(batch):
        waveforms, labels = zip(*batch)
        lengths = torch.tensor([waveform.numel() for waveform in waveforms], dtype=torch.long)
        padded = torch.nn.utils.rnn.pad_sequence(waveforms, batch_first=True)
        targets = torch.tensor(labels, dtype=torch.float32)
        return padded, lengths, targets

    return WaveformDataset(records), collate


def _select_windows(samples: np.ndarray, *, max_windows: int = 24) -> list[np.ndarray]:
    window_size = SAMPLE_RATE * WINDOW_SECONDS
    starts = list(range(0, samples.size, window_size))
    windows = [
        samples[start : min(start + window_size, samples.size)]
        for start in starts
        if samples.size - start >= SAMPLE_RATE
    ]
    if len(windows) > max_windows:
        indices = {
            round(index * (len(windows) - 1) / (max_windows - 1))
            for index in range(max_windows)
        }
        windows = [windows[index] for index in sorted(indices)]
    return windows


def _predict_record(torch, model, record, device) -> float:
    samples = decode_and_resample(record.audio_bytes).astype(np.float32)
    if samples.size < SAMPLE_RATE:
        raise DatasetError("a dataset WAV is shorter than one second after resampling")
    windows = [
        torch.from_numpy(np.ascontiguousarray(window))
        for window in _select_windows(samples)
    ]
    lengths = torch.tensor([window.numel() for window in windows], dtype=torch.long)
    batch = torch.nn.utils.rnn.pad_sequence(windows, batch_first=True).to(device)
    with torch.inference_mode():
        scores = torch.sigmoid(model(batch, lengths)).cpu().tolist()
    result = float(sum(scores) / len(scores))
    if not math.isfinite(result) or not 0.0 <= result <= 1.0:
        raise ValueError("CNN-GRU produced an invalid held-out score")
    return result


def _roc_auc(labels: np.ndarray, scores: np.ndarray) -> float | None:
    positives = labels == 1
    positive_count = int(positives.sum())
    negative_count = int(labels.size - positive_count)
    if positive_count == 0 or negative_count == 0:
        return None
    order = np.argsort(scores, kind="mergesort")
    sorted_scores = scores[order]
    ranks = np.empty(scores.size, dtype=np.float64)
    start = 0
    while start < scores.size:
        end = start + 1
        while end < scores.size and sorted_scores[end] == sorted_scores[start]:
            end += 1
        ranks[order[start:end]] = (start + 1 + end) / 2.0
        start = end
    return float(
        (ranks[positives].sum() - positive_count * (positive_count + 1) / 2)
        / (positive_count * negative_count)
    )


def _evaluate(torch, model, records, *, device, threshold: float) -> dict[str, Any]:
    model.eval()
    labels = np.asarray([record.label for record in records], dtype=np.int64)
    scores = []
    started = time.perf_counter()
    for record in records:
        scores.append(_predict_record(torch, model, record, device))
    elapsed = time.perf_counter() - started
    probabilities = np.asarray(scores, dtype=np.float64)
    predictions = (probabilities >= threshold).astype(np.int64)
    tn = int(np.sum((labels == 0) & (predictions == 0)))
    fp = int(np.sum((labels == 0) & (predictions == 1)))
    fn = int(np.sum((labels == 1) & (predictions == 0)))
    tp = int(np.sum((labels == 1) & (predictions == 1)))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0
    return {
        "sample_count": int(labels.size),
        "threshold": threshold,
        "positive_label": "fake",
        "confusion_matrix": [[tn, fp], [fn, tp]],
        "confusion_matrix_labels": ["real", "fake"],
        "confusion_matrix_axes": {"rows": "actual", "columns": "predicted"},
        "accuracy": float((tn + tp) / labels.size),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "roc_auc": _roc_auc(labels, probabilities),
        "brier_score": float(np.mean((probabilities - labels) ** 2)),
        "latency_ms_per_sample": elapsed * 1000.0 / labels.size,
        "latency_scope": "audio_read_decode_windowed_prediction",
    }


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=path.parent,
            prefix=path.name + ".", suffix=".tmp", delete=False,
        ) as stream:
            temporary_path = Path(stream.name)
            json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def _save_checkpoint(torch, model, path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=path.parent, prefix=path.name + ".", suffix=".tmp", delete=False
        ) as stream:
            temporary_path = Path(stream.name)
        torch.save({"state_dict": model.state_dict()}, temporary_path)
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    return hashlib.sha256(path.read_bytes()).hexdigest()


def train_cnn_gru(
    dataset_dir: str | Path,
    output_path: str | Path,
    *,
    epochs: int = 8,
    batch_size: int = 8,
    learning_rate: float = 1e-3,
    seed: int = 1337,
    test_size: float = 0.2,
    group_by: str = "filename",
    device_name: str = "cpu",
    overwrite: bool = False,
) -> tuple[dict[str, Any], dict[str, Any]]:
    try:
        import torch
    except (ImportError, OSError) as exc:
        raise RuntimeError(
            "PyTorch is unavailable or blocked by the operating-system policy; "
            "CNN-GRU training cannot start."
        ) from exc

    if type(epochs) is not int or epochs < 1:
        raise ValueError("epochs must be a positive integer")
    if type(batch_size) is not int or batch_size < 1:
        raise ValueError("batch_size must be a positive integer")
    if not math.isfinite(learning_rate) or learning_rate <= 0:
        raise ValueError("learning_rate must be positive and finite")
    if device_name not in ("cpu", "cuda", "auto"):
        raise ValueError("device must be cpu, cuda, or auto")
    if device_name == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but is not available in this PyTorch installation.")
    device = torch.device(
        "cuda" if device_name == "cuda" or (device_name == "auto" and torch.cuda.is_available())
        else "cpu"
    )

    output = Path(output_path)
    if output.suffix.lower() != ".json":
        raise ValueError("output must be a .json artifact path")
    weights_path = output.with_suffix(".pt")
    report_path = output.with_name(output.stem + "-evaluation.json")
    if not overwrite and any(path.exists() for path in (output, weights_path, report_path)):
        raise FileExistsError("CNN-GRU artifact or report already exists; choose new names or use --overwrite.")

    if type(seed) is not int or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    if group_by not in GROUPING_VERSIONS:
        raise ValueError("group_by must be content or filename")
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    if device.type == "cpu":
        torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))

    source_records = collect_dataset(dataset_dir)
    unique_records, grouping = prepare_records(source_records, group_by=group_by)
    training_records, test_records = split_records(
        source_records,
        seed=seed,
        test_size=test_size,
        group_by=group_by,
    )
    train_groups = {record.group_id for record in training_records}
    test_groups = {record.group_id for record in test_records}
    if train_groups & test_groups:
        raise DatasetError("training and held-out filename groups overlap")
    if not training_records or not test_records:
        raise DatasetError("training and held-out splits must be non-empty")
    if any(
        _class_counts(records)[name] == 0
        for records in (training_records, test_records)
        for name in LABEL_MAPPING
    ):
        raise DatasetError("training and held-out splits must each contain both labels")

    train_dataset, collate = _training_data(
        torch, training_records, seed=seed, max_samples=SAMPLE_RATE * WINDOW_SECONDS
    )
    model = CnnGruDeepfakeModel().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=1e-4)
    criterion = torch.nn.BCEWithLogitsLoss()
    losses = []
    for epoch in range(epochs):
        train_dataset.epoch = epoch
        model.train()
        generator = torch.Generator().manual_seed(seed + epoch)
        loader = torch.utils.data.DataLoader(
            train_dataset,
            batch_size=batch_size,
            shuffle=True,
            num_workers=0,
            collate_fn=collate,
            generator=generator,
        )
        total_loss = 0.0
        item_count = 0
        for waveforms, lengths, labels in loader:
            waveforms = waveforms.to(device)
            labels = labels.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(waveforms, lengths)
            loss = criterion(logits, labels)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.step()
            total_loss += float(loss.detach().cpu()) * labels.numel()
            item_count += labels.numel()
        losses.append(total_loss / item_count)
        print(json.dumps({
            "epoch": epoch + 1,
            "epochs": epochs,
            "training_loss": losses[-1],
            "device": str(device),
        }, sort_keys=True), flush=True)

    evaluation = _evaluate(torch, model, test_records, device=device, threshold=0.5)
    now = datetime.now(timezone.utc)
    dataset_records = [record.provenance() for record in source_records]
    data_fingerprint = dataset_fingerprint(dataset_records, source_records[0].manifest_sha256)
    labels_by_pcm = {record.pcm_sha256: record.label for record in unique_records}
    train_hashes = [record.pcm_sha256 for record in training_records]
    test_hashes = [record.pcm_sha256 for record in test_records]
    split = {
        "strategy": "group-stratified-greedy-v1",
        "seed": seed,
        "test_size": test_size,
        "group_by": group_by,
        "grouping_version": GROUPING_VERSIONS[group_by],
        "train_pcm_sha256": train_hashes,
        "test_pcm_sha256": test_hashes,
        "train_fingerprint": membership_fingerprint(train_hashes, labels_by_pcm),
        "test_fingerprint": membership_fingerprint(test_hashes, labels_by_pcm),
        "group_ids": {record.pcm_sha256: record.group_id for record in unique_records},
    }
    training = {
        "data_fingerprint": data_fingerprint,
        "manifest_sha256": source_records[0].manifest_sha256,
        "sample_count": len(source_records),
        "unique_sample_count": len(unique_records),
        "preparation_counts": dict(source_records[0].preparation_counts),
        "class_counts": _class_counts(source_records),
        "train_count": len(training_records),
        "test_count": len(test_records),
        "train_class_counts": _class_counts(training_records),
        "test_class_counts": _class_counts(test_records),
        "group_count": len({record.group_id for record in unique_records}),
        "train_group_count": len(train_groups),
        "test_group_count": len(test_groups),
        "seed": seed,
        "test_size": test_size,
        "group_by": group_by,
        "grouping": grouping,
        "split": split,
        "optimizer": {
            "name": "AdamW",
            "epochs": epochs,
            "learning_rate": learning_rate,
            "weight_decay": 1e-4,
            "batch_size": batch_size,
            "training_loss_by_epoch": losses,
        },
        "windowing": {
            "training": "one deterministic random five-second crop per clip per epoch",
            "evaluation": "non-overlapping five-second windows, averaged per clip, at most 24 windows",
        },
    }
    model_version = (
        f"research-cnn-gru-{data_fingerprint[:12]}-"
        f"{now:%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"
    )
    report = {
        "evaluated_at_utc": now.isoformat().replace("+00:00", "Z"),
        "model_version": model_version,
        "training_data_fingerprint": data_fingerprint,
        "evaluation_split": {
            "membership": "exact_saved_holdout",
            "seed": seed,
            "test_size": test_size,
            "group_by": group_by,
            "train_count": len(training_records),
            "test_count": len(test_records),
            "train_group_count": len(train_groups),
            "test_group_count": len(test_groups),
            "train_fingerprint": split["train_fingerprint"],
            "test_fingerprint": split["test_fingerprint"],
        },
        "dataset_counts": {
            "sample_count": len(source_records),
            "unique_sample_count": len(unique_records),
            "class_counts": _class_counts(source_records),
            "train_class_counts": _class_counts(training_records),
            "test_class_counts": _class_counts(test_records),
        },
        **evaluation,
        "research_limitation": (
            "Measured results apply only to this saved local research holdout. Filename grouping "
            "is heuristic, not verified speaker or generator identity. This evaluation does not "
            "establish generalization to unseen speakers, generators, languages, or real-world calls."
        ),
    }
    metadata = {
        "schema": "deepguard-model",
        "version": 1,
        "artifact_type": "deepguard-cnn-gru",
        "model_version": model_version,
        "trained_at_utc": now.isoformat().replace("+00:00", "Z"),
        "label_mapping": dict(LABEL_MAPPING),
        "threshold": 0.5,
        "feature_contract": {
            "version": 1,
            "name": "log-mel-cnn-gru-v1",
            "feature_count": MEL_BINS,
            "sample_rate": SAMPLE_RATE,
            "channels": 1,
            "window_seconds": WINDOW_SECONDS,
            "hop_length_samples": 160,
        },
        "runtime": {
            "model_module": "ai_models.deep_model",
            "preprocess_module": "ai_models.deep_model",
            "model_factory": "load_model",
            "predictor": "predict",
        },
        "architecture": {
            "mel_bins": MEL_BINS,
            "cnn_channels": CNN_CHANNELS,
            "gru_hidden": GRU_HIDDEN,
            "n_fft": 512,
            "hop_length": 160,
            "window_seconds": WINDOW_SECONDS,
            "max_inference_windows": 24,
        },
        "training": training,
        "evaluation": report,
        "weights_sha256": _save_checkpoint(torch, model.cpu(), weights_path),
    }
    _write_json(output, metadata)
    _write_json(report_path, report)
    return metadata, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Train a local CNN-GRU audio research model")
    parser.add_argument("--dataset", default="dataset/prepared")
    parser.add_argument("--output", default="ai_models/artifacts/cnn-gru-local.json")
    parser.add_argument("--epochs", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--learning-rate", type=float, default=1e-3)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--group-by", choices=sorted(GROUPING_VERSIONS), default="filename")
    parser.add_argument("--device", choices=("cpu", "cuda", "auto"), default="cpu")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    try:
        metadata, report = train_cnn_gru(
            args.dataset,
            args.output,
            epochs=args.epochs,
            batch_size=args.batch_size,
            learning_rate=args.learning_rate,
            seed=args.seed,
            test_size=args.test_size,
            group_by=args.group_by,
            device_name=args.device,
            overwrite=args.overwrite,
        )
    except (DatasetError, FileExistsError, OSError, RuntimeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps({
        "model_artifact": str(Path(args.output)),
        "weights_artifact": str(Path(args.output).with_suffix(".pt")),
        "evaluation_report": str(Path(args.output).with_name(Path(args.output).stem + "-evaluation.json")),
        "model_version": metadata["model_version"],
        "training_count": metadata["training"]["train_count"],
        "heldout_count": metadata["training"]["test_count"],
        "metrics": {
            name: report[name]
            for name in ("accuracy", "precision", "recall", "f1", "roc_auc", "brier_score")
        },
        "note": "Research-only metrics; filename groups are heuristic, not speaker/generator-disjoint.",
    }, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
