# irom Design System（設計基準書）

曖昧な形容詞（「かっこよく」「モダンに」）で UI を作らない。Apple Human Interface Guidelines を主軸に、Material Design 3・Fluent 2・IBM Carbon・Atlassian・Ant Design の実測基準を統合した単一ルールを全 `core/` アプリへ適用する。

## 1. 名称とカラー設計

- UI 表示名は **Management / Workspace / Portfolio / Study / Blueprints / YourFeed / KULMS** に統一する。
- 全アプリで `irom-theme.css`（既定: 墨・完全白黒 Light `#ffffff` / `#111111`、Dark `#0a0a0a` / `#ffffff`・角丸 `4px`）と `irom-ui.css` を読み込む。
- 色の意味を固定する：`bg`（基底面）、`surface`（パネル）、`raised`（選択・強調背景）、`border`（1px 境界）、`fg`（本文）、`muted`（補足）、`accent`（主要操作・現在地）、`accent-fg`（主色上の文字）、`secondary`（フォーカス・副強調）。
- 状態色（成功・警告・危険）は必ず文字・アイコン・形状と併用し、色だけで伝えず、本文コントラスト **4.5:1 以上（WCAG AA）** を保つ。
- Study の画面 UI は共通テーマ色を適用し、印刷（`@media print`）のみ白黒にする。

## 2. Spacing Scale（4px ベース固定・混在禁止）

使用してよい余白・ギャップは **`4 / 8 / 12 / 16 / 24 / 32 / 48 px`** のみ。

- 関連要素の内部間隔：`4px` / `8px`
- フォーム項目・カード内要素：`12px` / `16px`
- セクション間・パネル内側：`24px` / `32px`
- ページ上下の大きな区切り：`48px`

## 3. Typography Scale & Visual Hierarchy

- 本文：`16px / 1.65`（長文記事・教材は `max-width: 68ch` で折り返しやすく保つ）
- 操作・ボタン・入力：`14px / 1.4`（タッチ端末の入力は iOS ズーム防止のため `16px`）
- 補足・メタ情報：`12px / 1.4`
- セクション見出し：`18px / 1.35`（`font-weight: 650`）
- ページ見出し：`24px / 1.25`（`font-weight: 700`, `letter-spacing: -0.025em`）
- 件数・時刻・進捗率には `font-variant-numeric: tabular-nums` を必ず指定する。

## 4. Layout & Responsive Grid

- **作業・管理系（Workspace / Management / Blueprints）**：PC（`>= 768px`）は左レール `288px`＋右詳細。スマホ（`< 768px`）は下部バー（高さ `48px` 以上＋`safe-area-inset-bottom`）と一覧切替。
- **閲覧系（Portfolio / Study / YourFeed）**：読みやすさ優先のシングルカラム（PC 広い幅では右または左に目次・補助カラムを配置可）。
- 現在のタブと無関係なサイドバー要素を表示しない。
- タッチ操作対象は **`44px × 44px` 以上**（最低 `40px`、粗ポインタ時は `44px`）。

## 5. States & Motion

- すべての非同期ビューに **読み込み（スケルトン／固定高さで CLS 防止）**・**空状態（理由＋次の 1 アクション）**・**通信失敗（エラー内容＋再試行ボタン）**・**送信中 disabled** を必ず用意する。
- トランジションは `140ms ease-out` の状態変化（背景色・文字色・枠線）に限定し、`@media (prefers-reduced-motion: reduce)` で無効化する。

## 6. AI Slop 禁止規約

以下を UI・機能の両面から排除する：

- 装飾目的だけのグラデーション背景・ガラスモーフィズム・過剰な `box-shadow`
- カードの中にカードを多段ネストする構造
- 意味のない絵文字見出しや「AI が書いたような大げさなキャッチコピー」
- 実装と繋がっていない飾りボタン・ダミー統計・無関係なサイドバー要素
- 場当たり的な余白（`5px` / `10px` / `14px` / `19px` 等）やテーマ変数を無視した直書き色
