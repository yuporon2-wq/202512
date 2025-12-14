import streamlit as st
import pandas as pd
import re
import matplotlib.pyplot as plt

st.set_page_config(page_title="八百屋 売上分析", layout="wide")
st.title("📊 八百屋 売上分析アプリ（全部盛り）")

# ===== 1) アップロード（1つだけ + key付き） =====
uploaded = st.file_uploader("CSVをアップロード", type=["csv"], key="csv_uploader")
if uploaded is None:
    st.info("CSVをアップロードしてください")
    st.stop()

# ===== 2) 読み込み =====
df = pd.read_csv(uploaded)

# 列名の正規化（BOM/空白/全角カッコなど）
def norm(s: str) -> str:
    s = str(s).replace("\ufeff", "").strip()
    s = s.replace("（", "(").replace("）", ")")
    s = re.sub(r"\s+", "", s)  # 途中の空白も削除
    return s

df.columns = [norm(c) for c in df.columns]

st.subheader("✅ 列名一覧")
st.write(df.columns.tolist())

# ===== 3) 列の自動検出 =====
product_col = next((c for c in df.columns if "商品" in c), None)
sales_col   = next((c for c in df.columns if "売上" in c), None)
date_col    = next((c for c in df.columns if "日付" in c), None)
cat_col     = next((c for c in df.columns if "カテゴリ" in c), None)

if product_col is None or sales_col is None:
    st.error("「商品」または「売上」を含む列が見つかりません。CSVの列名を確認してください。")
    st.stop()

st.info(f"検出結果：商品={product_col} / 売上={sales_col} / 日付={date_col} / カテゴリ={cat_col}")

# 売上を数値化
df[sales_col] = pd.to_numeric(df[sales_col], errors="coerce")
df = df.dropna(subset=[sales_col])

# 日付をdatetime化（あれば）
if date_col is not None:
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df = df.dropna(subset=[date_col])

# ===== 4) サイドバー：フィルタ =====
st.sidebar.header("🔍 フィルタ")

# 商品フィルタ
items = sorted(df[product_col].dropna().astype(str).unique().tolist())
selected_items = st.sidebar.multiselect("商品を選択（未選択＝全て）", items)

# カテゴリフィルタ（あれば）
selected_cats = []
if cat_col is not None:
    cats = sorted(df[cat_col].dropna().astype(str).unique().tolist())
    selected_cats = st.sidebar.multiselect("カテゴリを選択（未選択＝全て）", cats)

# 期間フィルタ（日付があれば）
start = end = None
if date_col is not None and not df.empty:
    min_d = df[date_col].min().date()
    max_d = df[date_col].max().date()
    start, end = st.sidebar.date_input("期間で絞り込み", (min_d, max_d))

# フィルタ適用
dff = df.copy()
if selected_items:
    dff = dff[dff[product_col].astype(str).isin(selected_items)]
if cat_col is not None and selected_cats:
    dff = dff[dff[cat_col].astype(str).isin(selected_cats)]
if date_col is not None and start is not None and end is not None:
    dff = dff[(dff[date_col].dt.date >= start) & (dff[date_col].dt.date <= end)]

st.subheader("🔎 データ確認（先頭10行）")
st.caption(f"絞り込み後：{dff.shape[0]} 行 × {dff.shape[1]} 列")
st.dataframe(dff.head(10), use_container_width=True)

if dff.empty:
    st.warning("フィルタ条件に一致するデータがありません。条件をゆるめてください。")
    st.stop()

# ===== 5) 商品別 売上ランキング =====
st.subheader("🧺 商品別 売上ランキング")
rank = dff.groupby(product_col)[sales_col].sum().sort_values(ascending=False)
rank_df = rank.reset_index(name="売上合計")
st.dataframe(rank_df, use_container_width=True)

# ランキンググラフ（Top10）
fig1, ax1 = plt.subplots()
top = rank.head(10)
ax1.bar(top.index.astype(str), top.values)
ax1.set_xlabel("商品")
ax1.set_ylabel("売上合計")
plt.xticks(rotation=45, ha="right")
st.pyplot(fig1, use_container_width=True)

# ダウンロード（ランキング）
csv_rank = rank_df.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    label="⬇ ランキングをCSVでダウンロード",
    data=csv_rank,
    file_name="ranking.csv",
    mime="text/csv",
)

# ===== 6) 日付別 売上推移（あれば） =====
if date_col is not None:
    st.subheader("📈 日付別 売上推移")
    daily = dff.groupby(date_col)[sales_col].sum().sort_index()
    daily_df = daily.reset_index(name="売上合計")
    st.dataframe(daily_df, use_container_width=True)

    fig2, ax2 = plt.subplots()
    ax2.plot(daily.index, daily.values, marker="o")
    ax2.set_xlabel("日付")
    ax2.set_ylabel("売上合計")
    plt.xticks(rotation=45, ha="right")
    st.pyplot(fig2, use_container_width=True)

    csv_daily = daily_df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="⬇ 日付別売上をCSVでダウンロード",
        data=csv_daily,
        file_name="daily_sales.csv",
        mime="text/csv",
    )
else:
    st.warning("日付列が見つからなかったので、日付別推移はスキップしました。")

# ===== 7) カテゴリ別 売上比較（あれば） =====
if cat_col is not None:
    st.subheader("🥬 カテゴリ別 売上比較")
    by_cat = dff.groupby(cat_col)[sales_col].sum().sort_values(ascending=False)
    by_cat_df = by_cat.reset_index(name="売上合計")
    st.dataframe(by_cat_df, use_container_width=True)

    fig3, ax3 = plt.subplots()
    ax3.bar(by_cat.index.astype(str), by_cat.values)
    ax3.set_xlabel("カテゴリ")
    ax3.set_ylabel("売上合計")
    st.pyplot(fig3, use_container_width=True)

    csv_cat = by_cat_df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="⬇ カテゴリ別売上をCSVでダウンロード",
        data=csv_cat,
        file_name="category_sales.csv",
        mime="text/csv",
    )
else:
    st.warning("カテゴリ列が見つからなかったので、カテゴリ別比較はスキップしました。")

# ===== 8) AIっぽいコメント（ルールベース） =====
st.subheader("🤖 AIコメント（簡易）")
best_item = rank.index[0]
best_sales = int(rank.iloc[0])
st.write(f"この条件で最も売上が高いのは **{best_item}**（**{best_sales:,}円**）です。")

if date_col is not None:
    daily_all = dff.groupby(date_col)[sales_col].sum().sort_index()
    best_day = daily_all.idxmax().date()
    best_day_sales = int(daily_all.max())
    st.write(f"売上が最大の日は **{best_day}**（**{best_day_sales:,}円**）でした。")
