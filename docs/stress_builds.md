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
- **発見した課題**：`BUG-002`（混在ヘッダ表記）, `BUG-006`（`RevoluteJoint` 負角度クラッシュ）, `ENH-005`（再構築なし姿勢スイープ API）

---

### - [x] Build 03：小型ベルトコンベア／リニア駆動ユニット（NEMA-17 実 STEP ＋ 2020並列 ＋ 608ベアリング）
- **実装**：[examples/stress_03_conveyor/build.py](../examples/stress_03_conveyor/build.py)
- **実測結果**：19 配置パーツ・BOM 51 点（¥5,912）・総質量 1,078.4 g・干渉 `0.00 mm³`（171ペア / 0.06s）・新規標準部品 `generic:bearing_608` 追加・NEMA-17↔608↔ローラー同軸合わせ確認済み
- **発見した課題**：`BUG-001`, `BUG-003`, `BUG-005`, `BUG-007`（同一 3DP STL の重複書き出し）, `BUG-008`（浮遊・未支持パーツの未検出）

---

### - [x] Build 04：電装コントロールボックス（2分割 3DP 筐体 ＋ 実 STEP 基板 2 枚 ＋ PiTFT 2.8）
- **実装**：[examples/stress_04_control_box/build.py](../examples/stress_04_control_box/build.py)
- **実測結果**：5 配置パーツ（実 STEP 3 種・計 111 ソリッド）・BOM 9 点（¥11,060）・総質量 202.0 g・干渉 `0.00 mm³`（1.35s）・前面 USB-C 開口＆天面 PiTFT 窓の整合を目視確認済み
- **発見した課題**：`BUG-009`（密閉ケース内部の不可視＆`-X` 左側面ビュー不在）, `ENH-004`（`hide_parts` / 断面図）

---

### - [x] Build 05：ミニ工場セル（Build 01 + 03 + 04 の統合アセンブリ）
- **実装**：[examples/stress_05_factory_cell/build.py](../examples/stress_05_factory_cell/build.py)
- **実測結果**：39 配置パーツ（実 STEP 5 点混在）・BOM 22 品目 / 103 点（¥22,396）・総質量 2,620.1 g・初回ビルドでコンベアと制御箱の 4,567 mm³ 干渉を自動検出し修正後に `0.00 mm³` PASS（741ペア / 2.18s、総ビルド 29.2s）
- **発見した課題**：`BUG-001`, `BUG-007`, `BUG-008`, `BUG-010`（サブアセンブリ統合 API 不在＆内部ペア再検証）, `ENH-003`
