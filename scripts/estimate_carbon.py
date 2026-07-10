"""
樹木ポイントデータから材積・炭素量・金額を推定する。

GeoPackage(height_m) → GeoPackage(+ volume_m3, carbon_t, price_jpy, credit_jpy)
"""

import numpy as np
import geopandas as gpd
from pathlib import Path


# --- 推定係数（スギ基準）---
FORM_FACTOR     = 0.45    # 形数（幹の形状補正）
WOOD_DENSITY    = 380     # 容積密度 kg/m³
BEF             = 1.5     # バイオマス拡大係数（枝・根を含む）
CARBON_FRACTION = 0.5     # 炭素含有率
CO2_FACTOR      = 44 / 12 # 炭素 → CO2 換算係数

# --- 市場価格（概算）---
PRICE_PER_M3  = 10_000    # 円/m³（スギA材）
CREDIT_PRICE  = 2_500     # 円/t-CO2（J-クレジット）


def estimate(trees: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """樹高から各指標を推定してカラムを追加する。"""
    H = trees["height_m"].values

    # 胸高直径 (cm) の推定: 経験式 DBH = 0.7 × H^1.1
    dbh = 0.7 * H ** 1.1

    # 材積 (m³)
    volume = (np.pi / 4) * (dbh / 100) ** 2 * H * FORM_FACTOR

    # 炭素量 (kg → t)
    biomass = volume * WOOD_DENSITY * BEF
    carbon_kg = biomass * CARBON_FRACTION * CO2_FACTOR
    carbon_t  = carbon_kg / 1000

    # 金額
    price_jpy  = volume * PRICE_PER_M3
    credit_jpy = carbon_t * CREDIT_PRICE

    trees = trees.copy()
    trees["volume_m3"]   = volume.astype("float32")
    trees["carbon_t"]    = carbon_t.astype("float32")
    trees["price_jpy"]   = price_jpy.astype("float32")
    trees["credit_jpy"]  = credit_jpy.astype("float32")
    return trees


def run(trees_path: Path) -> gpd.GeoDataFrame:
    """
    GeoPackageを読み込み、推定値を追加して上書き保存する。

    Returns:
        推定値追加済みの GeoDataFrame
    """
    trees = gpd.read_file(str(trees_path))
    trees = estimate(trees)
    trees.to_file(str(trees_path), driver="GPKG")

    n = len(trees)
    total_vol    = trees["volume_m3"].sum()
    total_carbon = trees["carbon_t"].sum()
    total_price  = trees["price_jpy"].sum()
    total_credit = trees["credit_jpy"].sum()

    print(f"[carbon] {n:,} 本の推定完了")
    print(f"[carbon]   総材積:       {total_vol:>10.1f} m³")
    print(f"[carbon]   炭素貯蔵量:   {total_carbon:>10.1f} t-CO2")
    print(f"[carbon]   木材概算金額: {total_price:>12,.0f} 円")
    print(f"[carbon]   クレジット価値:{total_credit:>11,.0f} 円")
    print(f"[carbon]   ※ 誤差±40〜50%の簡易推定値")

    return trees
