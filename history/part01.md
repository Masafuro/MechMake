# MechMake 開発記録 Part 1 — 自己完結 Docker 基盤・コアローダー・実在 STEP 検証

- **日付**：2026-12-31
- **対象コミット**：`6c8da07`（初期リポジトリ）〜 `a561f58`
- **到達点**：完全自己完結の Docker + `build123d` 開発基盤、座標系・STEP 非破壊正規化仕様、統一ローダー（`load_part`）＆検査ツール（`inspect_step`）、実在メーカー公式 STEP 7点による実データ検証および 4面図レンダリング実証まで完了（`make check`: **22 tests PASS / ruff 準拠**）。

---

## 1. 背景と主な設計判断の経緯

### 1.1 ローカル専用ブリッジ非依存の「完全自己完結 Docker 基盤」へ
- 当初、開発環境には既存の `build123d-mcp`（Docker）ブリッジが存在したが、他ユーザーがリポジトリを `git clone` しても同じ環境が再現できない点が課題だった。
- そこで **「中身は標準の純 Python パッケージ（`mechmake/`）、公式の実行・開発基盤として `Dockerfile` / `compose.yaml` / `Makefile` を同梱する」** 方針に確定。
- 結果として以下を両立できた：
  - ホスト側の Python 環境を汚さず、誰でも `make build` → `make check` だけで再現可能。
  - ソース編集は `/workspace` バインドマウントにより **イメージ再ビルド不要で即反映**。
  - `UID:GID` 引き渡し＋キャッシュ類の `/tmp` 退避により、`.pytest_cache/` や出力ファイルが `root` 所有にならない。
  - OCCT 未導入のホスト側 Python から `import mechmake` しても安全にスキップされ、ローカル `pip install -e ".[dev]"` 環境とも両立。

### 1.2 「まず基盤と実データ」で進める段階的アプローチ
- いきなり全カタログやアセンブリ全体へ進まず、**Phase 0（Docker + `build123d` + 開発両立）→ 仕様・スキーマ整理 → コアローダー前半 → 実在メーカー STEP による実戦検証 → 仕様へのフィードバック**という順で進めた。
- 結果的に、`assembly.py` / `bom.py` / `renderer.py` を書く前に実データ起因の致命的なボトルネックとスキーマ不足をすべて先回りで潰すことができた。

### 1.3 生 STEP 非破壊正規化（`source.transform`）＋ 検査ツール（`inspect_step`）
- メーカー公式 STEP（ミスミ・タカチ・ROBOTIS 等）は再配布禁止のものが多く、各ユーザーが公式からダウンロードした **生（Raw）STEP をそのままローカル配置する** 運用が前提となる。
- もしローカルの STEP ファイルを変換ツールで書き換える方式にすると、別ユーザーが公式から再取得した際に座標がズレ、SHA-256 検証も壊れる。
- そのため、**生 STEP は一切改変せず、`part.yaml` の `source.transform`（`scale` → `rotation_deg` → `anchor` → `offset_mm`）で読み込み時に非破壊正規化する**設計を採用した。
- 原点ルールも「左下手前（`min_corner`）」一択ではなく、カテゴリ別規約（基板・筐体は `min_corner`、モーター・サーボ・ベアリング等は `bottom_center` 等の軸基準）を [docs/conventions.md](../docs/conventions.md) として明文化した。

---

## 2. コミット履歴と実施内容

| コミット | 内容 | 主な成果物 |
|---|---|---|
| `6c8da07` | 初期リポジトリ構成 | [README.md](../README.md), [docs/concept.md](../docs/concept.md), [mechmake/schemas/part.schema.json](../mechmake/schemas/part.schema.json)（初期は `schema/`） |
| `69c381a` | **Phase 0**：自己完結 Docker 基盤 ＆ OCCT パッチ | [Dockerfile](../Dockerfile), [compose.yaml](../compose.yaml), [Makefile](../Makefile), [docs/development.md](../docs/development.md), [mechmake/_occt_patch.py](../mechmake/_occt_patch.py), [tests/test_environment.py](../tests/test_environment.py) |
| `6d9ce05` | 仕様・スキーマ・バージョン整理 | [pyproject.toml](../pyproject.toml)（`build123d>=0.14.0,<0.16`）, [mechmake/schemas/part.schema.json](../mechmake/schemas/part.schema.json)（`source.transform`, `fallback.anchor`, `bom_only`, `required_fasteners[].params`）, [docs/conventions.md](../docs/conventions.md), [tests/test_schema.py](../tests/test_schema.py) |
| `6aa0c5b` | **Phase 1A**：コアローダー ＆ STEP 正規化・検査エンジン | [mechmake/spec.py](../mechmake/spec.py), [mechmake/registry.py](../mechmake/registry.py), [mechmake/transform.py](../mechmake/transform.py), [mechmake/inspector.py](../mechmake/inspector.py)（初期は `inspect.py`）, [mechmake/loader.py](../mechmake/loader.py) |
| `5858b8f` | 実点検・実データに基づくコア強化 | `part_number` 整数 float 正規化（`100.0`→`100`）、デフォルトレジストリ＆`model.py` キャッシュ（`sys.modules` 登録）、`direct_url` の HTTP(S) 限定＋タイムアウト保護、`inspect_step` への子要素別 BBox 追加 |
| `a561f58` | 実 STEP 検証ノウハウの仕様・実装反映 | ZIP 配布 STEP 対応（`source.fetch.archive_member`）、コネクタ突出・2段階ビルド・識別色ポリシーの明文化、`numpy`/`pillow` の明示依存追加、ローカル HTTP ZIP 展開テスト追加 |

---

## 3. 技術的発見・ハマりどころと解決策

### 3.1 `build123d 0.15.0` の OCCT バックエンド移行（`OCP` → `nanocct`）
- **発見**：Docker ビルド時に最新 `build123d 0.15.0` が導入され、OCCT バインディングが `OCP`（pybind11）から `nanocct`（`nanobind`）へ移行していた。一方、`build123d` 内部では引き続き `SetRunParallel(True)` を呼んでいた。
- **落とし穴**：`nanobind` のクラス属性を単純にモンキーパッチすると、Python 終了時に `nanobind: leaked 8 types!` 等の参照リーク警告が出た。
- **解決**：[mechmake/_occt_patch.py](../mechmake/_occt_patch.py) を `nanocct` / `OCP` 両対応とし、`atexit` で元のメソッドを復元する設計にすることで、**WSL2 Docker での Boolean デッドロック回避と終了時リーク警告ゼロ**を両立した。また `pyproject.toml` に上限レンジ `<0.16` を設定した。

### 3.2 `Joint.attach()` の実 API と正規化変換の保持
- **発見**：`attach` はトップレベル関数ではなく `parent.joints[...].attach(child.joints[...])` のメソッド API であり、非推奨警告なしで動作することを確認。
- **配慮**：`Joint.attach()` は子パーツ外側の `.location` を上書きするため、[mechmake/transform.py](../mechmake/transform.py) で正規化済みジオメトリを単位変換の `Compound(children=[...])` で内包し、`attach()` 後も正規化変換が絶対に消えないことをテストで保証した。

### 3.3 `part_number` の float 表記ゆれによる BOM 分裂リスク
- **発見**：`default_params` が `length: 100.0` で呼び出し側が `length=100` だと、`HFS5-2020-100.0` と `HFS5-2020-100` に分裂し、BOM 集計で同一部品が別行になるリスクを発見。
- **解決**：`PartSpec.resolve_part_number()` で整数値相当の float を `int` へ正規化してからフォーマットするように修正した。

---

## 4. 実在メーカー公式 STEP 7点での検証結果

テスト用の人工直方体 STEP だけでなく、公開されている公式 STEP 7点（計 7.4 MB、すべて `.gitignore` 対象の `cache/samples/` に一時配置）を実測検証した。

### 4.1 検証に使用した実 STEP サンプル（7点）
1. `adafruit_1143_micro_servo.step`（134 KB / 6 solids / 100 faces）— マイクロサーボ
2. `adafruit_1221_2020_extrusion.step`（153 KB / 1 solid / 107 faces）— 2020 アルミフレーム（100mm）
3. `adafruit_2423_pitft_28.step`（155 KB / 2 solids / 116 faces）— 2.8" LCD ディスプレイ
4. `adafruit_324_nema17.step`（1.2 MB / 5 solids / 278 faces）— NEMA-17 ステッピングモーター
5. `adafruit_3777_tt_motor.step`（111 KB / 8 solids / 89 faces）— TT ギヤードモーター
6. `adafruit_3857_feather_m4.step`（2.9 MB / 80 solids / 2,296 faces）— Feather M4 Express 基板
7. `m5stack_stamp_s3.step`（2.8 MB / 29 solids / 1,276 faces）— M5Stack 公式 Stamp-S3 基板

### 4.2 5パーツ統合アセンブリ（121ソリッド・3,800面超）の実測値

上記のうち 5点（2020フレーム・NEMA-17・マイクロサーボ・Feather M4・Stamp-S3）を1枚のベースプレート（`160×100×5 mm`）に `load_part()` ＋ `source.transform` ＋ `Joint.attach()` で組み込み、Proxy モードと実 STEP モードを比較した：

| 指標 | Proxy モード | 実 STEP モード（5点・121ソリッド） |
|---|---:|---:|
| ロード＋正規化＋`attach()` | **0.01 秒** | 5.65 秒 |
| 総当たり干渉チェック（素朴実装時） | **0.00 秒** | 5.17 秒（※後述の O(N²) `optimal=True` 起因） |
| STEP + GLB 全体書き出し | **0.02 秒**（110KB / 24KB） | 10.69 秒（16.4MB / 14.9MB） |
| 4面図 PNG レンダリング（1280×1096） | **0.16 秒**（32 KB） | 35.09 秒（53 KB、※試作 Python ループ） |
| `inspect_step` Proxy 整合誤差 | — | **全5点 PASS（最大誤差 `0.0000〜0.0004 mm`）** |

### 4.3 実データ検証で得られた最大の知見（6点）

1. **メーカー STEP の座標系カオスを実測で確認**
   - 2020 フレームは `+X` 軸向き（`rotation_deg: [0, -90, 0]` で `+Z` へ矯正）、NEMA-17 はシャフトが `+Y` 軸向き（`[90, 0, 0]` で `+Z` へ矯正）、PiTFT は `Y` が負側、M5Stack Stamp-S3 は非対称 KiCad 原点。すべて `source.transform` で誤差 `0.0004 mm` 以内に完全統一できた。
2. **実基板のコネクタ突出（外形基準 vs 機能基準）**
   - `Feather M4` は Micro-USB が基板端から `0.055 mm`、`Stamp-S3` は USB-C が `1.948 mm` 突出。`inspect_step()` の **子要素（ソリッド）別 BBox** を見ることで「基板本体」と「コネクタ込み全体外形」の差を正確に把握できた。
3. **`bounding_box()` の O(N²) ＆ `optimal=True` ボトルネック**
   - B-rep 交差が 0 ペアだったにもかかわらず、素朴な粗判定ループだけで 5.17 秒を要した。原因は `build123d` の `bounding_box()` が既定で `optimal=True`（厳密曲面計算）であり、ペアごとに重複計算していたため。
   - **指針**：`assembly.py` では **O(N) で最初に1回だけ `bounding_box(optimal=False)` を事前計算**して粗判定する仕様に確定。
4. **2段階ビルド（Proxy 高速反復 → 実 STEP 最終検証）の有効性を数値で実証**
   - Proxy モードは **0.03 秒**（実 STEP の約 350 倍高速）で誤差 `0.0004 mm` 以内の同一配置を再現できるため、AI 設計反復は Proxy／軽量出力で回し、仕上げに実 STEP フル検証＋GLB deflection 制御を行う2段階運用を正式採用。
5. **公式 ZIP 配布への対応（`archive_member`）**
   - Raspberry Pi・ROBOTIS・タカチ等は `.zip` 内に `.step` を同梱する配布形態が多いため、`source.fetch.archive_member` を仕様・実装・テストまで追加。
6. **追加依存ゼロでの高品質4面図 PNG レンダリング実証**
   - コンテナに既に同梱される `numpy` + `Pillow`（＋`fonts-ipafont-gothic`）だけで、GPU / OpenGL / VTK 一切不要の **Zバッファ＋フラット陰影＋輪郭・稜線抽出＋凡例付き4面図 PNG（53 KB）** を描画できることを実証した（本実装ではプレビュー用テッセレーション調整と微小ポリゴン間引きにより 1〜2 秒級へ高速化予定）。

---

## 5. 現時点の状態と Part 2 の予定

### 現在の検証ステータス
- `make check`（コンテナ内 `ruff check .` ＋ `pytest`）：**All checks passed / 22 passed in 2.49s**
- `ruff format`：**全15ファイル準拠**

### Part 2 で取り組む内容
1. **`mechmake/assembly.py`**：`MechAssembly`（`add` / `attach`、O(N) `optimal=False` 粗判定→B-rep 精密干渉チェック、Proxy/実STEP切替、総質量・重心算出、全体 STEP / deflection 制御付き GLB / 印刷姿勢適用済み 3DP 単体 STL 出力）
2. **`mechmake/bom.py`**：配置パーツ＋`required_fasteners`（`params` 展開含む）の再帰自動展開・メーカー別／カテゴリ別集計・CSV / Markdown / JSON 出力
3. **`mechmake/renderer.py`**：今回実証した `numpy` + `Pillow` 4面図レンダラの高速化＆モジュール化（`render_four_view` / 断面図オプション）
4. **MVP カタログ ＆ 縦串サンプル（`catalog/` + `examples/`）**：2020 フレーム・コーナーブラケット・独自 3DP マウント・実 STEP レシピを組み合わせた一気通貫ビルド検証
