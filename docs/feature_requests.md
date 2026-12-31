# MechMake 機能要望リスト（Feature Requests）

バグ修正（[docs/bug_list.md](bug_list.md)）とは切り分け、実戦制作や大規模工場構想から生まれた **機能要望・アーキテクチャ強化案** を管理するリストです。

---

## 機能要望一覧（`FEAT-001` 〜 `FEAT-008`）

| ID | 状態 | 優先度 | 対象 | 概要 | 背景・きっかけ |
|---|---|---|---|---|---|
| `FEAT-001` | `[ ]` Open | 高 | `assembly.py` / `bom.py` / `schema` | **参照オブジェクト（`reference=True`）**：人間（作業者マネキン）・ワーク・床・建屋壁など、**4面図と安全クリアランス干渉チェックには含めるが、BOM（発注表）と装置の総質量・重心（CoM）計算からは除外する**仕組み。 | 人間モデル配置テストの検討時 |
| `FEAT-002` | `[ ]` Open | 高 | `loader.py` | **マスター形状のプロセス内キャッシュ**：同一 `(part_id, params)` の STEP パース・パラメトリック生成を 1 回に抑え、工場規模の重複配置を 5〜10 倍高速化。 | 限界能力試験 `grid_15x10` / `line_full_4` |
| `FEAT-003` | `[ ]` Open | 高 | `renderer.py` | **テッセレーションキャッシュ ＆ 透過／断面／非表示ビュー**：同一形状メッシュの再利用、`hide_parts`（フタ外し）、断面図（Section View）、透明アクリルパネル用の半透明描画、6面／ズーム図対応。 | 限界能力試験 ＆ Build 04（密閉ボックス） |
| `FEAT-004` | `[ ]` Open | 高 | `assembly.py` | **サブアセンブリ階層化（検証済みモジュール再利用）**：`add_subassembly(sub, name=..., location=...)` でユニット合体し、検証済みモジュール内部ペアの再干渉計算をスキップ（`BUG-010` と連動）。 | 限界能力試験 ＆ Build 05（ミニ工場セル） |
| `FEAT-005` | `[ ]` Open | 中 | `loader.py` / `schema` | **外部メッシュ参照（`source.type: "stl"`）**：人体モデル（`human-gazebo` 等）や公開 3D メッシュなど、STEP が存在しない外形参照モデルをそのまま取り込める口を用意。 | 人間モデルの外部アセット調査時 |
| `FEAT-006` | `[ ]` Open | 中 | `assembly.py` | **可動機構の姿勢スイープ API**：アセンブリ全体を再構築せず `RevoluteJoint` / `LinearJoint` の角度・位置だけを動かして連続干渉チェック＆重心軌跡を確認。 | Build 02（2軸パン・チルト） |
| `FEAT-007` | `[ ]` Open | 中 | `assembly.py` / `bom.py` | **長尺定尺・発注現実性チェック**：アルミフレーム等のメーカー定尺上限（例：MISUMI 4000mm / 宅配便 2000mm）を超えたときに警告を出すルール検証。 | アルミ小屋・工場建立ブレスト時 |
| `FEAT-008` | `[ ]` Open | 中 | `mechmake/cli.py` | **CLI 整備（`mechmake inspect / build / fetch / bom / draw / validate`）**：新規 STEP 検査やビルドをワンコマンドで回せる開発者体験。 | Part 1〜2 ロードマップ（Step 3） |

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
