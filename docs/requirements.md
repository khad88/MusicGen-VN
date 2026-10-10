# Đặc Tả Yêu Cầu Kỹ Thuật: MusicGen-VN

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#yeu-cau-chuc-nang">1. Đặc Tả Yêu Cầu Chức Năng (FR)</a></li>
    <li><a href="#yeu-cau-phi-chuc-nang">2. Đặc Tả Yêu Cầu Phi Chức Năng (NFR)</a></li>
    <li><a href="#yeu-cau-am-thanh">3. Tiêu Chuẩn Kỹ Thuật Tín Hiệu Âm Thanh</a></li>
    <li><a href="#rang-buoc-tai-nguyen">4. Ràng Buộc Phần Cứng & Triển Khai</a></li>
  </ul>
</div>

## 1. Đặc Tả Yêu Cầu Chức Năng (FR) :id=yeu-cau-chuc-nang

| Mã Yêu Cầu | Tên Chức Năng | Mô Tả Kỹ Thuật Chi Tiết | Mức Độ Ưu Tiên |
|---|---|---|:---:|
| **FR-01** | Sinh âm thanh từ mô tả tự do | Tiếp nhận văn bản mô tả tiếng Việt hoặc tiếng Anh, tự động sinh đoạn âm thanh 4 giây bám sát nội dung. | Bắt buộc (P0) |
| **FR-02** | Điều khiển theo thuộc tính nhạc cụ | Cho phép người dùng chọn chính xác 1 trong 3 họ nhạc cụ (Đàn Bầu, Đàn Tranh, Sáo Trúc) cùng cao độ nốt mong muốn. | Bắt buộc (P0) |
| **FR-03** | Tinh chỉnh thích ứng PEFT/LoRA | Tích hợp adapter LoRA có khả năng bật/tắt hoặc hoán đổi linh hoạt giữa các dòng nhạc cụ mà không ảnh hưởng mô hình gốc. | Bắt buộc (P0) |
| **FR-04** | Trình phát âm thanh & Xuất file | Cho phép người dùng nghe trực tiếp trên trình duyệt web, lặp lại đoạn nhạc và tải về file định dạng `.wav`. | Bắt buộc (P0) |
| **FR-05** | Trực quan hóa phổ âm Mel-Spectrogram | Tự động tạo biểu đồ phổ tần số theo thời gian để người dùng kiểm chứng trực quan tính chất họa âm nhạc cụ. | Quan trọng (P1) |
| **FR-06** | Thư viện mẫu gợi ý có sẵn | Cung cấp danh mục các câu lệnh mô tả mẫu cho từng loại nhạc cụ để người dùng thử nghiệm nhanh. | Quan trọng (P1) |

## 2. Đặc Tả Yêu Cầu Phi Chức Năng (NFR) :id=yeu-cau-phi-chuc-nang

- **NFR-01 (Thời gian suy luận - Inference Latency):** Thời gian sinh một đoạn âm thanh 4 giây không vượt quá **4.0 giây** trên GPU phân khúc phổ thông (NVIDIA RTX 3060 / T4) và dưới **8.0 giây** trên CPU hiện đại.
- **NFR-02 (Chất lượng âm thanh kỹ thuật số):** Âm thanh xuất ra không bị méo tiếng (distortion), không có tiếng lách tách (clicks/pops) tại điểm đầu và cuối, tỷ lệ tín hiệu trên tạp âm (SNR) $\ge 35\text{ dB}$.
- **NFR-03 (Dung lượng lưu trữ mô hình):** Trọng số LoRA Adapter xuất xưởng có dung lượng tối đa **50 MB**, cho phép phân phối và tải về nhanh chóng qua Internet.
- **NFR-04 (Tính ổn định hệ thống):** Hỗ trợ xử lý liên tục 10 yêu cầu sinh âm thanh mà không gây rò rỉ bộ nhớ VRAM của GPU.

## 3. Tiêu Chuẩn Kỹ Thuật Tín Hiệu Âm Thanh :id=yeu-cau-am-thanh

```mermaid
graph LR
    Format["Định Dạng: WAV PCM 16-bit"] --> SampleRate["Tần số lấy mẫu: 24.000 Hz / 32.000 Hz"]
    SampleRate --> Channels["Kênh: Đơn âm (Mono)"]
    Channels --> Duration["Thời lượng chuẩn: 4.0 giây (± 0.05s)"]
    Duration --> Loudness["Âm lượng tích hợp: -16 LUFS (± 1.0 LUFS)"]
```

## 4. Ràng Buộc Phần Cứng & Triển Khai :id=rang-buoc-tai-nguyen

- **Môi trường huấn luyện:** Tối thiểu 1 GPU có VRAM $\ge 8\text{ GB}$ (nhờ áp dụng LoRA và kỹ thuật Gradient Checkpointing).
- **Môi trường triển khai suy luận:** Chạy được trên cả GPU và CPU (thông qua tối ưu hóa lượng tử hóa INT8 / FP16).
- **Tương thích thư viện:** PyTorch $\ge 2.1.0$, Transformers $\ge 4.35.0$, PEFT $\ge 0.6.0$, Torchaudio $\ge 2.1.0$.
