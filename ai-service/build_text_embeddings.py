"""
Build Dense Multilingual Text Embeddings (.npz) for EngLearn CatalogRetriever.
Combines BM25 lexical search with semantic similarity (intfloat/multilingual-e5-small)
so indirect Vietnamese descriptions without exact keyword matches still surface the right terms.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn.functional as F
from transformers import AutoModel, AutoTokenizer

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_LABELS_PATH = BASE_DIR / "labels.json"
DEFAULT_SYNTHETIC_PATH = BASE_DIR / "data" / "synthetic_contexts.json"
DEFAULT_OUT_PATH = BASE_DIR / "text_embeddings.npz"
DEFAULT_MODEL_NAME = os.environ.get("AI_TEXT_EMBED_MODEL", "intfloat/multilingual-e5-small")


def _load_synthetic_map(synthetic_path: Path) -> dict[str, list[str]]:
    if not synthetic_path.exists():
        return {}
    try:
        raw = json.loads(synthetic_path.read_text(encoding="utf-8"))
    except Exception:
        return {}

    out: dict[str, list[str]] = {}

    def _add(word: Any, contexts: Any) -> None:
        w = str(word or "").strip().lower()
        if not w or not isinstance(contexts, list):
            return
        bucket = out.setdefault(w, [])
        for c in contexts:
            txt = str(c or "").strip()
            if txt and txt not in bucket:
                bucket.append(txt)

    if isinstance(raw, dict):
        if isinstance(raw.get("single_items"), list):
            for entry in raw["single_items"]:
                if isinstance(entry, dict):
                    _add(entry.get("word"), entry.get("contexts"))
        elif isinstance(raw.get("topics"), list):
            for t in raw["topics"]:
                if isinstance(t, dict) and isinstance(t.get("single_items"), list):
                    for entry in t["single_items"]:
                        if isinstance(entry, dict):
                            _add(entry.get("word"), entry.get("contexts"))
        else:
            for k, v in raw.items():
                if isinstance(v, list):
                    _add(k, v)
    elif isinstance(raw, list):
        for item in raw:
            if not isinstance(item, dict):
                continue
            if isinstance(item.get("single_items"), list):
                for entry in item["single_items"]:
                    if isinstance(entry, dict):
                        _add(entry.get("word"), entry.get("contexts"))
            elif "word" in item and "contexts" in item:
                _add(item.get("word"), item.get("contexts"))

    return out


def _build_passage_text(item: dict[str, Any], synthetic_map: dict[str, list[str]]) -> str:
    word = str(item.get("word") or "").strip()
    meaning_vi = str(item.get("meaning_vi") or "").strip()
    topic_vi = str(item.get("topic_name_vi") or "").strip()
    topic_en = str(item.get("topic_name") or "").strip()
    subtopic_vi = str(item.get("subtopic_vi") or "").strip()
    synonyms = [str(s).strip() for s in (item.get("synonyms_vi") or []) if str(s).strip()]
    image_alt = str(item.get("image_alt") or "").strip()
    cultural_note = str(item.get("cultural_note") or "").strip()

    parts: list[str] = []
    if word:
        parts.append(word)
    if meaning_vi:
        parts.append(meaning_vi)
    if topic_vi or topic_en:
        parts.append(f"Chủ đề: {topic_vi} ({topic_en})".strip())
    if subtopic_vi:
        parts.append(subtopic_vi)
    if synonyms:
        parts.append("Đồng nghĩa: " + ", ".join(synonyms[:10]))
    if image_alt:
        parts.append(image_alt)
    if cultural_note:
        parts.append(cultural_note)

    syn_ctxs = synthetic_map.get(word.lower(), [])[:3]
    if syn_ctxs:
        parts.append("Ngữ cảnh: " + " | ".join(syn_ctxs))

    return "passage: " + ". ".join(p for p in parts if p)


def _mean_pool(last_hidden_state: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
    mask = attention_mask.unsqueeze(-1).expand(last_hidden_state.size()).float()
    summed = torch.sum(last_hidden_state * mask, dim=1)
    counts = torch.clamp(mask.sum(dim=1), min=1e-9)
    return summed / counts


def build_embeddings(
    labels_path: Path = DEFAULT_LABELS_PATH,
    synthetic_path: Path = DEFAULT_SYNTHETIC_PATH,
    out_path: Path = DEFAULT_OUT_PATH,
    model_name: str = DEFAULT_MODEL_NAME,
    batch_size: int = 32,
) -> dict[str, Any]:
    raw = json.loads(labels_path.read_text(encoding="utf-8"))
    items = list(raw.get("labels", []))
    if not items:
        raise ValueError(f"No labels found in {labels_path}")

    synthetic_map = _load_synthetic_map(synthetic_path)
    passages = [_build_passage_text(it, synthetic_map) for it in items]
    words = np.array([str(it.get("word") or "").strip() for it in items], dtype=object)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Loading text embedding model {model_name} on {device}...", flush=True)
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModel.from_pretrained(model_name).to(device)
    model.eval()

    vectors: list[np.ndarray] = []
    with torch.no_grad():
        for start in range(0, len(passages), batch_size):
            batch_texts = passages[start : start + batch_size]
            enc = tokenizer(
                batch_texts,
                padding=True,
                truncation=True,
                max_length=256,
                return_tensors="pt",
            ).to(device)
            outputs = model(**enc)
            pooled = _mean_pool(outputs.last_hidden_state, enc["attention_mask"])
            normed = F.normalize(pooled, p=2, dim=1)
            vectors.append(normed.cpu().numpy().astype(np.float32))

    embeddings = np.concatenate(vectors, axis=0).astype(np.float32)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out_path,
        embeddings=embeddings,
        words=words,
        model_name=np.array(model_name),
    )
    info = {
        "out_path": str(out_path),
        "model_name": model_name,
        "num_items": int(embeddings.shape[0]),
        "dim": int(embeddings.shape[1]),
        "synthetic_words_merged": len(synthetic_map),
    }
    print(json.dumps(info, ensure_ascii=False, indent=2), flush=True)
    return info


def main() -> None:
    parser = argparse.ArgumentParser(description="Build dense text embeddings for EngLearn CatalogRetriever")
    parser.add_argument("--labels", default=str(DEFAULT_LABELS_PATH))
    parser.add_argument("--synthetic", default=str(DEFAULT_SYNTHETIC_PATH))
    parser.add_argument("--out", default=str(DEFAULT_OUT_PATH))
    parser.add_argument("--model", default=DEFAULT_MODEL_NAME)
    parser.add_argument("--batch-size", type=int, default=32)
    args = parser.parse_args()

    build_embeddings(
        labels_path=Path(args.labels),
        synthetic_path=Path(args.synthetic),
        out_path=Path(args.out),
        model_name=args.model,
        batch_size=args.batch_size,
    )


if __name__ == "__main__":
    main()
