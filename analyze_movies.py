# -*- coding: utf-8 -*-
"""
《2026 年度校园观影洞察报告》结课作业分析脚本
作者：庄婧希  学号：126616141260

运行方式：
    python analyze_movies.py

功能：
    1. 读取 final_exam_movies.csv（utf-8-sig 防中文乱码），体检并清洗脏数据；
    2. 统计 6 种电影类型的观看人次与平均评分；
    3. 统计三种观影渠道的占比，以及人均花费的均值与中位数；
    4. 输出 3 张 200dpi 高清中文 PNG 图表；
    5. 把全部关键数字写入 analysis_summary.json，供简报直接引用。
"""

import os
import json
import matplotlib

matplotlib.use("Agg")  # 无窗口环境下也能保存图片

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import font_manager

# -----------------------------------------------------------------------------
# 0. 全局配置：中文字体 + 负号正常显示 + 高清输出
# -----------------------------------------------------------------------------
FONT_PATH = r"C:\Windows\Fonts\msyh.ttc"
if os.path.exists(FONT_PATH):
    font_manager.fontManager.addfont(FONT_PATH)
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei"]
else:
    plt.rcParams["font.sans-serif"] = ["SimHei", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False  # 解决负号显示为小方框的问题
plt.rcParams["figure.dpi"] = 200
plt.rcParams["savefig.dpi"] = 200

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "final_exam_movies.csv")
CLEAN_CSV = os.path.join(BASE_DIR, "final_exam_movies_clean.csv")
SUMMARY_JSON = os.path.join(BASE_DIR, "analysis_summary.json")


def save_figure(fig, filename):
    """统一保存图表：自动裁边、关闭画布防止重影。"""
    path = os.path.join(BASE_DIR, filename)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  [图表] 已保存 {filename}")


# -----------------------------------------------------------------------------
# 1. 数据体检与清洗（清洗口径：原始 → 去重 → 删缺失 → 剔异常）
# -----------------------------------------------------------------------------
print("=" * 60)
print("第 1 题  数据体检与清洗")
print("=" * 60)

df = pd.read_csv(CSV_PATH, encoding="utf-8-sig")
raw_rows = len(df)
print(f"原始数据：{raw_rows} 行，字段：{list(df.columns)}")
print("各列缺失值数量：")
print(df.isna().sum().to_string())

missing_detail = {
    col: int(df.loc[df[col].isna(), "record_id"].count())
    for col in df.columns
    if df[col].isna().any()
}
missing_ids = {
    col: df.loc[df[col].isna(), "record_id"].astype(str).tolist()
    for col in df.columns
    if df[col].isna().any()
}

# 1.1 按唯一 ID 去重（完全重复的记录只保留第一条）
before = len(df)
dup_id_count = int(df.duplicated(subset=["record_id"]).sum())
df = df.drop_duplicates(subset=["record_id"], keep="first").copy()
dup_removed = before - len(df)
print(f"\n① 按 record_id 去重：删除 {dup_removed} 条（重复 ID：{dup_id_count} 个），剩余 {len(df)} 条")

# 1.2 删除关键分析字段的空值
key_cols = ["genre", "rating_10", "cost_yuan"]
before = len(df)
df = df.dropna(subset=key_cols).copy()
missing_removed = before - len(df)
print(f"② 删除关键字段缺失（{key_cols}）：删除 {missing_removed} 条，剩余 {len(df)} 条")

# 1.3 剔除离谱异常值：评分 >10 或 <0，片长为负，花费为负
anomaly_mask = (
    (df["rating_10"] > 10)
    | (df["rating_10"] < 0)
    | (df["duration_min"] < 0)
    | (df["cost_yuan"] < 0)
)
anomaly_ids = df.loc[anomaly_mask, "record_id"].astype(str).tolist()
anomaly_desc = df.loc[anomaly_mask, ["record_id", "rating_10", "duration_min"]].to_dict("records")
before = len(df)
df = df[~anomaly_mask].copy()
anomaly_removed = before - len(df)
print(f"③ 剔除异常值（评分 99.5、片长 -120 等）：删除 {anomaly_removed} 条，剩余 {len(df)} 条")
print(f"   异常记录：{anomaly_desc}")

valid_rows = len(df)
print(f"\n清洗口径汇总：原始 {raw_rows} 条 − 重复 {dup_removed} − 缺失 {missing_removed} "
      f"− 异常 {anomaly_removed} = 有效 {valid_rows} 条")
print(f"清洗后不再有缺失值：{not bool(df.isna().any().any())}")

df.to_csv(CLEAN_CSV, index=False, encoding="utf-8-sig")
print(f"干净数据已保存：{os.path.basename(CLEAN_CSV)}")

# -----------------------------------------------------------------------------
# 2. 统计与对比：电影类型 / 观影渠道
# -----------------------------------------------------------------------------
print("\n" + "=" * 60)
print("第 2 题  电影类型排行（观看人次 + 平均评分）")
print("=" * 60)

genre_stats = (
    df.groupby("genre")
    .agg(人次=("record_id", "count"), 平均评分=("rating_10", "mean"))
    .sort_values("人次", ascending=False)
)
genre_list = [
    {"genre": str(g), "count": int(row["人次"]), "avg_rating": round(float(row["平均评分"]), 2)}
    for g, row in genre_stats.iterrows()
]
for item in genre_list:
    print(f"  {item['genre']:<4} 人次 {item['count']:>3}  平均评分 {item['avg_rating']:.2f}")

print("\n" + "=" * 60)
print("第 3 题  观影渠道占比与人均花费（均值 / 中位数）")
print("=" * 60)

channel_stats = (
    df.groupby("watch_channel")
    .agg(
        人次=("record_id", "count"),
        均值=("cost_yuan", "mean"),
        中位数=("cost_yuan", "median"),
    )
    .sort_values("人次", ascending=False)
)
channel_list = []
for ch, row in channel_stats.iterrows():
    item = {
        "channel": str(ch),
        "count": int(row["人次"]),
        "share": round(float(row["人次"]) / valid_rows * 100, 1),
        "mean_cost": round(float(row["均值"]), 2),
        "median_cost": round(float(row["中位数"]), 2),
    }
    channel_list.append(item)
    print(f"  {item['channel']:<6} {item['count']:>3} 人（{item['share']:>5.1f}%）  "
          f"人均均值 ¥{item['mean_cost']:.2f}  中位数 ¥{item['median_cost']:.2f}")

# -----------------------------------------------------------------------------
# 3. 画图：3 张高清中文图（结论式标题 + 纵轴从 0 起步 + 柱顶标数字）
# -----------------------------------------------------------------------------
print("\n" + "=" * 60)
print("生成高清中文图表")
print("=" * 60)

top_genre = genre_list[0]
best_rating_genre = max(genre_list, key=lambda x: x["avg_rating"])
top_channel = channel_list[0]

# 图 1：各类型观看人次柱状图（柱顶同时标注平均评分）
title1 = (f"{top_genre['genre']}类观看人次最多（{top_genre['count']}人），"
          f"{best_rating_genre['genre']}类平均评分最高（{best_rating_genre['avg_rating']:.2f}分）")
fig, ax = plt.subplots(figsize=(10, 5.8))
names = [x["genre"] for x in genre_list]
counts = [x["count"] for x in genre_list]
ratings = [x["avg_rating"] for x in genre_list]
bars = ax.bar(names, counts, color="#4C78A8", edgecolor="white", linewidth=0.8, width=0.62)
ax.set_ylim(0, max(counts) * 1.22)  # 纵轴从 0 起步
ax.set_ylabel("观看人次（人）", fontsize=11)
ax.set_xlabel("电影类型", fontsize=11)
ax.set_title(title1, fontsize=14, fontweight="bold", pad=14)
ax.grid(axis="y", linestyle="--", alpha=0.35)
ax.set_axisbelow(True)
for bar, cnt, rating in zip(bars, counts, ratings):
    ax.text(bar.get_x() + bar.get_width() / 2, cnt + max(counts) * 0.02,
            f"{cnt}人\n均分{rating:.2f}", ha="center", va="bottom", fontsize=9)
fig.text(0.01, 0.01, f"数据来源：final_exam_movies.csv（清洗后 n={valid_rows}）",
         fontsize=8, color="#666666")
save_figure(fig, "chart1_genre_bar.png")

# 图 2：观影渠道占比饼图（分类仅 3 个，自动标 1 位小数百分比）
title2 = (f"{top_channel['channel']}占比最高（{top_channel['share']:.1f}%），"
          "校园露天放映不足两成")
fig, ax = plt.subplots(figsize=(7.5, 6.2))
labels = [x["channel"] for x in channel_list]
sizes = [x["count"] for x in channel_list]
colors = ["#4C78A8", "#F58518", "#54A24B"]
explode = [0.04 if i == 0 else 0 for i in range(len(labels))]
ax.pie(sizes, explode=explode, labels=labels, colors=colors, autopct="%1.1f%%",
       startangle=90, textprops={"fontsize": 11}, wedgeprops={"edgecolor": "white", "linewidth": 1.5})
ax.set_title(title2, fontsize=14, fontweight="bold", pad=14)
ax.axis("equal")
fig.text(0.01, 0.01, f"数据来源：final_exam_movies.csv（清洗后 n={valid_rows}）",
         fontsize=8, color="#666666")
save_figure(fig, "chart2_channel_pie.png")

# 图 3（加分图表）：三种渠道人均花费的均值 vs 中位数
max_cost = max(max(x["mean_cost"], x["median_cost"]) for x in channel_list)
title3 = "电影院人均花费显著高于流媒体，校园露天放映为 0 元"
fig, ax = plt.subplots(figsize=(9, 5.5))
x_pos = range(len(channel_list))
w = 0.34
means = [x["mean_cost"] for x in channel_list]
medians = [x["median_cost"] for x in channel_list]
b1 = ax.bar([i - w / 2 for i in x_pos], means, w, label="均值", color="#E45756")
b2 = ax.bar([i + w / 2 for i in x_pos], medians, w, label="中位数", color="#72B7B2")
ax.set_xticks(list(x_pos))
ax.set_xticklabels([x["channel"] for x in channel_list])
ax.set_ylim(0, max_cost * 1.25)  # 纵轴从 0 起步
ax.set_ylabel("人均花费（元）", fontsize=11)
ax.set_title(title3, fontsize=14, fontweight="bold", pad=14)
ax.legend(frameon=False)
ax.grid(axis="y", linestyle="--", alpha=0.35)
ax.set_axisbelow(True)
for bars_ in (b1, b2):
    for bar in bars_:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max_cost * 0.015,
                f"¥{bar.get_height():.1f}", ha="center", va="bottom", fontsize=9)
save_figure(fig, "chart3_channel_cost.png")

# -----------------------------------------------------------------------------
# 4. 保存机器可读的统计摘要（供简报引用，避免手抄数字出错）
# -----------------------------------------------------------------------------
summary = {
    "author": "庄婧希",
    "student_id": "126616141260",
    "raw_rows": raw_rows,
    "dup_removed": dup_removed,
    "missing_removed": missing_removed,
    "missing_detail": missing_detail,
    "missing_ids": missing_ids,
    "anomaly_removed": anomaly_removed,
    "anomaly_ids": anomaly_ids,
    "anomaly_desc": anomaly_desc,
    "valid_rows": valid_rows,
    "genre_stats": genre_list,
    "channel_stats": channel_list,
    "title1": title1,
    "title2": title2,
    "title3": title3,
}
with open(SUMMARY_JSON, "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)
print(f"\n统计摘要已保存：{os.path.basename(SUMMARY_JSON)}")
print("\n全部分析完成，脚本零报错运行结束。")
