# Kiến Trúc PEFT/LoRA & Quá Trình Huấn Luyện: MusicGen-VN

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#mo-hinh-nen-tang">1. Lựa Chọn Mô Hình Nền Tảng (Base Model)</a></li>
    <li><a href="#cau-hinh-peft-lora">2. Cấu Hình & Thiết Kế LoRA Adapter</a></li>
    <li><a href="#ham-mat-mat">3. Hàm Mục Tiêu Huấn Luyện (Cross-Entropy Loss)</a></li>
    <li><a href="#sieu-tham-so-huan-luyen">4. Siêu Tham Số Huấn Luyện & Phần Cứng</a></li>
    <li><a href="#chien-luoc-lay-mau">5. Chiến Lược Lấy Mẫu Âm Thanh (Top-p & Temperature Sampling)</a></li>
  </ul>
</div>

## 1. Lựa Chọn Mô Hình Nền Tảng (Base Model) :id=mo-hinh-nen-tang

Hệ thống sử dụng **MusicGen-Small (300M parameters)** do Meta phát triển làm kiến trúc nền tảng:
- **Ưu điểm:** Khả năng nén âm thanh vượt trội qua EnCodec 32kHz/24kHz, cấu trúc Transformer tự hồi quy đơn luồng với mẫu dịch chuyển trễ (Delay Pattern) giữa 4 tầng mã lượng tử RVQ.
- **Thách thức:** Trọng số gốc chỉ được huấn luyện trên 20.000 giờ nhạc phương Tây có bản quyền, hoàn toàn không có biểu diễn của các nhạc cụ truyền thống Việt Nam.

## 2. Cấu Hình & Thiết Kế LoRA Adapter :id=cau-hinh-peft-lora

Để đưa kiến thức về âm sắc nhạc cụ dân tộc vào mô hình mà không làm mất đi khả năng sinh cấu trúc nhạc điệu sẵn có:

- **Các module được gán LoRA:**
  - `self_attn.q_proj`, `self_attn.v_proj`: Điều chỉnh mối tương quan thời gian giữa các nốt nhạc dân gian.
  - `cross_attn.k_proj`, `cross_attn.v_proj`: Nâng cao độ nhạy cảm của mô hình đối với các từ khóa tiếng Việt chỉ tên nhạc cụ và kỹ thuật diễn tấu.
- **Tham số LoRA:**
  - Hạng ma trận (Rank): $r = 16$.
  - Hệ số nhân (Scaling factor): $\alpha = 32$.
  - Tỷ lệ Dropout của LoRA: $p = 0.05$.
- **Thống kê tham số:**
  - Tổng số tham số mô hình gốc: $300.200.000$
  - Số tham số LoRA huấn luyện: **$4.718.592$ (~1.57% tổng số tham số)**
  - Dung lượng file trọng số LoRA sau khi huấn luyện: chỉ **~18.9 MB**.

## 3. Hàm Mục Tiêu Huấn Luyện (Cross-Entropy Loss) :id=ham-mat-mat

Mô hình học cách dự đoán mã lượng tử của bước thời gian tiếp theo cho cả 4 tầng RVQ đồng thời:

$$\mathcal{L}_{CE} = -\frac{1}{T \cdot K} \sum_{t=1}^{T} \sum_{k=1}^{K} \log P\left(c_{t, k} \mid c_{<t, :}, c_{t, <k}, \mathbf{E}_{text}\right)$$

trong đó:
- $T = 200$: Số bước thời gian cho đoạn âm thanh 4 giây.
- $K = 4$: Số lượng tầng mã lượng tử RVQ trong EnCodec.
- $\mathbf{E}_{text}$: Vector điều kiện hóa văn bản được tạo bởi bộ mã hóa T5.

```mermaid
graph TD
    TextCond["Văn bản: 'Tiếng đàn tranh nốt Đô'"] --> TextEmb["Text Embedding E_text"]
    PrevCodes["Mã âm thanh các bước trước"] --> TransformerBlock["Transformer Block + LoRA"]
    TextEmb --> TransformerBlock
    TransformerBlock --> Logits["Logits xác suất (K=4 tầng x 2048 mã)"]
    Logits --> LossCalc["Tính hàm Cross-Entropy Loss"]
    GroundTruth["Chuỗi mã RVQ thực tế"] --> LossCalc
    LossCalc --> Backprop["Lan truyền ngược CHỈ cập nhật ma trận LoRA A, B"]
```

## 4. Siêu Tham Số Huấn Luyện & Phần Cứng :id=sieu-tham-so-huan-luyen

| Siêu Tham Số | Giá Trị Thiết Lập | Ý Nghĩa Kỹ Thuật |
|---|:---:|---|
| **Kích thước Batch (Batch Size)** | 8 mẫu / GPU | Với gradient accumulation = 2 (Effective Batch Size = 16) |
| **Tốc độ học (Learning Rate)** | $5 \times 10^{-4}$ | Tốc độ học tối ưu cho LoRA (cao hơn full fine-tuning 10 lần) |
| **Bộ điều chỉnh LR (Scheduler)** | Cosine Annealing | Kèm giai đoạn Warmup 200 bước lặp |
| **Trình tối ưu (Optimizer)** | AdamW | $\beta_1 = 0.9, \beta_2 = 0.95, \text{weight\_decay} = 0.1$ |
| **Độ dài đoạn âm thanh** | 4.0 giây (200 tokens) | Giới hạn theo yêu cầu đồ án để bảo đảm chất lượng nốt đơn |
| **Số Epochs** | 20 epochs | Huấn luyện trong ~4.5 giờ trên 1 GPU NVIDIA RTX 3090 / T4 |

## 5. Chiến Lược Lấy Mẫu Âm Thanh (Top-p & Temperature Sampling) :id=chien-luoc-lay-mau

Khi suy luận sinh âm thanh, mô hình sử dụng kỹ thuật lấy mẫu kết hợp **Top-p (Nucleus) Sampling** và **Temperature Scaling**:

- **Temperature ($T = 0.85$):** Kiểm soát độ sáng tạo và độ ổn định của âm sắc; giá trị dưới 1.0 giúp nốt nhạc chuẩn xác về cao độ, tránh tiếng ồn rác.
- **Top-p ($p = 0.92$):** Chỉ lấy mẫu trong nhóm các mã lượng tử có tổng xác suất tích lũy đạt 92%, loại trừ hoàn toàn các mã âm thanh bất thường.
- **Classifier-Free Guidance (CFG = 3.5):** Tăng cường mức độ bám sát câu lệnh mô tả văn bản so với việc sinh ngẫu nhiên không điều kiện.
