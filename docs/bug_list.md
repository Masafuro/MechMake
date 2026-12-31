# MechMake バグ ＆ 改善課題リスト（Bug & Issue List）

現行エンジンのまま複数の実戦モデル（[docs/stress_builds.md](stress_builds.md)）を制作・検証する過程で見つかったバグや設計上の違和感を記録するトラッカーです。

---

## 1. 既知バグ一覧（Bugs：`BUG-001` 〜 `BUG-014`）

| ID | 状態 | 重要度 | 対象 | 概要 | 発見元 |
|---|---|---|---|---|---|
| `BUG-001` | `[ ]` Open | 高 | `mechmake/renderer.py` | 大量インスタンス時に 4面図下部の Legend が全インスタンスを 1 行ずつ展開し、画像が縦に超高層化する（Build 10 の 203 パーツで 68 行・縦 2,916 px、666 パーツ時に 787 KB）。`part_id` 単位で数量 `×N` 集約すべき。 | 限界試験 `grid_15x10` / Build 01, 03, 05, 07, 09, 10 |
| `BUG-002` | `[ ]` Open | 中 | `mechmake/renderer.py` | 実 STEP と Proxy が混在するアセンブリでも、4面図ヘッダが `[Proxy]` と表示される（`[Mixed: N Proxy]` 等で区別すべき）。 | `examples/mvp_frame_rig` / Build 02 |
| `BUG-003` | `[ ]` Open | 低 | `mechmake/bom.py` | `density_g_cm3` 定義のパラメトリック締結品（`jis:shcs_m5` 等）を `required_fasteners` 経由で展開すると、3D 非配置のため BOM 上の質量欄が `-` になる。 | `examples/mvp_frame_rig` / Build 01, 03 |
| `BUG-004` | `[ ]` Open | 高 | `catalog/parametric/misumi/hfs5_2020` / `loader.py` | 2020 フレーム 4面の `LinearJoint`（`slot_px / nx / py / ny`）が軸方向（`+Z`）しか持たず面法線向きを持たないため、反対側の溝へ取り付けると子パーツがフレーム内側へ突き刺さる。 | Build 01（門型検査治具） |
| `BUG-005` | `[ ]` Open | 中 | `mechmake/assembly.py` | `MechAssembly.attach()` に接続時の追加回転／反転オフセット指定（例：`rot_deg`）がなく、コーナーブラケットの 4 隅配置などで手動の `Pos * Rot` 計算を強いられる。 | Build 01（4隅ブラケット） / Build 03 |
| `BUG-006` | `[ ]` Open | 高 | `mechmake/loader.py` | `part.yaml` の `RevoluteJoint` で `angular_range` を省略すると `build123d` 既定の `(0, 360)` が適用され、`angle=-45.0` のような自然な負角度指定が `ValueError` で落ちる（無指定時は `(-360, 360)` 等にすべき）。 | Build 02（2軸パン・チルト） |
| `BUG-007` | `[ ]` Open | 高 | `mechmake/assembly.py` | 同一 3DP 部品を複数配置した場合、`export_all()` が同一形状の STL をインスタンス数ぶん重複書き出しする（例：`pillow` 4 個で 4 ファイル）。同一 `(part_id, part_number)` で 1 ファイル（数量表記 `x4` 等）へ集約すべき。 | Build 03（コンベア） / Build 05 |
| `BUG-008` | `[ ]` Open | 中 | `mechmake/assembly.py` | 宙に浮いた未支持パーツ（例：ブラケット未接続のモーター）があっても、干渉体積 `0.00 mm³` で `check_interferences()` が `PASS` になる。未接触／浮遊パーツを警告する連結性チェックが必要。 | Build 03（浮遊 NEMA-17） / Build 05 |
| `BUG-009` | `[ ]` Open | 高 | `mechmake/renderer.py` | 密閉筐体（2分割ケース等）の標準 4面図では内部基板（`Feather M4` 等）が一切見えず、さらに `-X`（左側面）のコネクタ開口も確認できない。`hide_parts`・断面図・任意視点（6面）対応が必要。 | Build 04（電装ボックス） |
| `BUG-010` | `[ ]` Open | 高 | `mechmake/assembly.py` | サブアセンブリ統合 API（`add_subassembly(sub, prefix=..., location=...)`）がなく、複数ユニットを架台へ合体する際に全インスタンスの手動コピー＆プレフィックス付与が必要になり、検証済みサブアセンブリ内部の干渉も再計算されてしまう。 | Build 05（ミニ工場セル） |
| `BUG-011` | `[ ]` Open | 中 | `mechmake/renderer.py` | 球体・滑らかな自由曲面（例：作業者マネキンの頭部 `Sphere`）を微小三角形スプラット経路（`<=2x2 px`）で描画すると、ピクセル間の法線ギャップにより表面に黒い斑点ノイズ（擬似稜線）が発生する。 | 人間モデル配置テスト（`generic:human_operator`） |
| `BUG-012` | `[ ]` Open | 高 | `mechmake/assembly.py` / `loader.py` | `MechAssembly.add(..., location=...)` が `loaded.part.location = location` で上書き代入するため、パラメトリック部品が `Pos(...) * Box(...)` のように内部 `.location` を持つ `Solid` を返すと配置時に原点オフセットがサイレント消失し、全パネル／棚板が半幅ずつズレて支柱へめり込む（実 STEP は `_wrap_baked` の `Compound` でラップされているため未発覚だった）。`loader.py` でベイク／ラップするか `location * loaded.part.location` を合成すべき。 | Build 06（安全柵パネル） / Build 07（自動倉庫棚板） |
| `BUG-013` | `[ ]` Open | 低 | `mechmake/renderer.py` | 4面図ヘッダの総質量が生グラム表記固定（例：`656909.1 g`, `311315.9 g`, `184155.1 g`）で大型構造物の可読性が悪い。`1000 g` 以上は自動で `kg` 表記（例：`656.9 kg`）に切り替えるべき。 | Build 07, 08, 09, 10（100〜650 kg 級構造物） |
| `BUG-014` | `[ ]` Open | 中 | `mechmake/renderer.py` | 3.6m〜4.0m 級の工場全体 4面図では、18mm の `M5Stack Stamp-S3` や 60mm の 2軸パン・チルトロボット等の極小部品が 3〜12 px 程度に縮み詳細を目視確認できない（200 倍スケール差）。対象パーツ／座標を指定した拡大ズーム図（`render_zoom_view`）が必要。 | Build 09（3.6m 生産ライン） / Build 10（4m 工場建屋） |

---

## 2. 症状・再現メモ（抜粋）

- **`BUG-004`（T溝 `LinearJoint` の面法線欠落）**：`hfs5_2020/model.py` の `slot_px / slot_nx / slot_py / slot_ny` はすべて `Axis(..., (0, 0, 1))` で定義しているため、`build123d` の `LinearJoint` はローカル X 方向（面外向き法線）を区別できない。結果として `gantry_camera_carrier` を `slot_nx` へ付け替えるとフレーム本体へめり込む。
- **`BUG-006`（`RevoluteJoint` 負角度クラッシュ）**：`robotis:xl430_w250` の `horn_axis` に `angle=-45.0` を渡した瞬間に `ValueError: angle (-45.0) must in range of (0, 360)` で停止。連続回転サーボや無制限軸では `(-360.0, 360.0)`（または角度正規化）が自然。
- **`BUG-007`（3DP STL 重複出力）**：Build 03 で `pillow`×4・`roller`×2 に対し 6 個の STL、Build 05 で計 10 個の STL が出力され、スライサー作業時にどれを何個印刷すべきか分かりにくい。
- **`BUG-009`（密閉ケース内部の不可視）**：Build 04 の `four_view_closed.png` では前面 USB-C と天面 PiTFT は確認できたが、内部の 80 ソリッド `Feather M4`・スタンドオフ・左側壁 Micro-USB 開口が完全に隠れた。
- **`BUG-010`（サブアセンブリ統合の痛み）**：Build 05 で `examples/stress_05_factory_cell/build.py` 内に自前 `_merge_subassembly_manually()` を書く羽目になり、Build 09・10 でも同様の `_merge()` を再定義して 203 パーツ・20,503 ペアを毎回フラットに再検証した。
- **`BUG-012`（パラメトリック `.location` のサイレント消失）**：`generic:panel_sheet` を当初 `Pos(w/2, h/2, t/2) * Box(w, h, t)` で返したところ、`asm.add(..., location=...)` の上書き代入で `Pos` が消え、Build 06・07 のパネル全枚が `(-w/2, -h/2, -t/2)` ズレて大衝突した。現在は `panel_sheet` 側を `Align.MIN` の頂点ベイクへ回避済みだが、エンジン本体側の合成修正が必須。
- **`BUG-014`（200 倍スケール差の視認性限界）**：Build 10（`4.0m × 3.0m × 2.75m`）の屋根外し Top 図で、左奥の `robot_pedestal` 上の 2軸パン・チルトロボットが約 12×8 px の点になり、ライン上の `Stamp-S3` に至っては数 px しか見えない。全体図＋局所ズーム図の 2 段階出力が工場規模では必須。

---

## 3. 機能要望・パフォーマンス強化について

バグ修正とは切り分けた機能要望・高速化・階層化アイデア（参照オブジェクト `reference=True`、形状／メッシュキャッシュ、サブアセンブリ階層化、断面図、外部 STL 対応など）は [docs/feature_requests.md](feature_requests.md) で管理しています。
