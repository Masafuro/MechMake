# MechMake Part Catalog

パーツカタログは性質に応じて 4 つのレイヤーディレクトリに分かれています（いずれも共通の `part.yaml` インターフェースで扱われます）。

- `parametric/` — **Layer 1**: 不変の標準規格（アルミフレーム断面、JIS ボルト/ナット、NEMA モーター等）の `build123d` パラメトリック生成関数
- `step/` — **Layer 2 & 3**: 市販メーカー公式 STEP 用の `part.yaml` レシピ（`*.step` 実体は `.gitignore` 対象で、ローカルキャッシュに格納）
- `custom_3dp/` — **Layer 4**: 再利用可能な独自 3DP パーツ資産（`part.yaml` ＋ `model.py`）
- `bom_only/` — **BOM 専用品**: インサートナット・ワッシャー・タイラップ等、3D 配置を省略しつつ BOM に確実計上する部品（`source.type: "bom_only"`）

## ディレクトリ命名規約（必須）

すべてのレシピは `part_id = "<namespace>:<slug>"` と 1対1 で対応するディレクトリ構成に統一します：

```text
catalog/<layer>/<namespace>/<slug>/part.yaml
```

例：
- `misumi:hfs5_2020` → `catalog/parametric/misumi/hfs5_2020/part.yaml`（＋ `model.py`）
- `robotis:xl430_w250` → `catalog/step/robotis/xl430_w250/part.yaml`（実 STEP は `cache/step/robotis/xl430_w250/model.step`）
- `custom_3dp:nema17_2020_mount` → `catalog/custom_3dp/custom_3dp/nema17_2020_mount/part.yaml`
- `generic:insert_m3_5` → `catalog/bom_only/generic/insert_m3_5/part.yaml`

他地域のサプライヤー向けにカタログを拡張・差し替える場合は、この規約に沿ってベンダー／地域ごとのレシピを追加してください。
