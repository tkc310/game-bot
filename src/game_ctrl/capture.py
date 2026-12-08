"""iPhone ミラーリングのウィンドウを撮影して、ボタン画像を切り出して保存する。

  make capture ARGS=retry        # 範囲をドラッグ → Enter で images/retry.png に保存
  make capture ARGS=--full       # 切り出さずに画面全体を保存
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import cv2

from game_ctrl import window


def main() -> None:
    parser = argparse.ArgumentParser(description="ボタン画像の切り出し")
    parser.add_argument("name", nargs="?", help="保存名 (images/<name>.png)")
    parser.add_argument("--full", action="store_true", help="切り出さずにウィンドウ全体を保存")
    parser.add_argument("--delay", type=float, default=0, help="撮影までの待ち秒数")
    parser.add_argument("--out", default="images", type=Path)
    args = parser.parse_args()

    win = window.find_window()
    if win is None:
        raise SystemExit("iPhone ミラーリングのウィンドウが見つかりません。")
    if args.delay:
        time.sleep(args.delay)
    screen, _ = window.capture(win)
    args.out.mkdir(parents=True, exist_ok=True)

    if args.full or not args.name:
        path = args.out / f"screen_{time.strftime('%Y%m%d_%H%M%S')}.png"
        cv2.imwrite(str(path), screen)
        print(f"保存しました: {path}")
        return

    # 大きすぎる画像は縮小して表示し、選んだ範囲を元の解像度に戻して切り出す
    h = screen.shape[0]
    view_scale = min(1.0, 900 / h)
    view = cv2.resize(screen, None, fx=view_scale, fy=view_scale) if view_scale < 1 else screen
    print("ボタンを囲むようにドラッグして Enter (やり直しは c、中止は Esc)")
    x, y, w, hh = cv2.selectROI("select button", view, showCrosshair=True)
    cv2.destroyAllWindows()
    cv2.waitKey(1)
    if w == 0 or hh == 0:
        raise SystemExit("範囲が選ばれなかったので保存しませんでした。")
    x0, y0 = int(x / view_scale), int(y / view_scale)
    x1, y1 = int((x + w) / view_scale), int((y + hh) / view_scale)
    path = args.out / f"{args.name}.png"
    cv2.imwrite(str(path), screen[y0:y1, x0:x1])
    print(f"保存しました: {path} ({x1 - x0}x{y1 - y0}px)")


if __name__ == "__main__":
    main()
