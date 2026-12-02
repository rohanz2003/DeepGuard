# Local audio research baseline

This is a **research-only** NumPy logistic-regression baseline, not a trained
CNN/RNN or a production deepfake detector. The backend can load its safe JSON
artifact. No pickle, joblib, remote inference, or automatic model download is used.

## Prepare MP3 data without changing originals

Labels come from the two folders and are not independently verified:

```text
dataset/
├── real/  # original MP3/WAV files, optionally in nested folders
└── fake/  # original MP3/WAV files, optionally in nested folders
```

Run from the workspace root in PowerShell:

```powershell
backend\.venv\Scripts\python.exe -m pip install -r ai_models\requirements.txt -r ai_models\requirements-preparation.txt
backend\.venv\Scripts\python.exe -m ai_models.prepare --source dataset --output dataset/prepared --skip-invalid
```

The optional pinned `imageio-ffmpeg` wheel supplies a local decoder if FFmpeg
is not on PATH. You can instead use `--ffmpeg "C:/path/to/ffmpeg.exe"`.
No audio is uploaded to a third party. Source files are never renamed or deleted.

The separate prepared dataset contains mono, 16 kHz, signed-16-bit PCM WAVs
and a private `manifest.json` mapping hashed output names to originals. It
retains only unique decoded audio, rejects cross-label content conflicts, and
accepts durations of 1–300 seconds. It never pads short clips or silently clips
long recordings. `--skip-invalid` records rejects and continues; without it,
any rejected file prevents publication of usable training data.

Every output directory must be new. Reruns refuse even an empty existing output;
use a new name such as `dataset/prepared-v2`. Failed runs leave a failure manifest,
not a partial usable dataset. Review exclusions in that local manifest. Originals,
prepared audio, manifests, and detailed provenance are gitignored. The reviewed
research baseline JSON is bundled for the demo deployment; it contains model
parameters and provenance metadata, not raw audio.

## Train, then evaluate the exact saved holdout

```powershell
backend\.venv\Scripts\python.exe -m ai_models.train --dataset dataset/prepared --output ai_models/artifacts/baseline.json --group-by filename --seed 1337 --test-size 0.2
backend\.venv\Scripts\python.exe -m ai_models.evaluate --model ai_models/artifacts/baseline.json --dataset dataset/prepared --output ai_models/artifacts/baseline-evaluation.json
backend\.venv\Scripts\python.exe -m ai_models.smoke --model ai_models/artifacts/baseline.json --dataset dataset/prepared
```

Existing model/report files require explicit `--overwrite`. Prefer new artifact
names for a new experiment. Train and held-out data must each contain both labels
and at least two independent groups per class must be available before splitting.

## Train the optional CNN-GRU model

The local CNN-GRU uses PyTorch only; torchaudio and external datasets are not
required. Install the AI requirements in the project virtual environment, then
train on the prepared local WAVs:

```powershell
backend\.venv\Scripts\python.exe -m pip install -r ai_models\requirements.txt
backend\.venv\Scripts\python.exe -m ai_models.deep_train --dataset dataset\prepared --output ai_models\artifacts\cnn-gru-local.json --epochs 8 --batch-size 8 --device cpu
```

Training uses one reproducible random five-second crop per clip per epoch.
Evaluation scores non-overlapping five-second windows and averages them per
recording, with at most 24 windows per recording. The command writes a JSON
artifact, a `.pt` state-dict checkpoint, and a measured held-out evaluation
report. Existing output files are not overwritten unless `--overwrite` is
explicitly supplied. The original logistic-regression baseline is not replaced.

To select the CNN-GRU for the local API, point the private `backend\.env` setting
at the new metadata file and restart the backend:

```dotenv
MODEL_ARTIFACT_PATH=../ai_models/artifacts/cnn-gru-local.json
```

The API continues to label results research-only. The filename-based split is
heuristic and does not prove speaker- or generator-disjoint performance; the
local holdout is not external validation or evidence of scam detection.

`--group-by filename` uses original manifest names for inferred speaker IDs,
clip/sentence/line/prompt IDs, and copy variants. These are grouping hints only;
filenames and text are **not model features**. Default `--group-by content` only
groups exact decoded duplicates. Related aliases are joined before deduplication.
Normalization is fitted on training rows only. Seed 1337 and fraction 0.2 are fixed
before testing; this pipeline does not tune thresholds using the holdout.

Artifact version 1.1 stores exact train/test membership, dataset fingerprints,
group IDs, UTC training time, label mapping, threshold, and preprocessing metadata.
Evaluation reuses this membership, not a new random split. Changes to the dataset,
manifest, or requested seed/fraction/grouping cause evaluation to fail. Old artifacts
without this provenance must be retrained. Reports contain aggregate measured
accuracy, precision/recall/F1, confusion matrix, ROC-AUC, Brier score, and measured
audio-read/preprocessing plus inference latency. No general accuracy is promised.

The smoke command uses Flask's test client, injected local identity, and an
ephemeral repository for two saved holdout files. It verifies inference and scan
create/read/delete **without cloud writes**; it is not a live Firebase login test.

## Preprocessing and score semantics

The existing 36-feature `log-spectrum-rms-zcr-v1` contract is unchanged:

- 32 log-power spectral-band means, 25 ms Hann frames, 10 ms hop, 512-point FFT;
- RMS mean and standard deviation;
- zero-crossing mean and standard deviation.

The WAV preprocessor supports PCM widths of 1/2/3/4 bytes, mixes channels to mono,
and linearly resamples to 16 kHz. Preparation uses the local FFmpeg resampler and
writes 16 kHz data, so no second resampling is needed for prepared WAVs.

Score `1` is the synthetic-audio direction and `0` the bonafide direction. It is
**uncalibrated**, not a reliable probability of fraud. The fixed evaluation cutoff
is 0.5. The UI additionally marks the 0.35–0.5 band as needing review; that band is
a heuristic, not a separately evaluated decision rule. Scam-language analysis is
a separate API feature and is not part of audio model training; no call-blocking
action is part of training.

## Enable for local research or the demo deployment

In private `backend/.env`:

```dotenv
MODEL_ARTIFACT_PATH=../ai_models/artifacts/baseline.json
MODEL_THRESHOLD=0.5
```

Relative artifact paths resolve from `backend/`, independent of shell directory.
When this variable is empty, the backend automatically uses the bundled
`ai_models/artifacts/baseline.json` when that file is present.
Restart Flask and inspect `/api/health`. Model readiness is separate from Firestore
readiness; scan history still requires working Firebase/Firestore configuration.
The web upload endpoint accepts **PCM WAV and MP3**. MP3 uploads are decoded by
the backend's local FFmpeg boundary and normalized to mono 16 kHz signed-16-bit
PCM WAV for inference. The local dataset preparation tool remains separate from
the API upload path.

## Limitations and checks

The supplied recordings' labels, source licenses, speakers, transcript IDs, and
generator identities have not been independently audited. Exact duplicates are
removed but near duplicates can remain. Filename grouping cannot guarantee unseen
speakers, generators, or text. Source/codec/language differences may dominate these
simple spectral features. A measured holdout result is not real-world validation.
Test on a separate, verified speaker/generator-disjoint corpus before deployment.

```powershell
backend\.venv\Scripts\python.exe -m unittest discover -s ai_models/tests -v
```

## Validation, augmentation, and calibration

The training command can add deterministic robustness variants **only to the
training membership**. The saved holdout is never augmented:

```powershell
backend\.venv\Scripts\python.exe -m ai_models.train `
  --dataset dataset/prepared-v2 `
  --output ai_models/artifacts/baseline-v2.json `
  --group-by filename `
  --augment noise --augment telephone --augment reverb --augment compression --augment pitch
```

The augmentation methods approximate additive noise, telephone bandwidth,
reverberation, quantization/compression, and pitch variation. They are not a
substitute for evaluation on real codecs and acoustic environments.

Audit a separately sourced corpus with a sidecar CSV/JSON containing at least
`path`, `label`, `speaker_id`, `generator_id`, `language`, `license`, and
`codec`:

```powershell
backend\.venv\Scripts\python.exe -m ai_models.audit `
  --dataset validation/prepared `
  --metadata validation/metadata.csv `
  --reference-metadata dataset-metadata/training.csv `
  --strict --output validation/audit.json
```

Then evaluate the saved model without redrawing its holdout:

```powershell
backend\.venv\Scripts\python.exe -m ai_models.external_evaluate `
  --model ai_models/artifacts/baseline-v2.json `
  --dataset validation/prepared `
  --metadata validation/metadata.csv `
  --reference-metadata dataset-metadata/training.csv `
  --output validation/external-evaluation.json
```

Calibration and threshold selection are a separate step. The output records
the calibration corpus fingerprint and explicit false-positive/false-negative
costs; it must not be generated from the model's training or holdout rows:

```powershell
backend\.venv\Scripts\python.exe -m ai_models.calibration `
  --model ai_models/artifacts/baseline-v2.json `
  --dataset validation/prepared `
  --output ai_models/artifacts/baseline-v2-policy.json `
  --false-positive-cost 2 `
  --false-negative-cost 5
```

Configure `MODEL_POLICY_PATH` only after reviewing the external evaluation and
cost assumptions. The API exposes both the raw uncalibrated synthetic-audio
score and the separately calibrated review score; neither is a fraud
probability.
