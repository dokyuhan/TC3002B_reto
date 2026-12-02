# model_training: training, evaluating, and exporting the AST Markov CNNs

This folder holds everything needed to **train, evaluate, baseline, and export** both PyTorch CNN models in this repository:

* **`pairwise_plagiarism` (`PlagiarismCNN`, 3 channels):** compares two Java files via `[P_A, P_B, P_A - P_B]` on `ConPlag` (with zero shot evaluation on `IR Plag`).
* **`ai_plagiarism` (`AiCodeCNN`, 1 channel):** classifies a single Java method as human written or AI generated via `[P]` on `OSS-forge/HumanVsAICode`.

The production FastAPI app does not import `model_training/` or PyTorch at runtime: it loads only the exported `.npz` weights, metadata JSON, and task manifests written by `export_numpy.py` into `../models/<task>/`.

Run every command from the **repository root** with `uv run --group train` (installs CPU PyTorch on first use).

```bash
# Pairwise Plagiarism (default --task pairwise_plagiarism)
uv run --group train python -m model_training.main --task pairwise_plagiarism build-data
uv run --group train python -m model_training.main --task pairwise_plagiarism train
uv run --group train python -m model_training.main --task pairwise_plagiarism evaluate
uv run --group train python -m model_training.main --task pairwise_plagiarism evaluate --ir-plag
uv run --group train python -m model_training.export_numpy --task pairwise_plagiarism
uv run --group train python -m model_training.baseline --task pairwise_plagiarism

# AI Plagiarism (single function human vs AI, --language java|python)
uv run --group train python -m model_training.main --task ai_plagiarism --language java build-data
uv run --group train python -m model_training.main --task ai_plagiarism --language java train
uv run --group train python -m model_training.main --task ai_plagiarism --language java evaluate
uv run --group train python -m model_training.export_numpy --task ai_plagiarism --language java
uv run --group train python -m model_training.baseline --task ai_plagiarism --language java

# Optional: verify PyTorch vs NumPy numerical parity for both 1 channel and 3 channel CNNs
uv run --group train python -m pytest tests/test_numpy_parity.py
```

## 1. The idea

Programs are represented by their **AST structural flow**, independent of identifier names and formatting:

* Each Java program or method becomes a sequence of 12 AST states (`IMPORT`, `FUNCTION`, `CLASS`, `ASSIGN`, `IF`, `FOR`, `WHILE`, `CALL`, `RETURN`, `EXCEPTION`, `OP`, `OTHER`), built by `src/preprocessing/` and `scripts/build_datasets.py` (pairwise) or `scripts/build_human_vs_ai.py` (AI plagiarism).
* Each sequence becomes an unsmoothed (`alpha = 0.0`) **12 x 12 first order Markov transition matrix** `P`: cell `(i, j)` is the empirical probability that state `j` follows state `i`. Empty states have all zero rows.
* For `pairwise_plagiarism`, each pair becomes a 3 channel tensor `[P_A, P_B, P_A - P_B]` of shape `(3, 12, 12)` (`y = 1` plagiarized, `y = 0` clean).
* For `ai_plagiarism`, each function (Java or Python) maps to 40 per language syntax node type states (`MODEL_NUM_STATES = 40`, top 39 node types plus `OTHER`) and becomes a 1 channel tensor `[P]` of shape `(1, 40, 40)` (`y = 1` AI generated, `y = 0` human written).

**Why a CNN on a transition matrix?** It is an empirical hypothesis rather than a spatial prior, because AST states do not have natural 2D pixel adjacency. The flattened logistic regression baseline (`baseline.py`) exists for both tasks to verify whether the CNN learns nonlinear structure beyond a linear model.

## 2. Pipelines by task

### `pairwise_plagiarism`

```
dataset/preprocessed/conplag_v2_sequences.npz     AST state sequences (scripts/build_datasets.py)
dataset/preprocessed/ir_plag_sequences.npz
        |  main.py --task pairwise_plagiarism build-data   (data/build_matrices.py)
        v
dataset/processed/{train,val,test,ir_plag}.npz    X (N,3,12,12), y, group[, levels]
        |  main.py --task pairwise_plagiarism train        (training/trainer.py)
        v
model_training/checkpoints/best.pt                best weights + validation threshold
dataset/results/history.json                      per epoch loss, accuracy, F1
        |  main.py --task pairwise_plagiarism evaluate [--ir-plag]
        v
dataset/results/test_metrics.json, ir_plag_metrics.json
        |  export_numpy.py --task pairwise_plagiarism
        v
models/pairwise_plagiarism/cnn_weights.npz + cnn_metadata.json + manifest.json
```

* Splits are grouped by programming problem (`562` train, `168` val, `181` test on ConPlag v2; `460` zero shot diagnostic pairs on IR Plag).
* At inference and export time, predictions are symmetrized by averaging `P(A, B)` and `P(B, A)`.

### `ai_plagiarism`

```
dataset/preprocessed/human_vs_ai_<lang>_sequences.npz   block disjoint AST sequences (scripts/build_human_vs_ai.py)
        |  main.py --task ai_plagiarism --language <lang> build-data
        v
dataset/processed/ai_plagiarism/<lang>/{train,val,test}.npz   X (N,1,40,40), y, source
        |  main.py --task ai_plagiarism --language <lang> train
        v
model_training/checkpoints/ai_plagiarism_<lang>_best.pt       best weights + validation threshold
dataset/results/ai_plagiarism/<lang>/history.json             per epoch loss, accuracy, F1
        |  main.py --task ai_plagiarism --language <lang> evaluate
        v
dataset/results/ai_plagiarism/<lang>/test_metrics.json        overall + per source breakdown
        |  export_numpy.py --task ai_plagiarism --language <lang>
        v
models/ai_plagiarism/cnn_<lang>_weights.npz + cnn_<lang>_metadata.json + manifest.json
```

* `scripts/build_human_vs_ai.py` filters out top level type declarations and empty stubs using `src/preprocessing/filters.py` (`inspect_java_single_unit`), wraps standalone methods in `class W { ... }` before Tree Sitter parsing, and splits into contiguous index blocks (`train`, `val`, `test`) so correlated source rows do not leak across splits.
* `TaskProfile` for `ai_plagiarism` sets `exclude_train_val_sources=("codellama",)` so CodeLlama functions stay held out during training and validation while appearing in test `per_source` reporting.

## 3. The network (`network/cnn_torch.py`)

Both tasks share `MarkovCNN`, with thin task subclasses `PlagiarismCNN` (`in_channels = 3`) and `AiCodeCNN` (`in_channels = 1`):

```
input                    (C, 12, 12)   C = 3 (pairwise) or C = 1 (ai_plagiarism)
Conv 3x3, pad 1 + ReLU   (16, 12, 12)
MaxPool 2x2              (16, 6, 6)
Conv 3x3, pad 1 + ReLU   (32, 6, 6)
AdaptiveAvgPool 4x4      (32, 4, 4)
Flatten                  512
Dropout + Linear + ReLU  64
Dropout + Linear         1             logit -> sigmoid probability
```

The compact backbone (~38k parameters) keeps overfitting controlled and executes in pure NumPy inside `src/models/cnn_numpy.py`.

## 4. Configuration (`config.py`)

Shared hyperparameters and per task `TaskProfile` definitions live in `model_training/config.py`.

| Setting | Value | Meaning |
|---|---|---|
| `EPOCHS` | `100` | Maximum training epochs |
| `BATCH_SIZE` | `32` | Pairwise mini batch size (`64` in `ai_plagiarism` profile) |
| `LEARNING_RATE` | `1e-3` | Adam learning rate |
| `WEIGHT_DECAY` | `1e-4` | L2 weight decay |
| `PATIENCE` | `15` | Early stopping patience on validation loss (`10` in `ai_plagiarism` profile) |
| `MIN_DELTA` | `1e-3` | Minimum validation loss improvement |
| `SEED` | `42` | Global reproducibility seed |
| `DEVICE` | `auto` | `auto`, `cpu`, `cuda`, or `mps` |
| `CONV_CHANNELS` | `(16, 32)` | Filters in the two convolution layers |
| `HIDDEN_DIM` | `64` | Units in the hidden linear layer |
| `DROPOUT` | `0.4` | Dropout probability |
| `POOL_SIZE` | `4` | Adaptive average pooling output grid size |
| `LOW_FPR_TARGET` | `0.05` | Validation target false positive rate for `threshold_low_fpr` |

Each `TaskProfile` returned by `get_task_profile(task)` configures task specific paths, channel count, `symmetric` flag, `exclude_train_val_sources`, `class_names`, `supported_languages`, `default_model`, `tfidf_artifact`, and `min_low_fpr_threshold`.

## 5. Module reference

### `main.py`

| Function | What it does |
|---|---|
| `build_parser()` | Builds the torch free CLI argument parser (`--task`, `build-data`, `train`, `evaluate`, `predict`). |
| `resolve_evaluate_targets(profile, args)` | Resolves target `.npz` and metrics JSON paths, rejecting `--ir-plag` on tasks without `ir_plag_path`. |
| `build_data(profile)` | Converts preprocessed AST sequences into task `.npz` matrix splits. |
| `train(profile)` | Loads train/val splits via `load_task_split`, trains `MarkovCNN`, selects validation threshold, and writes checkpoint + history. |
| `evaluate(profile, data_path, out_path)` | Evaluates the checkpoint, computing `per_level` when `levels` exist and `per_source` when `source` exists. |
| `predict(profile, index, data_path)` | Prints probabilities and binary labels for a split or single sample index. |

### `data/`

* `build_matrices.py`: builds unsmoothed transition matrices via `_matrices`, with unified `_convert_splits` backing `convert` (3 channel pairwise), `convert_single_file` (1 channel AI plagiarism), and `convert_diagnostic` (IR Plag with `levels`).
* `features.py`: validates transition matrix bounds/row sums (`validate_transition_matrices`) and 1 channel or 3 channel feature tensors (`validate_features`).
* `data_loader.py`: `load_split`, `exclude_sources`, `load_task_split` (applies profile source exclusions cleanly across `main.py`, `baseline.py`, `export_numpy.py`), `get_data_info`, and lazy torch `make_dataloader`.
* `dataset.py`: `PlagiarismDataset` wrapping `(X, y)` as PyTorch `float32` tensors.

### `network/`

* `cnn_torch.py`: `AdaptiveAvgPool2dMPS`, `MarkovCNN`, `PlagiarismCNN`, and `AiCodeCNN`.
* `checkpoints.py`: `save_checkpoint` and `load_checkpoint` (reconstructs `MarkovCNN` with plain Python metadata).
* `predictor.py`: `Predictor` and `predict(..., symmetric=None)`; defaults `symmetric` to `True` for 3 channel checkpoints and `False` for 1 channel checkpoints.

### `training/`

* `trainer.py`: `TrainConfig`, `EarlyStopping`, `train_one_epoch`, `run_inference`, and `fit`.
* `metrics.py`: `compute_metrics`, `select_threshold` (rounded grid search maximizing validation F1), `threshold_for_fpr` (vectorized negative score sweep), `per_level`, `per_source`, `format_summary`, and `save_metrics`.

### `baseline.py` and `export_numpy.py`

* `baseline.py`: flattens `(C, 12, 12)` matrices into `C * 144` vectors, trains `LogisticRegression` on the active task's train split, selects validation threshold, and reports test (+ IR Plag or per source) metrics.
* `export_numpy.py`: exports PyTorch weights to `models/<task>/cnn_weights.npz`, asserts PyTorch vs `NumpyCnnClassifier` parity (`max |diff| < 1e-4`), computes `balanced` and `low_fpr` thresholds on validation, writes `cnn_metadata.json`, and updates `models/<task>/manifest.json`.

## 6. Known limits

* The 12 x 12 first order AST transition matrix discards identifiers, literal values, nesting depth, and long range control flow.
* In `pairwise_plagiarism`, hard refactoring levels (`L5`, `L6`) approach chance and non plagiarized IR Plag pairs solving the same problem can trigger false positives.
* In `ai_plagiarism`, the model was trained on single Java methods and degrades on short snippets or multi method classes; outputs are a statistical triage signal rather than proof of authorship.
* Only Java is calibrated in the shipped artifacts.
