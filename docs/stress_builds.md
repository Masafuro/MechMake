# MechMake バグ炙り出し制作チェックリスト（Stress Builds）

現行エンジンのまま性格の異なる 5 つの実戦モデルを制作し、Joint・干渉チェック・BOM・3DP STL・4面図レンダリング・カタログ運用のバグや使い勝手の課題を徹底的に洗い出す計画です。

見つかったバグや改善点はすべて [docs/bug_list.md](bug_list.md) に記録しています。

---

## 制作チェックリスト（全 5 案完了）

### - [x] Build 01：門型カメラ検査治具（2020フレーム閉ループ ＋ T溝スライド機構）
- **実装**：[examples/stress_01_gantry_jig/build.py](../examples/stress_01_gantry_jig/build.py)
- **実測結果**：11 配置パーツ・BOM 39 点（¥4,024）・総質量 491.7 g・干渉 `0.00 mm³`（55ペア / 0.39s）・3DP STL 2 点出力・実 STEP `M5Stack Stamp-S3` 嵌合確認済み
- **発見した課題**：`BUG-001`（Legend 肥大化）, `BUG-004`（2020 `LinearJoint` の面法線欠落）, `BUG-005`（`attach()` 回転オフセット不足）

---

### - [x] Build 02：2軸パン・チルト機構（サーボ 2 基 ＋ 3DP U字ブラケット ＋ 可動域スイープ）
- **実装**：[examples/stress_02_pan_tilt/build.py](../examples/stress_02_pan_tilt/build.py)
- **実測結果**：3 姿勢スイープ（`0°/0°`, `+45°/+35°`, `315°/-75°`）すべて干渉 `0.00 mm³`・重心移動を 4面図で確認・実 STEP `adafruit:micro_servo_1143`＋Proxy `robotis:xl430_w250` 連鎖回転確認済み
- **発見した課題**：`BUG-002`（混在ヘッダ表記）, `BUG-006`（`RevoluteJoint` 負角度クラッシュ）, `FEAT-006`（再構築なし姿勢スイープ API）

---

### - [x] Build 03：小型ベルトコンベア／リニア駆動ユニット（NEMA-17 実 STEP ＋ 2020並列 ＋ 608ベアリング）
- **実装**：[examples/stress_03_conveyor/build.py](../examples/stress_03_conveyor/build.py)
- **実測結果**：19 配置パーツ・BOM 51 点（¥5,912）・総質量 1,078.4 g・干渉 `0.00 mm³`（171ペア / 0.06s）・新規標準部品 `generic:bearing_608` 追加・NEMA-17↔608↔ローラー同軸合わせ確認済み
- **発見した課題**：`BUG-001`, `BUG-003`, `BUG-005`, `BUG-007`（同一 3DP STL の重複書き出し）, `BUG-008`（浮遊・未支持パーツの未検出）

---

### - [x] Build 04：電装コントロールボックス（2分割 3DP 筐体 ＋ 実 STEP 基板 2 枚 ＋ PiTFT 2.8）
- **実装**：[examples/stress_04_control_box/build.py](../examples/stress_04_control_box/build.py)
- **実測結果**：5 配置パーツ（実 STEP 3 種・計 111 ソリッド）・BOM 9 点（¥11,060）・総質量 202.0 g・干渉 `0.00 mm³`（1.35s）・前面 USB-C 開口＆天面 PiTFT 窓の整合を目視確認済み
- **発見した課題**：`BUG-009`（密閉ケース内部の不可視＆`-X` 左側面ビュー不在）, `FEAT-003`（`hide_parts` / 断面図）

---

### - [x] Build 05：ミニ工場セル（Build 01 + 03 + 04 の統合アセンブリ）
- **実装**：[examples/stress_05_factory_cell/build.py](../examples/stress_05_factory_cell/build.py)
- **実測結果**：39 配置パーツ（実 STEP 5 点混在）・BOM 22 品目 / 103 点（¥22,396）・総質量 2,620.1 g・初回ビルドでコンベアと制御箱の 4,567 mm³ 干渉を自動検出し修正後に `0.00 mm³` PASS（741ペア / 2.18s、総ビルド 29.2s）
- **発見した課題**：`BUG-001`, `BUG-007`, `BUG-008`, `BUG-010`（サブアセンブリ統合 API 不在＆内部ペア再検証）, `FEAT-004`

---

## 第 2 弾：大型構造・アルミ小屋・工場建立チャレンジ（Build 06 〜 10 完了）

全モデルに 170cm 軽量作業者マネキン（`generic:human_operator`：408 三角形・0.235s 描画）を添えて、1.5m〜4.0m 級の大型構造（異径 4040×2020 混在・開閉ドア・斜め筋交い・切妻屋根・極端なスケール差・工場丸ごと 1 棟）における限界とバグを洗い出しました。

### - [x] Build 06：4040 アルミ安全柵 ＆ 開閉ドア付きロボットブース（`1.5m × 1.2m × 1.8m`）
- **実装**：[examples/stress_06_safety_booth/build.py](../examples/stress_06_safety_booth/build.py)
- **実測結果**：32 配置パーツ・総質量 79.0 kg・ビルド 3.6〜3.9s（開閉 `0°閉 / 95°開` スイープ検証）・新規 4040 重荷重カタログ（`misumi:hfs8_4040`, `misumi:hblfsn8`, `misumi:hntt8_8`, `jis:shcs_m8`, `generic:panel_sheet`）を追加。内嵌めパネルと 4040 コーナーブラケットの隅部干渉（各 `512 mm³` × 3 箇所）を自動検出し、実設計での隅切り／外付け必要性と不透明パネルによる内部不可視を確認
- **発見した課題**：`BUG-012`（パラメトリック `.location` のサイレント消失）, `FEAT-001`（作業者 65kg の質量混入）, `FEAT-003`（半透明パネル描画）

### - [x] Build 07：3段自動倉庫ラック ＋ XYZ スタッカークレーン（`2.0m × 0.8m × 1.8m`）
- **実装**：[examples/stress_07_asrs_rack/build.py](../examples/stress_07_asrs_rack/build.py)
- **実測結果**：72 配置パーツ（3連×3段ラック＋貨物トート 9 箱＋XYZ クレーン＋作業者）・総質量 311.3 kg・干渉 `0.00 mm³` PASS（2,556 ペア / `0.0236s`）・総ビルド `6.88s`
- **発見した課題**：`BUG-001`（Legend 肥大化）, `BUG-012`, `BUG-013`（`311315.9 g` の生グラム表記）, `FEAT-001`（貨物トート・作業者の質量／BOM 除外）, `FEAT-010`（インスタンス単位の色オーバーライド）

### - [x] Build 08：切妻屋根 ＆ 筋交い付き「アルミフレーム小屋（作業ガレージ）」（`2.4m × 2.0m × 2.5m`）
- **実装**：[examples/stress_08_aluminum_shed/build.py](../examples/stress_08_aluminum_shed/build.py)
- **実測結果**：46 配置パーツ（45° 斜め筋交い×4・24° 切妻垂木×6・棟木・勾配屋根パネル・作業者 2 名）・BOM 13 品目 / 46 点（¥82,100）・総質量 184.2 kg・初回ビルドで棟頂部の屋根パネル同士の干渉を自動検出し修正後に `0.00 mm³` PASS（1,035 ペア / `0.0675s`）・総ビルド `6.01s`
- **発見した課題**：`BUG-013`, `FEAT-001`, `FEAT-007`（長尺定尺チェック）

### - [x] Build 09：天井クレーン付き 3.6m 生産ライン（`3.6m × 1.4m × 2.0m`）
- **実装**：[examples/stress_09_crane_line/build.py](../examples/stress_09_crane_line/build.py)
- **実測結果**：95 配置パーツ（4040 ガントリークレーン＋850mm 作業台＋Build 03 コンベア 3 連結＋Build 01 検査治具＋Build 04 制御箱＋作業者 2 名）・BOM 223 点・総質量 103.1 kg・干渉 `0.00 mm³` PASS（4,465 ペア / `0.2875s`）・総ビルド `9.20s`
- **発見した課題**：`BUG-001`, `BUG-002`, `BUG-010`, `BUG-013`, `BUG-014`（3.6m 全体図で 18mm `Stamp-S3` が約 3px に縮小）

### - [x] Build 10：【極論チャレンジ】「アルミフレーム工場建屋（小屋）丸ごと 1 棟 ＋ 内部フル生産ライン」（`4.0m × 3.0m × 2.75m`）
- **実装**：[examples/stress_10_full_factory/build.py](../examples/stress_10_full_factory/build.py)
- **実測結果**（`4GB RAM / 2CPU` 制限 Docker コンテナで検証）：
  - **屋根あり（`roof_on`）**：**203 配置パーツ**・BOM 49 品目 / 335 点（¥278,930）・総質量 **656.9 kg**・干渉 **`0.00 mm³` PASS**（20,503 ペア / `0.3753s`）・総ビルド `20.12s`・Peak RSS `448.8 MB`
  - **屋根外し（`roof_off`）**：**201 配置パーツ**・BOM 48 品目 / 333 点（¥274,530）・総質量 **563.8 kg**・干渉 **`0.00 mm³` PASS**（20,100 ペア / `0.3234s`）・総ビルド `20.11s`・Peak RSS `513.7 MB`
- **発見した課題**：`BUG-001`（Legend が 68 行・画像縦 2,916 px へ超高層化）, `BUG-002`, `BUG-010`, `BUG-013`（`656909.1 g`）, `BUG-014`（左奥の 2軸パン・チルトロボットが Top 図で 12×8 px に縮小）, `FEAT-001`（作業者 2 名＝130kg が工場重量へ混入）, `FEAT-003`（屋根外し・断面ビューの標準機能化）
