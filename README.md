# TC3002B Reto: Code Plagiarism & AI Code Detection

This repository contains the software for the capstone challenge in course TC3002B.570. The system runs 2 isolated detection tasks over structural AST Markov transitions: **Pairwise Plagiarism** (`Pairwise LightGBM` default, `Pairwise CNN` selectable, Java) and **AI Plagiarism** (`AI Code CNN` single function detector trained on `OSS-forge/HumanVsAICode` for Java and Python). The live application runs at https://tc3002b-reto.onrender.com/. Read the [architecture diagram](docs/architecture.mmd) and [evaluation report](docs/evaluation/metrics_tables.md) for system details and benchmark results.

## Team

The project team has 3 members:

* Fernando Daniel Monroy Monroy
* Diego De la Vega Saishio
* Do Kyu Han

## How it works

1. **Parse.** Each input is parsed into an Abstract Syntax Tree (AST) with Tree Sitter.
   * **Pairwise Plagiarism:** Nodes map to 12 structural states (`IMPORT`, `FUNCTION`, `CLASS`, `ASSIGN`, `IF`, `FOR`, `WHILE`, `CALL`, `RETURN`, `EXCEPTION`, `OP`, `OTHER`), yielding a 12 x 12 Markov transition matrix.
   * **AI Plagiarism:** Nodes map to 40 per language states (the 39 most frequent syntax node types for Java or Python plus `OTHER`), skipping comments, formatting, identifiers, and Python docstrings, yielding a 40 x 40 Markov transition matrix.
2. **Classify.** Each task loads its own manifest and models independently:
   * **Pairwise Plagiarism (`models/pairwise_plagiarism/manifest.json`):**
     * **Pairwise LightGBM (`lgbm`, default):** Platt calibrated gradient boosted classifier on smoothed (`alpha = 0.01`) symmetric features, divergence metrics, and sequence perplexities.
     * **Pairwise CNN (`cnn`, selectable):** Compact PyTorch trained, NumPy evaluated CNN on unsmoothed (`alpha = 0.0`) 3 channel tensors `[P_A, P_B, P_A - P_B]`, symmetrized across `(A, B)` and `(B, A)`.
   * **AI Plagiarism (`models/ai_plagiarism/manifest.json`):**
     * **AI Code CNN (`cnn`, default):** Compact PyTorch trained, NumPy evaluated 1 channel CNN (`[P]`, `alpha = 0.0`) trained on block disjoint single functions from `OSS-forge/HumanVsAICode` (`Java`: `10324` test functions, ROC AUC `0.8744`, F1 `0.8198` at `0.51`, `low_fpr 0.74`; `Python`: `7349` test functions, ROC AUC `0.8882`, F1 `0.8152` at `0.52`, `low_fpr 0.79`).
3. **Inspect.** Alongside the verdict and active decision threshold, the dashboard reports model agnostic diagnostics: Markov similarity (Jensen Shannon divergence), Frobenius distance, character n gram TF IDF cosine, transition delta heatmap, and code diff for pairwise mode; AST perplexity, token count, and transition matrix heatmap for AI plagiarism mode.

The 2 tasks stay strictly isolated: pairwise models learn binary pairwise plagiarism labels (`ConPlag`, `IR Plag`), while the AI Code CNN learns single function human vs AI authorship (`HumanVsAICode`).

## Repository structure

* `src/vocabulary.py`: Defines the 12 pairwise AST states, `MODEL_NUM_STATES = 40`, function node types, and supported languages.
* `src/preprocessing/`: Normalizes source code (`normalizer.py`), inspects single Java and Python functions and empty stubs (`filters.py`), and parses files into AST state sequences (`parser.py`).
* `src/features/`: Builds Markov transition matrices and pairwise tensors.
* `src/models/`: Implements similarity baselines (`baseline.py`), LightGBM classifier (`classifier.py`), channel agnostic NumPy CNN forward pass (`cnn_numpy.py`), the task isolated registry (`registry.py`), and the multi language `ai_plagiarism` CNN scorer and loader (`ai_plagiarism.py`).
* `src/inference.py`: Loads isolated `pairwise_plagiarism` and `ai_plagiarism` task bundles and runs inference in memory.
* `src/api/`: Exposes FastAPI endpoints (`/health`, `/predict/pairwise_plagiarism`, `/predict`, `/predict/ai_plagiarism`).
* `ui/`: Runs the Streamlit dashboard with a sidebar `Detection Mode` selector switching between `Pairwise Plagiarism` (`3` Java demo pairs) and `AI Plagiarism` (`4` Java and `4` Python held out demo functions).
* `models/`: Split cleanly by task into `models/pairwise_plagiarism/` (`manifest.json`, `lgbm_metadata.json`, `cnn_metadata.json`, `plagiarism_lgbm.joblib`, `cnn_weights.npz`, `tfidf_baseline.joblib`) and `models/ai_plagiarism/` (`manifest.json`, `cnn_metadata.json`, `cnn_java_metadata.json`, `cnn_java_weights.npz`, `cnn_python_metadata.json`, `cnn_python_weights.npz`).
* `model_training/`: Trains, baselines, evaluates, and exports both `pairwise_plagiarism` and `ai_plagiarism` PyTorch CNNs into `models/`. See its [README](model_training/README.md).
* `scripts/`: Runs dataset preparation (`build_datasets.py`, `build_human_vs_ai.py`), LightGBM + TF IDF training (`train.py`, `fit_tfidf.py`), cross domain evaluation (`evaluate.py`), and chart generation (`generate_plots.py`).
* `dataset/`: Holds `raw/` (ConPlag and IR Plag pairs) and `preprocessed/` (ConPlag, IR Plag, and HumanVsAICode Java & Python AST sequences). Derived `processed/` matrices and `results/` JSON files are gitignored.
* `docs/`: Stores the architecture diagram, evaluation metrics tables, and figures.
* `tests/`: Runs unit, parity, UI, and FastAPI tests.

## Setup

Install Python 3.12 and [`uv`](https://docs.astral.sh/uv/) before you start. Run all commands from the repository root.

```bash
uv sync --locked                 # app dependencies (no PyTorch)
uv run ruff check --select E4,E7,E9,F .
uv run pytest
```

## Run the app

The app loads each task's registered artifacts from `models/pairwise_plagiarism/manifest.json` and `models/ai_plagiarism/manifest.json`.

**Option 1: two terminals (development).**

```bash
# terminal 1: API on http://localhost:8000
uv run uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# terminal 2: UI on http://localhost:8501
uv run streamlit run ui/app.py
```

**Option 2: Docker (production image, API + UI in one container).**

```bash
docker build -t code-plagiarism-detector .
docker run --rm -p 8501:8501 -p 8000:8000 code-plagiarism-detector
```

**Call the API directly:**

```bash
# Health check
curl http://localhost:8000/health

# Pairwise plagiarism (model: lgbm or cnn; operating_mode: balanced or low_fpr)
curl -X POST http://localhost:8000/predict/pairwise_plagiarism \
  -H "Content-Type: application/json" \
  -d '{"code_a": "<java source A>", "code_b": "<java source B>", "language": "java", "operating_mode": "balanced", "model": "lgbm"}'

# Single function AI plagiarism (1 Java method or Python def; language: java or python; operating_mode: balanced or low_fpr)
curl -X POST http://localhost:8000/predict/ai_plagiarism \
  -H "Content-Type: application/json" \
  -d '{"code": "<java method or python def>", "language": "java", "operating_mode": "balanced"}'
```

`GET /health` returns per task readiness under `tasks` (`pairwise_plagiarism` and `ai_plagiarism`) alongside top level `default_model` and `available_models` descriptors. `POST /predict/pairwise_plagiarism` accepts optional `model` (`lgbm` or `cnn`, defaulting to `default_model`) and `operating_mode` (`balanced` or `low_fpr`). `POST /predict/ai_plagiarism` scores single Java methods or Python functions via `models/ai_plagiarism/` (`40x40` per language AST states) and rejects files with `0` or `2+` methods/functions with HTTP `422`.

## Training and evaluation

```bash
# 1. Raw Java pairs -> AST sequences (dataset/preprocessed)
uv run python -m scripts.build_datasets
# Optional: rebuild HumanVsAICode sequences from local raw JSONL (java or python)
uv run python -m scripts.build_human_vs_ai --language java
uv run python -m scripts.build_human_vs_ai --language python

# 2. Train LightGBM + TF IDF baseline (updates models/pairwise_plagiarism/)
uv run python -m scripts.train

# 3. Train and export optional PyTorch CNNs (CPU wheel index via --group train)
uv run --group train python -m model_training.main --task pairwise_plagiarism build-data
uv run --group train python -m model_training.main --task pairwise_plagiarism train
uv run --group train python -m model_training.main --task pairwise_plagiarism evaluate
uv run --group train python -m model_training.export_numpy --task pairwise_plagiarism

for lang in java python; do
  uv run --group train python -m model_training.main --task ai_plagiarism --language $lang build-data
  uv run --group train python -m model_training.main --task ai_plagiarism --language $lang train
  uv run --group train python -m model_training.baseline --task ai_plagiarism --language $lang
  uv run --group train python -m model_training.main --task ai_plagiarism --language $lang evaluate
  uv run --group train python -m model_training.export_numpy --task ai_plagiarism --language $lang
done
uv run --group train python -m pytest tests/test_numpy_parity.py

# 4. Run full evaluation report and regenerate charts (docs/evaluation/)
uv run python -m scripts.evaluate
uv run python -m scripts.generate_plots
```

## Deployment

CI (`.github/workflows/ci.yaml`) runs ruff lint and pytest on every push and pull request to `main`. Passing pushes to `main` trigger a Render deploy using `Dockerfile`, which packages `src/`, `ui/`, and `models/` without PyTorch or `dataset/`.
