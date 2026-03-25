"""
LASファイルの中身を確認するスクリプト
- クラス分類の確認（DSM/DEM）
- 点群の範囲・密度
- 樹高の簡易計算
"""

import laspy
import numpy as np

LAS_PATH = "../data/raw/09KC8706.las"

print("LASファイルを読み込み中...")
las = laspy.read(LAS_PATH)

print(f"\n=== 基本情報 ===")
print(f"点の総数: {len(las.points):,}")
print(f"X範囲: {las.x.min():.2f} ~ {las.x.max():.2f}")
print(f"Y範囲: {las.y.min():.2f} ~ {las.y.max():.2f}")
print(f"Z範囲（高さ）: {las.z.min():.2f} ~ {las.z.max():.2f} m")

print(f"\n=== クラス分類 ===")
classes, counts = np.unique(las.classification, return_counts=True)
for c, n in zip(classes, counts):
    label = {1: "DSM（未分類）", 2: "DEM（地面）", 4: "DEM（地面付近）", 9: "DSM（水面）"}.get(int(c), "その他")
    print(f"  Class {c}: {n:,}点 - {label}")

print(f"\n=== 樹高の簡易計算 ===")
# Class2（地面）とClass1（DSM）を分離
dsm_mask = np.isin(las.classification, [1, 9])
dem_mask = np.isin(las.classification, [2, 4])

dsm_z = las.z[dsm_mask]
dem_z = las.z[dem_mask]

print(f"DSM点数: {len(dsm_z):,}")
print(f"DEM点数: {len(dem_z):,}")

if len(dsm_z) > 0 and len(dem_z) > 0:
    avg_dem = np.mean(dem_z)
    tree_heights = dsm_z - avg_dem
    tree_heights = tree_heights[tree_heights > 1.0]  # 1m以下は除外
    print(f"\n推定樹高（地面との差）:")
    print(f"  平均: {np.mean(tree_heights):.1f} m")
    print(f"  最大: {np.max(tree_heights):.1f} m")
    print(f"  中央値: {np.median(tree_heights):.1f} m")
