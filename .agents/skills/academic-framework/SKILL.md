---
name: academic-framework
description: >-
  Quy trình thao tác chuẩn, biểu mẫu và hướng dẫn kiến trúc để xây dựng Báo cáo Đồ án tốt nghiệp (PTIT), Bài báo nghiên cứu khoa học (IEEE) và Hệ thống Tài liệu kỹ thuật Web (Docsify) kèm công cụ tự động biên dịch sang Word (OpenXML).
---

# Khung Chuẩn Kỹ Năng: Tài Liệu Kỹ Thuật, Bài Báo Khoa Học & Đồ Án Tốt Nghiệp (Academic Framework)

Kỹ năng này định nghĩa cấu trúc chuẩn hoá, các bất biến định dạng và quy trình kỹ thuật được đúc kết từ hệ thống các đề tài nghiên cứu kỹ thuật và đồ án tốt nghiệp chuẩn Học viện Công nghệ Bưu chính Viễn thông (PTIT). Kỹ năng điều phối việc xây dựng và duy trì **Tài liệu Web Docsify**, **Bản thảo Bài báo IEEE LaTeX** và **Đồ án Tốt nghiệp Đại học**.

---

## 🧭 1. Cấu Trúc Thư Mục Hệ Thống 3 Trụ Cột (Tri-Pillar Layout)

Mọi kho lưu trữ đồ án và nghiên cứu kỹ thuật đều tuân thủ cấu trúc đồng bộ:

```
<repo-root>/
├── docs/                          # TRỤ CỘT 1: Hệ thống Tài liệu Kỹ thuật Web (Docsify)
│   ├── index.html                 # Điểm khởi nhập Docsify kèm tích hợp MathJax (LaTeX) & Mermaid
│   ├── serve.py                   # Máy chủ HTTP cục bộ độc lập (tự dò tìm cổng mở: 3000+)
│   ├── README.md                  # Tổng quan dự án, kiến trúc & hướng dẫn vận hành
│   ├── architecture.md            # Thiết kế kiến trúc module, hệ thống & sơ đồ phân tầng
│   ├── data-pipeline.md           # Đặc tả luồng dữ liệu, pipeline thu thập & tiền xử lý
│   ├── models-and-strategy.md     # Chi tiết kiến trúc mô hình học máy, chiến lược & siêu tham số
│   ├── evaluation-results.md      # Kết quả định lượng, so sánh baseline & ablation studies
│   ├── ui-dashboard.md            # Tài liệu giao diện trực quan, bảng điều khiển & biểu đồ tương tác
│   ├── literature-and-novel-methods.md # Tổng quan SOTA & 4 đề xuất giải pháp đột phá
│   ├── requirements.md            # Đặc tả yêu cầu chức năng & phi chức năng
│   ├── proposal-1.md .. proposal-4.md  # Tài liệu chi tiết cho từng phương pháp đề xuất
│   ├── references/                # Nơi lưu trữ tài liệu khảo sát thô, tổng quan & tài liệu nguồn
│   └── paper/                     # TRỤ CỘT 2: Bản thảo Bài báo Khoa học (IEEE LaTeX Package)
│       ├── main.tex               # Khai báo document class IEEEtran, tác giả, abstract, include sub-files
│       ├── intro.tex              # Đặt vấn đề, động lực thực tiễn & đóng góp khoa học
│       ├── related.tex            # Khảo sát các công trình liên quan & 4 khoảng trống nghiên cứu
│       ├── method.tex             # Công thức toán học chặt chẽ & 4 thuật toán đề xuất
│       ├── exp.tex                # Thiết lập thực nghiệm, bộ dữ liệu, baseline & ablation studies
│       ├── conclusion.tex         # Tổng kết kết quả, hạn chế & hướng nghiên cứu tương lai
│       ├── references.bib         # Danh mục tài liệu tham khảo BibTeX (≥ 30 bài báo uy tín)
│       └── README.md              # Lệnh biên dịch pdflatex + bibtex
│
├── thesis/ (hoặc docs/thesis/)    # TRỤ CỘT 3: Báo cáo Đồ án Tốt nghiệp (Chuẩn Học viện PTIT)
│   ├── khung-do-an.md             # Bản thảo toàn văn đồ án tốt nghiệp (định dạng Markdown Tiếng Việt)
│   ├── thesis-outline.md          # Đề cương cấu trúc 7 chương chuẩn Học viện PTIT
│   ├── roadmap.md                 # Lộ trình 12 tuần thực hiện đồ án tốt nghiệp
│   ├── create_thesis_docx.py      # Script Python biên dịch tự động Markdown -> Microsoft Word (.docx)
│   └── Khung_do_an.docx           # File Word hoàn chỉnh định dạng theo đúng quy chuẩn in ấn PTIT
│
├── .agents/skills/<skill-name>/   # Kỹ năng định hướng tác vụ cho trợ lý AI
└── GEMINI.md                      # Bất biến hệ thống, quy tắc hiệu chỉnh & context dự án
```

---

## 🌐 2. Trụ Cột 1: Hệ Thống Tài Liệu Kỹ Thuật Web (Docsify)

### Quy Chuẩn Định Dạng & Bất Biến
1. **Quy ước Ngôn ngữ Kho lưu trữ (Language Policy):**
   - Kho lưu trữ này sử dụng **Tiếng Việt** làm ngôn ngữ chủ đạo cho Báo cáo Đồ án tốt nghiệp (`khung-do-an.md`), Đề cương chi tiết (`thesis-outline.md`) và tài liệu kiến trúc kỹ thuật.
   - Các gói bài báo khoa học quốc tế trong `docs/paper/` (nếu có) được viết bằng **Tiếng Anh** chuẩn IEEE.
   - Giữ văn phong thuần Việt trong sáng, chuẩn mực học thuật; các thuật ngữ kỹ thuật quốc tế viết bằng chữ viết tắt tiêu chuẩn (như CNN, GNN, LSTM, API, DFD) kèm chú thích giải nghĩa rõ ràng khi xuất hiện lần đầu.
2. **Khối Điều Hướng Trang (TOC Cards):** Mọi trang tài liệu `.md` đều bắt buộc có khối Mục lục ở đầu trang:
   ```html
   <div class="toc-card">
     <div class="toc-title">📑 Mục Lục Nội Dung</div>
     <ul>
       <li><a href="#kien-truc-he-thong">1. Kiến Trúc Hệ Thống</a></li>
       <li><a href="#pipeline-du-lieu">2. Pipeline Dữ Liệu</a></li>
     </ul>
   </div>
   ```
3. **Định Danh Heading Cố Định (Custom Heading Anchors):** Mọi tiêu đề heading phải khai báo thẻ `:id=slug` để đảm bảo điều hướng neo link chính xác:
   ```markdown
   ## 1. Kiến Trúc Hệ Thống :id=kien-truc-he-thong
   ### 1.1 Pipeline Thu Thập Dữ Liệu :id=pipeline-du-lieu
   ```
4. **Hiển Thị Công Thức & Sơ Đồ Trực Quan:**
   - Công thức toán học render trực tiếp bằng MathJax (`$...$` cho inline, `$$...$$` cho khối công thức).
   - Sơ đồ luồng dữ liệu, tuần tự và phân tầng kiến trúc biểu diễn trực tiếp bằng khối mã Mermaid (` ```mermaid `).
5. **Máy Chủ Preview Độc Lập (`docs/serve.py`):**
   ```python
   # Khởi chạy: python3 docs/serve.py 3000
   # Tự động chuyển cổng sang 3001, 3002... nếu cổng 3000 đã có tiến trình khác sử dụng
   ```
6. **Tách Biệt Tuyệt Đối Khỏi Khung Đồ Án (Không Ghi Khung Đồ Án Vào Docsify):**
   - Docsify (`docs/`) là hệ thống phục vụ riêng cho tài liệu kỹ thuật, kiến trúc hệ thống, pipeline dữ liệu, mô hình học máy, kết quả thực nghiệm và hướng dẫn sử dụng.
   - **TUYỆT ĐỐI KHÔNG đưa bản thảo khung đồ án (`khung-do-an.md`), đề cương chi tiết (`thesis-outline.md`), hay các chương thuyết minh đồ án tốt nghiệp vào Docsify hoặc thanh điều hướng `_sidebar.md`.**
   - Báo cáo đồ án tốt nghiệp là ấn phẩm học thuật độc lập (Trụ cột 3) được quản lý trong thư mục `thesis/` (hoặc `docs/thesis/`) và biên dịch độc lập sang file Word (`Khung_do_an.docx`) thông qua script `create_thesis_docx.py`.

---

## 📄 3. Trụ Cột 2: Bài Báo Nghiên Cứu Chuẩn IEEE (`docs/paper/`)

### Đặc Tả Cấu Trúc Bài Báo
- **Mẫu định dạng:** IEEE Transactions (`\documentclass[10pt,journal,compsoc]{IEEEtran}`).
- **Thông tin đơn vị tác giả:**
   ```latex
   \author{Họ~Tên~Sinh~Viên, Nguyễn~Xuân~Đức%
   \IEEEcompsocitemizethanks{
   \IEEEcompsocthanksitem Các tác giả công tác tại Khoa Trí tuệ Nhân tạo / Khoa Công nghệ Thông tin 1, Học viện Công nghệ Bưu chính Viễn thông (PTIT), Hà Nội, Việt Nam.\protect\\
   E-mail: ducnx@ptit.edu.vn
   }}
   ```
- **Kiến trúc Module TeX:**
  - `main.tex`: Khai báo gói (`amsmath`, `booktabs`, `hyperref`, `subcaption`, `microtype`), thiết lập màu sắc, abstract, keywords và nhúng các file thành phần bằng `\input{...}`.
  - `intro.tex`: Thực trạng nghiên cứu, động lực ứng dụng thực tế, hạn chế của các giải pháp hiện nay và danh sách 3–4 đóng góp khoa học chính.
  - `related.tex`: Khảo sát toàn diện các nghiên cứu SOTA giai đoạn 2024–2026, đúc kết thành **4 Khoảng Trống Nghiên Cứu (Research Gaps)**.
  - `method.tex`: Trình bày công thức toán học, kích thước tensor, thuật toán mã giả và thiết kế chi tiết của **4 Phương Pháp Đột Phá**.
  - `exp.tex`: Giao thức thực nghiệm, bộ chỉ số định lượng, bảng đối sánh baseline, phân tích lỗi và nghiên cứu loại trừ từng thành phần (Ablation Studies).
  - `conclusion.tex`: Tổng hợp kết quả, nêu rõ các hạn chế tồn đọng và vạch lộ trình phát triển tiếp theo.
  - `references.bib`: Danh mục tài liệu tham khảo BibTeX đầy đủ định danh DOI/arXiv.
- **Lệnh Biên Dịch Chuẩn:**
  ```bash
  cd docs/paper && pdflatex main.tex && bibtex main && pdflatex main.tex && pdflatex main.tex
  ```

---

## 🎓 4. Trụ Cột 3: Báo Cáo Đồ Án Tốt Nghiệp Đại Học (Chuẩn Học Viện PTIT)

### Khung Cấu Trúc 7 Chương Học Thuật

```
BÁO CÁO ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC (CHUẨN HỌC VIỆN PTIT)
├── Phần đầu (Front Matter)
│   ├── Trang bìa chính & Trang phụ bìa (Chuẩn mẫu in bìa đỏ Học viện PTIT)
│   ├── Phiếu giao nhiệm vụ đồ án tốt nghiệp
│   ├── Lời cam đoan của sinh viên thực hiện
│   ├── Lời cảm ơn (Ban Giám đốc, Lãnh đạo Khoa, Giảng viên hướng dẫn)
│   ├── Tóm tắt đồ án (Abstract bằng cả Tiếng Việt và Tiếng Anh)
│   ├── Mục lục, Danh mục hình vẽ, Danh mục bảng biểu
│   └── Danh mục từ viết tắt và thuật ngữ chuyên ngành
│
├── Chương 1: Giới thiệu đề tài và Đặt vấn đề
│   ├── 1.1 Bối cảnh nghiên cứu và Tầm quan trọng thực tiễn
│   ├── 1.2 Thách thức kỹ thuật và Hạn chế của các giải pháp truyền thống
│   ├── 1.3 Mục tiêu nghiên cứu và Phạm vi giới hạn của đề tài
│   ├── 1.4 Đối tượng và Phương pháp nghiên cứu
│   └── 1.5 Đóng góp chính của đồ án và Bố cục báo cáo
│
├── Chương 2: Cơ sở lý thuyết và Tổng quan tình hình nghiên cứu
│   ├── 2.1 Cơ sở lý thuyết nền tảng (Học sâu, Xử lý chuỗi thời gian/Đồ thị/Ngôn ngữ/Thị giác)
│   ├── 2.2 Tổng quan các bộ dữ liệu quy chuẩn và đặc trưng miền ứng dụng
│   ├── 2.3 Khảo sát các công trình nghiên cứu hiện đại (SOTA 2024–2026)
│   ├── 2.4 Phân tích và Nhận diện 4 khoảng trống nghiên cứu cốt lõi (Research Gaps)
│   └── 2.5 Đánh giá và Lựa chọn hệ sinh thái công nghệ
│
├── Chương 3: Phân tích bài toán và Thiết kế kiến trúc hệ thống
│   ├── 3.1 Đặc tả yêu cầu hệ thống (Yêu cầu chức năng và phi chức năng)
│   ├── 3.2 Thiết kế kiến trúc tổng thể và Sơ đồ luồng dữ liệu (DFD / Architecture Diagram)
│   ├── 3.3 Thiết kế pipeline tiền xử lý và Giao thức chống rò rỉ dữ liệu (Anti-Leakage)
│   ├── 3.4 Kỹ thuật tối ưu bộ nhớ và Băng thông dữ liệu (Memmap / Caching / Streaming)
│   └── 3.5 Đặc tả giao diện kết nối giữa các module và Hợp đồng dữ liệu
│
├── Chương 4: Đề xuất phương pháp nghiên cứu và Đột phá kỹ thuật
│   ├── 4.1 Phương pháp 1: Đề xuất kỹ thuật giải quyết Research Gap 1
│   ├── 4.2 Phương pháp 2: Đề xuất kỹ thuật giải quyết Research Gap 2
│   ├── 4.3 Phương pháp 3: Đề xuất kỹ thuật giải quyết Research Gap 3
│   ├── 4.4 Phương pháp 4: Đề xuất kỹ thuật giải quyết Research Gap 4
│   └── 4.5 Phân tích tính tối ưu và Độ phức tạp tính toán của các giải pháp
│
├── Chương 5: Xây dựng và Cài đặt hệ thống
│   ├── 5.1 Thiết lập môi trường thực nghiệm phần cứng và phần mềm
│   ├── 5.2 Cài đặt module thu thập, tiền xử lý và kỹ thuật đặc trưng
│   ├── 5.3 Cài đặt kiến trúc mạng mô hình cốt lõi (Core AI Model Architecture)
│   ├── 5.4 Cài đặt quy trình huấn luyện, hàm mất mát và chiến lược tối ưu hóa
│   └── 5.5 Xây dựng giao diện ứng dụng tương tác người dùng (Web / Dashboard / Mobile)
│
├── Chương 6: Thực nghiệm, Đánh giá và Phân tích kết quả
│   ├── 6.1 Giao thức thực nghiệm, Bộ chỉ số đánh giá và Tập dữ liệu kiểm thử
│   ├── 6.2 Kết quả định lượng so sánh với các phương pháp Baseline và SOTA
│   ├── 6.3 Phân tích thực nghiệm đa chiều (Stratified / Sub-group Analysis)
│   ├── 6.4 Phân rã lỗi định lượng và Phân tích trường hợp điển hình (Case Studies)
│   ├── 6.5 Phân tích đánh đổi giữa Độ chính xác và Độ trễ suy luận (Efficiency Trade-offs)
│   └── 6.6 Thực nghiệm loại bỏ từng thành phần (Systematic Ablation Studies)
│
├── Chương 7: Kết luận và Hướng phát triển
│   ├── 7.1 Tổng kết các kết quả đạt được của đồ án
│   ├── 7.2 Đóng góp khoa học và Ý nghĩa thực tiễn
│   ├── 7.3 Các điểm hạn chế còn tồn đọng
│   └── 7.4 Hướng nghiên cứu mở rộng trong tương lai
│
└── Phần cuối (Back Matter)
    ├── Tài liệu tham khảo (Chuẩn IEEE / APA, tối thiểu 25–35 nguồn uy tín)
    ├── Phụ lục A: Danh mục chi tiết các biến số, siêu tham số và cấu hình hệ thống
    ├── Phụ lục B: Bảng chi tiết kết quả thực nghiệm toàn diện
    └── Phụ lục C: Hướng dẫn cài đặt và Vận hành mã nguồn
```

### Công Cụ Biên Dịch Word Tự Động (`create_thesis_docx.py`)
- Chuyển đổi trực tiếp nội dung `khung-do-an.md` sang file Microsoft Word chuẩn OpenXML (`Khung_do_an.docx`).
- Áp dụng các quy tắc kiểu dáng in ấn chặt chẽ:
  - `Title`: Căn giữa, cỡ chữ 24pt, In đậm.
  - `Heading1`: Cỡ chữ 16pt In đậm, màu nhận diện chủ đạo, ngắt trang trước tiêu đề (`pageBreakBefore`).
  - `Heading2`: Cỡ chữ 13pt In đậm.
  - `Heading3`: Cỡ chữ 11pt In đậm nghiêng.
  - `BodyText`: Cỡ chữ 11pt, giãn dòng 1.15, cách đoạn dưới 6pt (`after="120"`).
  - `TableGrid`: Tiêu đề bảng có màu nền xám/indigo nhạt (`#EEF2FF`), viền bảng mảnh trang nhã (`#CBD5E1`).
  - Khối mã và biến số: Sử dụng font `JetBrains Mono` với màu nhấn cú pháp (`#4338CA`).
  - Khử khuẩn XML: Tự động escape các ký tự nguy hiểm (`&`, `<`, `>`) chống lỗi hỏng cấu trúc tập tin Word.

### Tách Biệt Độc Lập Khỏi Docsify
- Bản thảo đồ án tốt nghiệp (`khung-do-an.md` / `thesis-outline.md`) chỉ phục vụ mục đích xuất bản kỷ yếu đồ án tốt nghiệp chính thức (`Khung_do_an.docx`).
- **Không nhúng, không dẫn link và không render bản thảo khung đồ án vào hệ thống trang web tài liệu kỹ thuật Docsify.**

---

## 🔒 5. Các Quy Chuẩn Bất Biến & Yêu Cầu Hiệu Chỉnh (Core Invariants)

Khi xây dựng, chỉnh sửa mã nguồn, tài liệu và báo cáo đồ án, phải tuyệt đối tuân thủ các quy tắc bất biến sau:

### Bất Biến 1: Chống Rò Rỉ Dữ Liệu (Anti-Data-Leakage Splitting)
- **Tính toàn vẹn theo thực thể / chuỗi thời gian:** Việc chia tập dữ liệu (Train / Val / Test) bắt buộc phải thực hiện theo thực thể (Subject-wise, Video-wise, Account-wise) hoặc theo trục thời gian nghiêm ngặt (Temporal Splitting). Tuyệt đối không xáo trộn ngẫu nhiên (random shuffle) các bản ghi/khung hình thuộc cùng một thực thể giữa tập Train và tập Val/Test.
- **Đóng băng tham số chuẩn hóa:** Mọi giá trị thống kê (Mean $\mu$, Std $\sigma$, min/max, thang đo đặc trưng) **chỉ được tính toán duy nhất trên tập Train** và đóng băng áp dụng cho tập Validation/Test. Không bao giờ tính thống kê xuyên biên giới tập dữ liệu.

### Bất Biến 2: Tối Ưu Tài Nguyên Bộ Nhớ (High-Performance Memory Engineering)
- Không bao giờ được nạp trực tiếp toàn bộ dữ liệu quy mô nhiều Gigabyte vào bộ nhớ RAM hệ thống (eager loading).
- Bắt buộc áp dụng mảng nhị phân bộ nhớ đệm (`np.memmap`), luồng đọc nhị phân Apache Arrow/Feather, hoặc bộ nạp ảnh thông minh với Lazy Loading + bộ nhớ đệm LRU Cache để ngăn ngừa triệt để lỗi sập tràn bộ nhớ (Out-Of-Memory - OOM).

### Bất Biến 3: Nguyên Tắc Hỗ Trợ Ra Quyết Định (Decision Support Invariant)
- Trong các miền bài toán nhạy cảm (tài chính, y tế, an toàn, hỗ trợ người khuyết tật), mọi kết quả đầu ra, báo cáo và giao diện người dùng phải được định vị là **Hệ thống hỗ trợ ra quyết định (Decision Support Tool)** nhằm cung cấp thông tin tham khảo, cảnh báo và phân tích xu hướng. Tuyệt đối không khẳng định kết luận mang tính định đoạt tuyệt đối.

### Bất Biến 4: Quy Tắc 4 Đề Xuất Nghiên Cứu / Giải Pháp Đột Phá (4-Proposal Novelty Mapping)
- Mỗi đề tài nghiên cứu hoặc hệ thống đồ án phải xây dựng đúng **4 giải pháp cốt lõi** tại Chương 4 (và Phần III của bài báo):
  - **Đề xuất 1:** Thu thập, làm sạch dữ liệu, cổng kiểm soát chất lượng hoặc lọc thích ứng.
  - **Đề xuất 2:** Cải tiến kiến trúc mô hình học sâu cốt lõi hoặc chưng cất tri thức đặc quyền.
  - **Đề xuất 3:** Mô hình hóa quan hệ đồ thị, dung hợp đa thể thức hoặc cơ chế khớp nối đặc trưng.
  - **Đề xuất 4:** Tối ưu hóa tính toán, cắt tỉa động, tăng tốc phần cứng hoặc ràng buộc tri thức miền thực nghiệm.
- Bốn đề xuất này phải giải quyết đúng 4 khoảng trống nghiên cứu (Research Gaps) ở Chương 2 và được chứng minh hiệu quả qua thực nghiệm loại trừ (Ablation Studies) ở Chương 6.

### Bất Biến 5: Tính Độc Lập & Ổn Định Mã Nguồn (Code Decoupling & Stability)
- Tránh việc phụ thuộc vào việc tải mã nguồn động từ xa (`trust_remote_code=True`) khi triển khai thực nghiệm. Phải tách rời và chuẩn hóa mã nguồn cục bộ trong thư mục `src/` nhằm đảm bảo khả năng tái tạo kết quả và tương thích dài hạn với các phiên bản thư viện.

### Bất Biến 6: Nhất Quán Ngôn Ngữ Theo Kho Lưu Trữ (Repository Language Consistency)
- Kho lưu trữ này được phân loại thuộc nhóm sử dụng **Tiếng Việt** chuẩn mực học thuật:
  - Báo cáo đồ án tốt nghiệp (`khung-do-an.md`), đề cương chi tiết (`thesis-outline.md`) và tài liệu hướng dẫn được biên soạn bằng **Tiếng Việt**.
  - Bài báo nghiên cứu khoa học quốc tế (trong `docs/paper/`) được biên soạn bằng **Tiếng Anh**.
  - Tuyệt đối không pha trộn câu văn song ngữ cẩu thả; giữ gìn sự trong sáng của văn phong khoa học Tiếng Việt theo chuẩn Học viện PTIT.

### Bất Biến 7: Tách Biệt Docsify & Khung Đồ Án (Không Ghi Khung Đồ Án Vào Docsify)
- **Ranh giới tuyệt đối:** Tuyệt đối không đưa nội dung `khung-do-an.md`, đề cương đồ án tốt nghiệp, hay các chương thuyết minh đồ án vào trang tài liệu web Docsify (bao gồm cả thanh điều hướng `_sidebar.md` và các trang con).
- **Phân định phạm vi:** Docsify (`docs/`) chỉ lưu trữ tài liệu kỹ thuật/hệ thống phần mềm (kiến trúc, dữ liệu, mô hình, độ đo, giao diện). Khung đồ án tốt nghiệp là sản phẩm học thuật độc lập thuộc Trụ cột 3, chỉ được biên dịch trực tiếp sang file `.docx`.
