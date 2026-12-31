# MechMake 開発記録 Part 6 — `FEAT-001` 参照オブジェクト実装 ＆ GT3 中堅プロ仕様シムコクピット・振り返り

- **日付**：2026-12-31
- **対象コミット**：`380a497` 〜 `b70bbb9`（Part 5 完了 `0f480ca` の `origin/main` プッシュ以降）
- **到達点**：机上コンベヤとは全く異なる「人間中心の大型エルゴノミクス構造」として **GT3 中堅プロ仕様シムレーシング・コクピット（4080/4040 ＋ 独立跨ぎ式 27"×3 トリプルモニタースタンド）** に挑戦。最優先要望 **`FEAT-001`（`reference=True`）** をエンジン本体へ実装し、4080 重荷重系 BOM 10 品目・GT3 参照機器 5 品目・着座ドライビング姿勢マネキンを追加した上で、LHD/RHD 両対応・172cm 着座ドライバー込み干渉 **`0.00 mm³` PASS**・純粋リグ発注 BOM 自動分離までを完遂した（`make check`：**57 tests PASS / カタログ 59 品目**）。

---

## 1. `FEAT-001`（参照オブジェクト `reference=True`）の本体実装

人間マネキン・市販ハンコン・フルバケットシート・モニター等を「設計検証には必要だが発注 BOM には混ぜたくない」課題に対し、エンジン全体へ一貫した参照オブジェクト仕様を導入した（コミット `380a497`）。

- **[mechmake/assembly.py](../mechmake/assembly.py)**：
  - `AssemblyInstance.is_reference` および `add / attach / add_subassembly(..., reference=...)` を追加。
  - `compute_mass_properties()`・`to_compound()`・`export_all()`・`check_connectivity()` は既定で `include_references=False`（実製造・単体重量・連結性から除外）。
  - `check_interferences()` は既定で `include_references=True`（人間や機器との安全クリアランスを自動検証）とし、`InterferenceHit.involves_reference` フラグで構造干渉と参照クリアランス干渉を識別可能にした。
- **[mechmake/bom.py](../mechmake/bom.py)**：`BomGenerator.generate(..., include_references=False)` で参照オブジェクトおよびその `required_fasteners` を発注 BOM から自動除外。
- **[mechmake/renderer.py](../mechmake/renderer.py)**：`hide_references=True` によるフレーム単体図面出力・Legend `[ref]` 表記・ズーム図ヘッダの自動省略を追加。

---

## 2. 4080 シムリグ BOM 10 品目 ＆ GT3 参照モデル 5 品目 ＋ 着座マネキン

シムコクピットを「そのまま MISUMI 発注して組める」水準にするため、不足していた M4/M6/M8 締結品・4080 構造材・参照機器を一括追加した（コミット `7dd73c5`）。

- **新規リグ発注 BOM 品目（10 品目）**：
  - `misumi:hfs8_4080`（40×80mm 重荷重フレーム・6 面 `LinearJoint` 付き）
  - `misumi:shpt8_4080`（4080 支柱用 6mm CNC アルミガセットプレート・M8×6 ボルト/Tナット/ワッシャー自動展開）
  - `generic:triple_monitor_hinge`（4040 トリプルモニター 55° ピボットヒンジ）
  - `generic:vesa_mount_100`（VESA 100×100 → 4040 取付プレート・M4×4 自動展開）
  - `generic:leveling_foot_m8`（M8 大径 φ40mm 防振レベリング足）
  - `misumi:hfc8_4040` / `misumi:hfc8_4080`（4040 / 4080 用樹脂エンドキャップ）
  - `jis:shcs_m6`（ハンコン・ペダル・シート標準 M6 ボルト）、`jis:shcs_m4`（VESA 標準 M4 ボルト）、`jis:washer_m8`（M8 平ワッシャー）
- **新規 GT3 参照モデル（5 品目）＋ マネキン拡張**：
  - `generic:bucket_seat`（FIA 風フルバケ＋L字サイドステー）、`generic:dd_wheelbase`（15Nm DD＋φ300mm GT3 バタフライステアリング）、`generic:racing_pedals`（100kg ロードセル 3 ペダル）、`generic:sim_shifter_handbrake`（シーケンシャル＆ハンドブレーキ）、`generic:gaming_monitor`（27 インチ 16:9）
  - `generic:human_operator` へ **`pose="driving"`**（GT3 着座姿勢：ヒップ原点・背もたれ 20° 後傾・膝角 ~145°・肘角 ~105°・アイポイント Z=+705mm）を追加。

---

## 3. GT3 中堅プロ仕様シムコクピット構築・検証（`examples/gt3_sim_cockpit/build.py`）

4080 縦使いメインベース＆ステアリング支柱＋6mm ガセット＋+12° 上向きチルト DD デッキ＋12° ロードセルペダルデッキ＋両端支持シフターアーム（`drive_side="lhd" | "rhd"` 切替）＋独立跨ぎ式 27"×3（左右 55° 内振り）トリプルモニタースタンドを構築・検証した（コミット `b70bbb9`）。

### 実測検証結果
- **インスタンス数**：全 **91 点**（構造・金具 83 点 ＋ 参照オブジェクト 8 点）
- **干渉チェック**：
  - 構造単体（3,403 ペア）：**`0.00 mm³` PASS**（`0.111s`）
  - 172cm 着座ドライバー＋全搭載機器込み（4,095 ペア）：**`0.00 mm³` PASS**（LHD / RHD 両方を `tests/test_integration.py` で自動検証）
- **連結チェック**：構造 83 点が厳密に **2 つの床接地アセンブリ**（コクピット本体 50 点 ＋ 独立モニタースタンド 33 点）へ収束、浮遊パーツ 0 個
- **質量分離（`FEAT-001`）**：リグ構造単体 **`65.8 kg`**（BOM 締結品込み `67.1 kg`） ／ 搭載機器込み **`104.4 kg`**
- **純粋リグ発注 BOM**：**27 品目 / 259 点 / 概算 ¥84,784**（MISUMI ¥68,860 / GENERIC ¥14,200 / JIS ¥1,724 — ドライバー・市販機器は自動除外）
- **可視化**：6面図・`hide_references=True` によるフレーム単体 4面図・着座エルゴノミクス拡大図に加え、X（Twitter）発信用の 16:9 高解像度ヒーローアングル 3 種をレンダリング。

---

## 4. 制作時間の記録 ＆ 振り返り（次フェーズ方針）

### 実測タイムライン（`git log` 基準）
- **ゼロから MechMake エンジン構築〜57 本のテスト・コンベヤ・GT3 コクピットまで通算**：**約 4 時間 15 分**（`07:18 UTC` → `11:35 UTC`）
- **GT3 シムコクピット単体（`FEAT-001`＋BOM 10 品目＋参照モデル 5 品目＋着座姿勢＋LHD/RHD 検証）**：**約 17 分**（`11:18 UTC` → `11:35 UTC`）

### 振り返りと次フェーズへの合意
- 精密機構（机上ベルトコンベヤ）と大型エルゴノミクス構造（GT3 コクピット）という性格の異なる 2 系統を、同じコード駆動エンジンで「干渉ゼロ・浮遊ゼロ・発注 BOM 完備」まで回し切れることを実証できた。
- 一方で、ここから先は画面上のデジタル検証だけでなく **「フェーズごとに小さく発注・3DP 印刷・実物組み立てを行い、実測公差や DFMA（工具アクセス・配線・剛性）知見をカタログとエンジンへ還元する実物検証ループ」** を回すことが最大の鍵となる方針を確認した。
  - 実物 Phase 1：数千円規模の小型 2020＋608ZZ＋3DP ピロー＋手持ち基板治具で実測公差・発注フローを確立
  - 実物 Phase 2：実測公差を反映した机上ベルトコンベヤの実機稼働
  - 実物 Phase 3：GT3 コクピット等の大物・実用プロジェクトへ展開

---

## 5. コミット一覧（Part 6）

| コミット | 内容 |
|---|---|
| `380a497` | `FEAT-001` 参照オブジェクト（`reference=True`）実装 ＆ レンダラーヘッダ自動省略 |
| `7dd73c5` | 4080 シムリグ BOM 10 品目 ＋ GT3 参照機器 5 品目 ＋ `human_operator` 着座姿勢追加 |
| `b70bbb9` | GT3 中堅プロ仕様シムコクピット（独立 27"×3 トリプルモニター付き）＋ LHD/RHD 統合テスト追加 |

---

## 6. Part 6 完了時点のスナップショット
- **テスト**：`make format && make check`（`ruff check` 0 エラー、**57 passed in 53.36s**、93 ファイルフォーマット準拠）
- **カタログ**：**59 品目**（`parametric`: 29、`step`: 6、`custom_3dp`: 14、`bom_only`: 10）
- **サンプル**：**13 ビルド**（`mvp_frame_rig` ＋ `stress_01`〜`stress_10` ＋ `desktop_conveyor` ＋ `gt3_sim_cockpit`）
- **課題ステータス**：既知バグ **0 Open（14 / 14 Fixed）**、機能要望 **12 件中 1 件完了（`FEAT-001` Done、残 11 件）**
