::: {custom-style="Cover Text"}
BỘ THÔNG TIN VÀ TRUYỀN THÔNG

HỌC VIỆN CÔNG NGHỆ BƯU CHÍNH VIỄN THÔNG

KHOA TRÍ TUỆ NHÂN TẠO
:::

::: {custom-style="Cover Title"}
BÁO CÁO ĐỒ ÁN TỐT NGHIỆP ĐẠI HỌC

NGHIÊN CỨU, ĐÁNH GIÁ VÀ XÂY DỰNG MÔ HÌNH HỌC SÂU SINH ÂM THANH NHẠC CỤ DÂN TỘC VIỆT NAM TỪ VĂN BẢN MÔ TẢ SỬ DỤNG KỸ THUẬT TINH CHỈNH THÍCH ỨNG HIỆU QUẢ THAM SỐ (PEFT/LORA)
:::

::: {custom-style="Cover Text"}
*(Research, evaluation and construction of a deep learning model for generating Vietnamese traditional musical instrument audio from text descriptions using parameter-efficient fine-tuning)*

**BẢN NHÁP – 29/11/2026**

**Ngành:** Công nghệ Thông tin

**Giảng viên hướng dẫn:** TS. Nguyễn Xuân Đức

**Sinh viên thực hiện:**

[Họ và tên sinh viên 1 – Mã SV – Lớp]{custom-style="Todo"}

[Họ và tên sinh viên 2 – Mã SV – Lớp]{custom-style="Todo"}

**HÀ NỘI – 2026**
:::

# GHI CHÚ VỀ BẢN NHÁP

Bản nháp này giữ nguyên bố cục 7 chương của khung đồ án được giao. Toàn bộ số liệu trong bản nháp là số **đo thật** từ mã nguồn, notebook huấn luyện trên Kaggle và các lần chạy đánh giá của nhóm (lần chạy hiện hành là *run4*, ngày 28/11/2026). Một số chỉ tiêu trong khung đồ án ban đầu (FAD 4,65; Top-1 88,4%; sai số cao độ 28,4 cent; MOS 4,26) là mục tiêu đặt ra trước khi thực nghiệm; các mục tiêu này được đối chiếu với kết quả thực tế ở Chương 6 và Chương 7.

Tình trạng các phần tại thời điểm gửi:

- **Đã có kết quả:** pipeline dữ liệu và bộ dữ liệu (Chương 3–4), huấn luyện LoRA và bộ điều kiện F0 (Chương 4–5), đánh giá test loss, Top-1 nhạc cụ, FAD, khả năng điều khiển cao độ và điều khiển bằng văn bản (Chương 6), ứng dụng Web Studio (Chương 5).
- **Đang thực hiện:** khảo sát cảm quan người nghe (MOS, mục 6.6); thử nghiệm hướng điều khiển cao độ bằng mô hình `musicgen-melody` (mục 7.4).
- **Các đoạn tô vàng** là chỗ còn thiếu thông tin hoặc sẽ cập nhật ở bản chính thức.

Nhóm mong thầy góp ý trước hết về: (1) cách trình bày các kết quả không đạt mục tiêu (điều khiển cao độ) ở Chương 6; (2) mức độ chi tiết của Chương 4–5; (3) bộ chỉ số đánh giá đã chọn ở mục 6.1.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
<w:p><w:pPr><w:pStyle w:val="TOCHeading"/></w:pPr><w:r><w:t>MỤC LỤC</w:t></w:r></w:p>
<w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \o "1-3" \h \z \u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>Nhấn chuột phải vào đây và chọn Update Field để tạo mục lục.</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>
```

# LỜI CAM ĐOAN

Nhóm tác giả xin cam đoan đồ án tốt nghiệp với đề tài *"Nghiên cứu, đánh giá và xây dựng mô hình học sâu sinh âm thanh nhạc cụ dân tộc Việt Nam từ văn bản mô tả sử dụng kỹ thuật tinh chỉnh thích ứng hiệu quả tham số (PEFT/LoRA)"* là công trình do nhóm thực hiện dưới sự hướng dẫn của TS. Nguyễn Xuân Đức.

Các số liệu thực nghiệm trong đồ án được sinh ra từ mã nguồn và notebook của nhóm, có thể tái lập từ bộ dữ liệu đã công bố (phiên bản được ghim theo mã revision) và các tệp cấu hình đi kèm checkpoint. Các công trình, mô hình và thư viện của tác giả khác đều được trích dẫn trong danh mục tài liệu tham khảo. Các bản thu âm dùng để xây dựng bộ dữ liệu được lấy từ các kênh YouTube công khai và chỉ được sử dụng cho mục đích nghiên cứu.

Nhóm tác giả xin chịu hoàn toàn trách nhiệm về tính trung thực của các nội dung trên.

::: {custom-style="Signature"}
*Hà Nội, ngày ... tháng 12 năm 2026*

**Sinh viên thực hiện**

*(Ký và ghi rõ họ tên)*
:::

# LỜI CẢM ƠN

Nhóm tác giả xin chân thành cảm ơn các thầy cô Học viện Công nghệ Bưu chính Viễn thông đã truyền đạt kiến thức nền tảng trong suốt quá trình học tập. Đặc biệt, nhóm xin gửi lời cảm ơn tới **TS. Nguyễn Xuân Đức** đã định hướng đề tài, góp ý về phương pháp nghiên cứu và theo sát nhóm trong quá trình thực hiện.

Nhóm cũng xin cảm ơn các nghệ sĩ và các kênh YouTube có bản thu độc tấu đàn bầu, đàn tranh và sáo trúc được dùng để xây dựng bộ dữ liệu ([danh sách 28 video và 9 kênh sẽ được bổ sung ở Phụ lục D]{custom-style="Todo"}), nhóm AudioCraft (Meta AI) đã công bố mô hình MusicGen, cùng cộng đồng Hugging Face và Kaggle đã cung cấp thư viện mã nguồn mở và tài nguyên GPU miễn phí phục vụ nghiên cứu này.

# TÓM TẮT ĐỒ ÁN

Các mô hình sinh âm nhạc từ văn bản hiện nay như MusicGen được huấn luyện chủ yếu trên âm nhạc phương Tây và gần như không có dữ liệu về nhạc cụ dân tộc Việt Nam. Khi được yêu cầu sinh tiếng đàn bầu, mô hình gốc `facebook/musicgen-small` gần như không tạo ra âm thanh được nhận diện là đàn bầu (tỉ lệ nhận đúng 4,2% theo bộ phân loại độc lập của nhóm). Đồ án nghiên cứu việc tinh chỉnh hiệu quả tham số (LoRA) cho MusicGen-small để sinh các đoạn âm thanh 4 giây của ba nhạc cụ đàn bầu, đàn tranh và sáo trúc, đồng thời thử nghiệm điều khiển cao độ bằng đường tần số cơ bản F0 theo thời gian.

Các kết quả chính:

1. **Bộ dữ liệu tự xây dựng:** 1.808 đoạn âm thanh 4 giây (32 kHz, mono, −16 LUFS) cắt từ 28 bản thu độc tấu trên 9 kênh YouTube, được nghe duyệt, gán đường F0 200 khung và câu mô tả tiếng Anh theo thuộc tính đo được. Dữ liệu được chia train/validation/test theo bản thu và theo kênh để tập kiểm thử của đàn bầu và đàn tranh là người chơi không xuất hiện khi huấn luyện. Bộ dữ liệu được công bố trên Hugging Face.
2. **Tinh chỉnh LoRA:** LoRA hạng $r = 4$ trên ma trận chiếu q, v của self-attention và k, v của cross-attention (786.432 tham số, khoảng 0,13% mô hình). Kết quả quét hạng $r \in \{4, 8, 16, 32\}$ cho thấy các cấu hình chênh nhau không quá 0,004 val loss, nên nhóm chọn cấu hình nhỏ nhất. Huấn luyện trên GPU T4 miễn phí của Kaggle, khoảng 76 giây mỗi epoch.
3. **Độ giống nhạc cụ:** trên 96 đoạn sinh cho mỗi nhạc cụ, tỉ lệ nhận đúng nhạc cụ (Top-1, cân bằng ba lớp) tăng từ 0,51 (mô hình gốc) lên 0,68 (LoRA); FAD trên embedding CLAP giảm từ 0,70 xuống 0,51 với đàn bầu và từ 0,69 xuống 0,44 với đàn tranh. Test loss trung bình giảm 0,7% so với mô hình gốc trên người chơi chưa gặp.
4. **Điều khiển cao độ:** bộ điều kiện F0 (FiLM kết hợp token cao độ trong cross-attention), ghi tần số Hz vào câu mô tả, làm nhiễu lịch sử và tăng cường dịch cao độ đều **không** giúp mô hình bám theo cao độ mục tiêu (tỉ lệ khung đúng cao độ RPA 0,03–0,05). Đồ án phân tích nguyên nhân: khi huấn luyện theo teacher forcing, mô hình dự đoán cao độ chủ yếu từ các mã âm thanh trước đó nên bỏ qua tín hiệu F0.
5. **Ứng dụng MusicGen-VN Studio:** giao diện web (FastAPI + JavaScript) chạy checkpoint thật, cho phép chọn nhạc cụ, đặt cao độ, sinh âm thanh, so sánh LoRA với mô hình gốc và clip thật, kèm phổ Mel và đường F0 đo được.

Ngoài ra, thực nghiệm chỉ ra cấu hình lấy mẫu trong đề xuất ban đầu (nhiệt độ 0,85 và top-p 0,92) làm âm thanh của mô hình LoRA tắt dần (−16,3 dB, 13% khung im lặng); dùng cấu hình mặc định của MusicGen (nhiệt độ 1,0, top-k 250) khắc phục được lỗi này.

**Từ khóa:** sinh âm thanh từ văn bản, MusicGen, LoRA, nhạc cụ dân tộc Việt Nam, điều kiện hóa cao độ F0.

# ABSTRACT

Text-to-music models such as MusicGen are trained mostly on Western music and contain almost no Vietnamese traditional instruments: asked for a *dan bau*, the base `facebook/musicgen-small` produces audio that an independent classifier recognises as dan bau only 4.2% of the time. This thesis studies parameter-efficient fine-tuning (LoRA) of MusicGen-small to generate 4-second clips of three Vietnamese instruments (dan bau, dan tranh, sao truc) and experiments with pitch control through a frame-level fundamental-frequency (F0) contour.

We build a dataset of 1,808 four-second clips (32 kHz mono, −16 LUFS) from 28 solo recordings on 9 YouTube channels, human-reviewed, each with a 200-frame F0 contour and attribute-based English captions, split by recording and by channel so that dan bau and dan tranh are evaluated on unseen performers. A rank-4 LoRA on the self-attention q/v and cross-attention k/v projections (786K parameters) trained on a free Kaggle T4 raises balanced Top-1 instrument accuracy from 0.51 to 0.68 and lowers CLAP-embedding FAD from 0.70 to 0.51 (dan bau) and from 0.69 to 0.44 (dan tranh); a rank sweep over {4, 8, 16, 32} shows differences within 0.004 validation loss. Pitch control is not achieved: an F0 conditioner (FiLM plus cross-attention pitch tokens), Hz values in the caption, history corruption and pitch-shift augmentation all leave raw pitch accuracy at 0.03–0.05. We attribute this to teacher forcing, under which the decoder predicts pitch from previous audio tokens and ignores the F0 signal. We also show that the sampling settings in the original proposal (temperature 0.85, top-p 0.92) make the fine-tuned model fade to silence, and that MusicGen's defaults fix it. A web studio (FastAPI + JavaScript) runs the real checkpoint for interactive generation and A/B comparison with the base model and real recordings.

**Keywords:** text-to-audio, MusicGen, LoRA, Vietnamese traditional instruments, F0 conditioning.

# DANH MỤC TỪ VIẾT TẮT VÀ THUẬT NGỮ

| Viết tắt | Thuật ngữ tiếng Anh | Giải nghĩa |
|:--|:--|:--|
| CFG | Classifier-Free Guidance | Hướng dẫn không cần bộ phân loại |
| CLAP | Contrastive Language-Audio Pretraining | Mô hình biểu diễn chung văn bản – âm thanh |
| F0 | Fundamental Frequency | Tần số cơ bản (cao độ cảm nhận) |
| FAD | Fréchet Audio Distance | Khoảng cách Fréchet giữa hai phân phối embedding âm thanh |
| FiLM | Feature-wise Linear Modulation | Điều biến tuyến tính theo đặc trưng |
| LoRA | Low-Rank Adaptation | Thích ứng bằng ma trận hạng thấp |
| LUFS | Loudness Units relative to Full Scale | Đơn vị đo độ to theo ITU-R BS.1770 |
| MOS | Mean Opinion Score | Điểm đánh giá cảm quan trung bình |
| PEFT | Parameter-Efficient Fine-Tuning | Tinh chỉnh hiệu quả tham số |
| pYIN | Probabilistic YIN | Thuật toán ước lượng F0 theo xác suất |
| RPA | Raw Pitch Accuracy | Tỉ lệ khung có cao độ lệch dưới 50 cent so với mục tiêu |
| RTF | Real-Time Factor | Thời gian sinh chia cho thời lượng âm thanh |
| RVQ | Residual Vector Quantization | Lượng tử hóa vector phần dư |
| T5 | Text-to-Text Transfer Transformer | Bộ mã hóa văn bản của MusicGen |

# DANH MỤC BẢNG BIỂU

- Bảng 1.1: Phạm vi đề tài.
- Bảng 2.1: Các thông số của mô hình `facebook/musicgen-small`.
- Bảng 2.2: So sánh một số mô hình sinh âm thanh từ văn bản.
- Bảng 3.1: Yêu cầu chức năng và phi chức năng, kèm mức độ đáp ứng.
- Bảng 3.2: Phân bố dữ liệu theo nhạc cụ và tập.
- Bảng 4.1: Số tham số huấn luyện so với mô hình gốc.
- Bảng 5.1: Siêu tham số huấn luyện run4.
- Bảng 6.1: Các lần huấn luyện run1–run4.
- Bảng 6.2: Test loss theo nhạc cụ (run4).
- Bảng 6.3: Top-1 nhạc cụ trên âm thanh sinh ra.
- Bảng 6.4: FAD theo nhạc cụ.
- Bảng 6.5: Các thí nghiệm loại trừ và dò tham số.
- Bảng 6.6: Các phương án điều kiện F0 và kết quả cao độ.
- Bảng 6.7: Điều khiển âm vực và tốc độ bằng văn bản.
- Bảng 6.8: Mức tắt dần và khung im lặng theo cấu hình lấy mẫu và checkpoint.
- Bảng 6.9: Thời gian sinh trên các phần cứng.
- Bảng 7.1: Đối chiếu chỉ tiêu trong khung đồ án và kết quả thực tế.

# DANH MỤC HÌNH VẼ

- Hình 3.1: Kiến trúc tổng thể hệ thống MusicGen-VN.
- Hình 4.1: Kiến trúc mô hình: MusicGen-small, LoRA và bộ điều kiện F0.
- Hình 5.1: Giao diện chính của MusicGen-VN Studio.
- Hình 5.2: Chế độ so sánh LoRA, mô hình gốc và clip thật trong Studio.
- Hình 6.1: Train loss và val loss của run1 qua 20 epoch.
- Hình 6.2: Top-1 nhạc cụ theo cấu hình.
- Hình 6.3: Phổ Mel của âm thanh sinh bởi mô hình gốc, LoRA và clip thật.
- Hình 6.4: Val loss của run4 theo từng nhạc cụ và khi bỏ F0 hoặc Hz.

# CHƯƠNG 1: GIỚI THIỆU ĐỀ TÀI VÀ ĐẶT VẤN ĐỀ

## 1.1 Bối cảnh nghiên cứu

Âm nhạc truyền thống Việt Nam có nhiều nhạc cụ với đặc trưng âm học riêng. Đồ án tập trung vào ba nhạc cụ tiêu biểu:

- **Đàn bầu:** đàn một dây. Người chơi gảy để lấy bồi âm và dùng cần đàn uốn cao độ liên tục, tạo các nốt luyến và rung đặc trưng.
- **Đàn tranh:** đàn dây gảy nhiều dây (phổ biến 16–17 dây), âm vực rộng, tiếng gảy trong và tắt dần, có các kỹ thuật vuốt dây, rung, nhấn.
- **Sáo trúc:** nhạc cụ hơi bằng tre, âm sắc có tiếng hơi, các kỹ thuật luyến hơi và láy ngón.

Các mô hình sinh âm thanh và âm nhạc từ văn bản như MusicGen [1], AudioLDM [9] hay Stable Audio [11] cho phép tạo âm thanh từ một câu mô tả. Nếu mô hình sinh được âm sắc nhạc cụ dân tộc, các nhà sản xuất âm nhạc, làm phim hay trò chơi có thể tạo nhanh các đoạn nhạc cụ dân tộc làm chất liệu, và đây cũng là một cách số hóa âm sắc các nhạc cụ này.

## 1.2 Thách thức kỹ thuật

1. **Mô hình nền gần như không biết nhạc cụ Việt Nam.** Đo trên mô hình gốc `facebook/musicgen-small` với câu mô tả có tên nhạc cụ, bộ phân loại độc lập của nhóm (mục 6.1) chỉ nhận đúng 4,2% đoạn sinh là đàn bầu và 51% là đàn tranh; sáo trúc là ngoại lệ (97,9%), có lẽ vì mô hình đã học tiếng sáo nói chung.
2. **Không có dữ liệu cặp văn bản – âm thanh.** Các bản thu nhạc cụ dân tộc tồn tại dưới dạng bản thu dài, thường lẫn nhạc đệm hoặc giọng hát, không có câu mô tả kèm theo.
3. **Tài nguyên huấn luyện hạn chế.** Mô hình MusicGen-small có khoảng 587 triệu tham số (gồm bộ mã hóa văn bản T5 và EnCodec). Huấn luyện lại toàn bộ cần GPU lớn và dễ làm mô hình quên tri thức sẵn có khi dữ liệu chỉ có vài nghìn đoạn.
4. **Cao độ là đặc trưng quan trọng của nhạc cụ dân tộc** (đặc biệt là đàn bầu), nhưng MusicGen chỉ nhận điều kiện qua văn bản, không có cơ chế chỉ định cao độ theo thời gian.

## 1.3 Mục tiêu và phạm vi đề tài

Mục tiêu của đồ án là xây dựng hệ thống MusicGen-VN gồm: (1) một bộ dữ liệu văn bản – âm thanh cho ba nhạc cụ; (2) một mô hình MusicGen-small được tinh chỉnh bằng LoRA để sinh âm sắc ba nhạc cụ từ câu mô tả; (3) một cơ chế thử nghiệm điều khiển cao độ bằng đường F0; (4) một ứng dụng web để sinh, nghe và so sánh kết quả.

: Bảng 1.1. Phạm vi đề tài

| Hạng mục | Phạm vi |
|:--|:--|
| Nhạc cụ | Đàn bầu, đàn tranh, sáo trúc (độc tấu) |
| Độ dài đoạn âm thanh | 4,0 giây (200 bước mã EnCodec ở 50 Hz) |
| Định dạng âm thanh | WAV, mono, 32.000 Hz (tần số lấy mẫu của EnCodec trong MusicGen-small), chuẩn hóa −16 LUFS |
| Câu mô tả | Tiếng Anh. Bộ mã hóa T5 của MusicGen không xử lý được dấu tiếng Việt |
| Điều khiển | Nhạc cụ, âm vực, độ sáng âm sắc qua văn bản; cao độ theo thời gian qua đường F0 (thử nghiệm) |

## 1.4 Đối tượng và phương pháp nghiên cứu

- **Đối tượng nghiên cứu:** tín hiệu âm thanh độc tấu của ba nhạc cụ; mô hình ngôn ngữ âm thanh tự hồi quy trên mã rời rạc (MusicGen); kỹ thuật LoRA; các cơ chế điều kiện hóa (cross-attention, FiLM, CFG).
- **Phương pháp lý thuyết:** tìm hiểu xử lý tín hiệu âm thanh số, ước lượng F0, mô hình mã hóa âm thanh bằng RVQ, mô hình Transformer tự hồi quy và các phương pháp tinh chỉnh hiệu quả tham số.
- **Phương pháp thực nghiệm:** xây dựng pipeline dữ liệu có kiểm thử tự động; huấn luyện trên Kaggle với cấu hình ghi trong notebook; dò siêu tham số trước khi chốt; đánh giá bằng test loss, bộ phân loại nhạc cụ độc lập, FAD, độ chính xác cao độ và khảo sát người nghe; so sánh mọi kết quả với mô hình gốc trên cùng tập kiểm thử.

## 1.5 Đóng góp của đồ án và bố cục báo cáo

Đồ án có bốn đóng góp:

1. Một pipeline thu thập và xử lý dữ liệu bán tự động (cắt đoạn, ước lượng đường F0, sinh câu mô tả, nghe duyệt, chia tập chống rò rỉ theo bản thu và theo kênh), cùng bộ dữ liệu 1.808 đoạn công bố trên Hugging Face.
2. Một cấu hình LoRA nhỏ ($r = 4$, 786.432 tham số) cho MusicGen-small, được chọn qua dò tham số, cải thiện rõ độ giống nhạc cụ (Top-1 0,51 → 0,68) khi kiểm thử trên người chơi chưa gặp.
3. Một bộ điều kiện F0 theo thời gian (FiLM và token cao độ trong cross-attention) cùng loạt thí nghiệm có đối chứng cho thấy cách điều kiện hóa này không đủ để điều khiển cao độ, kèm phân tích nguyên nhân và hướng khắc phục.
4. Ứng dụng MusicGen-VN Studio chạy mô hình thật, hỗ trợ so sánh trực tiếp với mô hình gốc và clip thật.

Báo cáo gồm 7 chương: Chương 2 trình bày cơ sở lý thuyết; Chương 3 phân tích yêu cầu và thiết kế hệ thống; Chương 4 trình bày bốn đề xuất phương pháp; Chương 5 trình bày cài đặt; Chương 6 trình bày thực nghiệm và đánh giá; Chương 7 kết luận và nêu hướng phát triển.

# CHƯƠNG 2: CƠ SỞ LÝ THUYẾT VÀ TỔNG QUAN TÌNH HÌNH NGHIÊN CỨU

## 2.1 Cơ sở xử lý tín hiệu âm thanh số

Tín hiệu âm thanh được số hóa bằng cách lấy mẫu với tần số $f_s$ (trong đồ án là 32.000 Hz) và lượng tử hóa biên độ. Biến đổi Fourier thời gian ngắn (STFT) biểu diễn tín hiệu $x[n]$ theo thời gian và tần số:

$$X(m, \omega) = \sum_{n} x[n]\, w[n-m]\, e^{-j\omega n}$$

trong đó $w[n]$ là cửa sổ phân tích (Hann). Thang Mel mô phỏng độ nhạy phi tuyến của tai người theo tần số:

$$m = 2595 \log_{10}\left(1 + \frac{f}{700}\right)$$

Tần số cơ bản $F_0$ là tần số tương ứng với cao độ cảm nhận của một âm. Độ lệch giữa cao độ đo được và cao độ mục tiêu được tính bằng cent (100 cent bằng một nửa cung, 1200 cent bằng một quãng tám):

$$\Delta = 1200 \log_2\frac{F_{0,\text{đo}}}{F_{0,\text{mục tiêu}}}$$

Đồ án dùng thuật toán pYIN [8] để ước lượng F0 theo từng khung. pYIN cho cả giá trị F0 và xác suất khung đó có cao độ (voiced), nên phân biệt được khung có nốt với khung lặng hoặc tiếng ồn.

Độ to được chuẩn hóa theo chuẩn ITU-R BS.1770-4 [18] về −16 LUFS để các bản thu từ nhiều nguồn có mức âm lượng tương đương.

## 2.2 Mã hóa âm thanh bằng EnCodec và lượng tử hóa vector phần dư (RVQ)

EnCodec [2] là mạng mã hóa – giải mã tích chập nén sóng âm thành chuỗi vector tiềm ẩn, rồi lượng tử hóa mỗi vector bằng RVQ. Ở tầng thứ nhất, vector $\mathbf{z}$ được thay bằng vector mã gần nhất trong sổ mã $\mathcal{C}_1$; từ tầng thứ hai trở đi, mỗi tầng lượng tử hóa phần dư còn lại của tầng trước:

$$\mathbf{e}_{c_k} = \arg\min_{\mathbf{e} \in \mathcal{C}_k} \lVert \mathbf{r}_{k-1} - \mathbf{e} \rVert^2, \qquad \mathbf{r}_k = \mathbf{r}_{k-1} - \mathbf{e}_{c_k}, \qquad \hat{\mathbf{z}} = \sum_{k=1}^{K} \mathbf{e}_{c_k}$$

Với EnCodec dùng trong MusicGen-small: tần số lấy mẫu 32 kHz, 50 khung mỗi giây, $K = 4$ sổ mã, mỗi sổ 2048 mã. Một đoạn 4 giây (128.000 mẫu) được biểu diễn bằng ma trận mã số nguyên kích thước $4 \times 200$.

## 2.3 MusicGen

MusicGen [1] là mô hình Transformer [5] tự hồi quy sinh các mã EnCodec. Câu mô tả được mã hóa bằng T5-base [4] (đóng băng), chiếu lên không gian ẩn của decoder và đưa vào decoder qua cross-attention. Để sinh $K = 4$ sổ mã mà vẫn chỉ cần một bước dự đoán cho mỗi khung, MusicGen dùng *delay pattern*: sổ mã thứ $k$ được dịch trễ $k - 1$ bước, nên ở mỗi bước mô hình dự đoán đồng thời 4 mã thuộc 4 khung thời gian liền nhau. Khi huấn luyện, nhãn phải được sắp theo đúng delay pattern này; nếu không, mô hình học một bài toán khác với bài toán lúc sinh.

Mô hình được huấn luyện bằng teacher forcing: tại bước $t$, decoder nhận các mã thật của các bước trước và tối ưu cross-entropy trên mã của bước $t$:

$$\mathcal{L}_{CE} = -\frac{1}{T K}\sum_{t=1}^{T}\sum_{k=1}^{K} \log P\left(c_{t,k} \mid c_{<t},\ \mathbf{E}_{\text{text}}\right)$$

Khi sinh, MusicGen dùng Classifier-Free Guidance (CFG) [6]: mỗi bước tính logits có điều kiện và không điều kiện (câu mô tả rỗng) rồi kết hợp:

$$\ell = \ell_{\text{uncond}} + \gamma\,(\ell_{\text{cond}} - \ell_{\text{uncond}})$$

Để CFG hoạt động, khi huấn luyện cần bỏ điều kiện văn bản ngẫu nhiên với một xác suất nhỏ (condition dropout). MusicGen còn có biến thể `musicgen-melody` nhận thêm điều kiện giai điệu dưới dạng chromagram [1].

: Bảng 2.1. Các thông số của `facebook/musicgen-small` (đếm trực tiếp từ checkpoint công bố)

| Thành phần | Thông số |
|:--|:--|
| Decoder Transformer | 24 khối, 16 đầu attention, chiều ẩn 1024, FFN 4096; khoảng 419,6 triệu tham số (gồm embedding và 4 đầu dự đoán) |
| Bộ mã hóa văn bản | T5-base, 768 chiều, khoảng 109,6 triệu tham số, chiếu lên 1024 chiều |
| EnCodec | 32 kHz, 50 khung/giây, 4 sổ mã × 2048, khoảng 56,9 triệu tham số |
| Tổng | khoảng 586,9 triệu tham số |

## 2.4 Tinh chỉnh hiệu quả tham số: LoRA

LoRA [3] giả định phần thay đổi trọng số khi thích ứng mô hình sang một miền hẹp có hạng thấp. Với ma trận chiếu gốc $\mathbf{W}_0 \in \mathbb{R}^{d \times k}$ (được đóng băng), LoRA học hai ma trận nhỏ:

$$\mathbf{W} = \mathbf{W}_0 + \frac{\alpha}{r}\,\mathbf{B}\mathbf{A}, \qquad \mathbf{A} \in \mathbb{R}^{r \times k},\ \mathbf{B} \in \mathbb{R}^{d \times r},\ r \ll \min(d, k)$$

$\mathbf{B}$ được khởi tạo bằng 0 nên lúc bắt đầu huấn luyện mô hình giống hệt mô hình gốc. Với $d = k = 1024$ và $r = 4$, mỗi ma trận chiếu chỉ thêm $2 \times 1024 \times 4 = 8.192$ tham số. Đồ án dùng thư viện PEFT [20] của Hugging Face để gắn LoRA.

## 2.5 Điều kiện hóa bằng FiLM

FiLM [7] điều biến trạng thái ẩn $\mathbf{h}_t$ bằng một phép biến đổi affine sinh ra từ tín hiệu điều kiện $\mathbf{c}_t$:

$$\hat{\mathbf{h}}_t = \boldsymbol{\gamma}(\mathbf{c}_t) \odot \mathbf{h}_t + \boldsymbol{\beta}(\mathbf{c}_t)$$

Trong đồ án, tín hiệu điều kiện là đường F0 theo thời gian, nên mỗi khung có $\boldsymbol{\gamma}, \boldsymbol{\beta}$ riêng.

## 2.6 Các chỉ số đánh giá âm thanh sinh

- **FAD** [13] đo khoảng cách Fréchet giữa phân phối embedding của âm thanh sinh và âm thanh thật (giả định phân phối chuẩn nhiều chiều). Giá trị phụ thuộc mạnh vào mô hình embedding: bản gốc dùng VGGish [15]; các nghiên cứu sau cho thấy embedding như CLAP phù hợp hơn với âm nhạc [14]. Vì vậy FAD chỉ nên so sánh giữa các cấu hình đo cùng cách, không so với số của công trình khác.
- **CLAP** [12] học chung không gian embedding cho văn bản và âm thanh. Đồ án dùng embedding âm thanh của CLAP để huấn luyện bộ phân loại nhạc cụ và tính FAD.
- **Độ chính xác cao độ (RPA)**: tỉ lệ khung có cao độ mà F0 đo được lệch dưới 50 cent so với F0 mục tiêu.
- **MOS**: điểm cảm quan trung bình do người nghe chấm trên thang 1–5.

## 2.7 Tổng quan các nghiên cứu liên quan

: Bảng 2.2. So sánh một số mô hình sinh âm thanh từ văn bản

| Mô hình | Cách sinh | Điều kiện | Ghi chú với đề tài |
|:--|:--|:--|:--|
| AudioLDM / AudioLDM 2 [9], [10] | Khuếch tán tiềm ẩn | Embedding CLAP / ngôn ngữ | Cần nhiều bước khử nhiễu; tinh chỉnh tốn tài nguyên hơn |
| MusicGen [1] | Transformer tự hồi quy trên mã EnCodec | Văn bản T5; bản melody thêm chromagram | Có bản small chạy được trên GPU 16 GB; có sẵn trong Transformers |
| Stable Audio [11] | Khuếch tán (DiT) trên không gian VAE | Văn bản + thời lượng | Mô hình lớn, chi phí tinh chỉnh cao |

Nhóm chọn MusicGen-small vì: là mô hình âm nhạc có điều kiện văn bản được công bố mở; có sẵn trong thư viện Transformers [19] nên gắn LoRA bằng PEFT không cần sửa mã mô hình; kích thước vừa với GPU T4 miễn phí của Kaggle. Nhóm chưa tìm thấy công trình công bố nào tinh chỉnh mô hình sinh âm nhạc từ văn bản cho nhạc cụ dân tộc Việt Nam [cần tiếp tục khảo sát và bổ sung trích dẫn]{custom-style="Todo"}.

## 2.8 Các khoảng trống nghiên cứu

1. **Thiếu dữ liệu cặp văn bản – âm thanh** cho nhạc cụ dân tộc Việt Nam.
2. **Thích ứng mô hình lớn trên dữ liệu nhỏ** mà không làm mất khả năng sẵn có của mô hình.
3. **Thiếu cơ chế ràng buộc cao độ** trong mô hình chỉ nhận điều kiện văn bản.
4. **Cao độ của nhạc cụ dân tộc biến thiên liên tục** (luyến, rung, nhấn), nên một nhãn nốt tĩnh cho cả đoạn không mô tả đủ.

Bốn đề xuất ở Chương 4 lần lượt nhắm vào bốn khoảng trống này.

## 2.9 Công nghệ sử dụng

- **Mô hình và huấn luyện:** PyTorch, Hugging Face Transformers [19], PEFT [20]; huấn luyện trên Kaggle (GPU NVIDIA T4 16 GB).
- **Xử lý âm thanh:** librosa [17] (pYIN, phổ Mel), pyloudnorm (LUFS), soundfile, torchaudio (dịch cao độ); yt-dlp để tải âm thanh.
- **Dữ liệu:** Hugging Face Hub lưu bộ dữ liệu theo định dạng AudioFolder, có ghim phiên bản (revision).
- **Giao diện:** Streamlit cho công cụ duyệt dữ liệu; FastAPI và JavaScript thuần cho Web Studio.

# CHƯƠNG 3: PHÂN TÍCH BÀI TOÁN VÀ THIẾT KẾ KIẾN TRÚC HỆ THỐNG

## 3.1 Đặc tả yêu cầu hệ thống

Bảng 3.1 liệt kê các yêu cầu đặt ra trong khung đồ án và mức độ hệ thống hiện tại đáp ứng. Các yêu cầu chưa đạt được giữ lại để làm rõ khoảng cách giữa mục tiêu và kết quả.

: Bảng 3.1. Yêu cầu chức năng (FR) và phi chức năng (NFR), kèm mức độ đáp ứng

| Mã | Yêu cầu | Mức độ đáp ứng |
|:--|:--|:--|
| FR-01 | Nhận câu mô tả tự do | Một phần: chỉ tiếng Anh, vì bộ tách từ của T5 không giữ được dấu tiếng Việt. Muốn nhận tiếng Việt cần thêm bước dịch |
| FR-02 | Chọn nhạc cụ và cao độ | Chọn nhạc cụ: đạt. Đặt cao độ: giao diện có, nhưng mô hình chưa bám theo cao độ mục tiêu (mục 6.5) |
| FR-03 | Đổi adapter LoRA theo nhạc cụ | Thay đổi thiết kế: một adapter chung cho cả ba nhạc cụ, nhạc cụ được chọn qua câu mô tả |
| FR-04 | Nghe trực tiếp và tải file WAV | Đạt |
| FR-05 | Hiển thị phổ Mel | Đạt, kèm đường F0 đo được và F0 mục tiêu |
| NFR-01 | Sinh 4 giây âm thanh trong ≤ 4 giây trên GPU T4 | Chưa đạt khi sinh từng đoạn: khoảng 7,5 giây trên T4. Sinh theo lô 16 đoạn: 0,52–0,58 giây mỗi đoạn (mục 6.7) |
| NFR-02 | Không có tiếng lách tách, SNR ≥ 35 dB | Chưa đo. Không có bản thu sạch tương ứng để tính SNR cho âm thanh sinh |
| NFR-03 | File adapter ≤ 50 MB | Đạt: 19,2 MB |
| NFR-04 | Chạy ổn định, không rò rỉ bộ nhớ GPU | [Chưa có phép đo kéo dài; sẽ bổ sung]{custom-style="Todo"} |

## 3.2 Kiến trúc tổng thể

Hệ thống gồm ba phần chạy độc lập, nối với nhau qua bộ dữ liệu trên Hugging Face và file checkpoint (Hình 3.1):

1. **Pipeline dữ liệu** (`src/`): tải âm thanh từ YouTube, cắt đoạn, trích đặc trưng, sinh câu mô tả, nghe duyệt qua giao diện Streamlit, chia tập, xuất bộ dữ liệu và tải lên Hugging Face.
2. **Huấn luyện và đánh giá** (`notebooks/`, chạy trên Kaggle): nạp bộ dữ liệu theo phiên bản được ghim, huấn luyện LoRA và bộ điều kiện F0, đánh giá, lưu checkpoint kèm file cấu hình `.json`.
3. **MusicGen-VN Studio** (`src/gui/`): ứng dụng web nạp checkpoint, dựng lại đúng kiến trúc từ file `.json` và sinh âm thanh theo yêu cầu người dùng.

![Hình 3.1. Kiến trúc tổng thể hệ thống MusicGen-VN](figures/system_overview.png){width=100%}

Bên trong mô hình, luồng xử lý gồm ba tầng (chi tiết ở Hình 4.1):

1. **Tầng điều kiện:** câu mô tả đi qua T5-base đóng băng (768 chiều), được chiếu lên 1024 chiều; đường F0 mục tiêu đi qua bộ điều kiện F0.
2. **Tầng Transformer tự hồi quy:** 24 khối decoder của MusicGen-small, trọng số gốc đóng băng; LoRA gắn vào self-attention và cross-attention; FiLM điều biến đầu ra mỗi khối theo F0. Decoder sinh lần lượt 200 bước mã RVQ theo delay pattern.
3. **Tầng giải mã:** decoder của EnCodec chuyển ma trận mã $4 \times 200$ thành sóng âm 32 kHz dài 4 giây.

## 3.3 Luồng xử lý khi sinh âm thanh

Trình tự xử lý một yêu cầu trong Studio:

1. Người dùng chọn nhạc cụ, kiểu cao độ (để mô hình tự chọn, giữ một nốt, luyến hai nốt, rung) và chế độ (LoRA, mô hình gốc, hoặc so sánh cả hai).
2. Trình duyệt gửi yêu cầu tới `POST /api/generate` của máy chủ FastAPI.
3. Máy chủ dựng câu mô tả (mặc định là câu huấn luyện của nhạc cụ đó) và đường F0 mục tiêu 200 khung theo kiểu cao độ: giữ nốt là đường thẳng; luyến giữ nốt đầu khoảng 15% thời gian rồi trượt theo thang logarit tần số; rung dao động ±35 cent ở 5,5 Hz. Khi không đặt cao độ, đường F0 là lưới 0, tức "không có mục tiêu".
4. Bộ điều kiện F0 tính hệ số FiLM và token cao độ; mô hình sinh mã với CFG $\gamma = 3{,}5$, nhiệt độ 1,0, top-k 250.
5. EnCodec giải mã thành sóng âm, lưu file WAV vào `outputs/studio/`.
6. Máy chủ tính phổ Mel và đo lại F0 của âm thanh vừa sinh bằng pYIN, trả về cho trình duyệt cùng độ lệch cent so với mục tiêu.
7. Trình duyệt vẽ dạng sóng, phổ Mel, đường F0 đo được và F0 mục tiêu lên canvas.

Ở chế độ so sánh, bước 4–6 chạy hai lần (có và không có LoRA, cùng seed) và trả thêm một clip thật cùng nhạc cụ để đối chiếu.

## 3.4 Thiết kế pipeline dữ liệu và giao thức chống rò rỉ

Mỗi bản thu được cắt thành các đoạn 4 giây gối nhau 50%, nên hai đoạn liền kề có chung 2 giây âm thanh. Nếu chia ngẫu nhiên theo đoạn, tập kiểm thử sẽ chứa âm thanh gần như trùng với tập huấn luyện. Pipeline áp dụng ba quy tắc chia tập:

1. **Theo bản thu:** mọi đoạn của cùng một bản thu (`source_id`) nằm trong cùng một tập. Quy tắc này được kiểm tra ở bước đề xuất chia tập và kiểm tra lại khi xuất dữ liệu.
2. **Theo nhạc cụ:** tỉ lệ 80/10/10 được tính riêng cho từng nhạc cụ. Phiên bản đầu chia trên toàn bộ dữ liệu nên tập validation và test chỉ có sáo trúc (xem run1, run2 ở mục 6.2).
3. **Theo kênh YouTube:** các video cùng kênh thường cùng người chơi, cùng phòng thu và cùng cây đàn, nên được xếp vào cùng một tập. Nhờ đó, với đàn bầu và đàn tranh, tập validation và test là người chơi không có trong tập huấn luyện. Sáo trúc hiện chỉ có một kênh nên chưa áp dụng được quy tắc này.

Ngoài ra, tập validation và test chỉ giữ các đoạn không chồng nhau để tránh đếm cùng một đoạn âm thanh hai lần khi đánh giá.

: Bảng 3.2. Phân bố dữ liệu theo nhạc cụ và tập (phiên bản 28/11/2026, revision `4e97fc5`; số đoạn / số bản thu)

| Nhạc cụ | Train | Validation | Test | Kênh: train → validation → test |
|:--|--:|--:|--:|:--|
| Đàn bầu | 382 / 5 | 75 / 2 | 70 / 1 | Huyền Ly, Đàn Hương → Đức Mỏng → Nguyên Khải |
| Đàn tranh | 753 / 4 | 83 / 3 | 57 / 2 | Hải Phượng → Đàn Hương → Huyền Ly |
| Sáo trúc | 348 / 8 | 15 / 1 | 25 / 2 | Cả ba tập cùng kênh "Sáo Trúc Tây Bắc" |
| **Tổng** | **1.483 / 17** | **173 / 6** | **152 / 5** | 28 bản thu, 9 kênh |

Tập đánh giá còn nhỏ (15–83 đoạn mỗi nhạc cụ mỗi tập), nên kết quả theo từng nhạc cụ có độ dao động đáng kể. Kết quả của sáo trúc lạc quan hơn thực tế vì tập test cùng người chơi với tập huấn luyện.

## 3.5 Thiết kế câu mô tả điều khiển

Khung đồ án đề xuất câu mô tả gồm 4 thành phần: `[nhạc cụ] + [nốt / F0] + [âm sắc] + [kỹ thuật diễn tấu]`. Khi cài đặt, nhóm điều chỉnh như sau:

- **Ngôn ngữ:** chỉ dùng tiếng Anh, vì T5 không giữ được dấu tiếng Việt. Tên nhạc cụ được viết kèm giải thích, ví dụ *"the Vietnamese dan bau, a traditional single-string zither (monochord)"*.
- **Câu mô tả trong bộ dữ liệu (`captions_en`):** sinh từ các thuộc tính đo được, không chứa số Hz. Âm vực, tốc độ, độ sáng và độ to được chia thành ba mức (tam phân vị) trong từng nhạc cụ, với ngưỡng lấy từ tập huấn luyện. Ví dụ: *"A solo recording of the Vietnamese dan bau ... in the low register, slow, with vibrato."* Kỹ thuật diễn tấu chỉ được ghi khi đo được (rung 4–8 Hz) hoặc khi người duyệt đã xác nhận.
- **Câu mô tả khi huấn luyện:** `[nhạc cụ], note <tên nốt> at <Hz> Hz, <âm sắc>, <kỹ thuật>.` Mỗi thành phần sau tên nhạc cụ được giữ với một xác suất (Hz: 0,7; âm sắc: 0,6; kỹ thuật: 0,6), và 20% số mẫu dùng câu `captions_en` của bộ dữ liệu. Việc bỏ ngẫu nhiên từng phần giúp mô hình chạy được với câu ngắn chỉ có tên nhạc cụ, là câu mặc định trong Studio.

# CHƯƠNG 4: ĐỀ XUẤT PHƯƠNG PHÁP NGHIÊN CỨU

Chương này trình bày bốn đề xuất tương ứng với bốn khoảng trống ở mục 2.8. Mỗi đề xuất gồm thiết kế ban đầu, những điều chỉnh khi cài đặt và lý do; kết quả kiểm chứng được trình bày ở Chương 6.

## 4.1 Đề xuất 1: Pipeline xây dựng dữ liệu và gán nhãn

Do bộ dữ liệu `NTQAI/Vietnamese-Traditional-Music` dự kiến ban đầu không phù hợp [cần ghi rõ lý do cụ thể: định dạng, độ dài, nhạc đệm hay giấy phép]{custom-style="Todo"}, nhóm tự xây dựng bộ dữ liệu từ các bản thu độc tấu trên YouTube. Pipeline gồm 5 bước:

1. **Tải và chuẩn hóa:** tải âm thanh bằng yt-dlp, chuyển về mono 32 kHz, chuẩn hóa độ to về −16 LUFS theo ITU-R BS.1770-4. Tần số 32 kHz được chọn vì đây là tần số EnCodec của MusicGen-small dùng; khung đồ án ban đầu ghi 24 kHz là không khớp với mô hình này.
2. **Cắt đoạn và lọc:** cửa sổ 4,0 giây, bước nhảy 2,0 giây. Loại đoạn có năng lượng RMS dưới 0,015 và đoạn có quá ít khung có cao độ. Để loại các đoạn lẫn nhạc đệm, nhóm dùng **tỉ lệ năng lượng hài âm**: phần năng lượng phổ nằm trên các vạch hài âm của F0 đo được. Âm thanh độc tấu một bè có tỉ lệ này cao; khi có nhạc đệm, năng lượng rải ra ngoài các vạch hài âm nên tỉ lệ giảm. Cách này thay cho tiêu chí SNR ≥ 25 dB trong khung đồ án, vì không có bản thu sạch để tính SNR.
3. **Ước lượng đường F0:** chạy pYIN với dải tìm kiếm riêng cho từng nhạc cụ: đàn bầu A2–C6 (110–1047 Hz), đàn tranh G2–C7 (98–2093 Hz), sáo trúc G3–C7 (196–2093 Hz). Kết quả là đường F0 200 giá trị (50 khung/giây, trùng lưới khung của EnCodec; 0 là khung không có cao độ), đã loại các điểm nhiễu ngắn và lỗi nhảy quãng tám đơn lẻ. Từ đường F0 tính thêm các thuộc tính ước lượng: số nốt, hướng giai điệu, có rung hay không, mật độ khởi âm.
4. **Sinh câu mô tả** như mục 3.5.
5. **Nghe duyệt, chia tập, xuất dữ liệu:** người duyệt nghe từng đoạn trên giao diện Streamlit và chọn giữ, loại hoặc để chờ. Chỉ đoạn được duyệt mới được xuất. Chia tập theo mục 3.4. Khi xuất, mỗi file được kiểm tra đúng định dạng WAV, mono, 32.000 Hz, 128.000 mẫu.

Với 11 bản thu bổ sung sau cùng (6 đàn bầu, 5 đàn tranh), nhóm thống nhất duyệt tự động bằng ngưỡng tỉ lệ hài âm (đàn bầu ≥ 0,72; đàn tranh ≥ 0,65). Các ngưỡng này lấy từ phân bố của các bản thu đã được người duyệt; các đoạn duyệt tự động được đánh dấu riêng trong metadata. Hai video lẫn nhạc đệm bị loại khỏi bộ dữ liệu.

## 4.2 Đề xuất 2: Tinh chỉnh LoRA trên các khối attention của MusicGen

LoRA được gắn vào decoder theo thiết kế trong khung đồ án:

- **Self-attention:** ma trận chiếu query và value, nhằm thích ứng cách mô hình nối tiếp các mã âm thanh (chuyển nốt, rung, tắt dần):
  $$\mathbf{W}'_q = \mathbf{W}_{0,q} + \tfrac{\alpha}{r}\mathbf{B}_q\mathbf{A}_q, \qquad \mathbf{W}'_v = \mathbf{W}_{0,v} + \tfrac{\alpha}{r}\mathbf{B}_v\mathbf{A}_v$$
- **Cross-attention:** ma trận chiếu key và value của phía văn bản, nhằm gắn tên nhạc cụ trong câu mô tả với âm sắc tương ứng:
  $$\mathbf{W}'_k = \mathbf{W}_{0,k} + \tfrac{\alpha}{r}\mathbf{B}_k\mathbf{A}_k, \qquad \mathbf{W}'_v = \mathbf{W}_{0,v} + \tfrac{\alpha}{r}\mathbf{B}_v\mathbf{A}_v$$

Hai lần chạy đầu (run1, run2) gắn LoRA vào cả q, k, v của cả hai loại attention do cấu hình theo tên module của PEFT khớp rộng hơn dự kiến; từ run3, nhóm dùng biểu thức chính quy để gắn đúng như thiết kế.

**Chọn hạng $r$.** Khung đồ án chọn $r = 16$, $\alpha = 32$. Nhóm dò $r \in \{4, 8, 16, 32\}$ với hai cách gắn và ba tốc độ học $\{5 \times 10^{-5}, 10^{-4}, 2 \times 10^{-4}\}$: mọi cấu hình chênh nhau không quá 0,004 val loss, nằm trong mức dao động giữa các lần chạy. Nhóm chọn cấu hình nhỏ nhất $r = 4$, $\alpha = 8$, dropout LoRA 0,05.

**Các điều chỉnh khi huấn luyện:**

- **Tắt dropout 0,1 của decoder gốc:** khi để dropout, val loss tăng từ 3,95 lên 6,73.
- **Bỏ điều kiện văn bản với xác suất 0,1** (condition dropout), để CFG hoạt động đúng khi sinh.
- **Chọn checkpoint theo trung bình val loss của từng nhạc cụ**, thay vì trung bình trên tất cả đoạn, để đàn tranh (nhiều dữ liệu nhất) không lấn át.
- **Lấy mẫu cân bằng theo nhạc cụ khi huấn luyện:** trọng số mỗi đoạn tỉ lệ $1/\sqrt{n_{\text{nhạc cụ}}}$.

: Bảng 4.1. Số tham số huấn luyện so với mô hình gốc (đếm từ checkpoint run4)

| Thành phần | Số tham số | Tỉ lệ so với toàn mô hình (586,9 triệu) |
|:--|--:|--:|
| LoRA $r = 4$ (q, v self-attention; k, v cross-attention; 24 khối) | 786.432 | 0,13% |
| Bộ điều kiện F0 (mục 4.4) | 1.999.872 | 0,34% |
| **Tổng tham số huấn luyện** | **2.786.304** | **0,47%** |
| Tham số đóng băng | khoảng 586,9 triệu | 100% |

Để đối chiếu: cấu hình $r = 16$ gắn vào q, k, v của cả hai loại attention (run1, run2) có 4.718.592 tham số LoRA.

## 4.3 Đề xuất 3: Ghi tần số vào câu mô tả và Classifier-Free Guidance

Đề xuất 3 kiểm tra một cách đơn giản để đưa cao độ vào mô hình: ghi tên nốt và tần số vào câu mô tả, ví dụ *"note C4 at 261.6 Hz"*, với giả thuyết T5 sẽ liên kết chuỗi số này với cao độ. Tên nốt và tần số lấy từ trung vị đường F0 của đoạn. Khi sinh, mô hình dùng CFG với $\gamma = 3{,}5$ như công thức ở mục 2.3.

Cách tiếp cận này có hai hạn chế đã biết trước: T5 không được huấn luyện để hiểu giá trị số, và một tần số duy nhất không mô tả được đoạn 4 giây có nhiều nốt. Kết quả đo ở mục 6.5 xác nhận cả hai hạn chế này.

## 4.4 Đề xuất 4: Điều kiện hóa theo quỹ đạo cao độ $F_0(t)$

### 4.4.1 Biểu diễn đường F0

Đường F0 200 khung của mỗi đoạn được chuyển sang thang bán cung chuẩn hóa quanh nốt Đô quãng 4 (C4, MIDI 60), kèm cờ có cao độ:

$$s(t) = \frac{\text{midi}(F_0(t)) - 60}{12}, \qquad \text{midi}(f) = 69 + 12\log_2\frac{f}{440}, \qquad v(t) \in \{0, 1\}$$

Các khoảng không có cao độ ngắn (tối đa 5 khung, tức 100 ms) được lấp bằng nội suy cubic spline; các khoảng dài hơn giữ $s(t) = 0$, $v(t) = 0$. Đầu vào là ma trận $\mathbf{P} = [\mathbf{s}; \mathbf{v}] \in \mathbb{R}^{2 \times 200}$. Ma trận toàn 0 nghĩa là "không đặt cao độ"; khi huấn luyện, đường F0 được thay bằng ma trận 0 với xác suất 0,3 để mô hình vẫn sinh được khi người dùng không đặt cao độ.

### 4.4.2 Bộ mã hóa đường F0

`F0Conditioner` gồm 3 tầng tích chập một chiều, mỗi tầng có kernel 5, 256 kênh, hàm kích hoạt GELU và LayerNorm:

$$\mathbf{H}^{(l)} = \text{LayerNorm}\left(\text{GELU}\left(\text{Conv1D}_{k=5}\left(\mathbf{H}^{(l-1)}\right)\right)\right), \quad l = 1, 2, 3, \qquad \mathbf{H}^{(0)} = \mathbf{P}$$

Đầu ra $\mathbf{H} \in \mathbb{R}^{256 \times 200}$ giữ nguyên độ phân giải thời gian 200 khung và được dùng theo hai đường (Hình 4.1).

![Hình 4.1. Kiến trúc mô hình: MusicGen-small đóng băng, LoRA và bộ điều kiện F0 (FiLM và token cao độ)](figures/model_architecture.png){width=100%}

### 4.4.3 Điều biến FiLM theo từng khung

Hai tích chập $1 \times 1$ chiếu $\mathbf{H}$ lên 1024 chiều để tạo hệ số tỉ lệ và độ dịch cho mỗi khung, áp lên đầu ra của mọi khối decoder:

$$\boldsymbol{\gamma}_t = 1 + \varepsilon \tanh\left(\mathbf{W}_\gamma \mathbf{h}_{t+3}\right), \qquad \boldsymbol{\beta}_t = \varepsilon\, \mathbf{W}_\beta \mathbf{h}_{t+3}, \qquad \hat{\mathbf{z}}_t = \boldsymbol{\gamma}_t \odot \mathbf{z}_t + \boldsymbol{\beta}_t$$

với $\varepsilon = 0{,}5$, tức hệ số tỉ lệ nằm trong khoảng $[0{,}5;\ 1{,}5]$. $\mathbf{W}_\gamma$ và $\mathbf{W}_\beta$ được khởi tạo bằng 0, nên lúc bắt đầu FiLM là phép đồng nhất và mô hình giống mô hình gốc. Vị trí $t$ dùng đặc trưng F0 của khung $t + 3$ (tham số nhìn trước 3 khung), nhằm bù độ lệch tối đa 3 bước giữa sổ mã đầu và sổ mã cuối do delay pattern.

### 4.4.4 Token cao độ trong cross-attention

Đặc trưng $\mathbf{H}$ được gộp theo thời gian bằng tích chập bước 8, tạo 25 token (mỗi token ứng với 160 ms), chiếu lên 1024 chiều và cộng embedding vị trí học được. 25 token này được nối sau các token văn bản của T5 (đã chiếu lên 1024 chiều), để cross-attention của mọi khối có thể truy vấn trực tiếp cao độ ở từng thời điểm. Với 50 token (bước gộp 4), val loss ngay lúc khởi tạo tăng 0,23 do attention bị phân tán sang token mới, nên nhóm dùng 25 token. Với 25 token, mức tăng lúc khởi tạo là 0,145, và mô hình xuống dưới mức mô hình gốc từ epoch 3 (Hình 6.4).

### 4.4.5 Các kỹ thuật buộc mô hình dùng F0

Các thí nghiệm đầu (mục 6.5) cho thấy mô hình gần như bỏ qua F0. Nhóm thử thêm hai kỹ thuật:

- **Làm nhiễu lịch sử:** thay ngẫu nhiên 30% số bước đầu vào của teacher forcing bằng mã ngẫu nhiên (nhãn giữ nguyên), để mô hình không thể chép cao độ từ các bước trước mà phải dựa vào F0. Ý tưởng gần với scheduled sampling [16].
- **Tăng cường bằng dịch cao độ:** mỗi đoạn huấn luyện, với xác suất 0,5, được thay bằng bản dịch ±1 hoặc ±2 bán cung (đường F0 và tần số trong câu mô tả dịch theo). Mục đích là để cùng một âm sắc xuất hiện ở nhiều cao độ, buộc mô hình tách âm sắc khỏi cao độ và lấy cao độ từ F0.

### 4.4.6 Các phần của thiết kế ban đầu chưa thực hiện

- **Token kỹ thuật diễn tấu** (`[uon_can]`, `[rung_can]`, `[vuot_day]`, `[luyen_hoi]`, `[phi_ngon]`): chưa làm, vì bộ dữ liệu chưa có nhãn kỹ thuật diễn tấu theo đoạn, và T5 đóng băng không học được embedding cho token mới. Hiện câu mô tả chỉ ghi *"with vibrato"* khi đo được rung.
- **Hàm mất mát cao độ $\mathcal{L}_{\text{pitch}}$ và $\mathcal{L}_{\text{smooth}}$:** chưa dùng. Để tính hai thành phần này cần giải mã mã RVQ ra sóng âm và ước lượng F0 một cách khả vi ở mỗi bước huấn luyện. Mô hình chỉ được huấn luyện bằng $\mathcal{L}_{CE}$.

## 4.5 Phân tích chi phí tính toán

- **Tham số:** tổng tham số huấn luyện là 2,79 triệu (0,47% mô hình), trong đó bộ điều kiện F0 chiếm 2,0 triệu. Con số 0,38 triệu tham số trong khung đồ án ban đầu không tính các lớp chiếu lên 1024 chiều của FiLM và token cao độ.
- **Độ phức tạp:** bộ điều kiện F0 là tích chập một chiều trên chuỗi cố định 200 khung, chi phí tuyến tính theo độ dài và chỉ chạy một lần cho mỗi đoạn trước khi sinh. 25 token cao độ làm dài thêm chuỗi khóa của cross-attention, so với vài chục token văn bản.
- **Thời gian huấn luyện:** sau khi lưu sẵn mã EnCodec của toàn bộ dữ liệu (kể cả các bản dịch cao độ), mỗi epoch trên T4 mất 76–77 giây. Ở run1, EnCodec và pYIN chạy trong vòng huấn luyện, mỗi epoch mất 22–37 phút.
- **Dung lượng checkpoint:** 19,2 MB. Trong đó PEFT lưu hai bản của bộ điều kiện F0 (bản gốc và bản huấn luyện) do cơ chế `modules_to_save`; phần LoRA chỉ khoảng 3,1 MB.

# CHƯƠNG 5: XÂY DỰNG VÀ CÀI ĐẶT HỆ THỐNG

## 5.1 Môi trường thực nghiệm

- **Huấn luyện và đánh giá:** Kaggle Notebook, 1 GPU NVIDIA T4 (16 GB), PyTorch 2.11, Transformers 4.45.2, PEFT 0.13. Khóa truy cập Hugging Face được lấy từ Kaggle Secrets, không ghi trong mã.
- **Phát triển pipeline và chạy Studio:** MacBook Pro Apple M2 Pro 16 GB (chạy mô hình trên CPU), Python 3.11, Transformers 5.19; máy Windows có GPU NVIDIA MX570 [bổ sung cấu hình máy của bạn cùng nhóm]{custom-style="Todo"}.
- **Quản lý mã nguồn:** Git, hai nhánh làm việc của hai thành viên.

## 5.2 Cài đặt pipeline dữ liệu

Pipeline được viết thành các mô-đun Python trong `src/preprocess/`: `audio_io` (nạp, chuẩn hóa LUFS), `segmenter` (cắt và lọc đoạn), `pitch_features` (đường F0 và thuộc tính), `solo_check` (tỉ lệ năng lượng hài âm), `captions` (câu mô tả), `instruments` (nguồn duy nhất cho tên nhạc cụ và dải pYIN), `review` (áp dụng kết quả nghe duyệt). Các bước chia tập (`dataset_splits.py`), xuất (`export_hf_dataset.py`) và tải lên Hugging Face (`upload_hf_dataset.py`) là các bước riêng, chạy khi người dùng chủ động gọi.

Do metadata được sửa nhiều lần qua giao diện duyệt, mọi thao tác ghi đều theo cùng một quy trình: đọc dấu phiên bản của dữ liệu trước khi sửa, từ chối ghi nếu dữ liệu trên đĩa đã thay đổi, sao lưu bản cũ vào `review_backups/`, ghi nguyên tử và khôi phục nếu ghi lỗi giữa chừng. Mã đoạn và đường dẫn tệp được kiểm tra để chống truy cập ra ngoài thư mục nguồn. Pipeline có 62 ca kiểm thử tự động (`tests/`), chạy trên dữ liệu tạm và API giả lập.

## 5.3 Cài đặt mô hình MusicGen tích hợp LoRA và bộ điều kiện F0

Cấu hình LoRA của run4 (rút gọn từ hàm `build_model` trong notebook):

```python
target = r".*\.self_attn\.(q_proj|v_proj)|.*\.encoder_attn\.(k_proj|v_proj)"
model.decoder.f0_conditioner = F0Conditioner(hidden=1024, channels=256, eps=0.5,
                                             film=True, cross=True, stride=8)
cfg = LoraConfig(r=4, lora_alpha=8, lora_dropout=0.05, bias="none", target_modules=target,
                 modules_to_save=["f0_conditioner"])
model.decoder = get_peft_model(model.decoder, cfg)
```

Bộ điều kiện F0 được gắn làm thuộc tính của decoder trước khi gọi `get_peft_model` và khai báo trong `modules_to_save`, để PEFT giữ nó ở chế độ huấn luyện và lưu cùng checkpoint. FiLM và token cao độ được đưa vào mô hình bằng *hook* của PyTorch, không sửa mã nguồn thư viện:

- `forward_hook` trên mỗi khối decoder áp FiLM lên đầu ra. Một bộ đếm vị trí cắt đúng đoạn hệ số FiLM tương ứng với các bước đang xử lý, nên cùng một cơ chế chạy được cả khi huấn luyện (cả chuỗi một lần) và khi sinh tự hồi quy (mỗi lần một bước, có KV-cache).
- `forward_pre_hook` trên decoder nối 25 token cao độ vào chuỗi trạng thái của bộ mã hóa văn bản.
- Khi sinh với CFG, thư viện tự nhân đôi batch (có điều kiện và không điều kiện); hook lặp hệ số FiLM và token cao độ theo cùng tỉ lệ.

## 5.4 Cài đặt quy trình huấn luyện

1. **Lưu sẵn mã EnCodec:** mã hóa toàn bộ đoạn một lần trước khi huấn luyện. Bản dịch cao độ của các đoạn train được tạo trên GPU bằng phase vocoder kết hợp lấy mẫu lại, rồi mã hóa và lưu cùng chỗ. Tần số trung gian khi lấy mẫu lại được làm tròn tới bội của 50 Hz để tránh lỗi tràn bộ nhớ trên T4 (sai số dưới 5 cent với ±1, ±2 bán cung).
2. **Tạo nhãn theo delay pattern** bằng hàm `build_delay_pattern_mask` của MusicGen, đúng cách hàm `generate()` sắp mã khi sinh.
3. **Tối ưu:** AdamW với hai nhóm tham số (LoRA: tốc độ học $10^{-4}$; bộ điều kiện F0: $5 \times 10^{-4}$), lịch cosine có warmup 10%, tích lũy gradient, tính toán hỗn hợp FP16.
4. **Dừng sớm:** đánh giá val loss sau mỗi epoch, lưu checkpoint khi val loss trung bình theo nhạc cụ giảm, dừng khi 3 epoch liên tiếp không cải thiện.
5. **Lưu cấu hình:** mỗi checkpoint `.pt` (chỉ chứa tham số LoRA và bộ điều kiện F0) có một file `.json` ghi toàn bộ cấu hình, để Studio dựng lại đúng kiến trúc.

: Bảng 5.1. Siêu tham số huấn luyện run4

| Siêu tham số | Giá trị |
|:--|:--|
| Mô hình nền | `facebook/musicgen-small` |
| LoRA | $r = 4$, $\alpha = 8$, dropout 0,05; q, v self-attention và k, v cross-attention |
| Bộ điều kiện F0 | 3 × Conv1D (k = 5, 256 kênh), FiLM $\varepsilon = 0{,}5$, 25 token cao độ, nhìn trước 3 khung |
| Tốc độ học | LoRA $10^{-4}$; bộ điều kiện F0 $5 \times 10^{-4}$ |
| Tối ưu | AdamW, $\beta = (0{,}9;\ 0{,}95)$, weight decay 0,1 |
| Lịch tốc độ học | Cosine, warmup 10% số bước |
| Batch | 8 × tích lũy 2 = 16 |
| Số epoch | Tối đa 6, dừng sớm sau 3 epoch không cải thiện (val tốt nhất ở epoch 6) |
| Condition dropout (văn bản) | 0,1 |
| F0 dropout (lưới 0) | 0,3 |
| Dịch cao độ | ±1, ±2 bán cung, xác suất 0,5 |
| Dropout decoder gốc | Tắt |
| Sinh | CFG $\gamma = 3{,}5$; nhiệt độ 1,0; top-k 250; không dùng top-p |
| Seed | 42 |

## 5.5 Xây dựng ứng dụng MusicGen-VN Studio

Studio gồm máy chủ FastAPI (`src/gui/app.py`, `src/gui/model_engine.py`) và giao diện HTML, CSS, JavaScript thuần, không dùng framework (Hình 5.1).

- **Nạp mô hình:** `model_engine.py` tìm checkpoint mới nhất (run4, rồi run3, rồi run2), đọc file `.json` đi kèm để dựng đúng kiến trúc, và dừng với thông báo lỗi nếu checkpoint có tham số thừa hoặc thiếu so với kiến trúc. Mô hình chạy trên GPU (FP16) khi còn từ 1,3 GB bộ nhớ trống, ngược lại chạy trên CPU.
- **Chọn nhạc cụ và cao độ:** ba tab nhạc cụ; cao độ chọn trên hình các dây đàn ghi tên nốt theo hệ Hò – Xự – Xang – Xê – Cống (tương ứng C – D – F – G – A) từ quãng 3 đến quãng 6; bốn kiểu cao độ (để mô hình tự chọn, giữ một nốt, luyến hai nốt, rung).
- **Ba chế độ sinh:** LoRA, mô hình gốc, hoặc so sánh cả hai kèm một clip thật cùng nhạc cụ (Hình 5.2).
- **Kết quả:** mỗi bản sinh có trình phát, dạng sóng, phổ Mel, đường F0 đo bằng pYIN và F0 mục tiêu, độ lệch cent so với mục tiêu, thời gian sinh và RTF; có nút tải file WAV.
- **Tham số nâng cao:** độ dài, hệ số CFG, nhiệt độ, top-p, seed; các lần sinh trong phiên được lưu để mở lại.
- **Khác:** giao diện sáng/tối, bố cục cho điện thoại, phím tắt.

![Hình 5.1. Giao diện chính của MusicGen-VN Studio](figures/studio_home.png){width=85%}

![Hình 5.2. Chế độ so sánh: LoRA, mô hình gốc và clip thật trong tập huấn luyện, mỗi làn có dạng sóng, phổ Mel và đường F0 đo được](figures/studio_compare.png){width=100%}

**Kiểm thử giao diện:** nhóm viết một kịch bản Playwright điều khiển trình duyệt Chrome thật với checkpoint run4, gồm 27 bước kiểm tra: tải trang, đổi nhạc cụ, các kiểu cao độ, bảng tham số, giao diện sáng/tối, gợi ý mẫu, sinh ở chế độ so sánh và chế độ giữ nốt, phát âm thanh, lịch sử, bố cục trên màn hình 390 px. Kết quả 25/27 bước đạt. Hai bước không đạt gồm một lỗi của chính kịch bản (đọc nội dung trong khối đang thu gọn) và việc trang thiếu biểu tượng favicon.

# CHƯƠNG 6: THỰC NGHIỆM, ĐÁNH GIÁ VÀ PHÂN TÍCH KẾT QUẢ

## 6.1 Giao thức thực nghiệm và bộ chỉ số đánh giá

Mọi phép so sánh đều đặt mô hình LoRA cạnh mô hình gốc `musicgen-small` trên cùng dữ liệu, cùng câu mô tả và cùng seed. Kết quả chính lấy từ lần chạy run4 (bộ dữ liệu revision `4e97fc5`). Các chỉ số:

1. **Test loss:** cross-entropy trên mã EnCodec của tập test, tính riêng cho từng nhạc cụ. Đây là chỉ số trực tiếp nhất cho mức độ mô hình mô tả được dữ liệu thật của người chơi chưa gặp.
2. **Top-1 nhạc cụ:** sinh 96 đoạn cho mỗi nhạc cụ và mỗi cấu hình. Một bộ phân loại hồi quy logistic trên embedding âm thanh CLAP (`laion/clap-htsat-unfused`) [12] được huấn luyện trên các đoạn thật của tập train, chọn hệ số điều chuẩn $C = 30$ trên tập validation. Bộ phân loại này độc lập với mô hình sinh. Độ chính xác của nó trên các đoạn thật của tập test được dùng làm trần tham chiếu.
3. **FAD** [13] với hai loại embedding, CLAP và VGGish [15]. Tập tham chiếu là các đoạn thật của validation và test cùng nhạc cụ. Mốc so sánh là FAD giữa các đoạn thật của tập train và tập tham chiếu. Độ lệch chuẩn được ước lượng bằng cách tính lại trên các tập con 80%.
4. **Cao độ:** với 6 đoạn test mỗi nhạc cụ, sinh lại đoạn với đường F0 thật của chính đoạn đó làm điều kiện, đo F0 của âm thanh sinh bằng pYIN và tính RPA (tỉ lệ khung lệch dưới 50 cent) cùng hệ số tương quan giữa hai đường F0. Thêm chỉ số **lợi từ F0** = val loss khi thay F0 bằng lưới 0 − val loss khi có F0; nếu mô hình dùng F0, chỉ số này phải dương rõ rệt.
5. **Điều khiển bằng văn bản:** sinh theo cặp câu đối lập (*low register* / *high register*, *slow* / *fast*), đo chênh lệch cao độ trung vị (bán cung) và mật độ khởi âm (số khởi âm mỗi giây, đo bằng `librosa.onset.onset_detect`). Mỗi câu sinh với 3 seed, không đặt đường F0.
6. **Độ ổn định âm lượng:** chênh lệch mức RMS giữa nửa sau và nửa đầu đoạn (dB, âm nghĩa là tắt dần) và tỉ lệ khung 20 ms dưới −50 dBFS.
7. **Tốc độ sinh:** RTF = thời gian sinh / thời lượng âm thanh.
8. **MOS:** khảo sát người nghe (mục 6.6, đang thực hiện).

Các chỉ số FAD và Top-1 ở đây không so sánh được với các con số trong khung đồ án ban đầu (FAD 4,65; Top-1 88,4%), vì khác mô hình embedding, khác tập tham chiếu và khác bộ phân loại.

## 6.2 Kết quả định lượng

### 6.2.1 Quá trình thực nghiệm qua các lần chạy

: Bảng 6.1. Các lần huấn luyện (test loss: mô hình gốc → LoRA, trung bình trên tập test của lần chạy đó)

| Lần chạy | Dữ liệu | Cấu hình chính | Kết quả |
|:--|:--|:--|:--|
| run1 | 1.397 đoạn / 17 bản thu; validation và test chỉ có sáo trúc | LoRA $r = 16$ trên q, k, v cả hai loại attention (4,72 triệu tham số); 20 epoch cố định; không F0 | Val tốt nhất ở epoch 2 (2,891 so với gốc 2,901), sau đó tăng lên 3,081. Test 3,178 → 3,160 (−0,6%) |
| run2 | Như run1 | Thêm FiLM theo đường F0; 5 epoch | Val 2,901 → 2,890. Test 3,178 → 3,161 (−0,6%). Cao độ lệch mục tiêu −490 đến −2.600 cent |
| run3 | 1.287 đoạn / 19 bản thu; chia theo nhạc cụ | LoRA gắn đúng thiết kế; dò hạng và tốc độ học; FiLM + token cao độ; Hz trong câu mô tả; thử làm nhiễu lịch sử | Test 3,467 → 3,431 (−1,0%). Phát hiện lỗi tắt dần do cấu hình lấy mẫu |
| **run4** | **1.808 đoạn / 28 bản thu / 9 kênh; chia theo kênh** | **$r = 4$; FiLM + token cao độ + dịch cao độ; dừng sớm** | **Test 3,013 → 2,994 (−0,7%); Top-1 0,51 → 0,68** |

Số tuyệt đối giữa các lần chạy không so sánh trực tiếp được vì tập test khác nhau. Mức giảm của run4 (−0,7%) nhỏ hơn run3 (−1,0%) chủ yếu vì tập test run4 là người chơi chưa gặp, nên đây là con số sát thực tế hơn.

Hình 6.1 cho thấy run1 bắt đầu quá khớp ngay sau epoch thứ 2: train loss tiếp tục giảm nhưng val loss tăng và vượt mức của mô hình gốc từ epoch 3. Từ kết quả này, các lần chạy sau dùng dừng sớm theo val loss và đặt lịch tốc độ học cosine theo đúng số epoch dự kiến.

![Hình 6.1. Train loss và val loss của run1 qua 20 epoch](figures/run1_loss.png){width=90%}

### 6.2.2 Test loss của run4

: Bảng 6.2. Test loss theo nhạc cụ (run4; "Hz" = có tần số trong câu mô tả; "F0" = có đường F0 thật của đoạn)

| Nhạc cụ | Mô hình gốc | LoRA | LoRA + Hz | LoRA + F0 | LoRA + Hz + F0 |
|:--|--:|--:|--:|--:|--:|
| Đàn bầu | 2,814 | 2,785 | 2,785 | 2,784 | 2,784 |
| Đàn tranh | 3,475 | 3,469 | 3,469 | 3,469 | 3,469 |
| Sáo trúc | 2,750 | 2,729 | 2,729 | 2,722 | 2,723 |
| **Trung bình** | **3,013** | **2,994** | **2,994** | **2,992** | **2,992** |

LoRA giảm test loss ở cả ba nhạc cụ: đàn bầu −1,0% (−1,1% khi có F0), đàn tranh −0,2%, sáo trúc −0,8% (−1,0% khi có F0). Thêm tần số vào câu mô tả không thay đổi test loss; thêm đường F0 chỉ giảm tối đa 0,007.

### 6.2.3 Độ giống nhạc cụ: Top-1 và FAD

: Bảng 6.3. Top-1 nhạc cụ trên âm thanh sinh (96 đoạn mỗi nhạc cụ mỗi cấu hình)

| Cấu hình | Đàn bầu | Đàn tranh | Sáo trúc | Trung bình cân bằng |
|:--|--:|--:|--:|--:|
| Đoạn thật của tập test (trần bộ phân loại) | 0,557 | 0,982 | 0,960 | 0,833 |
| Mô hình gốc | 0,042 | 0,510 | 0,979 | 0,510 |
| LoRA | 0,188 | 0,885 | 0,979 | 0,684 |
| LoRA + F0 | 0,250 | 0,906 | 0,948 | 0,701 |

![Hình 6.2. Top-1 nhạc cụ theo cấu hình; vạch đứt là độ chính xác của bộ phân loại trên đoạn thật của tập test](figures/run4_top1.png){width=90%}

: Bảng 6.4. FAD theo nhạc cụ (thấp hơn là tốt hơn; độ lệch trên tập con 80% khoảng ±0,01 với CLAP)

| Cấu hình | CLAP: đàn bầu | CLAP: đàn tranh | CLAP: sáo trúc | VGGish: đàn bầu | VGGish: đàn tranh | VGGish: sáo trúc |
|:--|--:|--:|--:|--:|--:|--:|
| Đoạn thật train (mốc) | 0,329 | 0,273 | 0,238 | 3,39 | 3,12 | 2,38 |
| Mô hình gốc | 0,697 | 0,694 | 0,480 | 4,04 | 4,61 | 3,73 |
| LoRA | 0,511 | 0,441 | 0,467 | 2,70 | 3,66 | 2,76 |
| LoRA + F0 | 0,483 | 0,471 | 0,481 | 2,76 | 3,57 | 3,02 |

LoRA học được âm sắc nhạc cụ: Top-1 trung bình cân bằng tăng từ 0,51 lên 0,68; FAD-CLAP của đàn bầu (0,70 → 0,51) và đàn tranh (0,69 → 0,44) giảm khoảng một nửa khoảng cách tới mốc thật – thật. Các chênh lệch này lớn hơn nhiều so với độ lệch trên tập con (khoảng 0,01). Tập tham chiếu FAD chỉ có 40–145 đoạn mỗi nhạc cụ nên giá trị FAD tuyệt đối bị lệch; chỉ nên so sánh giữa các cấu hình. Với đàn bầu, FAD-VGGish của LoRA (2,70) thấp hơn cả mốc đoạn thật của tập train (3,39); điều này phản ánh khác biệt giữa người chơi ở tập train và tập tham chiếu, không có nghĩa âm thanh sinh "thật hơn" bản thu.

## 6.3 Phân tích theo từng nhạc cụ

- **Đàn tranh** đạt kết quả tốt nhất: Top-1 tăng từ 0,51 lên 0,89, gần trần 0,98 của bộ phân loại. Trên phổ Mel (Hình 6.3), âm thanh LoRA có các vệt khởi âm dọc và họa âm tắt dần sau mỗi lần gảy, giống bản thu thật; mô hình gốc cho âm ngân kéo dài, ít tiếng gảy.
- **Sáo trúc:** mô hình gốc đã sinh được tiếng sáo (Top-1 0,98), nên LoRA không cải thiện thêm theo CLAP; theo VGGish, FAD giảm từ 3,73 xuống 2,76. Tập test của sáo trúc cùng người chơi với tập train, nên kết quả của nhạc cụ này lạc quan hơn thực tế.
- **Đàn bầu** yếu nhất: Top-1 chỉ 0,19; 73/96 đoạn sinh bởi LoRA bị nhận là đàn tranh. Tuy nhiên, bộ phân loại cũng chỉ nhận đúng 55,7% đoạn đàn bầu thật của người chơi ở tập test (so với 97,3% trên tập validation), phần lớn nhầm sang đàn tranh. Nghĩa là tập test đàn bầu khác biệt rõ với dữ liệu train, và con số Top-1 của đàn bầu kém tin cậy. Trên phổ Mel, bản thu đàn bầu thật có các đường họa âm uốn lượn (rung, luyến) rất rõ; âm thanh LoRA có nhiều họa âm nhưng mật độ khởi âm dày như tiếng gảy, phù hợp với việc bị nhận nhầm là đàn tranh.

![Hình 6.3. Phổ Mel của âm thanh sinh bởi mô hình gốc, LoRA (run4) và một đoạn thật cùng nhạc cụ (seed 1, không đặt cao độ, câu mô tả mặc định)](figures/mel_compare.png){width=95%}

## 6.4 Thí nghiệm loại trừ và dò tham số

: Bảng 6.5. Các thí nghiệm loại trừ và dò tham số

| Thí nghiệm | Cấu hình so sánh | Kết quả | Quyết định |
|:--|:--|:--|:--|
| Hạng và vị trí LoRA (run3, 3 epoch) | $r \in \{4, 8, 16, 32\}$ × 2 cách gắn × LR $\{5 \times 10^{-5}, 10^{-4}, 2 \times 10^{-4}\}$ | Chênh nhau ≤ 0,004 val loss, trong mức dao động | Chọn $r = 4$ (nhỏ nhất), gắn theo thiết kế |
| Dropout của decoder gốc | Bật 0,1 / tắt | Val loss 3,95 → 6,73 khi bật | Tắt |
| Lịch huấn luyện | 20 epoch cố định (run1) / dừng sớm | run1 quá khớp sau epoch 2 (Hình 6.1) | Dừng sớm, cosine theo số epoch dự kiến |
| Số token cao độ | 50 / 25 token | 50 token: val loss lúc khởi tạo tăng 0,23 | 25 token |
| Hệ số CFG (run4) | $\gamma \in \{1;\ 2;\ 3{,}5;\ 5\}$, 3 đoạn mỗi nhạc cụ, sinh theo đường F0 thật | Sai số cao độ theo nốt giảm dần 1.155 → 1.061 → 941 → 833 cent, nhưng RPA (0,01–0,06) và tương quan quỹ đạo (−0,05 đến 0,19) không theo xu hướng nào | Giữ $\gamma = 3{,}5$ |
| Cấu hình lấy mẫu | $T = 0{,}85$ + top-p 0,92 / $T = 1{,}0$ + top-k 250 | Bảng 6.8 | Dùng mặc định MusicGen |

Kết quả dò hạng cho thấy dung lượng của LoRA không phải yếu tố giới hạn với lượng dữ liệu hiện có. Thí nghiệm CFG chỉ dùng 3 đoạn mỗi nhạc cụ nên chưa đủ để kết luận; [cần quét lại với số đoạn lớn hơn, đo bằng Top-1/FAD]{custom-style="Todo"}.

## 6.5 Đánh giá khả năng điều khiển cao độ (Đề xuất 3 và 4)

: Bảng 6.6. Các phương án điều kiện F0 (val loss tốt nhất sau 4 epoch; lợi từ F0 = val loss không F0 − val loss có F0, đơn vị nat)

| Phương án | Val loss tốt nhất | Lợi từ F0 |
|:--|--:|--:|
| FiLM | 3,4750 | +0,0004 |
| FiLM + dịch cao độ | 3,4676 | +0,0006 |
| FiLM + token cao độ | 3,4761 | −0,0002 |
| FiLM + token cao độ + dịch cao độ (chọn cho run4) | 3,4671 | +0,0007 |
| Làm nhiễu lịch sử 30% (run3) | 3,81 (so với 3,37 khi không làm nhiễu) | −0,017 |

Hình 6.4 tách phần đóng góp của LoRA và của F0 trong lần huấn luyện chính thức của run4. Ngay sau khi gắn LoRA và bộ điều kiện F0, val loss cao hơn mô hình gốc 0,145 (25 token cao độ mới làm xáo trộn cross-attention); từ epoch 3, cả ba nhạc cụ đều thấp hơn mô hình gốc, và sau 6 epoch val loss trung bình thấp hơn 0,024 (3,4669 so với 3,4913). Trong khi đó, khi thay đường F0 bằng lưới 0 hoặc bỏ tần số khỏi câu mô tả, val loss chỉ thay đổi tối đa 0,0014 ở mọi epoch: gần như toàn bộ mức cải thiện đến từ LoRA học âm sắc, không đến từ thông tin cao độ.

![Hình 6.4. Val loss của run4 qua 6 epoch. Trái: chênh lệch so với mô hình gốc theo từng nhạc cụ, tính cả thời điểm ngay sau khởi tạo. Phải: val loss trung bình khi có đủ điều kiện, khi thay F0 bằng lưới 0 và khi bỏ Hz khỏi câu mô tả](figures/run4_curves.png){width=95%}

Các kết quả về cao độ:

- **Ghi tần số vào câu mô tả (Đề xuất 3):** test loss có và không có tần số chênh dưới 0,001 (Bảng 6.2), và cao độ sinh ra không bám theo tần số trong câu.
- **Đường F0 (Đề xuất 4):** lợi từ F0 gần bằng 0 ở mọi phương án (≤ 0,0007 nat). Khi sinh lại các đoạn test theo đường F0 thật, RPA chỉ đạt 0,03–0,05 và hệ số tương quan quỹ đạo từ −0,1 đến 0,24, ngang mức của mô hình gốc vốn không nhận F0, tức là ở mức ngẫu nhiên. Sai số cao độ trung bình theo nốt của các cấu hình LoRA là 788–884 cent (gần 7–9 bán cung), so với 1.003 cent của mô hình gốc; cấu hình LoRA không nhận F0 và không có Hz trong câu lại có sai số nhỏ nhất (788 cent), còn cấu hình nhận đường F0 là 825 cent. Mức giảm so với mô hình gốc vì vậy đến từ việc LoRA sinh đúng âm vực của nhạc cụ hơn, không phải từ việc bám theo F0.
- **Ví dụ trong Studio:** đặt đàn bầu giữ nốt Hò4 (C4, 261,6 Hz), âm thanh sinh đo được khoảng 74 Hz, lệch −2.191 cent.

**Phân tích nguyên nhân.** Khi huấn luyện bằng teacher forcing, ở mỗi bước mô hình được thấy các mã âm thanh thật của các bước trước. Trong một đoạn 4 giây, cao độ của bước tiếp theo gần như luôn suy ra được từ các bước vừa qua (nốt đang ngân, đang luyến). Vì vậy, thông tin cao độ trong đường F0 là thừa đối với hàm mất mát: mô hình đạt cùng mức loss dù có dùng F0 hay không, và gradient không đẩy mô hình học cách dùng nó. Ba cách ép mô hình dùng F0 đều không thay đổi được điều này:

- Thêm đường cho F0 vào cross-attention (token cao độ) không làm tăng lợi từ F0.
- Làm nhiễu lịch sử làm val loss tệ hẳn (3,81 so với 3,37) mà lợi từ F0 còn âm.
- Dịch cao độ chỉ giảm val loss nhẹ (3,475 → 3,467), tác dụng giống một phép điều chuẩn hơn là giúp mô hình bám F0.

Kết luận: với MusicGen-small, LoRA nhỏ và lượng dữ liệu hiện có, điều kiện hóa F0 bằng FiLM và cross-attention không đủ để điều khiển cao độ. Đây là kết quả âm tính nhưng được kiểm chứng bằng nhiều thí nghiệm có đối chứng. Hướng tiếp theo được đề xuất ở mục 7.4.

: Bảng 6.7. Điều khiển âm vực và tốc độ bằng văn bản (run4; chênh lệch giữa hai câu đối lập, trung bình 3 seed; dương là đúng chiều)

| Thuộc tính | Mô hình | Đàn bầu | Đàn tranh | Sáo trúc |
|:--|:--|--:|--:|--:|
| Âm vực *low → high* (bán cung) | Mô hình gốc | +8,9 | −2,6 | +5,5 |
| | LoRA | +7,4 | +8,7 | +1,9 |
| Tốc độ *slow → fast* (khởi âm/giây) | Mô hình gốc | +1,3 | +1,9 | −1,0 |
| | LoRA | −1,0 | −2,3 | −4,2 |

Câu mô tả có dạng *"A recording of [nhạc cụ]: a melodic phrase, in the low register."* và không đặt đường F0. Kết quả cho thấy mô hình gốc vốn đã hiểu cụm từ chỉ âm vực với đàn bầu (+8,9 bán cung) và sáo trúc (+5,5), ở mức bằng hoặc hơn mô hình LoRA (+7,4 và +1,9). LoRA chỉ cải thiện rõ với đàn tranh, nơi mô hình gốc đi ngược chiều (−2,6 → +8,7). Với tốc độ, mô hình gốc đi đúng chiều với đàn bầu và đàn tranh, còn LoRA đi ngược chiều ở cả ba nhạc cụ: câu *"at a fast pace"* cho ít khởi âm hơn câu *"at a slow pace"*.

Như vậy, tinh chỉnh LoRA đã làm mất một phần khả năng điều khiển bằng văn bản mà mô hình gốc có, rõ nhất là với tốc độ. Nguyên nhân có thể là các cụm từ chỉ âm vực và tốc độ chỉ xuất hiện trong câu `captions_en`, vốn chỉ được chọn với xác suất 0,2 khi huấn luyện (và không phải câu nào trong đó cũng có đủ hai thuộc tính), còn nhãn tốc độ được ước lượng tự động từ mật độ khởi âm nên có nhiễu. Tín hiệu học cho các cụm từ này vì vậy yếu. Mỗi ô của Bảng 6.7 chỉ là trung bình 3 seed, nên kết quả này mới có tính định hướng. [Cần đo lại với nhiều seed hơn]{custom-style="Todo"}.

## 6.6 Đánh giá cảm quan thính giác (MOS)

[Phần này đang thực hiện. Kết quả sẽ được cập nhật ở bản chính thức.]{custom-style="Todo"}

Thiết kế dự kiến:

- **Mẫu nghe:** với mỗi nhạc cụ, các đoạn sinh bởi mô hình gốc và LoRA (cùng câu mô tả, cùng seed) cùng các đoạn thật của tập test; thứ tự trộn ngẫu nhiên, người nghe không biết nguồn của từng đoạn.
- **Câu hỏi:** (1) đoạn này có giống tiếng [nhạc cụ] không; (2) chất lượng âm thanh; cùng thang 1–5. Thêm câu hỏi so sánh cặp: chọn đoạn giống nhạc cụ hơn giữa mô hình gốc và LoRA.
- **Người nghe:** [số lượng, thành phần: có/không học nhạc cụ dân tộc]{custom-style="Todo"}.
- **Báo cáo:** điểm trung bình kèm khoảng tin cậy 95%, kiểm định cặp giữa mô hình gốc và LoRA.

## 6.7 Hiệu năng suy luận và độ ổn định âm thanh

: Bảng 6.8. Mức thay đổi âm lượng (nửa sau so với nửa đầu) và tỉ lệ khung im lặng

| Checkpoint và cấu hình lấy mẫu | Nửa sau so với nửa đầu | Khung im lặng |
|:--|--:|--:|
| run3, $T = 0{,}85$ + top-p 0,92 (theo khung đồ án) | −16,3 dB | 13% |
| run3, $T = 1{,}0$ + top-k 250 (mặc định MusicGen) | +0,2 dB | 0% |
| run4, mặc định, đánh giá trên Kaggle | −0,8 đến −2,0 dB | không còn lỗi im lặng |
| Kiểm tra lại trên máy (6 đoạn mỗi cấu hình, mặc định): mô hình gốc | −0,8 dB | 0% |
| run2 | −2,3 dB | 2,3% |
| run4 | −0,8 dB | 0% |
| Đoạn thật (khoảng lặng tự nhiên giữa các câu nhạc) | 0,0 dB | 4,2% |

Cấu hình lấy mẫu trong khung đồ án ($T = 0{,}85$, top-p 0,92) làm mô hình LoRA rơi dần vào các mã im lặng: âm thanh nhỏ dần 16,3 dB và 13% số khung gần như câm. Dùng cấu hình mặc định của MusicGen khắc phục hoàn toàn lỗi này; run4 với cấu hình mặc định có mức thay đổi âm lượng ngang mô hình gốc.

: Bảng 6.9. Thời gian sinh đoạn 4 giây (CFG $\gamma = 3{,}5$)

| Phần cứng và cách sinh | Thời gian | RTF |
|:--|--:|--:|
| NVIDIA T4 16 GB (Kaggle), từng đoạn | khoảng 7,5 giây | khoảng 1,9 |
| NVIDIA T4 16 GB (Kaggle), theo lô 16 đoạn | khoảng 9 giây mỗi lô, tức 0,52–0,58 giây mỗi đoạn | khoảng 0,14 tính trên mỗi đoạn |
| NVIDIA MX570 (máy cá nhân), từng đoạn | khoảng 11 giây | khoảng 2,8 |
| Apple M2 Pro, chỉ CPU, từng đoạn | 20,9–22,2 giây | 5,2–5,6 |

Khi sinh từng đoạn, tốc độ chưa đạt yêu cầu NFR-01 (≤ 4 giây trên T4). Thời gian sinh chủ yếu đến từ 200 bước tự hồi quy, mỗi bước chạy decoder hai lần do CFG; ở mỗi bước GPU chưa được dùng hết. Khi sinh theo lô 16 đoạn (notebook đánh giá sinh 96 đoạn mỗi nhạc cụ trong 50–56 giây), thông lượng tăng khoảng 14 lần, nhưng người dùng vẫn phải chờ cả lô xong. Các con số khác:

- Huấn luyện mất 76–77 giây mỗi epoch trên T4 (6 epoch của run4 hết 7,8 phút; dò 4 phương án F0 × 4 epoch hết 19,5 phút), nhờ lưu sẵn mã EnCodec. Bước lưu sẵn 7.740 mục mã (1.808 đoạn gốc và 5.932 bản dịch cao độ) mất 294 giây.
- File checkpoint dung lượng 19,2 MB.
- Huấn luyện với lô 8 đoạn, tích lũy gradient 2 bước, chạy được trên T4 (14,56 GB khả dụng); [mức bộ nhớ GPU tối đa chưa được ghi lại, cần thêm vào log ở lần chạy sau]{custom-style="Todo"}.

# CHƯƠNG 7: KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 7.1 Tổng kết kết quả đạt được

: Bảng 7.1. Đối chiếu chỉ tiêu trong khung đồ án và kết quả thực tế

| Hạng mục | Chỉ tiêu trong khung đồ án | Kết quả thực tế |
|:--|:--|:--|
| Dữ liệu | 4.500 cặp từ `NTQAI/Vietnamese-Traditional-Music`, 24 kHz | 1.808 đoạn tự xây dựng từ 28 bản thu, 32 kHz, công bố trên Hugging Face |
| Độ đúng nhạc cụ | Top-1 88,4% | Top-1 cân bằng 0,68 (đàn tranh 0,89; sáo trúc 0,98; đàn bầu 0,19). Khác bộ phân loại nên không so trực tiếp |
| FAD | 4,65 | FAD-CLAP 0,44–0,51 với LoRA (mô hình gốc 0,48–0,70). Khác cách đo nên không so trực tiếp |
| Sai số cao độ | 28,4 cent | Chưa điều khiển được cao độ (RPA 0,03–0,05) |
| Quỹ đạo cao độ, kỹ thuật diễn tấu | $r = 0{,}91$, MOS 4,42 | Tương quan quỹ đạo ở mức ngẫu nhiên; token kỹ thuật chưa làm |
| MOS | 4,26 | Đang thực hiện |
| Tốc độ sinh | RTF 0,70 trên T4 | RTF khoảng 1,9 trên T4 khi sinh từng đoạn; khoảng 0,14 mỗi đoạn khi sinh theo lô 16 |
| Dung lượng adapter | ≤ 50 MB | 19,2 MB |

Đồ án đã hoàn thành:

1. Pipeline thu thập và xử lý dữ liệu có kiểm thử tự động, cùng bộ dữ liệu 1.808 đoạn có đường F0 và câu mô tả, chia tập chống rò rỉ theo bản thu và theo kênh.
2. Tinh chỉnh LoRA cho MusicGen-small cải thiện rõ độ giống nhạc cụ trên người chơi chưa gặp, với 0,13% số tham số và GPU miễn phí.
3. Bộ điều kiện F0 và loạt thí nghiệm có đối chứng cho thấy cách điều kiện hóa này chưa đủ để điều khiển cao độ, kèm phân tích nguyên nhân.
4. Ứng dụng MusicGen-VN Studio chạy mô hình thật, có so sánh với mô hình gốc và clip thật.

## 7.2 Đóng góp khoa học và ý nghĩa thực tiễn

- **Về khoa học:** đồ án cung cấp bằng chứng định lượng về việc LoRA hạng thấp đủ để MusicGen học âm sắc nhạc cụ dân tộc Việt Nam từ khoảng 1.500 đoạn huấn luyện, và kết quả âm tính có kiểm chứng về điều kiện hóa F0 dưới teacher forcing. Đồ án cũng chỉ ra cấu hình lấy mẫu ảnh hưởng mạnh tới chất lượng của mô hình sau tinh chỉnh.
- **Về thực tiễn:** bộ dữ liệu, pipeline và ứng dụng Studio có thể dùng lại để mở rộng sang các nhạc cụ khác.

## 7.3 Hạn chế

- **Chưa điều khiển được cao độ**, nên chưa tái hiện được có chủ đích các kỹ thuật luyến, rung của đàn bầu.
- **Điều khiển bằng văn bản bị suy giảm sau tinh chỉnh:** câu chỉ tốc độ cho kết quả ngược chiều ở cả ba nhạc cụ, và âm vực chỉ cải thiện so với mô hình gốc ở đàn tranh (Bảng 6.7).
- **Đàn bầu còn yếu** (Top-1 0,19); dữ liệu đàn bầu ít người chơi.
- **Tập đánh giá nhỏ** (15–83 đoạn mỗi nhạc cụ mỗi tập); sáo trúc chỉ có một kênh nên tập test cùng người chơi với tập train.
- **Một phần dữ liệu được duyệt tự động** (11 bản thu) bằng ngưỡng tỉ lệ hài âm, chưa được nghe lại toàn bộ.
- **Độ dài cố định 4 giây** và câu mô tả chỉ bằng tiếng Anh.
- **Tốc độ sinh** chậm hơn thời gian thực trên T4 khi sinh từng đoạn.
- **Bản quyền:** dữ liệu lấy từ YouTube chỉ dùng cho nghiên cứu; cần xin phép tác giả nếu công bố rộng hơn.

## 7.4 Hướng phát triển

1. **Điều khiển cao độ bằng `musicgen-melody`:** mô hình này đã được huấn luyện từ đầu với điều kiện giai điệu (chromagram), nên LoRA chỉ cần học âm sắc. Hạn chế: chromagram không giữ thông tin quãng tám. [Đang thử nghiệm]{custom-style="Todo"}
2. **Mở rộng dữ liệu đàn bầu** với nhiều người chơi hơn, và thêm kênh sáo trúc để có tập test khác người chơi.
3. **Gán nhãn kỹ thuật diễn tấu** (luyến, rung, vuốt dây...) cho từng đoạn để huấn luyện điều khiển kỹ thuật.
4. **Hoàn thành khảo sát MOS** và tăng số đoạn, số seed trong các thí nghiệm CFG, cao độ và điều khiển bằng văn bản.
5. **Giữ khả năng điều khiển bằng văn bản:** tăng tỉ lệ câu mô tả có thuộc tính âm vực, tốc độ khi huấn luyện và kiểm tra lại độ tin cậy của nhãn tốc độ.
6. **Thêm bước dịch câu mô tả tiếng Việt sang tiếng Anh** trong Studio; sinh đoạn dài hơn 4 giây bằng cách nối tiếp có điều kiện.

# TÀI LIỆU THAM KHẢO

1. Copet, J., Kreuk, F., Gat, I., Remez, T., Kant, D., Synnaeve, G., Adi, Y., & Défossez, A. (2023). Simple and Controllable Music Generation. *Advances in Neural Information Processing Systems (NeurIPS 2023)*.
2. Défossez, A., Copet, J., Synnaeve, G., & Adi, Y. (2023). High Fidelity Neural Audio Compression. *Transactions on Machine Learning Research*.
3. Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2022). LoRA: Low-Rank Adaptation of Large Language Models. *International Conference on Learning Representations (ICLR 2022)*.
4. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., Zhou, Y., Li, W., & Liu, P. J. (2020). Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. *Journal of Machine Learning Research*, 21(140), 1–67.
5. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I. (2017). Attention Is All You Need. *Advances in Neural Information Processing Systems (NeurIPS 2017)*.
6. Ho, J., & Salimans, T. (2022). Classifier-Free Diffusion Guidance. *NeurIPS 2021 Workshop on Deep Generative Models and Downstream Applications*; arXiv:2207.12598.
7. Perez, E., Strub, F., de Vries, H., Dumoulin, V., & Courville, A. (2018). FiLM: Visual Reasoning with a General Conditioning Layer. *AAAI Conference on Artificial Intelligence*.
8. Mauch, M., & Dixon, S. (2014). pYIN: A Fundamental Frequency Estimator Using Probabilistic Threshold Distributions. *IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP 2014)*, 659–663.
9. Liu, H., Chen, Z., Yuan, Y., Mei, X., Liu, X., Mandic, D., Wang, W., & Plumbley, M. D. (2023). AudioLDM: Text-to-Audio Generation with Latent Diffusion Models. *International Conference on Machine Learning (ICML 2023)*.
10. Liu, H., Yuan, Y., Liu, X., Mei, X., Kong, Q., Tian, Q., Wang, Y., Wang, W., Wang, Y., & Plumbley, M. D. (2024). AudioLDM 2: Learning Holistic Audio Generation with Self-supervised Pretraining. *IEEE/ACM Transactions on Audio, Speech, and Language Processing*, 32.
11. Evans, Z., Carr, C. J., Taylor, J., Hawley, S. H., & Pons, J. (2024). Fast Timing-Conditioned Latent Audio Diffusion. *International Conference on Machine Learning (ICML 2024)*.
12. Wu, Y., Chen, K., Zhang, T., Hui, Y., Berg-Kirkpatrick, T., & Dubnov, S. (2023). Large-Scale Contrastive Language-Audio Pretraining with Feature Fusion and Keyword-to-Caption Augmentation. *ICASSP 2023*.
13. Kilgour, K., Zuluaga, M., Roblek, D., & Sharifi, M. (2019). Fréchet Audio Distance: A Reference-Free Metric for Evaluating Music Enhancement Algorithms. *Interspeech 2019*, 2350–2354.
14. Gui, A., Gamper, H., Braun, S., & Emmanouilidou, D. (2024). Adapting Frechet Audio Distance for Generative Music Evaluation. *ICASSP 2024*.
15. Hershey, S., Chaudhuri, S., Ellis, D. P. W., Gemmeke, J. F., Jansen, A., Moore, R. C., Plakal, M., Platt, D., Saurous, R. A., Seybold, B., Slaney, M., Weiss, R. J., & Wilson, K. (2017). CNN Architectures for Large-Scale Audio Classification. *ICASSP 2017*, 131–135.
16. Bengio, S., Vinyals, O., Jaitly, N., & Shazeer, N. (2015). Scheduled Sampling for Sequence Prediction with Recurrent Neural Networks. *Advances in Neural Information Processing Systems (NeurIPS 2015)*.
17. McFee, B., Raffel, C., Liang, D., Ellis, D. P. W., McVicar, M., Battenberg, E., & Nieto, O. (2015). librosa: Audio and Music Signal Analysis in Python. *Proceedings of the 14th Python in Science Conference*, 18–25.
18. ITU-R. (2015). *Recommendation ITU-R BS.1770-4: Algorithms to measure audio programme loudness and true-peak audio level*.
19. Wolf, T., Debut, L., Sanh, V., et al. (2020). Transformers: State-of-the-Art Natural Language Processing. *EMNLP 2020: System Demonstrations*, 38–45.
20. Mangrulkar, S., Gugger, S., Debut, L., Belkada, Y., Paul, S., & Bossan, B. (2022). PEFT: State-of-the-art Parameter-Efficient Fine-Tuning methods. https://github.com/huggingface/peft.

[Cần soát lại toàn bộ thông tin tài liệu tham khảo (tác giả, số trang) theo bản gốc trước khi nộp.]{custom-style="Todo"}

# PHỤ LỤC A: CẤU HÌNH ĐẦY ĐỦ CỦA RUN4

Toàn bộ cấu hình nằm ở ô "Cấu hình" của notebook `notebooks/run4_lora_f0_pitchshift.ipynb` và được ghi lại trong file `musicgen_vn_lora_best.json` đi kèm checkpoint. Notebook này và notebook đánh giá `notebooks/eval_run4_top1_fad.ipynb` được lưu kèm toàn bộ kết quả của lần chạy trên Kaggle (GPU T4): log từng epoch, các bảng đánh giá cao độ, CFG, điều khiển bằng văn bản, Top-1 và FAD. Mọi số liệu của run4 trong Chương 6 đều đối chiếu được với các log này. Ngoài các siêu tham số ở Bảng 5.1:

| Tham số | Giá trị |
|:--|:--|
| Bộ dữ liệu | `vn-traditional-instruments/vietnamese-traditional-instruments`, revision `4e97fc5b2cd273fac24ebca05ce4807945d5243a` |
| Xác suất giữ từng phần câu mô tả khi huấn luyện | Hz 0,7; âm sắc 0,6; kỹ thuật 0,6; dùng `captions_en` 0,2 |
| Lấp khoảng không có cao độ | ≤ 5 khung (100 ms), cubic spline |
| Dò phương án F0 | 4 phương án × 4 epoch (Bảng 6.6) |
| Đánh giá | 6 đoạn/nhạc cụ cho cao độ; 3 đoạn/nhạc cụ cho quét CFG; 3 seed cho điều khiển bằng văn bản |

# PHỤ LỤC B: BẢNG ĐỐI CHIẾU TÊN NỐT DÙNG TRONG STUDIO

Studio ghi tên nốt theo hệ Hò – Xự – Xang – Xê – Cống, quy ước Hò = Đô (C), Xự = Rê (D), Xang = Fa (F), Xê = Sol (G), Cống = La (A). Tần số theo chuẩn La4 = 440 Hz.

| Quãng | Hò (C) | Xự (D) | Xang (F) | Xê (G) | Cống (A) |
|:--|--:|--:|--:|--:|--:|
| 3 | 130,81 | 146,83 | 174,61 | 196,00 | 220,00 |
| 4 | 261,63 | 293,66 | 349,23 | 392,00 | 440,00 |
| 5 | 523,25 | 587,33 | 698,46 | 783,99 | 880,00 |
| 6 | 1046,50 | | | | |

# PHỤ LỤC C: HƯỚNG DẪN CÀI ĐẶT VÀ VẬN HÀNH

```bash
# Cài đặt (Windows dùng .venv\Scripts\python)
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

# Công cụ xử lý và nghe duyệt dữ liệu (http://localhost:8501)
.venv/bin/python -m streamlit run src/dataset_app.py

# Web Studio (http://localhost:7860); đặt checkpoint .pt và .json vào checkpoints/run4/
.venv/bin/python src/gui/run.py

# Kiểm thử pipeline dữ liệu
PYTHONUTF8=1 .venv/bin/python -m unittest discover -s tests -v
```

Huấn luyện: mở `notebooks/run4_lora_f0_pitchshift.ipynb` trên Kaggle, bật GPU T4 và Internet, thêm khóa Hugging Face vào Kaggle Secrets với tên `HF_TOKEN`, rồi chạy toàn bộ.

# PHỤ LỤC D: DANH SÁCH NGUỒN DỮ LIỆU

[Bổ sung bảng 28 video (mã video, nhạc cụ, kênh, tập train/validation/test, số đoạn, cách duyệt) từ `data/raw/source_channels.json` và metadata của bộ dữ liệu.]{custom-style="Todo"}
