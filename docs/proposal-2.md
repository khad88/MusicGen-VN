# Đề Xuất 2: Tinh Chỉnh LoRA Thích Ứng Trên Khối Attention

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#dat-van-de">1. Thách Thức Về Tài Nguyên & Quên Tri Thức</a></li>
    <li><a href="#co-che-lora-attention">2. Cơ Chế Tích Hợp LoRA Vào Khối Attention</a></li>
    <li><a href="#vi-tri-can-thiep">3. Phân Tích Vị Trí Can Thiệp: Self vs. Cross Attention</a></li>
    <li><a href="#thuc-nghiem-chon-rank">4. Thực Nghiệm Lựa Chọn Hạng Ma Trận (Rank Search)</a></li>
    <li><a href="#danh-gia-hieu-qua">5. Đánh Giá Độ Ổn Định & Khả Năng Hội Tụ</a></li>
  </ul>
</div>

## 1. Thách Thức Về Tài Nguyên & Quên Tri Thức :id=dat-van-de

Mô hình MusicGen-Small bao gồm 24 tầng Transformer với hơn 300 triệu tham số. Khi thực hiện Full Fine-tuning trên tập dữ liệu nhỏ (~4.500 mẫu nhạc cụ dân tộc):

1. **Quá khớp nghiêm trọng (Overfitting):** Mô hình nhanh chóng học thuộc các mẫu huấn luyện, mất khả năng tạo ra giai điệu tự nhiên.
2. **Thảm họa quên tri thức (Catastrophic Forgetting):** Mô hình mất đi khả năng sinh hòa âm phong phú và nhịp điệu ổn định được học từ 20.000 giờ âm nhạc trước đó.
3. **Yêu cầu GPU đắt đỏ:** Cần tối thiểu 24 GB VRAM để chứa gradient và trạng thái optimizer của toàn bộ 300 triệu tham số.

## 2. Cơ Chế Tích Hợp LoRA Vào Khối Attention :id=co-che-lora-attention

Kỹ thuật **Low-Rank Adaptation (LoRA)** giả định rằng sự thay đổi trọng số trong quá trình thích ứng miền chuyên biệt có "hạng nội tại" (intrinsic rank) rất thấp:

$$\mathbf{h} = \mathbf{W}_0 \mathbf{x} + \Delta \mathbf{W} \mathbf{x} = \mathbf{W}_0 \mathbf{x} + \frac{\alpha}{r} \mathbf{B} \mathbf{A} \mathbf{x}$$

```mermaid
graph LR
    Input["Vector ẩn x (Kích thước 1024)"] --> Frozen["Trọng số gốc đóng băng W_0 (1024 x 1024)"]
    Input --> LoRA_A["Ma trận A (16 x 1024)"]
    LoRA_A --> LoRA_B["Ma trận B (1024 x 16)"]
    LoRA_B --> Scaling["Nhân hệ số alpha/r = 32/16 = 2.0"]
    Frozen --> Add["Cộng vector đầu ra (+)"]
    Scaling --> Add
    Add --> Output["Vector đầu ra h (Kích thước 1024)"]
```

## 3. Phân Tích Vị Trí Can Thiệp: Self vs. Cross Attention :id=vi-tri-can-thiep

Đề tài tiến hành thực nghiệm loại trừ vị trí gắn ma trận LoRA:

- **Chỉ gắn vào Self-Attention ($\mathbf{W}_q, \mathbf{W}_v$):** Mô hình học được cấu trúc rung luyến của Đàn Bầu tốt, nhưng khả năng bám sát câu lệnh mô tả văn bản còn yếu (CLAP score thấp).
- **Chỉ gắn vào Cross-Attention ($\mathbf{W}_k, \mathbf{W}_v$):** Mô hình bám sát văn bản tốt nhưng âm thanh sinh ra đôi khi bị vấp hoặc đứt quãng.
- **Gắn đồng thời cả Self và Cross Attention (Đề xuất tối ưu):** Đạt sự cân bằng hoàn hảo giữa khả năng diễn tấu nhạc cụ mượt mà và độ chính xác phân loại nhạc cụ theo mô tả văn bản.

## 4. Thực Nghiệm Lựa Chọn Hạng Ma Trận (Rank Search) :id=thuc-nghiem-chon-rank

Khảo sát các giá trị hạng ma trận $r \in \{4, 8, 16, 32, 64\}$ trên tập Validation:

| Hạng Ma Trận $r$ | Số Tham Số Huấn Luyện | Dung Lượng Trọng Số | FAD $\downarrow$ | Top-1 Acc Nhạc Cụ (%) | Thời Gian Train / Epoch |
|:---:|:---:|:---:|:---:|:---:|:---:|
| $r = 4$ | 1.18 M | 4.8 MB | 6.12 | 76.5% | 11 phút |
| $r = 8$ | 2.36 M | 9.5 MB | 5.34 | 82.1% | 12 phút |
| **$r = 16$ [Tối Ưu]** | **4.72 M** | **18.9 MB** | **4.65** | **88.4%** | **13.5 phút** |
| $r = 32$ | 9.44 M | 37.8 MB | 4.68 | 88.0% | 16 phút |
| $r = 64$ | 18.88 M | 75.6 MB | 4.95 | 86.8% | 21 phút |

Thiết lập **$r = 16$** mang lại điểm FAD tối ưu nhất (4.65) và độ chính xác phân loại nhạc cụ cao nhất (88.4%). Khi tăng $r \ge 32$, mô hình có xu hướng bắt đầu quá khớp nhẹ với tập huấn luyện.

## 5. Đánh Giá Độ Ổn Định & Khả Năng Hội Tụ :id=danh-gia-hieu-qua

```mermaid
graph LR
    Epoch0["Epoch 1: Loss 4.12, FAD 11.2"] --> Epoch5["Epoch 5: Loss 2.85, FAD 7.4"]
    Epoch5 --> Epoch10["Epoch 10: Loss 2.10, FAD 5.1"]
    Epoch10 --> Epoch20["Epoch 20: Loss 1.78, FAD 4.65 (Hội tụ mượt mà)"]
```

Quá trình huấn luyện với LoRA diễn ra cực kỳ ổn định, không gặp hiện tượng bùng nổ gradient (gradient explosion) và hội tụ hoàn toàn chỉ sau 20 epochs trên một GPU phân khúc phổ thông.
