"""OpenCV のテンプレートマッチングでボタン画像を探す。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


@dataclass(frozen=True)
class Match:
    x: int  # 画像上の中心座標 (ピクセル)
    y: int
    score: float


def load_template(path: str | Path) -> np.ndarray:
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(f"画像を読み込めません: {path}")
    return img


def find(screen: np.ndarray, template: np.ndarray, threshold: float) -> Match | None:
    """screen の中で template に一番似た場所を探す。threshold 未満なら None。"""
    th, tw = template.shape[:2]
    if screen.shape[0] < th or screen.shape[1] < tw:
        return None
    result = cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED)
    _, score, _, (left, top) = cv2.minMaxLoc(result)
    if score < threshold:
        return None
    return Match(left + tw // 2, top + th // 2, float(score))
