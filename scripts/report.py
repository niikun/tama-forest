"""
分析結果をMarkdownサマリーとして出力する。
"""

import geopandas as gpd
from datetime import date
from pathlib import Path


GRID_SIZE = 50  # hazard_overlay.py と同じ値


def run(out_dir: Path, area_name: str, las_path: Path | None = None) -> Path:
    """
    reports/<name>/summary.md を生成する。

    Returns:
        summary.md のパス
    """
    trees_path = out_dir / "trees.gpkg"
    grid_path  = out_dir / "grid.gpkg"

    trees = gpd.read_file(str(trees_path))
    grid  = gpd.read_file(str(grid_path))

    n_trees      = len(trees)
    total_vol    = trees["volume_m3"].sum()
    total_carbon = trees["carbon_t"].sum()
    total_price  = trees["price_jpy"].sum()
    total_credit = trees["credit_jpy"].sum()
    avg_height   = trees["height_m"].mean()
    max_height   = trees["height_m"].max()

    with_trees = grid[grid["tree_count"] > 0]
    total_ha   = len(with_trees) * GRID_SIZE ** 2 / 10000
    hazard_ha  = len(grid[grid["in_hazard"] & (grid["tree_count"] > 0)]) * GRID_SIZE ** 2 / 10000
    threshold  = float(grid["threshold"].iloc[0])

    cat_summary = {}
    for cat in grid["category"].unique():
        if cat == "樹木なし":
            continue
        n  = (grid["category"] == cat).sum()
        ha = n * GRID_SIZE ** 2 / 10000
        label = cat.replace("\n", " ")
        cat_summary[label] = ha

    lines = [
        f"# {area_name} 森林分析レポート",
        f"",
        f"**生成日**: {date.today()}  ",
        f"**LASファイル**: `{las_path.name if las_path else 'N/A'}`",
        f"",
        f"---",
        f"",
        f"## 樹木検出結果",
        f"",
        f"| 指標 | 値 |",
        f"|------|----|",
        f"| 検出本数 | {n_trees:,} 本 |",
        f"| 平均樹高 | {avg_height:.1f} m |",
        f"| 最大樹高 | {max_height:.1f} m |",
        f"| 検出エリア合計 | {total_ha:.1f} ha |",
        f"",
        f"## 材積・炭素・金額（簡易推定）",
        f"",
        f"> ⚠️ 誤差±40〜50%の簡易推定値（スギ基準）",
        f"",
        f"| 指標 | 値 |",
        f"|------|----|",
        f"| 総材積 | {total_vol:.1f} m³ |",
        f"| 炭素貯蔵量 | {total_carbon:.1f} t-CO2 |",
        f"| 木材概算金額 | {total_price:,.0f} 円 |",
        f"| J-クレジット価値 | {total_credit:,.0f} 円 |",
        f"",
        f"## 土砂災害警戒区域 × 樹木密度（4分類）",
        f"",
        f"**密林閾値**: {threshold:.0f} 本/ha 以上",
        f"うち警戒区域内: {hazard_ha:.1f} ha（全体の {hazard_ha / total_ha * 100:.0f}%）",
        f"",
        f"| カテゴリ | 面積 |",
        f"|---------|------|",
    ]
    for label, ha in cat_summary.items():
        lines.append(f"| {label} | {ha:.1f} ha |")

    lines += [
        f"",
        f"## 推奨アクション",
        f"",
    ]

    red_ha    = cat_summary.get("警戒区域・疎林 （保全・植林優先）", 0)
    orange_ha = cat_summary.get("区域外・密林 （間伐の優先候補）", 0)
    if red_ha > 0:
        lines.append(f"1. **保全・植林優先** ({red_ha:.1f} ha): 警戒区域内で樹木が少ない。土砂流出リスクが高い。")
    if orange_ha > 0:
        lines.append(f"2. **間伐優先** ({orange_ha:.1f} ha): 密林だが警戒区域外。材積出荷と林内環境改善を優先。")

    lines += [
        f"",
        f"---",
        f"",
        f"*このレポートは tama-forest pipeline により自動生成されました*",
    ]

    summary_path = out_dir / "summary.md"
    summary_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"[report] サマリー保存: {summary_path}")
    return summary_path
