import cv2
import numpy as np
from ultralytics import YOLO
import os
import easyocr


class DSPProcessor:
    def __init__(self, model_path):
        """Khởi tạo model YOLO và OCR reader."""
        self.model = YOLO(model_path)
        # Tự động lấy class names từ model (không hardcode)
        self.classes = list(self.model.names.values())
        print(f"[DSPProcessor] Model classes: {self.classes}")
        # Khởi tạo EasyOCR (giữ cho các tính năng tương lai)
        self.reader = easyocr.Reader(['en'], gpu=False)

    # ─────────────────────────────────────────────────────────────────────────
    # CORE: Phân tích và Chấm điểm chính
    # ─────────────────────────────────────────────────────────────────────────

    def run_yolo(self, img):
        """
        Chạy YOLO Classification trên ảnh.
        Model trả về xác suất từng class (probs), không phải bounding boxes.
        Trả về dict {class_name: confidence} cho các class có conf > 5%.
        """
        results = self.model(img)[0]
        detections = {}

        # YOLO Classification: dùng results.probs
        if results.probs is not None:
            probs = results.probs.data.cpu().numpy()
            for cls_idx, conf in enumerate(probs):
                if cls_idx < len(self.classes) and float(conf) > 0.05:
                    detections[self.classes[cls_idx]] = float(conf)
        # Fallback cho detection model (nếu sau này đổi model)
        elif results.boxes is not None and results.boxes.data is not None:
            boxes = results.boxes.data.cpu().numpy()
            for box in boxes:
                x1, y1, x2, y2, conf, cls_id = box
                cls_idx = int(cls_id)
                if cls_idx < len(self.classes):
                    cls_name = self.classes[cls_idx]
                    if cls_name not in detections or conf > detections[cls_name]:
                        detections[cls_name] = float(conf)

        return detections

    def compare_and_grade(self, student_path, reference_path):
        """
        Nhận 2 đường dẫn ảnh, YOLO phân tích cả 2,
        so sánh tương đồng và trả về kết quả chấm điểm.
        """
        student_img_raw = cv2.imread(student_path)
        ref_img_raw = cv2.imread(reference_path)

        if student_img_raw is None:
            raise ValueError("Không thể đọc ảnh bài thi của sinh viên")
        if ref_img_raw is None:
            raise ValueError("Không thể đọc ảnh chuẩn của giáo viên")

        # Resize về 224x224 (chuẩn YOLO classification)
        student_img = cv2.resize(student_img_raw, (224, 224))
        ref_img = cv2.resize(ref_img_raw, (224, 224))

        # YOLO nhận diện loại biểu đồ
        student_dets = self.run_yolo(student_img)
        ref_dets = self.run_yolo(ref_img)

        print(f"[Grade] Student detections: {student_dets}")
        print(f"[Grade] Reference detections: {ref_dets}")

        # Chấm điểm tương đồng
        grading_result = self.calculate_similarity_score(
            student_dets, ref_dets,
            student_img_raw, ref_img_raw
        )

        return {
            'student_detections': student_dets,
            'reference_detections': ref_dets,
            'grading': grading_result
        }

    def calculate_similarity_score(self, student_dets, ref_dets, student_img, ref_img):
        """
        Chấm điểm dựa trên 2 tiêu chí:
          1. Loại biểu đồ (50đ): Top-1 class của 2 ảnh có khớp không
          2. Nội dung ảnh  (50đ): So sánh histogram toàn ảnh
        """
        scores = {'chart_type': 0, 'content': 0}
        feedback = []
        breakdown_detail = {}

        # ── Tiêu chí 1: Loại biểu đồ (50đ) ─────────────────────────────────
        W_TYPE = 50

        student_top = max(student_dets, key=student_dets.get) if student_dets else None
        ref_top = max(ref_dets, key=ref_dets.get) if ref_dets else None
        student_top3 = sorted(student_dets, key=student_dets.get, reverse=True)[:3] if student_dets else []
        ref_top3 = sorted(ref_dets, key=ref_dets.get, reverse=True)[:3] if ref_dets else []

        breakdown_detail['components'] = {
            'student_top': student_top,
            'reference_top': ref_top,
            'student_top3': {k: round(student_dets[k] * 100, 1) for k in student_top3},
            'ref_top3': {k: round(ref_dets[k] * 100, 1) for k in ref_top3},
            'matched': 0,
            'ref_count': 1,
            'ratio': 0.0
        }

        if student_top and ref_top:
            if student_top == ref_top:
                scores['chart_type'] = W_TYPE
                breakdown_detail['components']['matched'] = 1
                breakdown_detail['components']['ratio'] = 100.0
                feedback.append(
                    f"✅ Loại biểu đồ: Khớp hoàn toàn — '{student_top}' ({student_dets[student_top] * 100:.1f}%)."
                )
            elif student_top in ref_top3 or ref_top in student_top3:
                scores['chart_type'] = round(W_TYPE * 0.6)
                breakdown_detail['components']['ratio'] = 60.0
                feedback.append(
                    f"⚠️ Loại biểu đồ: Gần khớp — sinh viên '{student_top}', chuẩn '{ref_top}'."
                )
            else:
                scores['chart_type'] = 0
                breakdown_detail['components']['ratio'] = 0.0
                feedback.append(
                    f"❌ Loại biểu đồ: Không khớp — sinh viên '{student_top}', chuẩn '{ref_top}'."
                )
        else:
            scores['chart_type'] = W_TYPE
            feedback.append("ℹ️ Loại biểu đồ: Không nhận diện được, bỏ qua tiêu chí này.")

        # ── Tiêu chí 2: Nội dung ảnh – so sánh histogram (50đ) ──────────────
        W_CONTENT = 50
        try:
            size = (224, 224)
            s_img_r = cv2.resize(student_img, size)
            r_img_r = cv2.resize(ref_img, size)

            sim_vals = []
            for ch in range(3):
                s_h = cv2.calcHist([s_img_r], [ch], None, [64], [0, 256])
                r_h = cv2.calcHist([r_img_r], [ch], None, [64], [0, 256])
                cv2.normalize(s_h, s_h)
                cv2.normalize(r_h, r_h)
                sim_vals.append(max(0.0, float(cv2.compareHist(s_h, r_h, cv2.HISTCMP_CORREL))))

            avg_sim = float(np.mean(sim_vals))
            scores['content'] = round(W_CONTENT * avg_sim)
            breakdown_detail['avg_similarity'] = round(avg_sim * 100, 1)

            if avg_sim >= 0.75:
                feedback.append(f"✅ Nội dung ảnh: Tương đồng {avg_sim * 100:.1f}%.")
            elif avg_sim >= 0.5:
                feedback.append(f"⚠️ Nội dung ảnh: Tương đồng {avg_sim * 100:.1f}% — có sai lệch.")
            else:
                feedback.append(f"❌ Nội dung ảnh: Chỉ tương đồng {avg_sim * 100:.1f}% — khác biệt nhiều.")
        except Exception as ex:
            print(f"[Grade] Lỗi so sánh histogram: {ex}")
            feedback.append("⚠️ Không thể so sánh nội dung ảnh.")

        total_score = sum(scores.values())
        return {
            'score': total_score,
            'similarity': total_score,
            'breakdown': scores,
            'breakdown_detail': breakdown_detail,
            'feedback': " | ".join(feedback),
            'max_score': 100
        }

    # ─────────────────────────────────────────────────────────────────────────
    # HELPER METHODS
    # ─────────────────────────────────────────────────────────────────────────

    def preprocess_image(self, image_path):
        """Đọc và tiền xử lý ảnh từ đường dẫn."""
        if isinstance(image_path, str):
            img = cv2.imread(image_path)
        else:
            img = image_path
        if img is None:
            return None
        return cv2.resize(img, (224, 224))

    def map_linear(self, val, in_min, in_max, out_min, out_max):
        """Ánh xạ tuyến tính một giá trị từ khoảng này sang khoảng khác."""
        if in_max == in_min:
            return out_min
        return (val - in_min) * (out_max - out_min) / (in_max - in_min) + out_min

    def calculate_thd(self, peaks):
        """Tính toán độ méo hài tổng (THD)."""
        if len(peaks) < 2:
            return 0.0
        fundamental_amp = 10 ** (peaks[0]['amplitude'] / 20)
        harmonics_sq = sum([(10 ** (p['amplitude'] / 20)) ** 2 for p in peaks[1:]])
        thd = (np.sqrt(harmonics_sq) / fundamental_amp) * 100
        return round(float(thd), 2)

    def calculate_snr(self, img_crop):
        """Ước lượng tỉ lệ tín hiệu trên nhiễu (SNR)."""
        gray = cv2.cvtColor(img_crop, cv2.COLOR_BGR2GRAY)
        mean_signal = np.mean(gray)
        std_noise = np.std(gray)
        if std_noise == 0:
            return 100.0
        return round(float(20 * np.log10(mean_signal / std_noise)), 2)
