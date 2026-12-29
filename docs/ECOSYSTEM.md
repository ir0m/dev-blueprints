# 個人開発・学習・発信エコシステム統合企画書

## 1. 企画概要・目的

自宅サーバー（`irom-desktop`）上で稼働する既存の個人開発アプリ・学習ツール群を再編し、**「プロダクト開発」「院試対策」「日々の記録・タスク管理」「発信・ポートフォリオ」**を一気通貫で回せる個人用プラットフォームを構築する。

### 基本方針
- **自作ツール完結**：Obsidian 等の外部ノートアプリは使用せず、自作の Web アプリ群で完結させる。
- **ブラウザ中心の UX**：作業は原則 MacBook Air のブラウザ（Tailscale 経由）で行い、スマートフォン（Pixel 7a）は移動中のクイックメモ・確認（PWA）に特化させる。
- **リポジトリ公開方針**：基盤・プロダクトは原則 GitHub で公開（Public）とし、アプリのソースコードと個人の実データ（`~/data/`）を分離する。`study-hub` は過去履歴に教材を含むため Private 管理とし、現行作業ツリーの教材本体は `~/data/study-hub/教材/` へ分離して運用する。
- **最優先テーマ**：**「プロダクト開発」と「院試対策」のタスク管理・進捗可視化**を軸にワークフローを最適化する。
- **認証方針（パスキー必須）**：
  - **個人の作業アプリ**（`omni-llm-workspace`、`self-management`、`study-hub`、`dev-blueprints` / `irom Studio`、`YourFeed`、開発プレビュー）は **パスキー必須**（`omni-llm-workspace` は内蔵 WebAuthn、その他は `gateway.py` 経由の WebAuthn + 共有トークン `X-Irom-Token` 検証）。
  - **公開ポートフォリオ**（`irom-portfolio`）は **閲覧は認証不要**、**管理画面・更新操作（`/admin`・`/api/admin/*`・書き込み系 API）はパスキー必須**。

---

## 2. プロジェクト構成（Core エコシステム）

個人基盤を以下の 6 リポジトリで構成する。

| リポジトリ名 | 役割・領域 | ベース資産 / 備考 |
| :--- | :--- | :--- |
| **`self-management`** | **【最優先】** タスク管理（開発×院試）、日記、気分チェックイン、気づき・SNSネタのメモ、週次計画・KPT振り返り | 現 `self-management`（FastAPI / React 19 / SQLite / PWA） |
| **`omni-llm-workspace`** | コーディング、AI 壁打ち、文書作成（Typst / Markdown）、記事・SNS投稿文の整形を行うメイン作業場 | 現 `omni-llm-workspace`（FastAPI / React 19 / SQLite） |
| **`study-hub`** | 院試対策問題集・過去問・講義ノート・教養まとめの閲覧アプリ、および PDF 生成・図作成スクリプト群 | 現 `学習管理`（Node.js + Python ツール群） |
| **`dev-blueprints`** | 共通 CSS テーマ、AI エージェントの Skills、プロンプト集、Typst テンプレート、新規プロジェクト雛形の配布基盤 | 現 `irom-dev-template` を拡張 |
| **`irom-portfolio`** | プロダクト紹介および記事（プロダクト開発記、院試・学習の記録など）を公開するポートフォリオサイト | 現 `portfolio` をリネーム・構築 |
| **`YourFeed`** | SearXNG + AI 要約によるジャンル別情報収集タイムライン（任意・余裕時に再稼働） | 現 `YourFeed`（FastAPI / React / PostgreSQL / SearXNG） |
| **`kulms-document`** | KULMS（京大 Sakai）授業資料のローカル差分同期 CLI ＋ブラウザ拡張 | `~/dev/core/kulms-document`（Python / Playwright） |

### その他リポジトリの棲み分け
- **個人プロダクト（`dev/products/`）**：`math-tutor`、`learning-database`
- **外部組織・団体（`dev/orgs/`）**：`prizm`（4大学 LINE Bot 群・監視基盤）、`kmc-knowledge-management`
- **アーカイブ・停止**：`irom-bot`（ブラウザ＋PWA で完結するため当面停止）、`obsidian`（廃止・必要データのみ退避）

---

## 3. ディレクトリ構成とコード／データ分離設計

全プロジェクトを Git 公開するにあたり、院試の過去問や個人の日記・タスクデータがリポジトリに混入しないよう、自宅サーバー上でディレクトリを明確に分離する。

```text
/home/agent/
├── dev/                          # Public リポジトリ群（ソースコードのみ）
│   ├── core/                     # 個人基盤（本企画の対象）
│   │   ├── self-management/
│   │   ├── omni-llm-workspace/
│   │   ├── study-hub/
│   │   ├── dev-blueprints/
│   │   ├── irom-portfolio/
│   │   ├── YourFeed/
│   │   └── kulms-document/
│   ├── products/                 # 公開・運用プロダクト
│   │   ├── math-tutor/
│   │   └── learning-database/
│   └── orgs/                     # 外部組織・団体案件
│       ├── prizm/
│       └── kmc-knowledge-management/
└── data/                         # Private データ群（ローカル配置 / Private 管理）
    ├── passkeys/                 # 各サービス用 WebAuthn パスキー DB
    ├── self-management/          # SQLite DB、日記・タスク・振り返りデータ
    ├── study-hub/                # 院試過去問、講義ノート（lectures/seminar）、教養まとめ
    └── drafts/                   # 記事・SNS投稿の下書き（必要に応じて）
```

- 各アプリケーションは環境変数（例：`JOURNAL_DATA_DIR=/home/agent/data/self-management`、`STUDY_DATA_DIR=/home/agent/data/study-hub`、`PORTFOLIO_DATA_DIR=/home/agent/data/portfolio`）を通じてデータディレクトリを参照する設計とする。

---

## 4. ワークフロー設計

### 4.1 端末別の役割

- **MacBook Air（メイン作業機）**：ブラウザに `self-management` / `omni-llm-workspace` / `study-hub` の 3 タブを常駐させ、開発・学習・執筆を完結させる。
- **Pixel 7a（移動中専用）**：`self-management`（PWA）のみを使用。移動中に思いついたプロダクトのアイデア、開発の気づき、SNS のアンケート案を「ひとことメモ」へ即座に投入する。
- **irom-desktop（自宅サーバー）**：全アプリの常駐ホスト（`systemd --user`）および Tailscale Serve による Tailnet 内 HTTPS 配信を担当。

### 4.2 日常〜発信の循環パイプライン

1. **Capture（収集・メモ）**
   - 移動中の気づき・プロダクト案・アンケート案 → Pixel 7a から `self-management` へ記録。
2. **Plan（タスク管理：開発 × 院試）**
   - 朝または週初めに `self-management` で `[院試]` と `[開発]` のタスクを並べて優先度を設定。
   - どちらか一方に偏らないよう、週次目標をそれぞれ 1〜2 個に絞って管理する。
3. **Execute（開発・学習）**
   - 院試対策・講義復習 → `study-hub` で演習・ノート閲覧。
   - プロダクト開発・文書作成 → `omni-llm-workspace` で実装（必要に応じて `dev-blueprints` からテンプレ・Skills を参照）。
4. **Reflect（振り返り）**
   - 毎日・毎週の終わりに `self-management` でタスク消化状況と KPT 振り返りを記録。
5. **Publish（SNS 発信・ポートフォリオ公開）**
   - `self-management` に溜まった「開発プロセス・気づき・アンケート案」や、`study-hub` での学びを `omni-llm-workspace` の AI で整形。
   - 軽い進捗・気づき・アンケートは SNS へ投稿し、まとまったプロダクト紹介や院試・開発の記事は `irom-portfolio` に Markdown として追加・公開する。

---

## 5. インフラ・Tailscale Serve ルーティング・認証計画

全作業サービスは `127.0.0.1` のみで待受け、外部公開（Funnel）は行わず **Tailscale Serve（`<host>.<tailnet>.ts.net`）** 経由で安全にアクセスする。作業アプリにはパスキー認証ゲートウェイ（`gateway.py`）を前段に置き、各アプリ本体は `X-Irom-Token` を検証する。

| サービス | 認証方針 | アプリ待受 | ゲートウェイ | Tailscale Serve URL | 状態・方針 |
| --- | --- | --- | --- | --- | --- |
| **`omni-llm-workspace`** | パスキー必須（内蔵） | `127.0.0.1:8300` | — | `https://...:10000` | 稼働中（維持） |
| **`self-management`** | パスキー必須 | `127.0.0.1:8310` | `127.0.0.1:18310` | `https://...:10001` | **新規登録**（Mac / Pixel 7a 連携用） |
| **`dev-blueprints` (Studio)** | パスキー必須 | `127.0.0.1:8321` | `127.0.0.1:18321` | `https://...:10002` | 稼働中（ゲートウェイ経由へ移行） |
| **`study-hub`** | パスキー必須 | `127.0.0.1:4173` | `127.0.0.1:14173` | `https://...:8443` | 稼働中（ゲートウェイ経由へ移行） |
| **`YourFeed`** | パスキー必須 | `127.0.0.1:8000` | `127.0.0.1:18000` | `https://...:443` | 現在停止中（必要時に再稼働） |
| **`irom-portfolio`** | **閲覧不要 / 管理パスキー必須** | `127.0.0.1:3000` | `127.0.0.1:13000` | `https://...:3443`（公開先別設定可） | 閲覧は認証なし・`/admin` と更新 API はパスキー必須 |
| **開発プレビュー用** | パスキー必須 | `127.0.0.1:3010` | `127.0.0.1:13010` | `https://...:3444` | `products` 確認用 |

---

## 6. 実行ロードマップ

### Phase 1：環境クリーンアップと導線開通（完了）

- [x] `self-management`（`:8310` -> ゲートウェイ `:18310` -> Tailscale `:10001`）および各作業アプリのパスキー認証ゲートウェイ開通
- [x] Obsidian 関連の廃止作業
  - 失敗し続けている cron（`*/15 * * * * $HOME/bin/vault-sync.sh`）の削除
  - `/etc/samba/smb.conf` から `[obsidian]` 共有設定を削除
  - `/home/agent/dev/obsidian` 内の必要データを退避後アーカイブ（`~/data/archive/obsidian` へ退避済み）
- [x] `/tmp` 配下に残存している旧 MyFeed 用一時 PostgreSQL（`:55432`）の停止

### Phase 2：ディレクトリ再編と公開準備（完了・Git リモート設定待ち）

- [x] `/home/agent/dev/{core,products,orgs}` および `/home/agent/data/` のディレクトリ作成と移行
- [x] 各リポジトリのリネーム（`study-hub` / `dev-blueprints` / `irom-portfolio`）と環境変数によるデータパス分離（`study-hub` の `教材/` も `~/data/study-hub/教材/` へ分離済み）
- [x] `systemd --user` ユニットファイルのパス更新と再起動確認、旧 MyFeed ユニット削除

### Phase 3：機能拡張とポートフォリオ立ち上げ（進行中）

- [x] `self-management` に開発・院試向けのタスクカテゴリと SNS ネタストック（気づき・アンケート案）を実装
- [x] `irom-portfolio` の最小構成（プロダクト一覧＋Markdown 記事一覧＋パスキー保護付き管理機能）を構築・稼働（Tailnet `:3443`）
- [ ] `irom-portfolio` の外部公開設定（必要時）と初期コンテンツ投入
- [ ] `dev-blueprints` に AI Skills・プロンプト・Typst テンプレートを順次集約
