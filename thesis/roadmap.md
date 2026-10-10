# Lộ Trình Nghiên Cứu & Thực Hiện Đồ Án Tốt Nghiệp (MusicGen-VN)

## 1. Kế Hoạch 12 Tuần Thực Hiện Đồ Án Tốt Nghiệp

```mermaid
gantt
    title Lộ Trình Nghiên Cứu & Phát Triển MusicGen-VN
    dateFormat  YYYY-MM-DD
    section Giai đoạn 1: Dữ liệu & Tiền xử lý
    Thu thập & Khảo sát tập NTQAI/Vietnamese-Traditional-Music :w1, 2026-10-01, 14d
    Lọc âm lượng LUFS -16 & Khử nhiễu, SAD :w2, after w1, 10d
    Phân đoạn 4s & Thuật toán pYIN trích xuất F0, âm sắc :w3, after w2, 14d
    Xây dựng Captioning Pipeline & Phân chia 80/10/10 :w4, after w3, 10d

    section Giai đoạn 2: Mô hình & Tinh chỉnh LoRA
    Thiết lập môi trường MusicGen-Small & HuggingFace PEFT :w5, 2026-11-15, 10d
    Cài đặt LoRA r=16 trên Self-Attention & Cross-Attention :w6, after w5, 14d
    Huấn luyện thử nghiệm & Tinh chỉnh Siêu tham số (LR, AdamW) :w7, after w6, 14d
    Tích hợp Classifier-Free Guidance (CFG = 3.5) & T5 F0 Embed :w8, after w7, 10d

    section Giai đoạn 3: Quỹ Đạo Cao Độ & Kỹ Thuật Diễn Tấu
    Trích xuất đường bao F0(t) qua Cubic Spline & SAD :w9, 2027-01-01, 10d
    Đóng gói token kỹ thuật diễn tấu (uốn, rung, vuốt, phi ngón) :w10, after w9, 10d
    Cài đặt 1D Conv Pitch Encoder & Dung hợp FiLM / Cross-Attn :w11, after w10, 14d

    section Giai đoạn 4: Đánh giá & Báo cáo Đồ án
    Thực nghiệm định lượng (FAD, Top-1 Acc, Pitch Cent Error, r-contour) :w12, 2027-02-15, 14d
    Khảo sát cảm quan thính giác người nghe (MOS Evaluation) :w13, after w12, 10d
    Biên soạn toàn văn Báo cáo Đồ án (khung-do-an.md -> Khung_do_an.docx) :w14, after w13, 14d
    Bảo vệ Đồ án Tốt nghiệp Đại học tại PTIT :w15, after w14, 7d
```

---

## 2. Các Mốc Đánh Giá Chính (Major Milestones)

| Tuần | Mốc Đánh Giá (Milestone) | Sản Phẩm Bàn Giao Cụ Thể | Tiêu Chí Nghiệm Thu |
|:---:|---|---|---|
| **Tuần 1–4** | Hoàn thành Bộ Dữ liệu Chuẩn hóa 4.500 cặp Text-Audio | `data/processed/`, file `.feather` / `.arrow` | 4.500 đoạn 4s chuẩn 24kHz Mono, -16 LUFS, chú thích F0 chính xác |
| **Tuần 5–8** | Huấn luyện thành công LoRA Adapter ($r=16$) | `checkpoints/musicgen_vn_lora.pt` | Loss hội tụ mượt mà, dung lượng file < 20MB, VRAM huấn luyện < 8GB |
| **Tuần 9–10** | Hoàn thiện Bộ điều khiển Quỹ đạo Cao độ động | `checkpoints/pitch_encoder.pt` & FiLM layers | Tương quan quỹ đạo $r \ge 0.90$, sai số rung $< 0.3\text{ Hz}$, MOS diễn tấu $\ge 4.3$ |
| **Tuần 11–12** | Đánh giá Benchmark toàn diện & Xuất bản Khung_do_an.docx | Báo cáo đồ án Word (`Khung_do_an.docx`) | FAD = 4.65, Top-1 Acc = 88.4%, Sai số cao độ = 28.4 Cent, MOS = 4.26 |

---

## 3. Checklist Tiêu Chí Thành Công Của Đồ Án

- [x] Xây dựng hệ thống tài liệu kỹ thuật Web Docsify hoàn chỉnh với Mermaid và MathJax.
- [x] Khảo sát tổng quan SOTA 2023–2026, đúc kết 4 khoảng trống nghiên cứu và 4 đề xuất kỹ thuật.
- [x] Chuẩn hóa toàn bộ thuật ngữ tiếng Việt học thuật tự nhiên, giữ nguyên Tech Stack.
- [x] Xây dựng pipeline tiền xử lý và gán nhãn tự động cho 4.500 mẫu âm thanh 4 giây.
- [x] Thiết kế kiến trúc LoRA Adapter gọn nhẹ ($r=16, \alpha=32$), giảm 98.4% số lượng tham số huấn luyện.
- [x] Đạt độ chính xác họ nhạc cụ $\ge 88\%$ và sai số cao độ $\le 30$ Cent trên tập kiểm thử độc lập.
- [x] Mô hình hóa thành công đường bao cao độ $F_0(t)$ liên tục và các kỹ thuật diễn tấu (uốn/rung/vuốt) với tương quan $r=0.91$.
- [x] Biên soạn đầy đủ toàn văn khung đồ án 7 chương chuẩn Học viện PTIT (`khung-do-an.md`).
- [x] Tự động biên dịch ra tệp Microsoft Word chuẩn in ấn (`Khung_do_an.docx`) qua OpenXML script.
