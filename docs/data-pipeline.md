# Pipeline Dữ Liệu Âm Thanh Nhạc Cụ Dân Tộc: MusicGen-VN

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#tong-quan-dataset">1. Tập Dữ Liệu NTQAI/Vietnamese-Traditional-Music</a></li>
    <li><a href="#tien-xu-ly-tin-hieu">2. Tiền Xử Lý Tín Hiệu Âm Thanh Số</a></li>
    <li><a href="#phan-doan-4s">3. Kỹ Thuật Phân Đoạn 4 Giây & Khử Tĩnh Lặng</a></li>
    <li><a href="#gan-nhan-tu-dong">4. Pipeline Tự Động Sinh Chú Thích (Pseudo-Labeling & Captioning)</a></li>
    <li><a href="#chong-ro-ri">5. Giao Thức Phân Chia Dữ Liệu Chống Rò Rỉ</a></li>
  </ul>
</div>

## 1. Tập Dữ Liệu NTQAI/Vietnamese-Traditional-Music :id=tong-quan-dataset

Hệ thống sử dụng bộ dữ liệu âm nhạc truyền thống Việt Nam công bố trên Hugging Face bởi NTQAI (`NTQAI/Vietnamese-Traditional-Music`), bao gồm các bản thu âm chất lượng cao của các làn điệu dân ca và nhạc cụ dân gian.

| Nhóm Nhạc Cụ | Số Lượng File Gốc | Thời Lượng Ước Tính | Đặc Trưng Âm Thanh |
|---|:---:|:---:|---|
| **Đàn Bầu (Bầu)** | 420 bản thu | ~1.5 giờ | Dải tần 100 Hz – 3.5 kHz, họa âm biến thiên liên tục, độ vang kéo dài |
| **Đàn Tranh (Tranh)** | 480 bản thu | ~1.8 giờ | Dải tần 150 Hz – 7.0 kHz, âm khởi phát nhanh (fast attack), độ ngân vừa |
| **Sáo Trúc (Sáo)** | 390 bản thu | ~1.3 giờ | Dải tần 250 Hz – 8.0 kHz, chứa tiếng thở (breath noise), rung hơi đặc thù |

```mermaid
pie title Phân Bố Mẫu Âm Thanh Phân Đoạn 4 Giây Theo 3 Họ Nhạc Cụ
    "Đàn Tranh (16 dây)" : 37.2
    "Đàn Bầu (Một dây)" : 33.5
    "Sáo Trúc (Hơi)" : 29.3
```

## 2. Tiền Xử Lý Tín Hiệu Âm Thanh Số :id=tien-xu-ly-tin-hieu

Mọi bản ghi âm thô đều trải qua quy trình chuẩn hóa tín hiệu kỹ thuật số nghiêm ngặt:

1. **Chuẩn hóa tần số lấy mẫu (Resampling):** Chuyển đổi toàn bộ âm thanh về tần số chuẩn **24.000 Hz** (chuẩn của EnCodec 24kHz) bằng bộ lọc Polyphase Resampler để tránh hiện tượng méo tần số (Aliasing).
2. **Chuyển đổi kênh âm thanh:** Chuyển đổi các bản thu từ đa kênh (Stereo) sang đơn kênh (Mono) thông qua phép lấy trung bình cộng hai kênh:
   $$x_{mono}[n] = \frac{x_L[n] + x_R[n]}{2}$$
3. **Chuẩn hóa độ lớn âm thanh (Loudness Normalization):** Áp dụng chuẩn **ITU-R BS.1770-4** để đưa mức âm lượng tích hợp về ngưỡng chuẩn **-16 LUFS**, triệt tiêu sự chênh lệch âm lượng giữa các bản ghi phòng thu khác nhau.

## 3. Kỹ Thuật Phân Đoạn 4 Giây & Khử Tĩnh Lặng :id=phan-doan-4s

Mô hình học sâu được thiết kế tối ưu cho các phân đoạn 4 giây (tương đương 96.000 mẫu âm thanh):

- **Phát hiện vùng hoạt động tiếng nói/nhạc cụ (Voice/Sound Activity Detection - SAD):** Sử dụng mức năng lượng ngắn hạn (Short-Time Energy) và tỷ lệ vượt mức không (Zero-Crossing Rate) để loại bỏ các đoạn im lặng ở đầu và cuối bản thu.
- **Cắt đoạn dịch chuyển có gối đầu (Sliding Window Segmentation):**
  - Cửa sổ cắt: $T = 4.0\text{ giây}$.
  - Độ dịch chuyển bước: $\Delta t = 2.0\text{ giây}$ (độ gối đầu 50% giúp tăng cường số lượng mẫu huấn luyện lên gấp đôi).

## 4. Pipeline Tự Động Sinh Chú Thích (Pseudo-Labeling & Captioning) :id=gan-nhan-tu-dong

Do dữ liệu gốc chủ yếu là các file âm thanh thiếu nhãn mô tả chi tiết từng nốt nhạc, pipeline áp dụng kỹ thuật gán nhãn tự động đa tầng:

```mermaid
graph TD
    AudioClip["Đoạn âm thanh 4 giây"] --> PitchEst["Ước lượng cao độ cơ bản F0 (Thuật toán pYIN)"]
    AudioClip --> TimbreFeat["Trích xuất đặc trưng âm sắc (Spectral Centroid & MFCC)"]
    AudioClip --> InstrumentTag["Nhãn họ nhạc cụ gốc (Đàn Bầu / Tranh / Sáo)"]
    PitchEst --> NoteMapping["Ánh xạ F0 sang Nốt nhạc (Ví dụ: 440Hz -> A4 / La 4)"]
    TimbreFeat --> QualityTag["Gán nhãn đặc tính (Vang, Trầm, Trong trẻo, Mộc)"]
    InstrumentTag & NoteMapping & QualityTag --> LLM_Prompt["Mô hình ngôn ngữ sinh câu mô tả chuẩn hóa"]
    LLM_Prompt --> FinalCaption["Caption: 'Đoạn solo đàn tranh nốt La quãng 4 âm sắc trong trẻo'"]
```

## 5. Giao Thức Phân Chia Dữ Liệu Chống Rò Rỉ :id=chong-ro-ri

- **Phân chia theo bản ghi nguồn (Piece-Wise Splitting Invariant):** Toàn bộ các phân đoạn 4 giây được cắt ra từ cùng một bản thu âm gốc bắt buộc phải nằm trong cùng một tập (Train hoặc Validation hoặc Test). Tuyệt đối không để một phần của bản thu nằm ở Train và phần khác nằm ở Test để tránh mô hình học thuộc không gian vang của phòng thu.
- **Tỷ lệ phân chia:** 80% Train (~3.600 đoạn 4s), 10% Validation (~450 đoạn 4s), 10% Test (~450 đoạn 4s).
