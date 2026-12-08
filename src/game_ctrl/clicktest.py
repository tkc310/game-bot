"""検出は飛ばして、指定した座標を 1 回だけクリックする (クリックが届くかの確認用)。

  make clicktest ARGS="2799 1216"
"""

from __future__ import annotations

import argparse
import time

from game_ctrl import mouse, window


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("x", type=float)
    p.add_argument("y", type=float)
    p.add_argument("--hold", type=float, default=0.08)
    p.add_argument("--method", choices=["hid", "pid"], default="hid")
    a = p.parse_args()
    win = window.find_window()
    if win is not None:
        window.activate(win)
        time.sleep(0.5)
    pid = win.pid if (win is not None and a.method == "pid") else None
    mouse.click(a.x, a.y, hold=a.hold, pid=pid)
    print(f"({a.x:.0f}, {a.y:.0f}) をクリックしました (method={a.method})。")


if __name__ == "__main__":
    main()
