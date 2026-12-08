"""
Vietnamese Context + Optional Image Multimodal Topic & Vocabulary Recommendation Engine.

Features:
  - BM25 (k1=1.4, b=0.75) + char_wb n-gram hybrid lexical retrieval over 17 topics / 388 items
  - Enriched offline Vietnamese synonyms & colloquial paraphrases (0 extra ML models)
  - Calibrated 3-zone Smart Routing (ood_fast_reject / fast_path / slow_path)
  - Vision fusion with SiglipEngine top_k & facets
  - Optional fine-tuned VLM (Qwen2.5-VL-3B-Instruct + QLoRA adapter from Colab)
  - Optional Ollama VLM backend
  - Strict JSON grounding (0% hallucinated vocabulary) + polite Vietnamese OOD rejection
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import time
import unicodedata
from pathlib import Path
from typing import Any, Optional

import numpy as np
from PIL import Image
from scipy import sparse
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_LABELS_PATH = BASE_DIR / "labels.json"
DEFAULT_LORA_DIR = BASE_DIR / "chat_lora_adapter"
DEFAULT_THRESHOLDS_PATH = BASE_DIR / "chat_thresholds.json"
DEFAULT_TEXT_EMBED_PATH = BASE_DIR / "text_embeddings.npz"

OOD_MESSAGE_VI = (
    "Ngữ cảnh bạn nhập nằm ngoài phạm vi chủ đề Mỹ thuật & Thủ công mỹ nghệ của EngLearn. "
    "Vui lòng mô tả tác phẩm, chất liệu vẽ, kỹ thuật hội họa, đồ thủ công hoặc làng nghề để AI gợi ý đúng các mục trong chủ đề."
)

MAX_CONTEXT_CHARS = 400
MAX_CONTEXT_WORDS = 90
TOO_LONG_MESSAGE_VI = (
    "Đoạn mô tả hơi dài hoặc chứa quá nhiều ý trong một lượt. "
    "Bạn vui lòng rút gọn (tối đa khoảng 400 ký tự) hoặc tách thành từng câu hỏi nhỏ để AI gợi ý chính xác nhất nhé!"
)

# Common Vietnamese art/craft descriptive phrases mapped to catalog keywords (diacritic-folded)
VI_CONCEPT_EXPANSIONS: list[tuple[str, str]] = [
    ("son dau", "oil painting canvas toan"),
    ("mau nuoc", "watercolor aquarelle"),
    ("mau bot", "gouache"),
    ("bich hoa", "fresco mural"),
    ("phac thao", "sketch sketchbook charcoal"),
    ("chi than", "charcoal"),
    ("phan mau", "pastel"),
    ("gia ve", "easel"),
    ("bang pha mau", "palette"),
    ("dao tron mau", "palette knife"),
    ("bay ve", "palette knife"),
    ("co ve", "paintbrush brush"),
    ("vai toan", "canvas"),
    ("dau thong", "turpentine"),
    ("dau bong", "varnish"),
    ("ve day", "impasto"),
    ("noi khoi", "impasto relief"),
    ("cham diem", "stippling pointillism"),
    ("dan net", "hatching cross-hatching"),
    ("sang toi", "chiaroscuro value contrast"),
    ("sac do", "hue value tone"),
    ("bo cuc", "composition"),
    ("phoi canh", "perspective vanishing point"),
    ("diem nhan", "focal point"),
    ("tien canh", "foreground"),
    ("hau canh", "background"),
    ("tinh vat", "still life"),
    ("chan dung", "portrait"),
    ("phong canh", "landscape cityscape seascape"),
    ("an tuong", "impressionism"),
    ("lap the", "cubism"),
    ("sieu thuc", "surrealism"),
    ("truu tuong", "abstract art"),
    ("khac axit", "etching intaglio"),
    ("in da", "lithography"),
    ("in luoi", "screen printing"),
    ("in lua", "screen printing"),
    ("khac go", "woodcut woodcarving printmaking"),
    ("tac tuong", "woodcarving sculpture"),
    ("tac go", "woodcarving"),
    ("go mit", "woodcarving"),
    ("giam tuyen", "curator exhibition gallery"),
    ("phong tranh", "gallery"),
    ("trien lam", "exhibition curator"),
    ("gom su", "ceramics pottery porcelain"),
    ("dat set", "pottery clay earthenware terracotta"),
    ("ban xoay", "potter's wheel"),
    ("chuot gom", "potter's wheel pottery"),
    ("vuot gom", "potter's wheel pottery"),
    ("lo nung", "kiln"),
    ("trang men", "glaze porcelain ceramics"),
    ("men ngoc", "celadon"),
    ("thuy tinh", "glassblowing stained glass glassware"),
    ("khung cui", "loom"),
    ("soi doc", "warp"),
    ("soi ngang", "weft"),
    ("det vai", "weaving loom"),
    ("det lua", "silk weaving"),
    ("theu tay", "embroidery"),
    ("cham khac go", "woodcarving chisel"),
    ("cai duc", "chisel"),
    ("lo ren", "forge blacksmithing"),
    ("ren sat", "blacksmithing forge"),
    ("dat vang", "gilding gold leaf"),
    ("son mai", "lacquerware lacquer painting urushi"),
    ("dong ho", "Dong Ho painting"),
    ("giay diep", "Dong Ho painting"),
    ("non la", "conical hat"),
    ("bat trang", "Bat Trang pottery"),
    ("kham trai", "mother-of-pearl inlay"),
    ("kham xa cu", "mother-of-pearl inlay"),
    ("dan lat", "basketry wicker rushwork"),
    ("may tre", "wicker basketry rattan"),
    ("dong sach", "bookbinding"),
    ("gap giay", "origami"),
    ("cat giay", "paper-cutting"),
    ("thu phap", "calligraphy"),
    ("dieu khac", "sculpture stonemasonry"),
    ("kim hoan", "jewelry design silversmithing"),
    ("nghe nhan", "artisan"),
    ("hoc viec", "apprentice"),
]

# Strong domain cues (diacritic-folded) used to verify domain relevance
ART_DOMAIN_CUES = {
    "tranh", "ve", "hoi hoa", "my thuat", "my nghe", "thu cong", "nghe thuat",
    "hoa si", "nghe nhan", "tac pham", "buc ve", "tuong", "dieu khac", "khac",
    "gom", "su", "men", "lo nung", "dat set", "thuy tinh", "pha le", "kim loai",
    "son dau", "mau nuoc", "acrylic", "chi than", "toan", "canvas", "co ve",
    "gia ve", "bang mau", "son mai", "dong ho", "non la", "lang nghe", "det",
    "theu", "lua", "tho cam", "khung cui", "cham tro", "may tre", "dan lat",
    "giay do", "giay diep", "dong sach", "thu phap", "origami", "tranh in", "trien lam",
    "bao tang", "phong tranh", "truong phai", "phoi canh", "bo cuc", "sac do",
    "tuong phan", "sang toi", "chan dung", "phong canh", "tinh vat", "bich hoa",
    "tac", "duc", "kham", "dat vang", "bat trang", "roi nuoc", "den long",
    "painting", "art", "craft", "ceramic", "pottery", "sculpture", "drawing",
    "sketch", "printmaking", "embroidery", "weaving", "calligraphy", "lacquer",
}

OFF_TOPIC_CUES = {
    "thoi tiet", "du bao thoi tiet", "nhiet do", "troi mua", "troi nang",
    "bong da", "ti so", "world cup", "chung khoan", "gia vang", "bitcoin",
    "lap trinh", "code python", "javascript", "sql", "database", "bug",
    "nau an", "mon an", "pho bo", "bun cha", "cong thuc nau", "nha hang",
    "toan hoc", "dao ham", "tich phan", "phuong trinh", "vat ly", "hoa hoc",
    "ke chuyen cuoi", "chuyen cuoi", "bai hat", "am nhac", "ca si",
    "du lich", "lich trinh", "ve may bay", "khach san", "ca phe", "tra sua",
}


def fold_vi(text: str) -> str:
    """Lowercase and strip Vietnamese diacritics (including đ -> d) for robust matching."""
    if not text:
        return ""
    s = text.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^\w\s-]", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


_NEG_TAIL_STOPS = {
    "la", "gi", "thi", "nhi", "nha", "nhe", "nhung", "ma", "va", "hoac", "dau", "ca", "goi", "ten", "cua", "trong",
}


def _extract_negated_terms(folded_query: str) -> list[str]:
    if not folded_query:
        return []
    terms: list[str] = []
    pat = re.compile(
        r"\b(?:khong\s+(?:phai\s+la|phai|tren|dung|bang|lam\s+tu|ve\s+tren)|ngoai\s+tru|tru)\s+([a-z0-9]+(?:\s+[a-z0-9]+)?)"
    )
    for m in pat.finditer(folded_query):
        toks = m.group(1).split()
        while toks and toks[-1] in _NEG_TAIL_STOPS:
            toks.pop()
        if toks:
            phrase = " ".join(toks)
            if len(phrase) >= 2 and phrase not in terms:
                terms.append(phrase)
    return terms


def _extract_json_block(text: str) -> Optional[dict[str, Any]]:
    if not text:
        return None
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, flags=re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        obj = json.loads(cleaned[start : end + 1])
        return obj if isinstance(obj, dict) else None
    except Exception:
        return None


class CatalogRetriever:
    """Fast bilingual Vietnamese + English BM25 + char n-gram + dense embedding catalog retriever."""

    def __init__(
        self,
        labels_path: Path = DEFAULT_LABELS_PATH,
        k1: float = 1.4,
        b: float = 0.75,
        text_embed_path: Path = DEFAULT_TEXT_EMBED_PATH,
    ):
        self.labels_path = Path(labels_path)
        self.k1 = k1
        self.b = b
        self.text_embed_path = Path(text_embed_path)
        self.topics: list[dict[str, Any]] = []
        self.topic_by_id: dict[int, dict[str, Any]] = {}
        self.items: list[dict[str, Any]] = []
        self.word_to_idx: dict[str, int] = {}

        self._bm25_vec: Optional[CountVectorizer] = None
        self._bm25_mat: Optional[sparse.csr_matrix] = None
        self._char_vec: Optional[TfidfVectorizer] = None
        self._char_mat = None
        self._dense_mat: Optional[np.ndarray] = None
        self._dense_model_name: Optional[str] = None
        self._dense_tokenizer: Any = None
        self._dense_model: Any = None
        self._meaning_folded: list[str] = []
        self._word_folded: list[str] = []
        self._synonyms_folded: list[list[str]] = []
        self._topic_folded: list[str] = []
        self._meaning_tokens: list[list[str]] = []
        self._topic_tokens: list[set[str]] = []
        self._doc_folded: list[str] = []

    def load(self) -> None:
        if not self.labels_path.exists():
            raise FileNotFoundError(f"labels.json not found at {self.labels_path}")

        raw = json.loads(self.labels_path.read_text(encoding="utf-8"))
        self.items = list(raw.get("labels", []))
        raw_topics = raw.get("topics", [])
        if raw_topics:
            self.topics = list(raw_topics)
        else:
            seen_t: dict[int, dict[str, Any]] = {}
            for item in self.items:
                tid = int(item.get("topic_id", 1))
                if tid not in seen_t:
                    seen_t[tid] = {
                        "id": tid,
                        "name": item.get("topic_name", f"Topic {tid}"),
                        "name_vi": item.get("topic_name_vi", item.get("topic_name", f"Chủ đề {tid}")),
                        "description": "",
                        "count": 0,
                    }
                seen_t[tid]["count"] += 1
            self.topics = [seen_t[k] for k in sorted(seen_t)]

        self.topic_by_id = {int(t["id"]): t for t in self.topics}
        self.word_to_idx = {str(it["word"]).strip().lower(): i for i, it in enumerate(self.items) if it.get("word")}

        self._meaning_folded = [fold_vi(it.get("meaning_vi", "")) for it in self.items]
        self._word_folded = [fold_vi(it.get("word", "")) for it in self.items]
        self._synonyms_folded = [
            [fold_vi(s) for s in (it.get("synonyms_vi") or []) if fold_vi(s)]
            for it in self.items
        ]
        self._topic_folded = [
            fold_vi(f"{it.get('topic_name_vi', '')} {it.get('topic_name', '')} {it.get('subtopic_vi', '')}")
            for it in self.items
        ]
        self._meaning_tokens = [[t for t in mf.split() if len(t) >= 2] for mf in self._meaning_folded]
        self._topic_tokens = [{t for t in tf.split() if len(t) >= 3} for tf in self._topic_folded]

        docs: list[str] = []
        for it in self.items:
            syn_text = " ".join(it.get("synonyms_vi") or [])
            raw_doc = " ".join(
                [
                    it.get("word", ""),
                    it.get("word", ""),
                    it.get("meaning_vi", ""),
                    it.get("meaning_vi", ""),
                    syn_text,
                    it.get("topic_name_vi", ""),
                    it.get("topic_name", ""),
                    it.get("subtopic_vi", ""),
                    it.get("image_alt", ""),
                    it.get("cultural_note", ""),
                ]
            )
            folded = fold_vi(raw_doc)
            extra = [exp for pat, exp in VI_CONCEPT_EXPANSIONS if pat in folded or any(tok in folded for tok in exp.split())]
            docs.append(f"{folded} {' '.join(extra)}".strip())

        self._doc_folded = docs
        if docs:
            self._bm25_vec = CountVectorizer(ngram_range=(1, 2), min_df=1)
            tf_mat = self._bm25_vec.fit_transform(docs).astype(np.float32).tocsr()
            n_docs = tf_mat.shape[0]
            df = np.asarray((tf_mat > 0).sum(axis=0)).ravel().astype(np.float32)
            idf = np.log((n_docs - df + 0.5) / (df + 0.5) + 1.0).astype(np.float32)

            dl = np.asarray(tf_mat.sum(axis=1)).ravel().astype(np.float32)
            avgdl = float(np.mean(dl)) if n_docs > 0 else 1.0
            avgdl = max(avgdl, 1e-6)
            norm_len = (1.0 - self.b + self.b * (dl / avgdl)).astype(np.float32)

            # Precompute BM25 term-weight matrix (N_docs x V) for O(nnz_query) scoring
            coo = tf_mat.tocoo()
            tf_vals = coo.data
            denom = tf_vals + self.k1 * norm_len[coo.row]
            weights = idf[coo.col] * (tf_vals * (self.k1 + 1.0)) / np.maximum(denom, 1e-6)
            self._bm25_mat = sparse.csr_matrix((weights, (coo.row, coo.col)), shape=tf_mat.shape, dtype=np.float32)

            self._char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=1)
            self._char_mat = self._char_vec.fit_transform(docs)

        self._dense_mat = None
        self._dense_model_name = None
        if os.environ.get("AI_TEXT_EMBED_ENABLED", "1") == "1" and self.text_embed_path.exists():
            try:
                npz = np.load(self.text_embed_path, allow_pickle=True)
                raw_embs = np.asarray(npz["embeddings"], dtype=np.float32)
                raw_words = [str(w).strip().lower() for w in npz["words"]]
                word_vec_map = {w: raw_embs[idx] for idx, w in enumerate(raw_words) if w and idx < len(raw_embs)}
                aligned = np.zeros((len(self.items), raw_embs.shape[1]), dtype=np.float32)
                matched = 0
                for idx, it in enumerate(self.items):
                    w = str(it.get("word") or "").strip().lower()
                    if w in word_vec_map:
                        aligned[idx] = word_vec_map[w]
                        matched += 1
                if matched > 0:
                    self._dense_mat = aligned
                    self._dense_model_name = (
                        str(npz["model_name"].item())
                        if "model_name" in npz
                        else os.environ.get("AI_TEXT_EMBED_MODEL", "intfloat/multilingual-e5-small")
                    )
            except Exception as exc:
                print(f"[CatalogRetriever] Failed to load dense embeddings: {exc}")
                self._dense_mat = None

    def _encode_dense_query(self, text: str) -> Optional[np.ndarray]:
        if self._dense_mat is None or not text or not text.strip():
            return None
        try:
            import torch
            import torch.nn.functional as F
            from transformers import AutoModel, AutoTokenizer

            if self._dense_model is None or self._dense_tokenizer is None:
                model_name = self._dense_model_name or os.environ.get("AI_TEXT_EMBED_MODEL", "intfloat/multilingual-e5-small")
                self._dense_tokenizer = AutoTokenizer.from_pretrained(model_name)
                self._dense_model = AutoModel.from_pretrained(model_name).to("cpu")
                self._dense_model.eval()

            enc = self._dense_tokenizer(
                ["query: " + text.strip()],
                padding=True,
                truncation=True,
                max_length=256,
                return_tensors="pt",
            )
            with torch.no_grad():
                outputs = self._dense_model(**enc)
                mask = enc["attention_mask"].unsqueeze(-1).expand(outputs.last_hidden_state.size()).float()
                pooled = torch.sum(outputs.last_hidden_state * mask, dim=1) / torch.clamp(mask.sum(dim=1), min=1e-9)
                normed = F.normalize(pooled, p=2, dim=1)
            return normed[0].cpu().numpy().astype(np.float32)
        except Exception as exc:
            print(f"[CatalogRetriever] Dense query encoding fallback: {exc}")
            return None

    def _expand_query(self, context: str) -> str:
        folded = fold_vi(context)
        expansions = [exp for pat, exp in VI_CONCEPT_EXPANSIONS if pat in folded]
        return f"{folded} {' '.join(expansions)}".strip()

    def _has_domain_signal(self, folded_query: str) -> bool:
        padded = f" {folded_query} "
        for cue in ART_DOMAIN_CUES:
            if f" {cue} " in padded:
                return True
        for pat, _ in VI_CONCEPT_EXPANSIONS:
            if pat in folded_query:
                return True
        for wf, mf, syns in zip(self._word_folded, self._meaning_folded, self._synonyms_folded):
            if len(wf) >= 4 and f" {wf} " in padded:
                return True
            if len(mf) >= 4 and f" {mf} " in padded:
                return True
            for s in syns:
                if len(s) >= 5 and f" {s} " in padded:
                    return True
        return False

    def _has_strong_off_topic_signal(self, folded_query: str) -> bool:
        padded = f" {folded_query} "
        return any(f" {cue} " in padded for cue in OFF_TOPIC_CUES)

    def retrieve(
        self,
        context: str,
        vision_result: Optional[dict[str, Any]] = None,
        top_n: int = 18,
        topic_id: Optional[int] = None,
        ood_low_thresh: float = 0.25,
    ) -> dict[str, Any]:
        if not self.items:
            return {
                "is_ood": True,
                "ood_reason": "empty_catalog",
                "max_score": 0.0,
                "top1_score": 0.0,
                "score_margin": 0.0,
                "max_lex": 0.0,
                "has_domain_cue": False,
                "candidates": [],
                "vision_hints": [],
            }

        q_folded = fold_vi(context)
        q_expanded = self._expand_query(context)

        n_items = len(self.items)
        scores = np.zeros((n_items,), dtype=np.float32)
        lexical_hits = np.zeros((n_items,), dtype=np.float32)

        if q_expanded and self._bm25_vec is not None and self._bm25_mat is not None and self._char_vec is not None:
            q_cnt = self._bm25_vec.transform([q_expanded])
            q_bin = (q_cnt > 0).astype(np.float32)
            bm25_raw = (self._bm25_mat @ q_bin.T).toarray().ravel()
            bm25_sat = bm25_raw / (bm25_raw + 12.0)

            qc = self._char_vec.transform([q_expanded])
            char_sim = (self._char_mat @ qc.T).toarray().ravel()
            scores += 0.68 * bm25_sat + 0.32 * char_sim

            padded_q = f" {q_folded} "
            q_toks = set(q_folded.split())
            for i in range(n_items):
                wf = self._word_folded[i]
                mf = self._meaning_folded[i]
                if wf and len(wf) >= 3 and f" {wf} " in padded_q:
                    scores[i] += 0.55
                    lexical_hits[i] += 1.0
                if mf and len(mf) >= 3:
                    if f" {mf} " in padded_q:
                        scores[i] += 0.65
                        lexical_hits[i] += 1.0
                    else:
                        m_toks = self._meaning_tokens[i]
                        if len(m_toks) >= 2:
                            hits = sum(1 for t in m_toks if t in q_toks)
                            if hits == len(m_toks):
                                scores[i] += 0.40
                                lexical_hits[i] += 0.8
                            elif hits >= 2:
                                scores[i] += 0.16 * (hits / len(m_toks))

                # Synonym phrase match boost (offline enriched Vietnamese colloquials)
                best_syn_boost = 0.0
                for s in self._synonyms_folded[i]:
                    if len(s) >= 4 and f" {s} " in padded_q:
                        best_syn_boost = max(best_syn_boost, 0.52)
                        break
                if best_syn_boost > 0.0:
                    scores[i] += best_syn_boost
                    lexical_hits[i] = max(lexical_hits[i], 0.9)

                t_toks = self._topic_tokens[i]
                if t_toks:
                    overlap = len(t_toks & q_toks)
                    if overlap >= 2:
                        scores[i] += 0.08 * min(3, overlap)

        max_dense_sim = 0.0
        if self._dense_mat is not None and context and context.strip():
            q_vec = self._encode_dense_query(context)
            if q_vec is not None and q_vec.shape[0] == self._dense_mat.shape[1]:
                dense_sim = self._dense_mat @ q_vec
                dense_boost = np.clip((dense_sim - 0.78) / 0.14, 0.0, 1.0)
                scores += 0.45 * dense_boost
                max_dense_sim = float(np.max(dense_sim))

        vision_hints: list[dict[str, Any]] = []
        vision_ood = False
        has_valid_vision = False
        if vision_result and isinstance(vision_result, dict):
            vision_ood = bool(vision_result.get("is_ood", False))
            top_v = vision_result.get("top_k") or []
            if top_v and not vision_ood:
                has_valid_vision = True
                for rank, vh in enumerate(top_v[:5]):
                    w = str(vh.get("word", "")).strip().lower()
                    prob = float(vh.get("prob", 0.0))
                    vision_hints.append({"word": vh.get("word"), "prob": round(prob, 4), "topic_id": vh.get("topic_id")})
                    if w in self.word_to_idx:
                        idx = self.word_to_idx[w]
                        scores[idx] += (0.75 if rank == 0 else 0.45) * max(0.25, prob) + 0.15
                for fh in (vision_result.get("facets") or [])[:3]:
                    w = str(fh.get("word", "")).strip().lower()
                    if w in self.word_to_idx:
                        scores[self.word_to_idx[w]] += 0.25 * max(0.3, float(fh.get("prob", 0.3)))

        if topic_id is not None:
            for i, it in enumerate(self.items):
                if int(it.get("topic_id", -1)) != int(topic_id):
                    scores[i] *= 0.15

        if q_folded:
            neg_terms = _extract_negated_terms(q_folded)
            if neg_terms:
                for i in range(n_items):
                    mf_pad = f" {self._meaning_folded[i]} "
                    wf_pad = f" {self._word_folded[i]} "
                    if any(f" {neg} " in mf_pad or f" {neg} " in wf_pad for neg in neg_terms):
                        scores[i] *= 0.12

        sorted_scores = np.sort(scores)[::-1]
        top1_score = float(sorted_scores[0]) if len(sorted_scores) else 0.0
        top2_score = float(sorted_scores[1]) if len(sorted_scores) > 1 else 0.0
        score_margin = top1_score - top2_score
        max_lex = float(np.max(lexical_hits)) if len(lexical_hits) else 0.0
        has_domain_cue = self._has_domain_signal(q_folded) if q_folded else False
        strong_off_topic = self._has_strong_off_topic_signal(q_folded) if q_folded else False

        is_ood = False
        ood_reason = ""
        if q_folded:
            if strong_off_topic and not has_domain_cue and not has_valid_vision:
                is_ood = True
                ood_reason = "off_topic_keywords"
            elif (
                not has_domain_cue
                and max_lex == 0.0
                and not has_valid_vision
                and top1_score < ood_low_thresh
                and not (max_dense_sim >= 0.84 and not strong_off_topic)
            ):
                is_ood = True
                ood_reason = "low_domain_similarity"
            elif vision_ood and not has_domain_cue and top1_score < max(ood_low_thresh, 0.26):
                is_ood = True
                ood_reason = "vision_and_text_ood"
        else:
            if vision_ood or not has_valid_vision:
                is_ood = True
                ood_reason = "vision_ood"

        if is_ood:
            return {
                "is_ood": True,
                "ood_reason": ood_reason,
                "max_score": round(top1_score, 4),
                "top1_score": round(top1_score, 4),
                "score_margin": round(score_margin, 4),
                "max_lex": round(max_lex, 4),
                "has_domain_cue": has_domain_cue,
                "candidates": [],
                "vision_hints": vision_hints,
            }

        order = np.argsort(-scores)[:top_n]
        candidates: list[dict[str, Any]] = []
        for idx in order:
            sc = float(scores[idx])
            if sc <= 0.01 and len(candidates) >= 3:
                break
            it = self.items[int(idx)]
            norm_conf = min(0.96, max(0.12, round(sc / (sc + 0.65), 4)))
            candidates.append(
                {
                    "word": it["word"],
                    "topic_id": int(it["topic_id"]),
                    "topic_name": it.get("topic_name", ""),
                    "topic_name_vi": it.get("topic_name_vi", ""),
                    "meaning_vi": it.get("meaning_vi", ""),
                    "image_url": it.get("image_url", ""),
                    "image_alt": it.get("image_alt", ""),
                    "cultural_note": it.get("cultural_note", ""),
                    "score": round(sc, 4),
                    "confidence": norm_conf,
                }
            )

        return {
            "is_ood": False,
            "ood_reason": "",
            "max_score": round(top1_score, 4),
            "top1_score": round(top1_score, 4),
            "score_margin": round(score_margin, 4),
            "max_lex": round(max_lex, 4),
            "has_domain_cue": has_domain_cue,
            "candidates": candidates,
            "vision_hints": vision_hints,
        }


class CrossEncoderReranker:
    """Lightweight CPU multilingual cross-encoder reranker for top-N shortlist refinement."""

    def __init__(self, model_name: Optional[str] = None):
        self.enabled = os.environ.get("AI_CHAT_RERANK_ENABLED", "1") == "1"
        self.model_name = model_name or os.environ.get(
            "AI_CHAT_RERANK_MODEL", "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
        )
        self._tokenizer: Any = None
        self._model: Any = None
        self._failed = False

    def rerank(self, query: str, candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not self.enabled or self._failed or not query or not query.strip() or len(candidates) <= 1:
            return candidates
        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer

            if self._model is None or self._tokenizer is None:
                self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                self._model = AutoModelForSequenceClassification.from_pretrained(self.model_name).to("cpu")
                self._model.eval()

            pairs = [
                (query.strip(), f"{c['word']} - {c.get('meaning_vi', '')} ({c.get('topic_name_vi', '')})")
                for c in candidates
            ]
            enc = self._tokenizer(
                pairs,
                padding=True,
                truncation=True,
                max_length=160,
                return_tensors="pt",
            )
            with torch.no_grad():
                logits = self._model(**enc).logits.view(-1)
                raw_logits = logits.cpu().numpy()

            lo = float(np.min(raw_logits))
            hi = float(np.max(raw_logits))
            span = max(hi - lo, 1e-6)
            reranked: list[tuple[float, dict[str, Any]]] = []
            for c, val in zip(candidates, raw_logits.tolist()):
                item = dict(c)
                rel = round(float((val - lo) / span), 4)
                item["rerank_prob"] = rel
                base_norm = min(1.0, float(item.get("score", 0.0)) / 1.5)
                combo = 0.70 * rel + 0.30 * base_norm
                reranked.append((combo, item))
            reranked.sort(key=lambda x: x[0], reverse=True)
            return [x[1] for x in reranked]
        except Exception as exc:
            print(f"[CrossEncoderReranker] Fallback to retriever order: {exc}")
            self._failed = True
            return candidates


class ContextChatEngine:
    """
    Multimodal Vietnamese Context -> Topic & Vocabulary Recommendation Engine
    with Calibrated 3-Zone Smart Routing (ood_fast_reject / fast_path / slow_path).
    """

    def __init__(
        self,
        labels_path: Path = DEFAULT_LABELS_PATH,
        thresholds_path: Path = DEFAULT_THRESHOLDS_PATH,
    ):
        self.labels_path = Path(labels_path)
        self.thresholds_path = Path(thresholds_path)
        self.retriever = CatalogRetriever(self.labels_path)
        self.reranker = CrossEncoderReranker()
        self.requested_backend = os.environ.get("AI_CHAT_BACKEND", "auto").strip().lower()
        self.base_model_name = os.environ.get("AI_CHAT_BASE_MODEL", "Qwen/Qwen2.5-VL-3B-Instruct")
        self.lora_dir = Path(os.environ.get("AI_CHAT_LORA_DIR", str(DEFAULT_LORA_DIR)))
        self.ollama_url = os.environ.get("OLLAMA_URL", os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"))
        self.ollama_model = os.environ.get("AI_VISION_MODEL", "qwen2.5vl:3b")

        self.thresholds = {
            "T_OOD_LOW": 0.25,
            "T_HIGH": 0.65,
            "T_MARGIN": 0.14,
            "MAX_FAST_WORDS": 22,
        }
        self.active_backend = "grounded_retrieval"
        self.active_model = "catalog-bm25-v2"
        self.vlm_model = None
        self.vlm_processor = None
        self.ready = False

        self.fast_path_hits = 0
        self.slow_path_hits = 0
        self.ood_rejects = 0

    def _load_thresholds(self) -> None:
        if self.thresholds_path.exists():
            try:
                loaded = json.loads(self.thresholds_path.read_text(encoding="utf-8"))
                for key in ("T_OOD_LOW", "T_HIGH", "T_MARGIN", "MAX_FAST_WORDS"):
                    if key in loaded:
                        self.thresholds[key] = loaded[key]
            except Exception:
                pass

    def load(self) -> None:
        self._load_thresholds()
        self.retriever.load()
        self.active_backend = "grounded_retrieval"
        self.active_model = "catalog-bm25-v2"
        self.vlm_model = None
        self.vlm_processor = None

        want_hf = self.requested_backend == "hf_vlm" or (
            self.requested_backend == "auto" and self.lora_dir.exists() and (self.lora_dir / "adapter_config.json").exists()
        )
        if want_hf:
            if self._try_load_hf_vlm():
                self.ready = True
                return

        if self.requested_backend == "ollama":
            self.active_backend = "ollama"
            self.active_model = self.ollama_model

        self.ready = True

    def reload(self) -> None:
        self.load()

    def _try_load_hf_vlm(self) -> bool:
        try:
            import torch
            from peft import PeftModel
            from transformers import AutoProcessor, BitsAndBytesConfig

            try:
                from transformers import Qwen2_5_VLForConditionalGeneration

                model_cls = Qwen2_5_VLForConditionalGeneration
            except ImportError:
                from transformers import AutoModelForImageTextToText

                model_cls = AutoModelForImageTextToText

            load_4bit = os.environ.get("AI_CHAT_LOAD_IN_4BIT", "true").lower() == "true" and torch.cuda.is_available()
            kwargs: dict[str, Any] = {"device_map": "auto"}
            if load_4bit:
                kwargs["quantization_config"] = BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_quant_type="nf4",
                    bnb_4bit_compute_dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16,
                    bnb_4bit_use_double_quant=True,
                )
            else:
                kwargs["torch_dtype"] = torch.float16 if torch.cuda.is_available() else torch.float32

            processor_src = str(self.lora_dir) if (self.lora_dir / "preprocessor_config.json").exists() else self.base_model_name
            self.vlm_processor = AutoProcessor.from_pretrained(processor_src)
            base_model = model_cls.from_pretrained(self.base_model_name, **kwargs)
            if self.lora_dir.exists() and (self.lora_dir / "adapter_config.json").exists():
                self.vlm_model = PeftModel.from_pretrained(base_model, str(self.lora_dir))
                self.active_model = f"{self.base_model_name}+lora"
            else:
                self.vlm_model = base_model
                self.active_model = self.base_model_name
            self.vlm_model.eval()
            self.active_backend = "hf_vlm"
            return True
        except Exception as exc:
            print(f"[ContextChatEngine] HF VLM unavailable, falling back to grounded_retrieval: {exc}")
            self.vlm_model = None
            self.vlm_processor = None
            return False

    def status(self) -> dict[str, Any]:
        return {
            "ready": self.ready,
            "backend": self.active_backend,
            "model": self.active_model,
            "lora_available": bool(self.lora_dir.exists() and (self.lora_dir / "adapter_config.json").exists()),
            "num_topics": len(self.retriever.topics),
            "num_items": len(self.retriever.items),
            "thresholds": self.thresholds,
            "fast_path_hits": self.fast_path_hits,
            "slow_path_hits": self.slow_path_hits,
            "ood_rejects": self.ood_rejects,
        }

    def _is_fast_path_eligible(self, context: str, used_image: bool, ret: dict[str, Any]) -> tuple[bool, bool]:
        if self.active_backend == "hf_vlm" and os.environ.get("AI_CHAT_FAST_PATH_WITH_VLM", "0") != "1":
            return False, False
        candidates = ret.get("candidates") or []
        top_topics = [int(c["topic_id"]) for c in candidates[:3]]
        topic_agreement = len(top_topics) >= 2 and len(set(top_topics[:2])) == 1
        if used_image or not candidates:
            return False, topic_agreement

        word_count = len(fold_vi(context).split())
        if word_count == 0 or word_count > int(self.thresholds["MAX_FAST_WORDS"]):
            return False, topic_agreement

        top1_score = float(ret.get("top1_score", 0.0))
        margin = float(ret.get("score_margin", 0.0))
        max_lex = float(ret.get("max_lex", 0.0))
        if top1_score >= float(self.thresholds["T_HIGH"]) and max_lex >= 0.8 and (
            margin >= float(self.thresholds["T_MARGIN"]) or topic_agreement
        ):
            return True, topic_agreement
        return False, topic_agreement

    def _build_vlm_messages(
        self,
        context: str,
        candidates: list[dict[str, Any]],
        vision_hints: list[dict[str, Any]],
        has_image: bool,
        top_k: int,
    ) -> list[dict[str, Any]]:
        cand_lines = [
            f"- {c['word']} | topic_id={c['topic_id']} ({c['topic_name_vi']}) | meaning_vi={c['meaning_vi']}"
            for c in candidates[:18]
        ]
        system_prompt = (
            "Bạn là trợ lý từ vựng Mỹ thuật & Thủ công mỹ nghệ EngLearn. "
            "Nhiệm vụ: đọc đoạn ngữ cảnh tiếng Việt (và hình ảnh nếu có), chọn đúng chủ đề và tối đa "
            f"{top_k} thuật ngữ CHỈ nằm trong danh sách ứng viên được cung cấp. "
            "Khi is_ood=false, predicted_topic_id BẮT BUỘC là topic_id của thuật ngữ đã chọn và phần reply phải ghi đúng tên chủ đề tiếng Việt tương ứng, TUYỆT ĐỐI KHÔNG viết 'Không có', 'null' hay 'None'. "
            "Chú ý kỹ các từ phủ định/loại trừ ('không', 'không phải', 'không trên', 'khác với', 'trừ') — tuyệt đối KHÔNG chọn thuật ngữ chứa chất liệu hoặc đặc điểm mà người dùng đã loại trừ. "
            "Nếu ngữ cảnh không liên quan đến mỹ thuật, hội họa hoặc thủ công mỹ nghệ, đặt is_ood=true và items=[]. "
            'Chỉ trả về JSON hợp lệ theo mẫu: {"is_ood": false, "reply": "...", "predicted_topic_id": 3, "items": [{"word": "...", "confidence": 0.92, "reason_vi": "..."}]}.'
        )
        hint_line = ""
        if vision_hints:
            hint_str = ", ".join(f"{h['word']} ({round(h['prob'] * 100)}%)" for h in vision_hints[:3])
            hint_line = f"Gợi ý thị giác từ bộ phân loại ảnh: {hint_str}\n"
        user_text = (
            f"Ngữ cảnh người dùng: {context or '(Người dùng chỉ gửi hình ảnh)'}\n"
            f"{hint_line}"
            f"Danh sách ứng viên hợp lệ:\n" + "\n".join(cand_lines)
        )
        user_content: list[dict[str, Any]] = []
        if has_image:
            user_content.append({"type": "image"})
        user_content.append({"type": "text", "text": user_text})
        return [
            {"role": "system", "content": [{"type": "text", "text": system_prompt}]},
            {"role": "user", "content": user_content},
        ]

    def _run_hf_vlm(
        self,
        context: str,
        image: Optional[Image.Image],
        candidates: list[dict[str, Any]],
        vision_hints: list[dict[str, Any]],
        top_k: int,
    ) -> Optional[dict[str, Any]]:
        if self.vlm_model is None or self.vlm_processor is None:
            return None
        import torch

        messages = self._build_vlm_messages(context, candidates, vision_hints, image is not None, top_k)
        prompt = self.vlm_processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        proc_kwargs: dict[str, Any] = {"text": [prompt], "padding": True, "return_tensors": "pt"}
        if image is not None:
            proc_kwargs["images"] = [image]
        inputs = self.vlm_processor(**proc_kwargs).to(self.vlm_model.device)
        with torch.inference_mode():
            out_ids = self.vlm_model.generate(**inputs, max_new_tokens=320, do_sample=False)
        gen_ids = out_ids[:, inputs["input_ids"].shape[1] :]
        text = self.vlm_processor.batch_decode(gen_ids, skip_special_tokens=True)[0]
        return _extract_json_block(text)

    def _run_ollama(
        self,
        context: str,
        image: Optional[Image.Image],
        candidates: list[dict[str, Any]],
        vision_hints: list[dict[str, Any]],
        top_k: int,
    ) -> Optional[dict[str, Any]]:
        import httpx

        messages = self._build_vlm_messages(context, candidates, vision_hints, image is not None, top_k)
        sys_text = messages[0]["content"][0]["text"]
        user_text = next(c["text"] for c in messages[1]["content"] if c["type"] == "text")
        msg_user: dict[str, Any] = {"role": "user", "content": user_text}
        if image is not None:
            buf = io.BytesIO()
            image.convert("RGB").save(buf, format="JPEG", quality=85)
            msg_user["images"] = [base64.b64encode(buf.getvalue()).decode("ascii")]

        payload = {
            "model": self.ollama_model,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.1},
            "messages": [{"role": "system", "content": sys_text}, msg_user],
        }
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(f"{self.ollama_url}/api/chat", json=payload)
            resp.raise_for_status()
            content = resp.json().get("message", {}).get("content", "")
        return _extract_json_block(content)

    def _build_grounded_result(
        self,
        candidates: list[dict[str, Any]],
        vision_hints: list[dict[str, Any]],
        top_k: int,
        used_image: bool,
        elapsed_ms: float,
        route: str,
        routing_meta: dict[str, Any],
        llm_json: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        cand_map = {c["word"].lower(): c for c in candidates}
        chosen_items: list[dict[str, Any]] = []
        reply_text = ""

        if llm_json:
            if llm_json.get("is_ood") is True:
                has_valid_items = any(
                    isinstance(it, dict) and str(it.get("word") or "").strip().lower() in cand_map
                    for it in (llm_json.get("items") or [])
                )
                has_valid_topic = llm_json.get("predicted_topic_id") in self.retriever.topic_by_id
                folded_llm_reply = fold_vi(str(llm_json.get("reply") or ""))
                looks_matched_reply = "thuoc chu de" in folded_llm_reply or "cac muc phu hop" in folded_llm_reply
                if not (has_valid_items or has_valid_topic or looks_matched_reply):
                    return {
                        "status": "out_of_scope",
                        "is_ood": True,
                        "ood_reason": "vlm_ood",
                        "reply": str(llm_json.get("reply") or OOD_MESSAGE_VI),
                        "predicted_topic": None,
                        "items": [],
                        "vision_hints": vision_hints,
                        "used_image": used_image,
                        "route": route,
                        "routing_meta": routing_meta,
                        "backend": self.active_backend,
                        "model": self.active_model,
                        "latency_ms": round(elapsed_ms, 2),
                    }
            reply_text = str(llm_json.get("reply") or "").strip()
            for raw_it in llm_json.get("items") or []:
                if not isinstance(raw_it, dict):
                    continue
                w = str(raw_it.get("word") or "").strip().lower()
                if w in cand_map and all(x["word"].lower() != w for x in chosen_items):
                    base = dict(cand_map[w])
                    if raw_it.get("confidence") is not None:
                        try:
                            base["confidence"] = round(min(0.99, max(0.05, float(raw_it["confidence"]))), 4)
                        except Exception:
                            pass
                    base["reason_vi"] = str(raw_it.get("reason_vi") or f"Khớp với ngữ cảnh về {base['meaning_vi']}.").strip()
                    chosen_items.append(base)
                if len(chosen_items) >= top_k:
                    break

        max_supplement = min(3, top_k)
        if 0 < len(chosen_items) < max_supplement and candidates:
            top_cand_score = float(candidates[0].get("score", 0.0))
            min_rel_score = max(0.45, 0.55 * top_cand_score)
            primary_conf = float(chosen_items[0].get("confidence", 0.9))
            chosen_words = {x["word"].lower() for x in chosen_items}
            for c in candidates:
                if len(chosen_items) >= max_supplement:
                    break
                w = str(c.get("word") or "").strip().lower()
                if not w or w in chosen_words:
                    continue
                if "rerank_prob" in c:
                    if float(c["rerank_prob"]) < 0.45:
                        continue
                    item_conf = min(float(c.get("confidence", 0.5)), round(max(0.2, primary_conf - 0.08), 4))
                else:
                    if float(c.get("score", 0.0)) < min_rel_score:
                        continue
                    item_conf = min(float(c.get("confidence", 0.5)), round(max(0.2, primary_conf - 0.08), 4))
                item = dict(c)
                item["confidence"] = item_conf
                item["reason_vi"] = f"Thuật ngữ liên quan gần với ngữ cảnh ({c['meaning_vi']})."
                chosen_items.append(item)
                chosen_words.add(w)

        if not chosen_items:
            for c in candidates[:top_k]:
                item = dict(c)
                item["reason_vi"] = (
                    f"Phù hợp với mô tả ngữ cảnh và thuộc chủ đề {c['topic_name_vi']}."
                    if not used_image
                    else f"Kết hợp ngữ cảnh tiếng Việt và đặc trưng hình ảnh ({c['meaning_vi']})."
                )
                chosen_items.append(item)

        topic_scores: dict[int, float] = {}
        for rank, it in enumerate(chosen_items):
            tid = int(it["topic_id"])
            topic_scores[tid] = topic_scores.get(tid, 0.0) + float(it["confidence"]) * (1.2 if rank == 0 else 1.0)
        best_tid = max(topic_scores, key=topic_scores.get) if topic_scores else int(chosen_items[0]["topic_id"])
        if llm_json and llm_json.get("predicted_topic_id") in topic_scores:
            best_tid = int(llm_json["predicted_topic_id"])

        topic_meta = self.retriever.topic_by_id.get(best_tid, {})
        predicted_topic = {
            "id": best_tid,
            "name": topic_meta.get("name", chosen_items[0].get("topic_name", "")),
            "name_vi": topic_meta.get("name_vi", chosen_items[0].get("topic_name_vi", "")),
            "description": topic_meta.get("description", ""),
        }

        folded_reply = fold_vi(reply_text)
        if any(bad in folded_reply for bad in ("khong co", "chu de none", "chu de null")) or any(
            tok in reply_text.lower() for tok in ("**none**", "**null**")
        ):
            reply_text = ""

        if not reply_text:
            top_names = ", ".join(f"{it['word']} ({it['meaning_vi']})" for it in chosen_items[:3])
            img_note = " kết hợp với phân tích hình ảnh" if used_image else ""
            reply_text = (
                f"Dựa trên ngữ cảnh bạn mô tả{img_note}, nội dung phù hợp nhất với chủ đề "
                f"**{predicted_topic['name_vi']}** ({predicted_topic['name']}). "
                f"Các mục nổi bật gồm: {top_names}."
            )

        return {
            "status": "matched",
            "is_ood": False,
            "ood_reason": "",
            "reply": reply_text,
            "predicted_topic": predicted_topic,
            "items": chosen_items[:top_k],
            "vision_hints": vision_hints,
            "used_image": used_image,
            "route": route,
            "routing_meta": routing_meta,
            "backend": self.active_backend,
            "model": self.active_model,
            "latency_ms": round(elapsed_ms, 2),
        }

    def recommend(
        self,
        context: str = "",
        image: Optional[Image.Image] = None,
        vision_result: Optional[dict[str, Any]] = None,
        top_k: int = 5,
        topic_id: Optional[int] = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        if not self.ready:
            self.load()

        top_k = max(1, min(10, int(top_k)))
        used_image = image is not None
        clean_ctx = (context or "").strip()
        if len(clean_ctx) > MAX_CONTEXT_CHARS or len(clean_ctx.split()) > MAX_CONTEXT_WORDS:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return {
                "status": "out_of_scope",
                "is_ood": True,
                "ood_reason": "input_too_long",
                "reply": TOO_LONG_MESSAGE_VI,
                "predicted_topic": None,
                "items": [],
                "vision_hints": [],
                "used_image": used_image,
                "route": "input_limit_reject",
                "routing_meta": {
                    "top1_score": 0.0,
                    "margin": 0.0,
                    "topic_agreement": False,
                },
                "backend": self.active_backend,
                "model": self.active_model,
                "latency_ms": round(elapsed_ms, 2),
            }

        ret = self.retriever.retrieve(
            context=context,
            vision_result=vision_result,
            top_n=18,
            topic_id=topic_id,
            ood_low_thresh=float(self.thresholds["T_OOD_LOW"]),
        )
        if ret["is_ood"] or not ret["candidates"]:
            self.ood_rejects += 1
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return {
                "status": "out_of_scope",
                "is_ood": True,
                "ood_reason": ret.get("ood_reason", "out_of_scope"),
                "reply": OOD_MESSAGE_VI,
                "predicted_topic": None,
                "items": [],
                "vision_hints": ret.get("vision_hints", []),
                "used_image": used_image,
                "route": "ood_fast_reject",
                "routing_meta": {
                    "top1_score": ret.get("top1_score", 0.0),
                    "margin": ret.get("score_margin", 0.0),
                    "topic_agreement": False,
                },
                "backend": self.active_backend,
                "model": self.active_model,
                "latency_ms": round(elapsed_ms, 2),
            }

        is_fast, topic_agreement = self._is_fast_path_eligible(context, used_image, ret)
        routing_meta = {
            "top1_score": ret.get("top1_score", 0.0),
            "margin": ret.get("score_margin", 0.0),
            "topic_agreement": topic_agreement,
        }

        llm_json = None
        if is_fast:
            route = "fast_path"
            self.fast_path_hits += 1
        else:
            self.slow_path_hits += 1
            if context and context.strip() and ret["candidates"]:
                ret["candidates"] = self.reranker.rerank(context, ret["candidates"])
            if self.active_backend == "hf_vlm" and self.vlm_model is not None:
                route = "vlm_slow_path"
                try:
                    llm_json = self._run_hf_vlm(context, image, ret["candidates"], ret["vision_hints"], top_k)
                except Exception as exc:
                    print(f"[ContextChatEngine] HF VLM inference fallback: {exc}")
            elif self.active_backend == "ollama":
                route = "vlm_slow_path"
                try:
                    llm_json = self._run_ollama(context, image, ret["candidates"], ret["vision_hints"], top_k)
                except Exception as exc:
                    print(f"[ContextChatEngine] Ollama inference fallback: {exc}")
            else:
                route = "grounded_slow_path"

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return self._build_grounded_result(
            candidates=ret["candidates"],
            vision_hints=ret["vision_hints"],
            top_k=top_k,
            used_image=used_image,
            elapsed_ms=elapsed_ms,
            route=route,
            routing_meta=routing_meta,
            llm_json=llm_json,
        )
