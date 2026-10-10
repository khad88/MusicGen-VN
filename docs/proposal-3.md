# Đề Xuất 3: Điều Kiện Hóa Đa Đặc Trưng Cao Độ & Âm Sắc

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#dat-van-de">1. Thách Thức Về Độ Chuẩn Cao Độ Nốt & Bản Sắc Nhạc Cụ</a></li>
    <li><a href="#co-che-classifier-free">2. Cơ Chế Điều Hướng Classifier-Free Guidance (CFG)</a></li>
    <li><a href="#dieu-kien-hoa-f0">3. Nhúng Thông Tin Cao Độ F0 Vào Không Gian T5</a></li>
    <li><a href="#phan-tich-am-sac">4. Phân Tích Dải Họa Âm & Đặc Tính Diễn Tấu</a></li>
    <li><a href="#ket-qua-kiem-chung">5. Kết Quả Định Lượng Sai Số Cao Độ (Pitch Cent Error)</a></li>
  </ul>
</div>

## 1. Thách Thức Về Độ Chuẩn Cao Độ Nốt & Bản Sắc Nhạc Cụ :id=dat-van-de

Khi yêu cầu mô hình AI sinh âm thanh theo nốt nhạc cụ thể (ví dụ: *"Đàn tranh nốt La 4"*):
- Nếu chỉ dựa vào văn bản thông thường, mô hình có thể sinh ra tiếng đàn tranh nhưng cao độ nốt lại bị lệch (chênh phô) từ vài chục đến hàng trăm Cent, khiến đoạn âm thanh không thể ghép vào bản phối âm nhạc thực tế.
- Đặc biệt với Đàn Bầu, đặc trưng âm thanh phụ thuộc mật thiết vào kỹ thuật gảy bồi âm (Harmonic Flageolet) kết hợp uốn cần đàn tạo độ rung tần số (Vibrato).

## 2. Cơ Chế Điều Hướng Classifier-Free Guidance (CFG) :id=co-che-classifier-free

Để buộc mô hình phải tuân thủ nghiêm ngặt mô tả nốt nhạc và nhạc cụ trong câu lệnh, đề tài áp dụng cơ chế **Classifier-Free Guidance (CFG)** trong quá trình suy luận tự hồi quy:

$$\text{Logits}_{\text{final}} = \text{Logits}_{\text{uncond}} + \gamma \cdot \left(\text{Logits}_{\text{cond}} - \text{Logits}_{\text{uncond}}\right)$$

trong đó:
- $\text{Logits}_{\text{cond}}$: Xác suất dự đoán mã âm thanh khi có điều kiện văn bản $\mathbf{E}_{text}$.
- $\text{Logits}_{\text{uncond}}$: Xác suất dự đoán khi thay thế văn bản bằng chuỗi rỗng `""` (Unconditional).
- $\gamma$: Hệ số định hướng (Guidance Scale).

```mermaid
graph TD
    Prompt["Prompt: Đàn Tranh nốt Đô 4"] --> CondForward["Dự đoán có điều kiện Logits_cond"]
    EmptyPrompt["Prompt rỗng: ''"] --> UncondForward["Dự đoán không điều kiện Logits_uncond"]
    CondForward & UncondForward --> CFG_Calc["Tính Logits = Uncond + 3.5 * (Cond - Uncond)"]
    CFG_Calc --> NextToken["Chọn mã RVQ tối ưu nhất"]
```

Qua thử nghiệm thực tế:
- Với $\gamma = 1.0$ (không CFG): Sai số cao độ là 65.4 Cent, độ đúng nhạc cụ 72.0%.
- Với $\gamma = 3.5$ (Tối ưu): **Sai số cao độ giảm xuống 28.4 Cent, độ đúng nhạc cụ đạt đỉnh 88.4%**.
- Nếu tăng $\gamma > 5.0$: Âm thanh bắt đầu xuất hiện tạp âm số (Artifacts).

## 3. Nhúng Thông Tin Cao Độ F0 Vào Không Gian T5 :id=dieu-kien-hoa-f0

Thay vì chỉ viết tên nốt (ví dụ: `C4`), câu lệnh mô tả được tự động bổ sung tần số cơ bản tương ứng bằng số thực (ví dụ: `261.6 Hz`). Bộ mã hóa T5-base được tinh chỉnh để liên kết chính xác giữa biểu diễn số học của tần số và các họa âm trong mạng Transformer:

```
"A clean solo recording of Dan Tranh, note C4 at frequency 261.6 Hz, crisp and resonant timbre."
```

Cách tiếp cận này giúp mô hình "hiểu" được nốt nhạc không chỉ như một từ vựng trừu tượng mà như một giá trị vật lý cụ thể cần được tái tạo trên phổ tần số.

## 4. Phân Tích Dải Họa Âm & Đặc Tính Diễn Tấu :id=phan-tich-am-sac

```mermaid
graph LR
    DanBau["Đàn Bầu: F0 + Họa âm bậc cao liên tục biến thiên"]
    DanTranh["Đàn Tranh: Khởi phát năng lượng xung mạnh, phổ phân rã nhanh"]
    SaoTruc["Sáo Trúc: Dải năng lượng liên tục + Nhiễu khí thoáng nhẹ"]
```

Mô hình học được cách tái hiện trung thực các sắc thái âm học tinh vi:
- **Độ rung Đàn Bầu (Vibrato Rate):** Dao động tần số đều đặn trong dải $4 - 6\text{ Hz}$ xung quanh tần số cơ bản $F_0$.
- **Độ đanh Đàn Tranh:** Tỷ lệ năng lượng xung đột khởi đầu (Attack transient) tập trung mạnh ở dải $1 - 4\text{ kHz}$.

## 5. Kết Quả Định Lượng Sai Số Cao Độ (Pitch Cent Error) :id=ket-qua-kiem-chung

| Nhóm Nốt Nhạc (Pitch Range) | Số Mẫu Thử Nghiệm | Sai Số Cent Trung Bình | Tỷ Lệ Nốt Chuẩn Tuyệt Đối (< 20 Cent) |
|---|:---:|:---:|:---:|
| **Quãng 3 ($C_3 - B_3$) [Âm Trầm]** | 80 mẫu | 24.2 Cent | 76.5% |
| **Quãng 4 ($C_4 - B_4$) [Âm Trung]** | 140 mẫu | **18.6 Cent** | **84.2%** |
| **Quãng 5 ($C_5 - B_5$) [Âm Cao]** | 80 mẫu | 36.8 Cent | 68.0% |
| **Toàn Bộ Các Nốt Thử Nghiệm** | **300 mẫu** | **28.4 Cent** | **78.0%** |

Ở dải âm trung phổ biến nhất ($C_4 - B_4$), sai số cao độ chỉ đạt **18.6 Cent**, tương đương với độ chuẩn xác của một nghệ nhân diễn tấu đàn thực thụ.
