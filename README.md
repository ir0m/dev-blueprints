# Blueprints (`dev-blueprints`)

個人・KMC・Prizm のデザインシステム（既定: 墨・完全白黒）、プロジェクトテンプレート、共通開発資産（Skills / Prompts / Typst）、およびパスキー認証ゲートウェイを一元管理するローカル GUI・ツール群です。Python 3.12 の標準ライブラリで動作します。

## 画面

| プロジェクト・テーマ管理 | 共有資産（Skills / Prompts / Typst） |
|---|---|
| <img src="docs/images/desktop.png" width="440" alt="Blueprints プロジェクト一覧と墨テーマプレビュー"> | <img src="docs/images/assets.png" width="440" alt="Blueprints 共有資産タブ"> |

## クイックスタート

Python 3.12 以降が必要です（パスキーゲートウェイや UI テスト時のみ [uv](https://docs.astral.sh/uv/) を使用）。

**1. 配置する**

```sh
git clone https://github.com/ir0m/dev-blueprints.git ~/dev/core/dev-blueprints
cd ~/dev/core/dev-blueprints
```

**2. カタログと共有資産を同期する（任意）**

```sh
python3 -m studio --publish    # catalog.json から irom-catalog.json を生成
./scripts/sync-assets          # skills/ を Claude Code / Codex / agy へリンク同期
```

**3. 起動する**

```sh
python3 -m studio
```

`http://127.0.0.1:8320` を開きます（終了は `Ctrl+C`）。通常起動はローカル専用・認証なしです。

## 主な機能

- **テーマ管理**: 組織ごとの配色（ライト・ダーク各 9 色＋角丸）を編集し、対象リポジトリの `irom-theme.css`・`.irom.json` へ差分確認付きで反映／「前のテーマに戻す」で復元できます（手編集された CSS は上書きしません）。個人組織の既定テーマは **墨（`ink`・完全白黒: Light `#ffffff`/`#111111`, Dark `#0a0a0a`/`#ffffff`, 角丸 `4px`）** です。
- **プロジェクトテンプレート配布**: Web（React/TS/Vite/Tailwind + FastAPI/SQLite）・CLI（Python）・ドキュメント（設計・レビュー規約）の 3 種を `irom-catalog.json` にまとめ、**Workspace** の「新しいプロジェクト」から生成・版管理できます。
- **共通部品と設計基準**: [設計基準書](design/DESIGN-SYSTEM.md)・[共通 CSS](design/irom-ui.css)・[設計テスト規約](design/IROM.md) を `./scripts/sync-ui` で全アプリへ一括配布します。
- **共有資産（Skills / Prompts / Typst）**: 「資産」タブで一覧表示。`skills/` は `./scripts/sync-assets` で各エージェント CLI へ同期し、`prompts/`（4 種）・`typst/`（3 種）は **Workspace** の読み取り専用 API から自動参照されます。
- **パスキー認証ゲートウェイ＆隔離ビルド**: `gateway.py` で各アプリに Tailscale 本人確認＋WebAuthn パスキー認証を前置きし、`scripts/prepare-web` / `scripts/release-web` で稼働中サーバーを止めずにフロントエンドを隔離ビルド・反映できます。

## コマンド・設定

### コマンド一覧

| 用途 | コマンド |
|---|---|
| ローカル GUI 起動（既定 `127.0.0.1:8320`） | `python3 -m studio [--port 8321]` |
| 配布カタログ `irom-catalog.json` 再生成 | `python3 -m studio --publish` |
| 既存プロジェクトをテーマ管理へ登録 | `python3 -m studio.register core/<name> <adapter> --org personal --theme ink` |
| 共通 UI CSS・規約の差分確認／反映 | `./scripts/sync-ui` / `./scripts/sync-ui --apply` |
| 共有 Skills のシンボリックリンク確認／同期 | `./scripts/sync-assets --dry-run` / `./scripts/sync-assets` |
| Web アプリの隔離ビルド確認 | `./scripts/prepare-web omni-llm-workspace\|self-management\|YourFeed` |
| 隔離ビルド後に `web/dist` 反映＆再起動 | `./scripts/release-web <app> --apply` |
| パスキーゲートウェイの初期トークン作成 | `.venv-gateway/bin/python -B gateway.py configure <service>` |
| パスキー登録リンク発行（PC・スマホ追加） | `.venv-gateway/bin/python -B gateway.py link <service>` |
| パスキー全失効（要ゲートウェイ再起動） | `.venv-gateway/bin/python -B gateway.py revoke-all <service>` |

> 対応アダプタ: `web` / `feed`（`web/src`）、`library` / `tutor`（`src/app`）、`event` / `portfolio`（`css`）、`studio`（`ui`）、`study`（`app/public`）。

### 環境変数・設定

| 項目 | 既定値 | 説明 |
|---|---|---|
| `IROM_DEV_DIR` | 親の `dev/` | 走査対象ルート（`.omni-group` を持つ階層グループに対応、名前に `prizm` を含む既存フォルダは除外） |
| `STUDIO_PROXY_TOKEN` | 未設定 | パスキーゲートウェイ経由時の `X-Irom-Token` 検証トークン |
| `catalog.json` | リポジトリ直下 | 組織（個人 / KMC / Prizm）・テーマ・テンプレートの正本 |

### 構成

| パス | 役割 |
|---|---|
| `studio/`・`ui/` | Blueprints の Python サーバー・カタログ処理・Web UI |
| `design/` | [DESIGN-SYSTEM.md](design/DESIGN-SYSTEM.md)・[irom-ui.css](design/irom-ui.css)・[IROM.md](design/IROM.md) |
| `skills/`・`prompts/`・`typst/` | 共有スキル 5 種・チャットプロンプト 4 種・Typst テンプレート 3 種 |
| `templates/` | 新規プロジェクト生成用のテンプレート群（`common` / `web` / `cli` / `minimal`） |
| `gateway.py`・`passkey.html` | パスキー認証ゲートウェイ本体と認証画面 |
| `docs/` | [ECOSYSTEM.md](docs/ECOSYSTEM.md)・[DEPLOY.md](docs/DEPLOY.md) |

## 運用・テスト

- **常駐・Tailscale 公開**: `irom-studio.service` と `irom-gateway@<service>.service` の構成・パスキー登録手順は [docs/DEPLOY.md](docs/DEPLOY.md) を参照してください。
- **検証コマンド**:

```sh
./scripts/check       # 標準ライブラリ 13 テスト＋UI JS 構文確認
./scripts/check --ui  # Playwright Chromium による一時コピー上のテーマ変更・復元・スマホ幅 E2E
```
