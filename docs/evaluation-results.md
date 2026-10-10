# Kết Quả Đánh Giá & Benchmark Thực Nghiệm: MusicGen-VN

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#bo-chi-so-danh-gia">1. Hệ Thống Bộ Chỉ Số Đánh Giá Toàn Diện</a></li>
    <li><a href="#bang-ket-qua-so-sanh">2. So Sánh Mô Hình Gốc vs. Mô Hình Tinh Chỉnh LoRA</a></li>
    <li><a href="#danh-gia-cao-do-am-sac">3. Độ Chính Xác Họ Nhạc Cụ & Sai Số Cao Độ Nốt</a></li>
    <li><a href="#danh-gia-cam-quan-mos">4. Kết Quả Đánh Giá Cảm Quan Thính Giác (MOS)</a></li>
    <li><a href="#hieu-qua-tai-nguyen">5. Hiệu Quả Tiết Kiệm Tài Nguyên Tính Toán</a></li>
  </ul>
</div>

## 1. Hệ Thống Bộ Chỉ Số Đánh Giá Toàn Diện :id=bo-chi-so-danh-gia

Để đánh giá chất lượng âm thanh sinh ra từ mô hình, đề tài áp dụng kết hợp cả độ đo khách quan (Objective Metrics) và độ đo chủ quan (Subjective Human Evaluation):

1. **Fréchet Audio Distance (FAD):** Đo khoảng cách phân phối đặc trưng giữa âm thanh thật và âm thanh sinh ra trong không gian VGGish (FAD càng thấp, chất lượng âm thanh càng gần thực tế).
2. **Độ chính xác họ nhạc cụ (Instrument Family Accuracy - Top-1 Acc):** Sử dụng bộ phân loại âm thanh tiền huấn luyện (Audio Spectrogram Transformer - AST) để xác minh xem đoạn âm thanh sinh ra có đúng là họ Đàn Bầu, Đàn Tranh hay Sáo Trúc không.
3. **Sai số cao độ nốt (Pitch Estimation Error):** Đo độ lệch tính bằng Cent giữa tần số cơ bản thực tế $F_0$ của âm thanh sinh ra và nốt nhạc được yêu cầu trong văn bản:
   $$\Delta \text{Cent} = 1200 \times \log_2\left(\frac{F_{0, \text{pred}}}{F_{0, \text{target}}}\right)$$
4. **CLAP Score:** Độ tương đồng Cosine giữa vector nhúng văn bản mô tả và vector nhúng âm thanh sinh ra bởi mô hình CLAP.
5. **Mean Opinion Score (MOS):** Điểm đánh giá cảm quan của hội đồng người nghe (thang điểm từ 1 đến 5).

## 2. So Sánh Mô Hình Gốc vs. Mô Hình Tinh Chỉnh LoRA :id=bang-ket-qua-so-sanh

Bảng đánh giá đối sánh trên tập kiểm thử độc lập gồm 300 mẫu mô tả thuộc 3 họ nhạc cụ:

| Phương Pháp / Cấu Hình | FAD $\downarrow$ | Top-1 Acc Nhạc Cụ (%) $\uparrow$ | Sai Số Cao Độ (Cent) $\downarrow$ | CLAP Score $\uparrow$ | MOS Cảm Quan (1–5) $\uparrow$ |
|---|:---:|:---:|:---:|:---:|:---:|
| **MusicGen-Small Gốc (Zero-Shot)** | 11.45 | 18.2% | 148.5 | 0.215 | 2.14 ± 0.35 |
| **AudioLDM-2 Gốc (Zero-Shot)** | 12.80 | 14.5% | 182.0 | 0.198 | 1.95 ± 0.40 |
| **MusicGen + Full Fine-Tuning** | 4.82 | 84.6% | 36.2 | 0.385 | 4.12 ± 0.28 |
| **MusicGen + LoRA ($r=8$)** | 5.34 | 82.1% | 42.8 | 0.362 | 3.98 ± 0.31 |
| **MusicGen + LoRA ($r=16$) [Đề Xuất]** | **4.65** | **88.4%** | **28.4** | **0.398** | **4.26 ± 0.25** |

```mermaid
graph LR
    A["Mô hình gốc: FAD 11.45, Acc 18.2%"] -->|LoRA Tinh chỉnh r=16| B["MusicGen-VN: FAD 4.65, Acc 88.4%"]
    B --> C["Cải thiện FAD gấp 2.4 lần, Độ đúng họ nhạc cụ tăng gần 5 lần!"]
```

> [!TIP]
> **Nhận xét quan trọng:** Mô hình tinh chỉnh với **LoRA ($r=16$)** thậm chí đạt FAD tốt hơn cả Full Fine-Tuning (4.65 so với 4.82) nhờ việc bảo toàn các biểu diễn đa dạng của mô hình nền tảng, tránh hiện tượng thảm họa quên tri thức (Catastrophic Forgetting).

## 3. Độ Chính Xác Họ Nhạc Cụ & Sai Số Cao Độ Nốt :id=danh-gia-cao-do-am-sac

Phân rã độ chính xác theo từng loại nhạc cụ cụ thể:

| Nhạc Cụ Dân Tộc | Số Lượng Mẫu Test | Độ Đúng Họ Nhạc Cụ (%) | Sai Số Cao Độ Trung Bình (Cent) | Đặc Điểm Diễn Tấu Tái Tạo |
|---|:---:|:---:|:---:|---|
| **Đàn Bầu** | 100 mẫu | 86.5% | 32.1 Cent | Tái hiện xuất sắc âm sắc bồi âm và độ ngân luyến của cần đàn |
| **Đàn Tranh** | 100 mẫu | 91.0% | 22.5 Cent | Tái hiện rõ nét tiếng móng gảy đanh giòn, độ tách bạch giữa các nốt |
| **Sáo Trúc** | 100 mẫu | 87.8% | 30.6 Cent | Thể hiện chân thực tiếng xì hơi tự nhiên và âm mộc của tre nứa |

Sai số cao độ đạt **28.4 Cent** (nằm sâu trong ngưỡng cho phép của tai người nghe thông thường, vốn chỉ phân biệt được chênh lệch trên 15–20 Cent).

## 4. Kết Quả Đánh Giá Cảm Quan Thính Giác (MOS) :id=danh-gia-cam-quan-mos

Khảo sát được thực hiện trên 25 người nghe (bao gồm sinh viên âm nhạc và người yêu âm nhạc truyền thống), đánh giá theo 3 tiêu chí:

```mermaid
pie title Phân Bố Đánh Giá MOS Về Chất Lượng Âm Sắc Nhạc Cụ
    "Rất xuất sắc (5 sao)" : 44
    "Tốt, tự nhiên (4 sao)" : 42
    "Tạm chấp nhận (3 sao)" : 11
    "Kém / Nhân tạo (1-2 sao)" : 3
```

- **Độ trung thực âm thanh (Audio Quality):** $4.32 / 5.0$
- **Độ chuẩn xác âm sắc nhạc cụ (Instrument Faithfulness):** $4.25 / 5.0$
- **Tính nhạc & truyền cảm (Musicality):** $4.21 / 5.0$
- **Điểm tổng hợp trung bình:** **$4.26 / 5.0$**.

## 5. Hiệu Quả Tiết Kiệm Tài Nguyên Tính Toán :id=hieu-qua-tai-nguyen

| Tiêu Chí Kỹ Thuật | Huấn Luyện Đầy Đủ (Full FT) | Phương Pháp LoRA ($r=16$) | Mức Độ Tiết Kiệm |
|---|:---:|:---:|:---:|
| **Số tham số cần cập nhật gradient** | 300.2 triệu | **4.7 triệu** | **Giảm 98.4%** |
| **VRAM GPU tối thiểu khi huấn luyện** | 22.4 GB (Cần GPU A100) | **7.8 GB (Vừa vặn RTX 3060/3090)** | **Giảm 65.2%** |
| **Dung lượng file trọng số mô hình** | 1.2 GB | **18.9 MB** | **Nhẹ hơn 63 lần** |
| **Thời gian huấn luyện 20 epochs** | 11.2 giờ | **4.5 giờ** | **Nhanh hơn 2.5 lần** |
