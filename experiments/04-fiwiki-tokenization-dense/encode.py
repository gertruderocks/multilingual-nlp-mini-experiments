"""Pin and load the tokenizers and the CPU multilingual E5 encoder."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import numpy as np
import torch
from huggingface_hub import hf_hub_download
from torch import nn
from torch.nn import functional as F
from transformers import AutoModel, AutoTokenizer, PreTrainedTokenizerFast

MODEL_REPOS = {
    "e5": "intfloat/multilingual-e5-small",
    "finbert": "TurkuNLP/bert-base-finnish-cased-v1",
}
MODEL_REVISIONS = {
    "e5": "614241f622f53c4eeff9890bdc4f31cfecc418b3",
    "finbert": "87b4eaac147499b3e54d2af200244b502501712c",
}
# The Hub tree supplies a Git blob ID for inline files and SHA-256 for LFS files.
ASSET_HASHES = {
    "e5": {
        "config.json": "git:60a2a84020f1d74cc53ea9e8c4e91cf4af6c2b68",
        "model.safetensors": "sha256:1a55775f53449dac10a2bcbc312469fac40b96d53198c407081a831f81c98477",
        "sentencepiece.bpe.model": "sha256:cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865",
        "special_tokens_map.json": "git:e0b1d18ecd0ae4ff1d47bd297d910c0cf83e504b",
        "tokenizer.json": "sha256:0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
        "tokenizer_config.json": "git:059214673d9d6d2ee319411e2ffec8c024b816d5",
    },
    "finbert": {
        "config.json": "git:d7f6de58f2bc428024ec5f0394e2ac236a3b11f6",
        "tokenizer.json": "git:8aaaa84f44a0d448367a3a2c4b1fd3b66c6a4527",
        "tokenizer_config.json": "git:5bc1b350fc0dccf4699304d62493585cf4448fe6",
        "vocab.txt": "git:b2966beed26922cdd57856a2c2bd941a63f6c164",
    },
}
MODEL_WEIGHTS = "model.safetensors"
CPU_THREADS = 4
BATCH_SIZE = 16
PASSAGE_BODY_TOKENS = 384
PASSAGE_OVERLAP = 64
MAX_SEQUENCE_TOKENS = 512
QUERY_PREFIX = "query: "
PASSAGE_PREFIX = "passage: "


def verify_asset(path: Path, expected: str) -> None:
    """Check a local file against the digest from its pinned Hub revision."""
    scheme, digest = expected.split(":", 1)
    if scheme == "git":
        content = path.read_bytes()
        header = f"blob {len(content)}\0".encode("ascii")
        actual = hashlib.sha1(header + content).hexdigest()
    else:
        with path.open("rb") as artifact:
            actual = hashlib.file_digest(artifact, scheme).hexdigest()
    if actual != digest:
        raise ValueError(f"Checksum mismatch for {path}: expected {digest}, got {actual}")


def fetch_assets(assets: Path, *, tokenizers_only: bool = False) -> None:
    """Download only pinned data files needed for tokenization and inference."""
    for key, files in ASSET_HASHES.items():
        folder = assets / key
        for filename, expected in files.items():
            if tokenizers_only and filename == MODEL_WEIGHTS:
                continue
            path = folder / filename
            if not path.is_file():
                print(f"Fetching {MODEL_REPOS[key]}: {filename}", flush=True)
                hf_hub_download(
                    repo_id=MODEL_REPOS[key],
                    filename=filename,
                    revision=MODEL_REVISIONS[key],
                    local_dir=folder,
                )
            verify_asset(path, expected)


def load_tokenizers(assets: Path) -> dict[str, PreTrainedTokenizerFast]:
    """Read the pinned local tokenizers, without downloading or loading weights."""
    tokenizers = {}
    for key, files in ASSET_HASHES.items():
        folder = assets / key
        for filename, expected in files.items():
            if filename != MODEL_WEIGHTS:
                verify_asset(folder / filename, expected)
        tokenizers[key] = AutoTokenizer.from_pretrained(
            folder, use_fast=True, local_files_only=True, trust_remote_code=False
        )
    return tokenizers


def load_encoder(assets: Path) -> nn.Module:
    """Load the verified E5 safetensors as a CPU float32 evaluation model."""
    folder = assets / "e5"
    for filename in ("config.json", MODEL_WEIGHTS):
        verify_asset(folder / filename, ASSET_HASHES["e5"][filename])
    torch.set_num_threads(CPU_THREADS)
    model = AutoModel.from_pretrained(
        folder,
        use_safetensors=True,
        local_files_only=True,
        trust_remote_code=False,
        add_pooling_layer=False,
    )
    return model.to(device="cpu", dtype=torch.float32).eval()


def token_pieces(tokenizer: PreTrainedTokenizerFast, word: str) -> list[str]:
    """Return model pieces without an E5 prefix or special tokens."""
    return tokenizer.tokenize(word, add_special_tokens=False)


def _vectors(
    model: nn.Module, tokenizer: PreTrainedTokenizerFast, sequences: list[list[int]]
) -> np.ndarray:
    if not sequences or any(len(ids) > MAX_SEQUENCE_TOKENS for ids in sequences):
        raise ValueError("Expected a nonempty batch of sequences of at most 512 tokens")
    batches = []
    with torch.inference_mode():
        for offset in range(0, len(sequences), BATCH_SIZE):
            inputs = tokenizer.pad(
                {"input_ids": sequences[offset:offset + BATCH_SIZE]},
                padding=True,
                return_attention_mask=True,
                return_tensors="pt",
            )
            hidden = model(**inputs).last_hidden_state
            mask = inputs["attention_mask"]
            unpadded = hidden.masked_fill(~mask[..., None].bool(), 0)
            means = unpadded.sum(dim=1) / mask.sum(dim=1, keepdim=True)
            batches.append(F.normalize(means, p=2, dim=1).numpy())
    return np.concatenate(batches, axis=0)


def query_vectors(
    model: nn.Module, tokenizer: PreTrainedTokenizerFast, words: list[str]
) -> np.ndarray:
    sequences = tokenizer([QUERY_PREFIX + word for word in words])["input_ids"]
    return _vectors(model, tokenizer, sequences)


def passage_vectors(
    model: nn.Module, tokenizer: PreTrainedTokenizerFast, corpus: list[tuple[int, str]]
) -> tuple[np.ndarray, list[int], list[int]]:
    """Encode overlapping body-token windows with one E5 prefix per passage."""
    prefix = tokenizer.encode(PASSAGE_PREFIX.rstrip(), add_special_tokens=False)
    sequences, page_ids, body_token_counts = [], [], []
    stride = PASSAGE_BODY_TOKENS - PASSAGE_OVERLAP
    for page_id, text in corpus:
        prefixed = tokenizer.encode(PASSAGE_PREFIX + text, add_special_tokens=False, verbose=False)
        if prefixed[:len(prefix)] != prefix:
            raise ValueError(f"Unexpected passage-prefix tokens for article {page_id}")
        tokens = prefixed[len(prefix):]
        if not tokens:
            raise ValueError(f"Article {page_id} has no body tokens")
        body_token_counts.append(len(tokens))
        for start in range(0, len(tokens), stride):
            end = start + PASSAGE_BODY_TOKENS
            sequence = tokenizer.build_inputs_with_special_tokens(prefix + tokens[start:end])
            sequences.append(sequence)
            page_ids.append(page_id)
            if end >= len(tokens):
                break
    return _vectors(model, tokenizer, sequences), page_ids, body_token_counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fetch the pinned experiment #4 model data.")
    parser.add_argument("--assets", type=Path, required=True, help="Directory for verified model files")
    parser.add_argument("--tokenizers-only", action="store_true", help="Skip the E5 model weights")
    args = parser.parse_args()
    fetch_assets(args.assets, tokenizers_only=args.tokenizers_only)
