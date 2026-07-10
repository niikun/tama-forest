"""
LASファイルから樹木ポイントデータを抽出する。

LAS → 樹高GeoTIFF → 樹木ポイント(GeoPackage)
"""

import numpy as np
import laspy
import rasterio
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter, maximum_filter
import geopandas as gpd
from shapely.geometry import Point
from pathlib import Path


# --- パラメータ ---
RESOLUTION  = 1.0   # グリッド解像度 (m/pixel)
SIGMA       = 1.5   # ガウスフィルター強度
WINDOW_SIZE = 5     # 局所最大値の探索窓サイズ (pixel)
MIN_HEIGHT  = 5.0   # 樹木とみなす最低樹高 (m)
MAX_HEIGHT  = 50.0  # 異常値除外の上限樹高 (m)
CRS         = "EPSG:6677"  # 平面直角座標系 第9系


def make_max_grid(x, y, z, x_min, y_min, resolution, rows, cols):
    """点群を最大値グリッドに変換する。"""
    grid = np.full((rows, cols), -np.inf)
    xi = np.clip(((x - x_min) / resolution).astype(int), 0, cols - 1)
    yi = np.clip(((y - y_min) / resolution).astype(int), 0, rows - 1)
    np.maximum.at(grid, (yi, xi), z)
    grid[grid == -np.inf] = np.nan
    return grid


def las_to_chm(las_path: Path) -> tuple[np.ndarray, object, float, float]:
    """LASファイルから樹高モデル(CHM)を生成する。"""
    las = laspy.read(str(las_path))
    cls = np.array(las.classification)

    dsm_mask = np.isin(cls, [1, 9])
    dem_mask = np.isin(cls, [2, 4])

    x_min = float(las.x.min())
    y_min = float(las.y.min())
    x_max = float(las.x.max())
    y_max = float(las.y.max())

    cols = int((x_max - x_min) / RESOLUTION) + 2
    rows = int((y_max - y_min) / RESOLUTION) + 2

    dsm_grid = make_max_grid(
        np.array(las.x)[dsm_mask], np.array(las.y)[dsm_mask], np.array(las.z)[dsm_mask],
        x_min, y_min, RESOLUTION, rows, cols,
    )
    dem_grid = make_max_grid(
        np.array(las.x)[dem_mask], np.array(las.y)[dem_mask], np.array(las.z)[dem_mask],
        x_min, y_min, RESOLUTION, rows, cols,
    )

    chm = dsm_grid - dem_grid
    chm[chm < 0.5]      = np.nan
    chm[chm > MAX_HEIGHT] = np.nan

    transform = from_origin(west=x_min, north=y_max, xsize=RESOLUTION, ysize=RESOLUTION)
    return chm, transform, x_min, y_min


def save_chm(chm: np.ndarray, transform, out_path: Path):
    """CHMをGeoTIFFとして保存する。"""
    rows, cols = chm.shape
    with rasterio.open(
        str(out_path), "w",
        driver="GTiff", height=rows, width=cols,
        count=1, dtype="float32",
        crs=CRS, transform=transform, nodata=np.nan,
    ) as dst:
        dst.write(np.flipud(chm).astype("float32"), 1)


def detect_trees(chm: np.ndarray, transform) -> gpd.GeoDataFrame:
    """CHMから樹頂点を検出してGeoDataFrameを返す。"""
    chm_filled = np.where(np.isnan(chm), 0, chm)
    chm_smooth = gaussian_filter(chm_filled, sigma=SIGMA)
    chm_smooth[np.isnan(chm)] = np.nan

    chm_detect = np.where(np.isnan(chm_smooth), 0, chm_smooth)
    local_max  = maximum_filter(chm_detect, size=WINDOW_SIZE)
    tree_mask  = (
        (chm_detect == local_max) &
        (chm_detect >= MIN_HEIGHT) &
        ~np.isnan(chm)
    )

    rows_idx, cols_idx = np.where(tree_mask)
    heights = chm[tree_mask]

    # ピクセル座標 → 地理座標（EPSG:6677）
    xs = transform.c + (cols_idx + 0.5) * transform.a
    ys = transform.f + (rows_idx + 0.5) * transform.e  # e は負値

    geometries = [Point(x, y) for x, y in zip(xs, ys)]
    return gpd.GeoDataFrame({"height_m": heights}, geometry=geometries, crs=CRS)


def run(las_path: Path, out_dir: Path) -> tuple[Path, Path]:
    """
    LAS → CHM(GeoTIFF) + 樹木ポイント(GeoPackage) を生成する。

    Returns:
        (chm_path, trees_path)
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    chm_path   = out_dir / "height_map.tif"
    trees_path = out_dir / "trees.gpkg"

    print(f"[extract] LAS読み込み中: {las_path.name} ({las_path.stat().st_size / 1e6:.0f} MB)")
    chm, transform, x_min, y_min = las_to_chm(las_path)
    print(f"[extract] CHMサイズ: {chm.shape}, 最大樹高: {np.nanmax(chm):.1f}m")

    save_chm(chm, transform, chm_path)
    print(f"[extract] 保存: {chm_path}")

    trees = detect_trees(chm, transform)
    trees.to_file(str(trees_path), driver="GPKG")
    print(f"[extract] 樹木検出: {len(trees):,} 本 → {trees_path}")

    return chm_path, trees_path
