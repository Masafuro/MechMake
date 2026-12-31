# MechMake 開発記録 Part 5 — 機構的 BOM 12 品目増強 ＆ 実機レベル机上ベルトコンベヤ設計・DFMA レビュー

- **日付**：2026-12-31
- **対象コミット**：`c1eed43` 〜 `a9c22c6`（Part 4 完了 `58c775f` の `origin/main` プッシュ以降）
- **到達点**：Part 4 の全体俯瞰から「実用スイートスポットである机上機械システム（机上ベルトコンベヤ）を実機レベルで設計できるか？」に踏み込み、電装は NEMA-17 搭載＋ボックス外形に割り切って **標準機械要素カタログ 12 品目＋コンベヤ専用 3DP 部品 5 品目** を新規整備。全長 `500 × 80 mm`・GT2 1:2 減速・`±10 mm` テンショナー付きの机上ベルトコンベヤを **全 3 姿勢で干渉 `0.00 mm³`・浮遊パーツ 0 個・フル BOM 31 品目 129 点（質量欠損 0 件）** で設計・検証し、6面図＆拡大ズーム図に基づく DFMA（組立性・保守性・調達性）レビューまで到達した（`make check`：**55 tests PASS / カタログ 44 品目**）。

---

## 1. 標準機械要素（機構 BOM）カタログ 12 品目の増強

机上コンベヤだけでなく、今後の XY ステージ・直動機構・ターンテーブル全般に使い回せる標準機械要素 12 品目を 4 層カタログ規約準拠で追加した（コミット `c1eed43`）。

| グループ | 追加品目 ID | 層 | 主な仕様・特徴 |
|---|---|---|---|
| **回転伝達** | `generic:gt2_pulley` | `parametric` | `teeth` / `bore_mm` / `belt_width_mm` 可変、フランジ・`belt_center` Joint 付き、M3 イモネジ自動展開 |
| | `generic:gt2_idler` | `parametric` | ベアリング内蔵 GT2 アイドラープーリ |
| | `generic:belt_loop` | `parametric` | `center_distance_mm`・両プーリ径・幅・厚みから 2 軸接線長円ループを自動生成（GT2 / 平ベルト両対応） |
| | `generic:shaft_coupling` | `parametric` | 5mm→8mm フレキシブルアルミカップリング（M3 イモネジ×4 自動展開） |
| **軸・抜け止め** | `misumi:psfj8` | `parametric` | φ8mm SUJ2 精密リニアシャフト（`length` 可変、質量自動算出、`along_axis` `LinearJoint` 付き） |
| | `generic:shaft_collar` | `parametric` | φ8mm セットカラー（M3 イモネジ自動展開） |
| **締結品** | `jis:shcs_m3` | `parametric` | M3 六角穴付ボルト（`length` 可変、`BUG-003` 修正済みで BOM 質量自動算出） |
| | `jis:set_screw_m3` | `bom_only` | M3 イモネジ（プーリ・カラー・カップリング・ローラー用） |
| | `jis:hex_nut_m5` | `bom_only` | M5 六角ナット（テンショナー用） |
| | `jis:washer_m5` | `bom_only` | M5 平ワッシャー（長穴座面用） |
| **机上仕上げ** | `generic:rubber_foot` | `parametric` | 2020 底面用防振ゴム足（M5 Tナット＋M5×12 ボルト自動展開） |
| | `misumi:hfc5_2020` | `parametric` | 2020 切断面保護用 ABS エンドキャップ |

---

## 2. 実機レベル机上ベルトコンベヤの設計・検証（`examples/desktop_conveyor/build.py`）

Build 03（試作コンベア）で見つかった「モーター浮遊・テンショナー不在・滑り板不在・クラウン不在・BOM 欠品」をすべて解消し、専用 3DP 部品 5 品目（`conveyor_drive_pillow`, `conveyor_tensioner_pillow`, `conveyor_crown_roller`, `conveyor_motor_mount`, `conveyor_bed_support`）とともに実機仕様として組み上げた（コミット `a9c22c6`）。

### 主要スペック ＆ 自動検証結果
- **外形寸法**：`505.0 × 200.0 × 91.4 mm`（ベルト有効幅 `80 mm` / 軸間 `390 mm` ± `10 mm`）
- **駆動系**：実 STEP `NEMA-17` ＋ 3DP サイドマウント ＋ **GT2 20T → 40T（1:2 減速）**、軸間 `70.0 mm`（市販定番 `2GT-200-6` ベルト周長 `200.6 mm` へ整合）
- **ローラー＆搬送系**：`PSFJ8` φ8 精密軸×2 ＋ `608ZZ`×4 ＋ セットカラー×7 ＋ クラウン（中央 +1.2mm 蛇行防止）3DP ローラー×2 ＋ 戻りベルト空間 `9.5 mm` を確保したアーチ支持スライダーベッド＋両側ワークガイド
- **テンショナー 3 姿勢スイープ（`-10 / 0 / +10 mm`）**：
  - 初回実行で `generic:belt_loop` の押し出し法線ズレ（時計回り Wire による `-Z` 方向押し出し）を干渉チェックが即座に自動検出 → `extrude(..., both=True)` へ修正
  - 修正後は **全 3 姿勢で干渉 `0.00 mm³` PASS ＆ 浮遊パーツ 0 個（`connected: true`）**
- **質量・重心**：総質量 **`2.05 kg`**（締結品込み BOM）、重心 `(227.5, 39.1, 42.1) mm`（4隅ゴム足内に低重心配置）
- **BOM ＆ 3DP STL**：
  - **31 品目 / 129 点 / 概算 ¥19,464**（全品目とも質量欠損 0 件）
  - 重複集約 3DP STL 5 ファイル（`conveyor_drive_pillow_x2`, `conveyor_tensioner_pillow_x2`, `conveyor_crown_roller_x2`, `conveyor_bed_support_x2`, `motor_mount`）＋ `stl/manifest.json`
- **可視化**：6面図（`six_view.png`）＋ 駆動系拡大図（`zoom_drive.png`）＋ 従動テンショナー拡大図（`zoom_tensioner.png`）

---

## 3. 実機 DFMA レビューで得られた新たな課題・知見

6面図・拡大ズーム図・BOM を「実際に発注して工具で組む」視点で点検し、以下の実践的な改善ポイントを洗い出した：

1. **従動テンショナーのボルト受け座（エンドブロック）追加**：M5×35 テンションボルトの頭を受ける 3DP エンドブロックをフレーム右端（`X = 480..500`）へ追加すると、レンチ 1 本での張り＆トラッキング調整が完結する。
2. **駆動側 GT2 ベルトの張り調整代**：`conveyor_motor_mount` の 2020 取付穴を丸穴から ±3〜4mm 横長穴へ変更すると、`2GT-200-6` の公差・初期伸びを吸収できる。
3. **組立順序（工具アクセス）の可視化**：`motor_mount` の M3 ボルト 4 本はフレームとの 16mm 隙間に入るため、「机上で `motor_mount + NEMA-17 + 20T プーリ` をサブ組みしてから 2020 前面へ M5×2 で後付けする」手順が必要であることをズーム図から事前特定できた。
4. **BOM 単価の寸法連動化**：`generic:panel_sheet` が一律 ¥2,200 のため幅 24mm の細板 2 枚で ¥4,400 と計上されるアンバランスを確認（将来的な長さ／面積連動単価の導入検討材料）。
5. **ズーム図ヘッダのはみ出し**：複数ターゲット指定時に上部ヘッダ文字列が右端で切れる軽微な表示課題を確認。
6. **複合プリミティブ Proxy の必要性（`FEAT-012`）**：`NEMA-17` の単一ボックス Proxy が突出軸領域まで埋めるため、`mode="proxy"` 統合テストで干渉が発生（実 STEP は `0.00 mm³` PASS）。[docs/feature_requests.md](../docs/feature_requests.md) へ `FEAT-012` として記録した。

---

## 4. コミット一覧（Part 5）

| コミット | 内容 |
|---|---|
| `c1eed43` | 標準機械要素 BOM カタログ 12 品目追加（GT2 プーリ・アイドラー・ベルト・カップリング・PSFJ8・カラー・M3・ゴム足・エンドキャップ） |
| `a9c22c6` | 実機レベル机上ベルトコンベヤ（`500×80mm`）＋ 専用 3DP 部品 5 品目 ＋ E2E 統合テスト ＋ `FEAT-012` 追加 |

---

## 5. Part 5 完了時点のスナップショット
- **テスト**：`make format && make check`（`ruff check` 0 エラー、**55 passed in 40.36s**）
- **カタログ**：**44 品目**（`parametric`: 17、`step`: 6、`custom_3dp`: 14、`bom_only`: 7）
- **サンプル**：**12 ビルド**（`mvp_frame_rig` ＋ `stress_01`〜`stress_10` ＋ `desktop_conveyor`）
- **課題ステータス**：既知バグ **0 Open**、機能要望 **12 件（`FEAT-001`〜`012`）**
