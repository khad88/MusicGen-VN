# Gemini & Antigravity Assistant Guide: MusicGen-VN

This file defines the project instructions, architectural rules, and operational guidelines for Gemini and Antigravity agents working in the **MusicGen** repository.

---

## 🎵 1. Project Context & Current State

- **Repository:** `MusicGen` (Project Name: **MusicGen-VN**)
- **Thesis Topic:** Nghiên cứu, đánh giá và xây dựng mô hình học sâu sinh âm thanh nhạc cụ dân tộc Việt Nam từ văn bản mô tả sử dụng kỹ thuật tinh chỉnh thích ứng hiệu quả tham số (PEFT/LoRA) *(Research, Evaluation and Construction of Deep Learning Model for Generating Vietnamese Traditional Musical Instrument Audio from Text Descriptions using Parameter-Efficient Fine-Tuning)*.
- **Academic Standard:** Đồ án Tốt nghiệp Đại học ngành Công nghệ Thông tin (Chuyên ngành Trí tuệ Nhân tạo / Khoa học Dữ liệu), Học viện Công nghệ Bưu chính Viễn thông (PTIT).
- **Domain Focus:** Sinh âm thanh và giai điệu ngắn (4 giây) cho 3 họ nhạc cụ truyền thống Việt Nam:
  1. **Đàn Bầu (Monochord):** Nhạc cụ một dây với kỹ thuật bồi âm và uốn cần biến thiên cao độ liên tục (vibrato).
  2. **Đàn Tranh (16-string Zither):** Nhạc cụ dây gảy âm sắc trong trẻo, đanh giòn, kỹ thuật vuốt dây (glissando).
  3. **Sáo Trúc (Bamboo Flute):** Nhạc cụ hơi bộ gỗ âm sắc mộc mạc, tiếng xì hơi tự nhiên và phi ngón.
- **Core Datasets:** `NTQAI/Vietnamese-Traditional-Music` (4.500 đoạn cắt 4s chuẩn 24kHz Mono, -16 LUFS, có nhãn F0 và mô tả phân cấp).
- **Core Architecture:** 
  - Mô hình nền tảng: `facebook/musicgen-small` (300M tham số).
  - Neural Audio Codec: EnCodec 24kHz với 4 tầng lượng tử hóa vector phần dư (RVQ).
  - Tinh chỉnh LoRA Adapter: Hạng ma trận $r = 16$, hệ số co giãn $\alpha = 32$, Dropout $p = 0.05$ gắn trên cả Self-Attention (`q_proj`, `v_proj`) và Cross-Attention (`k_proj`, `v_proj`).
  - Điều khiển định hướng: Classifier-Free Guidance ($\gamma = 3.5$) kết hợp nhúng tần số vật lý F0 (Hz) vào bộ mã hóa T5-base.
  - Bộ gia tốc suy luận: Key-Value Caching (KV-Cache) kết hợp FP16 half-precision đạt $\text{RTF} = 0.70$ trên GPU NVIDIA T4.
- **Empirical Baseline:** Fréchet Audio Distance $\text{FAD} = 4.65$ (vượt trội so với Zero-shot 11.45 và Full FT 4.82), độ đúng họ nhạc cụ đạt $88.4\%$, sai số cao độ $28.4\text{ Cent}$, điểm đánh giá cảm quan MOS đạt $4.26 / 5.0$.

---

## 🛠️ 2. Essential Commands & Workflows

### Environment Setup
```bash
# Using venv
python3 -m venv .venv
source .venv/bin/activate
pip install torch torchaudio transformers peft librosa soundfile pyloudnorm gradio
```

### Documentation Preview (Docsify)
```bash
# Start local docs server on port 3004 (auto-increments if port is busy)
python3 docs/serve.py 3004
# Preview in browser at: http://localhost:3004
```

### Thesis & Paper Artifacts
```bash
# Regenerate graduation thesis docx from markdown source:
/usr/bin/python3 thesis/create_thesis_docx.py
```

### Interactive Web Studio
```bash
# Launch interactive Gradio Web Studio:
python3 src/gui/app.py
```

---

## 📐 3. Architectural Invariants & Rules

1. **Anti-Data-Leakage Splitting (Piece-Wise Invariant):**
   - Mọi phân đoạn 4 giây cắt ra từ cùng một bản thu âm gốc bắt buộc phải nằm trong cùng một tập (Train, Validation hoặc Test). Tuyệt đối không xáo trộn ngẫu nhiên từng phân đoạn giữa các tập để tránh mô hình học thuộc không gian vang của phòng thu gốc.

2. **Standard Audio Signal Constraints:**
   - Định dạng âm thanh chuẩn: WAV PCM 16-bit, đơn âm (Mono), tần số lấy mẫu đúng $24.000\text{ Hz}$.
   - Chuẩn hóa âm lượng tích hợp theo chuẩn phát thanh quốc tế ITU-R BS.1770-4 ở mức $-16.0\text{ LUFS}$ ($\pm 1.0\text{ LUFS}$).
   - Thời lượng đoạn huấn luyện cố định chính xác $4.0\text{ giây}$ (200 bước mã EnCodec ở tần số khung $50\text{ Hz}$).

3. **Parameter-Efficient Freezing Invariant:**
   - Luôn đóng băng $98.4\%$ trọng số gốc của mô hình MusicGen-Small khi huấn luyện. Chỉ tính toán gradient cho ma trận LoRA $\mathbf{A}, \mathbf{B}$ với kích thước file trọng số xuất xưởng không vượt quá $50\text{ MB}$ (thực tế $18.9\text{ MB}$).

4. **Tri-Pillar Separation (Không Nhúng Khung Đồ Án Vào Docsify):**
   - Docsify (`docs/`) chỉ phục vụ tài liệu kỹ thuật, kiến trúc hệ thống, pipeline dữ liệu, mô hình và kết quả thực nghiệm.
   - Bản thảo đồ án tốt nghiệp (`khung-do-an.md`, `thesis-outline.md`, `roadmap.md`) được quản lý riêng trong thư mục `thesis/` và biên dịch độc lập sang `Khung_do_an.docx`. Tuyệt đối không đưa khung đồ án vào thanh điều hướng Docsify `_sidebar.md`.

---

## 🔬 4. Research Gaps & Novel Methodology Roadmap

Hệ thống được phát triển bám sát 4 phương pháp đột phá:
1. **Proposal 1: Gán nhãn âm sắc và phân đoạn 4 giây chuẩn hóa:** Pipeline tự động hóa Sound Activity Detection, trích xuất F0 qua thuật toán pYIN, tính toán Spectral Centroid và tự động sinh caption phân cấp.
2. **Proposal 2: Tinh chỉnh thích ứng LoRA trên khối Attention:** Chèn ma trận thích ứng hạng thấp ($r=16, \alpha=32$) vào cả Self-Attention và Cross-Attention, bảo toàn tri thức nền tảng và duy trì VRAM huấn luyện $< 8\text{ GB}$.
3. **Proposal 3: Điều kiện hóa đa đặc trưng F0 và Classifier-Free Guidance (CFG):** Nhúng tần số vật lý Hz vào T5 kết hợp hệ số hướng dẫn $\gamma = 3.5$ trong suy luận tự hồi quy để hạ sai số nốt xuống $28.4\text{ Cent}$.
4. **Proposal 4: Điều khiển quỹ đạo cao độ động và Kỹ thuật diễn tấu liên tục:** Mô hình hóa đường bao $F_0(t)$ liên tục với 1D Conv Pitch Encoder, mã hóa token kỹ thuật diễn tấu (`[uon_can]`, `[rung_can]`, `[vuot_day]`, `[luyen_hoi]`, `[phi_ngon]`) và cơ chế FiLM / Cross-Attention đạt tương quan quỹ đạo $r = 0.91$, sai số rung $0.24\text{ Hz}$, sai số uốn nốt $18.2\text{ Cent}$ và MOS kỹ thuật diễn tấu $4.42 / 5.0$.
