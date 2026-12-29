# 本番への反映・パスキー認証ゲートウェイ・クリーンアップ手順

全体構想と認証方針は [ECOSYSTEM.md](./ECOSYSTEM.md) を参照してください。

## 認証方針のまとめ

| サービス | モード | アプリ本体 | ゲートウェイ | Tailscale Serve | 認証ルール |
| --- | --- | --- | --- | --- | --- |
| `omni-llm-workspace` | 内蔵 WebAuthn | `127.0.0.1:8300` | — | `:10000` | パスキー必須（アプリ内蔵） |
| `journal` (`self-management`) | `private` | `127.0.0.1:8310` | `127.0.0.1:18310` | `:10001` | Tailscale 本人 + パスキー必須 + `JOURNAL_PROXY_TOKEN` |
| `studio` (`dev-blueprints`) | `private` | `127.0.0.1:8321` | `127.0.0.1:18321` | `:10002` | Tailscale 本人 + パスキー必須 + `STUDIO_PROXY_TOKEN` |
| `study` (`study-hub`) | `private` | `127.0.0.1:4173` | `127.0.0.1:14173` | `:8443` | Tailscale 本人 + パスキー必須 + `STUDY_PROXY_TOKEN` |
| `feed` (`YourFeed`) | `private` | `127.0.0.1:8000` | `127.0.0.1:18000` | `:443` | Tailscale 本人 + パスキー必須 + `FEED_PROXY_TOKEN` |
| `preview` (開発プレビュー) | `private` | `127.0.0.1:3010` | `127.0.0.1:13010` | `:3444` | Tailscale 本人 + パスキー必須 |
| `portfolio` (`irom-portfolio`) | `public-admin` | `127.0.0.1:3000` | `127.0.0.1:13000` | `:3443`（公開ドメイン可） | **閲覧（`GET`/`HEAD`）は認証不要**、`/admin`・`/api/admin/*`・更新系は**パスキー必須** + `PORTFOLIO_PROXY_TOKEN` |

---

## 1. パスキー認証ゲートウェイの初期構築

ゲートウェイ専用の仮想環境を作成し、各サービス用の共有トークン（`~/.config/irom/<service>.env`）を発行します。

```sh
cd ~/dev/core/dev-blueprints
uv venv .venv-gateway --python 3.12 &&
uv pip install --python .venv-gateway/bin/python -r gateway-requirements.txt

# 各サービスの秘密トークンを生成（既存ファイルは上書きしません）
for svc in journal studio study preview feed portfolio; do
  .venv-gateway/bin/python -B gateway.py configure "$svc"
done
```

> 公開ポートフォリオを外部 HTTPS ドメインで配信する場合は、`portfolio` だけ `--public-origin` を指定して構成します（`PORTFOLIO_PUBLIC_ORIGIN` が `.env` に記録され、閲覧は誰でも認証不要・管理画面はオーナーのパスキー必須になります）。
>
> ```sh
> .venv-gateway/bin/python -B gateway.py configure portfolio --public-origin https://portfolio.example.com
> ```

---

## 2. 手帳・Omni・Studio・学習管理の反映とゲートウェイ常駐

### 2.1 手帳と Omni のビルド反映

手帳の編集を保存し、Omni の実行が終わるまで待ちます。Omni 内の端末は再起動時に切断されるため、サーバーの通常の端末か SSH から実行します。

```sh
cd ~/dev/core/dev-blueprints
./scripts/release-web self-management --apply &&
./scripts/release-web omni-llm-workspace --apply
```

- `--apply` を外すとビルドだけを試せます。
- 前の `web/dist` と手帳の SQLite は `~/.local/state/irom-backups/<アプリ名>/<時刻と識別子>/` に退避されます。

### 2.2 systemd ユニットの配置とトークン有効化

```sh
cd ~/dev/core/dev-blueprints
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"

install -Dm644 deploy/systemd/irom-gateway@.service ~/.config/systemd/user/irom-gateway@.service &&
install -Dm644 deploy/systemd/irom-studio.service ~/.config/systemd/user/irom-studio.service &&
install -Dm644 ../self-management/deploy/systemd/self-management.service ~/.config/systemd/user/self-management.service &&
systemctl --user daemon-reload
```

`study-hub`（`inshi-app.service`、`STUDY_DATA_DIR=%h/data/study-hub`）と `YourFeed`（`yourfeed-web.service`）も直アクセスを禁止するため、各ユニットの `[Service]` に `EnvironmentFile` を追加します（drop-in で設定すると既存ユニットを上書きせずに済みます）。

```sh
mkdir -p ~/.config/systemd/user/inshi-app.service.d ~/.config/systemd/user/yourfeed-web.service.d
cat <<'EOF' > ~/.config/systemd/user/inshi-app.service.d/passkey.conf
[Service]
EnvironmentFile=%h/.config/irom/study.env
Environment=REQUIRE_PROXY_TOKEN=1
EOF
cat <<'EOF' > ~/.config/systemd/user/yourfeed-web.service.d/passkey.conf
[Service]
EnvironmentFile=%h/.config/irom/feed.env
Environment=REQUIRE_PROXY_TOKEN=1
EOF
systemctl --user daemon-reload
```

アプリ本体とゲートウェイを起動します。

```sh
systemctl --user enable --now \
  self-management.service \
  irom-studio.service \
  inshi-app.service \
  irom-gateway@journal.service \
  irom-gateway@studio.service \
  irom-gateway@study.service \
  irom-gateway@preview.service \
  irom-gateway@portfolio.service

systemctl --user restart self-management.service irom-studio.service inshi-app.service
```

### 2.3 Tailscale Serve をゲートウェイ経由へ切り替え

作業アプリの Tailscale Serve の転送先を、アプリ直結からゲートウェイの待受ポートへ切り替えます（権限が必要な場合は各 `tailscale serve` 行に `sudo` を付けます）。

```sh
tailscale serve --bg --https=10001 http://127.0.0.1:18310 &&
tailscale serve --bg --https=10002 http://127.0.0.1:18321 &&
tailscale serve --bg --https=8443  http://127.0.0.1:14173 &&
tailscale serve --bg --https=3443  http://127.0.0.1:13000 &&
tailscale serve --bg --https=3444  http://127.0.0.1:13010 &&
tailscale serve status
```

`YourFeed` を再稼働する場合は `irom-gateway@feed.service` を有効化し、`:443` を `http://127.0.0.1:18000` へ向けます。

### 2.4 初回パスキー登録リンクの発行

サービスごとにワンタイム登録リンク（10分間有効）を発行し、MacBook Air / Pixel 7a のブラウザで開いてパスキーを登録します。

```sh
cd ~/dev/core/dev-blueprints
.venv-gateway/bin/python -B gateway.py link journal
.venv-gateway/bin/python -B gateway.py link studio
.venv-gateway/bin/python -B gateway.py link study
.venv-gateway/bin/python -B gateway.py link portfolio
```

- 端末を紛失した場合は `.venv-gateway/bin/python -B gateway.py revoke-all <service>` を実行し、`systemctl --user restart irom-gateway@<service>` で既存セッションを即時破棄します。
- `journal` と `study` ではログイン後に `/_passkey/files` から `~/data/<app>/references/` 配下の参考資料を安全に閲覧できます。

---

## 3. Phase 1 クリーンアップ手順（Obsidian 廃止・旧 PostgreSQL 停止・完了済み記録）

企画書 Phase 1 の残作業を安全に実施する手順です。内容を確認してから実行してください。

### 3.1 `vault-sync.sh` の cron 削除

```sh
crontab -l
crontab -l | grep -v 'vault-sync.sh' | crontab -
crontab -l
```

### 3.2 Samba の `[obsidian]` 共有削除と確認

```sh
sudo cp /etc/samba/smb.conf /etc/samba/smb.conf.bak.$(date +%Y%m%d)
# /etc/samba/smb.conf から [obsidian] セクションを削除した後:
testparm -s && sudo systemctl reload smbd
```

### 3.3 `/tmp` 配下の旧 MyFeed 用一時 PostgreSQL（`:55432`）の停止

```sh
pg_ctl -D /tmp/claude-1001/-home-agent-dev-MyFeed/818d74cb-953a-4710-81bc-5b66854ace27/scratchpad/pgdata stop -m fast
# 停止確認
ps -ef | grep 55432 | grep -v grep
```

---

## 4. その他のアプリ

| 対象 | 反映方法 |
| --- | --- |
| `YourFeed` | systemd 運用なら `./scripts/release-web YourFeed --apply`、さらに `irom-gateway@feed.service` 経由で公開します。Compose 運用なら `docker compose up -d --build --no-deps web`。 |
| `learning-database` | Vercel 運用なら変更を含む版をプレビューし、本番へデプロイします。 |
| `math-tutor` | VPS 版ではリリース用ディレクトリで `npm ci && npm run build` を行い、`/opt/math-tutor` へ切り替えて `sudo systemctl restart math-tutor-web` を実行します。 |
