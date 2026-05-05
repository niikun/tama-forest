# tama-forest

東京都多摩地域の森林データをPython×QGISで分析するプロジェクト。

LiDAR点群データから樹高・材積・炭素蓄積量を推定し、土砂災害警戒区域との重ね合わせにより
間伐・保全の優先エリアを自動判定する。多摩産材の普及活動に活用できるデータ基盤を目指す。

## 背景

- 東京都が多摩・島しょ地域の高精度3次元点群データを無償公開（CC BY 4.0）
- 国交省 国土数値情報の土砂災害警戒区域データ（A33）と組み合わせて防災×林業の分析を実現
- GIS・Pythonを活用した林業DXの可能性を検証

## クイックスタート

```bash
git clone https://github.com/<your-username>/tama-forest.git
cd tama-forest
uv sync

# LASファイルを data/raw/ に配置後、1コマンドで全分析
uv run pipeline.py --las data/raw/09KC7495.las --name 御岳山
```

**出力例（51秒で生成）:**

```
reports/御岳山/
├── height_map.tif    樹高GeoTIFF（EPSG:6677）
├── trees.gpkg        樹木ポイント（樹高・材積・炭素量・金額）
├── grid.gpkg         50mグリッド（4分類付き）
├── hazard_map.png    土砂災害×密度マップ
└── summary.md        テキストレポート
```

## パイプライン

```
LASファイル（300〜500MB）
    ↓ [1] 樹木抽出
  樹高GeoTIFF + 樹木ポイント（本数・樹高）
    ↓ [2] 炭素・材積推定
  材積(m³) / 炭素量(t-CO2) / 木材金額 / J-クレジット価値
    ↓ [3] 土砂災害オーバーレイ
  4分類グリッド（50m）
    ↓ [4] レポート生成
  hazard_map.png + summary.md（〜1.3MB）
```

### 4分類の意味

| カテゴリ | 推奨アクション |
|---------|-------------|
| 🔵 警戒区域・密林 | 森林が防災機能を発揮中。現状維持 |
| 🔴 警戒区域・疎林 | 土砂流出リスク高。**保全・植林優先** |
| 🟠 区域外・密林  | **間伐の優先候補**。材積出荷と林内改善 |
| ⚪ 区域外・疎林  | 現状維持でOK |

### オプション

```bash
# LASを削除しない（デフォルトは処理後に自動削除）
uv run pipeline.py --las data/raw/09KC7495.las --name 御岳山 --keep-las

# 都道府県コード指定（デフォルト: 13=東京都）
uv run pipeline.py --las data/raw/09KC7495.las --name 御岳山 --pref 13

# 出力先を変更
uv run pipeline.py --las data/raw/09KC7495.las --name 御岳山 --out-dir output
```

### データサイズ

| データ | サイズ | 備考 |
|--------|--------|------|
| 入力 LAS | 300〜500 MB | 処理後に自動削除 |
| 出力（エリアごと） | 〜1.5 MB | 永続保存 |
| 土砂災害SHP（東京都全域） | 25 MB | `reports/_shared/` に1回だけDL・再利用 |

## プロジェクト構成

```
tama-forest/
├── pipeline.py          ← メインエントリーポイント（ここを実行する）
├── scripts/
│   ├── extract_trees.py   LAS → 樹高GeoTIFF + 樹木GeoPackage
│   ├── estimate_carbon.py 材積・炭素量・金額推定
│   ├── hazard_overlay.py  土砂災害警戒区域 × 樹木密度の重ね合わせ
│   └── report.py          Markdownサマリー生成
├── notebooks/           ← 分析の過程を記録したJupyterノートブック
├── reports/             ← パイプライン出力（.gitignore除外）
│   ├── _shared/           土砂災害SHP（都道府県単位で共有）
│   └── <エリア名>/        エリアごとの成果物
├── data/
│   ├── raw/             ← LASファイル置き場（.gitignore除外）
│   └── processed/       ← 旧来の処理済みデータ（.gitignore除外）
└── pyproject.toml
```

## ノートブック（分析の記録）

| ファイル | 内容 |
|---------|------|
| [01_laspy_tutorial.ipynb](notebooks/01_laspy_tutorial.ipynb) | LASファイルの読み込みと基本操作 |
| [02_visualize_height.ipynb](notebooks/02_visualize_height.ipynb) | 点群から樹高マップを生成・可視化 |
| [03_export_geotiff.ipynb](notebooks/03_export_geotiff.ipynb) | GeoTIFF出力とQGISで地図上に重ねる |
| [04_tree_detection.ipynb](notebooks/04_tree_detection.ipynb) | ガウスフィルター＋局所最大値法で樹頂点検出 |
| [05_carbon_estimation.ipynb](notebooks/05_carbon_estimation.ipynb) | 材積・炭素量・金額推定・GeoPackage出力 |
| [06_hazard_overlay.ipynb](notebooks/06_hazard_overlay.ipynb) | 土砂災害警戒区域 × 樹木密度オーバーレイ |

## LASデータの取得

東京都デジタルツイン3Dビューアからダウンロード:

1. [3Dビューア](https://3dview.tokyo-digitaltwin.metro.tokyo.lg.jp/) にアクセス
2. 「データを追加」→「点群データ」→「LP点群ダウンロード」
3. 区市町村名を選択し、対象の図郭（青枠）をクリックしてDL
4. ダウンロードしたLASを `data/raw/` に配置

| タイル | エリア | 用途 |
|--------|--------|------|
| `09KC7495.las` | 御岳山（山地） | メイン分析 |
| `09KC8706.las` | 河辺駅周辺（市街地） | 比較分析 |

## 使用データ・ライセンス

| データ | 提供元 | ライセンス |
|--------|--------|-----------|
| 多摩地域 3次元点群データ | [東京都オープンデータカタログ](https://catalog.data.metro.tokyo.lg.jp/dataset/t000029d0000000020) | CC BY 4.0 |
| 土砂災害警戒区域 A33 | [国土数値情報](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-A33.html) | 国土数値情報利用規約 |

## 推定係数（スギ基準）

| 係数 | 値 | 備考 |
|------|-----|------|
| 形数 | 0.45 | 幹の形状補正 |
| 容積密度 | 380 kg/m³ | |
| バイオマス拡大係数 | 1.5 | 枝・根を含む |
| 炭素含有率 | 0.5 | |
| 材価 | 10,000 円/m³ | スギA材概算 |
| クレジット価格 | 2,500 円/t-CO2 | J-クレジット概算 |

> ⚠️ 推定誤差は±40〜50%。現地調査の補完データとしての利用を推奨。

## 関連記事（Zenn）

- [東京都の点群データをPythonで読んでみた【林業×AI×GIS #1】](https://zenn.dev/niikun/articles/dd5fc75878d023)
- [点群から樹高マップを作る【林業×AI×GIS #2】](https://zenn.dev/niikun/articles/f2c78336dc6cac)
- [樹高マップをQGISで地図に重ねる【林業×AI×GIS #3】](https://zenn.dev/niikun/articles/fe37d88ce6f4a5)
- [樹木を数える【林業×AI×GIS #4】](https://zenn.dev/niikun/articles/82a62c6dc94e08)
- [木の炭素量を計算して、お金に換算してみた【林業×AI×GIS #5】](https://zenn.dev/niikun/articles/c8458a8343f2b4)

## 作者

niikun — LiDAR×GIS・ブロックチェーン×AI など他のプロジェクトは [niikun.net](https://niikun.net) にまとめています。

## ライセンス

コード：MIT
データ：各データの利用規約に従う（東京都オープンデータはCC BY 4.0）
