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

## 関連記事（Zenn）

- [東京都の点群データをPythonで読んでみた【林業×AI×GIS #1】](https://zenn.dev/niikun/articles/dd5fc75878d023)

## ライセンス

コード：MIT
データ：各データの利用規約に従う（東京都オープンデータはCC BY 4.0）
