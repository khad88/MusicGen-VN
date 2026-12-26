# MusicGen-VN

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![PyTorch](https://img.shields.io/badge/PyTorch-FP16%20%2F%20CUDA-ee4c2c)
![Model](https://img.shields.io/badge/Base-facebook%2Fmusicgen--small-indigo)
![Adapter](https://img.shields.io/badge/PEFT-LoRA%2033.1%20MiB-success)
![License](https://img.shields.io/badge/Base%20Weights-CC--BY--NC%204.0-lightgrey)

Đồ án tốt nghiệp (Học viện Công nghệ Bưu chính Viễn thông – PTIT): tinh chỉnh `facebook/musicgen-small` bằng LoRA để sinh đoạn âm thanh 4 giây của **đàn bầu, đàn tranh và sáo trúc** từ câu mô tả tiếng Anh, có điều khiển độ sáng âm sắc (ấm / sáng) qua câu mô tả.

<p align="center">
  <img src="assets/studio-compare.png" alt="MusicGen-VN Studio - Chế độ so sánh đàn bầu" width="90%" />
  <br />
  <em>MusicGen-VN Studio ở chế độ So sánh trên đàn bầu: LoRA-Timbre-EQ, mô hình gốc và bản thu thật.</em>
</p>

Dự án gồm ba phần chạy độc lập, nối với nhau qua dataset trên Hugging Face và file checkpoint:

```mermaid
flowchart LR
    A[YouTube] --> B["Pipeline dữ liệu<br/>src/ + Streamlit"]
    B --> C[("HF dataset<br/>vn-traditional-instruments")]
    C --> D["Huấn luyện + đánh giá LoRA<br/>notebooks/ trên Kaggle"]
    D --> E[("checkpoint<br/>.pt + .json")]
    E --> F["Web Studio<br/>src/gui/"]
```

## Kết quả chính

Mô hình chính là **LoRA-Timbre-EQ** (thư mục `checkpoints/run7/`). Đây là LoRA-Timbre (`checkpoints/run6/`) huấn luyện thêm tăng cường EQ nghiêng phổ, với nhãn độ sáng tính lại sau EQ. Cả hai dùng LoRA `r = 16`, `α = 32` trên `q/v/out` của self-attention, `k/v/out` của cross-attention và `fc1/fc2` (tổng ~1,47% tham số toàn mô hình, checkpoint **33,1 MiB**); bộ mã hóa văn bản T5 giữ nguyên.

| Đo trên tập test (người chơi không có trong train) | Đàn bầu | Đàn tranh | Sáo trúc |
|---|---:|---:|---:|
| Top-1 nhạc cụ, mô hình gốc → LoRA-Timbre-EQ | 0,03 → **0,99** | 0,61 → **1,00** | 0,89 → **1,00** |
| FAD-CLAP, mô hình gốc → LoRA-Timbre-EQ *(thấp hơn là tốt hơn)* | 0,71 → **0,50** | 0,69 → **0,37** | 0,41 → **0,26** |
| Tỉ lệ "bright" sáng hơn "mellow" (cùng seed, 32 cặp/nhạc cụ), LoRA-Timbre → LoRA-Timbre-EQ | 0,56 → **0,84** | 0,88 → **1,00** | 0,47 → **0,91** |

- **Top-1** dùng bộ phân loại logistic trên embedding CLAP (`laion/clap-htsat-unfused`), huấn luyện trên clip thật `train+val`. **FAD** tính so với clip thật `val+test`.
- Checkpoint được chọn theo **âm thanh sinh ra** (Top-1 ≥ 0,9, rồi FAD-CLAP thấp nhất), không theo `val loss`. Val loss không phản ánh chất lượng âm thanh sinh tự do, và mô hình quá khớp nhanh trên bản thu tập train.
- Lấy mẫu theo mặc định của MusicGen (`temperature = 1,0`, `top_k = 250`, `CFG = 3,5`). Dùng `top_p = 0,92` với `T = 0,85` làm LoRA tắt dần về im lặng.

<p align="center">
  <img src="assets/test-top1-fad.png" alt="Top-1 và FAD-CLAP trên tập test" width="49%" />
  <img src="assets/val-loss-vs-fad.png" alt="Val loss và FAD-CLAP theo epoch" width="49%" />
  <br />
  <em>Trái: Top-1 và FAD-CLAP trên tập test. Phải: Val loss tăng dần trong khi FAD-CLAP đạt mức tốt nhất ở epoch 6.</em>
</p>

### Điều khiển thuộc tính bằng câu mô tả

Phép đo thực hiện trên **32 cặp câu trái nghĩa** cùng mã ngẫu nhiên cho mỗi nhạc cụ trong [eval_attribute_control.ipynb](notebooks/eval_attribute_control.ipynb) (`brightness` và `brightness_short`).

<p align="center">
  <img src="assets/attribute-control.png" alt="Win rate 8 phép thử điều khiển thuộc tính" width="90%" />
</p>

### So sánh với các mô hình sinh nhạc mở

Tất cả mô hình được chạy lại trên cùng **GPU NVIDIA L4 24 GB** (FP16), cùng câu mô tả, cùng bộ chấm (`96` đoạn/nhạc cụ, `32` cặp ấm/sáng). Chi tiết trong [eval_compare_open_models.ipynb](notebooks/eval_compare_open_models.ipynb). Dấu `*` chỉ tỉ lệ thắng có ý nghĩa sau hiệu chỉnh Bonferroni (`p < 0,05/18`).

| Mô hình | Kiểu sinh | Top-1 (bầu / tranh / sáo) | FAD-CLAP (bầu / tranh / sáo) | Tỉ lệ thắng "sáng" | RTF (s/clip) |
|---|---|---:|---:|---:|---:|
| Thật – thật *(mốc)* | – | 0,97 / 1,00 / 1,00 | 0,53 / 0,27 / 0,11 | – | – |
| **LoRA-Timbre-EQ** *(đề xuất)* | Tự hồi quy, LoRA | **1,00 / 1,00 / 1,00** | **0,50 / 0,31 / 0,26** | **0,94\* / 0,91\* / 0,91\*** | 1,84 (7,4 s) |
| MusicGen-small gốc | Tự hồi quy | 0,03 / 0,67 / 0,89 | 0,68 / 0,63 / 0,37 | 0,78\* / 0,66 / 0,62 | 1,81 (7,2 s) |
| MusicGen-medium (1,5B) | Tự hồi quy | 0,10 / 0,88 / 0,91 | 0,53 / 0,48 / 0,38 | 0,72 / 0,72 / 0,81\* | 3,56 (14,3 s) |
| MusicGen-large (3,3B) | Tự hồi quy | 0,00 / 1,00 / 0,99 | 0,70 / 0,34 / 0,27 | 0,84\* / 0,88\* / 0,44 | 3,57 (14,3 s) |
| Stable Audio Open 1.0 | Khuếch tán (6 s) | 0,03 / 0,92 / 0,99 | 0,91 / 0,81 / 0,41 | 0,56 / 0,69 / 0,78\* | 2,40 (14,4 s) |
| ACE-Step 1.5 (turbo) | Khuếch tán (10 s) | 0,01 / 0,98 / 0,10 | 0,75 / 0,61 / 0,81 | 0,88\* / 0,94\* / 1,00\* | 0,14 (1,4 s) |

*(Lưu ý: lần sinh lại trên L4 dùng seed khác với lần đo gốc trên Kaggle ở bảng đầu, nên số của `LoRA-Timbre-EQ` có dao động nhỏ do ngẫu nhiên khi lấy mẫu.)*

### Hiệu năng suy luận & dung lượng

| Hạng mục | Thời gian sinh 4 s (CFG 3,5) | RTF |
|---|---:|---:|
| NVIDIA L4 24 GB (Colab, FP16, đã gộp LoRA) | 7,4 s *(gốc: 7,2 s)* | 1,84 |
| NVIDIA T4 16 GB (Kaggle, FP16) | ~7,5 s | ~1,9 |
| NVIDIA GeForce MX570 2 GB (FP16, chưa gộp LoRA) | 8,2–8,6 s *(gốc: 5,2 s)* | ~2,1 |
| Dung lượng checkpoint LoRA (`musicgen_vn_lora_best.pt`) | **33,1 MiB** | – |

### Hạn chế hiện tại
- Độ sáng được đo bằng chính `spectral centroid` dùng để gán nhãn. Ở sáo trúc, phần lớn mức tăng độ sáng đến từ việc thổi cao hơn khoảng 2 bán cung.
- Đàn tranh giảm khả năng theo nhịp độ. Các thuộc tính khác (âm vực, rung, hướng giai điệu) và điều khiển cao độ chưa đạt được.
- Chưa có đánh giá cảm quan bằng người nghe (MOS).

## Dataset

Dataset tự xây từ các bản thu độc tấu trên YouTube, đã duyệt bằng tai, lưu trên Hugging Face tại [`vn-traditional-instruments/vietnamese-traditional-instruments`](https://huggingface.co/datasets/vn-traditional-instruments/vietnamese-traditional-instruments). Bản dùng cho mô hình chính là revision `781a489` (bản v5): **2.255 đoạn 4 giây** (WAV mono, 32 kHz) từ **32 bản thu** thuộc **6 kênh**.

- Chia `train / val / test` **80 / 10 / 10** riêng cho từng nhạc cụ, theo bản thu và theo kênh. Với đàn bầu và đàn tranh, `val/test` là người chơi chưa gặp lúc train. Sáo trúc mới có một kênh nên chỉ chia theo bản thu.
- Mỗi đoạn có đường F0 200 khung (50 khung/giây) và câu mô tả tiếng Anh theo thuộc tính (âm vực, nhịp độ, độ sáng, cường độ). Ngưỡng các thuộc tính chia ba mức trong từng nhạc cụ, lấy từ tập train.

## Cấu trúc repo

```text
assets/                      Hình ảnh minh họa dùng trong README
src/                         Pipeline dữ liệu và Web Studio
  preprocess/                audio_io, segmenter, feature_extractor, pitch_features, captions, review, solo_check...
  build_dataset_youtube.py   Tải một video và cắt thành đoạn 4 giây
  dataset_app.py             Giao diện Streamlit: xử lý video, nghe duyệt, chia tập, export
  dataset_splits.py          Chia train/val/test theo bản thu và kênh
  export_hf_dataset.py       Xuất AudioFolder; upload_hf_dataset.py đẩy lên Hugging Face
  gui/                       Web Studio (FastAPI + HTML/CSS/JS thuần), chạy checkpoint thật
notebooks/                   Huấn luyện và đánh giá trên Kaggle / Colab
  train_lora_timbre_eq_brightness.ipynb   LoRA-Timbre-EQ (mô hình chính, run7)
  train_lora_timbre_dataset_v5.ipynb      LoRA-Timbre (đối chứng EQ, run6)
  eval_attribute_control.ipynb            Đo khả năng theo thuộc tính trong câu mô tả
  eval_compare_open_models.ipynb          So sánh với MusicGen small/medium/large, Stable Audio Open, ACE-Step
  archive/                                Các lần chạy cũ (run1–run5)
tests/                       Kiểm thử pipeline dữ liệu (dữ liệu tạm, không gọi mạng)
archive/                     Code không còn dùng
docs/                        Tài liệu Docsify theo khung đồ án
thesis/                      Bản thảo khung đồ án
checkpoints/, data/, outputs/  Không commit
```

## Cài đặt

Windows dùng `.venv\Scripts\python`, macOS/Linux dùng `.venv/bin/python`.

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Tải YouTube cần Deno, Node.js hoặc Bun trên máy. FFmpeg đi kèm `imageio-ffmpeg`.

## Sử dụng

### Web Studio

Cần file `checkpoints/run7/musicgen_vn_lora_best.pt` và file `.json` đi kèm (tải từ output của notebook trên Kaggle).

```bash
.venv/bin/python src/gui/run.py        # http://localhost:7860
```

- Chọn nhạc cụ và độ sáng, rồi chọn chế độ: **"Một bản"**, **"So sánh"** (với mô hình gốc và một đoạn đàn thật trong tập test), **"Ấm và sáng"** (hai đoạn cùng seed, chỉ khác độ sáng trong câu mô tả) hoặc **"Mô hình gốc"**.
- Mặc định chạy CUDA `fp16` nếu còn đủ VRAM. Đặt `MUSICGEN_VN_DEVICE=cpu` hoặc `cuda` để chọn thiết bị, `MUSICGEN_VN_CKPT` để dùng checkpoint khác.
  > **Lưu ý trên GPU 2 GB VRAM** (như NVIDIA MX570): ở chế độ *So sánh* với độ dài 4 s, khi mở đồng thời nhiều tab trình duyệt có thể chạm trần VRAM làm lượt LoRA bị paging sang RAM hệ thống và chậm hơn đáng kể. Nên đóng bớt tab nặng hoặc dùng chế độ *Một bản*.
- File sinh ra lưu ở `outputs/studio/`. Clip thật cho chế độ so sánh được tạo bằng `src/gui/make_reference_clips.py --export data/exports/<export>`.

### Pipeline dữ liệu

```bash
.venv/bin/python -m streamlit run src/dataset_app.py      # http://localhost:8501
```

1. Dán link video, chọn nhạc cụ, bấm **Xử lý video**. Audio được chuẩn hóa −16 LUFS, cắt cửa sổ 4 giây (bước 2 giây), rồi tính pYIN, đường F0 và các thuộc tính giai điệu.
2. Nghe từng đoạn, sửa câu mô tả, chọn `keep` / `reject`, rồi lưu kết quả duyệt.
3. Đề xuất và xác nhận chia tập; có thể chỉnh tay trước khi xác nhận.
4. Export các nguồn đã chọn ra `data/exports/`.

Các bước tương ứng chạy bằng dòng lệnh:

```bash
.venv/bin/python src/build_dataset_youtube.py --url "https://youtu.be/VIDEO_ID" --instrument sao_truc
.venv/bin/python src/export_hf_dataset.py --input data/processed/<nhac_cu>/<video_id> --output-dir data/exports/<ten>
.venv/bin/hf auth login
.venv/bin/python src/upload_hf_dataset.py --input data/exports/<ten> --repo-id vn-traditional-instruments/vietnamese-traditional-instruments
```

Quy tắc giữ trong code:
- Mọi đoạn của cùng một bản thu luôn nằm cùng một tập, để không rò rỉ dữ liệu giữa `train/val/test`.
- Chỉ đoạn đã duyệt (`approved`) và có câu mô tả đã duyệt (`reviewed`) mới được export.
- Audio export phải đúng WAV mono, 32 kHz, 128.000 mẫu.
- Mọi lần sửa metadata đều sao lưu vào `review_backups/`, ghi nguyên tử và từ chối nếu file đã bị sửa từ trước.

### Huấn luyện

Notebook chạy trên Kaggle (GPU T4, bật Internet), dữ liệu lấy từ Kaggle Dataset `vn-traditional-instruments-v5`, dự phòng bằng Hugging Face ở revision đã ghim. Mỗi checkpoint `.pt` chỉ chứa tham số LoRA và có file `.json` đi kèm ghi cấu hình, để Studio dựng lại đúng kiến trúc.

### Kiểm thử

```bash
PYTHONUTF8=1 .venv/bin/python -m unittest discover -s tests -v
```

## Thông tin đồ án & Giấy phép

- **Đề tài:** Nghiên cứu và xây dựng hệ thống sinh âm thanh nhạc cụ dân tộc từ văn bản
- **Đơn vị:** Khoa Công nghệ Thông tin 1 – Học viện Công nghệ Bưu chính Viễn thông (PTIT)
- **Nhóm thực hiện:** Doãn Đăng Khoa · Nguyễn Minh Sáng
- **Giảng viên hướng dẫn:** TS. Nguyễn Xuân Đức
- **Giấy phép & dữ liệu:** Trọng số nền `facebook/musicgen-small` thuộc giấy phép **CC-BY-NC 4.0** (chỉ dùng cho mục đích phi thương mại). Các bản thu từ YouTube chỉ được sử dụng cho mục đích nghiên cứu.
