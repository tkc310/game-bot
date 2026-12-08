"""iPhone ミラーリング向けのクリック。

iPhone ミラーリングは、プログラムが送った「それらしくない」クリックを無視することがある。
ここでは実際のマウスに近づけるため、次のようにしている。

- ハードウェア入力と同じイベントソース (HIDSystemState) で作る
- カーソル移動 → 少し待つ → 押す → 少し待つ → 離す の順に送る
- 押している間の筆圧 (pressure) を 1.0 にする
- method="pid" なら、iPhone ミラーリングのプロセスに直接送る
"""

from __future__ import annotations

import time

import Quartz

_SOURCE = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStateHIDSystemState)


def _event(event_type: int, x: float, y: float):
    ev = Quartz.CGEventCreateMouseEvent(_SOURCE, event_type, (x, y), Quartz.kCGMouseButtonLeft)
    if event_type != Quartz.kCGEventMouseMoved:
        Quartz.CGEventSetIntegerValueField(ev, Quartz.kCGMouseEventClickState, 1)
    if event_type == Quartz.kCGEventLeftMouseDown:
        Quartz.CGEventSetDoubleValueField(ev, Quartz.kCGMouseEventPressure, 1.0)
    return ev


def _post(ev, pid: int | None) -> None:
    if pid is None:
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)
    else:
        Quartz.CGEventPostToPid(pid, ev)


def click(
    x: float, y: float, hold: float = 0.08, settle: float = 0.15, pid: int | None = None
) -> None:
    # 少し手前からボタンへ動かす (いきなりワープしないように)
    for dx in (3, 2, 1, 0):
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, _event(Quartz.kCGEventMouseMoved, x + dx, y + dx))
        time.sleep(0.02)
    time.sleep(settle)
    _post(_event(Quartz.kCGEventLeftMouseDown, x, y), pid)
    time.sleep(hold)
    _post(_event(Quartz.kCGEventLeftMouseUp, x, y), pid)
