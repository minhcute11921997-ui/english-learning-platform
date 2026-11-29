# -*- coding: utf-8 -*-
"""
Sinh 2 bieu do so lieu phan tich thuan den trang (300 DPI, mode 'L')
cho Muc 1.1: Khao sat nguon thuat ngu va kho du lieu My thuat - Thu cong my nghe.
"""

import os
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "report", "figures_bw")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["font.size"] = 10
plt.rcParams["text.color"] = "#000000"
plt.rcParams["axes.edgecolor"] = "#000000"
plt.rcParams["axes.labelcolor"] = "#000000"
plt.rcParams["xtick.color"] = "#000000"
plt.rcParams["ytick.color"] = "#000000"


def save_bw(fig, filename):
    path = os.path.join(OUT_DIR, filename)
    fig.savefig(path, dpi=300, bbox_inches="tight", facecolor="#FFFFFF", edgecolor="none")
    plt.close(fig)
    with Image.open(path) as im:
        im.convert("L").save(path)
    print(f"Generated BW chart: {path}")


def gen_fig_1_1_international_sources():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.4, 4.0))

    # Panel 1: Quy mo tu dien & thuat ngu nghe thuat quoc te (thang log)
    dict_labels = [
        "Tate Modern\nArt Terms",
        "Concise Oxford\nArt Terms",
        "Oxford Art Online\n(Grove Art)",
    ]
    dict_vals = [450, 1900, 300000]
    dict_txt = ["> 450 mục từ", "> 1.900 mục từ", "> 300.000 bài viết"]
    x1 = np.arange(len(dict_labels))

    bars1 = ax1.bar(
        x1, dict_vals, width=0.52,
        facecolor="#FFFFFF", edgecolor="#000000", linewidth=1.1, hatch="///",
    )
    ax1.set_yscale("log")
    ax1.set_ylim(100, 1500000)
    for b, lbl in zip(bars1, dict_txt):
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width() / 2, h * 1.28, lbl, ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax1.set_xticks(x1)
    ax1.set_xticklabels(dict_labels, fontsize=8.8)
    ax1.set_ylabel("Số lượng mục từ / bài viết (thang log)", fontsize=9.5)
    ax1.set_title("Quy mô nguồn từ điển thuật ngữ quốc tế", fontsize=10, fontweight="bold", pad=8)
    ax1.grid(axis="y", linestyle=":", linewidth=0.5, color="#888888")

    # Panel 2: Quy mo kho hien vat & anh mo tai bao tang quoc te (thang log)
    mus_labels = [
        "Cleveland CMA\n(Ảnh mở)",
        "Cleveland CMA\n(Hồ sơ hiện vật)",
        "V&A London\n(Bộ sưu tập)",
    ]
    mus_vals = [37000, 64000, 2800000]
    mus_txt = ["> 37.000 ảnh", "> 64.000 hồ sơ", "> 2.800.000 hiện vật"]
    x2 = np.arange(len(mus_labels))

    bars2 = ax2.bar(
        x2, mus_vals, width=0.52,
        facecolor="#FFFFFF", edgecolor="#000000", linewidth=1.1, hatch="...",
    )
    ax2.set_yscale("log")
    ax2.set_ylim(5000, 18000000)
    for b, lbl in zip(bars2, mus_txt):
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width() / 2, h * 1.28, lbl, ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(mus_labels, fontsize=8.8)
    ax2.set_ylabel("Số lượng hồ sơ / hiện vật (thang log)", fontsize=9.5)
    ax2.set_title("Quy mô kho dữ liệu bảo tàng quốc tế", fontsize=10, fontweight="bold", pad=8)
    ax2.grid(axis="y", linestyle=":", linewidth=0.5, color="#888888")

    fig.tight_layout(pad=1.6)
    save_bw(fig, "fig_1_1_international_art_sources_bw.png")


def gen_fig_1_2_vocab_survey():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.4, 4.0))

    # Panel 1: Phan bo 36 thuat ngu theo nguon trich dan chuan hoa
    src_labels = [
        "Oxford Art &\nCrafts Dictionary",
        "Duden\nBildwörterbuch",
        "Tate Art\nGlossary",
        "Britannica\nCrafts",
    ]
    src_counts = [17, 8, 6, 5]
    src_pcts = [c / 36 * 100 for c in src_counts]
    x1 = np.arange(len(src_labels))

    bars1 = ax1.bar(
        x1, src_counts, width=0.52,
        facecolor="#FFFFFF", edgecolor="#000000", linewidth=1.1, hatch="///",
    )
    ax1.set_ylim(0, 22)
    for b, c, p in zip(bars1, src_counts, src_pcts):
        ax1.text(b.get_x() + b.get_width() / 2, c + 0.5, f"{c} từ\n({p:.1f}%)", ha="center", va="bottom", fontsize=8.3, fontweight="bold")
    ax1.set_xticks(x1)
    ax1.set_xticklabels(src_labels, fontsize=8.5)
    ax1.set_ylabel("Số lượng thuật ngữ (tổng 36 từ)", fontsize=9.5)
    ax1.set_title("Phân bổ 36 thuật ngữ theo nguồn chuẩn hóa", fontsize=10, fontweight="bold", pad=8)
    ax1.grid(axis="y", linestyle=":", linewidth=0.5, color="#888888")

    # Panel 2: Phan bo theo do kho & tinh dac thu chuyen nganh
    diff_labels = [
        "Cơ bản\n(Easy)",
        "Trung bình\n(Medium)",
        "Chuyên sâu\n(Hard)",
    ]
    diff_counts = [15, 14, 7]
    diff_pcts = [c / 36 * 100 for c in diff_counts]
    hatches = ["...", "///", "xxx"]
    x2 = np.arange(len(diff_labels))

    bars2 = []
    for xi, val, ht in zip(x2, diff_counts, hatches):
        b = ax2.bar(xi, val, width=0.50, facecolor="#FFFFFF", edgecolor="#000000", linewidth=1.1, hatch=ht)
        bars2.append(b[0])

    ax2.set_ylim(0, 21)
    for b, c, p in zip(bars2, diff_counts, diff_pcts):
        ax2.text(b.get_x() + b.get_width() / 2, c + 0.5, f"{c} từ\n({p:.1f}%)", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax2.annotate(
        "58,3% thuộc nhóm\ntrung bình & chuyên sâu",
        xy=(1.5, 14.5), xytext=(1.1, 17.5),
        ha="center", fontsize=8.3, fontweight="bold",
        bbox=dict(boxstyle="square,pad=0.25", facecolor="#FFFFFF", edgecolor="#000000", lw=0.8),
    )
    ax2.set_xticks(x2)
    ax2.set_xticklabels(diff_labels, fontsize=9.0)
    ax2.set_ylabel("Số lượng thuật ngữ", fontsize=9.5)
    ax2.set_title("Phân bổ mức độ khó thuật ngữ chuyên ngành", fontsize=10, fontweight="bold", pad=8)
    ax2.grid(axis="y", linestyle=":", linewidth=0.5, color="#888888")

    fig.tight_layout(pad=1.6)
    save_bw(fig, "fig_1_2_vocab_survey_analysis_bw.png")


if __name__ == "__main__":
    gen_fig_1_1_international_sources()
    gen_fig_1_2_vocab_survey()
