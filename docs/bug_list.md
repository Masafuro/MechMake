# MechMake バグ ＆ 改善課題リスト（Bug & Issue List）

現行エンジンのまま複数の実戦モデル（[docs/stress_builds.md](stress_builds.md)）を制作・検証する過程で見つかったバグや設計上の違和感を記録するトラッカーです。

---

## 1. 既知バグ一覧（Bugs）

| ID | 状態 | 重要度 | 対象 | 概要 | 発見元 |
|---|---|---|---|---|---|
| `BUG-001` | `[ ]` Open | 高 | `mechmake/renderer.py` | 大量インスタンス時に 4面図下部の Legend が全インスタンスを 1 行ずつ展開し、画像が縦に超高層化する（666 パーツ時に 787 KB・縦長巨大画像化）。`part_id` 単位で数量 `×N` 集約すべき。 | 限界試験 `grid_15x10` |
| `BUG-002` | `[ ]` Open | 中 | `mechmake/renderer.py` | 実 STEP と Proxy が混在するアセンブリでも、4面図ヘッダが `[Proxy]` と表示される（`[Mixed: N Proxy]` 等で区別すべき）。 | `examples/mvp_frame_rig` フルビルド |
| `BUG-003` | `[ ]` Open | 低 | `mechmake/bom.py` | `density_g_cm3` 定義のパラメトリック締結品（`jis:shcs_m5` 等）を `required_fasteners` 経由で展開すると、3D 非配置のため BOM 上の質量欄が `-` になる（代表 `mass_g` または体積キャッシュ等で補うべき）。 | `examples/mvp_frame_rig` BOM 確認 |

### 詳細メモ

#### `BUG-001`：4面図 Legend のインスタンス爆発
- **再現条件**：`grid_15x10`（666 配置インスタンス、2 種類の `part_id`）を `render_four_view()` で描画。
- **現状**：`legend_entries` に全 666 インスタンスが個別に並び、Legend 領域だけで数千ピクセルの高さになった。
- **期待**：同一 `(part_id, color)` でグルーピングし、`MISUMI HFS5-2020 (×516)` のように件数付きで集約表示する。

#### `BUG-002`：実 STEP／Proxy 混在時のヘッダ表示
- **再現条件**：`adafruit:nema17_324`（実 STEP）＋ `m5stack:stamp_s3`（実 STEP）＋ `robotis:xl430_w250`（Proxy）を同時配置して `render_four_view()` を実行。
- **現状**：`any(inst.is_proxy ...)` で判定しているため `[Proxy]` と表示され、全体が Proxy であるように誤認しやすい。
- **期待**：すべて実 STEP → `[Real STEP]`、すべて Proxy → `[Proxy]`、混在 → `[Mixed: 1 Proxy]` のように明示する。

#### `BUG-003`：付属展開されたパラメトリック締結品の BOM 質量欠落
- **再現条件**：`jis:shcs_m5`（`mass_g` 未指定、`density_g_cm3: 7.85` 指定）を `required_fasteners` で展開。
- **現状**：`BomGenerator` は `f_spec.physical.mass_g` のみを参照するため `None`（Markdown では `-`）になる。
- **期待**：締結品にも質量が計上される（代表 `mass_g` 設定、あるいは必要に応じた体積算出／概算質量対応）。

---

## 2. パフォーマンス ＆ 機能拡張バックログ（Enhancements）

バグではないが、限界能力試験・実戦テストで見つかった今後の強化候補：

| ID | 状態 | 対象 | 概要 | 発見元 |
|---|---|---|---|---|
| `ENH-001` | `[ ]` Open | `loader.py` | 同一 `(part_id, params)` の STEP / パラメトリック形状をプロセス内キャッシュし、複製配置時の重複パース・再押し出しを排除（工場規模で 5〜10 倍高速化見込み）。 | 限界試験 `grid_15x10` / `line_full_4` |
| `ENH-002` | `[ ]` Open | `renderer.py` | 同一形状のテッセレーションメッシュをキャッシュし、複数配置時は頂点変換のみで描画。 | 限界試験 `grid_15x10` / `line_full_4` |
| `ENH-003` | `[ ]` Open | `assembly.py` | サブアセンブリ階層化（検証済みモジュールを再利用し、上位ラインではモジュール間干渉のみ検証）。 | 限界試験 ＆ 工場ライン構想 |
| `ENH-004` | `[ ]` Open | `renderer.py` | 断面図（Section View）・特定パーツ非表示（フタ外し）・ズーム図のサポート（密閉ケース内部確認用）。 | Build 04 構想 |
