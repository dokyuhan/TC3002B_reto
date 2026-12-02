# Citations and Attributions

## Datasets

We obtained all course datasets from the official `TC3002B.570` dataset catalog (`data/raw/onedrive/url.txt`):

1. ConPlag. We use `version_2` with templates stripped for primary training and cross validation. We use raw `version_1` for ablation testing.
   - Archive: https://zenodo.org/records/7332790
   - Paper: Towards a Dataset of Programming Contest Plagiarism in Java (https://arxiv.org/abs/2303.10763)
2. IR Plag. We use this dataset as a held out benchmark across Faidhi and Robinson obfuscation levels `L1` through `L6`.
   - Repository: https://github.com/oscarkarnalim/sourcecodeplagiarismdataset
3. PAN at FIRE 2014 (SOCO14). We evaluated and excluded this dataset because of extreme class imbalance and C syntax corruption.
   - Archive: https://pan.webis.de/fire14/pan14-web/#data
4. AI SOCO (FIRE 2020). We evaluated and excluded this dataset because it targets authorship identification across 1000 classes and misses train and test archives.
   - Repository: https://github.com/AliOsm/AI-SOCO
   - Paper: https://ceur-ws.org/Vol-2826/T2-1.pdf
5. H AIRosettaMP Replication Package. Reserved for potential whole file multilingual AI code detection extensions.
   - Archive: https://zenodo.org/records/13908858
6. HumanVsAICode (Java subset). Used to train and evaluate the single function Java AI code detector (`ai_plagiarism`). Each row contains 1 human implementation and up to 3 AI implementations (ChatGPT `gpt-3.5-turbo`, DeepSeek Coder Instruct `33B`, Qwen2.5 Coder Instruct `32B`). We sample ~20,000 functions into block disjoint splits and keep raw JSONL files out of the repository.
   - Dataset: https://huggingface.co/datasets/OSS-forge/HumanVsAICode (license `CC-BY-SA-4.0`)
   - Paper: Domenico Cotroneo, Cristina Improta, and Pietro Liguori, "Human-Written vs. AI-Generated Code: A Large-Scale Study of Defects, Vulnerabilities, and Complexity," *2025 IEEE 36th International Symposium on Software Reliability Engineering (ISSRE)*, pp. 252–263, Oct. 2025. DOI: https://doi.org/10.1109/ISSRE66568.2025.00035
   - Upstream HMCorp: Xiaodan Xu, Chao Ni, Xinrong Guo, Shaoxuan Liu, Xiaoya Wang, Kui Liu, and Xiaohu Yang, "Distinguishing LLM-Generated from Human-Written Code by Contrastive Learning," *ACM Transactions on Software Engineering and Methodology (TOSEM)*, Vol. 34, No. 4, Article 91, pp. 1–31, May 2025. DOI: https://doi.org/10.1145/3705300
   - Upstream CodeSearchNet: Hamel Husain, Ho-Hsiang Wu, Tiferet Gazit, Miltiadis Allamanis, and Marc Brockschmidt, "CodeSearchNet Challenge: Evaluating the State of Semantic Code Search," `arXiv:1909.09436`, 2019 (https://arxiv.org/abs/1909.09436)

## Core Open Source Libraries

The project uses these open source libraries:

- `tree-sitter`, `tree-sitter-java`, `tree-sitter-python`, `tree-sitter-cpp`: Parse source code into concrete syntax trees.
- `numpy`, `scipy`, `polars`: Compute numerical arrays, statistical divergences, and tabular manifests.
- `scikit-learn`, `lightgbm`, `joblib`: Run TF IDF vectorization, `StratifiedGroupKFold`, Platt probability calibration, gradient boosted decision trees, and model serialization.
- `torch`: Train and export the optional PyTorch pairwise and AI plagiarism CNNs in `model_training/` (excluded from runtime Docker images).
- `fastapi`, `uvicorn`, `httpx`, `streamlit`, `matplotlib`: Provide the REST API, HTTP client, interactive dashboard, and evaluation plots.
- `pytest`, `ruff`, `uv`: Run automated tests, linting, and locked environment management.

## AI Assistance Disclosure

We followed the academic integrity policy of `TC3002B.570`. We used AI assistants (Google Antigravity and Gemini) for architecture planning, code implementation, test authoring, and documentation drafting. We computed all experimental metrics, cross validation splits, and benchmark tables through local execution on the cited datasets.
