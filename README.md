# tama-forest

東京都多摩地域の森林データをPython×QGISで分析するプロジェクト。

点群データ（LiDAR）から樹高・材積・炭素蓄積量を推定し、多摩産材の普及活動に活用できるデータ基盤を目指す。

## 背景

- 東京都が多摩・島しょ地域の高精度3次元点群データを無償公開（CC BY 4.0）
- GIS・AIを活用した林業DXの可能性を個人プロジェクトとして検証

## プロジェクト構成

```
tama-forest/
├── data/
│   ├── raw/        ← 東京都オープンデータ（点群・グリッド等）
│   └── processed/  ← 加工後のデータ
├── notebooks/      ← チュートリアル・分析ノートブック
├── scripts/        ← PyQGIS・Pythonスクリプト
└── docs/           ← メモ・調査結果
```

## 使用データ

| データ | 提供元 | ライセンス |
|--------|--------|-----------|
| 多摩・島しょ地域 3次元点群データ | [東京都オープンデータカタログ](https://catalog.data.metro.tokyo.lg.jp/dataset/t000029d0000000020) | CC BY 4.0 |

## 環境構築

```bash
git clone https://github.com/<your-username>/tama-forest.git
cd tama-forest
uv sync
```

## ノートブック

| ファイル | 内容 |
|---------|------|
| [01_laspy_tutorial.ipynb](notebooks/01_laspy_tutorial.ipynb) | LASファイルの読み込みと基本操作 |
| [02_visualize_height.ipynb](notebooks/02_visualize_height.ipynb) | 点群から樹高マップを生成・可視化 |
| [03_export_geotiff.ipynb](notebooks/03_export_geotiff.ipynb) | GeoTIFF出力とQGISで地図上に重ねる |
| [04_tree_detection.ipynb](notebooks/04_tree_detection.ipynb) | ガウスフィルター+局所最大値法で樹頂点検出・本数カウント |
| [05_carbon_estimation.ipynb](notebooks/05_carbon_estimation.ipynb) | 材積・炭素貯蔵量・概算金額の推定・GeoPackage出力 |

## 生成データ

| ファイル | 内容 |
|---------|------|
| data/processed/height_map.tif | 御岳山の樹高GeoTIFF（EPSG:6677） |
| data/processed/mitake_trees.gpkg | 樹木ポイントデータ（樹高・材積・炭素量属性付き） |
| data/processed/mitake_carbon.tif | 炭素量ラスター（QGIS可視化用） |

## 成果物サンプル

![樹高分布](assets/mitake_height_distribution.png)
![樹木検出](assets/mitake_tree_detection.png)
![炭素量推定](assets/mitake_carbon_estimation.png)

## 関連記事（Zenn）

- [東京都の点群データをPythonで読んでみた【林業×AI×GIS #1】](https://zenn.dev/niikun/articles/dd5fc75878d023)
- [点群から樹高マップを作る【林業×AI×GIS #2】](https://zenn.dev/niikun/articles/f2c78336dc6cac)
- [樹高マップをQGISで地図に重ねる【林業×AI×GIS #3】](https://zenn.dev/niikun/articles/fe37d88ce6f4a5)
- [樹木を数える【林業×AI×GIS #4】](https://zenn.dev/niikun/articles/82a62c6dc94e08)
- [木の炭素量を計算して、お金に換算してみた【林業×AI×GIS #5】](https://zenn.dev/niikun/articles/c8458a8343f2b4)

## ライセンス

コード：MIT
データ：各データの利用規約に従う（東京都オープンデータはCC BY 4.0）
