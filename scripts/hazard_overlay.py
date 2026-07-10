"""
樹木密度と土砂災害警戒区域を重ね合わせて4分類する。

trees.gpkg + A33警戒区域SHP → grid.gpkg + hazard_map.png
"""

import zipfile
import urllib.request
import numpy as np
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import japanize_matplotlib
from shapely.geometry import box
from pathlib import Path


# --- 定数 ---
GRID_SIZE  = 50    # グリッドサイズ (m)
MARGIN     = 200   # エリア拡張マージン (m)
A33_URL    = "https://nlftp.mlit.go.jp/ksj/gml/data/A33/A33-18/A33-18_{pref:02d}_GML.zip"

CATEGORY_COLORS = {
    "警戒区域・密林\n（防災機能を発揮中）": "#2196F3",
    "警戒区域・疎林\n（保全・植林優先）":   "#F44336",
    "区域外・密林\n（間伐の優先候補）":     "#FF9800",
    "区域外・疎林\n（現状維持）":           "#9E9E9E",
    "樹木なし":                             "#EEEEEE",
}


def get_hazard_shp(pref_code: int, shared_dir: Path) -> Path:
    """土砂災害警戒区域SHPを取得する（キャッシュ済みならスキップ）。"""
    shp_path = shared_dir / f"A33-18_{pref_code:02d}Polygon.shp"
    if shp_path.exists():
        print(f"[hazard] キャッシュ使用: {shp_path}")
        return shp_path

    shared_dir.mkdir(parents=True, exist_ok=True)
    zip_path = shared_dir / f"A33-18_{pref_code:02d}_GML.zip"
    url = A33_URL.format(pref=pref_code)
    print(f"[hazard] ダウンロード中: {url}")
    urllib.request.urlretrieve(url, str(zip_path))

    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            if "Polygon" in name:
                z.extract(name, shared_dir)
    zip_path.unlink()  # ZIPは削除（SHPだけ残す）
    print(f"[hazard] 展開完了: {shp_path}")
    return shp_path


def build_grid(trees: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """樹木ポイントから50mグリッドを生成して密度を集計する。"""
    bounds = trees.total_bounds
    minx = bounds[0] - MARGIN
    miny = bounds[1] - MARGIN
    maxx = bounds[2] + MARGIN
    maxy = bounds[3] + MARGIN

    cells = [
        box(x, y, x + GRID_SIZE, y + GRID_SIZE)
        for x in np.arange(minx, maxx, GRID_SIZE)
        for y in np.arange(miny, maxy, GRID_SIZE)
    ]
    grid = gpd.GeoDataFrame({"geometry": cells}, crs=trees.crs)

    joined = gpd.sjoin(trees, grid, how="left", predicate="within")
    counts = joined.groupby("index_right").size().rename("tree_count")
    grid = grid.join(counts)
    grid["tree_count"] = grid["tree_count"].fillna(0).astype(int)
    grid["density_per_ha"] = grid["tree_count"] / (GRID_SIZE * GRID_SIZE / 10000)
    return grid


def classify_grid(grid: gpd.GeoDataFrame, hazard: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """グリッドに警戒区域フラグと4分類ラベルを付与する。"""
    # 密林閾値 = 樹木ありセルの密度中央値
    with_trees = grid[grid["tree_count"] > 0]
    threshold  = with_trees["density_per_ha"].median() if len(with_trees) > 0 else 0
    grid = grid.copy()
    grid["dense"] = grid["density_per_ha"] >= threshold

    # 警戒区域フラグ（全区域統合）
    hazard_union = hazard.dissolve().geometry.iloc[0]
    grid["in_hazard"] = grid.geometry.intersects(hazard_union)

    def _label(row):
        if row["tree_count"] == 0:
            return "樹木なし"
        h, d = row["in_hazard"], row["dense"]
        if h and d:     return "警戒区域・密林\n（防災機能を発揮中）"
        if h and not d: return "警戒区域・疎林\n（保全・植林優先）"
        if not h and d: return "区域外・密林\n（間伐の優先候補）"
        return "区域外・疎林\n（現状維持）"

    grid["category"]  = grid.apply(_label, axis=1)
    grid["threshold"] = threshold
    return grid


def plot_map(grid: gpd.GeoDataFrame, trees: gpd.GeoDataFrame,
             hazard: gpd.GeoDataFrame, out_path: Path, area_name: str):
    """4分類マップと密度マップを並べて保存する。"""
    fig, axes = plt.subplots(1, 2, figsize=(16, 8))

    # 左: 4分類マップ
    ax = axes[0]
    for cat, color in CATEGORY_COLORS.items():
        sub = grid[grid["category"] == cat]
        if len(sub):
            sub.plot(ax=ax, color=color, alpha=0.8, edgecolor="none")
    hazard.boundary.plot(ax=ax, color="darkred", linewidth=0.8, linestyle="--", alpha=0.7)
    trees.plot(ax=ax, color="darkgreen", markersize=1.5, alpha=0.5)
    patches = [
        mpatches.Patch(color=c, label=k.replace("\n", " "))
        for k, c in CATEGORY_COLORS.items() if k != "樹木なし"
    ]
    patches.append(mpatches.Patch(facecolor="none", edgecolor="darkred",
                                  linestyle="--", label="警戒区域境界"))
    ax.legend(handles=patches, loc="upper left", fontsize=8, framealpha=0.9)
    ax.set_title(f"土砂災害警戒区域 × 樹木密度\n{area_name}（50m グリッド）", fontsize=13)

    # 右: 密度ヒートマップ
    ax2 = axes[1]
    grid[grid["tree_count"] > 0].plot(
        column="density_per_ha", ax=ax2, cmap="YlGn", alpha=0.85, edgecolor="none",
        legend=True, legend_kwds={"label": "樹木密度（本/ha）", "shrink": 0.7},
    )
    hazard.boundary.plot(ax=ax2, color="red", linewidth=1.0, linestyle="--", alpha=0.8)
    ax2.set_title(f"樹木密度マップ\n（赤破線: 土砂災害警戒区域境界）", fontsize=13)

    plt.tight_layout()
    plt.savefig(str(out_path), dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[hazard] マップ保存: {out_path}")


def run(trees_path: Path, out_dir: Path, shared_dir: Path,
        pref_code: int = 13, area_name: str = "") -> gpd.GeoDataFrame:
    """
    樹木データと土砂災害警戒区域を重ね合わせて4分類グリッドを生成する。

    Returns:
        分類済みグリッド GeoDataFrame
    """
    trees = gpd.read_file(str(trees_path))
    area_name = area_name or trees_path.parent.name

    # 警戒区域データ取得・フィルタ
    shp_path = get_hazard_shp(pref_code, shared_dir)
    hazard_all = gpd.read_file(str(shp_path)).to_crs(trees.crs)
    bounds = trees.total_bounds
    area_box = box(bounds[0] - MARGIN, bounds[1] - MARGIN,
                   bounds[2] + MARGIN, bounds[3] + MARGIN)
    hazard = hazard_all[hazard_all.geometry.intersects(area_box)].copy()
    print(f"[hazard] 警戒区域ポリゴン数（エリア内）: {len(hazard)}")

    # グリッド生成・分類
    grid = build_grid(trees)
    grid = classify_grid(grid, hazard)

    # 保存
    grid_path = out_dir / "grid.gpkg"
    grid.to_file(str(grid_path), driver="GPKG")

    map_path = out_dir / "hazard_map.png"
    plot_map(grid, trees, hazard, map_path, area_name)

    # サマリー表示
    threshold = grid["threshold"].iloc[0]
    print(f"[hazard] 密林閾値: {threshold:.0f} 本/ha")
    for cat in CATEGORY_COLORS:
        if cat == "樹木なし":
            continue
        n  = (grid["category"] == cat).sum()
        ha = n * GRID_SIZE ** 2 / 10000
        label = cat.replace("\n", " ")
        print(f"[hazard]   {label}: {ha:.1f} ha")

    return grid
