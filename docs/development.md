# 開発環境ガイド（Docker 基盤 ＆ ローカル両立）

MechMake は **「中身は標準の純 Python パッケージ、公式実行環境として Docker を同梱する」** 構成を採用しています。
外部のローカル専用ブリッジやホスト側への `build123d` インストールを必須とせず、誰でも `git clone` 後に同じ環境でビルド・テストを再現できます。

命名・テスト・CAD 実装・Git 運用などの開発規約については [docs/development_rules.md](development_rules.md) もあわせて参照してください。

---

## 1. クイックスタート（Docker 推奨）

前提：Docker Engine および Docker Compose（v2+）が利用可能であること。

```bash
# 初回のみイメージをビルド（Python 3.12 + build123d + OCCT依存 + pytest/ruff）
make build

# lint + テストを一括実行
make check
```

`make` を使わずに `docker compose` を直接叩く場合：

```bash
docker compose build
docker compose run --rm mechmake pytest -v
docker compose run --rm mechmake ruff check .
```

### 主な `Makefile` コマンド

| コマンド | 内容 |
|---|---|
| `make build` | `mechmake:dev` イメージをビルド |
| `make test` | コンテナ内で `pytest` を実行 |
| `make lint` | コンテナ内で `ruff check .` を実行 |
| `make format` | コンテナ内で `ruff format .` を実行 |
| `make check` | `make lint` と `make test` を連続実行 |
| `make shell` | コンテナ内の `bash` を起動 |

---

## 2. 日常開発との両立（なぜ快適か）

1. **ソース編集でイメージ再ビルド不要**
   - `compose.yaml` がリポジトリ直下を `/workspace` へバインドマウントし、`PYTHONPATH=/workspace` でロードするため、`mechmake/`・`catalog/`・`tests/` の編集は即座にコンテナ内へ反映されます。
   - イメージの再ビルド（`make build`）が必要なのは、`Dockerfile` または `pyproject.toml` の依存パッケージを変更したときだけです。
2. **ホスト側のファイル所有権を汚さない**
   - `Makefile` はホストの `UID` / `GID`（`id -u` / `id -g`）を `compose.yaml` へ自動引き渡しします（直接 `docker compose` を使う場合のデフォルトは `1000:1000`）。
   - `HOME` / `XDG_CACHE_HOME` / `MPLCONFIGDIR` / `RUFF_CACHE_DIR` はコンテナ内の `/tmp` 配下へ向けているため、任意の非 root ユーザーでも権限エラーが起きず、`outputs/` や `.pytest_cache/` が `root` 所有になりません。
3. **CI / スタンドアロン実行にも対応**
   - `Dockerfile` 末尾でリポジトリ全体をコピーしているため、バインドマウントなしの単体実行（GitHub Actions 等）でもそのまま動作します。

---

## 3. OCCT シングルスレッドパッチ（WSL2 / Docker 安定化）

Linux コンテナ（特に WSL2 Docker）環境では、`build123d` 内部の OCCT Boolean 演算が `SetRunParallel(True)` を呼ぶことでデッドロックする場合があります。

- `import mechmake` 時に [`mechmake/_occt_patch.py`](../mechmake/_occt_patch.py) が自動実行され、検出したバックエンド（`build123d >= 0.15` の `nanocct` または `0.14.x` の `OCP`）に対して `SetRunParallel(False)` を強制します。
- プロセス終了時に `atexit` で元の属性を復元するため、`nanobind` の参照リーク警告も発生しません。
- OCCT が未導入のホスト側 Python から `import mechmake` した場合もエラーにならず安全にスキップされます。
- ベンチマーク等で一時的に無効化したい場合は環境変数 `MECHMAKE_DISABLE_OCCT_PATCH=1` を設定してください。

---

## 4. ローカル作業ディレクトリ（すべて `.gitignore` 対象）

| パス | 用途 |
|---|---|
| `cache/step/<namespace>/<slug>/<file>` | 公式 STEP の正規キャッシュ配置先（`direct_url` 自動保存先・手動配置先） |
| `local_catalog/` | 案件固有や非公開の `part.yaml` ＋ ローカル STEP オーバーレイ（`catalog/` より優先） |
| `cache/samples/` | `inspect_step()` による新レシピ検証用の生 STEP 一時置き場 |
| `outputs/` | ビルド成果物（STEP / GLB / 3DP STL / BOM / 4面図 PNG）の出力先 |

---

## 5. ローカル Python 環境で開発する場合（Docker 不使用）

すでにローカルに Python 3.10〜3.12 と `build123d` 実行環境がある場合は、通常の Python パッケージとしてそのままインストールできます。

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest -v
ruff check .
```
