# Tổng Quan Nghiên Cứu & 4 Đề Xuất Giải Pháp: MusicGen-VN

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#tong-quan-sota">1. Tổng Quan Nghiên Cứu Sinh Âm Thanh Từ Văn Bản (SOTA)</a></li>
    <li><a href="#bon-khoang-trong">2. Phân Tích 4 Khoảng Trống Nghiên Cứu Cốt Lõi</a></li>
    <li><a href="#bon-giai-phap-dot-pha">3. Tổng Quan 4 Đề Xuất Giải Pháp Đột Phá</a></li>
    <li><a href="#ma-tran-so-sanh">4. Ma Trận So Sánh Các Giải Pháp Hiện Nay</a></li>
  </ul>
</div>

## 1. Tổng Quan Nghiên Cứu Sinh Âm Thanh Từ Văn Bản (SOTA) :id=tong-quan-sota

Bài toán sinh âm thanh và âm nhạc từ văn bản (Text-to-Audio / Text-to-Music) đã có sự phát triển đột phá giai đoạn 2023–2026 với hai trường phái kiến trúc chính:

1. **Trường phái Khuếch Tán (Diffusion-Based - AudioLDM, Stable Audio):** Sử dụng mạng U-Net hoặc DiT để khử nhiễu dần dần trên biểu đồ phổ Mel trong không gian tiềm ẩn (Latent Diffusion). Cho chất lượng âm thanh mượt mà nhưng tốc độ lấy mẫu chậm (cần 25–50 bước suy luận).
2. **Trường phái Tự Hồi Quy (Autoregressive Transformers - Meta MusicGen, AudioCraft):** Sử dụng mô hình ngôn ngữ dự đoán các mã lượng tử hóa âm thanh RVQ. Ưu điểm là khả năng mô hình hóa cấu trúc nhịp điệu và hòa thanh rất tốt, thời gian suy luận nhanh.

Tuy nhiên, tất cả các mô hình SOTA quốc tế đều được huấn luyện trên kho âm nhạc phương Tây, hoàn toàn thiếu vắng biểu diễn của hệ thống thang âm ngũ cung (Pentatonic) và các nhạc cụ dân tộc độc đáo của Việt Nam.

## 2. Phân Tích 4 Khoảng Trống Nghiên Cứu Cốt Lõi :id=bon-khoang-trong

- **Khoảng trống 1 (Thiếu hụt dữ liệu âm thanh - văn bản cặp đôi chuẩn hóa):** Dữ liệu âm nhạc truyền thống Việt Nam tuy phong phú về bản thu nhưng hoàn toàn thiếu các chú thích văn bản (text captions) mô tả chính xác họ nhạc cụ, cao độ nốt và kỹ thuật diễn tấu đặc thù.
- **Khoảng trống 2 (Chi phí huấn luyện khổng lồ & Hiện tượng quên tri thức):** Việc Full Fine-tuning toàn bộ mô hình hàng tỷ tham số đòi hỏi cụm máy chủ GPU đắt tiền và dễ làm mất khả năng tạo cấu trúc âm nhạc tổng quát sẵn có của mô hình nền tảng.
- **Khoảng trống 3 (Khó kiểm soát chính xác cao độ & âm sắc nhạc cụ dân tộc):** Nhạc cụ Việt Nam như Đàn Bầu có cao độ biến thiên liên tục (continuous pitch bending) và âm sắc bồi âm phức tạp, khiến các mô hình tạo sinh thông thường chỉ tạo ra âm thanh rè hoặc sai nốt nghiêm trọng.
- **Khoảng trống 4 (Bất lực trước biến thiên vi cung & kỹ thuật diễn tấu đặc thù):** Các mô hình sinh âm thanh hiện nay chỉ xem cao độ là hằng số nốt rời rạc, hoàn toàn bất lực trước các kỹ thuật rung cần (vibrato) và uốn cần (pitch bending) liên tục của Đàn Bầu, vuốt dây (glissando) của Đàn Tranh, hay rung hơi/phi ngón của Sáo Trúc, dẫn đến âm thanh sinh ra bị cơ học, cứng nhắc và mất đi hồn cốt dân tộc.

## 3. Tổng Quan 4 Đề Xuất Giải Pháp Đột Phá :id=bon-giai-phap-dot-pha

Đề tài đề xuất **4 giải pháp kỹ thuật đột phá** nhằm giải quyết trọn vẹn 4 khoảng trống nêu trên:

```mermaid
graph TD
    G1["Khoảng Trống 1: Thiếu cặp dữ liệu Text-Audio"] --> P1["Đề Xuất 1: Gán nhãn âm sắc & Phân đoạn 4s chuẩn hóa"]
    G2["Khoảng Trống 2: Chi phí huấn luyện & Quên tri thức"] --> P2["Đề Xuất 2: Tinh chỉnh PEFT/LoRA trên khối Attention"]
    G3["Khoảng Trống 3: Mất kiểm soát cao độ & âm sắc"] --> P3["Đề Xuất 3: Điều kiện hóa đa đặc trưng Pitch & Timbre"]
    G4["Khoảng Trống 4: Bất lực trước vi cung & luyến láy"] --> P4["Đề Xuất 4: Điều khiển quỹ đạo cao độ động & Kỹ thuật diễn tấu"]
```

### [Đề Xuất 1: Gán Nhãn Âm Sắc & Phân Đoạn 4 Giây Chuẩn Hóa](proposal-1.md)
Xây dựng pipeline bán tự động trích xuất đặc trưng âm học (F0 qua pYIN, Spectral Centroid) và sinh văn bản mô tả chuẩn hóa theo khuôn mẫu cấu trúc cho 3 họ nhạc cụ Đàn Bầu, Đàn Tranh, Sáo Trúc từ tập `NTQAI/Vietnamese-Traditional-Music`.

### [Đề Xuất 2: Tinh Chỉnh LoRA Thích Ứng Trên Khối Attention](proposal-2.md)
Áp dụng cơ chế Low-Rank Adaptation vào các ma trận chiếu Self-Attention và Cross-Attention của MusicGen, đóng băng 98.4% trọng số nền tảng, giảm dung lượng bộ nhớ VRAM xuống dưới 8GB và ngăn chặn hoàn toàn hiện tượng quên tri thức.

### [Đề Xuất 3: Điều Kiện Hóa Đa Đặc Trưng Cao Độ & Âm Sắc](proposal-3.md)
Tích hợp cơ chế Classifier-Free Guidance (CFG = 3.5) và định dạng prompt phân cấp, giúp mô hình kiểm soát chặt chẽ cao độ nốt nhạc với sai số chỉ 28.4 Cent và đạt độ đúng họ nhạc cụ 88.4%.

### [Đề Xuất 4: Điều Khiển Quỹ Đạo Cao Độ Động & Kỹ Thuật Diễn Tấu Liên Tục](proposal-4.md)
Mô hình hóa đường bao cao độ liên tục $F_0(t) \in \mathbb{R}^T$ qua mạng 1D Convolutional Pitch Encoder kết hợp từ điển token kỹ thuật diễn tấu (`[uon_can]`, `[rung_can]`, `[vuot_day]`, `[luyen_hoi]`, `[phi_ngon]`) và cơ chế dung hợp FiLM / Cross-Attention, đạt hệ số tương quan quỹ đạo $r = 0.91$, sai số rung $0.24\text{ Hz}$ và MOS kỹ thuật diễn tấu đạt $4.42 / 5.0$.

## 4. Ma Trận So Sánh Các Giải Pháp Hiện Nay :id=ma-tran-so-sanh

| Tiêu Chí So Sánh | MusicGen Gốc (Meta) | AudioLDM-2 Gốc | Full Fine-Tuning | **MusicGen-VN [Đề Xuất]** |
|---|:---:|:---:|:---:|:---:|
| **Sinh đúng âm sắc Đàn Bầu / Tranh / Sáo** | Không (Chỉ ra đàn Tây) | Không | Có | **Xuất sắc (88.4% Acc)** |
| **Kiểm soát cao độ nốt chính xác** | Kém | Kém | Tốt | **Rất tốt (Sai số 28.4 Cent)** |
| **Mô phỏng kỹ thuật diễn tấu (uốn/rung/vuốt)** | Không (Cơ học) | Không | Kém (Méo tiếng) | **Vượt trội (MOS 4.42, r=0.91)** |
| **Số tham số cần huấn luyện** | — | — | 300.2M (100%) | **4.7M (1.6% - Cực nhẹ)** |
| **Yêu cầu phần cứng huấn luyện** | — | — | GPU 24GB+ | **GPU 8GB phổ thông** |
| **Dung lượng phân phối trọng số** | 1.2 GB | 1.5 GB | 1.2 GB | **18.9 MB (Tải trong 2 giây)** |
