"""Tạo báo cáo cuối kỳ dạng Word (.docx) từ kết quả của dự án.

Mọi con số trong báo cáo lấy từ REPORT.md / PROGRESS.md, tức là do các script
trong src/ in ra. Chạy:  .venv\\Scripts\\python src\\make_report_docx.py
Đầu ra: BaoCao_CuoiKy_PM25_HCMC.docx ở thư mục gốc dự án.
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "results" / "figures"
OUT = ROOT / "BaoCao_CuoiKy_PM25_HCMC.docx"
FONT = "Times New Roman"

doc = Document()

# ---------- Trang và kiểu chữ ----------
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.left_margin, sec.right_margin = Cm(3.0), Cm(2.0)
sec.top_margin, sec.bottom_margin = Cm(2.0), Cm(2.0)
TEXT_WIDTH = Cm(16.0)


def set_font(style, size, bold=False, italic=False, color=None):
    style.font.name = FONT
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    if color is not None:
        style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(k), FONT)
    for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(k)) is not None:
            del rfonts.attrib[qn(k)]


normal = doc.styles["Normal"]
set_font(normal, 13)
normal.paragraph_format.line_spacing = 1.3
normal.paragraph_format.space_after = Pt(6)

BLACK = RGBColor(0, 0, 0)
for name, size, before, after in [("Heading 1", 16, 0, 12), ("Heading 2", 14, 12, 6), ("Heading 3", 13, 10, 4)]:
    st = doc.styles[name]
    set_font(st, size, bold=True, color=BLACK)
    st.paragraph_format.space_before = Pt(before)
    st.paragraph_format.space_after = Pt(after)
    st.paragraph_format.keep_with_next = True
    st.paragraph_format.line_spacing = 1.2
doc.styles["Heading 3"].font.italic = True
set_font(doc.styles["Caption"], 12, italic=True, color=BLACK)
doc.styles["Caption"].paragraph_format.space_after = Pt(10)
for name in ("List Bullet", "List Number"):
    set_font(doc.styles[name], 13)
    doc.styles[name].paragraph_format.space_after = Pt(3)
    doc.styles[name].paragraph_format.line_spacing = 1.3


# ---------- Tiện ích ----------
def add_runs(p, text):
    """Ghi text vào đoạn, hỗ trợ **đậm** và *nghiêng*."""
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", text):
        if not part:
            continue
        if part.startswith("**"):
            p.add_run(part[2:-2]).bold = True
        elif part.startswith("*"):
            p.add_run(part[1:-1]).italic = True
        else:
            p.add_run(part)
    return p


def para(text, align="justify", indent=True, style=None):
    p = doc.add_paragraph(style=style)
    add_runs(p, text)
    p.alignment = {"justify": WD_ALIGN_PARAGRAPH.JUSTIFY, "center": WD_ALIGN_PARAGRAPH.CENTER,
                   "left": WD_ALIGN_PARAGRAPH.LEFT}[align]
    if indent and align == "justify":
        p.paragraph_format.first_line_indent = Cm(1.0)
    return p


def bullets(items, numbered=False):
    for it in items:
        p = doc.add_paragraph(style="List Number" if numbered else "List Bullet")
        add_runs(p, it)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def formula(text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.italic = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)


def h1(t, new_page=False):
    hp = doc.add_heading(t, level=1)
    hp.paragraph_format.page_break_before = new_page


def h2(t):
    doc.add_heading(t, level=2)


def h3(t):
    doc.add_heading(t, level=3)


def shade(cell, hex_fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcpr.append(shd)


def repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trpr.append(el)


TABLE_NO = [0]
FIG_NO = [0]
CHAPTER = [0]


def caption(kind, text):
    if kind == "Bảng":
        TABLE_NO[0] += 1
        n = TABLE_NO[0]
    else:
        FIG_NO[0] += 1
        n = FIG_NO[0]
    p = doc.add_paragraph(style="Caption")
    r = p.add_run(f"{kind} {CHAPTER[0]}.{n}. ")
    r.bold = True
    r.italic = False
    p.add_run(text)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p


def table(header, rows, widths_cm, title, font_size=11, first_col_left=True, note=None, left_cols=()):
    cap = caption("Bảng", title)
    cap.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    for i, h in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        p = c.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(font_size)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        shade(c, "D9E2F3")
    repeat_header(t.rows[0])
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            add_runs(p, str(v))
            for r in p.runs:
                r.font.size = Pt(font_size)
            left = (i == 0 and first_col_left) or i in left_cols
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if left else WD_ALIGN_PARAGRAPH.CENTER
    for row in t.rows:
        for i, w in enumerate(widths_cm):
            row.cells[i].width = Cm(w)
            for p in row.cells[i].paragraphs:
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.1
    if note:
        p = doc.add_paragraph()
        r = p.add_run(note)
        r.italic = True
        r.font.size = Pt(11)
    else:
        doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


def figure(fname, title, width_cm=15.5):
    path = FIG / fname
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    caption("Hình", title)


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def field(paragraph, instr):
    r = paragraph.add_run()
    a = OxmlElement("w:fldChar")
    a.set(qn("w:fldCharType"), "begin")
    r._r.append(a)
    r2 = paragraph.add_run()
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = instr
    r2._r.append(it)
    r3 = paragraph.add_run()
    b = OxmlElement("w:fldChar")
    b.set(qn("w:fldCharType"), "separate")
    r3._r.append(b)
    paragraph.add_run("Nhấn chuột phải → Update Field để cập nhật mục lục." if "TOC" in instr else "1")
    r4 = paragraph.add_run()
    c = OxmlElement("w:fldChar")
    c.set(qn("w:fldCharType"), "end")
    r4._r.append(c)


def chapter(title):
    CHAPTER[0] += 1
    TABLE_NO[0] = 0
    FIG_NO[0] = 0
    h1(f"CHƯƠNG {CHAPTER[0]}. {title}", new_page=True)


# =====================================================================
# TRANG BÌA
# =====================================================================
def cover_line(text, size=13, bold=False, space_after=6, italic=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    r.font.size = Pt(size)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space_after)
    return p


cover_line("ĐẠI HỌC ĐÀ NẴNG", 12, True, 0)
cover_line("TRƯỜNG ĐẠI HỌC CÔNG NGHỆ THÔNG TIN VÀ TRUYỀN THÔNG VIỆT – HÀN", 11.5, True, 0)
cover_line("─────────────", 13, False, 60)
cover_line("BÁO CÁO CUỐI KỲ", 20, True, 6)
cover_line("Học phần: [Tên học phần]", 14, False, 48)
cover_line("TÁI LẬP NGHIÊN CỨU DỰ BÁO NỒNG ĐỘ", 18, True, 0)
cover_line("BỤI MỊN PM2.5 THEO GIỜ TẠI TP. HỒ CHÍ MINH", 18, True, 12)
cover_line("bằng các mô hình thống kê và học máy, và ứng dụng tính VN_AQI", 14, False, 72, italic=True)

info = doc.add_table(rows=4, cols=2)
info.alignment = WD_TABLE_ALIGNMENT.CENTER
for i, (k, v) in enumerate([("Giảng viên hướng dẫn:", "[Họ và tên giảng viên]"),
                            ("Sinh viên thực hiện:", "[Họ và tên sinh viên]"),
                            ("Mã sinh viên:", "[MSSV]"),
                            ("Lớp:", "[Lớp]")]):
    info.cell(i, 0).text = k
    info.cell(i, 1).text = v
    info.cell(i, 0).width = Cm(6)
    info.cell(i, 1).width = Cm(7)
    info.cell(i, 0).paragraphs[0].runs[0].bold = True
for _ in range(6):
    doc.add_paragraph()
cover_line("Đà Nẵng, tháng 12 năm 2026", 13, False, 0, italic=True)

# Phần thân: đánh số trang ở chân trang
body = doc.add_section(WD_SECTION.NEW_PAGE)
body.footer.is_linked_to_previous = False
fp = body.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
field(fp, "PAGE")
sec.different_first_page_header_footer = True

# =====================================================================
# MỤC LỤC
# =====================================================================
p = doc.add_paragraph()
r = p.add_run("MỤC LỤC")
r.bold = True
r.font.size = Pt(16)
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
toc = doc.add_paragraph()
field(toc, 'TOC \\o "1-2" \\h \\z \\u')

# =====================================================================
# TÓM TẮT
# =====================================================================
h1("TÓM TẮT", new_page=True)
para("Báo cáo này tái lập nghiên cứu của Nguyen và cộng sự (2024) về dự báo nồng độ bụi mịn PM2.5 theo giờ tại "
     "TP. Hồ Chí Minh. Bài toán là dự báo nồng độ của giờ kế tiếp từ 24 giờ trước đó trên chuỗi đơn biến đo tại trạm "
     "Đại sứ quán Mỹ giai đoạn 2018–2022. Sáu mô hình được so sánh: ARIMA, hồi quy tuyến tính (LR), rừng ngẫu nhiên (RF), "
     "LSTM, Bi-LSTM và CNN+Bi-LSTM, trong hai thí nghiệm: TN1 kiểm tra trên năm 2021 và TN2 kiểm tra trên năm 2022. "
     "Nồng độ dự báo sau đó được dùng để tính chỉ số chất lượng không khí Việt Nam (VN_AQI) theo Quyết định 1459/QĐ-TCMT.")
para("Bản tái lập khớp bài báo ở TN1: R² của 5 mô hình học máy nằm trong khoảng 0,700–0,709 (bài: 0,69–0,70), và "
     "CNN+Bi-LSTM có RMSE thấp nhất (7,96 µg/m³). Ở TN2, R² khớp bài nhưng MAE, MSE và MAPE cao hơn bài 10–18% ở mọi mô "
     "hình, do tập giờ đánh giá năm 2022 (68 ngày thiếu dữ liệu) không tái lập được chính xác. Đóng góp chính của bản tái "
     "lập là hai phép kiểm tra không có trong bài. Thứ nhất, chênh lệch RMSE giữa 5 mô hình (0,11) nhỏ hơn mức dao động khi "
     "chỉ đổi seed của CNN+Bi-LSTM (0,34), nên không mô hình nào tốt hơn rõ rệt. Thứ hai, so với mốc đơn giản “giờ sau = "
     "giờ trước”, các mô hình chỉ giảm RMSE 6,7–8,7%.")
para("Về VN_AQI, mức Tốt được xác định đúng khoảng 95% số giờ và mức Trung bình 72–80%, nhưng mức Kém chỉ đúng 58–62% "
     "và mức Xấu 40–50%. Lỗi nghiêng về phía báo thấp hơn mức thật. Ở các giờ trên 50 µg/m³, mọi mô hình đoán thấp "
     "trung bình 12–15 µg/m³. Như vậy, nồng độ dự báo đủ dùng ở các mức thường gặp nhưng chưa đủ tin cậy cho cảnh báo ô nhiễm.")
p = para("**Từ khóa:** PM2.5, dự báo chuỗi thời gian, ARIMA, LSTM, CNN+Bi-LSTM, VN_AQI, tái lập nghiên cứu.", indent=False)

# =====================================================================
# CHƯƠNG 1
# =====================================================================
chapter("MỞ ĐẦU")
h2("1.1. Bối cảnh và lý do chọn đề tài")
para("Bụi mịn PM2.5 (hạt có đường kính khí động học không quá 2,5 µm) là chất ô nhiễm không khí có ảnh hưởng lớn nhất "
     "đến sức khỏe, do hạt đủ nhỏ để đi sâu vào phổi và máu. Tại TP. Hồ Chí Minh, nồng độ PM2.5 dao động mạnh theo mùa và "
     "theo giờ trong ngày, nên một dự báo ngắn hạn theo giờ có ích cho việc cảnh báo sớm cho người dân.")
para("Nguyen và cộng sự (2024) đã so sánh các mô hình thống kê và học máy cho bài toán này, dùng số liệu đo của trạm "
     "Đại sứ quán Mỹ, và kết luận các mô hình học sâu cho kết quả tốt nhất. Tái lập một nghiên cứu đã công bố giúp kiểm "
     "chứng kết luận đó, đồng thời là cách học kỹ quy trình phân tích chuỗi thời gian từ dữ liệu thô đến đánh giá mô hình. "
     "Bài báo truy cập mở (giấy phép CC BY 4.0) và dữ liệu vẫn còn được lưu trữ công khai, nên việc tái lập là khả thi.")
h2("1.2. Mục tiêu")
para("Đề tài có hai mục tiêu, trùng với hai mục tiêu của bài báo gốc:")
bullets(["**Mục tiêu 1:** xác định mô hình dự báo PM2.5 theo giờ tốt nhất trong 6 mô hình, và đánh giá mức chênh lệch "
         "đó có ý nghĩa hay không.",
         "**Mục tiêu 2:** đánh giá nồng độ dự báo có đủ tốt để xác định mức VN_AQI theo giờ và theo ngày hay không, nhất "
         "là ở các mức Kém và Xấu."])
para("Ngoài ra, đề tài bổ sung ba phép kiểm tra không có trong bài: so sánh với mốc dự báo “giờ sau = giờ trước”, "
     "đo độ dao động của kết quả theo seed, và phân tích riêng sai số ở các giờ ô nhiễm cao.")
h2("1.3. Phạm vi và cách tiếp cận")
bullets(["**Dữ liệu:** PM2.5 theo giờ tại trạm Đại sứ quán Mỹ, TP. Hồ Chí Minh, từ 00h 01/01/2018 đến 23h 31/12/2022.",
         "**Bài toán:** dự báo một bước (giờ kế tiếp) từ 24 giờ trước, chuỗi đơn biến, không dùng số liệu khí tượng.",
         "**Hai thí nghiệm:** TN1 huấn luyện 2018–2020, kiểm tra 2021; TN2 huấn luyện 2018–2021, kiểm tra 2022.",
         "**Cách làm:** chia thành 11 giai đoạn (0–10), mỗi giai đoạn một script Python, có điểm dừng để kiểm tra kết "
         "quả. Mọi quyết định khác bài được ghi lại kèm lý do. Mọi con số trong báo cáo do code in ra."])
h2("1.4. Bố cục báo cáo")
para("Chương 2 trình bày cơ sở lý thuyết của các mô hình, chỉ số đánh giá và VN_AQI. Chương 3 mô tả dữ liệu, tiền xử "
     "lý và thiết kế thí nghiệm. Chương 4 trình bày kết quả. Chương 5 thảo luận hai mục tiêu và các hạn chế. Chương 6 "
     "kết luận và đề xuất hướng phát triển.")

# =====================================================================
# CHƯƠNG 2
# =====================================================================
chapter("CƠ SỞ LÝ THUYẾT")
h2("2.1. Bài toán dự báo chuỗi thời gian")
para("Cho chuỗi nồng độ theo giờ y₁, y₂, …, bài toán là ước lượng yₜ từ cửa sổ 24 giá trị trước đó "
     "[yₜ₋₂₄, …, yₜ₋₁]. Mỗi cửa sổ là một mẫu học có giám sát với đầu vào 24 chiều và đầu ra một giá trị. Cách biến đổi "
     "này cho phép dùng cả mô hình thống kê cổ điển lẫn mô hình học máy trên cùng một bài toán.")
h2("2.2. Mô hình ARIMA")
para("ARIMA(p, d, q) (Box và Jenkins) mô hình hóa chuỗi sau khi lấy sai phân bậc d, với p số hạng tự hồi quy và q số "
     "hạng trung bình trượt của sai số:")
formula("(1 − φ₁B − … − φₚBᵖ)(1 − B)ᵈ yₜ = (1 + θ₁B + … + θ_qB^q) εₜ")
para("trong đó B là toán tử trễ và εₜ là nhiễu trắng. Bậc (p, q) được chọn bằng auto_arima theo tiêu chí AIC, tham "
     "số ước lượng bằng hợp lý cực đại (MLE).")
h2("2.3. Hồi quy tuyến tính và rừng ngẫu nhiên")
para("**Hồi quy tuyến tính (LR)** dự báo yₜ là tổ hợp tuyến tính của 24 giá trị trễ cộng hệ số chặn, ước lượng bằng "
     "bình phương tối thiểu. Mô hình tất định, huấn luyện rất nhanh và dễ diễn giải qua hệ số của từng độ trễ.")
para("**Rừng ngẫu nhiên (RF)** (Breiman, 2001) là tập hợp nhiều cây hồi quy, mỗi cây học trên một mẫu bootstrap của dữ "
     "liệu. Dự báo là trung bình dự báo của các cây. RF bắt được quan hệ phi tuyến nhưng không ngoại suy ra ngoài khoảng "
     "giá trị đã thấy khi huấn luyện.")
h2("2.4. Mạng LSTM, Bi-LSTM và CNN+Bi-LSTM")
para("**LSTM** (Hochreiter và Schmidhuber, 1997) là mạng hồi quy có ô nhớ và ba cổng (quên, vào, ra) điều khiển dòng "
     "thông tin, giúp học phụ thuộc dài hạn mà tránh hiện tượng tiêu biến gradient của RNN thông thường.")
para("**Bi-LSTM** (Schuster và Paliwal, 1997) đọc chuỗi đầu vào theo cả hai chiều và ghép trạng thái ẩn của hai chiều. "
     "Với cửa sổ 24 giờ đã biết trọn vẹn, chiều ngược cho thêm một góc nhìn về cấu trúc của cửa sổ.")
para("**CNN+Bi-LSTM** đặt một lớp tích chập một chiều (Conv1D) trước Bi-LSTM để trích đặc trưng tại từng bước thời gian, "
     "sau đó dùng lớp gộp trung bình toàn cục và các lớp kết nối đầy đủ để ra dự báo.")
h2("2.5. Chỉ số đánh giá")
para("Với yᵢ là giá trị thực đo, ŷᵢ là giá trị dự báo, ȳ là trung bình thực đo và n là số giờ đánh giá:")
formula("R² = 1 − Σ(yᵢ − ŷᵢ)² / Σ(yᵢ − ȳ)²")
formula("MAE = (1/n) Σ|yᵢ − ŷᵢ|        MSE = (1/n) Σ(yᵢ − ŷᵢ)²        RMSE = √MSE")
formula("MAPE = (100%/n) Σ|yᵢ − ŷᵢ| / yᵢ")
para("MAPE nhạy với các giờ có nồng độ thấp: cùng một sai số tuyệt đối sẽ thành sai số phần trăm lớn khi yᵢ nhỏ. "
     "Điểm này quan trọng khi giải thích kết quả năm 2021.")
h2("2.6. Chỉ số chất lượng không khí VN_AQI")
para("Theo Quyết định 1459/QĐ-TCMT (2019) của Tổng cục Môi trường, AQI giờ của PM2.5 được tính từ giá trị Nowcast của "
     "12 giờ gần nhất (c₁ là giờ hiện tại):")
formula("w* = c_min / c_max;   w = w* nếu w* > 0,5, ngược lại w = 0,5;   Nowcast = Σ wⁱ⁻¹cᵢ / Σ wⁱ⁻¹")
para("Nowcast chỉ được tính khi có số liệu ở ít nhất 2 trong 3 giờ gần nhất. AQI ngày dùng trung bình 24 giờ. Nồng độ "
     "được quy đổi sang AQI bằng nội suy tuyến tính theo bảng ngưỡng (Bảng 2.1), rồi xếp vào 6 mức: Tốt (0–50), "
     "Trung bình (51–100), Kém (101–150), Xấu (151–200), Rất xấu (201–300), Nguy hại (trên 300).")
table(["BP (µg/m³)", "0", "25", "50", "80", "150", "250", "350", "500"],
      [["I (AQI)", "0", "50", "100", "150", "200", "300", "400", "500"]],
      [3.2] + [1.6] * 8, "Bảng ngưỡng quy đổi PM2.5 sang VN_AQI (QĐ 1459/QĐ-TCMT)")
formula("AQI = (Iᵢ₊₁ − Iᵢ) / (BPᵢ₊₁ − BPᵢ) × (Nowcast − BPᵢ) + Iᵢ")

# =====================================================================
# CHƯƠNG 3
# =====================================================================
chapter("DỮ LIỆU VÀ PHƯƠNG PHÁP")
h2("3.1. Nguồn dữ liệu")
para("Số liệu PM2.5 theo giờ của trạm Đại sứ quán Mỹ tại TP. Hồ Chí Minh trước đây được công bố trên trang AirNow, nhưng "
     "trang này đã gỡ dữ liệu từ tháng 3/2025. Đề tài dùng bản lưu nguyên định dạng AirNow trên GitHub "
     "(kho dolekhanhdang/Air-Quality-Data-from-U.S.-Embassies), gồm các file cả năm (YTD) từ 2017 đến 2022. File 2017 chỉ "
     "dùng để lấy giờ 00:00 ngày 01/01/2018, vì giờ này nằm ở dòng cuối của file năm trước.")
para("Một giá trị được coi là hợp lệ khi cột kiểm soát chất lượng ghi “Valid” và nồng độ lớn hơn 0. Giá trị 0 bị coi là "
     "thiếu, vì bài báo ghi nồng độ nhỏ nhất theo giờ là 1,00 µg/m³ ở mọi năm. Sau khi ghép và đưa về đủ mọi giờ, chuỗi có "
     "**43.824 giờ, trong đó 40.822 giờ hợp lệ, tức thiếu 6,85%**. Bài báo ghi tỷ lệ thiếu khoảng 3%.")
table(["Năm", "2018", "2019", "2020", "2021", "2022"],
      [["Tỷ lệ thiếu (%)", "3,29", "5,88", "1,49", "5,26", "18,34"],
       ["Số ngày xấu", "7", "20", "3", "18", "68"],
       ["Max sau lọc (µg/m³)", "168", "196", "132", "167", "147"],
       ["Max của bài (µg/m³)", "168", "196", "132", "167", "147"]],
      [4.6, 2.2, 2.2, 2.2, 2.2, 2.2], "Chất lượng dữ liệu theo năm",
      note="Nguồn: src/01_download.py, src/02_clean.py. Ngày xấu là ngày có trên 10 giờ thiếu sau khi lọc ngoại lai.")
para("Năm 2022 thiếu nặng nhất, đặc biệt tháng 10/2022 (thiếu 58,5%) và 11/2022 (71,4%). Cả năm có 10 tháng thiếu trên "
     "10%. Điều này ảnh hưởng trực tiếp đến TN2 vì 2022 là năm kiểm tra.")
h2("3.2. Tiền xử lý")
h3("3.2.1. Lọc ngoại lai")
para("Bài báo có loại ngoại lai nhưng không nói cách làm. Phương án ban đầu là bộ lọc Hampel (trung vị trượt 25 giờ, "
     "ngưỡng 5×MAD), nhưng bộ lọc này loại cả các đỉnh ô nhiễm thật, làm max theo năm lệch bài ở 4/5 năm. Đề tài vì vậy "
     "dùng ngưỡng tuyệt đối: **loại các giờ có nồng độ trên 200 µg/m³**. Ngưỡng này loại đúng 5 giờ (255; 346; 202; 437 "
     "và 377 µg/m³) và tái lập đúng max theo năm của bài ở cả 5 năm (Bảng 3.1). Hình 3.1 cho thấy hai đỉnh cô lập ngày "
     "08/11/2019 (437 và 377 µg/m³), cao gấp 3–4 lần các giờ liền kề.")
figure("fig_outliers_2019-11.png", "Chuỗi gốc và chuỗi đã lọc trong tuần có đỉnh bất thường, tháng 11/2019", 15.5)
h3("3.2.2. Ngày xấu và điền thiếu")
para("Ngày có trên 10 giờ thiếu (sau khi lọc ngoại lai) được đánh dấu là “ngày xấu”; cả giai đoạn có 116 ngày xấu. Bài "
     "báo nói “loại bỏ” các ngày này nhưng không nói cách. Đề tài giữ ngày xấu trong chuỗi để cửa sổ 24 giờ luôn liên tục, "
     "nhưng **không dùng giờ thuộc ngày xấu làm nhãn** khi huấn luyện và khi đánh giá. Các giờ thiếu được điền bằng nội "
     "suy tuyến tính theo thời gian, là cách hiểu gần nhất với câu “điền bằng hồi quy tuyến tính” trong bài.")
h3("3.2.3. Tạo mẫu học có giám sát và chuẩn hóa")
para("Mỗi mẫu gồm X là 24 giờ trước và y là giờ hiện tại. Mẫu thuộc tập kiểm tra khi giờ đích nằm trong năm kiểm tra; "
     "cửa sổ đầu năm được phép dùng các giờ cuối năm trước. Dữ liệu được chuẩn hóa về [0, 1] bằng MinMaxScaler. Khác với "
     "bài (chuẩn hóa trên toàn chuỗi), scaler chỉ được fit trên giai đoạn huấn luyện để tránh rò rỉ thông tin của tập kiểm "
     "tra. Tập kiểm định (validation) cho mô hình học sâu là 10% mẫu cuối của tập huấn luyện, giữ đúng thứ tự thời gian.")
table(["Thí nghiệm", "Huấn luyện", "Kiểm định", "Kiểm tra"],
      [["TN1 (kiểm tra 2021)", "23.004", "2.556", "8.328"],
       ["TN2 (kiểm tra 2022)", "30.499", "3.389", "7.128"]],
      [5.0, 3.6, 3.6, 3.6], "Số mẫu của từng tập", note="Nguồn: src/04_prepare.py.")
h2("3.3. Cấu hình mô hình")
para("Siêu tham số theo Bảng 1 của bài. Những điểm bài không nêu được chọn theo mặc định hợp lý và ghi lại (Bảng 3.4).")
table(["Mô hình", "Cấu hình"],
      [["ARIMA", "auto_arima: p, q ∈ [1, 5], d = 1, chọn theo AIC, MLE. Chọn được ARIMA(5,1,1) ở cả hai thí nghiệm. "
                 "Dự báo từng giờ với tham số cố định, cập nhật giá trị thực đo sau mỗi giờ."],
       ["LR", "LinearRegression(fit_intercept=True) trên 24 độ trễ."],
       ["RF", "100 cây, max_depth = 9, max_features = 1.0."],
       ["LSTM", "LSTM 64 đơn vị → Dropout 0,2 → Dense 1 (16.961 tham số)."],
       ["Bi-LSTM", "Bi-LSTM 128 → Dropout 0,2 → Bi-LSTM 64 → Dropout 0,2 → Dense 1 (297.601 tham số)."],
       ["CNN+Bi-LSTM", "Conv1D 256 bộ lọc, kernel 1, relu → Bi-LSTM 128 mỗi chiều → GlobalAveragePooling1D → "
                       "Dropout 0,2 → Dense 64 → Dense 32 → Dense 1 (413.313 tham số)."],
       ["Huấn luyện học sâu", "Adam, hàm mất mát MAE, batch 64, tối đa 30 epoch, dừng sớm sau 5 epoch không cải thiện "
                              "(khôi phục trọng số tốt nhất), seed 42."]],
      [3.6, 12.4], "Cấu hình 6 mô hình", font_size=11, left_cols=(1,))
para("Ngoài 6 mô hình, đề tài thêm **mốc so sánh “giờ sau = giờ trước”** (ŷₜ = yₜ₋₁). Mốc này không có trong bài; nó cho "
     "biết các mô hình thực sự học thêm được bao nhiêu so với việc chỉ lặp lại giá trị giờ trước.")
h2("3.4. Các điểm khác bài báo")
table(["#", "Vấn đề", "Bài báo", "Bản tái lập và lý do"],
      [["1", "Lọc ngoại lai", "Có loại, không nói cách", "Loại > 200 µg/m³; tái lập đúng 5 max của bài"],
       ["2", "Giá trị 0", "Không nêu", "Coi là thiếu; bài có min theo giờ = 1,00"],
       ["3", "Điền thiếu", "“Hồi quy tuyến tính”", "Nội suy tuyến tính theo thời gian"],
       ["4", "Ngày thiếu > 10 giờ", "“Loại bỏ”", "Giữ trong chuỗi, bỏ khỏi nhãn và đánh giá"],
       ["5", "Chuẩn hóa", "Fit trên toàn chuỗi", "Fit trên tập huấn luyện, tránh rò rỉ"],
       ["6", "ARIMA trên tập kiểm tra", "Không nêu", "Dự báo từng giờ, tham số cố định"],
       ["7", "Grid Search LR/RF", "Có nhắc, không nêu lưới", "Dùng đúng Bảng 1"],
       ["8", "Epoch, batch, validation", "Không nêu", "30 epoch, dừng sớm 5, batch 64, val 10% cuối"],
       ["9", "Mốc so sánh", "Không có", "Thêm “giờ sau = giờ trước”"],
       ["10", "Khung ngày của AQI ngày", "Không nêu", "01:00 → 00:00 hôm sau, theo QĐ 1459"],
       ["11", "AQI giờ từ dự báo", "Không nêu", "Nowcast trên chuỗi dự báo thuần"]],
      [0.8, 4.0, 4.4, 6.8], "Các lựa chọn khác bài báo", font_size=11, first_col_left=False, left_cols=(1, 2, 3),
      note="Nguồn: DECISIONS.md (33 quyết định, ghi ngày, giai đoạn và lý do).")
h2("3.5. Công cụ và tính tái lập")
para("Đề tài dùng Python 3.12 với numpy, pandas, scipy, scikit-learn, statsmodels, pmdarima và TensorFlow 2.22 (Keras 3), "
     "chạy trên CPU. Seed được cố định cho numpy, random, TensorFlow và PYTHONHASHSEED; phiên bản thư viện ghi trong "
     "requirements.txt. Mã nguồn gồm 11 script (src/00_check_env.py đến src/10_stability.py), module tính AQI có 8 test "
     "đơn vị, và một notebook chạy lại toàn bộ quy trình từ đầu.")

# =====================================================================
# CHƯƠNG 4
# =====================================================================
chapter("KẾT QUẢ")
h2("4.1. Thống kê mô tả")
para("Bảng 4.1 so sánh thống kê mô tả của bản tái lập với Bảng 2 của bài, tính trên chuỗi đã lọc ngoại lai, trước khi "
     "điền thiếu. Mean, median và max gần như khớp bài. Có 7 ô lệch trên 5%, chủ yếu ở cột min của trung bình 24 giờ, là "
     "những ngày có rất ít giờ hợp lệ nên rất nhạy với quy tắc chọn dữ liệu.")
table(["Năm", "Trung bình 24 giờ\nMean / SD / Median / Min / Max", "Theo giờ\nMean / SD / Median / Min / Max"],
      [["2018", "26,30 / 12,04 / 23,46 / 4,27 (3,40) / 68,08", "26,44 (26,31) / 17,55 / 22 / 1 / 168"],
       ["2019", "26,37 (25,79) / 13,67 (12,36) / 22,75 / 3,25 / 92,62 (98,32)", "25,75 / 16,90 / 21 / 1 / 196"],
       ["2020", "23,00 / 9,40 / 21,06 / 1,56 (7,46) / 63,58", "23,12 / 13,96 / 19 (20) / 1 / 132"],
       ["2021", "22,05 / 10,77 / 19,85 / 6,62 / 87,42", "22,11 / 14,75 / 19 / 1 / 167"],
       ["2022", "23,82 / 10,94 / 20,75 / 8,42 (7,29) / 125,00", "23,53 / 14,35 (13,44) / 20 / 1 / 147"],
       ["2018–2022", "24,32 / 11,59 / 21,67 / 1,56 (3,25) / 125,00", "24,21 / 15,68 / 20 / 1 / 196"]],
      [2.4, 7.6, 6.0], "Thống kê mô tả PM2.5 (µg/m³) so với Bảng 2 của bài", font_size=10.5,
      note="Trong ngoặc là số của bài khi khác bài. Nguồn: src/03_describe.py, results/tables/table2_descriptive.csv.")
para("Kiểm định Kruskal–Wallis trên trung bình 24 giờ giữa 5 năm cho H = 36,47 và **p = 2,3·10⁻⁷**, trong khi bài báo ghi "
     "p > 0,05. Kết luận “không khác biệt giữa các năm” của bài vì vậy không tái lập được: trung vị giảm dần từ 23,5 µg/m³ "
     "(2018) xuống 19,9 µg/m³ (2021).")
para("**Biến động theo mùa:** tháng 1 cao nhất (35,7 µg/m³) và tháng 8 thấp nhất (17,9 µg/m³), ứng với mùa khô và mùa mưa "
     "ở TP. Hồ Chí Minh (Hình 4.1). **Tháng 7–9/2021**, thời kỳ giãn cách xã hội do COVID-19, có trung bình chỉ "
     "**12,67 µg/m³**, trong khi cùng kỳ các năm khác là 18,5–22,0 µg/m³.")
figure("fig5_monthly_mean.png", "PM2.5 trung bình theo tháng, 2018–2022", 15.0)
para("**Biến động trong ngày:** nồng độ thấp nhất lúc 1h (20,5 µg/m³) và đạt đỉnh lúc 8h (31,1 µg/m³), gắn với giờ cao "
     "điểm giao thông buổi sáng (Hình 4.2). Bài báo ghi đỉnh lúc 9h; riêng tháng 1, đỉnh đúng lúc 9h (51,4 µg/m³).")
figure("fig6_month_hour.png", "PM2.5 theo tháng và giờ trong ngày (a) và trung bình theo giờ (b)", 15.5)

h2("4.2. Kết quả dự báo")
para("Bảng 4.2 trình bày 4 chỉ số của 6 mô hình và mốc so sánh, tính trên đơn vị µg/m³ và chỉ trên các giờ không thuộc "
     "ngày xấu (TN1: 8.328 giờ; TN2: 7.128 giờ).")
table(["Mô hình", "TN1: R² / MAE / RMSE / MAPE", "TN2: R² / MAE / RMSE / MAPE"],
      [["ARIMA(5,1,1)", "0,702 (0,64) / 5,56 (6,00) / 8,05 (8,82) / 34,7% (41%)",
        "0,610 (0,58) / 6,08 (5,55) / 8,94 (8,55) / 34,8% (30%)"],
       ["LR", "0,705 (0,70) / 5,56 (5,65) / 8,01 (8,15) / 35,8% (40%)",
        "0,618 (0,61) / 6,03 (5,47) / 8,86 (8,29) / 34,6% (30%)"],
       ["RF", "0,700 (0,69) / 5,56 (5,64) / 8,07 (8,17) / 36,2% (40%)",
        "0,615 (0,62) / 5,99 (5,44) / 8,89 (8,20) / 34,5% (30%)"],
       ["LSTM", "0,707 (0,70) / 5,45 (5,51) / 7,99 (8,11) / 33,4% (37%)",
        "0,612 (0,62) / 5,98 (5,36) / 8,92 (8,27) / 32,7% (29%)"],
       ["Bi-LSTM", "0,707 (0,70) / 5,52 (5,51) / 7,99 (8,09) / 35,9% (37%)",
        "0,615 (0,62) / 5,95 (5,38) / 8,89 (8,28) / 32,8% (29%)"],
       ["CNN+Bi-LSTM", "0,709 (0,70) / 5,49 (5,52) / **7,96** (8,08) / 35,8% (37%)",
        "0,615 (0,62) / 5,98 (5,37) / 8,89 (8,21) / 32,9% (29%)"],
       ["*Giờ trước (mốc)*", "*0,656 / 5,89 / 8,65 / 35,8%*", "*0,541 / 6,51 / 9,71 / 36,5%*"]],
      [3.2, 6.4, 6.4], "Kết quả dự báo trên tập kiểm tra so với Bảng 3 của bài", font_size=10.5,
      note="Trong ngoặc là số của bài. MAE, RMSE tính bằng µg/m³. Nguồn: src/08_evaluate.py, results/tables/metrics_table.csv.")
para("**TN1 khớp bài.** R² chênh với bài không quá 0,01, trừ ARIMA. ARIMA của bản tái lập tốt hơn bài rõ rệt (R² 0,702 so "
     "với 0,64), nhiều khả năng do cách dự báo từng giờ có cập nhật giá trị thực đo. Bốn hạng đầu theo RMSE giống bài: "
     "CNN+Bi-LSTM < Bi-LSTM < LSTM < LR.")
para("**TN2 lệch có hệ thống.** R² khớp bài, nhưng mọi mô hình có MAE cao hơn 10–12%, MSE cao hơn 14–18% và MAPE cao hơn "
     "13–16%. Vì cả 6 mô hình lệch theo cùng một kiểu, nguyên nhân nằm ở tập giờ đánh giá năm 2022 chứ không ở mô hình. "
     "Phân tích độ nhạy với LR cho thấy: khi tính trên cả 8.760 giờ (gồm giờ đã nội suy), MAE (5,16), MSE (66,8) và MAPE "
     "(29,0%) tiến sát bài, nhưng R² lại thành 0,687, cao hơn bài xa. Không có cách chọn tập giờ nào khớp đồng thời mọi "
     "chỉ số, nên cách bài chọn giờ đánh giá năm 2022 không tái lập được chính xác.")
para("Hình 4.3 cho thấy các điểm tập trung quanh đường 1:1 ở mức nồng độ thấp và trung bình, nhưng nằm dưới đường 1:1 ở "
     "nồng độ cao: mọi mô hình đều đoán thấp các đỉnh. Hình 4.4 cho thấy dự báo bám sát diễn biến trung bình ngày năm 2021.")
figure("fig8_scatter.png", "Thực đo và dự báo theo giờ của 6 mô hình ở hai thí nghiệm (đường 1:1)", 15.5)
figure("fig9_daily_2021.png", "Trung bình ngày của thực đo và dự báo năm 2021 (TN1)", 15.5)

h2("4.3. Quá trình huấn luyện mô hình học sâu")
table(["Mô hình", "TN", "Số epoch chạy", "Epoch tốt nhất", "Thời gian (phút)"],
      [["LSTM", "TN1", "19", "14", "0,49"], ["Bi-LSTM", "TN1", "9", "4", "1,20"], ["CNN+Bi-LSTM", "TN1", "20", "15", "3,08"],
       ["LSTM", "TN2", "9", "4", "1,39"], ["Bi-LSTM", "TN2", "10", "5", "6,09"], ["CNN+Bi-LSTM", "TN2", "12", "7", "4,35"]],
      [4.0, 1.8, 3.4, 3.4, 3.4], "Quá trình huấn luyện (seed 42, CPU)",
      note="Nguồn: results/tables/metrics_deep.csv. Để so sánh: LR huấn luyện trong 0,01 giây, RF trong 0,9–1,1 giây.")
para("Mọi mô hình đều dừng sớm trước 30 epoch, phần lớn sau 9–20 epoch, cho thấy mô hình hội tụ nhanh trên bài toán đơn "
     "biến này (Hình 4.5).")
figure("fig_loss_tn1.png", "Đường cong hàm mất mát trên tập huấn luyện và kiểm định, TN1", 15.0)

h2("4.4. Độ ổn định theo seed")
para("Mô hình học sâu phụ thuộc vào khởi tạo ngẫu nhiên. Để biết chênh lệch giữa các mô hình có ý nghĩa hay không, "
     "CNN+Bi-LSTM ở TN1 được huấn luyện lại với 2 seed khác (Bảng 4.4).")
table(["Seed", "Số epoch chạy", "R²", "MAE", "RMSE"],
      [["42", "20", "0,709", "5,49", "7,96"], ["7", "15", "0,702", "5,54", "8,06"], ["123", "13", "0,683", "5,65", "8,30"],
       ["**TB ± độ lệch chuẩn**", "", "**0,698 ± 0,013**", "**5,56 ± 0,08**", "**8,11 ± 0,18**"]],
      [4.4, 2.8, 2.9, 2.9, 2.9], "CNN+Bi-LSTM ở TN1 với 3 seed",
      note="Nguồn: src/10_stability.py, results/tables/seed_stability.csv.")
bullets(["RMSE dao động **0,34** chỉ vì đổi seed, gấp 3 lần khoảng chênh RMSE giữa 5 mô hình LR, RF, LSTM, Bi-LSTM và "
         "CNN+Bi-LSTM ở TN1 (**0,11**).",
         "R² dao động 0,026 theo seed, trong khi 6 mô hình chỉ chênh nhau 0,008.",
         "Chỉ 1/3 seed cho CNN+Bi-LSTM tốt hơn LR (RMSE 8,01), mà LR là mô hình tất định."])

h2("4.5. Sai số ở giờ ô nhiễm cao và sai số theo tháng")
para("Với các giờ có thực đo trên 50 µg/m³ (TN1: 400 giờ; TN2: 367 giờ), **mọi mô hình đều đoán thấp**: sai số trung bình "
     "có dấu từ −11,9 đến −15,1 µg/m³, và 75–89% số giờ bị đoán thấp hơn thực tế. MAE ở các giờ này là 15,3–17,6 µg/m³. "
     "Mốc “giờ trước” lại có MAE thấp hơn mọi mô hình (14,0 ở TN1 và 15,9 ở TN2), với sai số có dấu chỉ khoảng −7,5 đến "
     "−7,9 µg/m³. Các mô hình kéo dự báo về gần mức trung bình, nên sai nhiều nhất ở chính những giờ cần cảnh báo.")
para("Theo tháng năm 2021, MAPE của CNN+Bi-LSTM ở tháng 7–9 là 50,7%, các tháng khác là 30,4%. Ba tháng này chiếm 26,5% "
     "số giờ nhưng 37,6% tổng sai số tương đối. Tuy vậy MAE của tháng 7–9 lại thấp nhất năm (3,9–4,6 µg/m³): MAPE cao chỉ "
     "vì nồng độ thấp (trung bình 11,5–13,6 µg/m³) trong thời kỳ giãn cách.")

h2("4.6. VN_AQI")
para("Hàm Nowcast và VN_AQI được viết theo QĐ 1459/QĐ-TCMT; bảng ngưỡng đã được đối chiếu với văn bản gốc. Module có 8 "
     "test đơn vị, gồm cả ví dụ mẫu trong Quyết định (Nowcast = 20,3); cả 8 test đều qua. Kết quả dưới đây là của "
     "CNN+Bi-LSTM, chuẩn hóa theo mức thực đo.")
table(["Mức AQI", "TN1: khớp (số giờ)", "TN2: khớp (số giờ)", "Bài báo"],
      [["Tốt", "95,8% (5.847)", "94,8% (4.826)", "~96%"],
       ["Trung bình", "80,3% (2.106)", "71,7% (1.951)", "~80%"],
       ["Kém", "57,6% (302)", "61,7% (277)", "~55%"],
       ["Xấu", "50,0% (42)*", "40,0% (30)*", "63% / 28%"],
       ["**Khớp tổng thể**", "**90,2%**", "**86,9%**", ""]],
      [3.6, 4.2, 4.2, 4.0], "Tỷ lệ khớp mức VN_AQI theo giờ",
      note="* Dưới 50 giờ, tỷ lệ không ổn định. Không có giờ Rất xấu hay Nguy hại. Nguồn: src/09_aqi.py.")
bullets(["**Lệch về mức thấp hơn.** Tỷ lệ giờ bị dự báo thấp hơn mức thật (6,6% ở TN1, 8,8% ở TN2) gấp đôi tỷ lệ bị dự "
         "báo cao hơn (3,2% và 4,3%). Có 37–42% giờ Kém và 50–60% giờ Xấu bị dự báo tụt xuống một mức.",
         "**Nhận định của bài “TN2 đánh giá quá cao mức Kém vào tháng 1 và 12/2022” không được xác nhận.** Tỷ lệ giờ Kém "
         "thực đo so với dự báo là 13,1% / 12,0% ở tháng 1 và 13,1% / 11,3% ở tháng 12, tức dự báo thấp hơn thực đo.",
         "**AQI ngày** (khung 01:00–00:00, đủ 24 giờ): TN1 có 343 ngày, khớp 97,4% (Tốt 232/234; Trung bình 101/105; Kém "
         "1/3; Xấu 0/1). TN2 có 289 ngày, khớp 93,4% (Tốt 188/189; Trung bình 81/95; Kém 1/5)."])
figure("fig10_aqi_confusion_tn1.png", "Ma trận khớp mức VN_AQI giờ giữa thực đo và dự báo, TN1", 12.0)
figure("fig10_aqi_confusion_tn2.png", "Ma trận khớp mức VN_AQI giờ giữa thực đo và dự báo, TN2", 12.0)
para("**Đối chiếu Hình 7 của bài.** Trong dữ liệu, AQI tháng 1 cao nhất lúc 10h (91,9); trung bình khung 7–11h là 87,2, "
     "còn khung 16–23h là 62,0 (Hình 4.8). Hình 7 của bài lại đặt đỉnh tháng 1 vào 16–23h, mâu thuẫn với chính Hình 6a "
     "của bài. Hình của bài nhiều khả năng bị lệch trục giờ khoảng 7 giờ, khớp với múi giờ UTC+7; đây là giả thuyết, "
     "chưa kiểm chứng được.")
figure("fig7_aqi_month_hour.png", "VN_AQI giờ trung bình theo tháng và giờ trong ngày, 2018–2022", 14.0)
figure("fig11_aqi_monthly_tn2.png", "Tỷ lệ các mức VN_AQI theo tháng năm 2022, thực đo và dự báo (TN2)", 15.5)

# =====================================================================
# CHƯƠNG 5
# =====================================================================
chapter("THẢO LUẬN")
h2("5.1. Mục tiêu 1: mô hình nào dự báo tốt nhất?")
para("**Không có mô hình nào tốt hơn rõ rệt.** Với seed 42, CNN+Bi-LSTM có RMSE thấp nhất ở TN1 (7,96 µg/m³), còn LR thấp "
     "nhất ở TN2 (8,86 µg/m³). Tuy vậy, 5 mô hình (trừ ARIMA) chỉ chênh nhau 0,11 RMSE ở TN1 và 0,07 ở TN2, nhỏ hơn nhiều "
     "so với mức dao động 0,34 khi chỉ đổi seed của CNN+Bi-LSTM. Kết luận của bài rằng mô hình học sâu tốt hơn vì vậy "
     "không được dữ liệu ủng hộ. Hồi quy tuyến tính trên 24 độ trễ, vốn tất định và huấn luyện dưới 1 giây, cho kết quả "
     "tương đương các mạng có hàng trăm nghìn tham số.")
para("So với mốc “giờ sau = giờ trước”, các mô hình chỉ giảm RMSE 6,7–8,7%, tăng R² 0,045–0,077 và giảm MAE 5,6–8,6%. "
     "Phần lớn khả năng dự báo đến từ tính liên tục của chuỗi: hệ số lớn nhất của LR nằm ở độ trễ t−1 (0,66). Với chuỗi "
     "đơn biến, 24 giờ quá khứ chứa ít thông tin hơn mức mà các mô hình phức tạp cần để thể hiện ưu thế.")
h2("5.2. Mục tiêu 2: nồng độ dự báo có đủ để xác định mức VN_AQI?")
bullets(["**Đủ tốt ở các mức thường gặp.** Mức Tốt khớp khoảng 95% và mức Trung bình 72–80% theo giờ. Theo ngày, mức khớp "
         "tổng thể là 93–97%.",
         "**Chưa đủ ở các mức cần cảnh báo.** Mức Kém chỉ khớp 58–62% theo giờ, mức Xấu 40–50% (và chỉ có 30–42 giờ để "
         "đánh giá). Lỗi nghiêng về phía báo thấp hơn mức thật, tức là bỏ sót giờ ô nhiễm.",
         "Ở các giờ trên 50 µg/m³, mô hình đoán thấp trung bình 12–15 µg/m³, còn kém hơn cả mốc “giờ trước”.",
         "Số ngày Kém và Xấu quá ít (1–5 ngày) nên chưa đánh giá được AQI ngày ở các mức này."])
para("Với mục đích cảnh báo sức khỏe, báo thấp nguy hiểm hơn báo cao. Vì vậy, nếu dùng các mô hình này trong thực tế, cần "
     "bổ sung biến khí tượng hoặc hiệu chỉnh riêng cho vùng nồng độ cao.")
h2("5.3. Hạn chế")
bullets(["**Giãn cách COVID-19 năm 2021.** Tháng 7–9/2021 có nồng độ thấp bất thường (12,7 µg/m³), nên năm kiểm tra của TN1 "
         "không đại diện cho năm bình thường. MAPE của TN1 bị đẩy lên, và tập kiểm định của TN2 (25/07–31/12/2021) chứa "
         "trọn giai đoạn này, có thể làm việc dừng sớm bị lệch.",
         "**Dữ liệu 2022 thiếu nặng** (18,3%, 68 ngày xấu). Kết quả TN2 phụ thuộc vào cách chọn giờ đánh giá, và tập giờ bài "
         "đã dùng không tái lập được.",
         "**Ngưỡng ngoại lai 200 µg/m³ được chọn ngược từ max của bài.** Bộ lọc Hampel đã được chạy lại để so sánh, nhưng "
         "chưa huấn luyện lại mô hình trên dữ liệu đó.",
         "**Bài không mô tả đủ** cách điền thiếu, cách chọn giờ đánh giá, cách chạy ARIMA trên tập kiểm tra và siêu tham số "
         "huấn luyện; các lựa chọn của đề tài có thể khác bài.",
         "**Chỉ 3 seed cho một mô hình** (CNN+Bi-LSTM ở TN1); chưa đo độ dao động theo seed của LSTM và Bi-LSTM.",
         "**TensorFlow chạy trên CPU**; huấn luyện lại cùng seed có thể cho số hơi khác do sai số dấu phẩy động.",
         "**Chuỗi đơn biến**, không dùng số liệu khí tượng, nên khó bắt các đợt tăng đột ngột."])

# =====================================================================
# CHƯƠNG 6
# =====================================================================
chapter("KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN")
h2("6.1. Kết luận")
para("Đề tài đã tái lập đầy đủ quy trình của Nguyen và cộng sự (2024), từ tải dữ liệu thô đến đánh giá mô hình và tính "
     "VN_AQI, với mã nguồn chạy lại được từ đầu. Các kết quả chính:")
bullets(["Phần dữ liệu tái lập sát bài: max theo năm khớp cả 5 năm, mean và median gần như trùng. Tỷ lệ thiếu thực tế "
         "(6,85%) cao hơn mức khoảng 3% bài ghi, và kiểm định Kruskal–Wallis cho kết luận ngược với bài.",
         "Kết quả dự báo TN1 khớp bài (R² 0,700–0,709). TN2 lệch có hệ thống ở MAE, MSE và MAPE do tập giờ đánh giá năm 2022.",
         "Chênh lệch giữa các mô hình nhỏ hơn dao động theo seed; LR cho kết quả tương đương mô hình học sâu. Các mô hình "
         "chỉ hơn mốc “giờ sau = giờ trước” khoảng 7–9% RMSE.",
         "Nồng độ dự báo xác định tốt mức VN_AQI Tốt và Trung bình, nhưng bỏ sót nhiều giờ Kém và Xấu."])
para("Nhìn chung, bài báo đúng ở chỗ các mô hình đều dự báo được PM2.5 giờ kế tiếp với R² khoảng 0,6–0,7, nhưng kết luận "
     "về ưu thế của mô hình học sâu không đứng vững khi xét độ dao động theo seed và mốc so sánh đơn giản.")
h2("6.2. Hướng phát triển")
bullets(["Bổ sung biến khí tượng (gió, mưa, độ ẩm, nhiệt độ) và biến lịch (giờ, thứ, mùa) để mô hình bắt được các đợt "
         "tăng đột ngột.",
         "Lặp lại huấn luyện với nhiều seed cho mọi mô hình học sâu và kiểm định thống kê (ví dụ Diebold–Mariano) khi so "
         "sánh mô hình.",
         "Dùng hàm mất mát hoặc trọng số nhấn mạnh vùng nồng độ cao, đánh giá theo bài toán phân lớp mức AQI.",
         "Mở rộng sang dự báo nhiều bước (6–24 giờ) và các trạm quan trắc khác ở TP. Hồ Chí Minh.",
         "Huấn luyện lại trên dữ liệu lọc bằng Hampel để đo độ nhạy của kết quả với cách lọc ngoại lai."])

# =====================================================================
# TÀI LIỆU THAM KHẢO
# =====================================================================
h1("TÀI LIỆU THAM KHẢO", new_page=True)
refs = [
    "Nguyen, T. N. T., Trinh, T. D., Vu, P. C. L. T., & Bao, P. T. (2024). Statistical and machine learning approaches "
    "for estimating pollution of fine particulate matter (PM2.5) in Vietnam. *Journal of Environmental Engineering and "
    "Landscape Management, 32*(4), 292–304. https://doi.org/10.3846/jeelm.2024.22361",
    "Tổng cục Môi trường (2019). *Quyết định số 1459/QĐ-TCMT ngày 12/11/2019 về việc ban hành Hướng dẫn kỹ thuật tính toán "
    "và công bố chỉ số chất lượng không khí Việt Nam (VN_AQI)*.",
    "Box, G. E. P., Jenkins, G. M., Reinsel, G. C., & Ljung, G. M. (2015). *Time Series Analysis: Forecasting and Control* "
    "(5th ed.). Wiley.",
    "Breiman, L. (2001). Random forests. *Machine Learning, 45*(1), 5–32.",
    "Hochreiter, S., & Schmidhuber, J. (1997). Long short-term memory. *Neural Computation, 9*(8), 1735–1780.",
    "Schuster, M., & Paliwal, K. K. (1997). Bidirectional recurrent neural networks. *IEEE Transactions on Signal "
    "Processing, 45*(11), 2673–2681.",
    "Hyndman, R. J., & Athanasopoulos, G. (2021). *Forecasting: Principles and Practice* (3rd ed.). OTexts.",
    "Kho dữ liệu Air Quality Data from U.S. Embassies (bản lưu định dạng AirNow). "
    "https://github.com/dolekhanhdang/Air-Quality-Data-from-U.S.-Embassies",
]
for i, r in enumerate(refs, 1):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(1.0)
    p.paragraph_format.first_line_indent = Cm(-1.0)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(f"[{i}] ")
    add_runs(p, r)

# =====================================================================
# PHỤ LỤC
# =====================================================================
h1("PHỤ LỤC. MÃ NGUỒN VÀ CÁCH CHẠY LẠI", new_page=True)
CHAPTER[0] = "PL"
TABLE_NO[0] = 0
table(["Script", "Nội dung"],
      [["src/00_check_env.py", "Kiểm tra môi trường, phiên bản thư viện, CPU/GPU"],
       ["src/01_download.py", "Tải, ghép file YTD 2017–2022, đánh dấu giá trị hợp lệ"],
       ["src/02_clean.py", "Lọc ngoại lai (> 200 hoặc Hampel), ngày xấu, nội suy"],
       ["src/03_describe.py", "Bảng 2, Kruskal–Wallis, Hình 5–6"],
       ["src/04_prepare.py", "Cửa sổ 24 giờ, chuẩn hóa, chia tập"],
       ["src/05_arima.py", "ARIMA: auto_arima và dự báo từng giờ"],
       ["src/06_lr_rf.py", "Hồi quy tuyến tính và rừng ngẫu nhiên"],
       ["src/07_deep.py", "LSTM, Bi-LSTM, CNN+Bi-LSTM (Keras)"],
       ["src/08_evaluate.py", "Bảng 3, mốc so sánh, giờ ô nhiễm cao, Hình 8–9"],
       ["src/aqi.py, src/09_aqi.py", "Nowcast, VN_AQI giờ và ngày, Hình 7, 10, 11"],
       ["src/10_stability.py", "Độ ổn định theo seed"],
       ["tests/test_aqi.py", "8 test đơn vị cho hàm AQI"]],
      [5.6, 10.4], "Các script của dự án", font_size=11, left_cols=(1,))
para("Cách chạy lại toàn bộ (Windows, Python 3.12):", indent=False)
for line in ["py -3.12 -m venv .venv",
             ".venv\\Scripts\\pip install -r requirements.txt",
             ".venv\\Scripts\\python src\\make_notebook.py --execute"]:
    p = doc.add_paragraph()
    r = p.add_run(line)
    r.font.name = "Consolas"
    r.font.size = Pt(11)
    p.paragraph_format.left_indent = Cm(1.0)
    p.paragraph_format.space_after = Pt(0)
para("Lệnh cuối chạy notebook pm25_hcmc_reproduction.ipynb từ đầu, nạp các mô hình học sâu đã lưu. Đặt SKIP_TRAIN = False "
     "trong notebook để huấn luyện lại (khoảng 25 phút trên CPU). Nhật ký từng giai đoạn ở PROGRESS.md, các quyết định ở "
     "DECISIONS.md.", indent=False)

doc.save(OUT)
print("Đã lưu", OUT)
