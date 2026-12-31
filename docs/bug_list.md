# MechMake バグ ＆ 改善課題リスト（Bug & Issue List）

現行エンジンのまま複数の実戦モデル（[docs/stress_builds.md](stress_builds.md)）を制作・検証する過程で見つかったバグや設計上の違和感を記録するトラッカーです。

---

## 1. 既知バグ一覧（Bugs：`BUG-001` 〜 `BUG-010`）

| ID | 状態 | 重要度 | 対象 | 概要 | 発見元 |
|---|---|---|---|---|---|
| `BUG-001` | `[ ]` Open | 高 | `mechmake/renderer.py` | 大量インスタンス時に 4面図下部の Legend が全インスタンスを 1 行ずつ展開し、画像が縦に超高層化する（666 パーツ時に 787 KB・39 パーツでも 13 行に肥大化）。`part_id` 単位で数量 `×N` 集約すべき。 | 限界試験 `grid_15x10` / Build 01, 03, 05 |
| `BUG-002` | `[ ]` Open | 中 | `mechmake/renderer.py` | 実 STEP と Proxy が混在するアセンブリでも、4面図ヘッダが `[Proxy]` と表示される（`[Mixed: N Proxy]` 等で区別すべき）。 | `examples/mvp_frame_rig` / Build 02 |
| `BUG-003` | `[ ]` Open | 低 | `mechmake/bom.py` | `density_g_cm3` 定義のパラメトリック締結品（`jis:shcs_m5` 等）を `required_fasteners` 経由で展開すると、3D 非配置のため BOM 上の質量欄が `-` になる。 | `examples/mvp_frame_rig` / Build 01, 03 |
| `BUG-004` | `[ ]` Open | 高 | `catalog/parametric/misumi/hfs5_2020` / `loader.py` | 2020 フレーム 4面の `LinearJoint`（`slot_px / nx / py / ny`）が軸方向（`+Z`）しか持たず面法線向きを持たないため、反対側の溝へ取り付けると子パーツがフレーム内側へ突き刺さる。 | Build 01（門型検査治具） |
| `BUG-005` | `[ ]` Open | 中 | `mechmake/assembly.py` | `MechAssembly.attach()` に接続時の追加回転／反転オフセット指定（例：`rot_deg`）がなく、コーナーブラケットの 4 隅配置などで手動の `Pos * Rot` 計算を強いられる。 | Build 01（4隅ブラケット） / Build 03 |
| `BUG-006` | `[ ]` Open | 高 | `mechmake/loader.py` | `part.yaml` の `RevoluteJoint` で `angular_range` を省略すると `build123d` 既定の `(0, 360)` が適用され、`angle=-45.0` のような自然な負角度指定が `ValueError` で落ちる（無指定時は `(-360, 360)` 等にすべき）。 | Build 02（2軸パン・チルト） |
| `BUG-007` | `[ ]` Open | 高 | `mechmake/assembly.py` | 同一 3DP 部品を複数配置した場合、`export_all()` が同一形状の STL をインスタンス数ぶん重複書き出しする（例：`pillow` 4 個で 4 ファイル）。同一 `(part_id, part_number)` で 1 ファイル（数量表記 `x4` 等）へ集約すべき。 | Build 03（コンベア） / Build 05 |
| `BUG-008` | `[ ]` Open | 中 | `mechmake/assembly.py` | 宙に浮いた未支持パーツ（例：ブラケット未接続のモーター）があっても、干渉体積 `0.00 mm³` で `check_interferences()` が `PASS` になる。未接触／浮遊パーツを警告する連結性チェックが必要。 | Build 03（浮遊 NEMA-17） / Build 05 |
| `BUG-009` | `[ ]` Open | 高 | `mechmake/renderer.py` | 密閉筐体（2分割ケース等）の標準 4面図では内部基板（`Feather M4` 等）が一切見えず、さらに `-X`（左側面）のコネクタ開口も確認できない。`hide_parts`・断面図・任意視点（6面）対応が必要。 | Build 04（電装ボックス） |
| `BUG-010` | `[ ]` Open | 高 | `mechmake/assembly.py` | サブアセンブリ統合 API（`add_subassembly(sub, prefix=..., location=...)`）がなく、複数ユニットを架台へ合体する際に全インスタンスの手動コピー＆プレフィックス付与が必要になり、検証済みサブアセンブリ内部の干渉も再計算されてしまう。 | Build 05（ミニ工場セル） |

---

## 2. 症状・再現メモ（抜粋）

- **`BUG-004`（T溝 `LinearJoint` の面法線欠落）**：`hfs5_2020/model.py` の `slot_px / slot_nx / slot_py / slot_ny` はすべて `Axis(..., (0, 0, 1))` で定義しているため、`build123d` の `LinearJoint` はローカル X 方向（面外向き法線）を区別できない。結果として `gantry_camera_carrier` を `slot_nx` へ付け替えるとフレーム本体へめり込む。
- **`BUG-006`（`RevoluteJoint` 負角度クラッシュ）**：`robotis:xl430_w250` の `horn_axis` に `angle=-45.0` を渡した瞬間に `ValueError: angle (-45.0) must in range of (0, 360)` で停止。連続回転サーボや無制限軸では `(-360.0, 360.0)`（または角度正規化）が自然。
- **`BUG-007`（3DP STL 重複出力）**：Build 03 で `pillow`×4・`roller`×2 に対し 6 個の STL、Build 05 で計 10 個の STL が出力され、スライサー作業時にどれを何個印刷すべきか分かりにくい。
- **`BUG-009`（密閉ケース内部の不可視）**：Build 04 の `four_view_closed.png` では前面 USB-C と天面 PiTFT は確認できたが、内部の 80 ソリッド `Feather M4`・スタンドオフ・左側壁 Micro-USB 開口が完全に隠れた。
- **`BUG-010`（サブアセンブリ統合の痛み）**：Build 05 で `examples/stress_05_factory_cell/build.py` 内に自前 `_merge_subassembly_manually()` を書く羽目になり、全 39 パーツ・741 ペアを毎回フラットに再検証した。

---

## 3. パフォーマンス ＆ 機能拡張バックログ（Enhancements）

| ID | 状態 | 対象 | 概要 | 発見元 |
|---|---|---|---|---|
| `ENH-001` | `[ ]` Open | `loader.py` | 同一 `(part_id, params)` の STEP / パラメトリック形状をプロセス内キャッシュし、複製配置時の重複パース・再押し出しを排除（工場規模で 5〜10 倍高速化見込み）。 | 限界試験 `grid_15x10` / `line_full_4` |
| `ENH-002` | `[ ]` Open | `renderer.py` | 同一形状のテッセレーションメッシュをキャッシュし、複数配置時は頂点変換のみで描画。 | 限界試験 `grid_15x10` / `line_full_4` |
| `ENH-003` | `[ ]` Open | `assembly.py` | サブアセンブリ階層化（`BUG-010` と連動：検証済みモジュール内部ペアをスキップし、上位ではモジュール間干渉のみ検証）。 | 限界試験 ＆ Build 05 |
| `ENH-004` | `[ ]` Open | `renderer.py` | 断面図（Section View）・`hide_parts`（フタ外し）・ズーム図のサポート（`BUG-009` と連動）。 | Build 04 |
| `ENH-005` | `[ ]` Open | `assembly.py` | 可動機構の姿勢スイープ API（アセンブリ全体を再構築せず `RevoluteJoint` / `LinearJoint` の角度・位置だけ変えて連続干渉チェック）。 | Build 02 |
