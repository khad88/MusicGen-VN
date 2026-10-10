# Đề Cương Chi Tiết Đồ Án Tốt Nghiệp Đại Học (Chuẩn Học Viện PTIT)

## THÔNG TIN CHUNG

- **Tên đề tài tiếng Việt:** Nghiên cứu, đánh giá và xây dựng mô hình học sâu sinh âm thanh nhạc cụ dân tộc Việt Nam từ văn bản mô tả sử dụng kỹ thuật tinh chỉnh thích ứng hiệu quả tham số (PEFT/LoRA)
- **Tên đề tài tiếng Anh:** Research, Evaluation and Construction of Deep Learning Model for Generating Vietnamese Traditional Musical Instrument Audio from Text Descriptions using Parameter-Efficient Fine-Tuning (PEFT/LoRA)
- **Hệ thống phát triển:** MusicGen-VN Studio
- **Ngành đào tạo:** Công nghệ Thông tin
- **Chuyên ngành:** Trí tuệ Nhân tạo / Khoa học Dữ liệu
- **Cơ sở đào tạo:** Học viện Công nghệ Bưu chính Viễn thông (PTIT), Hà Nội
- **Giảng viên hướng dẫn:** TS. Nguyễn Xuân Đức
- **Nhạc cụ trọng tâm:** Đàn Bầu, Đàn Tranh, Sáo Trúc (Khảo sát từ tập dữ liệu `NTQAI/Vietnamese-Traditional-Music`)

---

## CẤU TRÚC 7 CHƯƠNG HỌC THUẬT

### Phần đầu (Front Matter)
- Trang bìa chính & Trang phụ bìa chuẩn Học viện PTIT
- Phiếu giao nhiệm vụ đồ án tốt nghiệp
- Lời cam đoan của sinh viên
- Lời cảm ơn (Ban Giám đốc, Khoa Trí tuệ Nhân tạo, Giảng viên hướng dẫn)
- Tóm tắt đồ án (Tiếng Việt & Tiếng Anh)
- Mục lục, Danh mục hình vẽ, Danh mục bảng biểu
- Danh mục từ viết tắt và thuật ngữ chuyên ngành

---

### Chương 1: Giới Thiệu Đề Tài và Đặt Vấn Đề
- **1.1 Bối cảnh nghiên cứu và Tầm quan trọng thực tiễn:** Nguy cơ mai một của âm nhạc dân tộc cổ truyền Việt Nam; vai trò của công nghệ AI trong bảo tồn và công nghiệp sáng tạo nội dung số.
- **1.2 Thách thức kỹ thuật và Hạn chế của giải pháp truyền thống:** Sự vắng bóng của nhạc cụ dân tộc trong các mô hình AI quốc tế (Meta MusicGen, AudioLDM); hiện tượng chênh phô cao độ và biến dạng âm sắc.
- **1.3 Mục tiêu và Phạm vi giới hạn của đề tài:** Sinh đoạn âm thanh nốt đơn và giai điệu 4 giây cho 3 họ nhạc cụ (Đàn Bầu, Đàn Tranh, Sáo Trúc) điều khiển qua văn bản tự nhiên.
- **1.4 Đối tượng và Phương pháp nghiên cứu:** Đối tượng nghiên cứu (âm sắc, cao độ F0, biểu diễn mã lượng tử RVQ); phương pháp nghiên cứu (mô hình hóa ngôn ngữ cho âm thanh, tinh chỉnh tham số LoRA).
- **1.5 Đóng góp chính của đồ án và Bố cục báo cáo:** Tóm lược 4 đóng góp kỹ thuật cốt lõi và cấu trúc văn bản đồ án.

---

### Chương 2: Cơ Sở Lý Thuyết và Tổng Quan Tình Hình Nghiên Cứu
- **2.1 Cơ sở lý thuyết nền tảng:** Xử lý tín hiệu âm thanh kỹ thuật số, biểu diễn miền thời gian - tần số, Mel-Spectrogram, tần số cơ bản F0 và định luật họa âm.
- **2.2 Mô hình hóa âm thanh bằng học sâu:** Khung mã hóa nén âm thanh thần kinh (EnCodec), lượng tử hóa vector phần dư (Residual Vector Quantization - RVQ) và mô hình Transformer tự hồi quy (Autoregressive Transformer).
- **2.3 Kỹ thuật tinh chỉnh thích ứng hiệu quả tham số (PEFT/LoRA):** Cơ chế Low-Rank Adaptation, phân rã ma trận cập nhật trọng số và tích hợp vào các tầng Attention.
- **2.4 Khảo sát các công trình nghiên cứu hiện đại (SOTA 2023–2026):** Phân tích các mô hình AudioLDM, MusicGen, Stable Audio, AudioCraft.
- **2.5 Phân tích và Nhận diện 4 khoảng trống nghiên cứu (Research Gaps):**
  - *Gap 1:* Thiếu cặp dữ liệu âm thanh - chú thích văn bản phân cấp cho nhạc cụ truyền thống.
  - *Gap 2:* Chi phí tính toán khổng lồ khi Full Fine-tuning và hiện tượng thảm họa quên tri thức (Catastrophic Forgetting).
  - *Gap 3:* Khó khăn trong việc kiểm soát chính xác cao độ nốt (Pitch) và đặc trưng âm sắc bồi âm.
  - *Gap 4:* Bất lực trong việc mô hình hóa biến thiên vi cung (Microtonal) và kỹ thuật diễn tấu liên tục (uốn cần, rung luyến, vuốt dây).
- **2.6 Đánh giá và Lựa chọn Tech Stack:** Meta MusicGen-Small, Hugging Face PEFT, PyTorch, Librosa, Torchaudio, Gradio.

---

### Chương 3: Phân Tích Bài Toán và Thiết Kế Kiến Trúc Hệ Thống
- **3.1 Đặc tả yêu cầu hệ thống:** Yêu cầu chức năng (FR-01 đến FR-06) và phi chức năng (NFR-01 đến NFR-04: độ trễ < 4s, VRAM < 8GB, dung lượng adapter < 50MB).
- **3.2 Thiết kế kiến trúc tổng thể (System Architecture):** Mô hình phân tầng 3 khối (Input Stage, Transformer + LoRA Backbone, EnCodec Neural Decoder).
- **3.3 Sơ đồ luồng dữ liệu chi tiết (Data Flow Diagram - DFD) và Trình tự xử lý (Sequence Diagram):** Luồng di chuyển từ văn bản nhập liệu đến sóng âm thanh 24kHz.
- **3.4 Thiết kế pipeline dữ liệu và Giao thức chống rò rỉ (Piece-Wise Splitting Invariant):** Cắt phân đoạn 4 giây, chuẩn hóa LUFS -16, phân chia tập dữ liệu 80/10/10 theo bản thu nguồn.
- **3.5 Thiết kế hợp đồng câu lệnh điều khiển (Template-based Conditioning):** Cấu trúc ngữ pháp chuẩn hóa kết hợp họ nhạc cụ, cao độ nốt, tần số Hz, âm sắc và kỹ thuật diễn tấu.

---

### Chương 4: Đề Xuất Phương Pháp Nghiên Cứu và Đột Phá Kỹ Thuật
- **4.1 Đề xuất 1: Pipeline gán nhãn âm sắc và phân đoạn 4 giây chuẩn hóa:** Thuật toán pYIN ước lượng F0, trích xuất Spectral Centroid và bộ sinh chú thích có cấu trúc.
- **4.2 Đề xuất 2: Kỹ thuật tinh chỉnh LoRA thích ứng trên khối Attention của MusicGen:** Cơ chế chèn LoRA ($r=16, \alpha=32$) vào cả Self-Attention và Cross-Attention, đóng băng 98.4% trọng số nền tảng.
- **4.3 Đề xuất 3: Cơ chế điều kiện hóa đa đặc trưng cao độ F0 và Classifier-Free Guidance (CFG):** Tích hợp tần số Hz tường minh vào không gian nhúng T5 kết hợp hệ số hướng dẫn $\gamma = 3.5$.
- **4.4 Đề xuất 4: Cơ chế điều khiển quỹ đạo cao độ động và Kỹ thuật diễn tấu liên tục:** Biểu diễn quỹ đạo $F_0(t) \in \mathbb{R}^T$ qua Cubic Spline, mạng 1D Conv Pitch Encoder, token kỹ thuật diễn tấu (`[uon_can]`, `[rung_can]`, `[vuot_day]`, `[luyen_hoi]`, `[phi_ngon]`) và cơ chế dung hợp FiLM / Cross-Attention.
- **4.5 Phân tích tính tối ưu và Độ phức tạp tính toán:** So sánh độ phức tạp tính toán $\mathcal{O}(T)$, hiệu quả tham số của 1D Conv Pitch Encoder và phân tích dung lượng bộ nhớ.

---

### Chương 5: Xây Dựng và Cài Đặt Hệ Thống
- **5.1 Thiết lập môi trường thực nghiệm phần cứng và phần mềm:** Môi trường Python 3.10+, PyTorch 2.2, GPU NVIDIA RTX 3090 / T4.
- **5.2 Cài đặt pipeline tiền xử lý và trích xuất dữ liệu:** Triển khai module lọc nhiễu, phân đoạn 4 giây gối đầu 2 giây và gán nhãn tự động.
- **5.3 Cài đặt kiến trúc MusicGen tích hợp LoRA:** Cấu hình Hugging Face PEFT, cài đặt forward pass có điều kiện văn bản và bảng mã RVQ.
- **5.4 Cài đặt quy trình huấn luyện và tối ưu hóa:** Hàm mục tiêu Cross-Entropy trên 4 tầng mã lượng tử, tối ưu hóa AdamW, Cosine Annealing scheduler với Warmup 200 bước.
- **5.5 Xây dựng ứng dụng Web Studio (MusicGen-VN Studio):** Thiết kế giao diện hai cột trực quan, trình phát âm thanh HTML5 và vẽ đồ thị Mel-Spectrogram bằng Librosa/Matplotlib.

---

### Chương 6: Thực Nghiệm, Đánh Giá và Phân Tích Kết Quả
- **6.1 Giao thức thực nghiệm, Bộ chỉ số đánh giá và Tập dữ liệu kiểm thử:** FAD (Fréchet Audio Distance), Instrument Family Accuracy (Top-1 Acc), Sai số cao độ nốt (Pitch Cent Error), CLAP Score và MOS (Mean Opinion Score).
- **6.2 Kết quả định lượng so sánh với Baseline và các phương pháp đối sánh:** Đối sánh MusicGen gốc (Zero-shot), AudioLDM-2, Full Fine-Tuning và MusicGen-VN (LoRA $r=16$).
- **6.3 Phân tích chi tiết theo từng loại nhạc cụ:** Kết quả định lượng trên Đàn Bầu (86.5% Acc, 32.1 Cent), Đàn Tranh (91.0% Acc, 22.5 Cent), Sáo Trúc (87.8% Acc, 30.6 Cent).
- **6.4 Thực nghiệm loại trừ từng thành phần (Systematic Ablation Studies):** Khảo sát hạng ma trận $r \in \{4, 8, 16, 32, 64\}$, so sánh vị trí gắn LoRA (Self vs. Cross), tác động của hệ số CFG $\gamma \in [1.0, 5.0]$.
- **6.5 Đánh giá quỹ đạo cao độ động và Kỹ thuật diễn tấu (Proposal 4 Validation):** Độ tương quan quỹ đạo $r = 0.91$, sai số rung vibrato $0.24\text{ Hz}$, sai số biên độ uốn nốt $18.2\text{ Cent}$, MOS kỹ thuật diễn tấu đạt $4.42 / 5.0$.
- **6.6 Đánh giá cảm quan thính giác của người nghe (MOS Evaluation) và Hiệu năng suy luận:** Khảo sát 25 người nghe (MOS chung 4.26/5), thời gian sinh 2.8s trên GPU T4 (RTF = 0.70), adapter 18.9MB.

---

### Chương 7: Kết Luận và Hướng Phát Triển
- **7.1 Tổng kết kết quả đạt được:** Hoàn thành trọn vẹn mục tiêu đề tài, xây dựng thành công hệ thống sinh âm thanh nhạc cụ dân tộc chất lượng cao từ văn bản.
- **7.2 Đóng góp khoa học và Ý nghĩa thực tiễn:** Tiên phong ứng dụng LoRA cho âm nhạc truyền thống Việt Nam; tạo ra công cụ mã nguồn mở hữu ích cho bảo tồn văn hóa và sáng tạo nội dung.
- **7.3 Các điểm hạn chế còn tồn đọng:** Giới hạn thời lượng 4 giây, mới tập trung vào nốt đơn và giai điệu ngắn, chưa xử lý hòa tấu phức điệu đa nhạc cụ đồng thời.
- **7.4 Hướng nghiên cứu mở rộng:** Mở rộng lên 8–10 họ nhạc cụ (Đàn Nguyệt, Đàn Nhị, Cồng Chiêng), tăng độ dài lên 10–30 giây, kết hợp điều khiển qua file MIDI và tổng hợp giai điệu dài.

---

### Phần cuối (Back Matter)
- Tài liệu tham khảo (30 nguồn uy tín chuẩn IEEE/APA từ 2023–2026)
- Phụ lục A: Bảng danh mục siêu tham số huấn luyện chi tiết
- Phụ lục B: Bảng đối chiếu tần số nốt nhạc quốc tế và thang âm dân tộc
- Phụ lục C: Hướng dẫn cài đặt và vận hành hệ thống Web Studio
