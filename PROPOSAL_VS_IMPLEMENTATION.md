# Proposal và thực tế: khác nhau ở đâu

Cập nhật: 03/12/2026. File này ghi lại những chỗ code và kết quả đo **khác** với `docs/proposal-*.md`,
`thesis/khung-do-an.md`, `thesis/roadmap.md` và `markdown.md`. Các file đó là khung/mục tiêu do giáo viên hướng dẫn
đưa ra, không phải số đo. Khi viết báo cáo, lấy số từ file này và từ `metrics.json` của từng lần chạy,
không lấy từ proposal.

> Quy ước: **Đúng như proposal** · **Điều chỉnh** (làm khác, có lý do) · **Chưa làm** · **Bác bỏ bằng số đo**.

## Số liệu proposal ghi nhưng chưa có code nào đo

Các con số sau xuất hiện trong proposal/khung đồ án như kết quả đã đạt, nhưng **không có đoạn code nào tạo ra chúng**:
FAD 4,65 · Top-1 nhạc cụ 88,4% (hai chỉ số này nay đã đo thật, xem "Đánh giá run4" bên dưới; số khác hẳn) · CLAP 0,398 · sai số cao độ 28,4 cent (18,6 / 24,2 / 36,8 theo quãng) ·
tương quan quỹ đạo r = 0,91 · sai số rung 0,24 Hz · sai số uốn 18,2 cent · MOS 4,26 và 4,42 (25 người nghe) ·
RTF 0,70 (2,8 s trên T4) · VRAM 7,8 GB · so sánh với Full Fine-tuning và AudioLDM-2 · bảng quét rank FAD/Acc ·
4.500 cặp dữ liệu · checklist `[x]` trong `thesis/roadmap.md`.

## Đề xuất 1: tiền xử lý dữ liệu

| Proposal | Thực tế | Trạng thái |
|---|---|---|
| Dữ liệu `NTQAI/Vietnamese-Traditional-Music` | Tự thu thập từ YouTube, nghe duyệt, đưa lên HF `vn-traditional-instruments/vietnamese-traditional-instruments` | Điều chỉnh |
| 4.500 cặp | **2.255 clip, 32 nguồn** (revision `781a489`, dùng cho run5a; phân bố ở mục run5a). run4 dùng 1.808 clip, 28 nguồn, 9 kênh (revision `4e97fc5`, 28/11/2026). run3 dùng bản 1.287 clip / 19 nguồn (revision `66201ba`) | Điều chỉnh |
| 24 kHz | **32 kHz**: EnCodec của `musicgen-small` chạy ở 32 kHz; 24 kHz sai với model này | Điều chỉnh |
| Cắt 4 s, gối 2 s, chuẩn hóa −16 LUFS, pYIN, spectral centroid | Như vậy | Đúng như proposal |
| Phát hiện âm thanh bằng độ phẳng phổ, bỏ đoạn SNR < 25 dB | Lọc RMS + tỉ lệ khung có cao độ; thêm **tỉ lệ năng lượng hài âm** để loại nhạc đệm (`src/preprocess/solo_check.py`). SNR không đo được khi không có bản thu sạch | Điều chỉnh |
| Dải pYIN 65–1.500 Hz | Theo từng nhạc cụ: đàn bầu A2–C6, đàn tranh G2–C7, sáo trúc G3–C7 (`src/preprocess/instruments.py`) | Điều chỉnh |
| Một F0 cho mỗi clip | Lưu thêm **đường F0 200 khung** (50 khung/s) và các thuộc tính: số nốt, hướng giai điệu, rung… Một clip 4 s thường có nhiều nốt | Điều chỉnh |
| Caption phân cấp: nốt + Hz + âm sắc + kỹ thuật | `captions_en`: câu tiếng Anh theo thuộc tính đo được, không có Hz. Kỹ thuật diễn tấu chỉ ghi khi người đã duyệt | Điều chỉnh |
| Âm sắc sáng/trầm suy từ centroid | Chỉ dùng mức tương đối trong từng nhạc cụ (tam phân vị); không tự gán tính từ | Điều chỉnh |
| Chia 80/10/10 theo bản thu | Theo bản thu **và theo từng nhạc cụ**. Bản đầu chia trên toàn bộ dataset nên val/test chỉ có sáo trúc | Điều chỉnh |
| — | val/test chỉ giữ các cửa sổ không chồng nhau | Thêm |
| Người nghe duyệt toàn bộ | 11 nguồn mới (đàn bầu: `Ha3LTii7NWM`, `u8SYsMP3STo`, `nwlc6fAyShk`, `_tmolZo2STo`, `ly9_qTL1WJ4`, `MktJ-z7qBco`; đàn tranh: `pAAZl-Q7KXU`, `1Eie0897f24`, `ySHPO_3mXog`, `0-PY8ksNVWQ`, `z91igUGeLz8`) được **duyệt tự động** bằng tỉ lệ hài âm (đàn bầu ≥ 0,72, đàn tranh ≥ 0,65; ngưỡng lấy từ các nguồn người đã duyệt), theo đồng ý của nhóm; đánh dấu `review_method="auto_harmonic_filter"`. Hai video lẫn nhạc đệm (`9-4a6IHcTv0`, `dJBPWgQsgQA`) đã bị chuyển sang `data/excluded/` | Điều chỉnh |

**Phân bố của bản run4** (`4e97fc5`, 28/11/2026; clip / số nguồn, val/test đã bỏ cửa sổ chồng nhau):

| | train | validation | test | Kênh: train → val → test |
|---|---|---|---|---|
| Đàn bầu | 382 / 5 | 75 / 2 | 70 / 1 | Huyền Ly + Đàn Hương → Đức Mỏng → Nguyên Khải |
| Đàn tranh | 753 / 4 | 83 / 3 | 57 / 2 | Hải Phượng → Đàn Hương → Huyền Ly |
| Sáo trúc | 348 / 8 | 15 / 1 | 25 / 2 | cả 3 tập đều là "Sáo Trúc Tây Bắc" |

**Chia theo kênh YouTube** (thêm 28/11): các video cùng kênh thường cùng người chơi, phòng thu, nhạc cụ, nên được
xếp cùng một tập. Đàn bầu và đàn tranh giờ có val/test **không trùng người chơi** với train. Sáo trúc chỉ có
1 kênh, nên val/test của sáo trúc vẫn cùng người chơi với train và số liệu sẽ lạc quan hơn thực tế.
Lưu ý: run2/run3 đánh giá trên bản cũ, nơi val/test cùng kênh với train ở cả 3 nhạc cụ.

Tập đánh giá vẫn nhỏ (15–83 clip mỗi nhạc cụ mỗi tập), nên số liệu theo từng nhạc cụ còn dao động.

## Đề xuất 2: LoRA

| Proposal | Thực tế | Trạng thái |
|---|---|---|
| Gắn q/v ở self-attention + k/v ở cross-attention | run1/run2 gắn q/k/v ở **cả hai** (4,7 triệu tham số). run3 làm đúng proposal qua regex `target_modules` | Đúng như proposal (từ run3) |
| r = 16 là tối ưu (bảng FAD/Acc) | Quét r ∈ {4, 8, 16, 32} × 2 cách gắn × LR {5e-5, 1e-4, 2e-4}: mọi cấu hình chênh ≤ 0,004 val loss, tức trong mức nhiễu. Chọn **r = 4, α = 8** (786 nghìn tham số) vì nhỏ nhất | Bác bỏ bằng số đo |
| "Đóng băng 98,4%", 4.718.592 tham số = 1,57% của 300,2 triệu | 4.718.592 là cấu hình q/k/v cả hai; bằng 1,11% decoder (426 triệu) hoặc 0,80% toàn model (589 triệu). Đoạn code ở mục 5.3 khung đồ án (4 module) chỉ cho 3.145.728 | Proposal tự mâu thuẫn |
| LR 5e-4, 20 epoch, warmup 200 bước, RTX 3090, 4,5 giờ | LR 1e-4, cosine 6 epoch (early stopping), warmup 10%, Kaggle T4, 76–77 s/epoch nhờ cache EnCodec (cache 7.740 mục mất 294 s) | Điều chỉnh |
| Dropout decoder 0,1 khi train | Tắt: đo được dropout làm hỏng mô hình (val 3,95 → 6,73) | Điều chỉnh |
| — | Condition dropout 0,1 (cần cho CFG); chọn checkpoint theo **trung bình val loss từng nhạc cụ** | Thêm |

## Đề xuất 3: Hz trong T5 + CFG

| Proposal | Thực tế | Trạng thái |
|---|---|---|
| Ghi tên nốt + Hz vào câu cho T5 ("note C4 at 261.6 Hz") | Đã làm trong run3. Test loss có Hz và không Hz chênh < 0,001. Cao độ sinh ra không bám Hz trong câu (RPA ≈ 0,03–0,05). T5 đóng băng không hiểu con số | Bác bỏ bằng số đo |
| CFG γ = 3,5 | Có dùng. Dò γ ∈ {2; 3; 3,5; 4; 5} (+ nhiệt độ, top-k) trên 64 clip/nhạc cụ, chọn trên val, kiểm trên test: không cấu hình nào hơn mặc định (xem "Trần cao độ và dò cấu hình sinh") | Đúng như proposal |
| Lấy mẫu T = 0,85, top-p 0,92 (Phụ lục A) | **Sai với LoRA**: làm âm thanh tắt dần −16,3 dB, 13% khung im lặng. Dùng mặc định MusicGen: T = 1,0, top-k 250, không top-p (+0,2 dB, 0%) | Bác bỏ bằng số đo |

## Đề xuất 4: quỹ đạo F0

| Proposal | Thực tế | Trạng thái |
|---|---|---|
| F0(t), T = 200 khung, 50 Hz, vô thanh = 0 | Như vậy, đọc từ `f0_contour_hz` của dataset | Đúng như proposal |
| Thang bán cung s(t), làm mượt cubic spline | `(midi − 60)/12`; spline chỉ lấp khoảng vô thanh ≤ 100 ms | Đúng như proposal |
| 3×Conv1D k=5 + GELU + LayerNorm | Như vậy (`F0Conditioner`, 256 kênh) | Đúng như proposal |
| FiLM + luồng K/V cao độ trong cross-attention | FiLM ±50% + 25 token cao độ nối sau token T5. Với 50 token, val loss lúc khởi tạo tăng 0,23 (loãng attention) | Điều chỉnh |
| Token kỹ thuật `[uon_can]`, `[rung_can]`, `[vuot_day]`, `[luyen_hoi]`, `[phi_ngon]` | Chưa làm: chưa có nhãn kỹ thuật, và T5 đóng băng không học được embedding cho token mới. Chỉ ghi "with vibrato" khi đo được rung | Chưa làm |
| r = 0,91, MOS 4,42 | **Không điều khiển được cao độ**: lợi từ F0 (val không F0 − val có F0) ≈ 0; tương quan quỹ đạo ≈ 0, RPA ≈ 0,05 (với cách lấy mẫu đúng) | Bác bỏ bằng số đo |
| — | Thử **làm nhiễu lịch sử** (30% khung đầu vào ngẫu nhiên) để buộc dùng F0: val loss tệ hẳn (3,81 so với 3,37), lợi từ F0 âm (−0,017) | Đã thử, bác bỏ |
| — | run4: **tăng cường dịch cao độ** ±1, ±2 bán cung (đường F0 + Hz dịch theo) để tách âm sắc khỏi cao độ. Lợi từ F0 vẫn ≈ 0 (≤ 0,0007 nat, cả 4 phương án); dịch cao độ chỉ giúp val loss nhỏ (3,475 → 3,467), như một kiểu điều chuẩn | Đã thử, bác bỏ |

Kết luận sau run3 + run4: với MusicGen-small + LoRA nhỏ trên dữ liệu này, mô hình đoán token kế tiếp chủ yếu từ lịch sử
âm thanh, nên điều kiện F0 thêm vào gần như không giảm loss; ba cách ép (cross-attention, làm nhiễu lịch sử, dịch cao độ)
đều không đổi được điều này. Hướng tiếp theo cho F0: `facebook/musicgen-melody` có sẵn điều kiện giai điệu (chromagram), LoRA chỉ cần học âm sắc.

## Khung đồ án: hệ thống và môi trường

| Khung đồ án | Thực tế |
|---|---|
| FR-01: câu lệnh tiếng Việt tự do | T5 không đọc được dấu tiếng Việt; Studio dùng câu tiếng Anh. Muốn hỗ trợ tiếng Việt cần thêm bước dịch |
| FR-03 / 3.3: đổi adapter cho từng nhạc cụ trong < 50 ms | Một adapter chung cho cả 3 nhạc cụ |
| NFR-01: ≤ 4 s cho 4 s audio trên T4 | Khoảng 7,5 s trên T4 (RTF ≈ 1,9); khoảng 11 s trên MX570 |
| Studio: Gradio + Wavesurfer, hai cột | FastAPI + JS thuần (`src/gui/`), phổ Mel và đường F0 vẽ trên canvas |
| PyTorch 2.2, Transformers 4.38, PEFT 0.9 | Kaggle: PyTorch 2.11, Transformers 4.45.2, PEFT 0.13; máy cá nhân: Transformers 5.19 |
| Phụ lục C: `python3 src/gui/app.py`, đường dẫn `/Users/dxng/...` | `python src/gui/run.py`; không phụ thuộc đường dẫn máy khác |

## Kết quả đo thật (để trích trong báo cáo)

**run4** (Kaggle, 28/11/2026; dataset `4e97fc5`, đàn bầu/đàn tranh có val/test **khác người chơi** với train;
checkpoint và `metrics.json` ở `outputs/kaggle_run4/`, không commit; notebook `notebooks/run4_lora_f0_pitchshift.ipynb`
đã lưu kèm output của lần chạy này, nên mọi số bên dưới tra được trong log). Cấu hình chọn: LoRA proposal r = 4, LR 1e-4,
FiLM + cross-attention + dịch cao độ, 6 epoch (val tốt nhất ở epoch 6: 3,467 so với gốc 3,491; ngay sau khởi tạo
val 3,636, tức +0,145 do 25 token cao độ; xuống dưới gốc từ epoch 3; bỏ F0 hoặc Hz chỉ đổi val ≤ 0,0014 ở mọi epoch):

| Test loss | Mô hình gốc | LoRA | LoRA + Hz | LoRA + F0 | LoRA + Hz + F0 |
|---|---|---|---|---|---|
| Đàn bầu | 2,814 | 2,785 | 2,785 | 2,784 | 2,784 |
| Đàn tranh | 3,475 | 3,469 | 3,469 | 3,469 | 3,469 |
| Sáo trúc | 2,750 | 2,729 | 2,729 | 2,722 | 2,723 |
| Trung bình | 3,013 | 2,994 | 2,994 | 2,992 | 2,992 |

- LoRA giảm test loss −0,7% (đàn bầu −1,1%, đàn tranh −0,2%, sáo trúc −1,0% với F0). Mức giảm nhỏ hơn run3 (−1,0%)
  vì test giờ là người chơi chưa gặp; đây là con số trung thực hơn. Không so trực tiếp số tuyệt đối với run3 (khác tập test).
- **Dò F0** (4 epoch mỗi phương án, val tốt nhất / lợi từ F0): FiLM 3,4750 / +0,0004; FiLM + dịch cao độ 3,4676 / +0,0006;
  FiLM + cross 3,4761 / −0,0002; FiLM + cross + dịch cao độ 3,4671 / +0,0007.
- **Cao độ** (6 clip/nhạc cụ): RPA 0,03–0,05, tương quan quỹ đạo −0,1 đến 0,24 ở mọi cấu hình, kể cả mô hình gốc: nhiễu.
  |cent| theo nốt: LoRA 788–884 (không F0, không Hz: 788 — thấp nhất; có F0: 825), mô hình gốc 1003. Phần giảm đến từ
  âm vực đúng nhạc cụ hơn, không phải từ bám F0.
- **Tắt dần**: −0,8 đến −2,0 dB trung bình với LoRA (clip thật +1,1 dB); không còn lỗi im lặng như khi dùng top-p.
- **Quét CFG** γ ∈ {1; 2; 3,5; 5} (3 clip/nhạc cụ, sinh theo F0 thật): |cent| 1155 / 1061 / 941 / 833, RPA 0,04 / 0,06 /
  0,01 / 0,06, tương quan 0,11 / 0,19 / 0,19 / −0,05: chưa có xu hướng đáng tin.
- **Text điều khiển** (3 seed, không F0; chênh dương = đúng hướng). Âm vực low → high (bán cung), gốc / LoRA: đàn bầu
  +8,85 / +7,37; đàn tranh −2,60 / +8,70; sáo trúc +5,47 / +1,90. Tốc độ slow → fast (onset/s), gốc / LoRA: đàn bầu
  +1,25 / −1,00; đàn tranh +1,92 / −2,25; sáo trúc −1,00 / −4,17. **Kết luận:** mô hình gốc đã điều khiển được âm vực
  (đàn bầu, sáo trúc) và tốc độ (đàn bầu, đàn tranh); LoRA chỉ cải thiện âm vực đàn tranh và làm mất điều khiển tốc độ
  ở cả 3 nhạc cụ. Giả thuyết: cụm register/pace chỉ có trong `captions_en` (P = 0,2 khi train) và nhãn pace là ước lượng.
  **Lưu ý:** 3 seed là quá ít; run5a đo lại với 16 clip + khoảng tin cậy và phần "đảo chiều tốc độ" không lặp lại (xem mục run5a).

**Đánh giá run4: Top-1 nhạc cụ + FAD** (Kaggle `musicgen-vn-eval-run4`, 28/11/2026; `notebooks/eval_run4_top1_fad.ipynb`,
kết quả ở `outputs/kaggle_eval_run4/`; notebook đã lưu kèm output). 96 clip sinh/nhạc cụ/cấu hình, cùng câu mô tả (không Hz)
và seed. Sinh theo lô 16 clip: 50–56 s cho 96 clip, tức 0,52–0,58 s/clip trên T4 (RTF ≈ 0,14 theo thông lượng; mỗi lô ≈ 9 s).
Bộ phân loại: hồi quy logistic trên embedding CLAP (`laion/clap-htsat-unfused`), train trên clip thật của train, C = 30 chọn trên val.

| Top-1 nhạc cụ | Đàn bầu | Đàn tranh | Sáo trúc | Cân bằng |
|---|---|---|---|---|
| Clip thật, test (trần của bộ phân loại) | 0,557 | 0,982 | 0,960 | 0,833 |
| Mô hình gốc | 0,042 | 0,510 | 0,979 | 0,510 |
| LoRA | 0,188 | 0,885 | 0,979 | 0,684 |
| LoRA + F0 | 0,250 | 0,906 | 0,948 | 0,701 |

| FAD (so với clip thật val+test; ± độ lệch trên tập con 80%) | Đàn bầu | Đàn tranh | Sáo trúc |
|---|---|---|---|
| CLAP: clip thật train (mốc) | 0,329 | 0,273 | 0,238 |
| CLAP: mô hình gốc | 0,697 | 0,694 | 0,480 |
| CLAP: LoRA | 0,511 | 0,441 | 0,467 |
| CLAP: LoRA + F0 | 0,483 | 0,471 | 0,481 |
| VGGish: clip thật train (mốc) | 3,39 | 3,12 | 2,38 |
| VGGish: mô hình gốc | 4,04 | 4,61 | 3,73 |
| VGGish: LoRA | 2,70 | 3,66 | 2,76 |
| VGGish: LoRA + F0 | 2,76 | 3,57 | 3,02 |

- LoRA **có học được âm sắc**: Top-1 cân bằng 0,51 → 0,68; FAD-CLAP giảm khoảng một nửa khoảng cách tới mốc thật–thật với
  đàn bầu (0,70 → 0,51) và đàn tranh (0,69 → 0,44). Độ lệch trên tập con chỉ ~0,01, nhỏ hơn nhiều so với các chênh lệch này.
- **Đàn tranh** tốt nhất (Top-1 0,89 so với trần 0,98). **Sáo trúc**: mô hình gốc đã sinh được tiếng sáo (0,98), LoRA không thêm gì
  trên CLAP (VGGish thì có giảm). **Đàn bầu** yếu nhất: 73/96 clip LoRA bị nhận là đàn tranh; nhưng chính bộ phân loại cũng chỉ
  nhận đúng 56% đàn bầu thật của người chơi test (nhầm sang đàn tranh), nên con số đàn bầu kém tin cậy.
- F0 không thay đổi kết luận (khớp với "lợi từ F0 ≈ 0").
- Số không so được với proposal (FAD 4,65, Top-1 88,4%): khác embedding, tập tham chiếu và bộ phân loại; proposal không ghi cách đo.
  FAD tính với 40–145 clip tham chiếu nên bị lệch; chỉ so giữa các cấu hình.

**Trần cao độ và dò cấu hình sinh cho run4** (Kaggle, 01/12/2026; `notebooks/sweep_pitch_fad_run4.ipynb`, đã lưu output;
không train). Checkpoint run4, dataset `4e97fc5`. Cấu hình mặc định cho lại **đúng** FAD/Top-1 của "Đánh giá run4" ở trên
(CLAP 0,511 / 0,441 / 0,467; VGGish 2,70 / 3,66 / 2,76; Top-1 0,19 / 0,89 / 0,98): số đo tái lập được.

Bước 0, RPA trên 104 clip test (40 / 40 / 24), [khoảng tin cậy 95% bootstrap]:

| Cấu hình | RPA | RCA | Ý nghĩa |
|---|---|---|---|
| âm tổng hợp theo F0 | 0,986 | 0,986 | phép đo đúng |
| clip thật đo lại | 0,981 | 0,983 | pYIN ổn định |
| clip thật qua EnCodec | **0,947** [0,933–0,959] | 0,956 | **trần** của mô hình sinh mã EnCodec |
| clip thật chấm theo F0 clip khác | **0,085** [0,064–0,110] | 0,176 | **mức ngẫu nhiên** |
| mô hình gốc | 0,036 [0,023–0,051] | 0,087 | |
| LoRA + F0 đúng | 0,036 [0,025–0,048] | 0,075 | |
| LoRA, chấm theo F0 clip khác | 0,034 [0,024–0,047] | 0,085 | |

- Thước đo đáng tin (trần 0,95, cách xa mức ngẫu nhiên). Thất bại cao độ nằm ở mô hình.
- **Mô hình không dùng F0**: RPA với F0 đúng − F0 clip khác = +0,002 [−0,014; +0,015]; LoRA + F0 − mô hình gốc = −0,000
  [−0,018; +0,015]. Cả hai mô hình còn dưới mức ngẫu nhiên (âm vực sinh ra lệch khỏi người chơi test).
- |cent| theo nốt: LoRA + F0 đúng 748, chấm theo F0 clip khác 839, mô hình gốc 970. F0 có thể kéo âm vực chung lại một chút
  (chưa kiểm định theo cặp), nhưng không giúp bám từng nốt. Muốn có cao độ phải đổi phương pháp (musicgen-melody, chỉnh cao độ
  sau khi sinh), không phải train thêm bộ điều kiện F0 hiện tại.
- Lưu ý mốc 28,4 cent của proposal: với cách đo này, riêng clip thật qua EnCodec đã lệch trung bình 44 cent (đàn tranh 103).

Dò cấu hình sinh cho LoRA (không F0), 64 clip/nhạc cụ, tham chiếu = clip thật val. Điểm = trung bình tỉ số FAD (CLAP, VGGish ×
3 nhạc cụ) so với mặc định; loại cấu hình tăng khung im lặng > 2 điểm %. Quy tắc định trước khi chạy.

| Cấu hình | Điểm | Ghi chú |
|---|---|---|
| mặc định γ 3,5, T 1,0, top-k 250 | 1,000 | |
| γ 2 / 3 / 4 / 5 | 1,029 / 1,029 / 1,041 / 1,069 | |
| T 0,8 / 0,9 / 1,1 | 1,184 (loại: 7,3% khung im lặng) / 1,024 / 0,994 | T thấp lại gây tắt dần |
| top-k 50 / 100 / 500 | 1,115 / 1,048 / **0,965** (chọn) | |
| T 1,1 + top-k 500 | 1,028 | |

Kiểm trên test (96 clip/nhạc cụ, tham chiếu = clip thật test), chênh FAD top-k 500 − mặc định [khoảng 2,5–97,5% trên tập con 80%]:
đàn bầu CLAP +0,000 [−0,014; +0,014], VGGish **+0,403** [+0,298; +0,490]; đàn tranh CLAP **+0,028** [+0,002; +0,047], VGGish
−0,148 [−0,365; +0,099]; sáo trúc CLAP **+0,012** [+0,007; +0,019], VGGish **+0,409** [+0,298; +0,572].
→ Lợi thế trên val (3,5%) không lặp lại trên test, còn tệ hơn ở 4/6 ô. **Giữ mặc định MusicGen.** Chênh lệch giữa các cấu hình trên
val chỉ ±5%, trong mức dao động của tập val nhỏ. FAD không cải thiện được bằng cách sinh; phải đổi ở lúc train.
FAD mặc định với tham chiếu chỉ test (mốc mới để so run sau): CLAP 0,618 / 0,412 / 0,430; VGGish 3,52 / 4,54 / 3,44.

**run5a** (Kaggle, 02/12/2026; `notebooks/run5_lora_f0_newdata.ipynb`, đã lưu output; checkpoint là output của notebook
Kaggle, chưa tải về máy). Kiến trúc và siêu tham số **giống run4** (LoRA proposal r = 4, LR 1e-4, FiLM + cross-attention + dịch
cao độ), khác ở dataset `781a489` (2.255 clip, 32 nguồn) và 12 epoch thay vì 6. Cache EnCodec 9.747 mục (244 s), 104 s/epoch,
train 21 phút. Val tốt nhất 3,4436 ở epoch 12 (gốc 3,4693, −0,026; ngay sau khởi tạo 3,6375); val còn giảm ở epoch cuối.
Lợi từ F0 trên val tăng dần nhưng vẫn ≤ +0,003 nat.

| | train | validation | test |
|---|---|---|---|
| Đàn bầu | 835 / 7 | 96 / 3 | 75 / 2 |
| Đàn tranh | 753 / 4 (không đổi) | 83 / 3 (không đổi) | 57 / 2 (không đổi) |
| Sáo trúc | 285 / 7 | 36 / 2 | 35 / 2 |

| Test loss | Mô hình gốc | LoRA | LoRA + Hz | LoRA + F0 | LoRA + Hz + F0 |
|---|---|---|---|---|---|
| Đàn bầu | 3,787 | 3,766 | 3,766 | 3,766 | 3,766 |
| Đàn tranh | 3,475 | **3,481** | 3,481 | 3,481 | 3,481 |
| Sáo trúc | 3,297 | 3,263 | 3,262 | 3,257 | 3,257 |
| Trung bình | 3,520 | 3,503 | 3,503 | 3,501 | 3,501 |

- Đàn bầu và sáo trúc có test mới nên không so số tuyệt đối với run4. **Đàn tranh** (train/val/test giữ nguyên) là chỗ duy nhất so
  trực tiếp: test loss LoRA 3,481, **kém** mô hình gốc (3,475) và kém run4 (3,469). Nhưng FAD/Top-1 bên dưới không thấy đàn tranh
  tệ đi, nên mức chênh loss 0,01 này không thể hiện ra âm thanh.
- **Cao độ** (6 clip/nhạc cụ): RPA 0,02–0,07, tương quan quỹ đạo −0,3 đến 0,33 ở mọi cấu hình: nhiễu, như run4.
- **Text điều khiển**, đo lại chặt hơn run4: 16 clip mỗi cặp câu, sinh theo lô, khoảng tin cậy 95% bootstrap (chênh dương = đúng
  hướng; register: bán cung, pace: onset/s). Mô hình gốc: đàn bầu register **+7,83** [+1,92; +13,46], pace **+1,94** [+0,52; +3,13].
  LoRA: đàn bầu register +2,77 [−0,44; +6,09], pace +0,08 [−1,47; +1,55] (mất điều khiển); đàn tranh pace **+1,45** [+0,33; +2,50]
  (có điều khiển). Mọi ô còn lại có CI chứa 0. Kết luận của run4 "LoRA làm đảo chiều tốc độ ở cả 3 nhạc cụ" (3 seed) **không lặp lại**;
  điều còn đứng được: LoRA làm mất phần điều khiển âm vực và tốc độ mà mô hình gốc có với đàn bầu.

**Đánh giá run5a: Top-1 nhạc cụ + FAD** (Kaggle, 03/12/2026; `notebooks/eval_top1_fad.ipynb`, đã lưu output). Cùng cách đo với
"Đánh giá run4" (câu mô tả, seed, 96 clip/nhạc cụ/cấu hình), dữ liệu đúng revision của checkpoint. Bộ phân loại train lại trên train
mới: C = 0,1 (mép dưới của lưới thử), val bacc 0,812 (run4: 0,947).

| Top-1 nhạc cụ | Đàn bầu | Đàn tranh | Sáo trúc | Cân bằng |
|---|---|---|---|---|
| Clip thật, val | 0,438 | 1,000 | 1,000 | 0,812 |
| Clip thật, test (trần của bộ phân loại) | 0,320 | 1,000 | 1,000 | 0,773 |
| Mô hình gốc | 0,021 | 0,552 | 0,927 | 0,500 |
| LoRA | 0,604 | 0,875 | 1,000 | 0,826 |
| LoRA + F0 | 0,594 | 0,885 | 1,000 | 0,826 |

| FAD (± độ lệch trên tập con 80%) | Tham chiếu | Đàn bầu | Đàn tranh | Sáo trúc |
|---|---|---|---|---|
| CLAP: clip thật train (mốc) | val+test | 0,529 | 0,273 | 0,115 |
| CLAP: mô hình gốc | val+test | 0,707 | 0,694 | 0,414 |
| CLAP: LoRA | val+test | 0,455 | **0,424** ±0,010 | 0,301 |
| CLAP: LoRA + F0 | val+test | 0,476 | 0,440 | 0,302 |
| VGGish: clip thật train (mốc) | val+test | 5,28 | 3,12 | 0,69 |
| VGGish: mô hình gốc | val+test | 4,79 | 4,61 | 5,50 |
| VGGish: LoRA | val+test | 3,81 | **3,29** ±0,10 | 2,39 |
| VGGish: LoRA + F0 | val+test | 3,43 | 3,15 | 2,50 |
| CLAP: thật train / gốc / LoRA | chỉ test | 0,551 / 0,722 / 0,550 | 0,268 / 0,667 / 0,425 | 0,188 / 0,442 / 0,273 |
| VGGish: thật train / gốc / LoRA | chỉ test | 6,52 / 4,55 / 4,25 | 3,85 / 5,47 / 4,18 | 1,19 / 6,74 / 2,36 |

- **Đàn tranh so được với run4** (cùng clip tham chiếu): mốc thật train (0,273) và mô hình gốc (0,694) trùng khít bảng run4, nên
  hai lần đo cùng thước. LoRA run5a hơn run4 một chút: CLAP 0,424 so với 0,441, VGGish 3,29 so với 3,66 (gần mốc thật 3,12).
  Hàng nhầm lẫn đàn tranh của LoRA [12, 84, 0] so với run4 [9, 85, 2]: như nhau. Giả thuyết "kênh mới làm đàn tranh kém đi" không
  được ủng hộ.
- **Đàn bầu**: Top-1 LoRA 0,60 (run4: 0,19; mô hình gốc ≈ 0,02 với cả hai bộ phân loại). Bộ phân loại khác nên không so số trực tiếp,
  nhưng mức tăng lớn hơn hẳn mức dao động; khả năng cao là nhờ train đàn bầu tăng từ 382 lên 835 clip. **Thước đo đàn bầu bị lệch
  nguồn**: clip thật test chỉ được nhận đúng 32% (36/75 bị đoán là đàn tranh), và mốc thật train có FAD **xấu hơn** mô hình gốc
  (VGGish 5,28 so với 4,79). Tức bản thu đàn bầu ở val/test khác hẳn ở train; LoRA "vượt" clip thật là vì giống train, không phải
  vì hay hơn. Chỉ số đàn bầu đo "giống tập train" nhiều hơn "đúng nhạc cụ".
- **Sáo trúc**: run4 LoRA gần như không đổi FAD-CLAP so với mô hình gốc; run5a giảm rõ (0,41 → 0,30; VGGish 5,50 → 2,39).
  Tập tham chiếu sáo trúc đã đổi nên không so với run4.
- F0 không đổi kết luận (LoRA + F0 lúc hơn lúc kém LoRA, trong mức nhiễu).
- CLAP 512 chiều với 35–171 clip tham chiếu cho ma trận hiệp phương sai suy biến (scipy cảnh báo); FAD chỉ dùng để so trong
  cùng một lần đo.
- **Kết luận:** run5a ngang hoặc hơn run4 ở mọi chỗ so được (đàn tranh) và LoRA mang lại nhiều hơn rõ rệt ở đàn bầu, sáo trúc.
  Cái giá vẫn là điều khiển bằng câu mô tả (xem trên). Với 2–3 nguồn mỗi nhạc cụ ở val/test, chỉ số bị điều kiện thu chi phối.

**run3** (Kaggle v4, 26/11/2026; checkpoint và `metrics.json` ở `outputs/kaggle_run3_v4/`, không commit):

| Test loss | Mô hình gốc | LoRA | LoRA + Hz | LoRA + F0 | LoRA + Hz + F0 |
|---|---|---|---|---|---|
| Đàn bầu | 3,923 | 3,849 | 3,849 | 3,847 | 3,848 |
| Đàn tranh | 3,728 | 3,700 | 3,700 | 3,701 | 3,701 |
| Sáo trúc | 2,750 | 2,744 | 2,744 | 2,741 | 2,742 |
| Trung bình | 3,467 | 3,431 | 3,431 | 3,430 | 3,430 |

- **Mức tắt dần** (nửa sau so với nửa đầu), lấy mẫu mặc định: LoRA +0,5 đến +1,7 dB, clip thật +1,5 dB (`outputs/kaggle_run3_v4/local_pitch_eval_default_sampling.json`).
- **Cao độ**: RPA ≈ 0,03–0,09, tương quan quỹ đạo ≈ 0 ở mọi cấu hình, kể cả mô hình gốc.
- **Text điều khiển âm vực**: đúng hướng với sáo trúc (+15 bán cung), nhưng mô hình gốc cũng làm được. Tốc độ: không điều khiển được.

**run2** (07/11, dataset cũ, val/test chỉ sáo trúc): val 2,9008 → 2,8898; test −0,018. Ô kiểm tra F0 lệch từ −490 đến −2.600 cent.
