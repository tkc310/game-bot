# game-bot

macOS の「iPhone ミラーリング」に映した iPhone ゲームを、画像認識で自動操作するツールです。
画面を撮影し、登録したボタン画像（例: リトライボタン）を OpenCV で探して、見つかったらクリックします。

- 言語とツールのバージョン: [mise](https://mise.jdx.dev/) または [asdf](https://asdf-vm.com/)（`.tool-versions` で Python 3.12 と uv を固定）
- Python の依存パッケージ: [uv](https://docs.astral.sh/uv/)（`pyproject.toml` と `uv.lock`）
- 使っているライブラリ: pyautogui（クリック）、opencv-python（画像認識）、Pillow、pyobjc（ウィンドウ検出）

## 必要なもの

- macOS 15 以降と、iPhone ミラーリングが使える iPhone（iOS 18 以降）
- mise（`brew install mise`）または asdf（`brew install asdf`）
  - asdf の場合は、`~/.asdf/shims` を PATH に追加するシェル設定まで済ませておく（[asdf の導入手順](https://asdf-vm.com/guide/getting-started.html)）
  - 両方入っている場合は mise を使います

## セットアップ

```bash
make setup
```

mise または asdf で Python と uv が入り（asdf の場合は python と uv のプラグインも追加します）、uv で `.venv` に依存パッケージが入ります。
コマンドはすべて `make` から実行します。一覧は `make help` で見られます。引数は `ARGS=` で渡します。

## macOS の権限設定（最初に 1 回）

画面の撮影とクリックには、macOS の許可が必要です。
**許可する対象は Python ではなく、コマンドを実行するターミナルアプリ**（ターミナル、iTerm2、VS Code、Ghostty など）です。

1. システム設定 › プライバシーとセキュリティ › **画面収録とシステムオーディオ録音** で、ターミナルアプリをオンにする
2. システム設定 › プライバシーとセキュリティ › **アクセシビリティ** で、ターミナルアプリをオンにする
3. ターミナルアプリを一度終了して開き直す

確認コマンド:

```bash
make check
```

「アクセシビリティ: OK」「画面収録: OK」と、iPhone ミラーリングのウィンドウ位置が表示されれば準備完了です。

## 使い方

### 1. ボタン画像を登録する

iPhone ミラーリングでゲームを開き、押したいボタンが映っている状態で次を実行します。

```bash
make capture ARGS=retry
```

撮影した画面が開くので、ボタンを囲むようにドラッグして Enter を押すと `images/retry.png` に保存されます。
ボタン画像は必ずこのコマンドで撮ってください（同じ倍率で撮らないと一致しません）。

画面全体を保存したいだけなら `make capture ARGS=--full` です。

### 2. config.toml に書く

```toml
[[targets]]
name = "retry"
image = "images/retry.png"
action = "click"
cooldown = 2.0
```

`[[targets]]` は何個でも書けます。上に書いたものほど優先してチェックされます。

同じボタンでも画面によって見た目が違うときは、`images` に複数の画像を並べます。どれか 1 つに一致すればクリックします。まだ撮っていない画像は飛ばして、残りの画像で探します。

```toml
[[targets]]
name = "もう一度"
images = ["images/retry.png", "images/retry2.png"]
cooldown = 3.0
```

どの画像も見つからないあいだ（プレイ中など）は、`interval` 秒ごとに撮影し直して待機します。

| 項目 | 意味 |
| --- | --- |
| `interval` | 何も見つからないとき、次に撮影するまでの秒数 |
| `threshold` | 一致度のしきい値（0〜1）。誤クリックするなら上げ、見つからないなら下げる |
| `cooldown` | クリックした後に待つ秒数 |
| `action` | `click` でクリック、`log` で検出の表示だけ |
| `offset_x` / `offset_y` | 画像の中心からずらしてクリックしたいときのずれ（ポイント） |

### 3. 動かす

まずはクリックせずに、検出できているかだけ確かめます。

```bash
make dry-run
```

問題なければ本番です。

```bash
make bot
```

長時間動かすときは、Mac がスリープしないように `caffeinate -dis` を付けて動かせます。

```bash
make bot-awake
```

iPhone 側も、設定 › 画面表示と明るさ › 自動ロック を「なし」にしておくと止まりにくくなります。

10 回クリックしたら止める、のように回数を決めることもできます。

```bash
make bot ARGS="--max-clicks 10"
```

### 止め方

- ターミナルで **Ctrl+C**
- マウスを画面の**四隅のどこか**へ素早く動かす（pyautogui のフェイルセーフ）

## しくみ

1. `Quartz` で iPhone ミラーリングのウィンドウの位置とサイズを取得する
2. `screencapture -R` でそのウィンドウ範囲だけを撮影する
3. OpenCV の `matchTemplate` で登録画像を探す
4. Retina では撮影画像の 2 ピクセルが画面の 1 ポイントなので、座標を倍率（通常 2）で割ってからクリックする

ウィンドウを動かしても毎回位置を取り直すので追従します。
撮影はウィンドウの範囲だけなので、ほかのウィンドウを重ねないでください。

## うまくいかないとき

- **ウィンドウが見つからない**: iPhone ミラーリングを開いて、最小化していないか確認してください。
- **撮影画像が壁紙だけ・真っ黒**: 画面収録の許可がありません。許可した後、ターミナルアプリを再起動してください。
- **クリックが効かない**: アクセシビリティの許可を確認してください。
- **見つからない（score が低い）**: `--dry-run` で表示される score を見て `threshold` を下げるか、ボタン画像を撮り直してください。iPhone ミラーリングのウィンドウサイズを変えた場合も撮り直しが必要です。

## ファイル構成

```
Makefile                よく使うコマンド（make ...）
.tool-versions          Python と uv のバージョン（mise / asdf 共通）
pyproject.toml          依存パッケージとコマンド定義
config.toml             探すボタン画像と動作の設定
images/                 ボタン画像
src/game_ctrl/bot.py      自動操作の本体
src/game_ctrl/capture.py  ボタン画像の切り出し
src/game_ctrl/check.py    権限とウィンドウ検出の確認
src/game_ctrl/window.py   ウィンドウ検出・撮影・前面化
src/game_ctrl/vision.py   画像認識
```

## 注意

自動操作を禁止しているゲームもあります。利用規約を確認したうえで使ってください。
