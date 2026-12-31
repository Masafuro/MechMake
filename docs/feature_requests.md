# MechMake 機能要望リスト（Feature Requests）

バグ修正（[docs/bug_list.md](bug_list.md)）とは切り分け、実戦制作や大規模工場構想から生まれた **機能要望・アーキテクチャ強化案** を管理するリストです。

---

## 機能要望一覧（`FEAT-001` 〜 `FEAT-012`）

| ID | 状態 | 優先度 | 対象 | 概要 | 背景・きっかけ |
|---|---|---|---|---|---|
| `FEAT-001` | `[x]` Done | 高 | `assembly.py` / `bom.py` / `renderer.py` | **参照オブジェクト（`reference=True`）**：人間（作業者マネキン）・ワーク・市販機器など、**4面図と安全クリアランス干渉チェック（`involves_reference=True`）には含めるが、BOM（発注表）・装置質量/重心・3DP STL・連結チェックからは除外する**仕組みを実装済み（`hide_references=True` も対応）。 | 人間モデル配置テスト ＆ GT3 シムコクピット |
| `FEAT-002` | `[ ]` Open | 高 | `loader.py` | **マスター形状のプロセス内キャッシュ**：同一 `(part_id, params)` の STEP パース・パラメトリック生成を 1 回に抑え、工場規模の重複配置を 5〜10 倍高速化。 | 限界能力試験 `grid_15x10` / `line_full_4` |
| `FEAT-003` | `[ ]` Open | 高 | `renderer.py` | **テッセレーションキャッシュ ＆ 透過／断面／非表示ビュー**：同一形状メッシュの再利用、`hide_parts`（フタ外し）、断面図（Section View）、透明アクリルパネル用の半透明描画、6面／ズーム図対応。 | 限界能力試験 ＆ Build 04（密閉ボックス） |
| `FEAT-004` | `[ ]` Open | 高 | `assembly.py` | **サブアセンブリ階層化（検証済みモジュール再利用）**：`add_subassembly(sub, name=..., location=...)` でユニット合体し、検証済みモジュール内部ペアの再干渉計算をスキップ（`BUG-010` と連動）。 | 限界能力試験 ＆ Build 05（ミニ工場セル） |
| `FEAT-005` | `[ ]` Open | 中 | `loader.py` / `schema` | **外部メッシュ参照（`source.type: "stl"`）**：人体モデル（`human-gazebo` 等）や公開 3D メッシュなど、STEP が存在しない外形参照モデルをそのまま取り込める口を用意。 | 人間モデルの外部アセット調査時 |
| `FEAT-006` | `[ ]` Open | 中 | `assembly.py` | **可動機構の姿勢スイープ API**：アセンブリ全体を再構築せず `RevoluteJoint` / `LinearJoint` の角度・位置だけを動かして連続干渉チェック＆重心軌跡を確認。 | Build 02（2軸パン・チルト） |
| `FEAT-007` | `[ ]` Open | 中 | `assembly.py` / `bom.py` | **長尺定尺・発注現実性チェック**：アルミフレーム等のメーカー定尺上限（例：MISUMI 4000mm / 宅配便 2000mm）を超えたときに警告を出すルール検証。 | アルミ小屋・工場建立ブレスト時 |
| `FEAT-008` | `[ ]` Open | 中 | `mechmake/cli.py` | **CLI 整備（`mechmake inspect / build / fetch / bom / draw / validate`）**：新規 STEP 検査やビルドをワンコマンドで回せる開発者体験。 | Part 1〜2 ロードマップ（Step 3） |
| `FEAT-009` | `[ ]` Open | 中 | `renderer.py` | **全体寸法に応じた適応テッセレーション精度**：現在の固定 `tolerance=0.4 mm` は 2〜4m 級の建屋・工場で曲面ポリゴンが過剰に膨らむため、アセンブリ対角長に応じて自動スケールする（例：`max(0.2, diag / 600)`）。 | 人間マネキン単体ベンチマーク（206,110 三角形） |
| `FEAT-010` | `[ ]` Open | 低 | `assembly.py` / `renderer.py` | **インスタンス単位の表示色オーバーライド（`asm.add(..., color=...)`）**：`generic:panel_sheet` のような汎用部品を作業台天板・屋根パネル・棚板・貨物トート等へ流用する際、カタログを複製せず用途別の識別色を指定したい。 | Build 07（自動倉庫の棚板と貨物トート） / Build 10（屋根と作業台） |
| `FEAT-011` | `[ ]` Open | 中（将来） | `assembly.py` / `schema` | **簡易構造・転倒健全性チェック（＆将来的な FEA 連携）**：`part.yaml` に断面二次モーメント（`Ix, Iy`）・ヤング率・許容荷重を持たせ、長スパン梁のたわみ超過（例：$L/300$ 超）や重心位置による転倒リスクをビルド時に自動警告する。大物構造では出力 STEP を CalculiX 等の FEA ソルバへ渡す拡張も想定。 | Build 09（3.6m 天井クレーン） / Build 10（4m 工場建屋）の耐荷重・剛性議論 |
| `FEAT-012` | `[ ]` Open | 中 | `transform.py` / `schema` | **複合プリミティブ Proxy（`fallback.primitives`）**：`NEMA-17` のように本体＋突出軸を持つ部品の Proxy を単一ボックスではなく「本体ボックス＋軸シリンダー」の複合で定義し、`mode="proxy"` でもフランジ取付板やプーリと干渉せず検証できるようにする。 | 机上ベルトコンベヤ統合テスト（`mode="proxy"` vs 実 STEP） |

---

## 設計メモ

### `FEAT-001`：参照オブジェクト（Reference Object）の振る舞い仕様案
- `asm.add("generic:human_operator", name="operator", reference=True, ...)`（または `part.yaml` に `category: "reference"` 等）
- **含めるもの**：
  - 4面図・ズーム図レンダリング（薄めの識別色やワイヤー／半透明表現も選択肢）
  - 干渉チェック（例：ロボットアームや開閉ドアが作業者と当たらないか。通常の「部品同士の干渉」と分けて `safety_hits` としてレポートするとさらに親切）
  - STEP / GLB 出力（オプション `include_references=False` を既定にし、実製造 STEP には混ぜない）
- **除外するもの**：
  - **BOM（発注表）**：人間やワークを発注リストに出さない
  - **総質量・重心（CoM）**：装置の重量計算に作業者 65kg を混ぜない
  - **3DP STL 一括書き出し**：参照モデルは印刷対象にしない
