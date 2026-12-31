# MechMake 座標系・パーツ正規化規約（Conventions）

本ドキュメントは、MechMake カタログ全体でパーツの向き・原点・Joint・Proxy・BOM 展開を破綻なく統一するための仕様規約です。

---

## 1. 世界座標系と基本単位

- **長さ単位**：すべて **mm**（ミリメートル）
- **角度単位**：すべて **deg**（度）
- **質量単位**：すべて **g**（グラム）、密度は **g/cm³**
- **座標系**：右手系（**+Z が上**、+X が右、+Y が奥）

---

## 2. カテゴリ別の標準原点（Datum）規約

パーツの性質に応じて、ローカル原点 `[0, 0, 0]` と主軸を以下のとおり統一します。

| カテゴリ | 対象例 | 標準原点（Datum） | 主軸の向き | 推奨 `anchor` |
|---|---|---|---|---|
| **enclosure / electronics** | タカチケース、EasyEDA Pro 基板、プレート | **左下手前（底面最小角）** `[xmin, ymin, zmin] = [0, 0, 0]` | +X 幅、+Y 奥行、+Z 高さ（実装面を上） | `min_corner` |
| **actuator / bearing / fastener** | NEMA17、DYNAMIXEL、608、ボルト | **回転軸中心 ＋ 取付基準面 `Z = 0`** | +Z が軸方向（出力軸／ネジ頭側） | `bottom_center` + 必要に応じ `offset_mm` |
| **frame** | 2020 / 3030 アルミフレーム | **断面中心 `X=0, Y=0` かつ端面 `Z=0`** | +Z が押出（長さ）方向 `[0, length]` | （パラメトリック生成） |
| **bracket / mount / custom** | コーナーブラケット、独自 3DP ブラケット | **主たる取付基準面 `Z = 0`（または基準コーナー原点）** | 取り付け穴・T溝基準面が自然な軸に揃う向き | `bottom_center` または `min_corner` |

---

## 3. メーカー公式 STEP の非破壊正規化（`source.transform`）

メーカー公式 STEP ファイルは再配布禁止のものが多く、各ユーザーが公式配布元から取得した **生（Raw）STEP をそのままローカルキャッシュへ配置する** 運用が前提です。

- **原則：生 STEP ファイル自体は絶対に加工・上書きしない。**
  - 誰が公式からダウンロードした STEP を配置しても同一座標系で再現でき、SHA-256 検証も維持できます。
- 代わりに `part.yaml` の `source.transform` へ非破壊変換を記述し、ローダーが読み込み直後に以下の **厳密な順序** で適用します：

```text
Raw STEP
  1. scale         : 一様スケーリング（既定 1.0。m→mm 補正なら 1000.0）
  2. rotation_deg  : オイラー回転 [rx, ry, rz] (deg) でパーツの向きを標準軸へ揃える
  3. anchor        : 回転後 BBox に基づく原点移動
                     - "none"          : 移動なし
                     - "min_corner"    : BBox min (xmin, ymin, zmin) を [0, 0, 0] へ移動
                     - "bottom_center" : ((xmin+xmax)/2, (ymin+ymax)/2, zmin) を [0, 0, 0] へ移動
                     - "center"        : BBox 中心を [0, 0, 0] へ移動
  4. offset_mm     : アンカー後の追加平行移動 [dx, dy, dz]（例：偏心したサーボ軸を X=0, Y=0 へ合わせる）
  => 正規化済みローカル座標系（Joint と Fallback Proxy の基準）
```

### Proxy（`source.fallback`）との一致保証
- `source.fallback` も同じ **正規化済みローカル座標系** で定義します（`fallback.anchor` + `fallback.offset_mm`）。
- そのため、公式 STEP 未配置（Proxy）で組んだアセンブリへ後から公式 STEP を配置しても、**外形・Joint 位置がズレません**。
- 将来の `mechmake inspect` 検査ツールでは、生 STEP の BBox・推奨 `transform` 出力に加え、**「`transform` 適用後 STEP の BBox」と「`fallback` BBox」の自動整合チェック**を行います。

### コネクタ突出・機能基準面の扱い（実 STEP 運用規約）
実基板（Micro-USB / USB-C 突出）やアクチュエータ（フランジ面とシャフト端の段差）では、「全体の外形最小角（`min_corner`）」と「機械的な取付基準（基板角・フランジ面）」がズレることがあります。

- **外形基準で十分な場合**：`anchor: "min_corner"` / `"bottom_center"` のみで統一（Proxy と自動一致）。
- **取付基準を厳密に合わせたい場合**：`inspect_step()` が出力する **子要素（ソリッド）別 BBox** から基板本体・フランジ面・シャフト軸の座標を読み取り、`offset_mm` または `joints` 座標へ反映します。

### ZIP アーカイブ配布への対応（`source.fetch.archive_member`）
Raspberry Pi・ROBOTIS 等の公式直リンクが `.zip` 配布（内部に `.step` と図面 PDF 等を同梱）の場合、`source.fetch.archive_member` に ZIP 内の対象 STEP パスを指定することで、初回フェッチ時に対象ファイルのみを安全に展開してキャッシュへ保存できます（`sha256` は展開後のキャッシュ済み STEP に対して検証します）。

### パーツ識別色（`physical.color`）のポリシー
実 STEP には「一部ソリッドだけ着色済み」「完全に無着色」のデータが混在します。そのため `physical.color` は **4面図・凡例・Proxy でパーツ種別を一目で識別するための代表色** として定義し、ローダーがパーツ単位で付与します（実 STEP 側の部分色と分離して管理します）。

### 2段階ビルドとパフォーマンス規約
実基板 STEP（80ソリッド・2,000面超）を複数含むアセンブリでは、Proxy モード（0.03秒）と実 STEP モードで外形・配置が `0.001 mm` 未満で一致します。
- **高速反復フェーズ（Proxy モード）**：配置・Joint・BOM・粗干渉をミリ秒単位で反復。
- **最終検証フェーズ（実 STEP フルモード）**：精密干渉チェック（O(N) 事前 `bounding_box(optimal=False)` 粗判定 → 接触候補のみ B-rep 交差）、全体 STEP / GLB（`linear_deflection` 制御）、4面図 PNG を出力。

---

## 4. Joint 定義の役割分担（Layer 1〜4）

- **Layer 2 / 3（`source.type: "step"`）**：
  - `part.yaml` の `joints` が単一の正（Single Source of Truth）です。すべて `source.transform` 適用後の正規化ローカル座標系で記述します。
- **Layer 1 / 4（`source.type: "parametric"`）**：
  - 寸法パラメータ（例：フレーム長さ `length`）に依存する動的 Joint は `model.py` の `build(**params)` が `Part` に直接付与して返します。
  - `part.yaml` に静的 `joints` が記述されている場合は、ローダーが追加付与（または未定義分を補完）します。
- **接続 API**：
  - `build123d` の非推奨 `connect_to()` ではなく **`parent_joint.attach(child_joint, ...)`** を標準とします。

---

## 5. カタログ配置・BOM 専用部品 ＆ パラメトリック締結品

- **カタログの 1対1 配置規約**：
  - `part_id = "<namespace>:<slug>"` に対し、`catalog/<layer>/<namespace>/<slug>/part.yaml`（`<layer>` は `parametric` / `step` / `custom_3dp` / `bom_only`）へ配置します。
  - これによりローカル STEP キャッシュパス `cache/step/<namespace>/<slug>/<file>` とも構造が完全に一致します。
- **`source.type: "bom_only"`**：
  - インサートナット、ワッシャー、タイラップ等「3D モデル上では配置を省略するが BOM には確実に計上したい部品」を表現します（`catalog/bom_only/` に配置）。
- **`required_fasteners[].params`**：
  - 締結品がパラメトリック定義（例：`jis:shcs_m5`）の場合、`params: {length: 12}` を渡すことでサイズ別の個別レシピ乱立を防ぎつつ、展開時に `part_number` テンプレート（例：`SHCS-M5-{length}`）へ解決します。
