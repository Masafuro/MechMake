# MechMake 開発ルール（Development Rules）

本ドキュメントは、MechMake のコードベース・カタログ・ドキュメントを一貫した品質で成長させるための開発標準ルールです。人間・AI エージェントの双方で本ルールを遵守します。

---

## 0. 基本精神（憲法）：この規則も完璧ではない

> **このルールや仕様も未完成であり、実態に合わなければ遠慮なく改訂を提案してほしい。**

ルールは開発を縛るためのものではなく、迷いを減らして品質と速度を守るための道具です。

- **黙って破らない、黙って我慢もしない**：ルールと現実が噛み合わないと感じたら、無理な回避策を積み上げる前に遠慮なく疑義・改訂案を出すこと。
- **現実・実測を優先する（Reality Wins）**：実在 STEP・実測値・実機試作で違和感が出たとき、同じ回避策が 3 回目に入ったとき、あるいはマイルストーン（`history/partNN.md`）の区切りでは、現行ルール自体を見直す。
- **合意のうえ同期改訂する**：改訂提案は「対象・事実（根拠）・変更案・影響範囲」を簡潔に共有し、オーナー承認のうえでドキュメント・スキーマ・コード・テストを揃えて更新する。

---

## 1. ディレクトリ・ファイル命名規則

### 1.1 パッケージ本体（`mechmake/`）
- **Python 標準ライブラリと同名のモジュールを作らない**。
  - 例：`inspect.py` ではなく `inspector.py`。同様に `types.py`, `io.py`, `logging.py`, `json.py`, `math.py` などの衝突名を避ける。
- **パッケージ配布時に必要なデータファイルは `mechmake/` 配下に同梱する**。
  - 例：JSON Schema は `mechmake/schemas/part.schema.json` に置き、`pyproject.toml` の `[tool.setuptools.package-data]` で wheel に含める。
- **内部専用モジュールは先頭アンダースコア**（例：`_occt_patch.py`）。公開 API は `mechmake/__init__.py` の `__all__` で明示エクスポートする。

### 1.2 カタログ（`catalog/`）
- レイヤーは 4 ディレクトリに固定する：`parametric` / `step` / `custom_3dp` / `bom_only`。
- すべてのレシピは **`part_id = "<namespace>:<slug>"` と 1対1 対応するパス**へ配置する：
  ```text
  catalog/<layer>/<namespace>/<slug>/part.yaml
  ```
- `part_id` の文字種は `^[a-z0-9_]+:[a-z0-9_\-]+$`（小文字スネークケース推奨）。
- **メーカー公式 STEP 実体（`*.step`, `*.stp`）は絶対に Git コミットしない**（`.gitignore` 対象）。ローカルキャッシュは `cache/step/<namespace>/<slug>/<file>` へ配置する。

### 1.3 テスト（`tests/`）
- 原則 **`mechmake/<module>.py` に対して `tests/test_<module>.py` を 1対1 で対応**させる。
  - 横断テストのみ機能名を許可（例：`test_environment.py`, `test_schema.py`）。
- 複数テストで再利用するヘルパー／フィクスチャは `tests/conftest.py` に集約し、テストファイル間で重複定義しない。

### 1.4 開発履歴（`history/`）＆ ドキュメント（`docs/`）
- 設計ドキュメントは `docs/` 配下に役割別で管理する（`concept.md`, `conventions.md`, `development.md`, `development_rules.md`）。
- 開発経緯・設計判断・実測記録は **`history/partNN.md`（2桁ゼロ埋め：`part01.md`, `part02.md`...）** としてマイルストーン単位で記録する。

---

## 2. Python コーディング ＆ 品質ゲート規約

1. **互換性と型**
   - Python 3.10+ 互換を維持するため、すべてのモジュール先頭に `from __future__ import annotations` を記述し、公開関数・メソッドへ型ヒントを必須とする。
   - **軽量ホスト import 互換**：`mechmake` のトップレベル import が `build123d` / OCCT 未導入環境でも失敗しないよう、`import build123d` はジオメトリ操作関数の内部（遅延 import）で行う。
2. **コミット前の必須ゲート**
   - コミット前に必ず Docker コンテナ内で以下を実行し、すべて PASS させること：
     ```bash
     make format && make check
     ```
     （`ruff format`・`ruff check`・`pytest` がエラー 0・警告 0 であること）
3. **外部依存の抑制**
   - ホスト固有の外部ブリッジや GPU / OpenGL 依存を持ち込まない。新しいサードパーティ依存を `pyproject.toml` に追加する場合は理由を明確にし、`make build` で再現確認する。

---

## 3. CAD / STEP / パフォーマンス実装の鉄則

実在メーカー STEP 検証（[history/part01.md](../history/part01.md)）から確立した実装規約です。

1. **生 STEP 非破壊の原則**
   - メーカー公式 STEP ファイルは一切加工・上書きせず、`part.yaml` の `source.transform`（`scale` → `rotation_deg` → `anchor` → `offset_mm`）で非破壊正規化する。
2. **新 STEP レシピ追加時の整合チェック**
   - 新たに `catalog/step/` レシピを追加したら、手元の実 STEP に対して `inspect_step(step_path, spec=spec)` を実行し、`proxy_comparison.within_tolerance == True` を確認する。
3. **Joint 接続 API**
   - 非推奨の `connect_to()` は使わず、必ず `parent_joint.attach(child_joint, ...)` を使用する。
   - 正規化済み STEP ジオメトリは単位変換の `Compound` で内包し、`attach()` が正規化変換を上書きしない構造を保つ。
4. **干渉チェックと BBox 計算の性能規約**
   - 干渉チェックの粗判定 BBox は **O(N) で最初に1回だけ `bounding_box(optimal=False)`** を事前計算する（ペアごとに `optimal=True` を呼ばない）。
   - B-rep 交差（`part_a & part_b`）は粗判定で重なった候補ペアにのみ実行する。
5. **2段階ビルド ＆ 軽量ビジュアル確認**
   - 設計反復は高速な Proxy モード（数十 ms）で行い、最終検証・成果物出力で実 STEP フルモード（＋ GLB テッセレーション精度制御）を回す。
   - 4面図レンダリングは追加依存ゼロ（`numpy` + `Pillow`）かつヘッドレス動作を標準とする。

---

## 4. Git 運用 ＆ ドキュメント同期規約

1. **コミット粒度とメッセージ**
   - **1コミット＝1目的**（基盤整備・仕様改訂・機能実装・リファクタリングを混ぜない）。
   - Conventional Commits 形式を使用する：`feat(scope): ...` / `fix(scope): ...` / `docs(scope): ...` / `refactor(scope): ...` / `test(scope): ...` / `chore(scope): ...`。
2. **仕様・構成変更時の同期義務**
   - ディレクトリ構成・スキーマ・公開 API を変更した場合は、**同じコミット内**で以下を同期する：
     - `README.md`（リポジトリ構成図・クイックスタート）
     - `docs/` の該当仕様ドキュメント
     - 対応する `tests/test_<module>.py`
3. **マイルストーン記録**
   - 大きな区切りごとに `history/partNN.md` を追加・更新し、設計判断の理由と実測値を残す。
4. **リモートプッシュ**
   - ユーザーの明示指示があるまで `git push` は行わない（ローカルコミット単位で積み上げる）。
