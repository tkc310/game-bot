"""権限とウィンドウ検出を確認する。"""

from __future__ import annotations

import ctypes

from game_ctrl import window


def _accessibility_ok() -> bool:
    lib = ctypes.cdll.LoadLibrary(
        "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices"
    )
    lib.AXIsProcessTrusted.restype = ctypes.c_bool
    return bool(lib.AXIsProcessTrusted())


def _screen_recording_ok() -> bool:
    lib = ctypes.cdll.LoadLibrary(
        "/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics"
    )
    lib.CGPreflightScreenCaptureAccess.restype = ctypes.c_bool
    return bool(lib.CGPreflightScreenCaptureAccess())


def main() -> None:
    ax = _accessibility_ok()
    sr = _screen_recording_ok()
    print(f"アクセシビリティ (クリック操作): {'OK' if ax else '未許可'}")
    print(f"画面収録 (画面の撮影):         {'OK' if sr else '未許可'}")
    if not (ax and sr):
        print("  → システム設定 > プライバシーとセキュリティ で、このコマンドを実行した")
        print("    ターミナルアプリ (ターミナル / iTerm2 / VS Code など) を許可してください。")
        print("    許可した後はターミナルアプリを再起動してください。")

    win = window.find_window()
    if win is None:
        print("iPhone ミラーリング: ウィンドウが見つかりません (アプリを開いてください)")
        return
    print(f"iPhone ミラーリング: {win.owner} @ ({win.x}, {win.y}) {win.width}x{win.height}")
    if sr:
        screen, scale = window.capture(win)
        print(f"撮影: {screen.shape[1]}x{screen.shape[0]}px (倍率 {scale:.1f})")


if __name__ == "__main__":
    main()
