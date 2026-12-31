# MechMake — 実在パーツ＆BOM駆動ハードウェア・ビルドシステム構想

> **宣言（What is MechMake?）**  
> **MechMake** は「3Dの絵を描くCAD」を超える、**実世界ハードウェアのためのビルドシステム（`Make` for Mechanical Systems）**である。  
> 「鋳物みたいな作れない3D」をゼロから描くのではなく、**ミスミ・SUS・タカチ・ROBOTIS等の『実在して買えるパーツ（公式STEP＋不変規格）』**を骨格・主機構に据え、**市販品同士を繋ぐ最小限の独自3DP／板金パーツだけ**を `build123d` で生成する。  
> FA装置・据え付け産業用ライン・検査治具・試験機・ロボットまでを射程に、**干渉検証済み3Dモデル・3DP用STL・加工用STEP・そのまま買えるメーカー別発注リスト（BOM）・人間が組める組図／組立資料**までを一気通貫でビルドする。

---

## 1. 背景と課題意識

AIに汎用3D CADを直接描かせる従来アプローチには、実務・ロボット製作の視点で致命的なギャップがある。

1. **「何買えばいいねん？鋳物作る気か？」問題**
   - 一体成型の謎形状が出力され、市販部品（アルミフレーム・モーター・ベアリング・ネジ）と噛み合わず、加工も購入もできない。
2. **図面とBOM（部品表）の乖離**
   - 3Dモデルと発注リストが別管理になり、ブラケット・先入れナット・ボルトの本数や長さの数え間違い・買い忘れが起きる。
3. **カタログ保守と地域サプライヤー依存の問題**
   - 全メーカーの全型番を自前DBで抱えると必ず腐る。またメカ部品は地域ごとの入手性（日本ならミスミ・タカチ・SUS、北米ならMcMaster-Carr等）に強く依存する。
4. **メーカー公式STEPの再配布制約**
   - 多くの国内FA・筐体メーカーの公式CADデータは利用規約上「第三者への再配布禁止」であり、OSSリポジトリへそのままコミットできない。
5. **リモート／スマホ確認の重さ**
   - 外出先やスマホから重いWebGL 3Dビューアを操作するのは現実的ではない。

---

## 2. 設計原則（4つの柱）

### 原則1：BOM-First / Single Source of Truth
- パーツをアセンブリへ配置した瞬間に、**3D形状・Joint（接続点）・質量・メーカー型番・必要締結部品（ボルト／ナット）**が同一の定義から同時に決まる。
- 例：コーナーブラケットを1個置けば、`HNTT5-5`（ナット）×2・`BCB5-10`（ボルト）×2 が自動でBOMへ展開される（MISUMI FRAMESの発想をメーカー横断化）。

### 原則2：メンテ地獄・再配布問題を避ける「4層パーツ戦略 ＋ 地域カタログ分離」
すべての部品を同じ方法で管理せず、性質に応じて4つのレイヤーに分ける（すべて同一の `load_part()` / `part.yaml` インターフェースで扱う）。また、**エンジン本体（`mechmake/`）と地域・メーカー依存のカタログ（`catalog/`）を疎結合に分離**し、まずは日本語・日本国内サプライヤーで実用を突き詰めつつ、海外ユーザーはフォークや地域カタログ差し替えで展開できるようにする。

| 層 | 対象パーツ | 管理方式 | メンテコスト |
|---|---|---|---|
| **Layer 1：不変の標準規格** | 2020/3030アルミフレーム断面、JIS M3〜M6ボルト・ナット、NEMA17/23、608系ベアリング等 | `build123d` パラメトリック関数（長さ等を動的指定） | ほぼゼロ（20年寸法が変わらない） |
| **Layer 2：直リンク公開STEPメーカー** | ROBOTIS（DYNAMIXELサーボ・ホーン・フレーム）、goBILDA、マイコン基板（RPi / M5Stack等） | `part.yaml` の `direct_url` から初回1回だけフェッチしてローカルキャッシュ（`.gitignore`） | 低（公式寸法そのまま） |
| **Layer 3：国内FA・筐体定番（Just-in-Time）** | ミスミ、SUS、タカチ電機工業、NBK、オリエンタルモーター、EasyEDA Pro出力基板STEP等 | `part.yaml` レシピのみGit管理。案件で使う部品の公式STEPだけを各自手動DLしてローカルキャッシュへ配置（`.gitignore`） | 最小（使う分だけ増える・規約準拠） |
| **Layer 4：独自3DP／特注パーツ（拡張枠）** | 変換ブラケット、センサーマウント、ケーブルクリップ、基板ホルダ、カスタムリンク等（将来は板金・切削も可） | `build123d` スクリプト（パラメトリック）＋`part.yaml` で登録・再利用 | 自社／OSS資産として蓄積 |

#### 公式STEPの権利・キャッシュ・外形Proxy設計
- **Gitに含めるのは `part.yaml` レシピのみ**とし、`*.step` / `*.stp` 実体は `.gitignore` で全面除外する（誤コミット防止）。
- ビルドごとの自動アクセスやログイン必須サイトのスクレイピングは一切行わない。
  - `fetch.mode: "direct_url"`: 公式の公開直リンクから初回1回だけ取得しローカルキャッシュへ保存。
  - `fetch.mode: "manual"`: 公式ダウンロードページのURLとローカル配置先を案内し、ユーザーが手動配置。
- **外形フォールバック（Proxy）**: 公式STEPがローカルに未配置でも、`part.yaml` の `fallback`（外形寸法の箱／円柱）と正確な `joints` 定義により仮モデルで即ビルド・BOM生成・4面図確認が可能。公式STEPを配置した瞬間に実形状へ自動差し替えされる。

### 原則3：AI自己修正ループ（物理検証の自動化）
- ビルドのたびに以下を自動実行し、構造化ログでAIへフィードバックする。
  - **総当たり干渉チェック**（バウンディングボックス粗判定 → B-rep交差体積 `0.00 mm³` 確認）
  - **総質量・重心（CoM）算出**
  - **クリアランス／配置検証**（T溝嵌合キー、ボルト穴ピッチ整合など）

### 原則4：スマホ完結の「軽量・高品質ビジュアル確認」
- 日常の設計レビューは重い3Dビューアを必須とせず、**色分け・陰影・輪郭線付きの4面図PNG／ズーム図／断面図／分解図**を自動レンダリングしてチャット／レポートで即確認する。
- 実製造用の **全体STEP・3DPパーツ単体STL・発注用BOM（CSV/Markdown）** は裏側で常時生成しておく。

---

## 3. 全体ワークフローイメージ

```mermaid
flowchart LR
    A["パーツライブラリ<br/>(part.yaml レシピ + ローカルSTEPキャッシュ + 不変規格 + 独自3DP)"] --> B["アセンブリ定義<br/>(Joint接続 + 案件固有の3DPつなぎ生成)"]
    B --> C["build123d ビルド & 検証<br/>(干渉チェック / 重心 / BOM展開)"]
    C -->|干渉あり・NG| B
    C -->|PASS| D["MechMake ビルド成果物一式<br/>・メーカー別発注リスト (BOM CSV/MD/JSON)<br/>・組図 / 色付き4面図 / 分解図 PNG・PDF<br/>・全体アセンブリ STEP<br/>・印刷姿勢適用済み 3DP用 STL"]
```

---

## 4. 第一ステップ：公式STEPレシピを含むパーツライブラリ基盤構築

最初に巨大なアプリやMCPサーバーは作らず、**「信頼できる実寸パーツ（公式STEP＋不変規格＋独自3DP）を統一インターフェースで呼び出し、自動でBOMと検証が回る土台」**を最優先で構築する。

### 4.1 ディレクトリ構成

```text
MechMake/
├── docs/
│   ├── concept.md                # 本ドキュメント
│   ├── conventions.md            # 座標系・STEP非破壊正規化・Joint規約
│   ├── development.md            # Docker 開発基盤 ＆ ローカル環境ガイド
│   └── development_rules.md      # 命名・テスト・Git・CAD実装の開発ルール
├── mechmake/                     # ビルドシステム本体（メーカー・地域非依存）
│   ├── schemas/
│   │   └── part.schema.json      # part.yaml のバリデーションスキーマ（パッケージ同梱）
│   ├── spec.py / registry.py     # part.yaml 検証・カタログ探索
│   ├── transform.py / inspector.py # STEP 非破壊正規化・BBox/Proxy 検査
│   ├── loader.py                 # load_part("robotis:xl430_w250") / キャッシュ＆Proxy解決
│   ├── assembly.py               # アセンブリ管理・干渉チェック・質量/重心・3DP単体STL出力
│   ├── bom.py                    # 締結部品・インサート自動展開つき BOM 集計 (CSV/MD/JSON)
│   └── renderer.py               # 色付き4面図 / ズーム / 断面図 PNG レンダラ
├── catalog/
│   ├── parametric/               # Layer 1: 不変規格 (build123d 生成関数)
│   ├── step/                     # Layer 2 & 3: 公式STEP用 part.yaml レシピ (STEP実体は .gitignore)
│   ├── custom_3dp/               # Layer 4: 再利用可能な独自3DPパーツ資産
│   └── bom_only/                 # BOM専用品（3D省略・インサート/消耗品等）
├── cache/                        # ローカルSTEPキャッシュ (.gitignore)
├── history/                      # 開発経緯・検証記録 (part01.md ...)
└── examples/                     # 動作確認用サンプルアセンブリ
```

### 4.2 `part.yaml` 定義フォーマット例

#### 公式STEPパーツ（Layer 2 / 3）

```yaml
id: "robotis:xl430_w250"
name: "DYNAMIXEL XL430-W250-T"
vendor: "ROBOTIS"
part_number: "902-0136-000"
category: "actuator"
source:
  type: "step"
  file: "model.step"
  official_url: "https://emanual.robotis.com/docs/en/dxl/x/xl430-w250/"
  fetch:
    mode: "manual"                # "direct_url" または "manual"
  fallback:
    shape: "box"
    size_mm: [28.5, 46.5, 34.0]
    offset_mm: [0.0, 0.0, 0.0]

physical:
  mass_g: 57.2
  color: [0.16, 0.17, 0.20]

joints:
  horn_axis:
    type: "revolute"
    origin: [0.0, 0.0, 12.0]
    axis: [0.0, 0.0, 1.0]
  bottom_mount:
    type: "rigid"
    origin: [0.0, 0.0, -24.0]
    x_dir: [1.0, 0.0, 0.0]
    z_dir: [0.0, 0.0, -1.0]

required_fasteners:
  - part_id: "jis:shcs_m2_8"
    qty: 8
    note: "ボディ固定用"

procurement:
  suppliers:
    - name: "ROBOTIS Japan / Switch Science"
      sku: "902-0136-000"
      approx_price_jpy: 8500
```

#### 独自3DPパーツ（Layer 4）

```yaml
id: "custom_3dp:nema17_2020_mount"
name: "2020フレーム用 NEMA17 モーターマウント"
vendor: "3D-PRINT"
category: "mount"
source:
  type: "parametric"
  file: "model.py"
  entry: "build"
  default_params:
    wall_thickness: 6.0
    slot_clearance: 0.3

manufacturing:
  process: "fdm_3dp"              # 将来的に "cnc_2d" / "sheet_metal" 等にも拡張可能
  material: "PETG"
  layer_height_mm: 0.2
  infill_pct: 30
  supports_required: false
  print_orientation: [0, 0, 0]    # スライサー向け単体STL出力時の回転姿勢 (deg)

required_fasteners:
  - part_id: "misumi:hntt5_5"
    qty: 2
    note: "2020フレーム固定用先入れナット"
  - part_id: "jis:shcs_m5_12"
    qty: 2
  - part_id: "generic:insert_m3_5"
    qty: 4
    note: "ヒートセットインサートナット"
```

### 4.3 Step 1 で最初に揃える最小パーツセット（MVPカタログ）

1. **構造・フレーム（Layer 1 パラメトリック）**
   - MISUMI `HFS5-2020` アルミフレーム（任意長さ、`LinearJoint` 4面T溝つき）
   - MISUMI `HBLFSN5` コーナーブラケット（ナット・ボルト自動展開つき）
   - JIS M3 / M4 / M5 六角穴付きボルト・ナット・インサートナット
2. **アクチュエータ（Layer 2 公式STEPレシピ / Layer 1）**
   - ROBOTIS DYNAMIXEL 1〜2機種（例：`XL430-W250` 等のレシピ＋外形Proxy）
   - NEMA17 ステッピングモーター（パラメトリックまたはレシピ）
3. **筐体・電装（Layer 2 & 3 公式STEPレシピ）**
   - タカチ電機工業の定番ケース 1〜2機種（レシピ＋外形Proxy）
   - マイコンボード（M5Stack / Raspberry Pi 等）＋ EasyEDA Pro 基板STEP連携
4. **独自3DPパーツ（Layer 4 テンプレート）**
   - 2020 T溝マウント用テンプレート（T溝位置決めキー＋M5穴＋印刷姿勢・STL書き出し対応）
   - NEMA17用／ケース用のサンプル独自3DPパーツ 1〜2点

### 4.4 Step 1 の完了条件（Definition of Done）
- [ ] `load_part("vendor:part_id")` で公式STEP・パラメトリック・独自3DPパーツを同じ手順で `Joint` 付き `Part` としてロードできる
- [ ] 公式STEPが未配置でも外形Proxyで仮ビルドでき、配置すれば自動で実形状に切り替わる
- [ ] 既存の公式STEPを取り込んで、T溝フレームや独自3DPブラケットと `attach()` で組み立てられる
- [ ] 独自3DPパーツを `catalog/custom_3dp/` へプラグイン的に追加でき、ビルド時に印刷姿勢適用済みの単体STLが自動出力される
- [ ] 総当たり干渉チェック（`0.00 mm³`）、概算質量・重心、付属ネジ・インサート展開込みBOMが自動出力される
- [ ] パーツ色分け＋陰影＋凡例つきの4面図PNGが1〜2秒で自動生成される

---

## 5. 技術メモ ＆ 検証済み環境事項

### 5.1 初期 PoC（`build123d 0.14.0` / WSL2 Docker `build123d-mcp`）での確認
- **パフォーマンス**：15パーツのアセンブリ生成 `0.17秒` ＋ 総当たり干渉チェック `0.05秒` ＋ STEP/STL/GLB/PNG出力込み `1.17秒` で完了。実用上まったく問題ない速度。
- **色保持とレンダリング**：現行 `build123d-mcp` の `model.glb` はSTL経由で単色化される。自前レンダラ（または `build123d` ネイティブ `export_gltf()`）によりパーツ別カラー＋陰影＋輪郭線を維持できる。

### 5.2 Phase 0 自己完結 Docker 基盤 ＆ 実 STEP 7点検証（`build123d 0.15.0`）での確認・更新
- **完全自己完結の Docker 基盤**：ローカル専用の `build123d-mcp` ブリッジには依存せず、リポジトリ同梱の `Dockerfile` / `compose.yaml` / `Makefile`（Python 3.12 + `build123d>=0.14.0,<0.16`）だけで誰でもビルド・テストを再現できる構成を確立（詳細は [docs/development.md](development.md)）。
- **OCCT バックエンド両対応パッチ（`nanocct` / `OCP`）**：
  - `build123d 0.15.0` は OCCT バインディングを `OCP` から `nanocct`（`nanobind` ベース）へ移行したが、内部の Boolean 演算は引き続き `SetRunParallel(True)` を呼び出す。
  - `mechmake/_occt_patch.py` により `import mechmake` 時に `nanocct` / `OCP` の両方で `SetRunParallel(False)` を強制し、`atexit` で復元することで WSL2 Docker デッドロック回避と `nanobind` 終了時のリーク警告ゼロを両立した。
- **Joint API**：`Joint.connect_to()` ではなく **`parent_joint.attach(child_joint)`** を採用（非推奨警告なしを確認済み）。
- **座標系・STEP 非破壊正規化規約**：生 STEP は改変せず `part.yaml` の `source.transform`（`scale` → `rotation_deg` → `anchor` → `offset_mm`）で正規化する。実在メーカー STEP 5点（121ソリッド・3,800面超）の統合テストで Proxy との誤差 `<= 0.0004 mm` を実証済み（詳細は [docs/conventions.md](conventions.md)）。
- **実 STEP パフォーマンス知見（2段階ビルド ＆ O(N) 粗判定）**：
  - `bounding_box()` の既定 `optimal=True` を O(N²) 回呼ぶと非干渉でも数秒かかるため、干渉チェックの粗判定は **O(N) で事前計算した `bounding_box(optimal=False)`** を必須とする。
  - Proxy モード（0.03秒）での高速反復と、実 STEP モードでの最終検証・出力（GLB テッセレーション精度制御込み）の2段階運用を採用する。
- **軽量4面図レンダラ（追加依存ゼロ）**：OpenGL / VTK 等の重い描画依存を入れず、`build123d` テッセレーション ＋ `numpy` Zバッファ ＋ 輪郭/稜線抽出 ＋ `Pillow`（＋日本語フォント）のみで、スマホ即確認できる 50KB 級の色分け・陰影・凡例付き4面図 PNG をヘッドレス生成できることを実証済み。

---

## 6. 今後のロードマップ

1. **Step 1**：`MechMake` の核となるパーツライブラリ基盤、`part.yaml` ローダー（キャッシュ／Proxy解決含む）、干渉チェック、自動BOM展開、色付き4面図レンダラの構築
2. **Step 2**：実在する1台のお題（据え付け治具・検査架台・小型ロボット＋EasyEDA基板等）を `MechMake` でエンドツーエンド設計し、組図・発注リスト・3DP STL出力〜実組立まで検証
3. **Step 3**：`mechmake build` / `mechmake fetch` / `mechmake bom` / `mechmake draw`（組図＋バルーン番号＋発注表PDF出力）のCLI／スキル／軽量MCP化
