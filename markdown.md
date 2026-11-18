
# PHẦN 1: TỔNG QUAN TOÀN DIỆN VỀ DỰ ÁN `MusicGen-VN`

Dự án của bạn không phải là MusicGen chung chung, mà là **MusicGen-VN** – Đồ án Tốt nghiệp Đại học chuyên ngành AI / Data Science (theo chuẩn Học viện Công nghệ Bưu chính Viễn thông - PTIT, dưới sự định hướng của **TS. Nguyễn Xuân Đức**).

### 1. Tên đề tài & Bài toán cốt lõi
* **Tên đề tài:** *"Nghiên cứu, đánh giá và xây dựng mô hình học sâu sinh âm thanh nhạc cụ dân tộc Việt Nam từ văn bản mô tả sử dụng kỹ thuật tinh chỉnh thích ứng hiệu quả tham số (PEFT/LoRA)"*.
* **Vấn đề giải quyết:** Các mô hình tạo âm thanh lớn của thế giới (Meta MusicGen, AudioLDM, Stable Audio) chỉ được huấn luyện trên nhạc cụ phương Tây. Khi yêu cầu sinh tiếng nhạc cụ Việt Nam (như Đàn Bầu), mô hình chỉ tạo ra âm thanh Guitar điện hoặc Cello.
* **Mục tiêu:** Sinh đoạn âm thanh **4.0 giây chuẩn 24.000 Hz Mono** cho **3 họ nhạc cụ truyền thống tiêu biểu**:
  1. **Đàn Bầu (Monochord):** Nhạc cụ một dây, đặc trưng bởi kỹ thuật gảy bồi âm và uốn cần biến thiên cao độ liên tục (vibrato/glissando).
  2. **Đàn Tranh (16-string Zither):** Dây gảy, âm sắc đanh giòn trong trẻo, kỹ thuật vuốt dây, rung ngón.
  3. **Sáo Trúc (Bamboo Flute):** Bộ hơi, âm sắc mộc mạc, tiếng xì hơi tự nhiên (breathiness) và kỹ thuật phi ngón, luyến hơi.

---

### 2. Kiến trúc & Công nghệ (Tech Stack) quy định trong repo
* **Mô hình nền tảng (Foundation Model):** `facebook/musicgen-small` (300M tham số).
* **Neural Audio Codec:** EnCodec nén âm thanh 24kHz xuống 50Hz (200 bước thời gian cho đoạn 4 giây) với **4 tầng lượng tử hóa vector phần dư (RVQ)**.
* **Cơ chế thích ứng (PEFT/LoRA):**
  * Đóng băng **98.4%** trọng số gốc của MusicGen để tránh thảm họa quên tri thức (Catastrophic Forgetting) và tiết kiệm VRAM.
  * Nhúng ma trận LoRA hạng thấp ($r = 16, \alpha = 32$) vào cả **Self-Attention** (`q_proj`, `v_proj`) và **Cross-Attention** (`k_proj`, `v_proj`).
  * File trọng số LoRA xuất xưởng chỉ khoảng **18.9 MB** (dưới 50 MB), huấn luyện mượt mà trên GPU phổ thông ($\le 8\text{ GB}$ VRAM như RTX 3060 / Colab T4).
* **Điều khiển đa điều kiện (Multi-Conditioning):**
  * Nhúng tần số vật lý $F_0$ (Hz) vào bộ mã hóa văn bản T5-base.
  * Tích hợp **Classifier-Free Guidance ($\gamma = 3.5$)** trong suy luận tự hồi quy để ép mô hình bám sát prompt và hạ sai số cao độ xuống $\le 28.4\text{ Cent}$.
* **Bộ dữ liệu chuẩn:** `NTQAI/Vietnamese-Traditional-Music` (4.500 đoạn cắt 4s, chuẩn hóa âm lượng $-16.0\text{ LUFS}$ theo ITU-R BS.1770-4).

---

### 3. Bốn đề xuất nghiên cứu đột phá (Proposals) trong `docs/`
Trong thư mục `docs/`, hệ thống đã xây dựng sẵn 4 phương pháp nghiên cứu làm điểm tựa học thuật cho đồ án:
1. **Proposal 1 (Data Pipeline):** Tự động phát hiện khoảng lặng (SAD), trích xuất cao độ $F_0$ qua thuật toán pYIN, tính trọng tâm phổ (Spectral Centroid) và sinh caption phân cấp tự động.
2. **Proposal 2 (LoRA Tuning):** Tinh chỉnh thích ứng hai nhánh Self-Attention & Cross-Attention trên MusicGen-Small, giữ chi phí VRAM $< 8\text{ GB}$.
3. **Proposal 3 (F0 & CFG):** Nhúng đặc trưng tần số vật lý và điều hướng suy luận không phân lớp ($\gamma = 3.5$).
4. **Proposal 4 (Pitch Trajectory & Playing Techniques):** Mô hình hóa đường bao cao độ $F_0(t)$ liên tục với 1D Conv Pitch Encoder, xử lý các token kỹ thuật diễn tấu đặc thù: `[uon_can]`, `[rung_can]`, `[vuot_day]`, `[luyen_hoi]`, `[phi_ngon]`.

---

### 4. Hiện trạng thực tế của Repo (Cái đã có vs Cái còn thiếu)
* **Những gì repo ĐÃ CÓ:**
  * Toàn bộ tài liệu kỹ thuật Docsify (`docs/`): Kiến trúc, pipeline dữ liệu, 4 proposals, tiêu chuẩn kỹ thuật.
  * Bản thảo đồ án tốt nghiệp 7 chương đầy đủ trong `thesis/khung-do-an.md` và file Word đã biên dịch `thesis/Khung_do_an.docx` (5.4 MB).
  * Quy tắc bất biến kiến trúc trong `GEMINI.md` (chống rò rỉ dữ liệu phân mảnh - Piece-Wise Invariant, chuẩn âm thanh 24kHz -16 LUFS...).
* **Những gì repo CÒN THIẾU (Cần viết code thực thi):**
  * Chưa có thư mục mã nguồn **`src/`** để triển khai:
    1. Pipeline tải và tiền xử lý dữ liệu từ `NTQAI/Vietnamese-Traditional-Music`.
    2. Script trích xuất F0, chuẩn hóa -16 LUFS, phân đoạn 4 giây.
    3. Mã nguồn huấn luyện LoRA bằng Hugging Face `peft` + `transformers`.
    4. Giao diện Web Studio tương tác bằng Gradio (`src/gui/app.py`).

---

# PHẦN 2: LỘ TRÌNH 8 TUẦN HOÀN THÀNH TRONG THÁNG 12/2026 (CHO 2 NGƯỜI)

Thời gian thực hiện: Từ **13/10/2026** đến **10/12/2026** (~8 tuần).

```mermaid
flowchart TD
    subgraph Phase1 ["Chặng 1 (Tuần 1-2): Setup Môi Trường & Pipeline Dữ Liệu"]
        T1["Tải & Phân đoạn NTQAI Dataset (Bạn A)"]
        T2["Chuẩn hóa -16 LUFS & Trích xuất F0 pYIN (Bạn B)"]
    end
    subgraph Phase2 ["Chặng 2 (Tuần 3-4): Huấn Luyện LoRA Baseline"]
        T3["Cài đặt LoRA r=16 trên MusicGen (Bạn A)"]
        T4["Viết Pipeline Huấn luyện & Checkpointing (Bạn B)"]
    end
    subgraph Phase3 ["Chặng 3 (Tuần 5-6): Tích Hợp F0/CFG & Xây Dựng Web Studio"]
        T5["Tích hợp CFG gamma=3.5 & F0 Embed (Bạn A)"]
        T6["Phát triển Giao diện Gradio Web Studio (Bạn B)"]
    end
    subgraph Phase4 ["Chặng 4 (Tuần 7-8): Đánh Giá Thực Nghiệm & Hoàn Thiện Luận Văn"]
        T7["Đo đạc FAD, Pitch Error & Làm khảo sát MOS (Bạn A)"]
        T8["Cập nhật số liệu vào Khung_do_an.docx & Làm Slide (Bạn B)"]
    end

    Phase1 --> Phase2 --> Phase3 --> Phase4
```

---

### Tuần 1 (13/10 – 19/10): Khởi tạo Môi trường & Khảo sát Dataset
* **Bạn A (Phụ trách Mô hình & Training):**
  * Thiết lập môi trường Python (`torch`, `torchaudio`, `transformers`, `peft`, `librosa`).
  * Tải và chạy thử suy luận mô hình gốc `facebook/musicgen-small` với các prompt tiếng Anh và tiếng Việt để thấy rõ điểm yếu (mô hình không thể sinh đúng tiếng Đàn Bầu / Đàn Tranh). Lưu lại các file âm thanh này làm **Baseline Zero-shot**.
* **Bạn B (Phụ trách Dữ liệu & Xử lý Tín hiệu):**
  * Viết script tải bộ dữ liệu `NTQAI/Vietnamese-Traditional-Music` từ Hugging Face.
  * Phân loại các bản thu âm gốc theo 3 nhạc cụ: Đàn Bầu, Đàn Tranh, Sáo Trúc.
  * Đảm bảo nguyên tắc bất biến: **Piece-Wise Invariant** (tất cả đoạn cắt từ 1 bài gốc phải cùng nằm ở tập Train hoặc Val/Test, không xáo trộn ngẫu nhiên).

### Tuần 2 (20/10 – 26/10): Pipeline Tiền xử lý Âm thanh Chuẩn hóa (Proposal 1)
* **Bạn A:**
  * Xây dựng module tự động sinh Caption phân cấp theo cú pháp chuẩn của đề tài:
    `[Họ nhạc cụ] + [Tên nốt/Cao độ] + [Đặc tính âm sắc] + [Kỹ thuật biểu diễn]`
  * Đóng gói tập dữ liệu thành định dạng Hugging Face `Dataset` hoặc `.arrow` / `.feather`.
* **Bạn B:**
  * Viết script xử lý âm thanh tự động:
    1. Chuyển đổi định dạng về chuẩn: WAV PCM 16-bit, Mono, đúng $24.000\text{ Hz}$.
    2. Chuẩn hóa âm lượng tích hợp $-16.0\text{ LUFS}$ bằng thư viện `pyloudnorm`.
    3. Cắt chính xác các phân đoạn $4.0\text{ giây}$.
    4. Dùng `librosa.pyin` để trích xuất tần số cơ bản $F_0$ cho từng phân đoạn.

### Tuần 3 (27/10 – 02/11): Cài đặt LoRA Adapter trên MusicGen (Proposal 2)
* **Bạn A:**
  * Tích hợp Hugging Face `peft` vào kiến trúc `MusicgenForConditionalGeneration`.
  * Cấu hình LoRA: $r = 16, \alpha = 32$, `lora_dropout = 0.05`.
  * Áp dụng LoRA vào cả `Self-Attention` (`q_proj`, `v_proj`) và `Cross-Attention` (`k_proj`, `v_proj`).
  * Kiểm tra số lượng tham số: Đảm bảo đóng băng $> 98\%$ tham số, chỉ huấn luyện khoảng $1.5 - 2\%$ tham số.
* **Bạn B:**
  * Viết vòng lặp huấn luyện (`Trainer` hoặc PyTorch training loop):
    * Optimizer: AdamW, Learning Rate $= 1 \times 10^{-4}$, Cosine Annealing Scheduler.
    * Gradient Accumulation để giữ batch size hiệu dụng ổn định trên GPU 8GB - 16GB VRAM.
    * Lưu checkpoint tốt nhất theo Validation Loss.

### Tuần 4 (03/11 – 09/11): Huấn luyện Thử nghiệm & Chốt Checkpoint LoRA
* **Bạn A:**
  * Chạy huấn luyện chính thức trên Google Colab Pro / GPU Server (khoảng 30 - 50 epochs).
  * Theo dõi đường cong hàm mất mát (loss curve) để tránh hiện tượng over-fitting.
* **Bạn B:**
  * Viết script suy luận (Inference Pipeline) nhận vào prompt văn bản và checkpoint LoRA adapter, xuất ra file `.wav` 4 giây.
  * Xuất file checkpoint `musicgen_vn_lora.pt` (dung lượng mục tiêu: $\approx 18.9\text{ MB}$).

### Tuần 5 (10/11 – 16/11): Tích hợp Điều khiển Cao độ F0 & CFG (Proposal 3 & 4)
* **Bạn A:**
  * Tích hợp cơ chế **Classifier-Free Guidance ($\gamma = 3.5$)** vào quá trình suy luận tự hồi quy để tăng độ sắc nét của âm sắc.
  * Thử nghiệm nhúng tần số $F_0$ (Hz) trực tiếp vào Text Encoder T5 để kiểm soát cao độ nốt phát ra.
* **Bạn B:**
  * Bắt đầu xây dựng ứng dụng giao diện **Gradio Web Studio** (`src/gui/app.py`):
    * Giao diện nhập prompt tự do.
    * Dropdown chọn nhanh nhạc cụ (Đàn Bầu, Đàn Tranh, Sáo Trúc) và kỹ thuật (uốn cần, vuốt dây, phi ngón).
    * Thanh trượt điều chỉnh CFG Scale ($\gamma$).

### Tuần 6 (17/11 – 23/11): Hoàn thiện Web Studio & Trực quan hóa Phổ âm
* **Bạn A:**
  * Tối ưu hóa tốc độ suy luận: Sử dụng **FP16 Half-Precision** và **KV-Cache** để đạt thời gian thực hiện $\text{RTF} \le 0.7$ (sinh 4s nhạc chỉ mất dưới 3s trên GPU T4).
* **Bạn B:**
  * Hoàn thiện các tính năng hiển thị trên Web Studio:
    * Trình phát âm thanh nhúng (Audio Player).
    * Vẽ biểu đồ phổ sóng âm tần số **Mel-Spectrogram** tức thì sau khi sinh nhạc.
    * Bổ sung kho câu lệnh mẫu (Prompt Presets) cho người dùng thử nghiệm nhanh.

### Tuần 7 (24/11 – 30/11): Đánh giá Thực nghiệm (Benchmark & MOS)
* **Bạn A:**
  * Thực hiện đánh giá định lượng:
    * Tính khoảng cách âm thanh **FAD (Fréchet Audio Distance)** so với tập kiểm thử.
    * Đo sai số cao độ nốt (Pitch Cent Error) và độ chính xác phân loại họ nhạc cụ (Top-1 Accuracy).
* **Bạn B:**
  * Tổ chức khảo sát cảm quan thính giác (**MOS - Mean Opinion Score**):
    * Chuẩn bị form nghe thử 10 mẫu âm thanh sinh ra bởi: (1) Mô hình gốc Zero-shot, (2) Mô hình tinh chỉnh LoRA MusicGen-VN.
    * Gửi cho 15 - 20 người (sinh viên, người yêu âm nhạc dân tộc) chấm điểm thang 1 - 5 về độ tự nhiên và âm sắc.

### Tuần 8 (01/12 – 10/12): Hoàn thiện Báo cáo Word & Chuẩn bị Bảo vệ
* **Bạn A + Bạn B phối hợp:**
  1. Cập nhật các bảng biểu số liệu thực nghiệm thực tế thu được ở Tuần 7 vào tệp [khung-do-an.md](file:///D:/do_an/MusicGen/thesis/khung-do-an.md).
  2. Chạy lại script [create_thesis_docx.py](file:///D:/do_an/MusicGen/thesis/create_thesis_docx.py) để xuất ra file Word [Khung_do_an.docx](file:///D:/do_an/MusicGen/thesis/Khung_do_an.docx) mới nhất đạt chuẩn in ấn của PTIT.
  3. Làm slide thuyết trình bảo vệ đồ án (khoảng 20 - 25 slides bám sát 4 đề xuất nghiên cứu và demo thực tế).
  4. Quay video demo ngắn (2 - 3 phút) thao tác trên Web Studio để chèn vào slide báo cáo.

---