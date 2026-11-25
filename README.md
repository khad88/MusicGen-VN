# MusicGen-VN: xây dựng dataset nhạc cụ Việt Nam

Pipeline thu thập audio từ YouTube, chuẩn hóa mono 32 kHz, cắt đoạn 4 giây
gối đầu 2 giây, ước lượng cao độ pYIN và tạo caption nháp cho sáo trúc, đàn bầu,
đàn tranh. Nghe duyệt trước khi export dữ liệu cho Hugging Face.

## Chạy giao diện Streamlit

Tại thư mục dự án:

```bash
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run src/dataset_app.py
```

Mở địa chỉ hiện trong Terminal, thường là http://localhost:8501.
Tải YouTube cần Deno, Node.js hoặc Bun có sẵn trên máy; FFmpeg dùng bản đi kèm
`imageio-ffmpeg`. Bước xây dataset chạy trên CPU.

1. Dán link một video, chọn nhạc cụ rồi bấm **Xử lý video**.
2. Chọn clip để nghe, sửa caption và quyết định `pending` / `keep` / `reject` trong bảng.
   **Chọn giữ tất cả** chỉ đổi lựa chọn trong bảng; chưa ghi nhận đã duyệt.
3. Nhập tên người duyệt, xác nhận đã kiểm tra các clip giữ lại.
4. Bấm **Lưu kết quả duyệt**.
5. Ở **Chia tập theo bản thu**, chọn tỷ lệ (mặc định 80/10/10), bấm **Đề xuất chia tập**.
   Xem tỷ lệ thực tế và chỉnh tập của từng nguồn nếu cần, rồi **Xác nhận lưu phân tập**.
6. Bấm **Export các nguồn đã chọn**. Danh sách nguồn nằm ở phần 3.

Nguồn mới xử lý qua giao diện ở trạng thái `unassigned` (chưa phân tập).
Nguồn cũ giữ nguyên phân tập; CLI tải YouTube vẫn mặc định `train`.
Nếu toàn bộ nguồn cũ đang ở train, bỏ chọn **Giữ nguyên các nguồn đã phân tập**
để đề xuất chia lại lần đầu. Khi đã bắt đầu huấn luyện, giữ lựa chọn này để
các lần đề xuất sau chỉ phân bổ nguồn chưa có tập. Bạn vẫn có thể chỉnh tay trong bảng xem trước.

Đề xuất tính theo số clip `approved` + caption `reviewed` đã lưu, không theo số video.
Mọi clip của cùng `source_id` (tên file nguồn không có đuôi), kể cả pending/reject,
luôn được gán cùng tập, kể cả khi xuất hiện ở nhiều thư mục xử lý.
Thuật toán xếp nguồn lớn trước và chọn tập làm giảm sai lệch số clip; khi đủ nguồn
sẽ dành ít nhất một nguồn đã duyệt cho mỗi tập có tỷ lệ dương.
Đây là cách chia gần đúng, không bảo đảm nghiệm tối ưu hoặc tỷ lệ chính xác 80/10/10.
Giao diện báo nếu một tập yêu cầu vẫn chưa có clip. Nên xem cả số nguồn và phân bố nhạc cụ.

Video đăng lại hoặc trích từ cùng bản thu nhưng mang ID khác **chưa được tự nhận diện**;
cần tránh thu trùng hoặc gán chúng cùng tập bằng tay. Clip gối đầu không tạo thêm
thời lượng bản thu độc lập. Thêm nguồn mới không tự thay đổi phân tập đã lưu.

Chỉ khi xác nhận, metadata JSON/CSV mới cập nhật (có sao lưu trong `review_backups`);
audio và `review.csv` được giữ nguyên. Bản xem trước sẽ hết hiệu lực nếu metadata thay đổi.
Export chặn nguồn có clip được giữ nhưng chưa phân tập, và xuất các thư mục
`train`, `validation`, `test` tương ứng nếu có mẫu. Bản export cũ không tự cập nhật.
Nút **Xác nhận duyệt và export** vẫn dùng được khi các nguồn đã được phân tập.

Khi export, mặc định chọn nguồn đang mở cùng các nguồn đã duyệt trước đó.
Có thể thay đổi danh sách nguồn cần gom. Chỉ mẫu `approved` + caption `reviewed`
được xuất; các đoạn cùng nguồn phải ở cùng split. Mỗi bản export dùng thư mục mới.

Nguồn đã xử lý được mở lại từ danh sách trên giao diện, không cần tải lại.
Thay đổi trong bảng chưa lưu sẽ mất khi đổi nguồn hoặc đóng phiên trình duyệt.
Lần xử lý lỗi được giữ lại; lần thử tiếp dùng thư mục khác để tránh ghi đè.

```text
data/raw/<nhạc_cụ>/<video_id>/       # Audio nguồn, source.json, log xử lý
data/processed/<nhạc_cụ>/<video_id>/ # WAV, metadata, review.csv và bản sao lưu
data/exports/                      # AudioFolder sẵn sàng upload
```

Giao diện này xuất dữ liệu tại máy. Upload bằng script hiện có sau khi đã đăng nhập:

```bash
.venv/bin/hf auth login
.venv/bin/python src/upload_hf_dataset.py \
  --input "ĐƯỜNG_DẪN_BẢN_EXPORT" \
  --repo-id vn-traditional-instruments/vietnamese-traditional-instruments
```

## Kiểm tra

```bash
.venv/bin/python -m unittest discover -s tests -v
```

Các kiểm thử sử dụng dữ liệu tạm và API giả lập, không tải video hoặc upload thật.
