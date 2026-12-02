# Model guide: parameters, training workflow and metrics explained

This guide explains, in plain language, everything you need to document about the AI-code detector: every parameter and why it has its value, what happens inside the training, how the results are measured, and what the app shows. All numbers come from the saved result files (`dataset/results/`, `models/ai_detector_*_metadata.json`) and are for the final configuration.

Contents: 1. The pipeline at a glance · 2. Parameters · 3. How the training works inside · 4. How the model is measured · 5. What the app displays · 6. Results · 7. What helps accuracy (and what does not) · 8. Limits and how to word the conclusions · 9. Questions you are likely to be asked

---

## 1. The pipeline at a glance

There is one model per language (Java and Python). Both follow the same steps.

```
raw functions (human + 3 AIs)
   -> keep only comparable samples (same rules for every author)         scripts/build_human_vs_ai.py
   -> AST: a sequence of 40 structural states per function               src/preprocessing/parser.py
   -> Markov matrix 40 x 40: how often state i is followed by state j    src/features/markov.py
   -> CNN reads the matrix, outputs P(AI)                                model_training/network/cnn_torch.py
   -> compare P(AI) with a threshold -> "likely AI" / "likely human"     models/ai_detector_<language>_metadata.json
```

**The 40 states.** A state is a type of syntax node that tree-sitter finds in the code (`if_statement`, `method_invocation`, `return_statement`, `identifier`, ...). For each language the data-building script counts the node types in the training split and keeps the **39 most frequent ones**; everything else becomes the 40th state, `OTHER`. The list is saved with the model (`state_names` in `models/ai_detector_<language>_metadata.json`), so the app uses the same states as the training. A function becomes a list such as `method_declaration, formal_parameter, local_variable_declaration, if_statement, return_statement, ...`. The matrix cell (row `if_statement`, column `return_statement`) is the share of times an `if_statement` is followed by a `return_statement`. Each row sums to 1 (or is all zeros if that state never appears). Comments, formatting and (in Python) docstrings never reach the model, and the names of variables are not used: all identifiers count as the same state, `identifier`.

The two languages have different state lists because the grammars differ. Java: `identifier`, `type_identifier`, `method_invocation`, `variable_declarator`, `binary_expression`, `formal_parameter`, `local_variable_declaration`, `string_literal`, `method_declaration`, `return_statement`, `class_declaration`, `if_statement`, `decimal_integer_literal`, `field_access`, `generic_type`, `object_creation_expression`, ... `try_statement`, `switch_label`, `OTHER`. Python: `identifier`, `attribute`, `call`, `string`, `assignment`, `subscript`, `integer`, `if_statement`, `return_statement`, `function_definition`, `comparison_operator`, `binary_operator`, `keyword_argument`, `none`, `for_statement`, ... `import_statement`, `with_item`, `typed_parameter`, `OTHER`. The full lists are in the metadata files. Rare node types, such as Java `for_statement` and `while_statement`, fall in `OTHER`.

**Why 40 and not 12.** The first version grouped all node types into 12 hand-made categories (`IF`, `FOR`, `CALL`, ...). Using the real node types keeps more detail. Same data, same CNN and same training, measured on the first version of the data: balanced accuracy rose from 0.747 to 0.783 in Java and from 0.771 to 0.801 in Python, and human code flagged as AI fell from 24.5% to 18.0% and from 20.3% to 16.5%. (The Java data was rebuilt later with the one-method rule of section 2.1, which lowered the Java score, so the Java figures in the rest of this guide are lower.) The gain did not come with more overfitting (section 3). The number 40 is a choice: in a tree-model test the Java gain was clear up to about 24 states and then flattened. `scripts/build_human_vs_ai.py --n-states` changes it.

**What the model learns:** structural habits, for example how AI and human code differ in the order of loops, conditions and calls. It does not read names or comments.

**Labels:** 0 = human, 1 = AI. A second array records the author (human, chatgpt, deepseek, qwen). It is used only to report results per author; the model never sees it.

---

## 2. Parameters

### 2.1 Data-building parameters (`scripts/build_human_vs_ai.py`)

| Parameter | Value | What it is | Why |
|---|---|---|---|
| `--n-functions` | 20,000 | Approximate number of functions sampled per language | Enough data for a small CNN while keeping training in minutes. It uses about 9% of the Java file and 7% of the Python file. |
| `--block-size` | 50 | Consecutive rows kept together in one split | The raw file has no repository column, and neighbouring rows usually come from the same repository. Keeping a block in one split reduces leakage between train and test. |
| Split | 70% / 15% / 15% | Train / validation / test, by whole blocks | Train learns, validation picks the best epoch and the threshold, test is the final exam. |
| `--seed` | 42 | Seed of the block sampling | Makes the dataset reproducible. |
| `--min-states` | 5 | Minimum AST states for a sample to be kept | Drops fragments too small to describe. |

**Rules applied equally to every author** (they remove shortcuts that would let a model "cheat"; the numbers are in the dataset section of the model_training README):
- Only one bare function per sample: Java without its own class and with exactly one method (the app applies the same rule), Python without imports, classes or extra functions. Allowing several methods in Java gave a higher score (balanced accuracy 0.783), but AI answers often add helper methods and human samples rarely do, so it was a shortcut and it was removed.
- No empty stubs: bodies with only comments, docstrings, `pass`, `...` or `raise NotImplementedError`.
- Comments and docstrings are skipped by the parser.

Dataset sizes (programs, after the rules):

| | Train | Validation | Test | AI share |
|---|---|---|---|---|
| Java | 39,174 | 8,359 | 8,421 | 66% |
| Python | 34,306 | 7,326 | 7,349 | 59% |

### 2.2 Training parameters (`model_training/config.py`)

| Parameter | Value | What it is | Why this value / what happens if you change it |
|---|---|---|---|
| `EPOCHS` | 100 | Maximum passes over the training data | A ceiling only. Early stopping ends training sooner (Java stopped at epoch 48, Python at 50). |
| `BATCH_SIZE` | 64 | Samples used for each weight update | Smaller gives noisier but more frequent updates; larger is smoother and faster per epoch. |
| `LEARNING_RATE` | 0.001 | Step size of the optimizer | Too high and training bounces around; too low and it is slow. 0.001 is the usual starting point for Adam. |
| `WEIGHT_DECAY` | 0.0 | Penalty on large weights (L2 regularization) | Switched off: with a small network the training and validation scores were almost equal, so the model was not overfitting and needed more freedom, not less. |
| `PATIENCE` | 10 | Epochs without improvement before stopping | Stops training when validation stops improving, to avoid memorizing the training set. |
| `MIN_DELTA` | 0.0001 | Smallest validation-loss drop that counts as improvement | Ignores tiny, noisy gains. |
| `SEED` | 42 | Random seed (Python, numpy, PyTorch, data shuffling) | The same configuration gives the same result every time. |
| `DEVICE` | auto | Where to compute | CUDA graphics card if present, else Apple GPU (MPS), else CPU. |
| `POS_WEIGHT` | auto | How much an AI sample counts in the loss | AI is the majority class. "auto" = number of human samples / number of AI samples: 0.527 in Java (13,521 / 25,653) and 0.688 in Python. Each AI sample counts a bit less so that both classes weigh the same in total; without it the model would drift toward answering "AI". |
| `EXCLUDE_TRAIN_SOURCES` | () | Authors left out of training | Used only for the "unseen AI" experiment, for example `("qwen",)`. |
| `THRESHOLD` | None | Decision threshold at evaluation | None = use the one chosen on validation and saved in the checkpoint (0.46 Java, 0.52 Python). |
| `LOW_FPR_TARGET` | 0.05 | Share of human code allowed to be flagged in the "fewer false alarms" mode | See section 4.5. |

### 2.3 Architecture parameters

| Parameter | Value | Meaning |
|---|---|---|
| `CONV_CHANNELS` | (32, 64) | Filters (pattern detectors) in the first and second convolution layers. More filters = more patterns, more parameters. |
| `HIDDEN_DIM` | 128 | Neurons in the hidden layer that combines the patterns. |
| `DROPOUT` | 0.1 | Share of neurons randomly switched off during training (10%) to fight overfitting. It is off when predicting. Lowered from 0.4 together with the weight decay change. |
| `POOL_SIZE` | 4 | The convolution output is averaged down to a 4 x 4 grid. |

**Fixed inside the code** (not in the config): 3 x 3 convolution windows with 1 pixel of padding, 2 x 2 max pooling, ReLU activation, Adam optimizer, weighted binary cross-entropy loss, one output number (a "logit", turned into a probability by the sigmoid function).

**Shapes for one function:**

```
input (1, 40, 40) -> conv 32 filters -> (32, 40, 40) -> max pool -> (32, 20, 20)
                  -> conv 64 filters -> (64, 20, 20) -> average pool -> (64, 4, 4)
                  -> flatten 1024 -> hidden 128 -> output 1
```

**Parameter count:** 320 (conv 1) + 18,496 (conv 2) + 131,200 (hidden layer) + 129 (output) = **150,145 trainable weights**. The size of the weights does not depend on the matrix size, because the average pool always reduces the result to 4 x 4. Compared with 39,174 training samples (Java) and 34,306 (Python) this is small, which is why overfitting is mild.

### 2.4 Evaluation parameters

| Parameter | Value | Meaning |
|---|---|---|
| Threshold search grid | 0.05 to 0.95, step 0.01 | The candidates tried on the validation set. |
| Threshold rule, "balanced" | Highest balanced accuracy on validation (ties go to the value closest to 0.5) | Treats both kinds of mistake equally. |
| Threshold rule, "fewer false alarms" | Lowest threshold at which at most 5% of validation human code is flagged | Fewer accusations of human code, at the cost of missing more AI. |

### 2.5 App parameters

| Parameter | Value | Meaning |
|---|---|---|
| Language | java / python | Chooses which trained model is used. Code pasted under the wrong language gets a syntax warning. |
| Sensitivity | Balanced / Fewer false alarms | Chooses which of the two thresholds is applied (section 4.5). |
| Minimum AST states | 5 | Shorter inputs are refused ("paste a complete function"), because the training data never had them. |
| Input rules | one function; non-empty body | Fields, empty stubs and code with no function are refused; whole classes or imports get a note saying the result is less reliable. |

---

## 3. How the training works inside

For each language, `python -m model_training.main train --language <language>` does this:

1. **Fix the randomness** (`SEED = 42`) and choose the device.
2. **Load the data:** `train.npz` (the matrices and labels the model learns from) and `val.npz` (used to decide when to stop and which threshold to use). The test set is not touched.
3. **Compute the class weight** (`POS_WEIGHT`) so that human and AI count equally.
4. **Build the network** with random starting weights (150,145 of them).
5. **Repeat for each epoch** (one epoch = every training sample seen once, in random order, in batches of 64):
   - **Forward pass:** the network turns each matrix into a probability of AI.
   - **Loss:** it measures how wrong the predictions are, with the weighted formula below.
   - **Backpropagation:** it works out how each weight should change to reduce the loss.
   - **Update:** the Adam optimizer adjusts the weights by a small step (`LEARNING_RATE`).
   - **Check:** at the end of the epoch it computes the loss, balanced accuracy and AUC on the training set and on the validation set (with dropout off).
   - **Save if better:** if the validation loss improved by more than `MIN_DELTA`, it saves a checkpoint.
6. **Stop early:** if the validation loss has not improved for `PATIENCE` = 10 epochs, training stops. Java ran 48 epochs with the best at epoch 38; Python ran 50 with the best at epoch 40.
7. **Restore the best weights** (the checkpoint from the best epoch, not the last one).
8. **Choose the threshold** on the validation set with the best weights, and save it in the checkpoint.
9. **Write the history** of every epoch to `dataset/results/<language>/history.json`.

**The loss.** For one sample with true label `y` (1 = AI) and predicted probability `p`:

```
loss = -[ w * y * log(p) + (1 - y) * log(1 - p) ]       with w = POS_WEIGHT
```

It is small when the model is confident and right, and large when it is confident and wrong. The reported loss is the average over the samples.

**Why validation and test are separate.** Validation is used to make choices (best epoch, threshold), so it is slightly "used up". The test set is used once, at the end, and gives the honest estimate. The `main.py evaluate` command only reads the test set.

**Overfitting check.** Compare the training and validation scores at the best epoch:

| | Train balanced acc. | Validation balanced acc. | Gap |
|---|---|---|---|
| Java | 0.810 | 0.765 | 5 points |
| Python | 0.845 | 0.797 | 5 points |

A small gap means the model is not just memorizing the training data. Validation and test agree (Java 0.768 and 0.762, Python 0.797 and 0.801), so the validation choices did not inflate the test result. With the earlier, smaller settings the gap was almost zero, which showed it was underfitting; that is why the settings were enlarged.

**Export for the app.** `export_numpy.py` copies the weights from the PyTorch checkpoint into a plain numpy file, runs both versions on the test set to confirm they give the same probability (largest difference in probability 1.1e-5 in both languages, below the 1e-4 limit), computes the two thresholds and writes everything to `models/ai_detector_<language>_metadata.json`. The app uses only these files, not PyTorch.

---

## 4. How the model is measured

### 4.1 The confusion matrix (Java test set, 8,421 functions)

The model's decisions are counted against the truth. "Positive" means AI.

| | Predicted human | Predicted AI | Total |
|---|---|---|---|
| **Really human** | 2,202 (correct, TN) | 689 (false alarm, FP) | 2,891 |
| **Really AI** | 1,311 (missed, FN) | 4,219 (caught, TP) | 5,530 |

Python test set (7,349 functions): 2,501 humans accepted, 494 humans flagged, 1,018 AIs missed, 3,336 AIs caught.

### 4.2 The metrics (Java test values)

| Metric | Formula | Java | Plain meaning |
|---|---|---|---|
| **Accuracy** | (TN + TP) / all = (2,202 + 4,219) / 8,421 | 0.762 | Share of all functions classified correctly. Misleading when one class is much bigger. |
| **Balanced accuracy** | (recall + specificity) / 2 = (0.763 + 0.762) / 2 | 0.762 | The average of "AI caught" and "human accepted". Fair when the classes are unequal. The main headline number. |
| **Recall** (AI detected) | TP / (TP + FN) = 4,219 / 5,530 | 0.763 | Of the AI functions, the share the model catches. |
| **False positive rate** (human flagged as AI) | FP / (FP + TN) = 689 / 2,891 | 0.238 | Of the human functions, the share wrongly flagged as AI. This is the figure for "how often it accuses human code". |
| **Specificity** | TN / (TN + FP) = 2,202 / 2,891 | 0.762 | Of the human functions, the share correctly accepted (1 minus the false positive rate). |
| **Precision** | TP / (TP + FP) = 4,219 / 4,908 | 0.860 | When the model says "AI", how often it is right. It depends on how much AI is in the data. |
| **F1** | 2 x precision x recall / (precision + recall) | 0.808 | One number that balances precision and recall for the AI class. |
| **ROC-AUC** | Area under the curve of recall vs false positive rate over all thresholds | 0.849 | If you pick one random AI function and one random human function, the model gives the AI one the higher probability 85% of the time. It does not depend on the threshold: 0.5 is chance and 1.0 is perfect. |
| **PR-AUC** | Area under the precision-recall curve | 0.917 | Like ROC-AUC but focused on the AI class. A random model would score the AI share (0.66), so it looks higher than it is. Report it with that reference. |

### 4.3 Why plain accuracy can mislead

The Java test set is 65.7% AI. A "model" that always answered "AI" would score a plain accuracy of 65.7% while catching all AI and accusing every human. In Python the equivalent figure is 59.2%. That is why the headline is the balanced accuracy and the ROC-AUC, and plain accuracy is shown next to the "always AI" reference.

### 4.4 The probability and the threshold

The CNN outputs a probability between 0 and 1. The verdict comes from comparing it with a threshold: at or above it, "likely AI"; below it, "likely human". The probability is not a calibrated chance of being AI in the everyday sense. It is a score where higher means "more like the AI code the model has seen".

### 4.5 The two sensitivity modes

| | Balanced | Fewer false alarms |
|---|---|---|
| How the threshold is chosen | Best balanced accuracy on validation | Lowest threshold with at most 5% of validation humans flagged |
| Java threshold | 0.46 | 0.75 |
| Python threshold | 0.52 | 0.79 |
| Human code flagged as AI (Java / Python, test) | 23.8% / 16.5% | 4.6% / 4.4% |
| AI code detected (Java / Python, test) | 76.3% / 76.6% | 46.5% / 53.0% |
| Balanced accuracy (Java / Python, test) | 0.762 / 0.801 | 0.710 / 0.743 |

Raising the threshold is a trade: fewer accusations of human code, but more missed AI. The 5% target was set on validation and the test set confirms it (4.6% and 4.4%), so the mode behaves as intended on new data. Use the strict mode when a false accusation is costly.

### 4.6 Per-author report

For each author the evaluation prints one number: for the human code, the share accepted as human; for each AI, the share detected. Test values (Java / Python): human 0.762 / 0.835, ChatGPT 0.759 / 0.777, DeepSeek 0.863 / 0.807, Qwen 0.687 / 0.738. It shows which AI is hardest to catch.

### 4.7 The baseline

A logistic regression, the simplest classifier, is trained on the same matrices (flattened) with the same threshold rule. It tells you what the neural network adds. With the 40-state matrix the CNN is better, but the gap is small:

| | Java CNN | Java baseline | Python CNN | Python baseline |
|---|---|---|---|---|
| Balanced accuracy | 0.762 | 0.736 | 0.801 | 0.796 |
| ROC-AUC | 0.849 | 0.814 | 0.888 | 0.878 |

With 12 states (first version of the data) the gap was larger (Java 0.747 vs 0.698, Python 0.771 vs 0.738). The honest reading is that most of the signal is in the matrix itself, and the CNN adds about 2.6 points in Java and 0.5 in Python. Say this before someone asks it.

### 4.8 The test with an AI the model never saw

To check whether the model learns general signs of AI code, extra copies of each model were trained leaving one AI out (Qwen, ChatGPT or DeepSeek) and tested on all authors, including the one left out. These copies are experiments and are not the models in `models/`.

| AI left out of training | Java: detected, seen | Java: detected, unseen | Java: balanced acc. / AUC | Python: detected, seen | Python: detected, unseen | Python: balanced acc. / AUC |
|---|---|---|---|---|---|---|
| Qwen | 0.687 | 0.527 | 0.742 / 0.830 | 0.738 | 0.530 | 0.757 / 0.839 |
| ChatGPT | 0.759 | 0.714 | 0.731 / 0.814 | 0.777 | 0.756 | 0.783 / 0.872 |
| DeepSeek | 0.863 | 0.787 | 0.750 / 0.834 | 0.807 | 0.829 | 0.795 / 0.880 |

Leaving an AI out lowers its detection by 2 to 16 points in Java and by up to 21 points in Python (Qwen). The exception is DeepSeek in Python, which has the fewest Python samples, so removing it changes little. The models partly rely on habits of the AIs they trained on and generalize only in part to a new one, and how much is lost depends on how different the new AI is: Qwen is the hardest to recognize without examples. These are single runs with one seed.

### 4.9 How leakage and shortcuts are controlled

- **No leakage between train and test:** whole blocks of neighbouring functions go into one split only. Some leakage across block borders is still possible because the raw data has no repository column.
- **Threshold chosen on validation, never on test.**
- **Same rules for every author,** so the model cannot win by spotting that AI code often has imports, docstrings, stubs or a surrounding class.
- **Comments, formatting and docstrings are invisible to the model.**

---

## 5. What the app displays

| Element in the UI | What it means |
|---|---|
| **Verdict** | "Likely AI-written" if the probability reaches the threshold, otherwise "Likely human-written". |
| **AI Probability** | The model's score as a percentage, with a bar below it. |
| Caption "Flagged as AI when the probability reaches X%" | The threshold in use, which depends on the language and the sensitivity. |
| **Sensitivity** (sidebar) | Balanced or Fewer false alarms (section 4.5). |
| **AST Structural Tokens** | How many structural elements (loops, calls, assignments, ...) were found. Short functions give less reliable scores. |
| **Syntax Check** | "Clean" or "Partial tree" (syntax errors; only the parsable part was used). |
| **Notes** (yellow box) | Appear when the input is more than one function, or has syntax errors (including the wrong language selected). |
| **Heatmap** | The 40 x 40 transition matrix (rows and columns are the syntax-node types of that language) of the pasted function: the exact input the CNN sees. Dark cells are frequent transitions, such as a loop followed by a condition. |
| **Input rules** | Empty, stub, field-only or too-short code is refused with a message. |

The API (`POST /predict`) returns the same information: `language`, `ai_probability`, `predicted_label` (1 = AI), `threshold_used`, `operating_mode`, `ast_tokens`, `parse_warnings`, `input_note`, `state_names`, `state_share` and `transition_matrix`.

---

## 6. Results

Test set, threshold chosen on validation:

| | Java | Python |
|---|---|---|
| Test functions | 8,421 | 7,349 |
| Accuracy (reference "always AI") | 0.762 (0.657) | 0.794 (0.592) |
| **Balanced accuracy** | **0.762** | **0.801** |
| **ROC-AUC** | **0.849** | **0.888** |
| AI code detected | 0.763 | 0.766 |
| Human code flagged as AI | 0.238 | 0.165 |
| Logistic baseline: balanced accuracy / ROC-AUC | 0.736 / 0.814 | 0.796 / 0.878 |

---

## 7. What helps accuracy (and what does not)

| Change | Effect (measured) |
|---|---|
| Moving the threshold | **None on the model's quality.** It only trades false alarms against misses. The saved threshold already maximizes balanced accuracy on validation. |
| Larger network, no weight decay, less dropout (**applied**) | Java balanced accuracy 0.732 -> 0.747, ROC-AUC 0.823 -> 0.840; Python 0.766 -> 0.771 and 0.843 -> 0.850 (12-state matrix). |
| 40 states instead of 12 (**applied**) | On the first version of the data: Java balanced accuracy 0.747 -> 0.783, ROC-AUC 0.840 -> 0.874; Python 0.771 -> 0.801 and 0.850 -> 0.888. Human code flagged fell by 4 to 6 points. |
| More training data | Not tested; probably a small gain on its own, because the earlier network was limited by its input, not by data. Only about 9% (Java) and 7% (Python) of the dataset is used. |
| Richer structural features (3-state sequences) with a tree model | Balanced accuracy 0.793 in Java and 0.791 in Python in a quick test, clearly higher. **Not adopted**, because it changes the structure of the project. |
| A 1D convolution over the state sequence | Not tested. A CNN, but it replaces the Markov matrix as the input, so it was also left out. |

---

## 8. Limits and how to word the conclusions · 9. Questions you are likely to be asked

**What you can say:**
- The detectors use only the structure of the code, and beat a simple baseline in both languages (balanced accuracy 0.76 in Java and 0.80 in Python, ROC-AUC 0.85 and 0.89).
- They are a moderate signal: about a quarter of AI functions are missed, and 17-24% of human functions are flagged at the default setting. A stricter mode flags about 5% of human code and catches 47-53% of AI code.
- The evaluation is honest: the test set is separate, the threshold is chosen on validation, leakage and shortcuts are controlled, and a baseline and an unseen-AI test are reported.

**What not to say:**
- That it proves authorship, or that a flagged function was certainly written by an AI.
- That it works on any AI model. Detection of a held-out AI dropped by 2 to 21 points.
- That it works on whole files or on code written recently. The human code in the dataset comes from older GitHub snapshots, so part of the signal may be "old versus modern style" (for example, f-strings appear in about 1% of the human Python samples and 10-21% of the AI ones).

**Other limits:** only functions (not whole programs) were tested; the AI code was generated from docstrings; only Java and Python are supported; the matrix discards names, nesting and statement order, which caps what any model can learn from it.


---

## 9. Questions you are likely to be asked (model side)

**What exactly does the model do, step by step?**
1. You give it one function and a language.
2. Tree-sitter parses it into an AST. We walk the tree and write down the type of every node, skipping comments, docstrings and layout nodes (blocks, argument lists, ...).
3. Each node type becomes a state: one of the 39 most frequent types of that language, or `OTHER`. The function is now a sequence of numbers.
4. We count how often state *i* is followed by state *j* in that sequence and divide each row by its total. That is a 40 x 40 matrix whose numbers are probabilities: a fingerprint of the structure of the function.
5. The CNN reads the matrix like a small picture and outputs one number, the probability that an AI wrote it.
6. We compare that probability with a threshold. At or above it: "likely AI". Below it: "likely human".

**Why a Markov matrix?** A function has a different length every time, and a classifier needs an input of fixed size. The matrix is always 40 x 40 whatever the length, and it keeps what we care about: which structures tend to follow which (a loop followed by a condition, a call followed by a return). It forgets names, values and long-range order.

**Why a CNN on a matrix, if it is not a real image?** Honest answer: it is a hypothesis. A convolution looks for local patterns in neighbouring cells, and here neighbouring cells are only neighbours because of the order of the state list. What we can show is that it works (balanced accuracy 0.76 and 0.80) and that it is a small network (150,145 weights) trained on 34,000 to 39,000 samples. The logistic regression baseline gets close (0.74 and 0.80), so most of the signal is in the matrix and the CNN adds a little. We kept the CNN because the project asks for it and because it does beat the baseline in both languages.

**Why 40 states?** Because the 12 hand-made groups threw detail away. With the real node types the same CNN improved by 3 to 4 points of balanced accuracy and flagged fewer human functions. We did not take more because Java has only about 90 node types and the gain flattened around 24 in a tree-model test. The cost is that each language has its own state list.

**Why these layers and why cross-entropy?** Most pieces are standard defaults, not tuned one by one. The convolution (3 x 3 windows, 32 then 64 filters) looks for small local patterns; ReLU lets the network learn non-linear patterns (without it, stacking layers would be one linear operation); max pool shrinks the map and keeps the strongest signal; the average pool to 4 x 4 fixes the size for the last layers; dropout switches off 10% of neurons while training so it does not memorize; one output with a sigmoid gives a probability for a two-class decision. The loss is binary cross-entropy: `-log(p)` for AI code and `-log(1 - p)` for human code, so being confidently wrong is punished far more than doubting (p = 0.9 on a human function costs 2.30, p = 0.5 costs 0.69, a correct p = 0.9 on AI code costs 0.11), which pushes the model to give honest probabilities. Adam with a rate of 0.001 is the usual optimizer and starting value. To picture it: the matrix is a grey-scale photo of the structure of the function, the 32 filters of layer 1 are small magnifying glasses that each look for a pattern, the 64 filters of layer 2 combine those patterns, and the last layers act as a jury that weighs all the clues into one probability. The full table is in the model_training README, section 4.

**Why one model per language?** The grammars are different (`method_invocation` against `call`), so the state lists are different, and so are the habits. Each model is trained and tested on its own data.

**What is the training data?** HumanVsAICode: about 20,000 functions per language, each written by a human (GitHub, via CodeSearchNet) and by ChatGPT, DeepSeek-Coder and Qwen2.5-Coder. After the filters, Java has 39,174 training samples (65% AI) and Python 34,306 (59% AI).

**What is the label?** 0 = human, 1 = AI. Every AI version of a function is its own sample.

**How do you know the model is not just spotting shortcuts?** We removed the obvious ones for every author alike: comments, docstrings, imports, surrounding classes, empty stubs. We could not remove all of them: the human code is older than the AI code, so part of the signal may be "old versus modern style" (f-strings are in 1% of the human Python and in 10-21% of the AI Python).

**Why is the train/validation/test split by blocks?** The raw data has no repository column and neighbouring rows tend to come from the same repository. Keeping 50 consecutive functions together in one split limits the chance that the test set contains near-copies of training code.

**What is the loss and why a class weight?** Binary cross-entropy: it punishes confident wrong answers a lot. Java is 65% AI, so a model could score well by answering "AI" too often. The AI class is weighted by (humans / AIs) = 0.53 in Java and 0.69 in Python so both classes count the same.

**Why early stopping, and what is the best epoch?** Training keeps lowering the loss on the training data even when the model starts to memorize. We stop when the validation loss has not improved for 10 epochs and go back to the best weights (epoch 38 in Java, 40 in Python).

**Why is the threshold not 0.5?** Because the threshold is chosen on the validation set as the value with the best balanced accuracy (0.46 and 0.52, so here it is close to 0.5). The second mode raises it (0.75 and 0.79) so that only about 5% of human code is flagged.

**Why balanced accuracy and not accuracy?** Always answering "AI" scores 65.7% accuracy in Java and 59.2% in Python. Balanced accuracy is the average of "AI caught" and "human accepted", so that trick scores 0.5.

**What do the numbers mean in plain words?** Java: of 100 AI functions it catches about 75, and of 100 human functions it wrongly flags about 18. Python: it catches about 77 and flags about 17. In the strict mode it flags about 5 humans in 100 and catches about 53 to 56 AI functions in 100.

**How good is it really? Is it overfitting?** The gap between training and validation balanced accuracy is 5 points, and validation and test agree, so it is not memorizing. It is a moderate detector: it is a signal, not proof.

**Does it work with a different AI?** Only partly. Without Qwen in training, Qwen detection falls from 0.69 to 0.53 in Java and from 0.74 to 0.53 in Python; leaving out ChatGPT or DeepSeek costs less (0 to 8 points). The model learns general traits and habits of the specific AIs it saw.

**Why not a bigger or different model?** In a quick test, a gradient-boosted tree model on richer features (sequences of three states) scored higher (about 0.79). We left it out on purpose: it changes the structure of the project (Markov matrix plus CNN), which is what you decided to keep and can explain.

**Why does the app need no PyTorch?** The CNN is only a few multiplications. `src/models/cnn_numpy.py` repeats the same calculation with numpy using the saved weights, and the export script checks that both give the same probability (difference below 1e-4; measured 1.3e-5). This keeps the app image small.

**What does the app refuse to analyze?** Empty input, functions with no statements (stubs), code with no function in it (this also catches the wrong language selected), and anything with fewer than 5 AST states, because the training data never had them. Whole classes or imports around a function are analyzed but flagged with a note.

**What would you do with more time?** Use more of the dataset (only 7-9% is sampled), test on code from other AIs and on recent human code, try the richer features or a tree model, and evaluate on whole files.
