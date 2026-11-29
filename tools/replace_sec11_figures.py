# -*- coding: utf-8 -*-
"""
Thay the 2 anh chup web o Muc 1.1 trong file DOCX cua nguoi dung
bang 2 bieu do so lieu phan tich den trang, giu nguyen toan bo noi dung khac.
"""

import os
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DOCX_PATH = os.path.join(ROOT_DIR, "BAO_CAO_DO_AN_TOT_NGHIEP_PTIT_MY_THUAT_VA_THU_CONG_MY_NGHE.docx")
FIG_DIR = os.path.join(ROOT_DIR, "docs", "report", "figures_bw")

BLACK = RGBColor(0, 0, 0)
FONT_NAME = "Times New Roman"


def set_run_font(run, size_pt=13, bold=False, italic=False):
    run.font.name = FONT_NAME
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = BLACK
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rFonts.set(qn(attr), FONT_NAME)


def insert_body_before(anchor, text, indent=True, italic=False, space_after=6):
    p = anchor.insert_paragraph_before("")
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.first_line_indent = Cm(1.0) if indent else Cm(0)
    r = p.add_run(text)
    set_run_font(r, size_pt=13, bold=False, italic=italic)
    return p


def insert_figure_before(anchor, img_filename, caption, width_cm=13.0):
    img_path = os.path.join(FIG_DIR, img_filename)
    if not os.path.exists(img_path):
        raise FileNotFoundError(f"Khong tim thay anh: {img_path}")
    p_img = anchor.insert_paragraph_before("")
    p_img.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.paragraph_format.first_line_indent = Cm(0)
    run_img = p_img.add_run()
    run_img.add_picture(img_path, width=Cm(width_cm))

    p_cap = anchor.insert_paragraph_before("")
    p_cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(6)
    p_cap.paragraph_format.first_line_indent = Cm(0)
    rc = p_cap.add_run(caption)
    set_run_font(rc, size_pt=12, bold=False, italic=True)


def replace_paragraph_text(p, new_text, size_pt=13, bold=False, italic=False):
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    r_new = p.add_run(new_text)
    set_run_font(r_new, size_pt=size_pt, bold=bold, italic=italic)


def find_para_by_prefix(doc, prefix, start_idx=0):
    for i in range(start_idx, len(doc.paragraphs)):
        if doc.paragraphs[i].text.strip().startswith(prefix):
            return i, doc.paragraphs[i]
    return -1, None


def remove_paragraph(p):
    el = p._element
    el.getparent().remove(el)


def run():
    doc = docx.Document(DOCX_PATH)

    idx_start, _ = find_para_by_prefix(doc, "Hình 1.1 và Hình 1.2 minh họa", start_idx=100)
    idx_1_2, p_1_2 = find_para_by_prefix(doc, "1.2. Đánh giá các hệ thống hỗ trợ học tập hiện có", start_idx=100)
    if idx_start == -1 or idx_1_2 == -1:
        raise RuntimeError(f"Khong tim thay doan chen o Muc 1.1 (idx_start={idx_start}, idx_1_2={idx_1_2})")

    to_del = [doc.paragraphs[k] for k in range(idx_start, idx_1_2)]
    for rp in to_del:
        if rp._p.find(".//" + qn("w:sectPr")) is None:
            remove_paragraph(rp)

    _, p_1_2 = find_para_by_prefix(doc, "1.2. Đánh giá các hệ thống hỗ trợ học tập hiện có", start_idx=100)

    insert_body_before(
        p_1_2,
        "Số liệu khảo sát tổng hợp tại Hình 1.1 và Hình 1.2 cho thấy sự chênh lệch lớn giữa kho tri thức học thuật quốc tế "
        "và khả năng tiếp cận của người học phổ thông. Các nguồn từ điển và bảo tàng uy tín sở hữu khối lượng thuật ngữ, "
        "hồ sơ tác phẩm rất đồ sộ (từ hơn 450 mục từ tại Tate Art Terms, hơn 1.900 mục từ trong Concise Oxford Dictionary "
        "of Art Terms đến hơn 300.000 bài viết trên Oxford Art Online cùng hơn 64.000 hồ sơ tại Cleveland CMA và 2,8 triệu "
        "hiện vật tại V&A London). Trong bộ 36 thuật ngữ chuyên ngành cốt lõi được chuẩn hóa từ các nguồn trên cho hệ thống, "
        "nhóm thuật ngữ từ điển Oxford chiếm 47,2% (17 từ), Duden Bildwörterbuch chiếm 22,2% (8 từ), Tate Art Glossary chiếm "
        "16,7% (6 từ) và Britannica Crafts chiếm 13,9% (5 từ); đặc biệt có tới 58,3% thuật ngữ (21/36 từ) thuộc nhóm mức độ "
        "trung bình và chuyên sâu, đòi hỏi quy trình học và ôn tập bài bản."
    )
    insert_figure_before(
        p_1_2,
        "fig_1_1_international_art_sources_bw.png",
        "Hình 1.1: Biểu đồ quy mô nguồn thuật ngữ và kho hiện vật tại các tổ chức mỹ thuật quốc tế",
        width_cm=13.2,
    )
    insert_figure_before(
        p_1_2,
        "fig_1_2_vocab_survey_analysis_bw.png",
        "Hình 1.2: Biểu đồ phân bổ nguồn trích dẫn và độ khó bộ 36 thuật ngữ chuyên ngành khảo sát",
        width_cm=13.2,
    )

    # Cap nhat 2 dong trong DANH MUC CAC HINH VE VA SO DO
    _, p_cap1 = find_para_by_prefix(doc, "Hình 1.1:", start_idx=40)
    if p_cap1 is not None:
        replace_paragraph_text(p_cap1, "Hình 1.1: Biểu đồ quy mô nguồn thuật ngữ và kho hiện vật tại các tổ chức mỹ thuật quốc tế", size_pt=13)
    _, p_cap2 = find_para_by_prefix(doc, "Hình 1.2:", start_idx=40)
    if p_cap2 is not None:
        replace_paragraph_text(p_cap2, "Hình 1.2: Biểu đồ phân bổ nguồn trích dẫn và độ khó bộ 36 thuật ngữ chuyên ngành khảo sát", size_pt=13)

    fallback_path = os.path.join(ROOT_DIR, "BAO_CAO_DO_AN_TOT_NGHIEP_PTIT_MY_THUAT_VA_THU_CONG_MY_NGHE_CAP_NHAT.docx")
    mirror_path = os.path.join(ROOT_DIR, "docs", "report", "BAO_CAO_DO_AN_TOT_NGHIEP_PTIT_MY_THUAT_VA_THU_CONG_MY_NGHE.docx")

    saved_primary = DOCX_PATH
    try:
        doc.save(DOCX_PATH)
        print(f"Updated Section 1.1 figures in-place: {DOCX_PATH}")
    except PermissionError:
        doc.save(fallback_path)
        saved_primary = fallback_path
        print(f"Original file locked in Word; saved updated file to: {fallback_path}")

    doc.save(mirror_path)
    print(f"Synced mirror file: {mirror_path}")
    return saved_primary


if __name__ == "__main__":
    run()
