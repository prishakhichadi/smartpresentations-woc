# paragraph_tracker.py
import re
import collections
import time
from sentence_transformers import SentenceTransformer, util
import torch
import numpy as np

class ParagraphTracker:
    """
    ParagraphTracker v2.0 - Balanced mode.
    - Splits script into paragraphs by blank lines.
    - Splits paragraphs into sentences for fine-grained matching.
    - Precomputes sentence embeddings per paragraph.
    - Uses single-chunk acceptance OR repeated-moderate-chunks acceptance.
    - Maintains a small history window to stabilize noisy STT scores.
    - Lightweight auto-adjust of threshold based on recent accepted scores.
    """

    def __init__(
        self,
        script_text,
        threshold=0.35,
        history_size=5,
        repeat_for_accept=2,
        min_threshold=0.20,
        max_threshold=0.60,
    ):
        """
        Args:
            script_text: raw script (keep your blank lines between paragraphs)
            threshold: base semantic similarity threshold (0..1). Balanced default ~0.35
            history_size: how many recent chunks to keep for smoothing
            repeat_for_accept: number of times a near-threshold index must appear in history to accept
            min_threshold, max_threshold: bounds for auto-adjust
        """
        self.threshold = float(threshold)
        self.min_threshold = float(min_threshold)
        self.max_threshold = float(max_threshold)
        self.repeat_for_accept = int(repeat_for_accept)
        self.history_size = int(history_size)

        self.paragraphs = self._segment(script_text)
        self.user_index = -1
        self.on_skip_callback = None

        # history of (best_idx, best_score, timestamp)
        self.history = collections.deque(maxlen=self.history_size)

        print("Loading sentence-transformer model for ParagraphTracker v2.0...")
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        print("Model loaded.")

        # Build per-paragraph sentence lists and embeddings
        self.paragraph_sentences = []
        self.paragraph_sentence_embeddings = []  # list of tensors
        for p in self.paragraphs:
            sents = self._split_sentences(p)
            if not sents:
                sents = [p]  # fallback
            self.paragraph_sentences.append(sents)
            emb = self.model.encode(sents, convert_to_tensor=True)  # shape: (num_sents, dim)
            self.paragraph_sentence_embeddings.append(emb)

        # For convenience, also compute a paragraph-level embedding as mean of its sentence embeddings
        para_means = []
        for emb in self.paragraph_sentence_embeddings:
            if emb.shape[0] == 0:
                para_means.append(torch.zeros(1, emb.shape[1]))
            else:
                para_means.append(torch.mean(emb, dim=0, keepdim=True))
        self.paragraph_mean_embeddings = torch.cat(para_means, dim=0) if para_means else None

        # small buffer of accepted scores for auto-adjust
        self.accepted_scores = collections.deque(maxlen=50)

        print(f"Detected {len(self.paragraphs)} paragraphs.")
        for i, p in enumerate(self.paragraphs):
            preview = p.replace("\n", " ")
            print(f"[{i}] {preview[:120]}{'...' if len(preview) > 120 else ''}")

    # -------------------------
    # public API
    # -------------------------
    def set_callback(self, fn):
        """Set callback that receives skipped paragraph text (string)."""
        self.on_skip_callback = fn

    def update(self, spoken_text):
        """
        Called on each new STT chunk (short audio transcription).
        Will compute similarity and decide whether to accept the match now
        or after repeated moderate signals.
        """
        if not spoken_text or not spoken_text.strip():
            return

        # compute spoken embedding
        spoken_emb = self.model.encode(spoken_text, convert_to_tensor=True)  # shape (dim,)
        # compute similarity against paragraph means (fast initial pass)
        if self.paragraph_mean_embeddings is None:
            return

        cos_scores = util.cos_sim(spoken_emb, self.paragraph_mean_embeddings)[0]  # tensor shape (n_paras,)
        best_idx = int(torch.argmax(cos_scores).item())
        best_score = float(cos_scores[best_idx].item())

        # refine best_score by checking sentence-level similarity inside the best paragraph
        # pick the max sentence similarity to emphasize short matches
        try:
            sent_embs = self.paragraph_sentence_embeddings[best_idx]  # (num_sents, dim)
            sent_scores = util.cos_sim(spoken_emb, sent_embs)[0]  # (num_sents,)
            # max sentence score gives better signal for partial matches
            sent_max = float(torch.max(sent_scores).item()) if sent_scores.shape[0] > 0 else best_score
            # use a blend: 0.6 * sentence-max + 0.4 * paragraph-mean
            blended_score = 0.6 * sent_max + 0.4 * best_score
            best_score = blended_score
        except Exception as e:
            # if anything fails, keep paragraph mean score
            pass

        # record to history
        now = time.time()
        self.history.append((best_idx, best_score, now))
        print(f"[DEBUG] match idx={best_idx}, score={best_score:.3f}")

        # 1) Immediate acceptance if score >= threshold *and* it's reasonably strong
        if best_score >= self.threshold:
            self._apply_match(best_idx, best_score)
            return

        # 2) Repeated-moderate acceptance: check recent history for repeated hits on same idx
        counts = {}
        max_scores = {}
        for idx, sc, ts in self.history:
            # consider slightly softer threshold for repeated hits
            if sc >= (self.threshold * 0.75):
                counts[idx] = counts.get(idx, 0) + 1
                max_scores[idx] = max(max_scores.get(idx, 0.0), sc)

        # If any index appears enough times (repeat_for_accept) we accept it
        for idx, cnt in counts.items():
            if cnt >= self.repeat_for_accept:
                accept_score = max_scores.get(idx, self.threshold * 0.75)
                print(f"[TRACKER] Repeated-match acceptance for idx={idx} (count={cnt}, score={accept_score:.3f})")
                self._apply_match(idx, accept_score)
                return

        # 3) If nothing accepted, we may still try a soft acceptance if recent median of accepted scores is low
        # (auto-adjust): if accepted_scores median is lower, lower threshold temporarily (within bounds).
        # This is non-blocking; only affects future chunks.
        self._auto_adjust_threshold()

    def current_paragraph(self):
        if 0 <= self.user_index < len(self.paragraphs):
            return self.paragraphs[self.user_index]
        return None

    # -------------------------
    # Internal helpers
    # -------------------------
    def _apply_match(self, best_idx, best_score):
        """
        Called when the tracker decides the user has reached best_idx.
        Handles skip detection and callback invocation.
        """
        print(f"[TRACKER] Accepting paragraph {best_idx} (score {best_score:.3f}), last seen = {self.user_index}")

        # skip detection: if jumped ahead
        if best_idx > self.user_index + 1:
            skipped = self.paragraphs[self.user_index + 1 : best_idx]
            print(f"[TRACKER] Skipped paragraphs indices {self.user_index+1}..{best_idx-1}")
            if self.on_skip_callback:
                for s in skipped:
                    print(f"[TRACKER] calling on_skip_callback for: {s[:80]}...")
                    try:
                        self.on_skip_callback(s)
                    except Exception as e:
                        print("Error calling on_skip_callback:", e)

        self.user_index = best_idx

        # record accepted score and adjust threshold mildly
        self.accepted_scores.append(best_score)
        self._auto_adjust_threshold()

    def _segment(self, text):
        """
        Split script into paragraphs by blank line(s).
        Preserve paragraph text as-is (strip edges).
        """
        parts = re.split(r"\n\s*\n", text.strip())
        paragraphs = [p.strip() for p in parts if p.strip()]
        return paragraphs

    def _split_sentences(self, paragraph):
        """
        Split paragraph into sentence-like pieces.
        Uses punctuation heuristics; falls back to newline split.
        """
        # first try sentence boundary split
        parts = re.split(r'(?<=[.!?])\s+', paragraph.strip())
        # if that doesn't create multiple pieces, try newline
        if len(parts) <= 1:
            parts = [p.strip() for p in paragraph.split("\n") if p.strip()]
        # ensure non-empty
        return [p.strip() for p in parts if p.strip()]

    def _auto_adjust_threshold(self):
        if not self.accepted_scores:
            return
        if len(self.accepted_scores) < 5:
            return

        median = float(np.median(np.array(self.accepted_scores)))
        old = self.threshold

        # compute desired: halfway between median and old
        desired = (median + old) / 2.0
        # clamp aggressive moves: allow at most +/- 0.02 per call
        max_step = 0.02
        delta = max(-max_step, min(max_step, desired - old))
        new_thresh = float(max(self.min_threshold, min(self.max_threshold, old + delta)))

        # only update if change is meaningful
        if abs(new_thresh - old) > 0.001:
            self.threshold = new_thresh
            print(f"[TRACKER] Auto-adjusted threshold: {old:.3f} -> {self.threshold:.3f} (median accepted {median:.3f})")
