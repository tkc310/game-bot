"""iPhone ミラーリングのウィンドウを探して、撮影・前面化する。"""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image
from Quartz import (
    CGWindowListCopyWindowInfo,
    kCGNullWindowID,
    kCGWindowListExcludeDesktopElements,
    kCGWindowListOptionOnScreenOnly,
)

# 英語環境と日本語環境のアプリ名
DEFAULT_OWNER_NAMES = ("iPhone Mirroring", "iPhoneミラーリング", "iPhone ミラーリング")


@dataclass(frozen=True)
class Window:
    """ウィンドウの位置とサイズ (単位はポイント = pyautogui のクリック座標と同じ)。"""

    x: int
    y: int
    width: int
    height: int
    pid: int
    owner: str


def find_window(owner_names: tuple[str, ...] = DEFAULT_OWNER_NAMES) -> Window | None:
    """画面に出ている iPhone ミラーリングのウィンドウを返す。無ければ None。"""
    infos = CGWindowListCopyWindowInfo(
        kCGWindowListOptionOnScreenOnly | kCGWindowListExcludeDesktopElements,
        kCGNullWindowID,
    )
    candidates = []
    for info in infos or []:
        owner = str(info.get("kCGWindowOwnerName", ""))
        if owner not in owner_names:
            continue
        if info.get("kCGWindowLayer", 0) != 0:  # メニューバー等は除外
            continue
        b = info["kCGWindowBounds"]
        w, h = int(b["Width"]), int(b["Height"])
        if w < 100 or h < 100:
            continue
        candidates.append(
            Window(int(b["X"]), int(b["Y"]), w, h, int(info["kCGWindowOwnerPID"]), owner)
        )
    if not candidates:
        return None
    # 一番大きいウィンドウを本体とみなす
    return max(candidates, key=lambda c: c.width * c.height)


def activate(win: Window) -> None:
    """ウィンドウを前面に出す (クリックが届くようにするため)。"""
    from AppKit import NSApplicationActivateIgnoringOtherApps, NSRunningApplication

    app = NSRunningApplication.runningApplicationWithProcessIdentifier_(win.pid)
    if app is not None:
        app.activateWithOptions_(NSApplicationActivateIgnoringOtherApps)


def is_frontmost(win: Window) -> bool:
    from AppKit import NSWorkspace

    app = NSWorkspace.sharedWorkspace().frontmostApplication()
    return app is not None and int(app.processIdentifier()) == win.pid


def capture(win: Window) -> tuple[np.ndarray, float]:
    """ウィンドウ範囲を撮影して (BGR 画像, 倍率) を返す。

    Retina では画像の 1 ピクセルが 0.5 ポイントなので、倍率は通常 2.0。
    画像上の座標 ÷ 倍率 + ウィンドウ左上 = クリックする座標。
    """
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "shot.png"
        region = f"{win.x},{win.y},{win.width},{win.height}"
        subprocess.run(
            ["screencapture", "-x", "-t", "png", "-R", region, str(path)],
            check=True,
        )
        img = Image.open(path).convert("RGB")
        rgb = np.asarray(img)
    scale = rgb.shape[1] / win.width
    bgr = rgb[:, :, ::-1].copy()
    return bgr, scale
