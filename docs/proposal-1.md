# Đề Xuất 1: Gán Nhãn Âm Sắc & Phân Đoạn 4 Giây Chuẩn Hóa

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#dat-van-de">1. Thách Thức Trong Dữ Liệu Âm Nhạc Dân Tộc</a></li>
    <li><a href="#quy-trinh-phan-doan">2. Quy Trình Cắt Lọc Đoạn 4 Giây & Khử Nhiễu</a></li>
    <li><a href="#uoc-luong-cao-do">3. Trích Xuất Thuộc Tính Tự Động: Cao Độ F0 & Âm Sắc</a></li>
    <li><a href="#khung-mau-caption">4. Khung Mẫu Mô Tả Văn Bản Phân Cấp (Structured Prompt)</a></li>
    <li><a href="#thong-ke-corpus">5. Thống Kê Bộ Ngữ Liệu Cặp Đôi Sau Tiền Xử Lý</a></li>
  </ul>
</div>

## 1. Thách Thức Trong Dữ Liệu Âm Nhạc Dân Tộc :id=dat-van-de

Tập dữ liệu `NTQAI/Vietnamese-Traditional-Music` là một kho tư liệu quý giá, nhưng khi áp dụng vào bài toán sinh âm thanh có điều kiện (Conditional Text-to-Audio), phát sinh 3 rào cản kỹ thuật:

1. **Độ dài không đồng đều:** Các bản ghi kéo dài từ vài chục giây đến hàng chục phút, chứa cả đoạn hòa tấu nhiều nhạc cụ và lời ca trù/chèo lẫn lộn.
2. **Thiếu vắng chú thích kỹ thuật:** Không có nhãn cho biết chính xác tại giây thứ mấy là nốt nhạc nào, nhạc cụ gì đang độc tấu hay kỹ thuật gảy là gì.
3. **Mức âm lượng không đồng nhất:** Gây ra hiện tượng méo tiếng hoặc mô hình học cách sinh âm thanh bị rè.

## 2. Quy Trình Cắt Lọc Đoạn 4 Giây & Khử Nhiễu :id=quy-trinh-phan-doan

Pipeline lọc sạch dữ liệu được thiết kế tự động hoàn toàn:

```mermaid
graph TD
    RawAudio["File âm thanh gốc đa kênh"] --> Resample["Resample về 24kHz Mono"]
    Resample --> Norm["Chuẩn hóa âm lượng ITU -16 LUFS"]
    Norm --> VAD["Phát hiện vùng độc tấu bằng Spectral Flatness"]
    VAD --> Segment["Cắt phân đoạn 4 giây (Gối đầu 2 giây)"]
    Segment --> QualityCheck{"Kiểm tra năng lượng & SNR >= 25dB"}
    QualityCheck -->|Đạt| ValidClip["Lưu đoạn clip chuẩn 4 giây"]
    QualityCheck -->|Loại| Discard["Bỏ qua đoạn nhiễu / im lặng"]
```

## 3. Trích Xuất Thuộc Tính Tự Động: Cao Độ F0 & Âm Sắc :id=uoc-luong-cao-do

Mỗi phân đoạn 4 giây được đưa qua bộ trích xuất đặc trưng âm học:

1. **Ước lượng tần số cơ bản $F_0$ bằng thuật toán pYIN:** Xác định cao độ nốt nhạc chủ đạo, chuyển đổi từ Hz sang hệ thống nốt quốc tế (ví dụ: $261.63\text{ Hz} \to C_4$, $440.0\text{ Hz} \to A_4$).
2. **Trọng tâm phổ (Spectral Centroid):** Đo độ sáng của âm sắc:
   $$\text{Centroid} = \frac{\sum_{k=1}^N f_k \cdot |X[k]|}{\sum_{k=1}^N |X[k]|}$$
   - Giá trị cao đại diện cho âm thanh trong trẻo, đanh giòn (Đàn Tranh gảy móng).
   - Giá trị thấp đại diện cho âm thanh trầm ấm, mộc mạc (Đàn Bầu, Sáo Trúc trầm).

## 4. Khung Mẫu Mô Tả Văn Bản Phân Cấp (Structured Prompt) :id=khung-mau-caption

Để mô hình học được mối tương quan giữa câu lệnh và đặc trưng âm thanh, câu mô tả văn bản được sinh theo mẫu chuẩn hóa:

```python
prompt_template = (
    "A clean solo recording of {instrument}, playing note {note} ({pitch_hz:.1f} Hz) "
    "with a {timbre} timbre and {technique} technique, traditional Vietnamese music style."
)
```

Ví dụ thực tế:
- `A clean solo recording of Dan Bau, playing note C4 (261.6 Hz) with a resonant warm timbre and slow pitch-bend technique, traditional Vietnamese music style.`
- `Đoạn độc tấu đàn bầu nốt Đô 4 ngân vang mượt mà, kỹ thuật uốn cần rung luyến nhẹ nhàng.`

## 5. Thống Kê Bộ Ngữ Liệu Cặp Đôi Sau Tiền Xử Lý :id=thong-ke-corpus

| Thuộc Tính Ngữ Liệu | Đàn Bầu | Đàn Tranh | Sáo Trúc | Toàn Bộ Kho Dữ Liệu |
|---|:---:|:---:|:---:|:---:|
| **Số lượng đoạn 4s hợp lệ** | 1.510 đoạn | 1.675 đoạn | 1.315 đoạn | **4.500 đoạn 4s (~5 giờ)** |
| **Dải cao độ nốt bao phủ** | $A_2 - E_5$ | $C_3 - G_6$ | $C_4 - D_6$ | **Hơn 4 quãng tám** |
| **Số lượng cặp Text - Audio** | 1.510 | 1.675 | 1.315 | **4.500 cặp chuẩn** |
| **Tập Train / Val / Test** | 1.208 / 151 / 151 | 1.340 / 167 / 168 | 1.052 / 131 / 132 | **3.600 / 450 / 450** |
