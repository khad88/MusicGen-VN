# MusicGen-VN

Đồ án tốt nghiệp (PTIT): tinh chỉnh `facebook/musicgen-small` bằng LoRA để sinh đoạn âm thanh 4 giây của
**đàn bầu, đàn tranh, sáo trúc** từ câu mô tả, và thử điều khiển cao độ bằng đường F0.

Dự án gồm ba phần, chạy độc lập và nối với nhau qua dataset trên Hugging Face và file checkpoint:

```mermaid
flowchart LR
    A[YouTube] --> B["Pipeline dữ liệu<br/>src/ + Streamlit"]
    B --> C[("HF dataset<br/>vn-traditional-instruments")]
    C --> D["Huấn luyện LoRA<br/>notebooks/ trên Kaggle"]
    D --> E[("checkpoint<br/>.pt + .json")]
    E --> F["Web Studio<br/>src/gui/"]
```

## Trạng thái (28/11/2026)

| Phần | Trạng thái |
|---|---|
| Dataset | 1.808 clip 4 s (32 kHz mono) từ 28 bản thu, 9 kênh YouTube; chia train/val/test theo nhạc cụ và **theo kênh** (đàn bầu và đàn tranh có val/test không trùng người chơi với train; sáo trúc mới có 1 kênh); mỗi clip có đường F0 200 khung và caption tiếng Anh theo thuộc tính. Đã upload (revision `4e97fc5`, dùng cho run4); run3 dùng bản 1.287 clip |
| LoRA (run4) | Test loss trung bình 3,013 → **2,994** (−0,7%; đàn bầu −1,1%), đo trên người chơi chưa gặp lúc train (đàn bầu, đàn tranh). r = 4 trên q/v self-attention + k/v cross-attention. run3 (test cùng kênh): −1,0% |
| Giống nhạc cụ (Top-1, FAD) | LoRA rõ ràng hơn mô hình gốc: Top-1 nhạc cụ (bộ phân loại CLAP) 0,51 → 0,68; FAD-CLAP đàn bầu 0,70 → 0,51, đàn tranh 0,69 → 0,44. Đàn tranh tốt (0,89), sáo trúc mô hình gốc đã tốt, đàn bầu còn yếu (0,19) |
| Điều khiển cao độ (F0) | **Chưa đạt.** FiLM, cross-attention, Hz trong câu, làm nhiễu lịch sử (run3) và tăng cường dịch cao độ (run4) đều không giúp mô hình bám cao độ (lợi từ F0 ≈ 0) |
| Chất lượng âm thanh | Hết lỗi tắt dần sau khi đổi cách lấy mẫu sang mặc định MusicGen (T = 1,0, top-k 250) |
| Web Studio | Chạy được với checkpoint run4 (hoặc run3/run2), có so sánh A/B với mô hình gốc và clip thật |

Chi tiết những chỗ thực tế khác với proposal, kèm số đo: **[PROPOSAL_VS_IMPLEMENTATION.md](PROPOSAL_VS_IMPLEMENTATION.md)**.
Các con số FAD, MOS, Top-1… trong `docs/` và `thesis/` là mục tiêu của khung đồ án, chưa có code nào đo được.

## Cấu trúc repo

```text
src/                      Pipeline dữ liệu (tải, cắt, đặc trưng, duyệt, chia tập, export, upload)
  preprocess/             Các bước xử lý: audio_io, segmenter, pitch_features, captions, solo_check...
  dataset_app.py          Giao diện Streamlit để xử lý video, nghe duyệt, chia tập, export
  gui/                    Web Studio (FastAPI + JS thuần) chạy checkpoint thật
notebooks/
  run4_lora_f0_pitchshift.ipynb  Huấn luyện + đánh giá hiện hành (Kaggle): run3 + dataset mới + dịch cao độ
  run3_lora_f0_v3.ipynb   Bản ghi run3
  run1_*, run2_*          Bản ghi các lần chạy trước (giữ nguyên để đối chiếu)
tests/                    Kiểm thử pipeline dữ liệu (dữ liệu tạm, không gọi mạng)
docs/                     Tài liệu Docsify theo khung đồ án
thesis/                   Bản thảo đồ án (.md -> .docx)
checkpoints/              Checkpoint LoRA (không commit; đặt ở checkpoints/run4/ hoặc checkpoints/run3/)
data/                     Dữ liệu (không commit): raw/, processed/, exports/, excluded/
```

## Cài đặt

Windows dùng `.venv\Scripts\python`, macOS/Linux dùng `.venv/bin/python`.

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Tải YouTube cần Deno, Node.js hoặc Bun trên máy; FFmpeg đi kèm `imageio-ffmpeg`.

## 1. Pipeline dữ liệu

### Giao diện Streamlit

```bash
.venv/bin/python -m streamlit run src/dataset_app.py      # http://localhost:8501
```

1. Dán link video, chọn nhạc cụ, bấm **Xử lý video**. Audio được cắt 4 s (bước 2 s), chuẩn hóa −16 LUFS,
   rồi tính pYIN, đường F0 và các thuộc tính giai điệu.
2. Nghe từng clip, sửa caption, chọn `pending` / `keep` / `reject`; nhập tên người duyệt rồi **Lưu kết quả duyệt**.
3. **Chia tập theo bản thu**: đề xuất 80/10/10 được tính **riêng cho từng nhạc cụ**. Giao diện cảnh báo
   nếu một nhạc cụ thiếu nguồn ở val/test. Có thể chỉnh tay trong bảng xem trước trước khi **Xác nhận**.
4. **Export các nguồn đã chọn** ra AudioFolder trong `data/exports/`.

Quy tắc giữ nguyên trong code:
- Mọi clip của cùng một bản thu (`source_id`) luôn nằm cùng một tập, để không rò rỉ dữ liệu.
- Chỉ clip `approved` có caption `reviewed` mới được export.
- Mọi lần sửa metadata đều sao lưu vào `review_backups/` và ghi nguyên tử.
- Video đăng lại cùng bản thu nhưng khác ID **chưa** được tự nhận diện; cần tránh thu trùng.

### Dòng lệnh

```bash
# Tải + xử lý một video
.venv/bin/python src/build_dataset_youtube.py --url "https://youtu.be/VIDEO_ID" --instrument dan_bau

# Thêm đường F0 + thuộc tính (features v3) cho nguồn đã xử lý trước đây (không cắt lại, không đổi kết quả duyệt)
.venv/bin/python src/refresh_features.py --all

# Duyệt tự động bằng tỉ lệ năng lượng hài âm (chỉ khi nhóm đồng ý; đánh dấu rõ là duyệt tự động)
.venv/bin/python src/auto_review.py --input data/processed/dan_bau/VIDEO_ID --min-ratio 0.72

# Dựng lại data/processed/ từ một bản export (khi máy không có thư mục gốc)
.venv/bin/python src/import_hf_export.py --export data/hf_snapshot/THU_MUC_EXPORT

# Export (val/test chỉ giữ cửa sổ không chồng nhau) và upload
.venv/bin/python src/export_hf_dataset.py --input data/processed/*/* --output-dir data/exports/TEN_MOI
.venv/bin/hf auth login
.venv/bin/python src/upload_hf_dataset.py --input data/exports/TEN_MOI \
  --repo-id vn-traditional-instruments/vietnamese-traditional-instruments --replace
```

Dataset: https://huggingface.co/datasets/vn-traditional-instruments/vietnamese-traditional-instruments
(bản hiện hành: revision `4e97fc5`; run3 dùng `66201ba`; run1/run2 dùng bản `17b716d`).

## 2. Huấn luyện (Kaggle)

`notebooks/run4_lora_f0_pitchshift.ipynb` (kế thừa `run3_lora_f0_v3.ipynb`) chạy trên Kaggle với GPU T4 và Internet bật:

- **Dữ liệu:** đọc từ Kaggle Dataset gắn vào notebook (bản sao của export). Nếu không có thì tải từ HF ở revision đã ghim.
- **Tốc độ:** mã EnCodec được cache một lần, khoảng 1 phút/epoch.
- **Mô hình:** LoRA theo proposal (q/v self + k/v cross), r = 4. Bộ điều kiện F0 gồm FiLM và token cao độ trong cross-attention. Clip train được tăng cường bằng dịch cao độ ±1, ±2 bán cung (đường F0 dịch theo).
- **Dò tham số trước khi train:**
  - rank × cách gắn LoRA và LR: tắt mặc định, vì đã chạy và cho kết quả trong mức nhiễu;
  - các phương án điều kiện F0: bật mặc định.
- **Đánh giá:**
  - test loss theo từng nhạc cụ;
  - cao độ, bằng cách tái tạo theo đường F0 thật của clip test;
  - quét CFG γ;
  - khả năng điều khiển bằng text.
- **Đầu ra** trong `/kaggle/working/`:
  - `checkpoints/run4/musicgen_vn_lora_best.pt` cùng file `.json` cấu hình;
  - `outputs/run4/metrics.json`, các biểu đồ, và file WAV mẫu.

Chạy thử cực nhỏ trên máy cá nhân: đặt `MGVN_SMOKE=1` (vài clip, CPU, 1 epoch).

## 3. Web Studio

Đặt checkpoint vào `checkpoints/run4/` (hoặc `checkpoints/run3/`; cả file `.pt` và `.json`), rồi chạy:

```bash
.venv/bin/python src/gui/run.py                           # http://localhost:7860
```

- Engine tự nhận kiến trúc từ file `.json`. Thứ tự ưu tiên: run4 → run3 → checkpoint run2 `checkpoints/musicgen_vn_lora.pt`.
- Chọn nhạc cụ, đặt cao độ bằng dây đàn (Hò Xự Xang Xê Cống), chọn **LoRA**, **Mô hình gốc** hoặc **So sánh cả hai**.
  Mỗi bản sinh ra có phổ Mel và đường F0 đo được, đặt cạnh F0 mục tiêu.
- Biến môi trường:
  - `MUSICGEN_VN_DEVICE=cpu|cuda`: mặc định dùng CUDA fp16 khi còn từ 1,3 GB VRAM trống;
  - `MUSICGEN_VN_CKPT=<file .pt>`: chọn checkpoint khác;
  - `PORT`: đổi cổng.
- Lấy mẫu mặc định: nhiệt độ 1,0, top-k 250, không dùng top-p. Tổ hợp nhiệt độ 0,85 + top-p 0,92 (phụ lục proposal)
  đã được đo là làm âm thanh LoRA tắt dần −16 dB, nên không nên hạ hai thanh trượt này.
- Âm thanh sinh ra được lưu ở `outputs/studio/`.

## Kiểm thử

```bash
PYTHONUTF8=1 .venv/bin/python -m unittest discover -s tests -v
```

Kiểm thử chỉ dùng dữ liệu tạm và API giả lập, không tải video và không upload thật. Trên Windows cần
`PYTHONUTF8=1`. Test `test_dataset_app` cần `streamlit`. Một test về symlink cần quyền tạo symlink của Windows.

## Tài liệu liên quan

- [PROPOSAL_VS_IMPLEMENTATION.md](PROPOSAL_VS_IMPLEMENTATION.md): proposal và thực tế khác nhau ở đâu, kèm số đo.
- [CLAUDE.md](CLAUDE.md): ghi chú kỹ thuật cho người (và trợ lý AI) sửa code.
- `docs/`: tài liệu Docsify (`python3 docs/serve.py 3004`). `thesis/`: bản thảo đồ án.
