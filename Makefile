# 使い方は `make help`
# 引数は ARGS で渡す: make capture ARGS=retry2 / make bot ARGS=--dry-run

UV := mise exec -- uv
ARGS ?=

.DEFAULT_GOAL := help
.PHONY: help setup check capture bot bot-awake dry-run clicktest

help: ## コマンド一覧
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

setup: ## Python と uv を入れて依存パッケージをインストール
	mise trust -q
	mise install
	$(UV) sync

check: ## 権限とウィンドウ検出の確認
	$(UV) run game-ctrl-check

capture: ## ボタン画像を切り出す (例: make capture ARGS=retry2)
	$(UV) run game-ctrl-capture $(ARGS)

bot: ## 自動操作を開始 (Ctrl+C で停止)
	$(UV) run game-ctrl-bot $(ARGS)

bot-awake: ## Mac をスリープさせずに自動操作 (caffeinate -dis、Ctrl+C で停止)
	caffeinate -dis $(UV) run game-ctrl-bot $(ARGS)

dry-run: ## クリックせずに検出だけ表示
	$(UV) run game-ctrl-bot --dry-run $(ARGS)

clicktest: ## 1 回だけクリック (例: make clicktest ARGS="2799 1216")
	$(UV) run game-ctrl-clicktest $(ARGS)
