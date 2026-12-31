# MechMake

**実在パーツ＆BOM駆動ハードウェア・ビルドシステム（`Make` for Mechanical Systems）**

> *For international visitors:* MechMake is primarily developed in Japanese with Japanese suppliers in mind (MISUMI, TAKACHI, SUS, ROBOTIS, etc.). However, the build engine is vendor- and region-agnostic — **feel free to fork or plug in a regional catalog** (e.g., McMaster-Carr, 80/20, Bosch Rexroth) to match your local supply chain.

---

## What is MechMake?

**MechMake** は「3Dの絵を描くCAD」を超える、**実世界ハードウェアのためのビルドシステム**です。

「鋳物みたいな作れない謎3D」をゼロから描くのではなく、**ミスミ・SUS・タカチ・ROBOTIS等の『実在して買える市販パーツ（公式STEP＋不変規格）』**を骨格・主機構に据え、**市販品同士を繋ぐ最小限の独自3DP／加工パーツだけ**を [`build123d`](https://github.com/gumyr/build123d) で生成します。

FA装置・据え付け産業用ライン・検査治具・試験機・ロボットまでを射程に、以下を一気通貫でビルドすることを目指します。

- 干渉検証済み（交差体積 `0.00 mm³`）3Dアセンブリ（STEP）
- 印刷姿勢適用済みの3Dプリント用単体ファイル（STL）
- 締結部品・インサートまで自動展開されたメーカー別発注リスト（BOM: CSV / Markdown / JSON）
- スマホから即レビューできる色分け・陰影付きの4面図／ズーム図／断面図／組図（PNG / PDF）

詳細な構想・背景・ロードマップは [docs/concept.md](docs/concept.md) を参照してください。

---

## 設計の4つの柱

1. **BOM-First / Single Source of Truth**
   - パーツをアセンブリへ配置した瞬間に、3D形状・Joint（接続点）・質量・メーカー型番・必要締結部品（ボルト／先入れナット等）が単一の定義（`part.yaml`）から決まります。
2. **4層パーツ戦略 ＋ 地域カタログ分離**
   - エンジン本体とパーツカタログを疎結合に分離し、すべての部品を同一の `load_part("vendor:part_id")` インターフェースで扱います。
   - **Layer 1（不変の標準規格）**: 2020フレーム断面、JISボルト/ナット、NEMA17等（`build123d` パラメトリック生成）
   - **Layer 2（直リンク公開STEP）**: ROBOTIS DYNAMIXEL、マイコン基板等（初回1回だけフェッチしてローカルキャッシュ）
   - **Layer 3（国内FA・筐体定番）**: ミスミ、SUS、タカチ、NBK、EasyEDA Pro基板STEP等（使う部品だけローカルへ配置）
   - **Layer 4（独自3DP／特注パーツ）**: 自作マウント・変換ブラケット等をファーストクラス資産として登録・再利用
3. **AI自己修正ループ（物理検証の自動化）**
   - ビルドごとに総当たり干渉チェック、総質量・重心（CoM）算出、クリアランス検証を実行し、構造化ログでフィードバックします。
4. **軽量ビジュアル確認**
   - 重いWebGLビューアを必須とせず、色分け・陰影・輪郭線付きの4面図や断面図PNGを自動生成します。

---

## メーカー公式STEPファイルの扱い（権利・キャッシュ方針）

多くのメーカー公式STEPデータ（ミスミ・タカチ等）は利用規約上**再配布禁止**です。  
そのため MechMake では、**「レシピはOSS共有、STEP実体は各自ローカル管理」**というクリーンな方針を採っています。

- **Gitリポジトリにコミットするもの**: `part.yaml`（型番・Joint座標・質量・付属ネジ・公式DL先URL・簡易外形）とエンジン・独自3DPスクリプトのみ。
- **`.gitignore` で除外するもの**: すべての `*.step` / `*.stp` 実体およびローカルキャッシュ（`cache/`, `local_catalog/`）。
- **2つの取得モード**:
  - **直リンク公開品（`direct_url`）**: 初回のみフェッチしてローカルキャッシュへ保存（2回目以降はオフライン再利用）。
  - **ログイン必須／手動DL品（`manual`）**: 公式ダウンロードページのURLと配置先を案内し、ユーザーが手動取得してローカル配置（自動スクレイピングや巡回クロールは行いません）。
- **外形フォールバック（Proxy）**: 公式STEPが未配置でも、`part.yaml` の簡易外形（バウンディングボックス等）と正確なJoint位置を使って仮ビルド・BOM生成・4面図確認がそのまま動作します。

---

## リポジトリ構成

```text
MechMake/
├── docs/
│   ├── bug_list.md               # 発見バグリスト (BUG-xxx)
│   ├── concept.md                # 詳細コンセプト・技術メモ・ロードマップ
│   ├── conventions.md            # 座標系・STEP非破壊正規化・Joint規約
│   ├── development.md            # Docker 開発基盤 ＆ ローカル環境ガイド
│   ├── development_rules.md      # 命名・テスト・Git・CAD実装の開発ルール
│   ├── feature_requests.md       # 機能要望リスト (FEAT-xxx)
│   └── stress_builds.md          # バグ炙り出し制作チェックリスト
├── mechmake/                     # ビルドシステム本体（メーカー・地域非依存）
│   └── schemas/
│       └── part.schema.json      # part.yaml バリデーション用 JSON Schema（パッケージ同梱）
├── catalog/                      # パーツカタログ（地域・サプライヤー別に拡張/フォーク可能）
│   ├── parametric/               # Layer 1: 不変規格 (build123d 生成関数)
│   ├── step/                     # Layer 2 & 3: 公式STEP用 part.yaml レシピ (STEP実体は .gitignore)
│   ├── custom_3dp/               # Layer 4: 再利用可能な独自3DPパーツ資産
│   └── bom_only/                 # BOM専用品（3D省略・インサート/消耗品等）
├── examples/                     # サンプルアセンブリ
├── history/                      # 開発経緯・設計判断・検証記録 (part01.md ...)
├── tests/                        # モジュール1対1対応の自動テスト
├── Dockerfile                    # 完全自己完結の build123d 実行・開発イメージ
├── compose.yaml                  # ホスト編集即反映の Docker Compose 設定
├── Makefile                      # make build / test / lint / check / shell
├── pyproject.toml
├── LICENSE
└── README.md
```

---

## クイックスタート（Docker）

ホスト環境を汚さず、誰でも同じ `build123d` 環境で実行・テストできます（詳細は [docs/development.md](docs/development.md)）。

```bash
make build   # 初回のみイメージをビルド
make check   # ruff lint + pytest スモークテストを実行
```

---

## ロードマップ

- [x] **Step 0**: コンセプト策定・`part.yaml` スキーマ定義・公開リポジトリ立ち上げ
- [ ] **Step 1（MVP）**: ローダー（`load_part`）・キャッシュ／Proxy解決・干渉チェック・自動BOM展開・色付き4面図レンダラ・最小パーツセット（2020フレーム／JIS締結／DYNAMIXEL／NEMA17／タカチケース／3DPテンプレート）
- [ ] **Step 2**: 実機1台のエンドツーエンド設計〜部品発注〜3DP出力〜実組立検証
- [ ] **Step 3**: `mechmake build / fetch / bom / draw` CLI整備、組図・バルーン番号付きPDF出力

---

## License

本リポジトリに含まれるソースコード、スキーマ、`part.yaml` レシピ、独自3DPスクリプト、ドキュメントは **[MIT License](LICENSE)** の下で公開されています。

> **サードパーティ製CADデータ（公式STEPファイル等）に関する注意**  
> ユーザーがローカル環境へダウンロード・配置して利用する各メーカー（ミスミ、タカチ電機工業、ROBOTIS、SUS 等）の公式CAD／STEPファイルは、本リポジトリの MIT License の対象外であり、各提供元の利用規約およびライセンス条件に従うものとします。
