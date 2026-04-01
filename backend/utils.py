from fpdf import FPDF
import os

class DSPReport(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, 'DSP AutoGrader - Bao cao Cham diem', 0, 1, 'C')
        self.ln(10)

    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Trang {self.page_no()}', 0, 0, 'C')

def generate_pdf_report(data, output_path):
    """
    Tạo báo cáo PDF từ kết quả /grade.
    data chứa: student_detections, reference_detections, grading, student_image_url, reference_image_url
    """
    pdf = DSPReport()
    pdf.add_page()

    grading = data.get('grading', {})
    breakdown = grading.get('breakdown', {})
    bd_detail = grading.get('breakdown_detail', {})
    student_dets = data.get('student_detections', {})
    ref_dets = data.get('reference_detections', {})

    # ── Thông tin chung ──────────────────────────────────────────────────────
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 10, 'Thong tin bai cham:', 0, 1)
    pdf.set_font('Arial', '', 11)
    pdf.cell(0, 8, f"Diem tong: {grading.get('score', 0)} / {grading.get('max_score', 100)}", 0, 1)
    pdf.cell(0, 8, f"Nhan xet: {grading.get('feedback', 'N/A')}", 0, 1)
    pdf.ln(4)

    # ── Breakdown điểm ───────────────────────────────────────────────────────
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 10, 'Chi tiet tieu chi cham diem:', 0, 1)
    pdf.set_font('Arial', '', 11)

    # Loại biểu đồ
    comp = bd_detail.get('components', {})
    if comp:
        pdf.cell(0, 8, f"  - SV nhan dien: {comp.get('student_top', 'N/A')}", 0, 1)
        pdf.cell(0, 8, f"  - Chuan nhan dien: {comp.get('reference_top', 'N/A')}", 0, 1)
        type_matched = bd_detail.get('type_matched', False)
        pdf.cell(0, 8, f"  - Loai bieu do: {'KHOP' if type_matched else 'KHONG KHOP -> 0 diem'}", 0, 1)

    # Chi tiết điểm (chỉ hiển thị khi loại biểu đồ khớp)
    if bd_detail.get('type_matched', False):
        pdf.cell(0, 8, f"  - Cau truc / Chu ky (SSIM): {breakdown.get('structure', 0)} / 40", 0, 1)
        pdf.cell(0, 8, f"  - So lieu (Pixel Match): {breakdown.get('pixel_match', 0)} / 30", 0, 1)
        pdf.cell(0, 8, f"  - Phan bo mau (Histogram): {breakdown.get('color_distribution', 0)} / 30", 0, 1)

        ssim_val = bd_detail.get('ssim')
        if ssim_val is not None:
            pdf.cell(0, 8, f"  - SSIM: {ssim_val}%", 0, 1)
        pixel_val = bd_detail.get('pixel_match_pct')
        if pixel_val is not None:
            pdf.cell(0, 8, f"  - Pixel match: {pixel_val}%", 0, 1)
        hist_val = bd_detail.get('histogram_similarity')
        if hist_val is not None:
            pdf.cell(0, 8, f"  - Histogram: {hist_val}%", 0, 1)
    pdf.ln(4)

    # ── YOLO detections ───────────────────────────────────────────────────────
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 10, 'Ket qua phan loai YOLO:', 0, 1)
    pdf.set_font('Arial', '', 11)

    pdf.cell(0, 8, 'Bai thi sinh vien:', 0, 1)
    for cls, conf in sorted(student_dets.items(), key=lambda x: x[1], reverse=True):
        pdf.cell(0, 7, f"  {cls}: {conf*100:.1f}%", 0, 1)

    pdf.ln(2)
    pdf.cell(0, 8, 'Anh chuan giao vien:', 0, 1)
    for cls, conf in sorted(ref_dets.items(), key=lambda x: x[1], reverse=True):
        pdf.cell(0, 7, f"  {cls}: {conf*100:.1f}%", 0, 1)

    # ── Anti-cheating info ────────────────────────────────────────────────────
    anti_cheat = data.get('anti_cheating', {})
    if anti_cheat.get('is_duplicate'):
        pdf.ln(4)
        pdf.set_font('Arial', 'B', 12)
        pdf.cell(0, 10, 'CANH BAO GIAN LAN:', 0, 1)
        pdf.set_font('Arial', '', 11)
        dup_type = 'COPY CHINH XAC' if anti_cheat.get('duplicate_type') == 'exact' else 'ANH TUONG TU'
        pdf.cell(0, 8, f"  Loai: {dup_type}", 0, 1)
        for match in anti_cheat.get('matched_submissions', []):
            pdf.cell(0, 7, f"  - Trung voi SV: {match.get('student_id', 'N/A')} (Do giong: {match.get('similarity', 0)}%)", 0, 1)

    pdf.output(output_path)
    return output_path
