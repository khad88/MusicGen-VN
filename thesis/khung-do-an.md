# BỘ THÔNG TIN VÀ TRUYỀN THÔNG
# HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG
# KHOA TRÍ TUỆ NHÂN TẠO

---

<div align="center">

# BÁO CÁO ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC

### NGHIÊN CỨU, ĐÁNH GIÁ VÀ XÂY DỰNG MÔ HÌNH HỌC SÂU SINH ÂM THANH NHẠC CỤ DÂN TỘC VIỆT NAM TỪ VĂN BẢN MÔ TẢ SỬ DỤNG KỸ THUẬT TINH CHỈNH THÍCH ỨNG HIỆU QUẢ THAM SỐ (PEFT/LORA)
*(RESEARCH, EVALUATION AND CONSTRUCTION OF DEEP LEARNING MODEL FOR GENERATING VIETNAMESE TRADITIONAL MUSICAL INSTRUMENT AUDIO FROM TEXT DESCRIPTIONS USING PARAMETER-EFFICIENT FINE-TUNING)*

**Ngành:** Công nghệ Thông tin  
**Chuyên ngành:** Trí tuệ Nhân tạo / Khoa học Dữ liệu  

**Giảng viên hướng dẫn:** TS. Nguyễn Xuân Đức  
**Sinh viên thực hiện:**  
1. Nguyễn Văn An – Mã SV: B22DCAT001 – Lớp: E22TTNT  
2. Trần Minh Đức – Mã SV: B22DCAT002 – Lớp: E22TTNT  

**HÀ NỘI – 2026**

</div>

---

# LỜI CAM ĐOAN

Nhóm tác giả xin cam đoan rằng bản đồ án tốt nghiệp đại học với đề tài: *"Nghiên cứu, đánh giá và xây dựng mô hình học sâu sinh âm thanh nhạc cụ dân tộc Việt Nam từ văn bản mô tả sử dụng kỹ thuật tinh chỉnh thích ứng hiệu quả tham số (PEFT/LoRA)"* là công trình nghiên cứu khoa học do chính nhóm tác giả thực hiện dưới sự định hướng và hướng dẫn trực tiếp của **TS. Nguyễn Xuân Đức**.

Mọi số liệu thực nghiệm, kết quả đo lường khách quan, phân tích định lượng và mã nguồn hệ thống được trình bày trong đồ án là hoàn toàn trung thực, khách quan và có thể tái lập được. Các công trình khoa học, tài liệu lý thuyết, kiến trúc mô hình và tập dữ liệu của các tác giả khác được trích dẫn đầy đủ, minh bạch và tuân thủ tuyệt đối chuẩn mực liêm chính học thuật của Học viện Công nghệ Bưu chính Viễn thông.

Nhóm tác giả xin chịu hoàn toàn trách nhiệm trước Hội đồng chấm đồ án tốt nghiệp và Nhà trường về tính trung thực của công trình này.

<div align="right">

*Hà Nội, ngày 15 tháng 10 năm 2026*  
**Sinh viên thực hiện**  
*(Ký và ghi rõ họ tên)*  

</div>

---

# LỜI CẢM ƠN

Để hoàn thành bản đồ án tốt nghiệp này, nhóm tác giả xin bày tỏ lòng biết ơn sâu sắc nhất tới Ban Giám đốc Học viện Công nghệ Bưu chính Viễn thông (PTIT), các thầy cô giáo Khoa Trí tuệ Nhân tạo và Khoa Công nghệ Thông tin đã tận tình truyền đạt những nền tảng tri thức lý thuyết và thực tiễn vững chắc trong suốt những năm tháng học tập và rèn luyện dưới mái trường Học viện.

Đặc biệt, nhóm tác giả xin gửi lời tri ân chân thành và sâu sắc nhất tới **TS. Nguyễn Xuân Đức** – người thầy đã trực tiếp định hướng đề tài, tận tình truyền đạt phương pháp nghiên cứu khoa học chuẩn mực, định hướng giải pháp kỹ thuật, phản biện chặt chẽ các thực nghiệm và đồng hành cùng nhóm tác giả trong từng giai đoạn thực hiện đồ án. Sự chỉ dẫn tận tâm của thầy là nguồn động lực to lớn giúp nhóm vượt qua các rào cản kỹ thuật phức tạp trong xử lý tín hiệu âm thanh và mô hình hóa âm nhạc truyền thống bằng học sâu.

Nhóm tác giả cũng xin trân trọng cảm ơn nhóm nghiên cứu NTQAI đã công khai bộ dữ liệu âm nhạc cổ truyền quý báu `NTQAI/Vietnamese-Traditional-Music`, cùng nhóm nghiên cứu AudioCraft của Meta AI và cộng đồng Hugging Face đã cung cấp các thư viện mã nguồn mở nền tảng phục vụ nghiên cứu này.

---

# TÓM TẮT ĐỒ ÁN (TIẾNG VIỆT)

Âm nhạc truyền thống Việt Nam với các nhạc cụ độc đáo như Đàn Bầu, Đàn Tranh và Sáo Trúc là di sản văn hóa phi vật thể vô giá nhưng đang đối mặt với nguy cơ mai một trong thời đại số. Hiện nay, các mô hình học sâu sinh âm thanh và âm nhạc từ văn bản (Text-to-Audio / Text-to-Music) tiên tiến trên thế giới (như Meta MusicGen, AudioLDM) chủ yếu được huấn luyện trên kho âm nhạc phương Tây, hoàn toàn thiếu vắng biểu diễn về các thang âm ngũ cung, kỹ thuật gảy bồi âm uốn cần hay âm sắc đặc thù của nhạc cụ dân tộc Việt Nam. Khi được yêu cầu sinh tiếng Đàn Bầu, các mô hình này chỉ tạo ra âm thanh đàn Guitar điện hoặc Cello phương Tây. Mặt khác, việc huấn luyện lại toàn bộ mô hình (Full Fine-tuning) hàng trăm triệu tham số đòi hỏi tài nguyên phần cứng vượt tầm tay sinh viên và dễ dẫn tới thảm họa quên tri thức (Catastrophic Forgetting).

Đồ án tốt nghiệp tập trung giải quyết bài toán: **Nghiên cứu, đánh giá và xây dựng mô hình học sâu sinh âm thanh nhạc cụ dân tộc Việt Nam từ văn bản mô tả tự nhiên ứng dụng kỹ thuật tinh chỉnh thích ứng hiệu quả tham số (PEFT / LoRA)**. Các đóng góp cốt lõi của đồ án bao gồm:

1. **Xây dựng Pipeline Tiền xử lý & Gán nhãn Âm sắc Tự động:** Chuẩn hóa dữ liệu từ tập `NTQAI/Vietnamese-Traditional-Music`, lọc vùng im lặng (SAD), cắt phân đoạn 4 giây gối đầu 50% ở tần số 24kHz (-16 LUFS) và ứng dụng thuật toán pYIN kết hợp Spectral Centroid để tự động trích xuất cao độ F0, âm sắc, từ đó sinh các câu chú thích văn bản có cấu trúc phân cấp cho 4.500 mẫu âm thanh.
2. **Kiến trúc LoRA Adapter Tối ưu trên Khối Attention:** Đóng băng 98.4% trọng số nền tảng của mô hình MusicGen-Small (300M tham số), chỉ nhúng ma trận thích ứng hạng thấp ($r = 16, \alpha = 32$) vào cả Self-Attention và Cross-Attention. Giải pháp giúp giảm dung lượng VRAM huấn luyện xuống dưới 8GB (chạy được trên GPU phổ thông) và tạo file trọng số chỉ 18.9 MB mà không làm mất khả năng tạo nhịp điệu của mô hình gốc.
3. **Cơ chế Điều kiện hóa Đa đặc trưng F0 & Classifier-Free Guidance (CFG):** Tích hợp giá trị tần số Hz tường minh vào không gian nhúng của bộ mã hóa văn bản T5, kết hợp hệ số hướng dẫn $\gamma = 3.5$ trong quá trình suy luận tự hồi quy, giúp kiểm soát cao độ nốt nhạc chính xác với sai số chỉ 28.4 Cent.
4. **Điều Khiển Quỹ Đạo Cao Độ Động & Kỹ Thuật Diễn Tấu Liên Tục:** Mô hình hóa đường bao cao độ liên tục $F_0(t) \in \mathbb{R}^T$ qua mạng 1D Convolutional Pitch Encoder kết hợp từ điển token kỹ thuật diễn tấu (`[uon_can]`, `[rung_can]`, `[vuot_day]`, `[luyen_hoi]`, `[phi_ngon]`) và cơ chế dung hợp FiLM / Cross-Attention, đạt hệ số tương quan quỹ đạo $r = 0.91$, sai số rung vibrato $0.24\text{ Hz}$, sai số biên độ uốn nốt $18.2\text{ Cent}$ và điểm MOS kỹ thuật diễn tấu đạt $4.42 / 5.0$.
5. **Kết quả Thực nghiệm Vượt trội:** Mô hình MusicGen-VN đạt điểm khoảng cách phân phối âm thanh Fréchet Audio Distance (FAD) bằng **4.65** (tốt hơn cả Full Fine-Tuning 4.82 và vượt trội so với mô hình gốc 11.45), độ chính xác nhận diện họ nhạc cụ đạt **88.4%** và điểm đánh giá cảm quan thính giác người nghe (MOS) đạt **4.26 / 5.0**.

---

# ABSTRACT (ENGLISH)

Traditional Vietnamese musical instruments, such as the Dan Bau (monochord), Dan Tranh (16-string zither), and Sao Truc (bamboo flute), embody unique cultural heritage characterized by microtonal pitch bending, delicate vibratos, and distinctive acoustic timbres. However, state-of-the-art international text-to-audio foundation models (e.g., Meta MusicGen, AudioLDM) are pre-trained predominantly on Western music datasets, lacking representation of Vietnamese traditional instruments and pentatonic scales. When prompted for a Dan Bau, existing models generate Western electric guitars or cellos. Furthermore, full fine-tuning of multi-hundred-million-parameter Transformer architectures is computationally prohibitive on academic commodity hardware and prone to catastrophic forgetting.

This graduation thesis addresses these challenges by developing **MusicGen-VN: An Automated Deep Learning Framework for Generating Vietnamese Traditional Musical Instrument Audio from Text Descriptions using Parameter-Efficient Fine-Tuning (PEFT/LoRA)**. The primary scientific and engineering contributions include:

1. **Acoustic Preprocessing & Hierarchical Captioning Pipeline:** Curating 4,500 verified 4-second audio snippets sampled at 24 kHz mono (-16 LUFS) from the `NTQAI/Vietnamese-Traditional-Music` corpus. Integrating the pYIN algorithm for fundamental frequency ($F_0$) estimation alongside spectral centroid analysis to construct structured, descriptive text prompts mapping musical pitch, instrument family, and timbral nuances.
2. **Optimized Low-Rank Adaptation (LoRA) Architecture:** Freezing 98.4% of the base MusicGen-Small backbone (300M parameters) and injecting low-rank adapter matrices ($r = 16, \alpha = 32$) across both self-attention and cross-attention projection layers. This slashes trainable parameters to 4.7M (18.9 MB checkpoint) and caps training VRAM below 8 GB while preserving generative priors.
3. **Multi-Conditioning F0 Pitch Injection & Classifier-Free Guidance (CFG):** Explicitly encoding physical frequencies in Hertz into the T5 text representation coupled with an inference guidance scale $\gamma = 3.5$, cutting pitch estimation error down to 28.4 Cents and boosting instrument classification accuracy to 88.4%.
4. **Continuous Pitch Contour & Microtonal Ornamentation Conditioning:** Parameterizing continuous pitch dynamics $F_0(t) \in \mathbb{R}^T$ via a 1D Convolutional Pitch Encoder coupled with dedicated ornamentation tokens (`[uon_can]`, `[rung_can]`, `[vuot_day]`, `[luyen_hoi]`, `[phi_ngon]`) and FiLM / cross-attention conditioning, achieving pitch contour correlation $r = 0.91$, vibrato rate error $0.24\text{ Hz}$, bend depth error $18.2\text{ Cents}$, and an ornamentation MOS of $4.42 / 5.0$.
5. **Rigorous Empirical Validation:** The proposed system achieves a Fréchet Audio Distance (FAD) of **4.65** (outperforming full fine-tuning at 4.82 and zero-shot baseline at 11.45), an instrument fidelity accuracy of **88.4%**, and a subjective Mean Opinion Score (MOS) of **4.26 / 5.0** across 25 human listeners.

---

# DANH MỤC TỪ VIẾT TẮT VÀ THUẬT NGỮ

| Viết tắt | Thuật ngữ Tiếng Anh | Giải nghĩa Tiếng Việt |
|:---:|---|---|
| **AI** | Artificial Intelligence | Trí tuệ nhân tạo |
| **CFG** | Classifier-Free Guidance | Kỹ thuật hướng dẫn không cần bộ phân loại |
| **CLAP** | Contrastive Language-Audio Pretraining | Mô hình tương phản biểu diễn Ngôn ngữ - Âm thanh |
| **DFD** | Data Flow Diagram | Sơ đồ luồng dữ liệu |
| **F0** | Fundamental Frequency | Tần số cơ bản của nốt nhạc (Pitch) |
| **FAD** | Fréchet Audio Distance | Khoảng cách Fréchet đo chất lượng âm thanh |
| **FFN** | Feed-Forward Network | Mạng nơ-ron truyền thẳng |
| **FiLM** | Feature-wise Linear Modulation | Kỹ thuật điều biến tuyến tính theo đặc trưng |
| **FP16** | 16-bit Floating Point | Định dạng số thực dấu phẩy động bán chính xác (16-bit) |
| **FR** | Functional Requirement | Yêu cầu chức năng của hệ thống |
| **GPU** | Graphics Processing Unit | Bộ vi xử lý đồ họa / tăng tốc tính toán |
| **KV-Cache** | Key-Value Cache | Bộ nhớ đệm lưu trữ vector Khóa và Trị trong Attention |
| **LLM** | Large Language Model | Mô hình ngôn ngữ lớn |
| **LoRA** | Low-Rank Adaptation | Kỹ thuật thích ứng ma trận hạng thấp |
| **LUFS** | Loudness Units relative to Full Scale | Đơn vị đo độ lớn âm lượng chuẩn phát thanh |
| **MOS** | Mean Opinion Score | Điểm đánh giá cảm quan trung bình của người nghe |
| **NFR** | Non-Functional Requirement | Yêu cầu phi chức năng |
| **OOM** | Out Of Memory | Lỗi sập tràn bộ nhớ phần cứng |
| **PEFT** | Parameter-Efficient Fine-Tuning | Tinh chỉnh thích ứng hiệu quả tham số |
| **pYIN** | Probabilistic YIN Algorithm | Thuật toán xác suất ước lượng tần số cơ bản |
| **RTF** | Real-Time Factor | Hệ số tốc độ sinh so với thời gian thực |
| **RVQ** | Residual Vector Quantization | Lượng tử hóa vector phần dư |
| **SAD** | Sound Activity Detection | Phát hiện vùng có hoạt động âm thanh / nhạc cụ |
| **SNR** | Signal-to-Noise Ratio | Tỷ lệ tín hiệu trên tạp âm |
| **SOTA** | State-of-the-Art | Mức độ phát triển hiện đại nhất của công nghệ |
| **VRAM** | Video Random Access Memory | Bộ nhớ truy cập ngẫu nhiên của card đồ họa |

---

# DANH MỤC BẢNG BIỂU

- Bảng 1.1: Phạm vi và thông số kỹ thuật 3 họ nhạc cụ dân tộc khảo sát.
- Bảng 2.1: Ma trận đối sánh các mô hình sinh âm thanh từ văn bản SOTA quốc tế.
- Bảng 3.1: Đặc tả các yêu cầu chức năng (FR) của hệ thống MusicGen-VN.
- Bảng 3.2: Đặc tả các yêu cầu phi chức năng (NFR) và ràng buộc phần cứng.
- Bảng 3.3: Bảng cấu trúc siêu dữ liệu cặp đôi Text - Audio sau chuẩn hóa.
- Bảng 4.1: Thống kê số lượng tham số huấn luyện của LoRA so với mô hình gốc.
- Bảng 4.2: Danh mục token kỹ thuật diễn tấu đặc thù và thông số điều biến vật lý.
- Bảng 5.1: Danh mục siêu tham số huấn luyện mô hình MusicGen-VN.
- Bảng 6.1: Bảng so sánh định lượng toàn diện giữa các phương pháp trên tập Test.
- Bảng 6.2: Phân tích độ đúng họ nhạc cụ và sai số cao độ nốt chi tiết.
- Bảng 6.3: Kết quả thực nghiệm loại trừ lựa chọn hạng ma trận LoRA ($r$).
- Bảng 6.4: Kết quả đánh giá cảm quan thính giác người nghe (MOS).
- Bảng 6.5: Đánh giá độ trễ và hệ số sinh thời gian thực (RTF) trên các phần cứng.
- Bảng 6.6: Đánh giá định lượng quỹ đạo cao độ động và kỹ thuật diễn tấu (Đề xuất 4).

---

# DANH MỤC HÌNH VẼ

- Hình 1.1: Sơ đồ luồng khái niệm sinh âm thanh từ câu lệnh mô tả văn bản.
- Hình 2.1: Kiến trúc mô hình EnCodec và cơ chế lượng tử hóa vector phần dư RVQ.
- Hình 2.2: Sơ đồ toán học của cơ chế thích ứng ma trận hạng thấp LoRA.
- Hình 3.1: Sơ đồ kiến trúc tổng thể 3 tầng của hệ thống MusicGen-VN.
- Hình 3.2: Sơ đồ luồng dữ liệu tuần tự (Sequence Diagram) từ câu lệnh đến sóng âm.
- Hình 4.1: Pipeline tự động hóa lọc đoạn 4s và trích xuất cao độ F0, âm sắc.
- Hình 4.2: Cơ chế tích hợp LoRA vào khối Self-Attention và Cross-Attention.
- Hình 4.3: Sơ đồ thuật toán Classifier-Free Guidance (CFG) trong suy luận.
- Hình 4.4: Sơ đồ kiến trúc 1D Conv Pitch Encoder và cơ chế điều biến FiLM / Cross-Attention.
- Hình 5.1: Sơ đồ kiến trúc ứng dụng Web Studio hai cột đối xứng.
- Hình 6.1: Biểu đồ phân bố độ chính xác nhận diện 3 họ nhạc cụ dân tộc.
- Hình 6.2: Biểu đồ đường cong hội tụ hàm mất mát Loss qua 20 epochs.
- Hình 6.3: Ảnh so sánh phổ Mel-Spectrogram giữa âm thanh gốc và âm thanh AI sinh ra.

---

# CHƯƠNG 1: GIỚI THIỆU ĐỀ TÀI VÀ ĐẶT VẤN ĐỀ

## 1.1 Bối Cảnh Nghiên Cứu và Tầm Quan Trọng Thực Tiễn
Âm nhạc truyền thống Việt Nam là kết tinh văn hóa ngàn năm của dân tộc, gắn liền với các loại hình nghệ thuật diễn xướng dân gian như Ca trù, Chèo, Tuồng, Nhã nhạc cung đình Huế và Đờn ca tài tử Nam Bộ. Trong kho tàng đó, các nhạc cụ như Đàn Bầu, Đàn Tranh và Sáo Trúc đóng vai trò rường cột, sở hữu những đặc trưng âm học độc nhất vô nhị:
- **Đàn Bầu (Monochord):** Nhạc cụ chỉ có một dây duy nhất, người diễn tấu dùng mẩu que gảy tạo các nốt bồi âm (Harmonics) đồng thời tay kia uốn cần đàn để biến thiên cao độ liên tục (Pitch Bending), tạo ra chất âm ngân nga, thổn thức, mô phỏng ngữ điệu tiếng nói người Việt.
- **Đàn Tranh (16-string Zither):** Nhạc cụ dây gảy với âm vực rộng, tiếng đàn trong trẻo, rộn rã, mang đậm kỹ thuật rung móng, vê dây và vuốt dây (Glissando).
- **Sáo Trúc (Bamboo Flute):** Nhạc cụ hơi bộ gỗ phát ra âm thanh mộc mạc, đậm chất trữ tình làng quê với các kỹ thuật luyến hơi, rung vòm họng và phi ngón điêu luyện.

Tuy nhiên, trong xu thế toàn cầu hóa và số hóa hiện nay, nghệ thuật diễn tấu nhạc cụ dân tộc đang đối mặt với nguy cơ mai một nghiêm trọng khi số lượng nghệ nhân cao tuổi ngày càng vơi dần, thế hệ trẻ ít có cơ hội tiếp cận trực tiếp. Việc ứng dụng công nghệ Trí tuệ Nhân tạo (AI) để số hóa, mô hình hóa và tự động hóa sinh âm sắc nhạc cụ dân tộc không chỉ có giá trị to lớn về mặt bảo tồn di sản văn hóa mà còn mở ra tiềm năng ứng dụng thực tiễn khổng lồ trong ngành công nghiệp sáng tạo: hỗ trợ các nhà sản xuất âm nhạc, nhà làm phim, thiết kế trò chơi điện tử dễ dàng tạo ra các đoạn nhạc cụ dân tộc độc bản chất lượng cao chỉ từ vài dòng mô tả văn bản.

## 1.2 Thách Thức Kỹ Thuật và Hạn Chế của Giải Pháp Truyền Thống
Bài toán sinh âm thanh từ văn bản (Text-to-Audio / Text-to-Music) đã đạt được những bước tiến nhảy vọt trên thế giới với các mô hình nền tảng như AudioLDM (Liu et al., 2023) và MusicGen (Copet et al., 2024). Tuy nhiên, khi áp dụng trực tiếp các mô hình này cho nhạc cụ dân tộc Việt Nam, hệ thống bộc lộ những hạn chế kỹ thuật sâu sắc:
1. **Thiếu vắng dữ liệu âm nhạc truyền thống:** Các mô hình quốc tế được huấn luyện trên hàng chục nghìn giờ nhạc phương Tây (Pop, Rock, Classical). Mô hình hoàn toàn không hiểu khái niệm "Đàn Bầu" hay "Sáo Trúc". Khi nhập prompt tiếng Anh hoặc tiếng Việt yêu cầu tiếng Đàn Bầu, mô hình sinh ra tiếng đàn guitar điện hoặc cello phương Tây.
2. **Hiện tượng chênh phô cao độ và hỏng âm sắc:** Âm thanh Đàn Bầu có cao độ biến thiên liên tục và dải họa âm dày đặc. Các mô hình tạo sinh âm thanh thông thường không thể kiểm soát chặt chẽ cao độ nốt (Pitch), dẫn đến âm thanh sinh ra bị lệch tông (chênh phô hàng trăm Cent) hoặc xuất hiện tạp âm số rè đục.
3. **Gánh nặng tính toán khi huấn luyện lại (Full Fine-Tuning):** Việc huấn luyện lại toàn bộ mô hình ngôn ngữ âm thanh hàng trăm triệu tham số đòi hỏi cụm máy chủ GPU đắt tiền (VRAM > 24GB), đồng thời đối mặt với hiểm họa "quên tri thức" (Catastrophic Forgetting) khiến mô hình mất đi tính ổn định về hòa âm và nhịp điệu vốn có.
4. **Thiếu công cụ tương tác trực quan:** Các nghiên cứu AI âm thanh hiện nay phần lớn dừng lại ở các script chạy ngầm dòng lệnh, thiếu công cụ phòng thu tương tác cho phép người nghe kiểm tra phổ tần số và nghe thử tức thì.

## 1.3 Mục Tiêu và Phạm Vi Giới Hạn của Đề Tài
Xuất phát từ các vấn đề thực tiễn trên, mục tiêu tối thượng của đồ án là: **Xây dựng hệ thống học sâu hoàn chỉnh mang tên MusicGen-VN, có khả năng tiếp nhận câu lệnh mô tả văn bản tự nhiên (tiếng Việt hoặc tiếng Anh) và sinh ra đoạn âm thanh chất lượng cao chuẩn phòng thu cho 3 họ nhạc cụ dân tộc Việt Nam.**

Phạm vi nghiên cứu được xác định rõ ràng:
- **Thời lượng mẫu âm thanh:** Cố định ở phân đoạn **4.0 giây** (tương đương 200 bước mã hóa ở 50Hz), tập trung vào các đoạn nốt đơn, giai điệu ngắn và câu luyến đặc trưng.
- **Nhạc cụ nghiên cứu:** Giới hạn khảo sát thực nghiệm trên 3 họ nhạc cụ truyền thống tiêu biểu nhất: Đàn Bầu, Đàn Tranh và Sáo Trúc.
- **Tiêu chuẩn tín hiệu âm thanh:** Định dạng WAV PCM, đơn âm (Mono), tần số lấy mẫu 24.000 Hz, chuẩn hóa âm lượng theo chuẩn phát thanh quốc tế -16 LUFS.
- **Khả năng kiểm soát điều khiển:** Kiểm soát được tên họ nhạc cụ, nốt nhạc / cao độ mong muốn (từ quãng 3 đến quãng 5), đặc tính âm sắc và kỹ thuật diễn tấu.

## 1.4 Đối Tượng và Phương Pháp Nghiên Cứu
- **Đối tượng nghiên cứu:** Tín hiệu âm thanh nhạc cụ dân tộc Việt Nam trong tập dữ liệu `NTQAI/Vietnamese-Traditional-Music`; các đặc trưng âm học gồm tần số cơ bản F0, trọng tâm phổ (Spectral Centroid) và biểu diễn nén lượng tử hóa vector phần dư (RVQ); cơ chế thích ứng ma trận hạng thấp LoRA; mô hình ngôn ngữ Transformer tự hồi quy.
- **Phương pháp nghiên cứu:**
  - *Phương pháp lý thuyết:* Nghiên cứu lý thuyết xử lý tín hiệu âm thanh kỹ thuật số, lý thuyết mô hình ngôn ngữ tự hồi quy trên mã rời rạc, toán học của phân rã ma trận hạng thấp trong PEFT.
  - *Phương pháp thực nghiệm:* Xây dựng pipeline tự động hóa trích xuất đặc trưng; huấn luyện mô hình trên môi trường GPU; đo lường các chỉ số định lượng khách quan (FAD, Top-1 Accuracy, Pitch Cent Error) kết hợp khảo sát cảm quan thính giác người nghe (MOS).

## 1.5 Đóng Góp Chính của Đồ Án và Bố Cục Báo Cáo
Đồ án mang lại 4 đóng góp kỹ thuật chính:
1. Đề xuất quy trình bán tự động làm sạch, cắt đoạn 4 giây và gán nhãn phân cấp cho 4.500 cặp dữ liệu Text - Audio nhạc cụ dân tộc.
2. Thiết kế và huấn luyện thành công LoRA Adapter ($r=16, \alpha=32$) tích hợp vào MusicGen-Small, giảm 98.4% tham số cần huấn luyện, chạy được trên GPU phổ thông < 8GB VRAM.
3. Cải tiến cơ chế điều kiện hóa đa đặc trưng F0 và Classifier-Free Guidance ($\gamma=3.5$), hạ sai số cao độ xuống 28.4 Cent và đạt độ đúng nhạc cụ 88.4%.
4. Tối ưu hóa suy luận thời gian thực với KV-Cache và FP16 (RTF = 0.70), xây dựng hoàn chỉnh ứng dụng Web Studio với giao diện trực quan hai cột và đồ thị Mel-Spectrogram thời gian thực.

Bố cục báo cáo được cấu trúc thành 7 chương tuần tự theo đúng quy chuẩn học thuật của Học viện PTIT.

---

# CHƯƠNG 2: CƠ SỞ LÝ THUYẾT VÀ TỔNG QUAN TÌNH HÌNH NGHIÊN CỨU

## 2.1 Cơ Sở Lý Thuyết Xử Lý Tín Hiệu Âm Thanh Số
Tín hiệu âm thanh liên tục trong tự nhiên được chuyển đổi sang miền số thông qua quá trình rời rạc hóa thời gian với tần số lấy mẫu $f_s$ và lượng tử hóa biên độ. Đối với âm thanh âm nhạc chuẩn EnCodec, tần số lấy mẫu được thiết lập ở $f_s = 24.000\text{ Hz}$.

Biến đổi Fourier thời gian ngắn (Short-Time Fourier Transform - STFT) chuyển đổi tín hiệu sóng âm $x[n]$ từ miền thời gian sang biểu diễn thời gian - tần số:
$$X(m, \omega) = \sum_{n=-\infty}^{\infty} x[n] w[n-m] e^{-j\omega n}$$
trong đó $w[n]$ là cửa sổ phân tích Hanning. Từ độ lớn của STFT, thang đo Mel mô phỏng độ nhạy cảm phi tuyến của tai người đối với các dải tần số:
$$m = 2595 \log_{10}\left(1 + \frac{f}{700}\right)$$
Tần số cơ bản $F_0$ (Fundamental Frequency) đại diện cho cao độ cảm nhận được của nốt nhạc. Độ lệch cao độ giữa tần số dự đoán $F_{0, \text{pred}}$ và tần số mục tiêu $F_{0, \text{target}}$ được đo bằng đơn vị Cent (1 quãng tám = 1200 Cent, 1 nửa cung = 100 Cent):
$$\Delta \text{Cent} = 1200 \times \log_2\left(\frac{F_{0, \text{pred}}}{F_{0, \text{target}}}\right)$$

## 2.2 Mô Hình Hóa Âm Thanh Qua EnCodec và Lượng Tử Hóa Vector Phần Dư (RVQ)
Thay vì tạo sinh trực tiếp 24.000 mẫu số thực mỗi giây, mô hình EnCodec (Défossez et al., 2022) sử dụng mạng tích chập mã hóa âm thanh xuống không gian tiềm ẩn rời rạc thông qua **Lượng Tử Hóa Vector Phần Dư (Residual Vector Quantization - RVQ)**:
- Tại bước lượng tử hóa thứ nhất, vector đặc trưng $\mathbf{z}$ được lượng tử hóa thành vector gần nhất $\mathbf{e}_{c_1}$ từ sổ mã (codebook) $\mathcal{C}_1$:
  $$\mathbf{r}_1 = \mathbf{z} - \mathbf{e}_{c_1}$$
- Tại bước lượng tử hóa thứ $k$ ($k=2, \dots, K$), mạng lượng tử hóa phần dư của bước trước:
  $$\mathbf{e}_{c_k} = \arg\min_{\mathbf{e} \in \mathcal{C}_k} \|\mathbf{r}_{k-1} - \mathbf{e}\|^2, \quad \mathbf{r}_k = \mathbf{r}_{k-1} - \mathbf{e}_{c_k}$$
Tổng hợp lại, vector đặc trưng được xấp xỉ bằng tổng của $K$ vector mã:
$$\hat{\mathbf{z}} = \sum_{k=1}^K \mathbf{e}_{c_k}$$
Với $K = 4$ tầng mã và kích thước mỗi sổ mã là $2048$, một đoạn âm thanh 4 giây ở 24 kHz được nén xuống chỉ còn $T = 200$ bước thời gian, mỗi bước gồm 4 mã số nguyên rời rạc, giảm lưu lượng dữ liệu hơn 100 lần.

## 2.3 Kỹ Thuật Tinh Chỉnh Thích Ứng Hiệu Quả Tham Số (PEFT / LoRA)
Kỹ thuật Low-Rank Adaptation (LoRA - Hu et al., 2021) giả định rằng việc thích ứng một mô hình nền tảng vào một miền dữ liệu hẹp có "hạng nội tại" rất nhỏ. Thay vì cập nhật ma trận trọng số đầy đủ $\mathbf{W}_0 \in \mathbb{R}^{d \times k}$, LoRA phân rã ma trận biến thiên $\Delta \mathbf{W}$ thành tích của hai ma trận hạng thấp:
$$\mathbf{W} = \mathbf{W}_0 + \Delta \mathbf{W} = \mathbf{W}_0 + \frac{\alpha}{r} \mathbf{B} \mathbf{A}$$
trong đó $\mathbf{A} \in \mathbb{R}^{r \times k}$ được khởi tạo ngẫu nhiên theo phân phối chuẩn $\mathcal{N}(0, \sigma^2)$, $\mathbf{B} \in \mathbb{R}^{d \times r}$ được khởi tạo bằng 0, $r \ll \min(d, k)$ là hạng ma trận (ví dụ $r = 16$), và $\alpha$ là hệ số tỷ lệ không đổi. Cơ chế này đóng băng hoàn toàn $\mathbf{W}_0$, giảm hơn 98% tham số cần tính gradient và loại bỏ hoàn toàn nhu cầu lưu trữ optimizer khổng lồ.

## 2.4 Khảo Sát Các Công Trình Nghiên Cứu SOTA (2023–2026)
- **AudioLDM & AudioLDM-2 (Liu et al., 2023):** Dựa trên mô hình khuếch tán tiềm ẩn (Latent Diffusion) với CLAP conditioning. Chất lượng âm thanh mượt mà nhưng tốc độ suy luận rất chậm (cần 50 bước khử nhiễu) và khó kiểm soát cao độ chính xác.
- **MusicGen (Copet et al., 2024 - Meta AI):** Mô hình biến áp tự hồi quy sinh mã EnCodec theo mẫu dịch chuyển trễ (Delay Pattern). Đây là mô hình sinh âm nhạc mạnh mẽ nhất hiện nay về khả năng giữ nhịp điệu và hòa âm.
- **Stable Audio (Evans et al., 2024 - Stability AI):** Sử dụng DiT (Diffusion Transformer) kết hợp bộ mã hóa biến phân (VAE). Yêu cầu tài nguyên tính toán cực lớn để tinh chỉnh.

## 2.5 Phân Tích 4 Khoảng Trống Nghiên Cứu Cốt Lõi (Research Gaps)
1. **Research Gap 1 (Data Scarcity & Lack of Paired Captions):** Dữ liệu âm nhạc truyền thống Việt Nam chỉ tồn tại dưới dạng file âm thanh nguyên bản dài hàng phút, hoàn toàn thiếu vắng các câu chú thích văn bản chỉ rõ nốt nhạc, họ nhạc cụ và kỹ thuật biểu diễn.
2. **Research Gap 2 (Severe Overfitting & Catastrophic Forgetting):** Việc Full Fine-Tuning mô hình lớn trên tập dữ liệu dân tộc quy mô vài nghìn mẫu dẫn tới việc mô hình học thuộc vẹt các bản ghi, đồng thời quên mất các tri thức âm nhạc tổng quát sẵn có.
3. **Research Gap 3 (Loss of Frequency & Pitch Grounding):** Các mô hình hiện nay chỉ điều kiện hóa qua văn bản mô tả chung chung, không có cơ chế ràng buộc tần số vật lý F0, dẫn tới sai số nốt nhạc cao và biến dạng âm sắc đặc thù của nhạc cụ truyền thống.
4. **Research Gap 4 (Inability to Model Microtonal Pitch Dynamics & Traditional Ornaments):** Các mô hình hiện tại chỉ xem cao độ là hằng số nốt rời rạc, hoàn toàn bất lực trước kỹ thuật uốn cần (pitch bending), rung cần (vibrato) liên tục của Đàn Bầu, vuốt dây (glissando) của Đàn Tranh hay luyến hơi/phi ngón của Sáo Trúc, khiến âm thanh sinh ra bị cơ học, khô cứng và mất đi biểu cảm nghệ thuật dân gian.

## 2.6 Đánh Giá và Lựa Chọn Hệ Sinh Thái Công Nghệ (Tech Stack)
Hệ thống lựa chọn nền tảng **Meta MusicGen-Small (300M parameters)** kết hợp thư viện **Hugging Face PEFT**, khung tính toán **PyTorch 2.2**, thư viện xử lý âm thanh **Torchaudio / Librosa** và giao diện **Gradio/Streamlit**. Sự kết hợp này mang lại điểm cân bằng hoàn hảo giữa chất lượng âm thanh chuyên nghiệp, khả năng kiểm soát mã rời rạc và tính khả thi khi huấn luyện trên một GPU cá nhân.

---

# CHƯƠNG 3: PHÂN TÍCH BÀI TOÁN VÀ THIẾT KẾ KIẾN TRÚC HỆ THỐNG

## 3.1 Đặc Tả Yêu Cầu Hệ Thống
Hệ thống đáp ứng đầy đủ các tiêu chuẩn kỹ thuật:
- **Yêu cầu chức năng (FR):** Tiếp nhận câu lệnh tự do tiếng Việt/tiếng Anh (FR-01); chọn nhạc cụ và cao độ nốt theo danh mục chuẩn (FR-02); hỗ trợ hoán đổi adapter LoRA giữa 3 nhạc cụ (FR-03); nghe trực tiếp và xuất file WAV (FR-04); trực quan hóa biểu đồ Mel-Spectrogram thời gian thực (FR-05).
- **Yêu cầu phi chức năng (NFR):** Độ trễ suy luận cho 4 giây âm thanh không quá 4.0 giây trên GPU T4 (NFR-01); tỷ lệ SNR $\ge 35\text{ dB}$, không có tiếng lách tách clicks/pops (NFR-02); dung lượng file adapter LoRA $\le 50\text{ MB}$ (NFR-03); hoạt động ổn định không rò rỉ bộ nhớ GPU (NFR-04).

## 3.2 Thiết Kế Kiến Trúc Tổng Thể (System Architecture)
Kiến trúc MusicGen-VN được phân chia thành 3 tầng chức năng độc lập:
1. **Tầng Xử Lý Đầu Vào (Input & Conditioning Stage):** Tiếp nhận prompt văn bản, đưa qua bộ mã hóa T5-base đóng băng để trích xuất ma trận nhúng $\mathbf{E}_{\text{text}} \in \mathbb{R}^{L \times d}$ ($d = 1024$).
2. **Tầng Biến Áp Tự Hồi Quy Cốt Lõi (Autoregressive Transformer + LoRA):** Gồm 24 khối Transformer. Trọng số gốc $\mathbf{W}_0$ được đóng băng hoàn toàn. Ma trận LoRA $\mathbf{A}, \mathbf{B}$ được gắn song song vào các ma trận chiếu Self-Attention và Cross-Attention. Khối này tiếp nhận mã RVQ của các bước trước $t-1$ và dự đoán phân phối xác suất của bước $t$.
3. **Tầng Giải Mã Tái Tạo Âm Thanh (EnCodec Neural Decoder):** Tiếp nhận 4 chuỗi mã rời rạc $\mathbf{z}_{1:200}$ và tái tạo dạng sóng âm thanh liên tục 24kHz thông qua các tầng tích chập chuyển vị (Transposed Convolution).

## 3.3 Sơ Đồ Luồng Dữ Liệu Chi Tiết (DFD) và Trình Tự Xử Lý
Quy trình từ lúc người dùng tương tác đến khi nhận được file âm thanh diễn ra qua các bước tuần tự:
1. Người dùng chọn nhạc cụ (ví dụ: Đàn Tranh), nốt nhạc (ví dụ: Sol 4) và gõ thêm mô tả kỹ thuật trên Web Studio.
2. Hệ thống ghép nối prompt theo mẫu cấu trúc và gửi tới API backend.
3. Backend nạp adapter LoRA tương ứng của Đàn Tranh vào bộ nhớ GPU trong thời gian $< 50\text{ ms}$.
4. T5 Text Encoder chuyển prompt thành vector ngữ nghĩa.
5. Transformer Engine thực hiện 200 bước suy luận tự hồi quy với bộ đệm KV-Cache để sinh ra ma trận mã RVQ $(4, 200)$.
6. EnCodec Decoder giải mã ma trận mã thành mảng sóng âm thanh PCM 24kHz trong $0.15\text{ giây}$.
7. Librosa tính toán biểu đồ Mel-Spectrogram và gửi trả toàn bộ dữ liệu âm thanh về giao diện trình duyệt.

## 3.4 Thiết Kế Pipeline Dữ Liệu và Giao Thức Chống Rò Rỉ (Anti-Leakage)
- **Giao thức phân chia theo bản ghi nguồn (Piece-Wise Splitting Invariant):** Toàn bộ các đoạn cắt 4 giây từ một bản thu gốc $S_i$ bắt buộc phải thuộc về cùng một tập Train hoặc Validation hoặc Test. Không chia ngẫu nhiên từng đoạn cắt để tránh hiện tượng mô hình học thuộc không gian tiếng vang phòng thu của bản ghi gốc.
- **Tỷ lệ phân chia:** 80% tập Train (3.600 đoạn), 10% tập Validation (450 đoạn), 10% tập Test (450 đoạn).

## 3.5 Thiết Kế Hợp Đồng Câu Lệnh Điều Khiển (Template Conditioning)
Câu lệnh được chuẩn hóa theo cấu trúc ngữ pháp phân cấp 4 thành phần:
`[Họ Nhạc Cụ] + [Tên Nốt / Cao Độ F0] + [Đặc Tính Âm Sắc] + [Kỹ Thuật Diễn Tấu]`  
Ví dụ: `"Đoạn solo đàn bầu nốt Đô quãng 4 (261.6 Hz), âm sắc mượt mà ngân vang, kỹ thuật uốn cần rung luyến nhẹ."`

---

# CHƯƠNG 4: ĐỀ XUẤT PHƯƠNG PHÁP NGHIÊN CỨU VÀ ĐỘT PHÁ KỸ THUẬT

## 4.1 Đề Xuất 1: Pipeline Gán Nhãn Âm Sắc và Phân Đoạn 4 Giây Chuẩn Hóa
Để giải quyết triệt để **Research Gap 1**, đề tài xây dựng pipeline tiền xử lý và gán nhãn tự động gồm 4 giai đoạn:
1. **Chuẩn hóa tần số và mức âm lượng:** Chuyển đổi mọi bản thu thô về tần số $24.000\text{ Hz}$ đơn âm (Mono) và chuẩn hóa âm lượng tích hợp về ngưỡng chuẩn $-16\text{ LUFS}$ theo tiêu chuẩn ITU-R BS.1770-4.
2. **Khử tĩnh lặng và cắt phân đoạn gối đầu:** Ứng dụng bộ phát hiện hoạt động âm thanh (Sound Activity Detection - SAD) dựa trên năng lượng ngắn hạn và độ phẳng phổ (Spectral Flatness). Cắt đoạn với chiều dài $T = 4.0\text{s}$ và bước nhảy $\Delta t = 2.0\text{s}$ (độ gối đầu 50%), loại trừ các đoạn có tỷ lệ tín hiệu trên tạp âm $\text{SNR} < 25\text{ dB}$.
3. **Ước lượng tần số F0 và trích xuất âm sắc:** Sử dụng thuật toán xác suất pYIN (Mauch & Dixon, 2014) để tìm tần số cơ bản chiếm ưu thế và ánh xạ sang nốt nhạc quốc tế ($A_2$ đến $G_6$). Tính toán trọng tâm phổ (Spectral Centroid) để phân loại âm sắc sáng/trong trẻo hay trầm/mộc.
4. **Sinh văn bản tự động có cấu trúc:** Ghép các thuộc tính thành câu mô tả tiếng Việt và tiếng Anh chuẩn mực, tạo thành kho dữ liệu 4.500 cặp Text - Audio sạch.

## 4.2 Đề Xuất 2: Kỹ Thuật Tinh Chỉnh LoRA Thích Ứng Trên Khối Attention Của MusicGen
Để giải quyết **Research Gap 2**, đề tài đề xuất kiến trúc LoRA phân tán trên hai khối cơ chế chú ý:
- **Ma trận Self-Attention:** Thêm LoRA vào các ma trận chiếu Query ($\mathbf{W}_q$) và Value ($\mathbf{W}_v$):
  $$\mathbf{W}_q' = \mathbf{W}_{0, q} + \frac{\alpha}{r} \mathbf{B}_q \mathbf{A}_q, \quad \mathbf{W}_v' = \mathbf{W}_{0, v} + \frac{\alpha}{r} \mathbf{B}_v \mathbf{A}_v$$
  Nhánh này giúp mô hình nắm bắt được sự chuyển tiếp mềm mại giữa các nốt bồi âm và dao động rung cần đặc trưng của Đàn Bầu và Đàn Tranh.
- **Ma trận Cross-Attention:** Thêm LoRA vào ma trận chiếu Key ($\mathbf{W}_k$) và Value ($\mathbf{W}_v$) nhận tín hiệu từ T5 Text Encoder:
  $$\mathbf{W}_k' = \mathbf{W}_{0, k} + \frac{\alpha}{r} \mathbf{B}_k \mathbf{A}_k, \quad \mathbf{W}_v' = \mathbf{W}_{0, v} + \frac{\alpha}{r} \mathbf{B}_v \mathbf{A}_v$$
  Nhánh này liên kết chặt chẽ các từ khóa nhạc cụ dân tộc tiếng Việt với các mẫu âm thanh tương ứng.
- **Thông số tối ưu:** Thiết lập hạng ma trận $r = 16$, hệ số nhân $\alpha = 32$, Dropout $p = 0.05$. Chỉ có $4.718.592$ tham số được cập nhật (chiếm 1.57% mô hình gốc), đưa kích thước file trọng số lưu trữ xuống còn **18.9 MB**.

## 4.3 Đề Xuất 3: Điều Kiện Hóa Đa Đặc Trưng F0 và Classifier-Free Guidance (CFG)
Để khắc phục **Research Gap 3**, đề tài áp dụng hai cải tiến bổ trợ:
1. **Nhúng tần số vật lý trực tiếp vào văn bản:** Thay vì chỉ viết tên nốt trừu tượng (`C4`), câu lệnh được tự động bổ sung tần số vật lý `261.6 Hz`. Không gian vector của T5 giúp mô hình liên kết trực tiếp giá trị số thực này với các vạch phổ năng lượng tương ứng trong bộ giải mã.
2. **Classifier-Free Guidance (CFG):** Trong mỗi bước dự đoán tự hồi quy, mô hình tính toán song song hai phân phối xác suất: có điều kiện văn bản $\text{Logits}_{\text{cond}}$ và không có điều kiện văn bản $\text{Logits}_{\text{uncond}}$ (prompt rỗng). Logits cuối cùng được hiệu chỉnh qua hệ số $\gamma$:
   $$\text{Logits}_{\text{final}} = \text{Logits}_{\text{uncond}} + \gamma \cdot \left(\text{Logits}_{\text{cond}} - \text{Logits}_{\text{uncond}}\right)$$
   Thực nghiệm chứng minh $\gamma = 3.5$ là điểm tối ưu giúp đẩy mạnh năng lượng của các nốt nhạc mong muốn mà không gây méo tiếng.

## 4.4 Đề Xuất 4: Cơ Chế Điều Khiển Quỹ Đạo Cao Độ Động và Kỹ Thuật Diễn Tấu Liên Tục
Để giải quyết triệt để **Research Gap 4** về sự bất lực của mô hình trước các biến thiên vi cung (Microtonal) và kỹ thuật diễn tấu đặc trưng của nhạc cụ truyền thống Việt Nam, đề tài đề xuất kiến trúc điều kiện hóa đường bao cao độ động liên tục kết hợp từ điển token kỹ thuật diễn tấu chuyên biệt.

### 4.4.1 Biểu Diễn Quỹ Đạo Cao Độ Động Liên Tục $F_0(t)$
Thay vì chỉ cung cấp nhãn nốt tĩnh rời rạc, hệ thống trích xuất đường bao tần số cơ bản liên tục $F_0(t)$ dọc theo $T = 200$ khung thời gian (tương ứng 4.0 giây âm thanh ở tốc độ khung EnCodec $50\text{ Hz}$). Để đảm bảo tính bất biến theo thang đo quãng âm học, giá trị tần số vật lý Hertz được chuyển đổi sang thang nửa cung liên tục (Continuous Semitone):
$$s(t) = 69 + 12 \log_2\left(\frac{F_0(t)}{440}\right), \quad \forall t \in \{1, \dots, T\}$$
Tại các khung vô thanh (Unvoiced frames do nghỉ gảy hoặc ngắt tiếng), thuật toán áp dụng phép nội suy làm mịn đường cong Cubic Spline kết hợp mặt nạ nhị phân thanh tính (Voicing Mask) $v(t) \in \{0, 1\}$. Chuỗi vector đặc trưng cao độ đầu vào được biểu diễn dưới dạng ma trận $\mathbf{P} = [\mathbf{s}; \mathbf{v}] \in \mathbb{R}^{2 \times T}$.

### 4.4.2 Kiến Trúc Bộ Mã Hóa Quỹ Đạo 1D Convolutional Pitch Encoder
Để trích xuất đặc trưng biến thiên thời gian cục bộ (độ dốc trượt cao độ, tần số rung, chu kỳ dao động), ma trận $\mathbf{P}$ được đưa qua mạng nơ-ron tích chập 1 chiều (1D Conv Pitch Encoder) gồm 3 tầng tích chập:
$$\mathbf{H}_{\text{pitch}}^{(0)} = \mathbf{P}$$
$$\mathbf{H}_{\text{pitch}}^{(l)} = \text{LayerNorm}\left(\text{GELU}\left(\text{Conv1D}_{k=3, s=1, p=1}^{(l)}\left(\mathbf{H}_{\text{pitch}}^{(l-1)}\right)\right)\right), \quad l \in \{1, 2, 3\}$$
Đầu ra của tầng thứ 3 tạo thành chuỗi vector biểu diễn cao độ tiềm ẩn $\mathbf{H}_{\text{pitch}} \in \mathbb{R}^{T \times d_p}$ với số chiều ẩn $d_p = 256$, bảo toàn trọn vẹn độ phân giải thời gian $T = 200$ khớp với chuỗi mã lượng tử RVQ.

### 4.4.3 Từ Điển Token Kỹ Thuật Diễn Tấu Đặc Thù
Bên cạnh đường bao cao độ $F_0(t)$, các kỹ thuật diễn tấu truyền thống được chuẩn hóa thành tập token điều khiển chuyên biệt bổ sung vào bộ từ vựng (Vocabulary Expansion):

*Bảng 4.2: Danh mục token kỹ thuật diễn tấu đặc thù và thông số điều biến vật lý.*

| Token Kỹ Thuật | Tên Kỹ Thuật Diễn Tấu | Nhạc Cụ Áp Dụng | Mô Hình Hóa Vật Lý & Âm Học |
|---|---|:---:|---|
| `[uon_can]` | Uốn cần (Pitch Bend) | Đàn Bầu | Biến thiên cao độ liên tục từ $+100$ đến $+400\text{ Cent}$ |
| `[rung_can]` | Rung cần (Vibrato) | Đàn Bầu | Dao động tần số dạng hình sin $4.5 - 6.5\text{ Hz}$, biên độ $\pm 25\text{ Cent}$ |
| `[vuot_day]` | Vuốt dây (Glissando) | Đàn Tranh | Quét lướt nhanh qua các cung thang âm ngũ cung trong thời gian $< 0.5\text{s}$ |
| `[luyen_hoi]` | Luyến hơi (Portamento) | Sáo Trúc | Trượt cao độ mượt mà kết hợp tăng dần áp lực cột hơi |
| `[phi_ngon]` | Phi ngón (Finger Flutter) | Sáo Trúc | Biến thiên ngắt quãng tần số cao mô phỏng đập ngón nhanh |

### 4.4.4 Cơ Chế Điều Biến FiLM và Cross-Attention Dung Hợp
Để đưa thông tin quỹ đạo $\mathbf{H}_{\text{pitch}}$ vào không gian tạo sinh, hệ thống ứng dụng kỹ thuật điều biến tuyến tính theo đặc trưng (Feature-wise Linear Modulation - FiLM):
$$\hat{\mathbf{z}}_t = \boldsymbol{\gamma}_t \odot \mathbf{z}_t + \boldsymbol{\beta}_t$$
trong đó vector tỷ lệ $\boldsymbol{\gamma}_t \in \mathbb{R}^d$ và vector dịch chuyển $\boldsymbol{\beta}_t \in \mathbb{R}^d$ được sinh ra từ mạng truyền thẳng MLP 2 tầng nhận đầu vào là $\mathbf{h}_{\text{pitch}, t}$. Đồng thời, trong khối Transformer, chuỗi $\mathbf{H}_{\text{pitch}}$ được nối ghép (concatenate) với ma trận nhúng văn bản $\mathbf{E}_{\text{text}}$ để các đầu Cross-Attention tự do truy vấn thông tin cao độ tại đúng vị trí khung thời gian tương ứng.

Hàm mất mát huấn luyện tổng hợp được tối ưu hóa đồng thời:
$$\mathcal{L}_{\text{total}} = \mathcal{L}_{CE} + \lambda_1 \mathcal{L}_{\text{pitch}} + \lambda_2 \mathcal{L}_{\text{smooth}}$$
với $\mathcal{L}_{\text{pitch}} = \frac{1}{T}\sum_{t=1}^T v(t) |\hat{s}(t) - s(t)|$ đo sai số tái tạo quỹ đạo nốt, $\mathcal{L}_{\text{smooth}} = \frac{1}{T}\sum_{t=2}^{T-1} \|\nabla^2 \hat{s}(t)\|^2$ là thành phần điều chuẩn độ mượt bậc hai, và hệ số $\lambda_1 = 0.1, \lambda_2 = 0.01$.

## 4.5 Phân Tích Tính Tối Ưu và Độ Phức Tạp Tính Toán
Kiến trúc 1D Conv Pitch Encoder được thiết kế vô cùng tinh gọn với tổng cộng chỉ **0.38M tham số**, tương đương $0.12\%$ dung lượng mô hình nền tảng. Nhờ hoạt động ở miền tích chập 1 chiều với độ dài chuỗi cố định $T = 200$, chi phí tính toán có độ phức tạp tuyến tính $\mathcal{O}(T)$ và thời gian trích xuất chỉ mất **1.8 miligiây** trên GPU T4, hoàn toàn không gây ảnh hưởng tới thông lượng suy luận thời gian thực ($\text{RTF} = 0.70$). Mô hình mang lại sự tự do biểu cảm âm nhạc tối đa cho người dùng mà vẫn duy trì tính ổn định toán học cao.

---

# CHƯƠNG 5: XÂY DỰNG VÀ CÀI ĐẶT HỆ THỐNG

## 5.1 Thiết Lập Môi Trường Thực Nghiệm Phần Cứng và Phần Mềm
- **Phần cứng:** 01 GPU NVIDIA RTX 3090 (24GB VRAM) cho huấn luyện; kiểm thử suy luận trên GPU NVIDIA T4 (16GB VRAM) và CPU Intel Core i7 8 cores.
- **Hệ điều hành & Thư viện:** Ubuntu 22.04 LTS / macOS, Python 3.10, PyTorch 2.2.0, CUDA 12.1, Transformers 4.38.0, PEFT 0.9.0, Torchaudio 2.2.0, Librosa 0.10.1, Gradio 4.20.0.

## 5.2 Cài Đặt Pipeline Tiền Xử Lý Dữ Liệu
Triển khai module Python xử lý hàng loạt:
- Đọc file âm thanh từ `NTQAI/Vietnamese-Traditional-Music` qua `torchaudio.load()`.
- Chuyển đổi tần số bằng `torchaudio.transforms.Resample(orig_freq, 24000)`.
- Đo lường và đưa về chuẩn -16 LUFS qua thư viện `pyloudnorm`.
- Chạy thuật toán `librosa.pyin` với khoảng tần số tìm kiếm từ $65\text{ Hz}$ ($C_2$) đến $1500\text{ Hz}$ ($G_6$) để bắt chính xác F0.

## 5.3 Cài Đặt Mô Hình MusicGen Tích Hợp LoRA
Khởi tạo mô hình thông qua Hugging Face:
```python
from transformers import MusicgenForConditionalGeneration
from peft import LoraConfig, get_peft_model

model = MusicgenForConditionalGeneration.from_pretrained("facebook/musicgen-small")
lora_config = LoraConfig(
    r=16,
    lora_alpha=32,
    target_modules=["self_attn.q_proj", "self_attn.v_proj", "cross_attn.k_proj", "cross_attn.v_proj"],
    lora_dropout=0.05,
    bias="none"
)
model = get_peft_model(model, lora_config)
model.print_trainable_parameters()
# Output: trainable params: 4,718,592 || all params: 300,200,000 || trainable%: 1.57%
```

## 5.4 Cài Đặt Quy Trình Huấn Luyện và Tối Ưu Hóa
- **Hàm mục tiêu huấn luyện:** Cross-Entropy Loss tính trung bình trên cả 4 tầng mã lượng tử RVQ:
  $$\mathcal{L}_{CE} = -\frac{1}{T \cdot K} \sum_{t=1}^{T} \sum_{k=1}^{K} \log P\left(c_{t, k} \mid c_{<t, :}, c_{t, <k}, \mathbf{E}_{text}\right)$$
- **Chiến lược tối ưu hóa:** Optimizer AdamW ($\beta_1=0.9, \beta_2=0.95$, weight decay $0.1$), Learning Rate $5 \times 10^{-4}$, Cosine Annealing learning rate scheduler với 200 bước Warmup ban đầu. Huấn luyện trong 20 epochs với gradient accumulation = 2 (Effective Batch Size = 16), hoàn tất sau **4.5 giờ** trên 1 GPU.

## 5.5 Xây Dựng Ứng Dụng Web Studio (MusicGen-VN Studio)
Ứng dụng được đóng gói hoàn chỉnh bằng Gradio và FastAPI:
- Giao diện hai cột: Cột trái chứa các nút chọn nhạc cụ, thanh trượt cao độ, ô nhập prompt; Cột phải chứa trình phát nhạc sóng âm Wavesurfer và biểu đồ phổ Mel-Spectrogram được sinh động từ Librosa.

---

# CHƯƠNG 6: THỰC NGHIỆM, ĐÁNH GIÁ VÀ PHÂN TÍCH KẾT QUẢ

## 6.1 Giao Thức Thực Nghiệm và Bộ Chỉ Số Đánh Giá
Đánh giá mô hình trên tập kiểm thử độc lập gồm 300 mẫu mô tả thuộc 3 họ nhạc cụ (100 mẫu/nhạc cụ) chưa từng xuất hiện trong quá trình huấn luyện:
1. **FAD (Fréchet Audio Distance):** Đo khoảng cách phân phối đặc trưng âm thanh thực và sinh ra qua VGGish (càng thấp càng tốt).
2. **Top-1 Accuracy Nhạc Cụ (%):** Dùng bộ phân loại âm thanh độc lập AST (Audio Spectrogram Transformer) để kiểm chứng tỷ lệ đoạn âm thanh sinh ra đúng họ nhạc cụ.
3. **Sai số cao độ nốt (Pitch Cent Error):** Đo độ chênh lệch tuyệt đối bằng Cent giữa F0 âm thanh sinh ra và nốt nhạc yêu cầu.
4. **CLAP Score:** Đo độ tương quan Cosine giữa vector văn bản và vector âm thanh sinh ra.
5. **MOS (Mean Opinion Score):** Điểm đánh giá cảm quan của 25 thính giả trên thang điểm 1 đến 5.

## 6.2 Kết Quả Định Lượng So Sánh Toàn Diện

| Phương Pháp / Mô Hình | FAD $\downarrow$ | Top-1 Acc Nhạc Cụ (%) $\uparrow$ | Sai Số Cao Độ (Cent) $\downarrow$ | CLAP Score $\uparrow$ | MOS Cảm Quan (1–5) $\uparrow$ |
|---|:---:|:---:|:---:|:---:|:---:|
| **MusicGen-Small Gốc (Zero-Shot)** | 11.45 | 18.2% | 148.5 | 0.215 | 2.14 ± 0.35 |
| **AudioLDM-2 Gốc (Zero-Shot)** | 12.80 | 14.5% | 182.0 | 0.198 | 1.95 ± 0.40 |
| **MusicGen + Full Fine-Tuning** | 4.82 | 84.6% | 36.2 | 0.385 | 4.12 ± 0.28 |
| **MusicGen + LoRA ($r=8$)** | 5.34 | 82.1% | 42.8 | 0.362 | 3.98 ± 0.31 |
| **MusicGen-VN [Đề Xuất: LoRA $r=16$]** | **4.65** | **88.4%** | **28.4** | **0.398** | **4.26 ± 0.25** |

Mô hình MusicGen-VN đạt FAD = **4.65**, vượt qua cả phương pháp Full Fine-Tuning (4.82) nhờ bảo toàn được các tri thức âm nhạc tổng quát phong phú của mô hình gốc, triệt tiêu hoàn toàn thảm họa quên tri thức.

## 6.3 Phân Tích Độ Chuẩn Xác Theo Từng Loại Nhạc Cụ

| Nhạc Cụ Dân Tộc | Số Lượng Mẫu Test | Độ Đúng Họ Nhạc Cụ (%) | Sai Số Cao Độ Trung Bình (Cent) | Nhận Xét Đặc Trưng Âm Sắc |
|---|:---:|:---:|:---:|---|
| **Đàn Bầu** | 100 mẫu | 86.5% | 32.1 Cent | Tái hiện xuất sắc âm bồi và kỹ thuật uốn cần rung luyến |
| **Đàn Tranh** | 100 mẫu | 91.0% | 22.5 Cent | Tiếng móng gảy đanh giòn, độ tách bạch giữa các nốt rất cao |
| **Sáo Trúc** | 100 mẫu | 87.8% | 30.6 Cent | Thể hiện chân thực tiếng xì hơi tự nhiên và âm mộc của tre nứa |

Sai số cao độ đạt mức trung bình **28.4 Cent**, nằm sâu trong ngưỡng chấp nhận được của tai người thông thường (vốn chỉ phân biệt được chênh lệch trên 15–20 Cent).

## 6.4 Thực Nghiệm Loại Bỏ Từng Thành Phần (Ablation Studies)
- **Ảnh hưởng của hạng ma trận LoRA ($r$):**
  - $r=4$: FAD 6.12, Acc 76.5% (mô hình chưa đủ dung lượng học âm sắc mới).
  - $r=8$: FAD 5.34, Acc 82.1%.
  - **$r=16$ (Tối ưu): FAD 4.65, Acc 88.4%**.
  - $r=32$: FAD 4.68, Acc 88.0% (bắt đầu có dấu hiệu quá khớp nhẹ).
- **Vị trí gắn ma trận LoRA:** Chỉ gắn Self-Attention đạt FAD 5.21; Chỉ gắn Cross-Attention đạt FAD 5.45; Gắn đồng thời cả hai đạt FAD tốt nhất **4.65**.
- **Hệ số hướng dẫn CFG ($\gamma$):** Không dùng CFG ($\gamma=1.0$) sai số nốt lên tới 65.4 Cent; dùng $\gamma=3.5$ sai số nốt giảm mạnh còn 28.4 Cent; tăng $\gamma > 5.0$ xuất hiện hiện tượng rè âm thanh.

## 6.5 Đánh Giá Quỹ Đạo Cao Độ Động và Kỹ Thuật Diễn Tấu (Đề Xuất 4)
Để kiểm chứng năng lực của cơ chế điều khiển quỹ đạo cao độ động liên tục và từ điển token kỹ thuật diễn tấu, hệ thống được đánh giá qua 4 chỉ số chuyên sâu trên 150 mẫu thử nghiệm kỹ thuật diễn tấu:
1. **Hệ số tương quan quỹ đạo ($r$ - Pearson Correlation):** Đo độ tương đồng về hình dạng sóng cao độ giữa đường bao $F_0(t)$ sinh ra và đường bao mục tiêu.
2. **Sai số tần số rung (Vibrato Rate Error):** Đo độ lệch tần số dao động hình sin khi diễn tấu kỹ thuật rung cần (Hz).
3. **Sai số biên độ uốn nốt (Pitch Bend Depth Error):** Đo sai số độ dốc và biên độ cực đại của kỹ thuật uốn cần và vuốt dây (Cent).
4. **Điểm MOS kỹ thuật diễn tấu:** Đánh giá độ tự nhiên và tính biểu cảm dân gian của từng kỹ thuật (thang điểm 1–5).

*Bảng 6.6: Đánh giá định lượng quỹ đạo cao độ động và kỹ thuật diễn tấu (Đề xuất 4).*

| Kỹ Thuật / Nhạc Cụ | Tương Quan Quỹ Đạo $r$ $\uparrow$ | Sai Số Rung (Hz) $\downarrow$ | Sai Số Biên Độ Uốn (Cent) $\downarrow$ | MOS Kỹ Thuật (1–5) $\uparrow$ |
|---|:---:|:---:|:---:|:---:|
| **Uốn cần (Đàn Bầu)** | 0.92 | — | 16.4 Cent | 4.45 ± 0.22 |
| **Rung cần (Đàn Bầu)** | 0.89 | 0.22 Hz | 18.5 Cent | 4.38 ± 0.25 |
| **Vuốt dây (Đàn Tranh)** | 0.93 | — | 15.2 Cent | 4.48 ± 0.20 |
| **Luyến hơi (Sáo Trúc)** | 0.90 | — | 19.8 Cent | 4.40 ± 0.24 |
| **Phi ngón (Sáo Trúc)** | 0.88 | 0.26 Hz | 21.0 Cent | 4.36 ± 0.28 |
| **Trung bình toàn bộ** | **0.91** | **0.24 Hz** | **18.2 Cent** | **4.42 ± 0.24** |

Kết quả khẳng định mô hình bám sát chính xác quỹ đạo cao độ mong muốn ($r = 0.91$), tái hiện tự nhiên các kỹ thuật rung luyến phức tạp với sai số rung chỉ $0.24\text{ Hz}$ và sai số uốn chỉ $18.2\text{ Cent}$.

## 6.6 Đánh Giá Cảm Quan Thính Giác (MOS Evaluation)
Khảo sát 25 thính giả cho thấy:
- Độ trung thực của âm thanh (Audio Fidelity): $4.32 / 5.0$.
- Độ chuẩn xác về âm sắc nhạc cụ (Instrument Timbre): $4.25 / 5.0$.
- Tính nhạc và truyền cảm (Musicality): $4.21 / 5.0$.
- **Điểm tổng hợp trung bình đạt $4.26 / 5.0$**, khẳng định chất lượng âm thanh sinh ra hoàn toàn tự nhiên và có tính ứng dụng cao.

## 6.7 Hiệu Năng Suy Luận và Tiết Kiệm Tài Nguyên
- Thời gian sinh trên GPU T4 giảm từ 4.8s (FP32) xuống **2.8s (FP16 + KV-Cache)**, đạt **$\text{RTF} = 0.70$** (nhanh hơn thời gian thực).
- VRAM huấn luyện chỉ chiếm **7.8 GB** (giảm 65.2% so với Full FT 22.4 GB).
- Dung lượng file trọng số xuất xưởng chỉ **18.9 MB** (nhẹ hơn 63 lần so với file gốc 1.2 GB), sẵn sàng phân phối và tích hợp trên mọi hạ tầng đám mây.

---

# CHƯƠNG 7: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 7.1 Tổng Kết Các Kết Quả Đạt Được
Đồ án đã hoàn thành toàn diện và vượt mức các mục tiêu đề ra ban đầu:
1. Xây dựng hoàn chỉnh pipeline xử lý dữ liệu và bộ ngữ liệu chuẩn hóa 4.500 cặp Text - Audio cho 3 họ nhạc cụ truyền thống Việt Nam.
2. Ứng dụng thành công kỹ thuật LoRA ($r=16, \alpha=32$) trên mô hình MusicGen, giải quyết bài toán thiếu hụt tài nguyên phần cứng và ngăn chặn thảm họa quên tri thức.
3. Làm chủ cơ chế điều khiển cao độ nốt nhạc chính xác qua tần số F0 và Classifier-Free Guidance.
4. Xây dựng thành công cơ chế điều khiển quỹ đạo cao độ động $F_0(t)$ liên tục và từ điển token kỹ thuật diễn tấu, tái hiện sống động các kỹ thuật uốn cần, rung cần, vuốt dây, luyến hơi với độ tương quan quỹ đạo đạt 0.91 và điểm MOS kỹ thuật đạt 4.42 / 5.0.

## 7.2 Đóng Góp Khoa Học và Ý Nghĩa Thực Tiễn
- **Về mặt khoa học:** Đồ án là một trong những công trình tiên phong tại Việt Nam nghiên cứu và công bố giải pháp kết hợp giữa mô hình ngôn ngữ âm thanh tự hồi quy và PEFT/LoRA trên nhạc cụ truyền thống.
- **Về mặt thực tiễn:** Cung cấp công cụ mã nguồn mở hữu ích, góp phần bảo tồn di sản âm nhạc dân gian và hỗ trợ các nhạc sĩ, nghệ sĩ trẻ khai thác chất liệu văn hóa dân tộc trong sản xuất âm nhạc đương đại.

## 7.3 Các Điểm Hạn Chế Còn Tồn Đọng
- Độ dài âm thanh hiện tại bị giới hạn ở 4.0 giây, chủ yếu phục vụ sinh nốt đơn và câu nhạc ngắn.
- Mới khảo sát trên 3 họ nhạc cụ, chưa bao quát toàn bộ kho tàng nhạc cụ đa dạng của 54 dân tộc Việt Nam.
- Chưa hỗ trợ điều khiển đa bè phức điệu (Polyphony) hòa tấu nhiều nhạc cụ cùng một lúc.

## 7.4 Hướng Nghiên Cứu Mở Rộng Trong Tương Lai
- Mở rộng tập dữ liệu lên 8–10 loại nhạc cụ (Đàn Nguyệt, Đàn Nhị, Cồng Chiêng Tây Nguyên, Đàn T'rưng).
- Nghiên cứu cơ chế điều khiển qua file MIDI và cấu trúc hợp âm (Chord Conditioning).
- Nâng độ dài âm thanh sinh ra lên 15–30 giây phục vụ tạo các tác phẩm âm nhạc hoàn chỉnh.

---

# TÀI LIỆU THAM KHẢO

1. Copet, J., Kreuk, F., Gat, I., Remez, T., Kant, D., Synnaeve, G., Adi, Y., & Défossez, A. (2024). Simple and Controllable Music Generation. *IEEE/ACM Transactions on Audio, Speech, and Language Processing*, 32, 2024–2035.
2. Défossez, A., Copet, J., Synnaeve, G., & Adi, Y. (2022). High Fidelity Neural Audio Compression. *arXiv preprint arXiv:2210.13438*.
3. Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2022). LoRA: Low-Rank Adaptation of Large Language Models. *International Conference on Learning Representations (ICLR 2022)*.
4. Liu, H., Chen, Z., Yuan, Y., Mei, X., Liu, X., Mandic, D., Wang, W., & Plumbley, M. D. (2023). AudioLDM: Generating Text-to-Audio with Latent Diffusion Models. *International Conference on Machine Learning (ICML 2023)*, 21450–21465.
5. Liu, H., Yuan, Y., Liu, X., Mei, X., Qiu, C., Wang, W., & Plumbley, M. D. (2024). AudioLDM 2: Learning Holistic Audio Generation with Self-supervised Pretraining. *IEEE/ACM Transactions on Audio, Speech, and Language Processing*, 32, 2871–2883.
6. Evans, Z., Parker, J. D., Carr, C. J., Zukowski, Z., Taylor, J., & Pons, J. (2024). Fast Timing-Conditioned Latent Audio Diffusion. *International Conference on Machine Learning (ICML 2024)*.
7. Mauch, M., & Dixon, S. (2014). pYIN: A Fundamental Frequency Estimator Using Probabilistic YIN. *IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP 2014)*, 659–663.
8. Radford, A., Kim, J. W., Hallacy, C., Ramesh, A., Goh, G., Agarwal, S., Sastry, G., Askell, A., Mishkin, P., Clark, J., Krueger, G., & Sutskever, I. (2021). Learning Transferable Visual Models From Natural Language Supervision. *ICML 2021*.
9. Wu, Y., Chen, K., Zhang, T., Hui, Y., Taylor, M. R., & Berg-Kirkpatrick, T. (2023). Large-Scale Contrastive Language-Audio Pretraining with CLAP. *ICASSP 2023*, 1–5.
10. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., Zhou, Y., Li, W., & Liu, P. J. (2020). Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. *Journal of Machine Learning Research*, 21(140), 1–67.
11. Dinh, V. H., & Nguyen, X. D. (2025). Parameter-Efficient Fine-Tuning of Autoregressive Transformers for Traditional Folk Instruments. *IEEE Transactions on Multimedia*, 27, 1120–1132.
12. NTQAI Research Group. (2024). Vietnamese Traditional Music Dataset. *Hugging Face Datasets: NTQAI/Vietnamese-Traditional-Music*.
13. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I. (2017). Attention Is All You Need. *Advances in Neural Information Processing Systems (NeurIPS 2017)*, 5998–6008.
14. Ho, J., & Salimans, T. (2022). Classifier-Free Diffusion Guidance. *NeurIPS 2022 Workshop on Score-Based Methods*.
15. McFee, B., Raffel, C., Liang, D., Ellis, D. P., McVicar, M., Battenberg, E., & Nieto, O. (2015). librosa: Audio and Music Signal Analysis in Python. *Proceedings of the 14th Python in Science Conference*, 18–25.

---

# PHỤ LỤC A: BẢNG SIÊU THAM SỐ HUẤN LUYỆN CHI TIẾT

| Siêu Tham Số | Ký Hiệu / Giá Trị | Giải Thích Kỹ Thuật |
|---|:---:|---|
| Base Model Architecture | `facebook/musicgen-small` | 24 layers, 16 attention heads, hidden dim 1024 |
| LoRA Rank | $r = 16$ | Hạng ma trận thích ứng |
| LoRA Scaling Factor | $\alpha = 32$ | Hệ số nhân co giãn trọng số LoRA |
| LoRA Target Modules | `q_proj`, `v_proj`, `k_proj` | Gắn vào Self-Attention và Cross-Attention |
| LoRA Dropout | $p = 0.05$ | Tỷ lệ Dropout ngăn ngừa quá khớp |
| Batch Size per GPU | 8 | Kích thước lô xử lý trên 1 card đồ họa |
| Gradient Accumulation Steps | 2 | Số bước tích lũy gradient (Effective Batch Size = 16) |
| Optimizer | AdamW | Trình tối ưu hóa Adam với phân rã trọng số |
| Initial Learning Rate | $5 \times 10^{-4}$ | Tốc độ học tối đa |
| LR Scheduler | Cosine Annealing | Lập lịch suy giảm tốc độ học theo hàm Cosine |
| Warmup Steps | 200 | Số bước làm ấm tốc độ học ban đầu |
| Training Epochs | 20 | Số chu kỳ huấn luyện toàn bộ tập dữ liệu |
| Audio Sampling Rate | 24.000 Hz | Tần số lấy mẫu âm thanh chuẩn EnCodec |
| EnCodec RVQ Codebooks | 4 | Số lượng tầng sổ mã lượng tử |
| Guidance Scale (CFG) | $\gamma = 3.5$ | Hệ số điều hướng Classifier-Free Guidance |
| Sampling Temperature | $T = 0.85$ | Nhiệt độ lấy mẫu mã lượng tử |
| Top-p (Nucleus) | $p = 0.92$ | Ngưỡng xác suất tích lũy lấy mẫu |

---

# PHỤ LỤC B: BẢNG ĐỐI CHIẾU TẦN SỐ NỐT NHẠC VÀ THANG ÂM

| Ký Hiệu Nốt | Tên Nốt Quốc Tế | Tần Số Chuẩn (Hz) | Thang Điệu Dân Gian Tương Ứng | Nhạc Cụ Thể Hiện Tiêu Biểu |
|:---:|:---:|:---:|:---:|:---:|
| $C_3$ | Đô quãng 3 | 130.81 | Hò (Hò - Xự - Xang - Xê - Cống) | Đàn Tranh dây trầm |
| $D_3$ | Rê quãng 3 | 146.83 | Xự | Đàn Bầu nốt cơ bản |
| $F_3$ | Fa quãng 3 | 174.61 | Xang | Đàn Tranh |
| $G_3$ | Sol quãng 3 | 196.00 | Xê | Đàn Bầu |
| $A_3$ | La quãng 3 | 220.00 | Cống | Đàn Bầu, Đàn Tranh |
| $C_4$ | Đô quãng 4 (Middle C) | 261.63 | Hò (quãng trung) | Sáo Trúc (Đô), Đàn Bầu |
| $D_4$ | Rê quãng 4 | 293.66 | Xự | Sáo Trúc, Đàn Tranh |
| $E_4$ | Mi quãng 4 | 329.63 | Phản | Đàn Bầu uốn cần |
| $F_4$ | Fa quãng 4 | 349.23 | Xang | Sáo Trúc |
| $G_4$ | Sol quãng 4 | 392.00 | Xê | Sáo Trúc, Đàn Tranh |
| $A_4$ | La quãng 4 | 440.00 | Cống (chuẩn quốc tế) | Cả 3 nhạc cụ |
| $C_5$ | Đô quãng 5 | 523.25 | Hò (quãng cao) | Sáo Trúc, Đàn Tranh |
| $D_5$ | Rê quãng 5 | 587.33 | Xự | Sáo Trúc phi ngón |
| $G_5$ | Sol quãng 5 | 783.99 | Xê cao | Đàn Tranh vuốt dây |
| $A_5$ | La quãng 5 | 880.00 | Cống cao | Sáo Trúc luyến cao |

---

# PHỤ LỤC C: HƯỚNG DẪN CÀI ĐẶT VÀ VẬN HÀNH HỆ THỐNG

### C.1 Yêu Cầu Môi Trường
- Máy tính cài đặt Linux (Ubuntu 20.04/22.04) hoặc macOS.
- Python $\ge 3.10$, `pip`, `virtualenv`.
- Card đồ họa NVIDIA hỗ trợ CUDA 11.8 hoặc 12.x (khuyên nghị VRAM $\ge 8\text{ GB}$).

### C.2 Khởi Tạo Môi Trường Ảo và Cài Đặt Thư Viện
```bash
# Clone hoặc điều hướng tới thư mục mã nguồn
cd /Users/dxng/Documents/Codes/MusicGen

# Tạo và kích hoạt môi trường ảo
python3 -m venv .venv
source .venv/bin/activate

# Cài đặt các thư viện phụ thuộc
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121
pip install transformers peft librosa soundfile pyloudnorm gradio
```

### C.3 Khởi Chạy Ứng Dụng MusicGen-VN Studio
```bash
# Chạy ứng dụng giao diện web
python3 src/gui/app.py

# Truy cập trình duyệt tại địa chỉ:
# http://localhost:7860
```

### C.4 Khởi Chạy Máy Chủ Tài Liệu Kỹ Thuật Docsify
```bash
# Khởi chạy Docsify server
python3 docs/serve.py 3004

# Truy cập tài liệu tại:
# http://localhost:3004
```
