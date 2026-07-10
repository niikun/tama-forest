"""
多摩森林分析ダッシュボード
LASファイルを選択してパイプラインを実行し、結果を可視化する。
"""

import sys
from pathlib import Path

import geopandas as gpd
import japanize_matplotlib  # noqa: F401
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
import streamlit as st

# scripts/ をモジュールパスに追加
BASE_DIR    = Path(__file__).parent
SCRIPTS_DIR = BASE_DIR / "scripts"
DATA_RAW    = BASE_DIR / "data" / "raw"
DATA_PROC   = BASE_DIR / "data" / "processed"
SHARED_DIR  = DATA_RAW / "hazard"

sys.path.insert(0, str(SCRIPTS_DIR))
import estimate_carbon
import extract_trees
import hazard_overlay
import report as report_module

GRID_SIZE = 50

CATEGORY_COLORS = {
    "警戒区域・密林\n（防災機能を発揮中）": "#2196F3",
    "警戒区域・疎林\n（保全・植林優先）":   "#F44336",
    "区域外・密林\n（間伐の優先候補）":     "#FF9800",
    "区域外・疎林\n（現状維持）":           "#9E9E9E",
    "樹木なし":                             "#EEEEEE",
}

# ページ設定
st.set_page_config(
    page_title="多摩森林分析ダッシュボード",
    page_icon="🌲",
    layout="wide",
)
st.title("🌲 多摩森林分析ダッシュボード")

# ─── サイドバー ───────────────────────────────────────────────
with st.sidebar:
    st.header("設定")

    las_files = sorted(DATA_RAW.glob("*.las"))
    if not las_files:
        st.error("data/raw/ に .las ファイルが見つかりません")
        st.stop()

    las_labels = {f.name: f for f in las_files}
    selected_name = st.selectbox("LASファイル", list(las_labels.keys()))
    las_path = las_labels[selected_name]

    area_name = st.text_input("エリア名", value=las_path.stem)

    st.divider()
    run_btn = st.button("▶ パイプライン実行", type="primary", use_container_width=True)

out_dir = DATA_PROC / las_path.stem

# ─── パイプライン実行 ─────────────────────────────────────────
if run_btn:
    bar    = st.progress(0, text="パイプライン開始...")
    status = st.empty()

    try:
        status.info("Step 1/4: LAS → 樹高マップ → 樹木検出")
        bar.progress(10, text="Step 1/4: 樹木抽出中...")
        chm_path, trees_path = extract_trees.run(las_path, out_dir)
        bar.progress(35, text="Step 1/4 完了")

        status.info("Step 2/4: 材積・炭素量・金額を推定中")
        bar.progress(40, text="Step 2/4: 炭素推定中...")
        estimate_carbon.run(trees_path)
        bar.progress(55, text="Step 2/4 完了")

        status.info("Step 3/4: 土砂災害警戒区域オーバーレイ")
        bar.progress(60, text="Step 3/4: 防災マップ生成中...")
        hazard_overlay.run(trees_path, out_dir, SHARED_DIR, pref_code=13, area_name=area_name)
        bar.progress(85, text="Step 3/4 完了")

        status.info("Step 4/4: Markdownレポートを生成中")
        bar.progress(90, text="Step 4/4: レポート生成中...")
        report_module.run(out_dir, area_name, las_path)
        bar.progress(100, text="完了!")

        status.success("✅ パイプライン完了！")
        st.cache_data.clear()
        st.balloons()

    except Exception as e:
        status.error(f"エラー: {e}")
        st.exception(e)

# ─── 結果ファイル確認 ─────────────────────────────────────────
trees_path   = out_dir / "trees.gpkg"
grid_path    = out_dir / "grid.gpkg"
chm_path     = out_dir / "height_map.tif"
map_path     = out_dir / "hazard_map.png"
summary_path = out_dir / "summary.md"

if not trees_path.exists():
    st.info("👈 サイドバーでLASファイルを選択し、「パイプライン実行」を押してください")
    st.stop()

# ─── データ読み込み ───────────────────────────────────────────
@st.cache_data
def load_trees(path: str) -> gpd.GeoDataFrame:
    return gpd.read_file(path)

@st.cache_data
def load_grid(path: str) -> gpd.GeoDataFrame:
    return gpd.read_file(path)

trees = load_trees(str(trees_path))
grid  = load_grid(str(grid_path))

# ─── タブ ────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    ["📊 概要", "🗺️ 樹高マップ", "🌲 樹木分布", "💴 炭素・材積", "🚨 防災マップ", "📄 レポート"]
)

# ── Tab1: 概要 ───────────────────────────────────────────────
with tab1:
    st.subheader(f"{area_name} — 分析概要")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("検出本数",     f"{len(trees):,} 本")
    c2.metric("平均樹高",     f"{trees['height_m'].mean():.1f} m")
    c3.metric("炭素貯蔵量",   f"{trees['carbon_t'].sum():.1f} t-CO2")
    c4.metric("木材概算金額", f"{trees['price_jpy'].sum():,.0f} 円")

    st.divider()
    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("樹高分布")
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.hist(trees["height_m"], bins=30, color="#4CAF50", edgecolor="white", alpha=0.85)
        ax.set_xlabel("樹高 (m)")
        ax.set_ylabel("本数")
        ax.set_title("樹高ヒストグラム")
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        st.pyplot(fig)
        plt.close()

    with col_b:
        st.subheader("4分類サマリー")
        rows = []
        for cat in CATEGORY_COLORS:
            if cat == "樹木なし":
                continue
            n  = (grid["category"] == cat).sum()
            ha = n * GRID_SIZE ** 2 / 10000
            rows.append({"カテゴリ": cat.replace("\n", " "), "面積 (ha)": round(ha, 1)})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

# ── Tab2: 樹高マップ ─────────────────────────────────────────
with tab2:
    st.subheader("樹高マップ（CHM）")

    if chm_path.exists():
        with rasterio.open(str(chm_path)) as src:
            chm_data = src.read(1).astype(float)
            nodata   = src.nodata
        if nodata is not None:
            chm_data[chm_data == nodata] = np.nan

        fig, ax = plt.subplots(figsize=(10, 8))
        im = ax.imshow(chm_data, cmap="YlGn", vmin=0, vmax=30)
        cbar = plt.colorbar(im, ax=ax, shrink=0.7)
        cbar.set_label("樹高 (m)")
        ax.set_title(f"{area_name} — 樹高マップ（1m グリッド）")
        ax.set_xlabel("X (pixel)")
        ax.set_ylabel("Y (pixel)")
        plt.tight_layout()
        st.pyplot(fig)
        plt.close()

        col1, col2, col3 = st.columns(3)
        col1.metric("最大樹高", f"{np.nanmax(chm_data):.1f} m")
        col2.metric("平均樹高", f"{np.nanmean(chm_data):.1f} m")
        col3.metric("グリッドサイズ", f"{chm_data.shape[1]} × {chm_data.shape[0]} px")
    else:
        st.warning("CHMファイルが見つかりません。パイプラインを実行してください。")

# ── Tab3: 樹木分布 ───────────────────────────────────────────
with tab3:
    st.subheader("樹木分布マップ")

    fig, ax = plt.subplots(figsize=(10, 8))
    sc = ax.scatter(
        trees.geometry.x, trees.geometry.y,
        c=trees["height_m"], cmap="YlGn",
        s=4, alpha=0.75, vmin=5, vmax=30,
    )
    cbar = plt.colorbar(sc, ax=ax, shrink=0.7)
    cbar.set_label("樹高 (m)")
    ax.set_title(f"{area_name} — 樹木分布（{len(trees):,} 本）")
    ax.set_xlabel("X (EPSG:6677)")
    ax.set_ylabel("Y (EPSG:6677)")
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    st.pyplot(fig)
    plt.close()

# ── Tab4: 炭素・材積 ─────────────────────────────────────────
with tab4:
    st.subheader("材積・炭素・金額の推定")
    st.caption("⚠️ 誤差±40〜50%の簡易推定値（スギ基準）")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("総材積",          f"{trees['volume_m3'].sum():.1f} m³")
    c2.metric("炭素貯蔵量",      f"{trees['carbon_t'].sum():.1f} t-CO2")
    c3.metric("木材概算金額",    f"{trees['price_jpy'].sum():,.0f} 円")
    c4.metric("J-クレジット価値", f"{trees['credit_jpy'].sum():,.0f} 円")

    st.divider()
    col_a, col_b = st.columns(2)

    with col_a:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.hist(trees["volume_m3"], bins=30, color="#2196F3", edgecolor="white", alpha=0.85)
        ax.set_xlabel("材積 (m³)")
        ax.set_ylabel("本数")
        ax.set_title("材積ヒストグラム")
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        st.pyplot(fig)
        plt.close()

    with col_b:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.hist(trees["carbon_t"], bins=30, color="#4CAF50", edgecolor="white", alpha=0.85)
        ax.set_xlabel("炭素量 (t-CO2)")
        ax.set_ylabel("本数")
        ax.set_title("炭素貯蔵量ヒストグラム")
        ax.grid(True, alpha=0.3)
        plt.tight_layout()
        st.pyplot(fig)
        plt.close()

# ── Tab5: 防災マップ ─────────────────────────────────────────
with tab5:
    st.subheader("土砂災害警戒区域 × 樹木密度マップ")

    if map_path.exists():
        st.image(str(map_path), use_container_width=True)

        st.divider()
        st.subheader("推奨アクション")
        cat_ha = {
            cat.replace("\n", " "): (grid["category"] == cat).sum() * GRID_SIZE**2 / 10000
            for cat in CATEGORY_COLORS if cat != "樹木なし"
        }
        red_ha    = cat_ha.get("警戒区域・疎林 （保全・植林優先）", 0)
        orange_ha = cat_ha.get("区域外・密林 （間伐の優先候補）", 0)
        if red_ha > 0:
            st.error(f"🔴 保全・植林優先: **{red_ha:.1f} ha** — 警戒区域内で樹木が少ない。土砂流出リスクが高い。")
        if orange_ha > 0:
            st.warning(f"🟠 間伐優先: **{orange_ha:.1f} ha** — 密林だが警戒区域外。材積出荷と林内環境改善を優先。")
    else:
        st.warning("防災マップが見つかりません。パイプラインを実行してください。")

# ── Tab6: レポート ───────────────────────────────────────────
with tab6:
    st.subheader("分析レポート")

    if summary_path.exists():
        content = summary_path.read_text(encoding="utf-8")
        st.markdown(content)
        st.divider()
        st.download_button(
            label="📥 Markdownダウンロード",
            data=content,
            file_name=f"{area_name}_report.md",
            mime="text/markdown",
        )
    else:
        st.warning("レポートが見つかりません。パイプラインを実行してください。")
