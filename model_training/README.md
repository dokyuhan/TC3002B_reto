# Guide for the model trainning (folder name: model_training)

This folder holds everything needed to **train and test** the CNN that decides whether **one function (Java or Python)** has characteristic of an AI written code or human written code. There is **one model per language**, each trained on its own data. The app does not use this code at runtime: it only uses the weights that `export_numpy.py` copies into `../models/`.

For a plain-language explanation of every parameter, the training workflow and every metric, read the [model guide](../docs/model_guide.md).

Run every command from the **repository root**, with `uv run --group train` (this installs PyTorch the first time). Every command takes `--language java` (the default) or `--language python`; run the whole sequence once per language.

```bash
# 0. Download the raw dataset once (see section 2), then, for each language (shown for python):
uv run python -m scripts.build_human_vs_ai --language python                       # 1. raw functions -> AST state sequences
uv run --group train python -m model_training.main build-data --language python    # 2. sequences -> Markov matrices
uv run --group train python -m model_training.main train --language python         # 3. train, keep the best epoch
uv run --group train python -m model_training.main evaluate --language python      # 4. test set + per-author report
uv run --group train python -m model_training.export_numpy --language python       # 5. copy the weights for the app
uv run --group train python -m model_training.baseline --language python           # (optional) logistic baseline
uv run --group train python -m pytest model_training/tests                         # (optional) torch vs numpy check
```

## 1. The idea

The model learns **structural habits** that differ between human and AI code.

* A function (a Java method or a Python `def`) becomes a sequence of 40 AST states, using the parser in `src/preprocessing`. A state is a syntax-node type (`if_statement`, `method_invocation`, `return_statement`, ...): the 39 most frequent types in the training split of that language, plus `OTHER` for all the rest. `build_human_vs_ai.py` chooses them and saves the list (`state_names`); `export_numpy.py` copies it into the model metadata, so the app uses the same states.
* The sequence becomes a **40 x 40 Markov transition matrix**: cell `(i, j)` is the probability that state `j` follows state `i`. Each row sums to 1, or is all zeros if the state never appears.
* The CNN reads that matrix (1 channel, shape `(1, 40, 40)`) and outputs one number: the probability that the function was written by an AI.

**Labels.** `y = 1` means AI-written, `y = 0` means human-written. A second array, `source`, records who wrote each sample (`human`, `chatgpt`, `deepseek`, `qwen`). It is never an input to the model; it only lets us report results per author.

**Why a CNN on a transition matrix?** It is a hypothesis, not a fact. Matrix positions are AST categories, not neighbouring pixels, so convolution is not a natural fit. `baseline.py` (logistic regression) exists to show what the CNN adds.

## 2. The dataset

[HumanVsAICode](https://huggingface.co/datasets/OSS-forge/HumanVsAICode) (CC-BY-SA-4.0, Cotroneo, Improta and Liguori, ISSRE 2025). Each row is one function with one human implementation (from GitHub, via CodeSearchNet) and up to three AI implementations: ChatGPT (gpt-3.5-turbo), DeepSeek-Coder-Instruct 33B and Qwen2.5-Coder-Instruct 32B. The Java file has 221,796 functions (505 MB) and the Python file has 285,249 (652 MB). Download what you need once; they are gitignored:

```bash
mkdir -p dataset/raw/human_vs_ai_code
for lang in java python; do
  curl -L -o dataset/raw/human_vs_ai_code/${lang}_dataset.jsonl \
    https://huggingface.co/datasets/OSS-forge/HumanVsAICode/resolve/main/${lang}_dataset.jsonl
done
```

**Preprocessing (`scripts/build_human_vs_ai.py`)** samples about 20,000 functions per language and turns every version into one labeled sample. Java:

| Split | Programs | Human | ChatGPT | DeepSeek | Qwen |
|---|---|---|---|---|---|
| train | 39,174 | 13,521 | 11,887 | 6,209 | 7,557 |
| val | 8,359 | 2,899 | 2,548 | 1,290 | 1,622 |
| test | 8,421 | 2,891 | 2,555 | 1,336 | 1,639 |

Python:

| Split | Programs | Human | ChatGPT | DeepSeek | Qwen |
|---|---|---|---|---|---|
| train | 34,306 | 13,984 | 8,132 | 3,857 | 8,333 |
| val | 7,326 | 2,991 | 1,744 | 805 | 1,786 |
| test | 7,349 | 2,995 | 1,733 | 817 | 1,804 |

About 65-66% of the Java samples and 59% of the Python samples are AI, which is why the training uses class weights and the results use balanced accuracy. DeepSeek is under-represented in Python because most of its answers wrap the function in imports or a class, and those are dropped (see below).

**Leakage control.** The raw file has no repository column, so functions are kept in blocks of 50 consecutive rows, and every block goes entirely into one split.

**Shortcut control.** The raw data has artifacts that would let a model "cheat". These rules apply to every source equally:

* Comments and whitespace never reach the model, because the AST skips comment nodes. In Python, docstrings are skipped too: they appear in 19-51% of AI samples against 2.5% of human ones.
* Samples that are not exactly one bare function are dropped. In Java that means a sample that declares its own class or has more than one method (the app accepts exactly one method too; allowing helper methods gave a higher score because AI answers add them far more often than humans do, so it was a shortcut); in Python it means a sample with imports, classes, extra functions or top-level statements (38-43% of ChatGPT and DeepSeek answers start with `import`, and human samples never do).
* Functions with an empty body are dropped: only comments, docstrings, `pass`, `...`, `raise NotImplementedError`, or `// Implementation goes here`. About 35% of Qwen's Java outputs were empty stubs.
* Samples with fewer than 5 AST states are dropped.

These rules live in `src/preprocessing/filters.py` and are shared with the app, so a function pasted by a user is judged by the same rules as the training data. Java rows are bare methods, so each one is wrapped in `class W { ... }` before parsing. Python rows are parsed as they are.

## 3. The process, step by step

```
dataset/raw/human_vs_ai_code/<language>_dataset.jsonl                 raw functions (human + 3 AIs)
        |  scripts/build_human_vs_ai.py --language <language>
        v
dataset/preprocessed/human_vs_ai_<language>_sequences.npz            AST state sequences + labels + authors
        |  main.py build-data   (data/build_matrices.py)
        v
dataset/processed/<language>/{train,val,test}.npz                    X (N,1,40,40), state_names, y, group, source
        |  main.py train        (training/trainer.py)
        v
model_training/checkpoints/best_<language>.pt                        best weights + saved threshold
dataset/results/<language>/history.json                              loss and metrics per epoch
        |  main.py evaluate     (training/metrics.py)
        v
dataset/results/<language>/test_metrics.json                         metrics + per-author report
        |  export_numpy.py
        v
models/ai_detector_<language>_weights.npz + ai_detector_<language>_metadata.json
```

**Training (`main.py train`).**

1. Fix the random seed and choose the device (`cuda`, then `mps`, then `cpu`).
2. Load `train.npz` and `val.npz` (optionally without some authors, see `EXCLUDE_TRAIN_SOURCES`).
3. Compute the class weight so human and AI count equally in the loss (`POS_WEIGHT = "auto"` gives n_human / n_AI).
4. Train the CNN with Adam and a weighted binary cross-entropy loss.
5. After each epoch, compute loss, balanced accuracy and AUC on train and validation. Whenever the validation loss improves, save a checkpoint.
6. Stop when the validation loss has not improved for `PATIENCE` epochs, and restore the best weights.
7. Pick the threshold on the validation set that maximizes balanced accuracy, and save it in the checkpoint.
8. Write the per-epoch history to `dataset/results/history.json`.

**Evaluation (`main.py evaluate`).** Predicts on `test.npz`, computes the metrics at the saved threshold, and prints a per-author report: what percent of each AI's code is detected, and what percent of human code is accepted as human.

**Export (`export_numpy.py`).** The app runs the network with numpy, so it does not need PyTorch. This script copies the weights, checks that numpy and PyTorch give the same output (stops if they differ by more than 1e-4), and computes two thresholds: `balanced` (the saved one) and `low_fpr` (at most 5% of human code flagged as AI on validation). It writes both thresholds and all metrics to `models/ai_detector_metadata.json`.

## 4. The network

Defined in `network/cnn_torch.py`. With `CONV_CHANNELS = (32, 64)` and `HIDDEN_DIM = 128`, the shapes for one function are:

```
input                    (1, 40, 40)
Conv 3x3, pad 1 + ReLU   (32, 40, 40)
MaxPool 2x2              (32, 20, 20)
Conv 3x3, pad 1 + ReLU   (64, 20, 20)
AdaptiveAvgPool 4x4      (64, 4, 4)
Flatten                  1024
Dropout + Linear + ReLU  128
Dropout + Linear         1      <- logit; sigmoid gives P(AI)
```

150,145 trainable parameters (320 + 18,496 + 131,200 + 129). The number does not depend on the matrix size, because the adaptive pooling always gives 4 x 4.

**Why these pieces?** Most are standard defaults, not tuned one by one.

| Piece | What it does | Why it is here |
|---|---|---|
| Convolution 3 x 3 | A small window slides over the matrix and answers "do I see my pattern here?". Each filter looks for a different pattern. | Standard size: it sees a cell and its neighbours, and two layers together cover a larger area. |
| ReLU | Keeps positive values and sets negative ones to zero. | Without it, stacking layers would be the same as one linear operation and could not learn complex patterns. |
| Max pool 2 x 2 | Shrinks the map by half and keeps the strongest signal of each 2 x 2 block. | Less computation, and less sensitivity to the exact place of a pattern. |
| Adaptive average pool to 4 x 4 | Reduces any map to a fixed 4 x 4 size. | The final layers do not depend on the matrix size (the same 150,145 weights work for 12 or 40 states). |
| Dropout (0.1) | Switches off 10% of the neurons at random while training. | Stops the model from depending on a few neurons, that is, from memorizing. |
| One output + sigmoid | Gives a number between 0 and 1. | It is a two-class decision: human or AI. |
| Weighted binary cross-entropy | The loss: `-log(p)` if the function is AI, `-log(1 - p)` if it is human. | It punishes a confident wrong answer far more than doubt: p = 0.9 on a human function costs 2.30, p = 0.5 costs 0.69, and a correct p = 0.9 on AI costs 0.11. This pushes the model to give honest probabilities. The weight (n_human / n_AI) lets both classes count the same although there is more AI code. |
| Adam, learning rate 0.001 | Adjusts the weights after every batch. | The most common optimizer; 0.001 is its usual starting value. |

**How to picture it.** The matrix is a grey-scale photo of the structure of the function. Layer 1 has 32 small magnifying glasses, each looking for a different local pattern, and it produces 32 maps that show where each pattern appeared. Layer 2 has 64 filters that combine those patterns into more complex ones. The final layers act like a jury: 128 neurons weigh all the clues and one output gives the probability of AI. The filters are learned, so we do not know exactly what each one looks for. Training starts with random weights; for each function the model guesses, the loss measures the error, and Adam changes the 150,145 weights a little to make that error smaller. One pass over all the training functions is an epoch.

## 5. Configuration (`config.py`)

Paths are computed from the repository root, so the commands work from any folder.

| Setting | Value | Meaning |
|---|---|---|
| `EPOCHS` | 100 | Maximum number of epochs |
| `BATCH_SIZE` | 64 | Samples per update |
| `LEARNING_RATE` | 1e-3 | Adam step size |
| `WEIGHT_DECAY` | 0.0 | L2 regularization (off: the smaller model was underfitting) |
| `PATIENCE` | 10 | Epochs without improvement before stopping (`None` disables early stopping) |
| `MIN_DELTA` | 1e-4 | Minimum validation-loss drop that counts as an improvement |
| `SEED` | 42 | Seed for reproducible runs |
| `DEVICE` | `auto` | `auto`, `cpu`, `cuda` or `mps` |
| `POS_WEIGHT` | `"auto"` | Weight of the AI class in the loss (`"auto"`, a number, or `None`) |
| `EXCLUDE_TRAIN_SOURCES` | `()` | Authors left out of training, for example `("qwen",)` to test on an AI the model never saw |
| `CONV_CHANNELS` | (32, 64) | Filters in the two convolution layers |
| `HIDDEN_DIM` | 128 | Units in the hidden linear layer |
| `DROPOUT` | 0.1 | Dropout probability |
| `POOL_SIZE` | 4 | Output size of the adaptive pooling |
| `LANGUAGE` | `"java"` | Language the paths point at; set with `--language` through `configure()` |
| `THRESHOLD` | `None` | Decision threshold at evaluation (`None` uses the one chosen on validation) |
| `LOW_FPR_TARGET` | 0.05 | Maximum share of human code flagged as AI in the `low_fpr` mode |

If you change the architecture settings, retrain and export again. A saved `best.pt` only works with the architecture it was trained with.

## 6. Function reference

### `main.py`: command line entry point

| Function | What it does |
|---|---|
| `build_data()` | Converts the AST sequences in `dataset/preprocessed` into the matrices in `dataset/processed/<language>`. |
| `resolve_pos_weight(y)` | Returns the AI-class weight for the loss (`"auto"` = number of human samples divided by number of AI samples). |
| `train()` | Runs the training described above and saves `best_<language>.pt` and `history.json`. |
| `evaluate(data_path, out_path)` | Evaluates the checkpoint on a `.npz`, prints the metrics and the per-author report, and saves a JSON. |
| `predict(index)` | Prints the probability and label for examples of `PREDICT_INPUT_PATH`, or for one example with `--index`. |
| `main()` | Parses the command (`build-data`, `train`, `evaluate`, `predict`) and the `--language` option, points `config` at that language, and calls the right function. |

### `config.py`: settings and per-language paths

Constants only (see section 5), plus one function:

| Function | What it does |
|---|---|
| `configure(language)` | Points every path (sequences, matrices, checkpoint, results) at one language, `java` or `python`. `main.py`, `baseline.py` and `export_numpy.py` call it with the value of `--language`. |

### Shared input rules: `src/preprocessing/filters.py` and the parser

These live in `src/` because the app uses them too, so a pasted function is judged like the training data.

| Function | What it does |
|---|---|
| `is_single_function(code, language)` | True when the code is exactly one bare function (a Java method that does not declare its own class and is the only method; a Python `def` with nothing else around it). |
| `has_empty_body(code, language)` | True for stubs: a body with only comments, docstrings, `pass`, `...` or `raise NotImplementedError`. |
| `parse_to_state_sequence(...)` (parser) | Turns code into AST states. It skips comments and, for Python, docstrings. |

### `data/build_matrices.py`: sequences to matrices

| Function | What it does |
|---|---|
| `_matrices(tokens, offsets, n_states)` | The sequences are stored as one long array plus offsets. This cuts it into programs and builds one transition matrix per program with `src.features.markov` and no smoothing. Returns `(N, K, K)`. |
| `build_split(npz, split)` | Builds `X` with shape `(N, 1, K, K)` plus `y`, `group` and `source` for one split. |
| `convert(sequences_path, out_dir)` | Writes `train.npz`, `val.npz` and `test.npz`. |

### `data/features.py`: input checks

| Name | What it does |
|---|---|
| `INPUT_SPEC` | Records how the inputs were built (rows normalized). Saved inside the checkpoint. |
| `validate_transition_matrices(P)` | Checks values are finite, in [0, 1], and each row sums to 1 (or 0 if empty). |
| `validate_features(X)` | Checks `X` is `(N, C, K, K)` with square matrices, and every channel is a valid transition matrix. |

### `data/data_loader.py`: loading

| Function | What it does |
|---|---|
| `_load_npz(path)` | Reads a `.npz` and requires `X` and `y` (`group` and `source` are optional). |
| `load_split(path)` | Loads and validates one split: checks the file, the shape of `X`, that `y` has only 0 and 1, and converts to `float32` and `int64`. |
| `exclude_sources(data, names)` | Removes the samples written by the given authors, to test on an AI the model has not seen. |
| `get_data_info(X)` | Returns the number of channels and of states, read from the shape of `X`. |
| `make_dataloader(data, batch_size, shuffle, seed)` | Wraps the data in a PyTorch `DataLoader`. With a seed, the shuffling is reproducible. |

### `data/dataset.py`

| Name | What it does |
|---|---|
| `CodeDataset` | A PyTorch `Dataset` holding `X` and `y` as `float32` tensors. `__len__` returns the number of samples and `__getitem__` returns one `(matrix, label)` pair. |

### `network/cnn_torch.py`: the model

| Name | What it does |
|---|---|
| `AdaptiveAvgPool2dMPS` | An adaptive average pooling that falls back to the CPU on Apple GPUs when the size is not divisible, a case MPS does not support. |
| `AiCodeCNN` | The network of section 4. `forward(x)` takes `(B, C, K, K)` and returns one logit per sample. `from_config(config)` rebuilds a model from the saved configuration. |

### `network/checkpoints.py`: saving and loading

| Function | What it does |
|---|---|
| `_plain(obj)` | Forces plain Python types (through JSON), so checkpoints never contain numpy objects. |
| `save_checkpoint(path, model, threshold, extra)` | Saves the weights, the model configuration, the threshold and extra data (best epoch, class weight, excluded authors). |
| `load_checkpoint(path, device)` | Rebuilds the model in evaluation mode and returns it with the checkpoint dictionary. |

### `network/predictor.py`: using a trained model

| Name | What it does |
|---|---|
| `Predictor(checkpoint_path, device, threshold)` | Loads a checkpoint. Uses the saved threshold unless you pass one (must be between 0 and 1). |
| `Predictor._prepare(X)` | Accepts one example `(C, K, K)` or a batch, validates it, and checks it matches the model. |
| `Predictor.predict_proba(X)` | Returns the probability of AI for each sample. |
| `Predictor.predict(X)` | Returns the probabilities and the 0/1 labels at the threshold. |
| `predict(X, checkpoint_path, ...)` | A one-line shortcut that loads the model and predicts. |

### `training/trainer.py`: the training loop

| Name | What it does |
|---|---|
| `TrainConfig` | The training hyperparameters in one object, including the AI-class weight. |
| `EarlyStopping` | `step(value)` records the validation loss and returns `True` if it improved. `should_stop` becomes `True` after `patience` epochs without improvement. |
| `train_one_epoch(...)` | One pass over the training data: forward, loss, backpropagation, weight update. Returns the average loss. |
| `run_inference(model, loader, device, criterion)` | Evaluates without updating weights. Returns the loss (if a criterion is given), the probabilities and the labels. |
| `fit(...)` | The full loop: trains epoch by epoch with the weighted loss, records the history, saves a checkpoint on every improvement, stops early, and restores the best weights. Returns the history and the best epoch. |

### `training/metrics.py`: measuring results

| Function | What it does |
|---|---|
| `compute_metrics(y_true, probs, threshold)` | Accuracy, balanced accuracy, precision, recall, F1, false positive rate, ROC-AUC, PR-AUC and the confusion matrix `[[TN, FP], [FN, TP]]`. |
| `select_threshold(y_true, probs)` | Finds the threshold with the best balanced accuracy (ties go to the one closest to 0.5). Use it on validation only. |
| `threshold_for_fpr(y_true, probs, max_fpr)` | The lowest threshold that flags at most `max_fpr` of human code as AI. Use it on validation only. |
| `per_source(sources, y_true, probs, threshold)` | For each author: the share of AI code detected, or the share of human code accepted as human. |
| `format_summary(m, title)` | Turns the metrics dictionary into readable text. |
| `format_per_source(report)` | Turns the per-author report into readable text. |
| `save_metrics(path, metrics)` | Writes the metrics as JSON, creating the folder if needed. |

### `utils.py`

| Function | What it does |
|---|---|
| `set_seed(seed)` | Fixes the random seed of Python, numpy and PyTorch, so runs are reproducible. |
| `get_device(name)` | Chooses the device. `auto` prefers CUDA, then MPS, then CPU. |

### `baseline.py`: reference model

| Function | What it does |
|---|---|
| `flat(split)` | Flattens each `(1, 40, 40)` sample into a vector of 1,600 numbers. |
| `main()` | Trains a class-balanced logistic regression on those vectors, picks its threshold on validation, evaluates on val and test with the per-author report, and saves `dataset/results/baseline_metrics.json`. |

### `export_numpy.py`: from training to the app

| Function | What it does |
|---|---|
| `export_weights(state, model_config, path)` | Saves the layer weights from the PyTorch model into a `.npz`. |
| `main()` | Exports the weights of the chosen `--language`, checks that numpy and PyTorch match, computes the `balanced` and `low_fpr` thresholds, and writes the metrics to `models/ai_detector_<language>_metadata.json`. |

### `tests/test_numpy_parity.py`

Builds random PyTorch networks with 1 and 3 input channels, exports them, and checks that the numpy version in `src/models/cnn_numpy.py` gives the same logits. It is skipped when PyTorch is not installed.

## 7. Results

Each model is evaluated on the held-out test split of its own language (the test blocks never appear in training). The threshold was chosen on validation: 0.46 for Java and 0.52 for Python.

| | Java CNN | Java baseline | Python CNN | Python baseline |
|---|---|---|---|---|
| Test functions | 8,421 | 8,421 | 7,349 | 7,349 |
| Accuracy | 0.762 | 0.724 | 0.794 | 0.795 |
| Balanced accuracy | 0.762 | 0.736 | 0.801 | 0.796 |
| ROC-AUC | 0.849 | 0.814 | 0.888 | 0.878 |
| AI code detected (recall) | 0.763 | 0.697 | 0.766 | 0.792 |
| Human code flagged as AI | 0.238 | 0.226 | 0.165 | 0.200 |

The baseline is a class-balanced logistic regression on the same matrix. The CNN beats it by about 2.6 points of balanced accuracy in Java and by only 0.5 in Python, where the baseline detects more AI code but flags more human code. The larger matrix helps the simple model too, so most of the signal is in the matrix itself. Always answering "AI" would score a plain accuracy of 0.657 in Java and 0.592 in Python, which is why the table also gives the balanced accuracy.

Share correctly classified per author in the test split (CNN):

| Author | Java | Python |
|---|---|---|
| human (accepted as human) | 0.762 | 0.835 |
| ChatGPT (detected) | 0.759 | 0.777 |
| DeepSeek (detected) | 0.863 | 0.807 |
| Qwen (detected) | 0.687 | 0.738 |

The `low_fpr` mode flags about 5% of human code as AI: threshold 0.75 for Java (4.6% on test, detects 46.5% of AI code) and 0.79 for Python (4.4% on test, detects 53.0%).

**Test with an AI the model never saw.** To check that a model learns general traits of AI code and does not memorize one model's style, I trained extra copies of each model leaving one AI out (`EXCLUDE_TRAIN_SOURCES = ("qwen",)`, `("chatgpt",)` or `("deepseek",)`) and tested them on the full test split. These copies are experiments; they are not the models in `models/`.

| AI left out of training | Java: detected, seen | Java: detected, unseen | Java: balanced acc. / AUC | Python: detected, seen | Python: detected, unseen | Python: balanced acc. / AUC |
|---|---|---|---|---|---|---|
| Qwen | 0.687 | 0.527 | 0.742 / 0.830 | 0.738 | 0.530 | 0.757 / 0.839 |
| ChatGPT | 0.759 | 0.714 | 0.731 / 0.814 | 0.777 | 0.756 | 0.783 / 0.872 |
| DeepSeek | 0.863 | 0.787 | 0.750 / 0.834 | 0.807 | 0.829 | 0.795 / 0.880 |

**How to read this.** Leaving an AI out lowers its detection by 2 to 16 points in Java and by up to 21 points in Python (Qwen). The exception is DeepSeek in Python (0.829 against 0.807), which has the fewest Python training samples, so removing it changes little. So part of what the models detect are habits specific to the AIs they saw, and they generalize only partly to an AI they have never seen. How much is lost depends on how different the new AI is: Qwen is the hardest to recognize without examples. These were single runs with one seed, so treat them as supporting evidence, not as proof.

## 8. Known limits

* The detectors are **moderately accurate**: 17-24% of human functions are flagged as AI at the default threshold, and about a quarter of AI functions are missed. Present the result as a signal, not as proof of AI authorship.
* The matrix discards names, comments and formatting on purpose (they are shortcuts in this dataset), so only structure is left.
* **The human code is older than the AI code.** The human functions come from GitHub snapshots in CodeSearchNet, while the AI code was generated recently. The model may therefore partly learn "modern versus old style" and not only "AI versus human". For example, Python f-strings appear in about 1% of the human samples against 10-21% of the AI ones. The result may not carry over to human code written recently.
* The CNN beats the logistic baseline, but only by 2.6 points (Java) and 0.5 points (Python) of balanced accuracy. The convolution is not a natural fit for these matrices.
* The 40 states are the most frequent syntax-node types, so rare ones fall in `OTHER` (for example Java `for_statement` and `while_statement`). The state list depends on the training data of each language.
* The training samples are single functions (a median of 30-53 AST tokens), not whole programs, and the AI code was generated from docstrings. Results may not carry over to whole files or to other LLMs.
* In Python, most DeepSeek answers wrapped the function in imports or a class and were dropped, so DeepSeek has far fewer Python samples (3,857 against 13,984 human in training).
* There is no repository column in the raw data, so the split uses blocks of consecutive rows; some leakage between neighbouring blocks is still possible.
* Only Java and Python are supported, and each has its own model; a function is always judged by the model of the language you choose. Code pasted under the wrong language is refused, because no function of that language is found.

## 9. Notes on the code

The `.py` files in this folder have no inline `#` comments (only docstrings, and the `# noqa` lint markers). The explanations that used to be comments are here, file by file.

**`config.py`**
* Settings are grouped in blocks: language and paths, training, network architecture, and evaluation or prediction.
* `ROOT` is the repository root, so every path works from any folder.
* `configure(language)` points all paths to one language. The line `configure("java")` only sets the default; `main.py`, `baseline.py` and `export_numpy.py` call `configure()` again with the value of `--language`, so it is not a restriction to Java.
* The matrix step reads the AST sequences from `dataset/preprocessed/` (made by `scripts/build_human_vs_ai.py`). Each split (`train.npz`, `val.npz`, `test.npz`) holds the keys `X`, `y`, `group` and `source`.
* `WEIGHT_DECAY` is L2 regularization. `PATIENCE` is the number of epochs without a validation-loss improvement before stopping (`None` turns early stopping off). `MIN_DELTA` is the smallest drop that counts as an improvement.
* `POS_WEIGHT` is the weight of the AI class in the loss: `"auto"` means n_human / n_AI, a number sets it by hand, and `None` uses no weight. `EXCLUDE_TRAIN_SOURCES` lists authors kept out of training, for example `("qwen",)` for the unseen-AI test.
* The number of input channels and of states `K` are read from the data, not from `config.py`.
* `THRESHOLD = None` means the evaluation uses the threshold chosen on validation (best balanced accuracy), which is stored in the checkpoint. `LOW_FPR_TARGET` is the share of human code that the "fewer false alarms" mode may flag as AI.

**`data/build_matrices.py`.** `smoothing_alpha=0.0` is written on purpose: the CNN was trained without smoothing, so the result must not depend on the default value in `src/`.

**`data/features.py`.** The AST category names will be saved in `INPUT_SPEC` once they are defined there.

**`network/cnn_torch.py`.** The pooling before the linear layers is adaptive, so tiny matrices are not reduced to 1 x 1.

**`network/predictor.py`.** The predictor reuses the state order and the normalization of the training. A single example `(C, K, K)` is accepted as well as a batch.

**`training/metrics.py`.** The positive class (label 1) is code written by an AI. That is why "recall" means "share of AI code detected" and "false positive rate" means "share of human code flagged as AI".

**`training/trainer.py`**
* `TrainConfig.pos_weight` is the AI-class weight in the loss, and `None` means no weights.
* The model returns logits of shape `(B,)` and the labels have shape `(B,)`, so the loss compares them directly.
* The train metrics are computed in evaluation mode (without dropout), so they can be compared fairly with the validation metrics.

**`main.py`.** The threshold is chosen on validation, with the best weights, and never on the test split. Choosing it on test would inflate the test result.

**`export_numpy.py`.** The export runs two checks before writing the files:
1. numpy equals PyTorch: the probabilities must differ by less than 1e-4. It compares probabilities and not logits, because the logits of a bigger network carry more float32 noise in absolute value, and the app only uses the probability.
2. The two thresholds are stored: `balanced` (saved in the checkpoint) and `low_fpr` (few false alarms).

**`tests/test_numpy_parity.py`.** The `# noqa: E402` markers are there because the imports come after a `sys.path` change and a PyTorch check.
