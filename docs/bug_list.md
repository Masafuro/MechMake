# MechMake バグ ＆ 改善課題リスト（Bug & Issue List）

現行エンジンのまま複数の実戦モデル（[docs/stress_builds.md](stress_builds.md)）を制作・検証する過程で見つかったバグや設計上の違和感を記録するトラッカーです。

---

## 1. 既知バグ一覧（Bugs：`BUG-001` 〜 `BUG-014` — **全 14 件解消済み / Engine v0.2**）

| ID | 状態 | 重要度 | 対象 | 概要 | 発見元 |
|---|---|---|---|---|---|
| `BUG-001` | `[x]` Fixed | 高 | `mechmake/renderer.py` | 大量インスタンス時に 4面図下部の Legend が全インスタンスを 1 行ずつ展開し、画像が縦に超高層化していた（Build 10 で 68 行・縦 2,916 px）。→ `group_legend=True` を既定にし `(part_id, color)` 単位で `(xN)` 集約＋最大行数上限を導入。 | 限界試験 `grid_15x10` / Build 01, 03, 05, 07, 09, 10 |
| `BUG-002` | `[x]` Fixed | 中 | `mechmake/renderer.py` | 実 STEP と Proxy が混在するアセンブリでも 4面図ヘッダが `[Proxy]` と表示されていた。→ `[Real STEP]` / `[Proxy]` / `[Mixed: N Real / M Proxy]` / `[Parametric]` を正確に判定表示。 | `examples/mvp_frame_rig` / Build 02 |
| `BUG-003` | `[x]` Fixed | 低 | `mechmake/bom.py` | `density_g_cm3` 定義のパラメトリック締結品（`jis:shcs_m5` 等）を `required_fasteners` 経由で展開すると質量欄が `-` になっていた。→ パラメータ別キャッシュ付きで `unit_mass_g` を自動算出。 | `examples/mvp_frame_rig` / Build 01, 03 |
| `BUG-004` | `[x]` Fixed | 高 | `catalog/parametric/misumi/hfs5_2020`, `hfs8_4040` / `loader.py` | 2020・4040 フレーム 4面の `LinearJoint` が面外向き法線を持たず、反対面へ取り付けると子パーツがフレーム内側へ突き刺さっていた。→ `make_linear_joint(..., x_dir=...)` で全 4 面を外向き法線付きへ統一。 | Build 01（門型検査治具） |
| `BUG-005` | `[x]` Fixed | 中 | `mechmake/assembly.py` | `MechAssembly.attach()` に追加回転／オフセット指定がなく、4隅ブラケット等で手動の `Pos * Rot` 計算を強いられていた。→ `attach(..., rot_deg=..., offset_mm=...)` をジョイント局所座標系で合成適用。 | Build 01（4隅ブラケット） / Build 03 |
| `BUG-006` | `[x]` Fixed | 高 | `mechmake/loader.py` | `RevoluteJoint` / `CylindricalJoint` で `angular_range` を省略すると `build123d` 既定の `(0, 360)` が適用され、`angle=-45.0` 等で `ValueError` になっていた。→ 未指定時の既定値を `(-360.0, 360.0)` へ変更。 | Build 02（2軸パン・チルト） |
| `BUG-007` | `[x]` Fixed | 高 | `mechmake/assembly.py` | 同一 3DP 部品を複数配置した場合、`export_all()` が同一形状の STL を重複書き出ししていた。→ `deduplicate_stl=True` を既定にし `{slug}_x{qty}.stl` へ集約＋ `stl/manifest.json` を出力。 | Build 03（コンベア） / Build 05 |
| `BUG-008` | `[x]` Fixed | 中 | `mechmake/assembly.py` | 宙に浮いた未支持パーツがあっても干渉 `0.00 mm³` で `PASS` になっていた。→ 近接 BBox 連結成分解析 `check_connectivity()` を新設し、孤立・浮遊パーツを自動検出。 | Build 03（浮遊 NEMA-17） / Build 05 |
| `BUG-009` | `[x]` Fixed | 高 | `mechmake/renderer.py` | 密閉筐体の内部や `-X` 左側面が標準 4面図で見えなかった。→ `hide_parts`（glob 対応）・`views="six" / "four_left"`・半透明アルファ描画（`color` 4要素）に対応。 | Build 04（電装ボックス） |
| `BUG-010` | `[x]` Fixed | 高 | `mechmake/assembly.py` | サブアセンブリ統合 API がなく手動コピー＆内部ペア再検証が発生していた。→ 非破壊の `add_subassembly(sub, prefix=..., location=..., skip_internal_interference=True)` を実装。 | Build 05（ミニ工場セル） / Build 09, 10 |
| `BUG-011` | `[x]` Fixed | 中 | `mechmake/renderer.py` | 球体・滑らかな自由曲面を微小三角形スプラット経路（`<=2x2 px`）で描画すると黒い斑点ノイズが発生していた。→ `splat_mask` 上の内部 `crease` 誤発火を抑制してノイズを解消。 | 人間モデル配置テスト（`generic:human_operator`） |
| `BUG-012` | `[x]` Fixed | 高 | `mechmake/assembly.py` / `loader.py` | `MechAssembly.add(..., location=...)` が `loaded.part.location = location` で上書き代入し、パラメトリック部品の内部 `Pos(...)` オフセットを消失させていた。→ `location * loaded.part.location` 合成＋ `base_location` 保持へ修正。 | Build 06（安全柵パネル） / Build 07（自動倉庫棚板） |
| `BUG-013` | `[x]` Fixed | 低 | `mechmake/renderer.py` / `bom.py` | 4面図ヘッダ・BOM サマリーの総質量が生グラム表記固定だった。→ `format_mass()` で `1000 g` 以上を `kg` 表記へ自動切替。 | Build 07, 08, 09, 10（100〜650 kg 級構造物） |
| `BUG-014` | `[x]` Fixed | 中 | `mechmake/renderer.py` | 3.6m〜4.0m 級の全体図で極小基板やロボットが 3〜12 px に縮んで確認できなかった。→ 指定ターゲットへ自動フォーカスする拡大図 `render_zoom_view()` を新設。 | Build 09（3.6m 生産ライン） / Build 10（4m 工場建屋） |

---

## 2. 症状・修正検証メモ（抜粋）

- **全 14 件の単体＋統合回帰テスト**：[tests/test_assembly.py](../tests/test_assembly.py), [tests/test_loader.py](../tests/test_loader.py), [tests/test_bom.py](../tests/test_bom.py), [tests/test_renderer.py](../tests/test_renderer.py), および一気通貫統合試験 [tests/test_integration.py](../tests/test_integration.py)（計 54 テスト）で全件検証済み。
- **Build 10 での視覚改善実測**：Legend が 68 行（縦 `2,916 px`）からコンパクト集約へ劇的短縮し、`656.9 kg` 表記・`hide_parts=["bldg_roof_*"]`・`render_zoom_view(target="robot_*")` で 4m 工場建屋内の 60mm ロボットまで明瞭に確認可能になった。

---

## 3. 機能要望・パフォーマンス強化について

バグ修正とは切り分けた機能要望・高速化・構造チェックアイデア（参照オブジェクト `reference=True`、形状／メッシュキャッシュ、簡易構造チェック等）は [docs/feature_requests.md](feature_requests.md) で管理しています。
