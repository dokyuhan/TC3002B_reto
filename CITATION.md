# Citations and Attributions

## Datasets

The models are trained and evaluated on a single dataset:

1. HumanVsAICode (Java and Python subsets). Used to train and evaluate the single function AI code detector, one model per language. Each row contains 1 human implementation and up to 3 AI implementations (ChatGPT `gpt-3.5-turbo`, DeepSeek Coder Instruct `33B`, Qwen2.5 Coder Instruct `32B`). We sample ~20,000 functions into block disjoint splits and keep raw JSONL files out of the repository.
   - Dataset: https://huggingface.co/datasets/OSS-forge/HumanVsAICode (license `CC-BY-SA-4.0`)
   - Paper: Domenico Cotroneo, Cristina Improta, and Pietro Liguori, "Human-Written vs. AI-Generated Code: A Large-Scale Study of Defects, Vulnerabilities, and Complexity," *2025 IEEE 36th International Symposium on Software Reliability Engineering (ISSRE)*, pp. 252–263, Oct. 2025. DOI: https://doi.org/10.1109/ISSRE66568.2025.00035
   - Upstream HMCorp: Xiaodan Xu, Chao Ni, Xinrong Guo, Shaoxuan Liu, Xiaoya Wang, Kui Liu, and Xiaohu Yang, "Distinguishing LLM-Generated from Human-Written Code by Contrastive Learning," *ACM Transactions on Software Engineering and Methodology (TOSEM)*, Vol. 34, No. 4, Article 91, pp. 1–31, May 2025. DOI: https://doi.org/10.1145/3705300
   - Upstream CodeSearchNet: Hamel Husain, Ho-Hsiang Wu, Tiferet Gazit, Miltiadis Allamanis, and Marc Brockschmidt, "CodeSearchNet Challenge: Evaluating the State of Semantic Code Search," `arXiv:1909.09436`, 2019 (https://arxiv.org/abs/1909.09436)

## Core Open Source Libraries

The project uses these open source libraries:

- `tree-sitter`, `tree-sitter-java`, `tree-sitter-python`: Parse source code into syntax trees.
- `numpy`: Builds the Markov transition matrices and runs the CNN forward pass in the app.
- `torch`, `scikit-learn`: Train and evaluate the CNN and the logistic regression baseline in `model_training/` (excluded from runtime Docker images).
- `fastapi`, `uvicorn`, `httpx`, `streamlit`, `matplotlib`: Provide the REST API, HTTP client and interactive dashboard with the transition matrix heatmap.
- `pytest`, `ruff`, `uv`: Run automated tests, linting, and locked environment management.

## AI Assistance Disclosure

We followed the academic integrity policy of `TC3002B.570`. We used AI assistants (Google Antigravity and Gemini) for architecture planning, code implementation, test authoring, and documentation drafting. We computed all experimental metrics, cross validation splits, and benchmark tables through local execution on the cited datasets.
