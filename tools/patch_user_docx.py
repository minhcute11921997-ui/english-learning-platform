# -*- coding: utf-8 -*-
"""
Script cap nhat truc tiep (in-place) file DOCX ma nguoi dung da chinh sua,
giu nguyen toan bo noi dung va chinh sua cua nguoi dung:
1. Chen 2 anh khao sat den trang (Tate Art Terms & Cleveland Open Access API) vao cuoi Muc 1.1,
   dong bo Hinh 1.1 -> Hinh 1.3 cho bieu do Ebbinghaus.
2. Viet lai Muc 4.2 theo huong kiem thu chuc nang thuc te (Noi dung kiem thu,
   cho de anh kiem thu + ten anh, Ket qua kiem thu, Bang 4.1 tong hop khong to mau).
3. Dong bo so hieu bang/hinh o Muc 4.3, Danh muc bang bieu, Danh muc hinh ve va cau dan.
"""

import os
import docx
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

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


def set_table_borders_bw(table):
    tblPr = table._tbl.tblPr
    for child in list(tblPr):
        if child.tag == qn("w:tblBorders"):
            tblPr.remove(child)
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'<w:left w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'<w:right w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def set_cell_margins(cell, top=50, bottom=50, left=85, right=85):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def make_row_header(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))


def make_row_cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))


def insert_body_before(anchor, text, indent=True, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=6):
    p = anchor.insert_paragraph_before("")
    p.paragraph_format.alignment = align
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.first_line_indent = Cm(1.0) if indent else Cm(0)
    r = p.add_run(text)
    set_run_font(r, size_pt=13, bold=False, italic=italic)
    return p


def insert_h3_before(anchor, text):
    p = anchor.insert_paragraph_before("", style="Heading 3")
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.line_spacing = 1.3
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run(text)
    set_run_font(r, size_pt=13, bold=False, italic=True)
    return p


def insert_figure_before(anchor, img_filename, caption, width_cm=12.4):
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


def insert_ui_placeholder_before(anchor, caption, space_after_pt=60):
    p_space = anchor.insert_paragraph_before("")
    p_space.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_space.paragraph_format.space_before = Pt(4)
    p_space.paragraph_format.space_after = Pt(space_after_pt)
    p_space.paragraph_format.keep_with_next = True
    p_space.paragraph_format.first_line_indent = Cm(0)

    p_cap = anchor.insert_paragraph_before("")
    p_cap.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(6)
    p_cap.paragraph_format.first_line_indent = Cm(0)
    rc = p_cap.add_run(caption)
    set_run_font(rc, size_pt=12, bold=False, italic=True)


def insert_table_before(doc, anchor, title, headers, rows, col_widths_cm, col_aligns=None):
    pt = anchor.insert_paragraph_before("")
    pt.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pt.paragraph_format.space_before = Pt(8)
    pt.paragraph_format.space_after = Pt(4)
    pt.paragraph_format.keep_with_next = True
    pt.paragraph_format.first_line_indent = Cm(0)
    rt = pt.add_run(title)
    set_run_font(rt, size_pt=13, bold=False, italic=False)

    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders_bw(table)

    hdr_row = table.rows[0]
    make_row_header(hdr_row)
    for i, h_text in enumerate(headers):
        cell = hdr_row.cells[i]
        cell.width = Cm(col_widths_cm[i])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell, top=65, bottom=65, left=90, right=90)
        pc = cell.paragraphs[0]
        pc.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pc.paragraph_format.space_before = Pt(0)
        pc.paragraph_format.space_after = Pt(0)
        pc.paragraph_format.line_spacing = 1.15
        pc.paragraph_format.first_line_indent = Cm(0)
        rc = pc.add_run(h_text)
        set_run_font(rc, size_pt=12, bold=True, italic=False)

    for r_idx, r_data in enumerate(rows):
        row = table.rows[r_idx + 1]
        make_row_cant_split(row)
        for c_idx, val in enumerate(r_data):
            cell = row.cells[c_idx]
            cell.width = Cm(col_widths_cm[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell, top=50, bottom=50, left=85, right=85)
            pc = cell.paragraphs[0]
            pc.alignment = col_aligns[c_idx] if col_aligns else WD_ALIGN_PARAGRAPH.LEFT
            pc.paragraph_format.space_before = Pt(0)
            pc.paragraph_format.space_after = Pt(0)
            pc.paragraph_format.line_spacing = 1.12
            pc.paragraph_format.first_line_indent = Cm(0)
            rc = pc.add_run(str(val))
            set_run_font(rc, size_pt=11, bold=False, italic=False)

    # Move table XML right before anchor
    anchor._p.addprevious(table._tbl)

    ps = anchor.insert_paragraph_before("")
    ps.paragraph_format.space_before = Pt(0)
    ps.paragraph_format.space_after = Pt(4)
    return table


def replace_paragraph_text(p, new_text, size_pt=None, bold=None, italic=None):
    # Preserve formatting from first run if present
    r0 = p.runs[0] if p.runs else None
    sz = size_pt if size_pt is not None else (r0.font.size.pt if r0 and r0.font.size else 13)
    bd = bold if bold is not None else (bool(r0.font.bold) if r0 and r0.font.bold is not None else False)
    it = italic if italic is not None else (bool(r0.font.italic) if r0 and r0.font.italic is not None else False)
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    r_new = p.add_run(new_text)
    set_run_font(r_new, size_pt=sz, bold=bd, italic=it)


def find_para_by_prefix(doc, prefix, start_idx=0):
    for i in range(start_idx, len(doc.paragraphs)):
        if doc.paragraphs[i].text.strip().startswith(prefix):
            return i, doc.paragraphs[i]
    return -1, None


def remove_paragraph(p):
    el = p._element
    el.getparent().remove(el)


def patch_document():
    doc = docx.Document(DOCX_PATH)

    # ------------------------------------------------------------------
    # 1. Cap nhat Muc 1.1: Chen 2 anh khao sat den trang truoc Muc 1.2
    # ------------------------------------------------------------------
    idx_1_2, p_1_2 = find_para_by_prefix(doc, "1.2. Đánh giá các hệ thống hỗ trợ học tập hiện có", start_idx=100)
    if p_1_2 is None:
        raise RuntimeError("Khong tim thay tieu de Muc 1.2")

    # Tranh chen trung neu chay lai nhieu lan
    idx_ref_check, _ = find_para_by_prefix(doc, "Hình 1.1: Trang giải nghĩa thuật ngữ", start_idx=100)
    if idx_ref_check == -1:
        # Cap nhat chu thich Hinh 1.1 cu (Ebbinghaus) -> Hinh 1.3
        _, p_ebb_cap = find_para_by_prefix(doc, "Hình 1.1: Đường cong quên lãng Ebbinghaus", start_idx=115)
        if p_ebb_cap is not None:
            replace_paragraph_text(
                p_ebb_cap,
                "Hình 1.3: Đường cong quên lãng Ebbinghaus và tác động của thuật toán SM-2",
                size_pt=12, bold=False, italic=True,
            )

        insert_body_before(
            p_1_2,
            "Hình 1.1 và Hình 1.2 minh họa hai nguồn học liệu và dữ liệu mở quốc tế điển hình được khảo sát trong đề tài. "
            "Trang giải nghĩa thuật ngữ trên Tate Art Terms Glossary cung cấp định nghĩa học thuật chuẩn xác nhưng hoàn toàn "
            "bằng tiếng Anh, không có phiên âm IPA, nghĩa tiếng Việt hay công cụ ôn tập tương tác. Trong khi đó, cổng dữ liệu "
            "mở Open Access API của Bảo tàng Nghệ thuật Cleveland cung cấp hơn 64.000 hồ sơ tác phẩm và hơn 37.000 tệp ảnh "
            "hiện vật mở, đóng vai trò nguồn ngữ liệu trực quan tin cậy phục vụ bài toán nhận diện tác phẩm nghệ thuật."
        )
        insert_figure_before(
            p_1_2,
            "ref_tate_art_terms_bw.png",
            "Hình 1.1: Trang giải nghĩa thuật ngữ “Gouache” trên Tate Art Terms Glossary (nguồn: tate.org.uk)",
            width_cm=11.8,
        )
        insert_figure_before(
            p_1_2,
            "ref_cleveland_open_access_bw.png",
            "Hình 1.2: Cổng dữ liệu mở Open Access API của Bảo tàng Nghệ thuật Cleveland (nguồn: clevelandart.org)",
            width_cm=11.8,
        )

    # ------------------------------------------------------------------
    # 2. Cap nhat Muc 4.1, 4.2, 4.3, 4.4 & Ket luan
    # ------------------------------------------------------------------
    # Lam sach phan 4.1 cho nhat quan (bo chu "tu dong 48 ca" neu con, giu y nghia kiem thu chuc nang)
    _, p_intro_ch4 = find_para_by_prefix(doc, "- Chương 4:", start_idx=90)
    if p_intro_ch4 is not None:
        replace_paragraph_text(
            p_intro_ch4,
            "- Chương 4: Nội dung, minh họa và kết quả kiểm thử chức năng hệ thống cùng đánh giá định lượng mô hình AI Vision.",
            size_pt=13, bold=False, italic=False,
        )

    idx_4_2, p_4_2 = find_para_by_prefix(doc, "4.2.", start_idx=250)
    idx_4_3, p_4_3 = find_para_by_prefix(doc, "4.3.", start_idx=250)
    if p_4_2 is None or p_4_3 is None:
        raise RuntimeError("Khong tim thay tieu de Muc 4.2 hoac 4.3")

    replace_paragraph_text(p_4_2, "4.2. Nội dung và kết quả kiểm thử chức năng hệ thống", size_pt=16, bold=True, italic=False)

    # Xoa cac doan trong hoac cu giua 4.2 va 4.3 (giu p_4_2 va p_4_3)
    to_remove = [doc.paragraphs[k] for k in range(idx_4_2 + 1, idx_4_3)]
    for rp in to_remove:
        remove_paragraph(rp)

    # Re-locate p_4_3 safely after deletion
    _, p_4_3 = find_para_by_prefix(doc, "4.3.", start_idx=250)

    insert_body_before(
        p_4_3,
        "Để đánh giá mức độ hoàn thiện và tính ổn định của hệ thống trong môi trường vận hành thực tế, quá trình kiểm thử "
        "chức năng được thực hiện trực tiếp trên giao diện trình duyệt và cơ sở dữ liệu thật đối với năm phân hệ cốt lõi. "
        "Mỗi phân hệ được trình bày rõ nội dung kịch bản kiểm thử, vị trí ảnh chụp màn hình minh họa kết quả và đánh giá "
        "kết quả thu được."
    )

    test_sections = [
        (
            "4.2.1. Kiểm thử chức năng đăng ký, đăng nhập và bảo mật tài khoản",
            "Nội dung kiểm thử: thực hiện đăng ký tài khoản học viên mới với kiểm tra hợp lệ hóa email và mật khẩu; thử đăng ký trùng email để kiểm tra xử lý lỗi; đăng nhập bằng tài khoản thường và tài khoản Google OAuth; nhập sai mật khẩu 5 lần liên tiếp để kiểm tra cơ chế khóa tạm thời 15 phút; và kiểm tra tự động làm mới phiên làm việc khi Access Token hết hạn.",
            "Hình 4.1: Minh họa kiểm thử chức năng đăng ký, đăng nhập và bảo mật khóa tài khoản",
            "Kết quả kiểm thử: hệ thống tạo tài khoản đúng vai trò học viên, từ chối trùng lặp email hoặc tên đăng nhập, khóa tạm thời sau 5 lần nhập sai kèm thông báo thời gian chờ chính xác và tự động xoay vòng Refresh Token mà không làm gián đoạn phiên học.",
        ),
        (
            "4.2.2. Kiểm thử chức năng học từ vựng Flashcard 3D và làm bài tập củng cố 4 dạng",
            "Nội dung kiểm thử: duyệt danh mục 2 chuyên đề Mỹ thuật và Thủ công mỹ nghệ với 36 thuật ngữ; kiểm tra lật thẻ Flashcard 3D bằng chuột và phím tắt, phát âm chuẩn IPA, xem ghi chú văn hóa và phóng to ảnh tác phẩm; tạo bài tập củng cố gồm đủ 4 dạng câu hỏi (nhìn tranh đoán từ, Anh – Việt, Việt – Anh, điền từ vào câu ví dụ); tải lại trang giữa chừng để kiểm tra khôi phục bài làm và bấm nộp bài.",
            "Hình 4.2: Minh họa kiểm thử học Flashcard 3D và làm bài tập củng cố 4 dạng câu hỏi",
            "Kết quả kiểm thử: giao diện Flashcard phản hồi mượt mà, hiển thị đầy đủ hình ảnh và phát âm; bộ đề sinh ngẫu nhiên đúng 4 dạng với 3 phương án nhiễu hợp lý cùng chủ đề; sau khi tải lại trang vẫn giữ nguyên đề thi và đáp án đang chọn; kết quả chấm điểm và giải thích hiển thị chính xác ngay sau khi nộp.",
        ),
        (
            "4.2.3. Kiểm thử chức năng ôn tập ngắt quãng SM-2 và quản lý sổ từ cá nhân",
            "Nội dung kiểm thử: đánh dấu các thuật ngữ đã học để khởi tạo lịch ôn tập; thực hiện phiên ôn tập đến hạn hôm nay với các mức đánh giá phản hồi khác nhau (q từ 0 đến 5) để đối chiếu ngày hẹn ôn tiếp theo và điều kiện chuyển trạng thái thành thạo; tạo mới sổ từ vựng cá nhân, thêm từ riêng tư và kiểm tra cách ly dữ liệu giữa các tài khoản học viên khác nhau.",
            "Hình 4.3: Minh họa kiểm thử ôn tập ngắt quãng SM-2 và đồng bộ lịch hẹn",
            "Kết quả kiểm thử: khi chọn mức nhớ tốt hoặc dễ, khoảng cách ngày ôn tăng dần đúng quy luật SM-2 (1 ngày, 6 ngày, 15 ngày); khi chọn mức quên hoặc sai, hệ thống đặt lại lịch ôn về ngày hôm sau; sổ từ cá nhân cập nhật tức thì và bảo đảm tài khoản khác không truy cập được từ riêng tư.",
        ),
        (
            "4.2.4. Kiểm thử chức năng nhận diện ảnh tác phẩm nghệ thuật bằng AI Vision",
            "Nội dung kiểm thử: tải lên ảnh tác phẩm thực tế thuộc các loại hình tranh sơn dầu, màu nước, gốm sứ, sơn mài và chạm khắc gỗ để kiểm tra top thuật ngữ gợi ý, độ tin cậy và liên kết tới từ điển; đồng thời thử tải lên ảnh ngoài miền nghệ thuật (ảnh đồ vật hoặc văn bản thông thường) để kiểm tra cảnh báo từ chối OOD và gửi phản hồi xác nhận hoặc sửa nhãn.",
            "Hình 4.4: Minh họa kiểm thử nhận diện ảnh tác phẩm bằng AI Vision và lọc ảnh ngoài miền",
            "Kết quả kiểm thử: dịch vụ AI Vision nhận diện đúng thuật ngữ chuyên ngành của tác phẩm trong nhóm gợi ý đầu tiên kèm thông tin ngữ nghĩa song ngữ; các ảnh ngoài miền được phát hiện và cảnh báo từ chối rõ ràng; phản hồi hiệu đính nhãn được lưu đầy đủ xuống bảng dữ liệu phản hồi.",
        ),
        (
            "4.2.5. Kiểm thử chức năng quản trị người dùng và kho từ vựng hệ thống",
            "Nội dung kiểm thử: dùng tài khoản học viên truy cập đường dẫn quản trị để kiểm tra chặn phân quyền; đăng nhập bằng tài khoản Quản trị viên để thực hiện tìm kiếm danh sách người dùng có phân trang, khóa và mở khóa tài khoản học viên, thử tự khóa hoặc tự hạ quyền chính mình, thêm mới hoặc chỉnh sửa thuật ngữ trong kho từ vựng và kiểm tra nhật ký thao tác quản trị.",
            "Hình 4.5: Minh họa kiểm thử chức năng quản trị người dùng và kho từ vựng của Admin",
            "Kết quả kiểm thử: tài khoản học viên bị từ chối truy cập khu vực quản trị; Quản trị viên thao tác khóa tài khoản và cập nhật kho thuật ngữ thành công, đồng thời hệ thống ngăn chặn chính xác hành vi tự khóa hoặc tự hạ quyền Admin cuối cùng và ghi nhận đầy đủ nhật ký kiểm toán.",
        ),
    ]

    for h3_title, content_txt, fig_cap, result_txt in test_sections:
        insert_h3_before(p_4_3, h3_title)
        insert_body_before(p_4_3, content_txt)
        insert_ui_placeholder_before(p_4_3, fig_cap, space_after_pt=54)
        insert_body_before(p_4_3, result_txt)

    insert_table_before(
        doc,
        p_4_3,
        "Bảng 4.1: Tổng hợp nội dung và kết quả kiểm thử chức năng hệ thống",
        ["STT", "Phân hệ kiểm thử", "Nội dung kiểm thử chính", "Ảnh minh họa", "Kết quả"],
        [
            ["1", "Xác thực và bảo mật tài khoản", "Đăng ký, đăng nhập thường/Google, khóa tạm thời sau 5 lần sai, làm mới token", "Hình 4.1", "Đạt"],
            ["2", "Flashcard 3D và Bài tập 4 dạng", "Lật thẻ, phát âm IPA, sinh đề 4 dạng, lưu nháp khi reload và chấm điểm", "Hình 4.2", "Đạt"],
            ["3", "Ôn tập SM-2 và Sổ từ cá nhân", "Tính lịch ôn theo mức q (0–5), chuyển trạng thái thành thạo, tạo từ riêng tư", "Hình 4.3", "Đạt"],
            ["4", "Nhận diện ảnh bằng AI Vision", "Phân loại ảnh tranh và thủ công mỹ nghệ, từ chối ảnh ngoài miền OOD, gửi phản hồi", "Hình 4.4", "Đạt"],
            ["5", "Quản trị hệ thống (Admin)", "Chặn quyền learner, quản lý người dùng, CRUD kho từ, chống tự hạ quyền và Audit Log", "Hình 4.5", "Đạt"],
        ],
        [1.1, 3.6, 6.6, 2.2, 2.0],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER],
    )

    # Cap nhat so hieu Bang & Hinh trong Muc 4.3
    for i in range(250, len(doc.paragraphs)):
        t = doc.paragraphs[i].text.strip()
        if t.startswith("Bảng 4.3: Kết quả thực nghiệm"):
            replace_paragraph_text(doc.paragraphs[i], "Bảng 4.2: Kết quả thực nghiệm đánh giá mô hình AI Vision trước và sau tối ưu", size_pt=13, bold=False, italic=False)
        elif t.startswith("Hình 4.1: Biểu đồ so sánh"):
            replace_paragraph_text(doc.paragraphs[i], "Hình 4.6: Biểu đồ so sánh chỉ số đánh giá AI Vision trước và sau tối ưu mô hình", size_pt=12, bold=False, italic=True)
        elif t.startswith("Kết quả ở Bảng 4.3 và Hình 4.1"):
            replace_paragraph_text(
                doc.paragraphs[i],
                t.replace("Bảng 4.3 và Hình 4.1", "Bảng 4.2 và Hình 4.6"),
                size_pt=13, bold=False, italic=False,
            )
        elif t.startswith("Để kiểm tra tính tổng quát hóa"):
            replace_paragraph_text(
                doc.paragraphs[i],
                t.replace("Bảng 4.4 và Hình 4.2", "Bảng 4.3 và Hình 4.7"),
                size_pt=13, bold=False, italic=False,
            )
        elif t.startswith("Bảng 4.4: Độ chính xác AI Vision"):
            replace_paragraph_text(doc.paragraphs[i], "Bảng 4.3: Độ chính xác AI Vision theo khía cạnh và trên tập Gold Benchmark độc lập", size_pt=13, bold=False, italic=False)
        elif t.startswith("Hình 4.2: Biểu đồ độ chính xác"):
            replace_paragraph_text(doc.paragraphs[i], "Hình 4.7: Biểu đồ độ chính xác AI Vision theo khía cạnh và trên tập Gold Benchmark", size_pt=12, bold=False, italic=True)
        elif t.startswith("Chương 4 đã chứng minh tính đúng đắn"):
            replace_paragraph_text(
                doc.paragraphs[i],
                "Chương 4 đã chứng minh tính đúng đắn, an toàn và hiệu quả thực nghiệm của hệ thống học từ vựng tiếng Anh chuyên ngành Mỹ thuật và Thủ công mỹ nghệ thông qua kết quả kiểm thử chức năng đầy đủ trên cả năm phân hệ cùng các số liệu đánh giá AI Vision trên 2.162 ảnh trong miền, 173 ảnh ngoài miền và tập kiểm chứng độc lập từ bảo tàng quốc tế.",
                size_pt=13, bold=False, italic=False,
            )
        elif "đạt 48/48 ca kiểm thử tự động thành công" in t:
            replace_paragraph_text(
                doc.paragraphs[i],
                t.replace("đạt 48/48 ca kiểm thử tự động thành công", "kiểm thử chức năng đạt yêu cầu trên cả 5 phân hệ nghiệp vụ"),
                size_pt=13, bold=False, italic=False,
            )

    # ------------------------------------------------------------------
    # 3. Dong bo DANH MUC CAC BANG BIEU va DANH MUC CAC HINH VE VA SO DO
    # ------------------------------------------------------------------
    idx_dm_bang, _ = find_para_by_prefix(doc, "DANH MỤC CÁC BẢNG BIỂU", start_idx=40)
    idx_dm_hinh, p_dm_hinh = find_para_by_prefix(doc, "DANH MỤC CÁC HÌNH VẼ VÀ SƠ ĐỒ", start_idx=40)
    idx_loimodau, p_loimodau = find_para_by_prefix(doc, "LỜI MỞ ĐẦU", start_idx=40)

    if idx_dm_bang != -1 and idx_dm_hinh != -1:
        # Xoa cac dong bang 4.x cu trong danh muc bang bieu va thay moi
        for k in range(idx_dm_bang + 1, idx_dm_hinh):
            txt = doc.paragraphs[k].text.strip()
            if txt.startswith("Bảng 4.1:"):
                replace_paragraph_text(doc.paragraphs[k], "Bảng 4.1: Tổng hợp nội dung và kết quả kiểm thử chức năng hệ thống", size_pt=13, bold=False, italic=False)
            elif txt.startswith("Bảng 4.2:"):
                replace_paragraph_text(doc.paragraphs[k], "Bảng 4.2: Kết quả thực nghiệm đánh giá mô hình AI Vision trước và sau tối ưu", size_pt=13, bold=False, italic=False)
            elif txt.startswith("Bảng 4.3:"):
                replace_paragraph_text(doc.paragraphs[k], "Bảng 4.3: Độ chính xác AI Vision theo khía cạnh và trên tập Gold Benchmark độc lập", size_pt=13, bold=False, italic=False)
            elif txt.startswith("Bảng 4.4:"):
                remove_paragraph(doc.paragraphs[k])

    # Re-find idx_dm_hinh & idx_loimodau sau khi xoa 1 dong
    idx_dm_hinh, p_dm_hinh = find_para_by_prefix(doc, "DANH MỤC CÁC HÌNH VẼ VÀ SƠ ĐỒ", start_idx=40)
    idx_loimodau, p_loimodau = find_para_by_prefix(doc, "LỜI MỞ ĐẦU", start_idx=40)
    if idx_dm_hinh != -1 and idx_loimodau != -1:
        anchor_fig_list = p_loimodau
        to_del_figs = []
        for k in range(idx_dm_hinh + 1, idx_loimodau):
            pk = doc.paragraphs[k]
            if pk._p.find(".//" + qn("w:sectPr")) is not None:
                anchor_fig_list = pk
            else:
                to_del_figs.append(pk)
        for pk in to_del_figs:
            remove_paragraph(pk)
        new_figs = [
            "Hình 1.1: Trang giải nghĩa thuật ngữ “Gouache” trên Tate Art Terms Glossary (nguồn: tate.org.uk)",
            "Hình 1.2: Cổng dữ liệu mở Open Access API của Bảo tàng Nghệ thuật Cleveland (nguồn: clevelandart.org)",
            "Hình 1.3: Đường cong quên lãng Ebbinghaus và tác động của thuật toán SM-2",
            "Hình 2.1: Sơ đồ Use Case tổng quát hệ thống học từ vựng tiếng Anh chuyên ngành Mỹ thuật và Thủ công mỹ nghệ",
            "Hình 2.2: Sơ đồ Use Case phân rã phân hệ học tập SM-2 và nhận diện AI Vision",
            "Hình 2.3: Sơ đồ tuần tự luồng xác thực JWT và xoay vòng Refresh Token Rotation",
            "Hình 2.4: Sơ đồ tuần tự luồng ôn tập từ vựng SM-2 bọc trong Sequelize Transaction",
            "Hình 2.5: Sơ đồ tuần tự luồng nhận diện ảnh tác phẩm qua AI Vision Microservice",
            "Hình 2.6: Sơ đồ hoạt động quy trình sinh đề bài tập 4 dạng và chấm điểm chống nộp lặp",
            "Hình 2.7: Sơ đồ kiến trúc tổng thể hệ thống học từ vựng tiếng Anh chuyên ngành Mỹ thuật và Thủ công mỹ nghệ",
            "Hình 2.8: Sơ đồ thực thể liên kết (ERD) 13 bảng dữ liệu hệ thống",
            "Hình 3.1: Giao diện đăng nhập và đăng ký tài khoản của hệ thống",
            "Hình 3.2: Giao diện danh mục chủ đề và chi tiết thuật ngữ mỹ thuật kèm ảnh minh họa",
            "Hình 3.3: Giao diện học từ vựng bằng thẻ ghi nhớ Flashcard 3D",
            "Hình 3.4: Giao diện bài tập củng cố 4 dạng câu hỏi và xem giải thích sau nộp bài",
            "Hình 3.5: Giao diện ôn tập ngắt quãng thông minh theo thuật toán SM-2",
            "Hình 3.6: Giao diện nhận diện ảnh tác phẩm nghệ thuật bằng AI Vision và phản hồi nhãn",
            "Hình 4.1: Minh họa kiểm thử chức năng đăng ký, đăng nhập và bảo mật khóa tài khoản",
            "Hình 4.2: Minh họa kiểm thử học Flashcard 3D và làm bài tập củng cố 4 dạng câu hỏi",
            "Hình 4.3: Minh họa kiểm thử ôn tập ngắt quãng SM-2 và đồng bộ lịch hẹn",
            "Hình 4.4: Minh họa kiểm thử nhận diện ảnh tác phẩm bằng AI Vision và lọc ảnh ngoài miền",
            "Hình 4.5: Minh họa kiểm thử chức năng quản trị người dùng và kho từ vựng của Admin",
            "Hình 4.6: Biểu đồ so sánh chỉ số đánh giá AI Vision trước và sau tối ưu mô hình",
            "Hình 4.7: Biểu đồ độ chính xác AI Vision theo khía cạnh và trên tập Gold Benchmark",
        ]
        for item in new_figs:
            insert_body_before(anchor_fig_list, item, indent=False, space_after=3)

    # Save in-place
    doc.save(DOCX_PATH)
    print(f"Successfully patched in-place: {DOCX_PATH}")


if __name__ == "__main__":
    patch_document()
