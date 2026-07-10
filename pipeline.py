"""
多摩産材 森林分析パイプライン

使い方:
    uv run pipeline.py --las data/raw/09KC7495.las --name 御岳山
    uv run pipeline.py --las data/raw/09KC7495.las --name 御岳山 --keep-las
    uv run pipeline.py --las data/raw/09KC7495.las --name 御岳山 --pref 13

出力:
    reports/<name>/
    ├── height_map.tif    樹高GeoTIFF
    ├── trees.gpkg        樹木ポイント（材積・炭素・金額付き）
    ├── grid.gpkg         50mグリッド（4分類付き）
    ├── hazard_map.png    土砂災害×密度マップ
    └── summary.md        テキストレポート

データサイズ目安:
    入力 LAS:   300〜500 MB（処理後に自動削除）
    出力合計:   〜15 MB / エリア
    共有データ: 〜15 MB（土砂災害SHP、東京都全域・初回のみDL）
"""

import argparse
import sys
import time
from pathlib import Path

# スクリプトディレクトリをパスに追加
sys.path.insert(0, str(Path(__file__).parent / "scripts"))
import extract_trees
import estimate_carbon
import hazard_overlay
import report


def parse_args():
    p = argparse.ArgumentParser(
        description="LASファイルから森林分析レポートを自動生成する",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--las",      required=True,  help="LASファイルのパス")
    p.add_argument("--name",     required=True,  help="エリア名（出力フォルダ名になる）")
    p.add_argument("--pref",     type=int, default=13, help="都道府県コード（デフォルト: 13=東京都）")
    p.add_argument("--keep-las", action="store_true",  help="処理後にLASを削除しない")
    p.add_argument("--out-dir",  default="reports",    help="出力ルートディレクトリ（デフォルト: reports/）")
    return p.parse_args()


def main():
    args = parse_args()
    las_path   = Path(args.las).resolve()
    out_dir    = Path(args.out_dir) / args.name
    shared_dir = Path(args.out_dir) / "_shared"

    if not las_path.exists():
        print(f"ERROR: LASファイルが見つかりません: {las_path}", file=sys.stderr)
        sys.exit(1)

    las_mb = las_path.stat().st_size / 1e6
    print("=" * 55)
    print(f"  多摩産材 森林分析パイプライン")
    print(f"  エリア: {args.name}")
    print(f"  LAS:   {las_path.name} ({las_mb:.0f} MB)")
    print(f"  出力:  {out_dir}/")
    print("=" * 55)

    t0 = time.time()

    # Step 1: LAS → 樹高GeoTIFF + 樹木GeoPackage
    print(f"\n[1/4] 樹木抽出")
    chm_path, trees_path = extract_trees.run(las_path, out_dir)

    # Step 2: 材積・炭素量・金額推定
    print(f"\n[2/4] 炭素・材積推定")
    estimate_carbon.run(trees_path)

    # Step 3: 土砂災害警戒区域 × 樹木密度
    print(f"\n[3/4] 土砂災害オーバーレイ")
    hazard_overlay.run(
        trees_path=trees_path,
        out_dir=out_dir,
        shared_dir=shared_dir,
        pref_code=args.pref,
        area_name=args.name,
    )

    # Step 4: サマリーレポート
    print(f"\n[4/4] レポート生成")
    report.run(out_dir=out_dir, area_name=args.name, las_path=las_path)

    # LAS削除（オプション）
    if not args.keep_las:
        las_path.unlink()
        print(f"\n[cleanup] LAS削除完了: {las_path.name} ({las_mb:.0f} MB 解放)")

    elapsed = time.time() - t0
    print(f"\n{'=' * 55}")
    print(f"  完了! ({elapsed:.0f}秒)")
    print(f"  出力: {out_dir}/")
    print(f"    ├── trees.gpkg")
    print(f"    ├── hazard_map.png")
    print(f"    └── summary.md")
    print("=" * 55)


if __name__ == "__main__":
    main()
