# MechMake 開発記録 Part 4 — 大型構造・アルミ工場 1 棟建立チャレンジ（Build 06〜10）＆ 全 14 バグ修正・統合試験

- **日付**：2026-12-31
- **対象コミット**：`5ab9809` 〜 `00b562f`（Part 3 完了 `bc95275` の `origin/main` プッシュ以降）
- **到達点**：軽量 170cm 作業者マネキン（408 三角形）と新規 4040 重荷重カタログを用いて `1.5m` 安全ブースから `4.0m × 3.0m × 2.75m` アルミフレーム工場建屋丸ごと 1 棟（203 パーツ / 656.9 kg）までを建立・検証。続けて洗い出した既知バグ **全 14 件（`BUG-001`〜`BUG-014`）を Wave 1〜3 で一括解消**し、単体テスト＋包括的 E2E 統合試験（`tests/test_integration.py`）で **54 tests PASS / 既知バグ 0 件** へ到達した。

---

## 1. 大型構造・アルミ小屋・工場建立チャレンジ（Build 06 〜 10 全完了）

新規 4040 重荷重系 5 品目（`misumi:hfs8_4040`, `misumi:hblfsn8`, `misumi:hntt8_8`, `jis:shcs_m8`, `generic:panel_sheet`）を追加し、全モデルに 170cm 作業者マネキンを添えて `4GB RAM / 2CPU` 制限の Docker 内で検証した。

| Build | 内容・規模 | パーツ数 / 総質量 | 干渉判定 / ビルド時間 | 主な発見 |
|---|---|---|---|---|
| **Build 06** | 4040 安全柵＆開閉ドア付きロボットブース（`1.5×1.2×1.8 m`） | 32 / `79.0 kg` | ブラケット隅干渉 3 箇所（各 `512 mm³`）を自動検出 / `3.6s` | `BUG-012`（`.location` 消失）, `FEAT-003`（透過パネル） |
| **Build 07** | 3段自動倉庫ラック＋XYZ スタッカークレーン（`2.0×0.8×1.8 m`） | 72 / `311.3 kg` | **PASS**（2,556 ペア / `0.024s`） / `6.88s` | `BUG-001`, `BUG-012`, `BUG-013`, `FEAT-010` |
| **Build 08** | 切妻屋根＆45°筋交い付きアルミフレーム小屋（`2.4×2.0×2.5 m`） | 46 / `184.2 kg` | 棟頂部パネル干渉を自動検出→修正後 **PASS**（1,035 ペア / `0.068s`） / `6.01s` | 非直交 45° 筋交い・24° 垂木 OK、`FEAT-007` |
| **Build 09** | 天井クレーン付き 3.6m 生産ライン（`3.6×1.4×2.0 m`） | 95 / `103.1 kg` | **PASS**（4,465 ペア / `0.288s`） / `9.20s` | `BUG-014`（200 倍スケール差で 18mm 基板が約 3px 化） |
| **Build 10** | 【極論】アルミフレーム工場建屋丸ごと 1 棟＋内部フル生産ライン（`4.0×3.0×2.75 m`） | **203** / `656.9 kg`（屋根外し 201 / `563.8 kg`） | **PASS**（20,503 ペア / `0.375s`） / `20.12s`・Peak RSS `448.8 MB` | 工場 1 棟の建立を実証。`BUG-001`（Legend 68 行・縦 `2,916 px`）, `BUG-013`, `BUG-014` |

### 構造力学・実用スイートスポットの気づき
- 4040 フレームで 3.6m クレーン桁や 4m 工場建屋を実設計すると、**幾何干渉ゼロでも梁たわみ（例：3.6m スパン中央 30kg で約 47mm たわみ）や横揺れ剛性が限界を超える**ことを確認。
- 将来的な **`FEAT-011`（`part.yaml` 断面性能に基づく簡易たわみ・転倒安全率警告 ＆ FEA 連携）** を [docs/feature_requests.md](../docs/feature_requests.md) に記録。
- 一方で、現行 MechMake の実用スイートスポットとして **「机上〜作業台クラスの機械システム（300mm〜1.5m・10〜100 パーツ級）」** は計算性能・構造剛性ともに今すぐ実物制作へ持ち込める水準にあることを確認した。

---

## 2. Engine v0.2 バグ一括修正（`BUG-001` 〜 `BUG-014` 全 14 件解消）

依存関係に沿って 3 つの Wave で段階修正し、各 Wave ごとにユニットテストと `make format && make check` を通して進めた。

### Wave 1：コア幾何・配置・Joint（`BUG-012`, `006`, `004`, `005`）
- **`BUG-012`**：`MechAssembly.add(location=...)` が `location * loaded.part.location` を合成するよう修正し、`LoadedPart.base_location` 保持で `export_3dp_stl()` のローカル座標復帰とも整合。
- **`BUG-006`**：`RevoluteJoint` / `CylindricalJoint` の未指定時 `angular_range` 既定値を `(-360.0, 360.0)` へ変更し、負角度指定（`-45.0°` 等）をネイティブサポート。
- **`BUG-004`**：`make_linear_joint(..., x_dir=...)`（遅延生成 `_OrientedLinearJoint`）を導入し、`hfs5_2020` / `hfs8_4040` の 4 面 T 溝（`slot_px / nx / py / ny`）すべてが面外向き法線を持つよう統一。
- **`BUG-005`**：`MechAssembly.attach(..., rot_deg=..., offset_mm=...)` を追加し、ジョイント局所座標系での追加回転・平行移動に対応。

### Wave 2：サブアセンブリ統合・連結検証・BOM / 3DP 出力（`BUG-010`, `007`, `008`, `003`）
- **`BUG-010`**：非破壊の `MechAssembly.add_subassembly(sub, prefix=..., location=..., skip_internal_interference=True)` を実装。検証済みグループ内ペアを干渉チェック時にスキップ可能にした。
- **`BUG-007`**：`export_all(deduplicate_stl=True)` を既定にし、同一 `(part_id, part_number)` の 3DP 部品を `{slug}_x{qty}.stl` へ集約＋ `stl/manifest.json` を自動出力。
- **`BUG-008`**：近接 BBox 連結成分解析 `check_connectivity()`（`ConnectivityReport`）を新設し、干渉ゼロのまま宙に浮いた未支持パーツを検出。
- **`BUG-003`**：`BomGenerator` で `density_g_cm3` のみ定義されたパラメトリック締結品（`jis:shcs_m5` 等）の質量をパラメータ別キャッシュ付きで自動算出。

### Wave 3：4面図・6面図・透過・ズームレンダラー（`BUG-001`, `002`, `013`, `011`, `009`, `014`）
- **`BUG-001`**：`group_legend=True` を既定にし `(part_id, color)` 単位で `(xN)` 集約（省略時も `(xN)` 保護＋最大行数上限）。Build 10 の画像高さが **`2,916 px`（68 行）→ `1,236 px`（6 行）** へ劇的短縮。
- **`BUG-002`**：4面図ヘッダを `[Real STEP]` / `[Proxy]` / `[Mixed: N Real / M Proxy]` / `[Parametric]` へ精密化。
- **`BUG-013`**：`format_mass()` を導入し `1000 g` 以上を `kg` 表記へ自動切替（4面図ヘッダ＋BOM Markdown）。
- **`BUG-011`**：`splat_mask` 上の内部 `crease` 誤発火を抑制し、球体・滑らか曲面での黒斑点ノイズを解消。
- **`BUG-009`**：`hide_parts`（glob 対応）・`views="six" / "four_left"`（`-X` 左側面対応）・`color` 4 要素の半透明アルファ描画を追加。Build 04 実 STEP の 6 面図＋フタ非表示で内部 `Feather M4` と左側面 Micro-USB 開口を目視確認。
- **`BUG-014`**：ターゲット部品へ自動フォーカスする拡大図 `render_zoom_view()` を新設。Build 10（4m 工場建屋）内で 12×8 px に縮んでいた 2 軸パン・チルトロボットを鮮明に拡大確認。

---

## 3. 厚めの E2E 統合試験（`tests/test_integration.py`）

バグ修正完了後、単体テスト（50 件）に加えて以下 4 本の包括的統合試験を [tests/test_integration.py](../tests/test_integration.py) に新設した（計 **54 tests PASS / 27.56s**）：

1. **机上生産セル一気通貫パイプライン**：実カタログ＋カスタム部品上で `BUG-001`〜`BUG-014` 全件を同時に通し、配置・両面 T 溝・負角度回転・サブアセンブリ統合・干渉・連結・BOM 質量・STL 重複集約＆Z=0 接地再インポート・6面図＆透過＆ズーム図までを一連検証。
2. **実戦 Stress Build 01〜05 一括回帰**：Build 02 負角度 `-45°` 直接指定、Build 03 浮遊 `drive_nema17` の自動検出＆STL 2 ファイル集約、Build 04 フタ非表示 6 面図、Build 05 BOM 締結品質量＆集約 Legend を回帰検証。
3. **大型構造 Build 07 & 08 回帰**：311kg 自動倉庫の `kg` 表記＆Legend 圧縮高さ、46 パーツ切妻小屋の 45° 筋交い・24° 垂木干渉ゼロ＆作業者ズーム図を検証。
4. **異常系・境界統合試験**：検証済みサブアセンブリ同士の衝突検出、分離サブアセンブリの浮遊検出、存在しないズームターゲットやスライド範囲外の例外送出を検証。

---

## 4. コミット一覧（Part 4）

| コミット | 内容 |
|---|---|
| `5ab9809` | 4040 重荷重カタログ 5 品目 ＆ Build 06〜10 大型 Stress Build 追加 |
| `70dbdd5` | `BUG-012`〜`014`・`FEAT-010` 記録 ＆ Build 06〜10 全 `[x]` 完了反映 |
| `db87f9b` | `FEAT-011`（簡易構造・転倒健全性チェック＆将来 FEA 連携）追記 |
| `0395813` | Wave 1 & 2 コア修正（`BUG-003`〜`008`, `010`, `012`）＋単体テスト |
| `d2ef10f` | Wave 3 レンダラー修正（`BUG-001`, `002`, `009`, `011`, `013`, `014`）＋単体テスト |
| `00b562f` | 包括的 E2E 統合試験 `tests/test_integration.py` 追加 ＆ `docs/bug_list.md` 全 14 件 `[x]` 完了 |

---

## 5. Part 4 完了時点の全体スナップショット
- **コアコード**：`mechmake/` 10 モジュール / 3,448 行（外部 MCP 依存ゼロ、Docker 内完全自己完結）
- **テスト**：`tests/` 13 ファイル / 2,402 行 / **54 passed**（`ruff format` / `ruff check` 準拠）
- **カタログ**：**27 品目**（`parametric`: 8、`step`: 6、`custom_3dp`: 9、`bom_only`: 4）
- **サンプル**：**11 ビルド**（`mvp_frame_rig` ＋ `stress_01`〜`stress_10`）
- **課題ステータス**：既知バグ **0 Open（14 / 14 Fixed）**、機能要望 11 件（[docs/feature_requests.md](../docs/feature_requests.md)）
