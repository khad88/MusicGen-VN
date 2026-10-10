## Tên đề tài: Xây dựng hệ thống sinh âm thanh nhạc cụ dân tộc Việt Nam từ văn bản ứng dụng phương pháp PEFT/LoRA

**Tên đề tài đề xuất:** Nghiên cứu và xây dựng hệ thống sinh âm thanh nhạc cụ dân tộc từ văn bản.

## Nội dung chính của đồ án

- Xây dựng bài toán sinh âm thanh nốt nhạc ngắn theo mô tả họ nhạc cụ, cao độ và đặc tính âm sắc; giới hạn 3 họ nhạc cụ có đủ dữ liệu.
- Chuẩn hóa âm thanh và chuyển nhãn thuộc tính có sẵn thành mô tả văn bản theo mẫu cố định.
- Tinh chỉnh mô hình sinh âm thanh có trọng số công khai; khảo sát cách điều kiện hóa mô tả để cải thiện độ đúng họ nhạc cụ và cao độ.
- So sánh mô hình gốc và sau tinh chỉnh bằng FAD, độ chính xác họ nhạc cụ, sai số cao độ và đánh giá nghe trên một tập mẫu cố định.
- Xây dựng giao diện nhập mô tả và phát âm thanh sinh ra; phạm vi thực nghiệm là đoạn âm thanh khoảng 4 giây.

## Cơ sở dữ liệu ban đầu

Tập dữ liệu âm thanh của các loại nhạc cụ và loại hình âm nhạc truyền thống Việt Nam (ví dụ: đàn bầu, nhịp phách, chèo, ca trù) do nhóm tự thu thập hoặc tổng hợp.

https://huggingface.co/datasets/NTQAI/Vietnamese-Traditional-Music

Tập dữ liệu văn bản đi kèm: Bao gồm các chú thích, văn bản mô tả (captioning) bằng tiếng Anh tương ứng với các âm thanh dân tộc trên, được tạo ra bằng các công cụ LLM hoặc Pseudo-labeling.
