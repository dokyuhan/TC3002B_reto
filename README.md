# TC3002B Reto: AI Code Detection

This repository contains the software for the capstone challenge in course TC3002B.570. The system estimates whether **one function, in Java or in Python,** was written by a human or by an AI. You paste a function, and the model returns the probability that an AI wrote it, based on the structure of the code. Read the [architecture diagram](docs/architecture.mmd) for the system layout and the [model guide](docs/model_guide.md) for how the model is trained and measured.

> An earlier version compared two programs for plagiarism (a 12 x 12 matrix model, ConPlag and IR Plag data). It was removed: this repository now contains only the single function AI detector. The old code is still in the git history.

## Team

The project team has 3 members:

* Fernando Daniel Monroy Monroy
* Diego De la Vega Saishio
* Do Kyu Han

## How it works

1. **Parse.** The function is parsed into an Abstract Syntax Tree (AST). Every node is mapped to one of 40 states: the 39 most frequent syntax-node types of that language in the training data (`if_statement`, `method_invocation`, `return_statement`, ...), plus `OTHER`. This turns the code into a sequence of states. Comments, formatting, variable names and (in Python) docstrings are ignored on purpose.
2. **Markov matrix.** Count how often state *i* is followed by state *j* and normalize each row. The result is a 40 x 40 transition matrix that describes the structure of the code.
3. **Classify.** A small CNN reads the matrix and outputs the probability that an AI wrote the function. There is one model per language, and you choose the language in the app. The decision threshold depends on the sensitivity you choose: *Balanced*, or *Fewer false alarms*.

The models are trained on [HumanVsAICode](https://huggingface.co/datasets/OSS-forge/HumanVsAICode): the same functions written by a human and by ChatGPT, DeepSeek-Coder and Qwen2.5-Coder, in Java and in Python.

## Repository structure

* `src/vocabulary.py`: Defines the supported languages and the size of the state list; each trained model stores its own 40 states.
* `src/preprocessing/`: Parses source code into AST state sequences (`parser.py`) and holds the input rules shared with training (`filters.py`).
* `src/features/`: Builds the Markov transition matrix of a state sequence.
* `src/models/`: Runs the trained CNN with numpy (`cnn_numpy.py`), so the app does not need PyTorch.
* `src/inference.py`: Runs the full analysis of one function in memory.
* `src/api/`: Exposes the FastAPI HTTP endpoints.
* `ui/`: Runs the Streamlit dashboard and stores demo functions for each language (the same function written by a human and by three AIs).
* `models/`: Stores the files the app loads, one pair per language (`ai_detector_java_*` and `ai_detector_python_*`).
* `model_training/`: Trains and evaluates the CNN with PyTorch and exports its weights to `models/`. See its [README](model_training/README.md).
* `scripts/`: Builds the preprocessed dataset (`build_human_vs_ai.py`).
* `dataset/`: Holds `raw/` (HumanVsAICode, downloaded by you and not committed), `preprocessed/` (AST sequences, committed) and, generated when you train and not committed, `processed/<language>/` (CNN input matrices) and `results/<language>/` (training history and metrics).
* `docs/`: Stores the architecture diagram and the [model guide](docs/model_guide.md) (parameters, training workflow, metrics, and the questions you may be asked).
* `tests/`: Runs unit and API tests.

## Setup

Install Python 3.12 and [`uv`](https://docs.astral.sh/uv/) before you start. Run all commands from the repository root.

```bash
uv sync --locked                 # app dependencies (no PyTorch)
uv run ruff check --select E4,E7,E9,F .
uv run pytest
```

## Run the app

The app needs the files in `models/`, which are committed to the repository.

**Option 1: two terminals (development).**

```bash
# terminal 1: API on http://localhost:8000
uv run uvicorn src.api.main:app --port 8000

# terminal 2: UI on http://localhost:8501
uv run streamlit run ui/app.py
```

The UI calls the API at `http://localhost:8000`. Set `API_URL` to point it somewhere else. Set `MODEL_DIR` to load the model files from another folder (default: `models/`).

**Option 2: Docker Compose (API on 8000, UI on 8501).**

```bash
docker compose up --build
```

**Option 3: one container (what Render runs).** `entrypoint.sh` starts the API, waits for `/health`, then starts the UI on `$PORT` (default 7860).

```bash
docker build -t tc3002b-reto .
docker run -p 7860:7860 tc3002b-reto
```

**Call the API directly:**

```bash
curl http://localhost:8000/health

curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"code": "<one java method or python function>", "language": "java", "operating_mode": "balanced"}'
```

`language` can be `java` or `python`. `/predict` returns `ai_probability`, `predicted_label` (1 = AI), `threshold_used`, `ast_tokens`, `parse_warnings`, an `input_note` when the input has syntax errors, `state_names` and the 40 x 40 `transition_matrix` of the function. The input must contain exactly one function: empty bodies, no function (including the wrong language selected) and several functions are refused with HTTP 422. `operating_mode` can be `balanced` or `low_fpr`; their thresholds are stored in `models/ai_detector_metadata.json`.

## Train the models

Training needs PyTorch, which is not part of the app image. It lives in its own dependency group, so the commands below use `uv run --group train` and uv installs PyTorch the first time you run them. There is one model per language: run the steps once with `--language java` and once with `--language python` (Java is the default). Run everything from the repository root.

```bash
# 0. Download the raw datasets once (505 MB and 652 MB, gitignored)
mkdir -p dataset/raw/human_vs_ai_code
for lang in java python; do
  curl -L -o dataset/raw/human_vs_ai_code/${lang}_dataset.jsonl \
    https://huggingface.co/datasets/OSS-forge/HumanVsAICode/resolve/main/${lang}_dataset.jsonl
done

# 1. Raw functions -> AST state sequences (dataset/preprocessed)
uv run python -m scripts.build_human_vs_ai --language python

# 2. AST sequences -> one 40 x 40 matrix per function (dataset/processed/<language>)
uv run --group train python -m model_training.main build-data --language python

# 3. Train (keeps the best epoch in model_training/checkpoints/best_<language>.pt)
uv run --group train python -m model_training.main train --language python

# 4. Evaluate on the test split, with a per-author report
uv run --group train python -m model_training.main evaluate --language python

# 5. Copy the trained weights into models/ for the app
uv run --group train python -m model_training.export_numpy --language python

# 6. Check that the app and PyTorch agree
uv run --group train python -m pytest model_training/tests
```

All hyperparameters live in `model_training/config.py`; metrics are written to `dataset/results/<language>/`. See the [model_training README](model_training/README.md) for what every step and function does, and the [model guide](docs/model_guide.md) for every parameter, the training workflow and every metric.

## Results

Test split of HumanVsAICode for each language (functions that never appear in training). The thresholds were chosen on validation (0.46 for Java, 0.52 for Python). The full explanation of every number is in the [model guide](docs/model_guide.md).

| Metric | Java CNN | Java baseline | Python CNN | Python baseline |
|---|---|---|---|---|
| Test functions | 8,421 | 8,421 | 7,349 | 7,349 |
| Accuracy | 0.762 | 0.724 | 0.794 | 0.795 |
| Balanced accuracy | 0.762 | 0.736 | 0.801 | 0.796 |
| ROC-AUC | 0.849 | 0.814 | 0.888 | 0.878 |
| AI code detected | 0.763 | 0.697 | 0.766 | 0.792 |
| Human code flagged as AI | 0.238 | 0.226 | 0.165 | 0.200 |

The baseline is a logistic regression on the same matrix. Detection per AI (Java / Python): ChatGPT 0.76 / 0.78, DeepSeek 0.86 / 0.81, Qwen 0.69 / 0.74. The *Fewer false alarms* mode flags about 5% of human code as AI, and detects 47% (Java) and 53% (Python) of AI code. Generalization to an AI the model never saw is only partial. Leaving one AI out of training, its detection goes (Java / Python) from 0.69 / 0.74 to 0.53 / 0.53 for Qwen, from 0.76 / 0.78 to 0.71 / 0.76 for ChatGPT, and from 0.86 / 0.81 to 0.79 / 0.83 for DeepSeek, so expect lower accuracy on code from other LLMs than the three in the dataset.

Java is scored on functions with exactly one method, the same rule the app applies. Allowing several methods gave a higher score (balanced accuracy 0.783) because AI answers often add helper methods and human samples rarely do, so that was a shortcut and it was removed.

Limitations:

* The detectors only partly generalize to AI models they were not trained on, and they are a moderate signal, not proof: 17-24% of human functions are flagged and about a quarter of AI functions are missed.
* The human code comes from older GitHub snapshots and the AI code was generated recently, so the model may partly detect "modern versus old style". For example, Python f-strings appear in about 1% of the human samples and in 10-21% of the AI ones.
* They work on single functions and have not been tested on whole files. The AI code in the training data was generated from docstrings.
* Only structure is used. Comments, formatting and docstrings are ignored on purpose, because in this dataset they are shortcuts.
* The matrix discards names, nesting and statement order, which limits what any model can learn from it. The simple logistic baseline is close to the CNN (0.5 to 3 points of balanced accuracy), so most of the signal is in the matrix itself.
* Only Java and Python are supported, and code pasted under the wrong language is refused because no function of that language is found.

## Deployment

CI (`.github/workflows/ci.yaml`) runs the linter and the tests on every push and pull request to `main`. A push to `main` that passes triggers a Render deploy, which builds the `Dockerfile`. The image contains `src/`, `ui/` and `models/` only. It does not contain PyTorch or `dataset/`.
