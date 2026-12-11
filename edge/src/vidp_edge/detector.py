"""Détecteurs d'événements (propriété de Steve).

Interface commune : un détecteur est un objet appelable `detector(frame_bgr) -> list[dict]`,
chaque dict = {"class": str, "confidence": float 0..1, "bbox": [x, y, largeur, hauteur]} en pixels de l'image d'origine.

- MotionDetector : soustraction de fond (MOG2). Aucun modèle à télécharger, léger, reproductible.
  La « confiance » est une pseudo-confiance monotone avec la surface du mouvement (PAS une probabilité).
- Extension prévue : détecteur de classes (YOLO-nano via cv2.dnn / ONNX) respectant la même interface.
"""
import cv2


class MotionDetector:
    def __init__(self, detect_width=320, min_area_ratio=0.002, warmup_frames=10,
                 history=120, var_threshold=32, max_boxes=5):
        self.detect_width = detect_width
        self.min_area_ratio = min_area_ratio
        self.warmup_frames = warmup_frames      # images analysées ignorées le temps que le fond s'apprenne
        self.max_boxes = max_boxes
        self._bg = cv2.createBackgroundSubtractorMOG2(history=history, varThreshold=var_threshold, detectShadows=True)
        self._kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        self._n = 0

    def __call__(self, frame):
        h, w = frame.shape[:2]
        scale = min(1.0, self.detect_width / float(w))
        small = cv2.resize(frame, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA) if scale < 1 else frame
        blurred = cv2.GaussianBlur(small, (5, 5), 0)          # travail en COULEUR : robuste quand le gris de l'objet = gris du fond
        fg = self._bg.apply(blurred)
        self._n += 1
        if self._n <= self.warmup_frames:
            return []
        _, mask = cv2.threshold(fg, 200, 255, cv2.THRESH_BINARY)       # 127 = ombres : exclues
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, self._kernel)
        mask = cv2.dilate(mask, self._kernel, iterations=2)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        total = float(blurred.shape[0] * blurred.shape[1])
        found = []
        for c in contours:
            ratio = cv2.contourArea(c) / total
            if ratio < self.min_area_ratio:
                continue
            x, y, bw, bh = cv2.boundingRect(c)
            conf = 0.5 + 0.49 * min(1.0, ratio / (8 * self.min_area_ratio))
            found.append((ratio, {"class": "motion", "confidence": round(conf, 2),
                                  "bbox": [int(x / scale), int(y / scale), int(bw / scale), int(bh / scale)]}))
        found.sort(key=lambda t: t[0], reverse=True)
        return [d for _, d in found[: self.max_boxes]]
