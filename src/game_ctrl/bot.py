"""config.toml に書いた画像を探して、見つけたらクリックし続ける。

停止方法:
  - ターミナルで Ctrl+C
  - マウスを画面の四隅のどこかへ素早く動かす (pyautogui のフェイルセーフ)
"""

from __future__ import annotations

import argparse
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyautogui

from game_ctrl import mouse, vision, window

pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.05


@dataclass
class Target:
    name: str
    templates: list[np.ndarray]  # どれか 1 つに一致すれば検出
    threshold: float
    cooldown: float
    action: str  # "click" か "log"
    offset_x: int = 0
    offset_y: int = 0


def load_config(path: Path) -> tuple[dict, list[Target]]:
    with path.open("rb") as f:
        cfg = tomllib.load(f)
    base = path.parent
    default_threshold = float(cfg.get("threshold", 0.85))
    default_cooldown = float(cfg.get("cooldown", 1.0))
    targets = []
    for t in cfg.get("targets", []):
        images = t.get("images") or [t["image"]]
        found = [base / i for i in images if (base / i).exists()]
        for i in images:
            if not (base / i).exists():
                print(f"注意: {i} がまだ無いので、{t['name']} はほかの画像だけで探します。")
        if not found:
            raise SystemExit(f"{t['name']} の画像が 1 枚もありません: {images}")
        targets.append(
            Target(
                name=t["name"],
                templates=[vision.load_template(p) for p in found],
                threshold=float(t.get("threshold", default_threshold)),
                cooldown=float(t.get("cooldown", default_cooldown)),
                action=t.get("action", "click"),
                offset_x=int(t.get("offset_x", 0)),
                offset_y=int(t.get("offset_y", 0)),
            )
        )
    if not targets:
        raise SystemExit("config.toml に [[targets]] が 1 つもありません。")
    return cfg, targets


def main() -> None:
    parser = argparse.ArgumentParser(description="iPhone ミラーリングの自動操作")
    parser.add_argument("-c", "--config", default="config.toml", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="クリックせずに検出結果だけ表示する")
    parser.add_argument("--debug", action="store_true", help="検出位置に印を付けた画像を images/debug.png に保存する")
    parser.add_argument("--max-clicks", type=int, default=0, help="この回数クリックしたら終了 (0 は無制限)")
    args = parser.parse_args()

    cfg, targets = load_config(args.config)
    interval = float(cfg.get("interval", 0.5))
    hold = float(cfg.get("click_hold", 0.08))
    method = cfg.get("click_method", "hid")
    owners = tuple(cfg.get("window_owner", window.DEFAULT_OWNER_NAMES))

    win = window.find_window(owners)
    if win is None:
        raise SystemExit("iPhone ミラーリングのウィンドウが見つかりません。アプリを開いてから再実行してください。")
    print(f"ウィンドウ: {win.owner} @ ({win.x}, {win.y}) {win.width}x{win.height}")
    print(f"監視する画像: {', '.join(t.name for t in targets)}")
    print("停止は Ctrl+C か、マウスを画面の隅へ。")
    if not args.dry_run:
        window.activate(win)
        time.sleep(0.5)

    clicks = 0
    waiting = False
    try:
        while True:
            # ウィンドウが動かされても追従する
            win = window.find_window(owners) or win
            screen, scale = window.capture(win)

            hit = None
            for t in targets:  # 上に書いたものほど優先
                for tpl in t.templates:
                    m = vision.find(screen, tpl, t.threshold)
                    if m is not None:
                        hit = (t, m)
                        break
                if hit is not None:
                    break

            if hit is None:
                # プレイ中などボタンが無いときは待機
                if not waiting:
                    print(f"[{time.strftime('%H:%M:%S')}] 待機中…")
                    waiting = True
                time.sleep(interval)
                continue
            waiting = False

            t, m = hit
            # 画像のピクセル座標 → 画面のポイント座標 (Retina は ÷2)
            px = win.x + m.x / scale + t.offset_x
            py = win.y + m.y / scale + t.offset_y
            stamp = time.strftime("%H:%M:%S")
            print(f"[{stamp}] {t.name} を検出 score={m.score:.3f} → ({px:.0f}, {py:.0f})")
            if args.debug:
                import cv2

                dbg = screen.copy()
                cv2.drawMarker(dbg, (m.x, m.y), (0, 0, 255), cv2.MARKER_CROSS, 40, 3)
                cv2.imwrite(str(args.config.parent / "images" / "debug.png"), dbg)
                print(f"  ウィンドウ ({win.x}, {win.y}) {win.width}x{win.height} 倍率 {scale:.2f} → images/debug.png")

            if t.action == "click" and not args.dry_run:
                pyautogui.failSafeCheck()  # マウスが画面の隅なら停止
                # 別のアプリが前面だと最初のクリックが「前面にするだけ」で終わるので、先に前面化する
                if not window.is_frontmost(win):
                    window.activate(win)
                    time.sleep(0.3)
                mouse.click(px, py, hold=hold, pid=win.pid if method == "pid" else None)
                clicks += 1
                if args.max_clicks and clicks >= args.max_clicks:
                    print(f"{clicks} 回クリックしたので終了します。")
                    return
            time.sleep(t.cooldown)
    except KeyboardInterrupt:
        print("\n停止しました。")
    except pyautogui.FailSafeException:
        print("\nフェイルセーフ (マウスが画面の隅) で停止しました。")


if __name__ == "__main__":
    main()
