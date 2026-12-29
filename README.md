# Blueprints (`dev-blueprints`)

個人・KMC・Prizm のデザインシステム、テーマ、プロジェクトテンプレート、および共通開発資産（Skills / Prompts / Typst）を一元管理するローカル GUI・ツール群です。Python 3.12 の標準ライブラリで動きます。

## 構成と管理対象

| パス | 役割 |
|---|---|
| `catalog.json` / `irom-catalog.json` | 組織別のテーマ・プロジェクトテンプレート定義と配布カタログ |
| `design/` | [設計基準書](design/DESIGN-SYSTEM.md)・[共通 CSS](design/irom-ui.css)・[共通規約](design/IROM.md) |
| `skills/` | 共有スキル 5 種（`ui-design` / `code-review` / `typst-doc` / `article-draft` / `sns-post`） |
| `prompts/` | Workspace チャット用プロンプトテンプレート 4 種と `index.json` |
| `typst/` | Workspace Docs 用 Typst テンプレート 3 種（`report.typ` / `math-note.typ` / `slides.typ`）と `index.json` |
| `studio/` / `ui/` | Blueprints Web UI とカタログ・プロジェクト管理バックエンド |
| `gateway.py` / `passkey.html` | Tailnet / 公開アプリ向けパスキー認証ゲートウェイ |
| `docs/` | [エコシステム全体設計](docs/ECOSYSTEM.md)・[本番運用・デプロイ手順](docs/DEPLOY.md) |

## 起動

```sh
cd ~/dev/core/dev-blueprints
python3 -m studio
```

`http://127.0.0.1:8320` を開きます（終了は Ctrl+C）。通常起動は認証のないローカル専用です。別端末からのアクセスや常駐・パスキーゲートウェイ構成は [docs/DEPLOY.md](docs/DEPLOY.md) を参照してください。

## テーマ管理

1. 左上で組織を選び、「プロジェクト」から対象リポジトリを選びます。
2. 配色をクリックして共通部品のプレビューを確認します（各アプリ固有のレイアウトは維持されます）。
3. 「差分を確認」→「反映する」で対象リポジトリの `irom-theme.css` と `.irom.json` を更新します。手編集された生成 CSS は上書きしません。
4. 直前の配色は「前のテーマに戻す」で復元できます。ビルドが必要な Web アプリ（Workspace / Management など）は後述の `scripts/release-web` で再ビルド・反映してください。Blueprints は本番の再起動や Git 操作を行いません。

「テーマ」画面ではライト・ダーク各 9 色と角丸（`0 / 4 / 8 / 12 / 16 px`）を編集できます。状態色やコンテンツ固有の色は各アプリの仕様を優先します。

| 組織 | 既定テーマ | 用途 |
|---|---|---|
| 個人 | 墨（`ink`・完全白黒: Light `#ffffff`/`#111111`, Dark `#0a0a0a`/`#ffffff`, 角丸 `4px`） | `core/`・`products/` の個人アプリと新規プロジェクト |
| KMC | KMC 公式配色（主色 `#B82E6A`、副色 `#4072B3`、本文 `#2D3D61`） | KMC の新規 Web アプリ |
| Prizm | 仮の中立色 | 新規作成用の枠（既存の業務フォルダは走査対象外） |

> 組織はテンプレートを整理するための分類であり、ユーザー別のアクセス制御はありません。社内資料・部内資料や秘密情報をカタログへ登録しないでください。

## 共有資産（Skills / Prompts / Typst）

Blueprints の「資産」タブから登録済みスキル・プロンプト・Typst テンプレートの一覧と同期状態を確認できます。

- **Skills の同期**: `./scripts/sync-assets`（`--dry-run` で事前確認）で `skills/` を `~/.claude/skills`・`~/.codex/skills`・`~/.gemini/antigravity-cli/skills` へシンボリックリンク同期します。既存の実ファイル／実ディレクトリは上書きせずスキップします。
- **Prompts / Typst**: Workspace の `/api/projects/blueprints`（読み取り専用）から自動参照され、チャットのプロンプト挿入や Docs の Typst 新規作成に使えます。

## Workspace での新規プロジェクト作成

Workspace のプロジェクトルート配下に `core/dev-blueprints` として配置します（旧 `irom-dev-template` へのフォールバックも維持）。Workspace の「新しいプロジェクト」から組織・テンプレート・テーマを選んで生成できます。

| 構成 | 内容 |
|---|---|
| Web | React・TypeScript・Vite・Tailwind CSS、FastAPI、SQLite、メモの作成と一覧、API テスト |
| CLI | Python のコマンド、検証スクリプト |
| ドキュメント | README、共通指示、作業依頼、意思決定、設計・レビュー基準 |

生成時はテンプレートを展開し、選択した場合に Git を初期化します。依存の導入やコマンド実行は行いません。

## 既存プロジェクトの接続と共通部品の配布

既存アプリでは CSS の入口で同じディレクトリの `irom-theme.css`・`irom-ui.css` を順に読み込み、色を `--irom-*` 変数へ接続します。主要操作には `ir-action`、入力には `ir-field` を付けます。

```sh
python3 -m studio.register core/my-app web --org personal --theme ink
./scripts/sync-ui           # 差分確認（未反映があれば終了コード 1）
./scripts/sync-ui --apply   # 共通 CSS・規約の配布（手編集がある場合は停止）
```

対象は `dev/` 配下（`.omni-group` を持つ `core/`・`products/`・`orgs/` 等の階層グループを含む）です。アダプタ別の書き出し先は `web`/`feed` → `web/src`、`library`/`tutor` → `src/app`、`event`/`portfolio` → `css`、`studio` → `ui`、`study` → `app/public` です。

`catalog.json` やテンプレートを手動編集した場合は、UI の「カタログを再読込」または `python3 -m studio --publish` で `irom-catalog.json` を再生成します。

## Web アプリの隔離ビルド・本番反映

稼働中の本番サーバーを止めずに一時フォルダでビルドし、確認後に `web/dist` へ入れ替えるスクリプトを提供しています。

```sh
./scripts/prepare-web YourFeed                    # 隔離ビルドのみ確認
./scripts/release-web self-management --apply     # ビルド確認後に web/dist 反映＆再起動
./scripts/release-web omni-llm-workspace --apply
```

## 日々のワークフロー

1. **YourFeed** で記事を読み、気になる話題を **Management** のネタ帳へ送る。
2. **Management** でタスク・学習計画（**Study** の進捗を自動参照）・ネタ帳を管理し、**Workspace** へ作業を送る。
3. **Workspace** で **Blueprints** のプロンプト／Typst／テンプレートを活用して実装・執筆・承認し、結果を **Management** や **Portfolio** 下書きへ戻す。

## 検証

```sh
./scripts/check       # 標準ライブラリのユニットテスト（Node.js があれば UI JS 構文確認も含む）
./scripts/check --ui  # Playwright Chromium で一時コピー上のテーマ変更・復元・スマホ幅を検証
```
