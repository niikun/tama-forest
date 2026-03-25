"""
LASファイルの樹高を地図上に可視化するスクリプト
DSM - DEM = 樹高 を計算してヒートマップ画像として保存
"""

import laspy
import numpy as np
import matplotlib
matplotlib.use('Agg')  # GUIなしで保存
import matplotlib.pyplot as plt

LAS_PATH = "../data/raw/09KC8706.las"
OUTPUT_PATH = "../data/processed/height_map.png"

print("Loading LAS file...")
las = laspy.read(LAS_PATH)

# DSM・DEM に分離
dsm_mask = np.isin(np.array(las.classification), [1, 9])
dem_mask = np.isin(np.array(las.classification), [2, 4])

dsm_x = np.array(las.x)[dsm_mask]
dsm_y = np.array(las.y)[dsm_mask]
dsm_z = np.array(las.z)[dsm_mask]
dem_x = np.array(las.x)[dem_mask]
dem_y = np.array(las.y)[dem_mask]
dem_z = np.array(las.z)[dem_mask]

# グリッド解像度（メートル）
resolution = 1.0

x_min, x_max = float(las.x.min()), float(las.x.max())
y_min, y_max = float(las.y.min()), float(las.y.max())

cols = int((x_max - x_min) / resolution) + 2
rows = int((y_max - y_min) / resolution) + 2

print(f"Grid size: {cols} x {rows}")

def make_max_grid(x, y, z, x_min, y_min, resolution, rows, cols):
    """各セルの最大値グリッドを作成"""
    grid = np.full((rows, cols), -np.inf)
    xi = np.clip(((x - x_min) / resolution).astype(int), 0, cols - 1)
    yi = np.clip(((y - y_min) / resolution).astype(int), 0, rows - 1)
    np.maximum.at(grid, (yi, xi), z)
    grid[grid == -np.inf] = np.nan  # データなしはNaNに戻す
    return grid

dem_grid = make_max_grid(dem_x, dem_y, dem_z, x_min, y_min, resolution, rows, cols)
dsm_grid = make_max_grid(dsm_x, dsm_y, dsm_z, x_min, y_min, resolution, rows, cols)

# 樹高 = DSM - DEM
height_grid = dsm_grid - dem_grid
height_grid[height_grid < 0.5] = np.nan   # 0.5m以下はノイズ除外
height_grid[height_grid > 50] = np.nan    # 50m以上は異常値除外

valid = np.sum(~np.isnan(height_grid))
print(f"Valid cells: {valid:,}")
if valid > 0:
    print(f"Mean height: {np.nanmean(height_grid):.1f} m")
    print(f"Max height:  {np.nanmax(height_grid):.1f} m")

# 可視化
fig, ax = plt.subplots(figsize=(10, 12))
img = ax.imshow(
    np.flipud(height_grid),
    cmap='YlGn',
    vmin=0,
    vmax=30,
    aspect='equal'
)
cbar = plt.colorbar(img, ax=ax, shrink=0.7)
cbar.set_label('Height (m)', fontsize=12)
ax.set_title('09KC8706 - Height Map (DSM - DEM)', fontsize=14)
ax.set_xlabel('X (1m/pixel)')
ax.set_ylabel('Y (1m/pixel)')

plt.tight_layout()
plt.savefig(OUTPUT_PATH, dpi=150, bbox_inches='tight')
print(f"\nSaved: {OUTPUT_PATH}")
