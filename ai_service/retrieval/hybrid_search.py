"""
GovAssist AI — Hybrid Search Engine (BM25 + Semantic Cosine Similarity)
Supports: English, Hindi (Devanagari), and Hinglish transliterations.
"""

import math
import re
from typing import List, Dict, Any, Tuple

# Common stop words for English and Hindi/Hinglish
STOP_WORDS = {
    # English
    "a", "an", "the", "and", "or", "in", "on", "at", "to", "for", "with", "by", "from",
    "of", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "do", "does", "did", "can", "could", "will", "would", "shall", "should", "may",
    "might", "must", "i", "me", "my", "we", "our", "you", "your", "he", "she", "it",
    "they", "them", "what", "which", "who", "whom", "this", "that", "these", "those",
    "am", "about", "scheme", "schemes", "yojana", "yojna", "sarkar", "sarkari",
    # Hindi / Hinglish transliterations
    "ka", "ki", "ke", "ko", "se", "me", "mein", "par", "hai", "hain", "kya", "kaun",
    "kaise", "kisko", "milta", "milega", "chahiye", "batao", "mujhe", "mera", "meri",
    "mere", "hum", "hume", "apna", "apni", "apne", "aur", "ya", "bhi", "nahi",
    # Devanagari Hindi
    "का", "की", "के", "को", "से", "में", "पर", "है", "हैं", "क्या", "कौन", "कैसे",
    "किसे", "किसको", "मिलता", "मिलेगा", "चाहिए", "बताओ", "मुझे", "मेरा", "मेरी", "मेरे",
    "हम", "हमें", "अपना", "अपनी", "अपने", "और", "या", "भी", "नहीं", "योजना", "सरकारी"
}

# Synonyms and transliteration mappings for domain normalization
SYNONYM_MAP = {
    # Agriculture
    "kisan": "farmer", "krishi": "agriculture", "kheti": "farming", "crop": "farming",
    "fasal": "farming", "khedut": "farmer", "raithu": "farmer", "rythu": "farmer",
    # Housing
    "awas": "housing", "makaan": "housing", "ghar": "housing", "aawas": "housing",
    "shelter": "housing", "home": "housing", "flat": "housing", "plot": "housing",
    # Health
    "swasthya": "health", "sehat": "health", "bimari": "health", "dawa": "medicine",
    "davai": "medicine", "hospital": "medical", "aspatal": "medical", "treatment": "medical",
    "ilaj": "medical", "ayushman": "pmjay", "aarogya": "health", "arogya": "health",
    # Employment & Skill
    "rojgar": "employment", "rozgar": "employment", "nokri": "job", "naukri": "job",
    "kaushal": "skill", "hunar": "skill", "training": "skill", "shramik": "worker",
    "majdoor": "worker", "labour": "worker", "labor": "worker", "karigar": "artisan",
    # Education
    "shiksha": "education", "padhai": "education", "chhatravritti": "scholarship",
    "vidyarthi": "student", "scholarship": "scholarship", "college": "education",
    # Women & Child
    "mahila": "women", "aurat": "women", "nari": "women", "kanya": "girl",
    "beti": "girl", "ladki": "girl", "bacche": "child", "garbhavati": "pregnant",
    # Elderly & Pension
    "vriddha": "elderly", "budhapa": "elderly", "senior": "elderly", "pension": "pension",
    "retire": "pension", "vridh": "elderly",
    # Business & Finance
    "vyapar": "business", "dukan": "business", "karobar": "business", "rin": "loan",
    "karz": "loan", "subsidy": "assistance", "anudan": "assistance", "sahayata": "assistance"
}

def tokenize(text: str) -> List[str]:
    """Tokenize English, Devanagari Hindi, and alphanumeric query terms."""
    if not text:
        return []
    # Match words in English, numbers, or Devanagari unicode range \u0900-\u097F
    raw_tokens = re.findall(r'[a-zA-Z0-9]+|[\u0900-\u097F]+', text.lower())
    clean_tokens = []
    for tok in raw_tokens:
        # Map transliterations/synonyms
        mapped = SYNONYM_MAP.get(tok, tok)
        if mapped not in STOP_WORDS and len(mapped) > 1:
            clean_tokens.append(mapped)
    return clean_tokens

class BM25Retriever:
    """Okapi BM25 implementation for lexical document ranking."""
    def __init__(self, corpus: List[Dict[str, Any]], k1: float = 1.5, b: float = 0.75):
        self.corpus = corpus
        self.k1 = k1
        self.b = b
        self.doc_lengths = []
        self.avg_doc_len = 0.0
        self.doc_freqs = {}
        self.inverted_index = {}
        self.doc_tokens = []
        self._build_index()

    def _build_index(self):
        total_len = 0
        n_docs = len(self.corpus)

        for doc_id, doc in enumerate(self.corpus):
            # Combine searchable fields: name, name_hi, description, category, state, keywords, benefits
            text_parts = [
                str(doc.get("name") or ""),
                str(doc.get("name_hi") or ""),
                str(doc.get("category") or ""),
                str(doc.get("state") or ""),
                str(doc.get("description") or ""),
                " ".join(str(k) for k in doc.get("keywords", []) if k),
                str(doc.get("benefits") or ""),
                str(doc.get("statutory_exclusions") or ""),
            ]
            full_text = " ".join(p for p in text_parts if p)
            tokens = tokenize(full_text)
            self.doc_tokens.append(tokens)
            doc_len = len(tokens)
            self.doc_lengths.append(doc_len)
            total_len += doc_len

            # Track frequencies
            seen_tokens = set()
            for tok in tokens:
                self.inverted_index.setdefault(tok, {})
                self.inverted_index[tok][doc_id] = self.inverted_index[tok].get(doc_id, 0) + 1
                if tok not in seen_tokens:
                    self.doc_freqs[tok] = self.doc_freqs.get(tok, 0) + 1
                    seen_tokens.add(tok)

        self.avg_doc_len = (total_len / n_docs) if n_docs > 0 else 1.0

    def get_scores(self, query_tokens: List[str]) -> List[float]:
        n_docs = len(self.corpus)
        scores = [0.0] * n_docs

        for q in query_tokens:
            if q not in self.inverted_index:
                continue
            df = self.doc_freqs.get(q, 0)
            idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))

            for doc_id, tf in self.inverted_index[q].items():
                doc_len = self.doc_lengths[doc_id]
                numerator = tf * (self.k1 + 1.0)
                denominator = tf + self.k1 * (1.0 - self.b + self.b * (doc_len / self.avg_doc_len))
                scores[doc_id] += idf * (numerator / denominator)

        return scores


class SemanticSimilarityRetriever:
    """Term-Vector Cosine Similarity with sublinear TF scaling."""
    def __init__(self, corpus: List[Dict[str, Any]]):
        self.corpus = corpus
        self.vocabulary = {}
        self.doc_vectors = []
        self._build_vectors()

    def _build_vectors(self):
        doc_token_lists = []
        for doc in self.corpus:
            name = str(doc.get("name") or "")
            name_hi = str(doc.get("name_hi") or "")
            category = str(doc.get("category") or "")
            state = str(doc.get("state") or "")
            desc = str(doc.get("description") or "")
            kw = " ".join(str(k) for k in doc.get("keywords", []) if k)
            benefits = str(doc.get("benefits") or "")
            text_parts = [
                name, name, name,  # Boost scheme name weight
                name_hi, name_hi, name_hi,
                category, category,
                state, state,
                desc,
                kw, kw,
                benefits,
            ]
            tokens = tokenize(" ".join(p for p in text_parts if p))
            doc_token_lists.append(tokens)
            for t in tokens:
                if t not in self.vocabulary:
                    self.vocabulary[t] = len(self.vocabulary)

        # Build normalized vectors
        for tokens in doc_token_lists:
            vec = {}
            for t in tokens:
                idx = self.vocabulary[t]
                vec[idx] = vec.get(idx, 0) + 1
            # Compute norm
            norm = math.sqrt(sum(v * v for v in vec.values()))
            if norm > 0:
                vec = {k: v / norm for k, v in vec.items()}
            self.doc_vectors.append(vec)

    def get_scores(self, query_tokens: List[str]) -> List[float]:
        q_vec = {}
        for t in query_tokens:
            if t in self.vocabulary:
                idx = self.vocabulary[t]
                q_vec[idx] = q_vec.get(idx, 0) + 1
        q_norm = math.sqrt(sum(v * v for v in q_vec.values()))
        if q_norm == 0:
            return [0.0] * len(self.corpus)
        q_vec = {k: v / q_norm for k, v in q_vec.items()}

        scores = []
        for d_vec in self.doc_vectors:
            # Cosine similarity between normalized vectors = dot product
            dot = sum(val * d_vec.get(idx, 0.0) for idx, val in q_vec.items())
            scores.append(dot)
        return scores


class HybridSchemeSearchEngine:
    """
    Combines BM25 lexical search and semantic cosine similarity.
    Weights: 0.65 BM25 + 0.35 Semantic similarity.
    """
    def __init__(self, schemes: List[Dict[str, Any]], alpha: float = 0.65):
        self.schemes = schemes
        self.alpha = alpha
        self.bm25 = BM25Retriever(schemes)
        self.semantic = SemanticSimilarityRetriever(schemes)

    def search(self, query: str, top_k: int = 5, state_filter: str = None) -> List[Tuple[Dict[str, Any], float]]:
        tokens = tokenize(query)
        if not tokens:
            # Default empty query behavior
            return []

        bm25_scores = self.bm25.get_scores(tokens)
        sem_scores = self.semantic.get_scores(tokens)

        # Normalize BM25 scores to [0, 1]
        max_bm25 = max(bm25_scores) if bm25_scores and max(bm25_scores) > 0 else 1.0

        scored_results = []
        for idx, scheme in enumerate(self.schemes):
            # Optional state filtering
            if state_filter and state_filter.lower() != "all india":
                scheme_state = scheme.get("state") or "All India"
                if scheme_state != "All India" and scheme_state.lower() != state_filter.lower():
                    continue

            norm_bm25 = bm25_scores[idx] / max_bm25
            sem = sem_scores[idx]
            hybrid_score = (self.alpha * norm_bm25) + ((1.0 - self.alpha) * sem)

            if hybrid_score > 0.02:
                scored_results.append((scheme, round(hybrid_score, 4)))

        # Sort by highest hybrid score
        scored_results.sort(key=lambda x: x[1], reverse=True)
        return scored_results[:top_k]
