# MechMake 開発記録 Part 2 — アセンブリ・BOM・高速4面図・4層 MVP カタログ完成

- **日付**：2026-12-31
- **対象コミット**：`23d8cd2` 〜 `c659d29`
- **到達点**：命名・レイアウト整理と開発憲法策定を終え、コアエンジン後半（`assembly` / `bom` / `renderer`）と 4 層 MVP カタログ 9 品目・一気通貫 E2E サンプル（`examples/mvp_frame_rig/build.py`）を完成。実在 STEP 混在フルビルド（干渉 `0.00 mm³`・BOM 3形式・印刷姿勢適用済み 3DP STL・重心マーカー付き4面図 PNG）まで一気通貫で実証（`make check`: **38 tests PASS / ruff 準拠**）。

---

## 1. Part 2 開始前の基盤整理 ＆ 開発ルール策定

| コミット | 内容 |
|---|---|
| `23d8cd2` | `history/part01.md` 記録 |
| `9918fe5` | フォルダ・ファイル命名整理（`inspect.py` → `inspector.py`、`schema/` → `mechmake/schemas/` 同梱、`catalog/bom_only/` 追加、`tests/` のモジュール 1対1 分割、`docs/development_rules.md` 策定） |
| `7625368` | `docs/development_rules.md` 冒頭に「0. 基本精神（憲法）：この規則も完璧ではない、遠慮なく改訂提案してほしい」を追加 |

また、外部の `build123d-mcp` ブリッジを完全停止した状態で `make check` が全 PASS することを確認し、MechMake としての `build123d` 完全内製化を実証した。

---

## 2. コアエンジン後半 ＆ MVP カタログの実装（4ステップ）

| コミット | モジュール / 成果物 | 主な実装内容 |
|---|---|---|
| `3bfa18c` | [mechmake/assembly.py](../mechmake/assembly.py) ＋ [tests/test_assembly.py](../tests/test_assembly.py) | `MechAssembly`（`mode="full" \| "proxy"` 2段階ビルド、`add` / `attach`、O(N) 事前 `bounding_box(optimal=False)` 粗判定→精密 B-rep 干渉チェック、総質量・重心 CoM 算出、全体 STEP / deflection 制御 GLB / `print_orientation`＋`Z_min=0` 接地適用済み 3DP 単体 STL 書き出し） |
| `c7ca895` | [mechmake/bom.py](../mechmake/bom.py) ＋ [tests/test_bom.py](../tests/test_bom.py) | `BomGenerator` / `BomReport`（`required_fasteners` と `params` の再帰展開・循環検出・`(part_id, resolved_part_number)` マージ・メーカー別／カテゴリ別集計・概算金額・CSV / Markdown / JSON 一括出力） |
| `5da910a` | [mechmake/renderer.py](../mechmake/renderer.py) ＋ [tests/test_renderer.py](../tests/test_renderer.py) | 追加依存ゼロ（`numpy` + `Pillow`）4面図 PNG レンダラ。微小三角形（≤2×2 px）の完全ベクトル化スプラットにより実 STEP 描画を劇的に高速化し、ヘッダ寸法・総質量・重心 CoM クロスヘア・凡例を追加 |
| `c659d29` | `catalog/`（9品目）＋ [examples/mvp_frame_rig/build.py](../examples/mvp_frame_rig/build.py) ＋ [tests/test_catalog.py](../tests/test_catalog.py) | 4 層すべてを網羅する MVP カタログ整備と E2E サンプル、および全レシピの自動規約・スキーマ・ロード検査テスト |

---

## 3. MVP カタログ（全 9 品目・4 層網羅）

| レイヤー | `part_id` | 役割・特徴 |
|---|---|---|
| `parametric` | `misumi:hfs5_2020` | 2020 T溝アルミフレーム（任意 `length`、4面 `LinearJoint`＋両端 `RigidJoint`、アルミ密度から自動質量計算） |
| `parametric` | `misumi:hblfsn5` | 2020 コーナーブラケット（三角リブ＋M5穴、`HNTT5-5`×2・`SHCS-M5-10`×2 自動展開） |
| `parametric` | `jis:shcs_m5` | JIS M5 六角穴付きボルト（`length` パラメータ対応） |
| `bom_only` | `misumi:hntt5_5` | 2020 用 M5 先入れナット |
| `bom_only` | `generic:insert_m3_5` | M3 ヒートセットインサートナット |
| `step` | `adafruit:nema17_324` | 公式 `direct_url` 実 STEP ＋ `rotation_deg: [90,0,0]` ＋ `bottom_center` ＋ Proxy |
| `step` | `m5stack:stamp_s3` | 公式 `direct_url` 実 STEP ＋ `min_corner` ＋ Proxy |
| `step` | `robotis:xl430_w250` | `manual` モード実 STEP レシピ ＋ Proxy 運用サンプル |
| `custom_3dp` | `custom_3dp:nema17_2020_mount` | 2020 用 PETG NEMA-17 マウント（サポート不要 `print_orientation: [0,90,0]`、`HNTT5-5`×2・`SHCS-M5-12`×2・`INSERT-M3-5`×4 自動展開） |

---

## 4. E2E フルビルド実測結果（`examples/mvp_frame_rig/build.py --mode full`）

実 STEP（`adafruit:nema17_324` 1.2MB ＋ `m5stack:stamp_s3` 2.8MB）＋ `robotis:xl430_w250`（Proxy）＋ パラメトリック 3D パーツ群（計 7 配置インスタンス）を一気通貫ビルドした実測値：

- **全工程の所要時間**（組立＋干渉検証＋質量/重心＋BOM 3形式＋STEP＋GLB＋3DP STL＋4面図 PNG）：**10.93 秒**
- **干渉チェック**：**PASS（0.00 mm³）**（21ペア中 BBox 候補 2ペア、所要 **1.37 秒**）
- **質量・重心**：総質量 **578.3 g**（BOM 付属締結品込み **589.9 g**）、重心 **`[74.1, 20.5, 49.3] mm`**
- **自動展開 BOM**：**11 品目 / 19 点**（`HNTT5-5` ×4、`SHCS-M5-10` ×2、`SHCS-M5-12` ×2、`INSERT-M3-5` ×4 を自動展開）、概算 **¥13,588**
- **出力サイズ**：
  - `four_view.png`：**48 KB**（スマホ即確認可能）
  - `stl/motor_mount.stl`：**176 KB**（`print_orientation`＋`Z_min=0` 接地適用済み）
  - `mvp_frame_rig.glb`：**4.3 MB**（`linear_deflection=0.1` チューニング済み。既定 0.001mm 時の 15MB 級から大幅削減）
  - `mvp_frame_rig.step`：**8.1 MB**

### 今回の実物目視で見つけた小さな改善メモ（次回調整候補）
1. **4面図ヘッダのモード表示**：実 STEP と Proxy が混在するときに `[Proxy]` ではなく `[Mixed: 1 Proxy]` のように区別できるとさらに分かりやすい。
2. **BOM 内のパラメトリック締結品の質量**：`jis:shcs_m5` は `density_g_cm3` 定義のため、`required_fasteners` から展開された（3D 非配置の）ボルトは BOM 上の質量欄が `-` になる（概算質量を式または代表 `mass_g` で補う余地あり）。
3. **実物試験でのブラッシュアップ**：オーナーとの実物試験を通じて、T溝位置決めキー形状・ボルトクリアランス・4面図の表現・CLI 使い勝手を磨く。

---

## 5. 現在の検証ステータス
- `make check`：**ruff All checks passed / 38 passed in 4.59s**（全 11 テストファイル）
- `ruff format`：**全ファイル準拠**
