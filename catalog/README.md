# MechMake Part Catalog

パーツカタログは性質に応じて3つのディレクトリに分かれています（いずれも共通の `part.yaml` インターフェースで扱われます）。

- `parametric/` — **Layer 1**: 不変の標準規格（アルミフレーム断面、JISボルト/ナット、NEMAモーター等）の `build123d` パラメトリック生成関数
- `step/` — **Layer 2 & 3**: 市販メーカー公式STEP用の `part.yaml` レシピ（`*.step` 実体は `.gitignore` 対象で、ローカルキャッシュに格納）
- `custom_3dp/` — **Layer 4**: 再利用可能な独自3DPパーツ資産（`part.yaml` ＋ `model.py`）

他地域のサプライヤー向けにカタログを拡張・差し替える場合は、このディレクトリ配下にベンダー／地域ごとのレシピを追加してください。
