# Tài Liệu Giao Diện Trực Quan: MusicGen-VN Studio

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#tong-quan-giao-dien">1. Tổng Quan Giao Diện Web Studio</a></li>
    <li><a href="#bo-tao-am-thanh">2. Khu Vực Nhập Mô Tả & Điều Khiển Tham Số</a></li>
    <li><a href="#trinh-phat-pho-am">3. Trình Phát Âm Thanh & Phân Tích Phổ Trực Quan</a></li>
    <li><a href="#quy-trinh-tuong-tac">4. Sơ Đồ Quy Trình Tương Tác Người Dùng</a></li>
    <li><a href="#thu-vien-mau-san">5. Thư Viện Mẫu Câu Gợi Ý Có Sẵn (Presets)</a></li>
  </ul>
</div>

## 1. Tổng Quan Giao Diện Web Studio :id=tong-quan-giao-dien

Giao diện **MusicGen-VN Studio** được xây dựng nhằm mang lại trải nghiệm sáng tạo âm nhạc trực quan, đơn giản và tức thời cho các nghệ sĩ, nhạc sĩ và người dùng đại chúng:

- **Bố cục hai cột đối xứng (Two-Column Layout):**
  - **Cột trái:** Khung nhập văn bản gợi ý, các bộ chọn nhanh thuộc tính nhạc cụ (Dropdown & Sliders).
  - **Cột phải:** Trình phát âm thanh Waveform, bảng phân tích phổ tần số thời gian thực (Spectrogram) và nút tải file âm thanh `.wav`.
- **Tốc độ sinh tức thời:** Hiển thị thanh tiến trình ước lượng thời gian sinh (thường mất 2.8–3.5 giây cho một đoạn âm thanh 4 giây trên GPU T4/RTX).

## 2. Khu Vực Nhập Mô Tả & Điều Khiển Tham Số :id=bo-tao-am-thanh

Người dùng có thể lựa chọn hai hình thức nhập liệu:

1. **Chế độ Tự Do (Free-Form Text):** Gõ trực tiếp câu lệnh mô tả bằng tiếng Việt hoặc tiếng Anh (ví dụ: *"Tiếng đàn bầu da diết ngân vang giai điệu dân ca"*).
2. **Chế độ Tham Số Hóa (Guided Presets):**
   - **Họ nhạc cụ:** Chọn giữa `Đàn Bầu`, `Đàn Tranh`, `Sáo Trúc`.
   - **Cao độ nốt chính:** Chọn nốt nhạc từ dải nốt ($C_3$ đến $B_5$).
   - **Âm sắc:** Chọn tính chất (`Trong trẻo`, `Trầm ấm`, `Mộc mạc`, `Vang dội`).
   - **Kỹ thuật:** Chọn kỹ thuật (`Rung cần`, `Uốn dây`, `Vuốt ngón`, `Luyến hơi`).
   - **Thời lượng:** Cố định chuẩn 4.0 giây.
   - **Độ sáng tạo (Temperature):** Thanh trượt từ $0.5$ (chuẩn xác cao độ) đến $1.2$ (sáng tạo ngẫu hứng).

## 3. Trình Phát Âm Thanh & Phân Tích Phổ Trực Quan :id=trinh-phat-pho-am

Sau khi mô hình hoàn tất quá trình sinh:

```mermaid
graph TD
    AudioBytes["File .WAV 24kHz"] --> WaveformView["Hiển thị dạng sóng Waveform (Biên độ vs. Thời gian)"]
    AudioBytes --> SpectrogramView["Biểu đồ phổ Mel-Spectrogram (Tần số vs. Thời gian)"]
    AudioBytes --> AudioPlayer["Trình phát HTML5 (Play / Pause / Loop)"]
    AudioBytes --> DownloadBtn["Nút tải xuống File .WAV chuẩn phòng thu"]
```

- **Biểu đồ Mel-Spectrogram:** Cho phép người dùng quan sát rõ các dải họa âm (Harmonics) đặc thù của nhạc cụ Việt Nam:
  - Tiếng Đàn Bầu hiển thị rõ các dải họa âm liên tục uốn cong khi uốn cần.
  - Tiếng Đàn Tranh hiển thị rõ các đỉnh năng lượng sắc nhọn ở thời điểm gảy móng.
  - Tiếng Sáo Trúc hiển thị dải phổ liên tục kèm vệt nhiễu khí thoáng nhẹ ở dải tần cao (> 4kHz).

## 4. Sơ Đồ Quy Trình Tương Tác Người Dùng :id=quy-trinh-tuong-tac

```mermaid
sequenceDiagram
    actor User as Người Dùng
    participant Studio as Web Studio Interface
    participant Engine as LoRA Model Server
    participant Vis as Spectrogram Generator

    User->>Studio: Chọn [Đàn Tranh] + [Nốt Sol 4] + [Vuốt dây]
    User->>Studio: Bấm "Sinh Âm Thanh" (Generate)
    Studio->>Engine: Gửi prompt đã ghép và tham số Temperature=0.85
    Engine->>Engine: Sinh mã RVQ và giải mã EnCodec (2.8s)
    Engine-->>Studio: Trả về mảng âm thanh nhị phân
    Studio->>Vis: Tính toán Mel-Spectrogram
    Vis-->>Studio: Trả về ảnh biểu đồ phổ
    Studio-->>User: Tự động phát âm thanh + hiển thị dạng sóng
```

## 5. Thư Viện Mẫu Câu Gợi Ý Có Sẵn (Presets) :id=thu-vien-mau-san

Studio cung cấp sẵn danh mục các mẫu gợi ý âm thanh kinh điển:

| Tên Mẫu | Câu Lệnh Mô Tả Mẫu | Nhạc Cụ & Nốt Trọng Tâm |
|---|---|---|
| **Đàn Bầu Ngân Vang** | `"Đoạn solo đàn bầu nốt Đô quãng 4, âm sắc mượt mà da diết, rung cần chậm"` | Đàn Bầu, C4 |
| **Đàn Tranh Dồn Dập** | `"Tiếng đàn tranh gảy nhanh liên tục, nốt Sol quãng 4, âm sắc trong trẻo đanh thép"` | Đàn Tranh, G4 |
| **Sáo Mèo Mộc Mạc** | `"Tiếng sáo trúc thổi hơi dài, nốt La quãng 4, âm sắc thoáng hơi mộc mạc vùng cao"` | Sáo Trúc, A4 |
| **Luyến Đàn Bầu Cổ** | `"Kỹ thuật rung luyến đàn bầu truyền thống, nốt Rê quãng 4 uốn lên Mi"` | Đàn Bầu, D4 -> E4 |
