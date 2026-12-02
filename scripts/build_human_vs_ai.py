"""Build the single-function human-vs-AI dataset: raw HumanVsAICode JSONL -> AST state sequences.

Every raw row is one function (Java or Python) with one human version and up to three AI versions
(ChatGPT, DeepSeek-Coder, Qwen2.5-Coder). Each version becomes one labeled sample:
label 0 = human, label 1 = AI, and `sources` records who wrote it.

Run from the repository root:
    uv run python -m scripts.build_human_vs_ai [--language java|python] [--n-functions 20000] [--seed 42]

The states are the syntax-node types themselves: the `--n-states - 1` most frequent node types of the training
split of that language, plus `OTHER` for every other type. Their names are saved in the archive as `state_names`.

Output: dataset/preprocessed/human_vs_ai_<language>_sequences.npz with, for each split
(`train`, `val`, `test`): `{split}_tokens`, `{split}_offsets` (all programs packed in one array),
`{split}_y`, `{split}_group_ids` (block of consecutive functions, never shared between splits),
`{split}_sources` and `{split}_function_ids`.

Fairness rules, applied identically to human and AI code:
* Comments and whitespace never reach the model: the AST states skip comment nodes, and for Python
  docstrings are skipped too (AI code has many more of them).
* Samples that are not exactly one bare function are dropped: a Java sample that declares its own class,
  or a Python sample with imports, classes, extra functions or top-level statements. Human samples are
  always one bare function, so anything else would be a shortcut.
* Functions whose body has no statements (only comments, docstrings, `pass`, `...` or nothing) are dropped,
  because AI stubs such as `// Implementation goes here` would otherwise be an easy tell.
* Samples with fewer than `--min-states` AST states are dropped.
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import numpy as np

from src.preprocessing.filters import has_empty_body, is_single_function
from src.preprocessing.parser import OTHER_STATE, node_types_to_states, parse_to_node_types
from src.vocabulary import FUNCTION_NODE_TYPES, MODEL_NUM_STATES

LANGUAGES = ("java", "python")
# column name -> (label, source name). The raw file calls DeepSeek's column `dsc_code`.
SOURCES = {"human_code": (0, "human"), "chatgpt_code": (1, "chatgpt"), "dsc_code": (1, "deepseek"), "qwen_code": (1, "qwen")}
SPLIT_FRACTIONS = {"train": 0.70, "val": 0.15, "test": 0.15}


def count_rows(path: Path) -> int:
    """Count the JSONL rows (one function each) without parsing them."""
    with path.open("rb") as fh:
        return sum(1 for _ in fh)


def choose_blocks(n_rows: int, n_functions: int, block_size: int, seed: int) -> dict[int, str]:
    """Pick random blocks of consecutive rows and assign each whole block to one split.

    The raw file has no repository column, but consecutive rows tend to come from the same
    repository. Keeping a block inside one split limits leakage between train and test.
    """
    n_blocks = -(-n_rows // block_size)
    wanted = min(n_blocks, -(-n_functions // block_size))
    order = np.random.default_rng(seed).permutation(n_blocks)[:wanted]
    n_train = int(round(wanted * SPLIT_FRACTIONS["train"]))
    n_val = int(round(wanted * SPLIT_FRACTIONS["val"]))
    split_of = {}
    for i, block in enumerate(order.tolist()):
        split_of[block] = "train" if i < n_train else "val" if i < n_train + n_val else "test"
    return split_of


def program_node_types(code: str, language: str, min_states: int) -> tuple[list[str] | None, str]:
    """Parse one function into syntax-node types; return (types, "") or (None, reason it was dropped)."""
    if not code or not code.strip():
        return None, "empty"
    if not is_single_function(code, language):
        return None, "not_single_function"
    if has_empty_body(code, language):
        return None, "empty_body"
    # Java rows are bare methods, so wrap them in a class to give tree-sitter a valid compilation unit.
    source = "class W {\n" + code + "\n}" if language == "java" else code
    types = parse_to_node_types(source, language=language, strip_boilerplate=False).types
    if len(types) < min_states:
        return None, "too_few_states"
    return types, ""


def choose_state_names(train_types: list[list[str]], language: str, n_states: int) -> list[str]:
    """The `n_states - 1` most frequent node types of the training split, then OTHER."""
    counts = Counter(t for types in train_types for t in types)
    names = [t for t, _ in counts.most_common(n_states - 1)] + [OTHER_STATE]
    if FUNCTION_NODE_TYPES[language] not in names:
        raise ValueError(f"{FUNCTION_NODE_TYPES[language]} is not among the {n_states} states")
    return names


def build(raw_path: Path, output_path: Path, language: str, n_functions: int, block_size: int, min_states: int, n_states: int, seed: int) -> None:
    """Parse the sampled functions, choose the states on the training split and write the offset-packed archive."""
    n_rows = count_rows(raw_path)
    split_of = choose_blocks(n_rows, n_functions, block_size, seed)
    data = {s: {"types": [], "y": [], "group": [], "source": [], "function": []} for s in SPLIT_FRACTIONS}
    dropped: dict[str, int] = {}
    with raw_path.open(encoding="utf-8") as fh:
        for idx, line in enumerate(fh):
            block = idx // block_size
            split = split_of.get(block)
            if split is None:
                continue
            row = json.loads(line)
            for column, (label, source) in SOURCES.items():
                types, reason = program_node_types(row.get(column) or "", language, min_states)
                if types is None:
                    key = f"{source}:{reason}"
                    dropped[key] = dropped.get(key, 0) + 1
                    continue
                d = data[split]
                d["types"].append(types)
                d["y"].append(label)
                d["group"].append(f"block{block}")
                d["source"].append(source)
                d["function"].append(str(row.get("hm_index", idx)))

    state_names = choose_state_names(data["train"]["types"], language, n_states)
    payload: dict[str, np.ndarray] = {"num_states": np.asarray(n_states, dtype=np.int32), "state_names": np.asarray(state_names)}
    for split, d in data.items():
        seqs = [node_types_to_states(types, state_names).astype(np.int8) for types in d["types"]]
        lengths = np.asarray([len(s) for s in seqs], dtype=np.int64)
        offsets = np.zeros(len(lengths) + 1, dtype=np.int64)
        offsets[1:] = np.cumsum(lengths)
        payload[f"{split}_tokens"] = np.concatenate(seqs) if seqs else np.empty(0, dtype=np.int8)
        payload[f"{split}_offsets"] = offsets
        payload[f"{split}_y"] = np.asarray(d["y"], dtype=np.int64)
        payload[f"{split}_group_ids"] = np.asarray(d["group"])
        payload[f"{split}_sources"] = np.asarray(d["source"])
        payload[f"{split}_function_ids"] = np.asarray(d["function"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output_path, **payload)

    print(f"raw rows: {n_rows} | sampled functions: ~{min(n_rows, len(split_of) * block_size)} in {len(split_of)} blocks of {block_size}")
    for split, d in data.items():
        y = np.asarray(d["y"])
        by_source = {s: int(np.sum(np.asarray(d["source"]) == s)) for s in ("human", "chatgpt", "deepseek", "qwen")}
        print(f"{split:5s}: {len(y):6d} programs | AI share {y.mean():.2f} | {by_source}")
    print("dropped (same rules for every source):", dict(sorted(dropped.items())))
    print(f"{n_states} states: {state_names}")
    print(f"saved {output_path} ({output_path.stat().st_size / 1e6:.1f} MB)")


def main() -> None:
    """Command line entry point."""
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--language", choices=LANGUAGES, default="java")
    p.add_argument("--raw", type=Path, default=None, help="default: dataset/raw/human_vs_ai_code/<language>_dataset.jsonl")
    p.add_argument("--output", type=Path, default=None, help="default: dataset/preprocessed/human_vs_ai_<language>_sequences.npz")
    p.add_argument("--n-functions", type=int, default=20000, help="approximate number of functions to sample")
    p.add_argument("--block-size", type=int, default=50, help="consecutive rows kept together in one split")
    p.add_argument("--min-states", type=int, default=5, help="drop programs with fewer AST states")
    p.add_argument("--n-states", type=int, default=MODEL_NUM_STATES, help="size of the Markov matrix: most frequent node types plus OTHER")
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    raw = a.raw or Path(f"dataset/raw/human_vs_ai_code/{a.language}_dataset.jsonl")
    output = a.output or Path(f"dataset/preprocessed/human_vs_ai_{a.language}_sequences.npz")
    build(raw, output, a.language, a.n_functions, a.block_size, a.min_states, a.n_states, a.seed)


if __name__ == "__main__":
    main()
