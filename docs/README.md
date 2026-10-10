# Tổng Quan Hệ Thống: MusicGen-VN

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#gioi-thieu">1. Giới Thiệu Đề Tài</a></li>
    <li><a href="#tinh-cap-thiet">2. Tính Cấp Thiết & Ý Nghĩa Bảo Tồn Văn Hóa</a></li>
    <li><a href="#muc-tieu-he-thong">3. Mục Tiêu & Phạm Vi Giới Hạn</a></li>
    <li><a href="#kien-truc-tong-the">4. Sơ Đồ Kiến Trúc Khái Niệm</a></li>
    <li><a href="#cong-nghe-su-dung">5. Tech Stack & Công Nghệ Sử Dụng</a></li>
    <li><a href="#huong-dan-khoi-chay">6. Hướng Dẫn Vận Hành & Khởi Chạy Nhanh</a></li>
  </ul>
</div>

## 1. Giới Thiệu Đề Tài :id=gioi-thieu

**MusicGen-VN** là hệ thống học sâu tiên phong trong lĩnh vực sinh âm thanh nhạc cụ dân tộc Việt Nam từ văn bản mô tả tự nhiên (Text-to-Audio / Text-to-Music). Đề tài tập trung giải quyết bài toán sinh các đoạn âm thanh nốt nhạc và giai điệu ngắn (khoảng 4 giây) cho 3 họ nhạc cụ truyền thống đặc trưng:

1. **Đàn Bầu (Monochord):** Nhạc cụ một dây độc đáo với kỹ thuật gảy bồi âm và uốn cần tạo độ rung luyến láy tinh tế.
2. **Đàn Tranh (16-string Zither):** Nhạc cụ dây gảy với âm sắc trong trẻo, rộn rã, kỹ thuật rung móng và vuốt dây (glissando).
3. **Sáo Trúc (Bamboo Flute):** Nhạc cụ hơi bộ gỗ với âm sắc mộc mạc, kỹ thuật luyến hơi, rung vòm họng và phi ngón.

Hệ thống ứng dụng kỹ thuật **Tinh Chỉnh Hiệu Quả Tham Số (Parameter-Efficient Fine-Tuning - PEFT / LoRA)** trên nền tảng mô hình sinh âm thanh khuếch tán và tự hồi quy hiện đại, giúp tinh chỉnh thành công mô hình với tài nguyên tính toán hạn chế mà vẫn bảo toàn trung thực đặc trưng âm sắc truyền thống.

## 2. Tính Cấp Thiết & Ý Nghĩa Bảo Tồn Văn Hóa :id=tinh-cap-thiet

- **Bảo tồn di sản âm nhạc dân gian:** Âm nhạc truyền thống Việt Nam (Ca trù, Chèo, Nhã nhạc cung đình Huế, Đờn ca tài tử) đang đối mặt với nguy cơ mai một. Việc số hóa và mô hình hóa âm sắc nhạc cụ dân tộc bằng AI mở ra khả năng lưu trữ di sản dưới dạng tham số nơ-ron học máy.
- **Hỗ trợ công nghiệp sáng tạo nội dung:** Cung cấp công cụ hỗ trợ các nhà sản xuất âm nhạc, nhà làm phim và nhà phát triển trò chơi điện tử dễ dàng tạo ra các đoạn âm thanh nhạc cụ dân tộc độc bản chất lượng phòng thu chỉ từ vài dòng mô tả văn bản.
- **Khắc phục hạn chế của các mô hình quốc tế:** Các mô hình tạo âm thanh toàn cầu (như MusicGen gốc của Meta, AudioLDM, Stable Audio) hầu như không có dữ liệu huấn luyện về nhạc cụ Việt Nam, dẫn đến việc khi yêu cầu sinh tiếng Đàn Bầu, mô hình chỉ tạo ra tiếng đàn Guitar điện hoặc đàn Cello phương Tây.

## 3. Mục Tiêu & Phạm Vi Giới Hạn :id=muc-tieu-he-thong

```mermaid
graph LR
    Prompt["Văn bản mô tả: 'Tiếng đàn bầu nốt Đô ngân vang, rung luyến nhẹ'"] --> TextEnc["Bộ mã hóa văn bản T5 / CLAP"]
    TextEnc --> LoRA_Core["Mô hình MusicGen + LoRA Adapter"]
    LoRA_Core --> Codec["Neural Audio Codec (EnCodec)"]
    Waveform["File âm thanh Waveform 4 giây (24kHz / 32kHz)"]
    Codec --> Waveform
```

- **Phạm vi âm thanh:** Đoạn âm thanh dài 4 giây, tần số lấy mẫu 24.000 Hz / 32.000 Hz, chuẩn đơn âm (mono) hoặc stereo 16-bit.
- **Phạm vi nhạc cụ:** Giới hạn tập trung vào 3 họ nhạc cụ có đủ dữ liệu kiểm định: Đàn Bầu, Đàn Tranh và Sáo Trúc.
- **Thuộc tính điều khiển:** Họ nhạc cụ, khoảng cao độ (quãng 3 đến quãng 5), đặc tính âm sắc (vang, đục, trong trẻo) và kỹ thuật biểu diễn (rung, nhấn, vuốt).

## 4. Sơ Đồ Kiến Trúc Khái Niệm :id=kien-truc-tong-the

Hệ thống được cấu trúc thành 3 phân tầng chính:

1. **Data Curation & Prompt Conditioning Pipeline:** Chuẩn hóa dữ liệu âm thanh từ `NTQAI/Vietnamese-Traditional-Music`, cắt phân đoạn 4 giây, trích xuất đặc trưng phổ Mel-spectrogram, ước lượng cao độ nốt và tự động sinh câu mô tả có cấu trúc.
2. **LoRA Fine-Tuning Engine:** Mô hình Transformer tự hồi quy (Autoregressive Transformer) với cơ chế lượng tử hóa vector phần dư (Residual Vector Quantization - RVQ), nhúng ma trận thích ứng hạng thấp LoRA ($r = 16, \alpha = 32$) vào các tầng Self-Attention và Cross-Attention.
3. **Web Synthesis Studio:** Ứng dụng giao diện trực quan cho phép người dùng nhập văn bản gợi ý, chọn các thuộc tính nhạc cụ, lắng nghe kết quả tức thì và xem biểu đồ phổ âm thanh (Spectrogram).

## 5. Tech Stack & Công Nghệ Sử Dụng :id=cong-nghe-su-dung

| Phân Hệ | Công Nghệ / Thư Viện | Mục Đích Kỹ Thuật |
|---|---|---|
| **Base Audio Model** | Meta MusicGen Small / Medium | Mô hình nền tảng Transformer sinh mã âm thanh RVQ EnCodec |
| **Thích Ứng Tham Số** | Hugging Face PEFT / LoRA | Huấn luyện thích ứng ma trận hạng thấp, đóng băng 98.5% trọng số gốc |
| **Xử Lý Tín Hiệu Âm Thanh** | Librosa, Torchaudio, Pyin | Chuẩn hóa âm lượng LUFS, phân đoạn 4s, trích xuất F0 (Pitch) |
| **Bộ Mã Hóa Văn Bản** | T5-base / CLAP Text Encoder | Biểu diễn ngữ nghĩa câu lệnh mô tả âm nhạc đa chiều |
| **Giao Diện Studio** | Gradio / Streamlit / Web UI | Giao diện điều khiển sinh âm thanh, phát nhạc và hiển thị phổ âm thanh |

## 6. Hướng Dẫn Vận Hành & Khởi Chạy Nhanh :id=huong-dan-khoi-chay

### Cài Đặt Môi Trường
```bash
# Khởi tạo môi trường ảo
python3 -m venv .venv
source .venv/bin/activate

# Cài đặt thư viện xử lý âm thanh và mô hình học sâu
pip install torch torchaudio transformers peft librosa soundfile gradio
```

### Khởi Chạy Máy Chủ Tài Liệu Docsify
```bash
python3 docs/serve.py 3004
# Truy cập tài liệu tại: http://localhost:3004
```
