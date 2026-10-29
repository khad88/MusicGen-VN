# Đề Xuất 1: Gán Nhãn Âm Sắc & Phân Đoạn 4 Giây Chuẩn Hóa :id=proposal-1

**Triển khai hiện tại:** chạy `src/preprocess_proposal_1.py` để chuẩn hóa, cắt đoạn, đo đặc trưng và tạo caption nháp. Nhãn âm sắc/kỹ thuật diễn tấu cần nghe xác nhận; các bảng số liệu trong khung cũ chưa phải thống kê thực nghiệm của pipeline đang chạy.

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#dat-van-de">1. Thách Thức Trong Dữ Liệu Âm Nhạc Dân Tộc</a></li>
    <li><a href="#quy-trinh-phan-doan">2. Quy Trình Cắt Lọc Đoạn 4 Giây & Khử Nhiễu</a></li>
    <li><a href="#uoc-luong-cao-do">3. Trích Xuất Thuộc Tính Tự Động: Cao Độ F0 & Âm Sắc</a></li>
    <li><a href="#khung-mau-caption">4. Khung Mẫu Mô Tả Văn Bản Phân Cấp (Structured Prompt)</a></li>
    <li><a href="#thong-ke-corpus">5. Thống Kê Bộ Ngữ Liệu Cặp Đôi Sau Tiền Xử Lý</a></li>
  </ul>
</div>

## 1. Thách Thức Trong Dữ Liệu Âm Nhạc Dân Tộc :id=dat-van-de

Tập dữ liệu `NTQAI/Vietnamese-Traditional-Music` là một kho tư liệu quý giá, nhưng khi áp dụng vào bài toán sinh âm thanh có điều kiện (Conditional Text-to-Audio), phát sinh 3 rào cản kỹ thuật:

1. **Độ dài không đồng đều:** Các bản ghi kéo dài từ vài chục giây đến hàng chục phút, chứa cả đoạn hòa tấu nhiều nhạc cụ và lời ca trù/chèo lẫn lộn.
2. **Thiếu vắng chú thích kỹ thuật:** Không có nhãn cho biết chính xác tại giây thứ mấy là nốt nhạc nào, nhạc cụ gì đang độc tấu hay kỹ thuật gảy là gì.
3. **Mức âm lượng không đồng nhất:** Gây ra hiện tượng méo tiếng hoặc mô hình học cách sinh âm thanh bị rè.

## 2. Quy Trình Cắt Lọc Đoạn 4 Giây & Khử Nhiễu :id=quy-trinh-phan-doan

Pipeline xử lý và nghe duyệt được thực hiện theo các bước:

```mermaid
graph TD
    RawAudio["Nguồn do người chạy chọn nhạc cụ"] --> Resample["WAV mono theo sample rate cấu hình"]
    Resample --> Norm["Chuẩn hóa loudness mục tiêu -16 LUFS"]
    Norm --> Segment["Cắt 4 giây, bước dịch 2 giây; lọc RMS"]
    Segment --> Features["Ước lượng F0 và đo centroid"]
    Features --> Draft["Caption nháp và review.csv"]
    Draft --> Listen["Người nghe duyệt và sửa caption"]
    Listen --> Keep["keep: xác nhận clip và caption"]
    Listen --> Reject["reject: loại clip, giữ bản ghi để truy vết"]
```

Code chưa tự xác minh nguồn độc tấu hoặc ước lượng SNR. Để xử lý cho checkpoint MusicGen-Small 32 kHz, truyền `--target-sr 32000`; mặc định CLI hiện vẫn là 24 kHz.

## 3. Trích Xuất Thuộc Tính Tự Động: Cao Độ F0 & Âm Sắc :id=uoc-luong-cao-do

Mỗi phân đoạn 4 giây được đưa qua bộ trích xuất đặc trưng âm học:

1. **Ước lượng $F_0$ bằng pYIN:** lưu trung vị, độ lệch chuẩn, phân vị 10–90, tỷ lệ khung có cao độ và xác suất voiced trung bình. Tên nốt là nốt gần trung vị nhất, không khẳng định cả câu nhạc chỉ chứa một nốt. Khi cập nhật metadata cũ, chỉ giữ số đo đã có, không tạo thêm thống kê chưa được tính.
2. **Trọng tâm phổ (Spectral Centroid):** Đo độ sáng của âm sắc:
   $$\text{Centroid} = \frac{\sum_{k=1}^N f_k \cdot |X[k]|}{\sum_{k=1}^N |X[k]|}$$
   - Lưu centroid dạng số đo; không tự chuyển thành nhãn “ngân vang mượt mà”, “trầm ấm” hoặc kỹ thuật diễn tấu.
   - Cao độ giữ `pitch_status=estimated`; `timbre_status` và `technique_status` là `not_inferred` khi chưa xác minh.

## 4. Khung Mẫu Mô Tả Văn Bản Phân Cấp (Structured Prompt) :id=khung-mau-caption

Caption nháp mô tả số đo và ghi rõ trạng thái ước lượng. Ví dụ minh họa:

```text
Âm thanh Sáo trúc. Cao độ trung vị ước lượng: 1022.6 Hz (nốt gần nhất: Đô 6).
A recording of Vietnamese bamboo flute. Estimated median pitch: 1022.6 Hz (nearest note: C6).
```

Với kết quả đã có, viết lại caption nháp và tạo file nghe duyệt bằng lệnh sau. WAV không được đọc lại hoặc cắt lại:

```bash
.venv/bin/python src/preprocess_proposal_1.py --refresh-captions data/processed/sao_truc_test_v2
```

Mở `review.csv` trong thư mục kết quả. Giữ nguyên ID, đường dẫn và các cột số đo. Nghe clip rồi sửa cột `decision`: `pending` là chưa quyết định, `keep` là đã xác nhận clip cùng caption, `reject` là loại. Có thể sửa `prompt_en`, `prompt_vi` và ghi `review_note`. Không xóa hàng để loại đoạn.

```bash
.venv/bin/python src/preprocess_proposal_1.py \
  --apply-review data/processed/sao_truc_test_v2/review.csv --reviewer leenguyen
```

Lệnh đồng bộ metadata.json, metadata.csv và review.csv, ghi người duyệt/thời điểm, sao lưu metadata vào review_backups. Không xóa WAV bị loại; các bản ghi approved + caption reviewed được đếm trong training_ready_segments. Số đo pYIN vẫn là ước lượng dù caption đã được duyệt. Còn pending thì chưa được coi là tập đã duyệt hoàn chỉnh.

Caption đã được duyệt sẽ không bị làm mới. Nếu review.csv có sửa đổi chưa áp dụng, refresh dừng để tránh ghi đè. Các lần build mới cũng tạo review.csv và dừng nếu thư mục đầu ra đã có dữ liệu; dùng output mới cho lần build khác.

## 5. Thống Kê Bộ Ngữ Liệu Cặp Đôi Sau Tiền Xử Lý :id=thong-ke-corpus

Lấy thống kê từ metadata.json của lần chạy: total_valid_segments, split_counts, review_counts, caption_status_counts và training_ready_segments. Không mặc định đã có 4.500 cặp dữ liệu như khung ban đầu. Khi chỉ có một nguồn, các cửa sổ gối đầu ở cùng một tập; mặc định train. Chỉ xây bộ đánh giá độc lập sau khi có các bản thu nguồn phù hợp.
