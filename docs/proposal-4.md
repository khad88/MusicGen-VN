# Đề Xuất 4: Điều Khiển Quỹ Đạo Cao Độ Động & Kỹ Thuật Diễn Tấu Liên Tục

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#dat-van-de-microtonal">1. Thách Thức Về Cao Độ Vi Mô & Kỹ Thuật Diễn Tấu Liên Tục</a></li>
    <li><a href="#bieu-dien-pitch-contour">2. Biểu Diễn Quỹ Đạo Cao Độ Động (Continuous Pitch Contour)</a></li>
    <li><a href="#bo-ma-hoa-quy-dao">3. Bộ Mã Hóa Quỹ Đạo F0 & Token Kỹ Thuật Diễn Tấu</a></li>
    <li><a href="#co-che-dung-hop-film">4. Cơ Chế Dung Hợp Điều Biến Tuyến Tính (FiLM & Cross-Attention)</a></li>
    <li><a href="#danh-gia-thuc-nghiem">5. Kết Quả Định Lượng Đường Cong Cao Độ & Độ Rung Vibrato</a></li>
  </ul>
</div>

## 1. Thách Thức Về Cao Độ Vi Mô & Kỹ Thuật Diễn Tấu Liên Tục :id=dat-van-de-microtonal

Trong âm nhạc truyền thống Việt Nam, giá trị nghệ thuật cốt lõi không nằm ở các nốt nhạc tĩnh đơn lẻ (Discrete Static Notes), mà thăng hoa ở **các biến thiên cao độ vi mô liên tục (Microtonal Variations)** và **kỹ thuật diễn tấu đặc thù**:
- **Đàn Bầu:** Người nghệ nhân dùng tay trái uốn cần đàn biến thiên độ căng của dây, tạo ra đường cong cao độ lướt từ nốt này sang nốt khác (Pitch Glide / Portamento) và dao động rung luyến (Vibrato) với tần số và biên độ thay đổi liên tục theo cảm xúc.
- **Đàn Tranh:** Kỹ thuật vuốt dây (Glissando) lướt qua hàng loạt dây đàn liên tiếp, hoặc kỹ thuật nhấn dây (Pitch Bending) làm biến đổi cao độ tức thời của dây đang rung.
- **Sáo Trúc:** Kỹ thuật luyến hơi, rung vòm họng và phi ngón tạo ra các nốt hoa mỹ vi mô (Grace Notes) dao động quanh tần số cơ bản.

Ở Đề xuất 3, việc chỉ gán một giá trị $F_0$ tĩnh cố định (ví dụ $F_0 = 261.6\text{ Hz}$) cho toàn bộ 4 giây chỉ giải quyết được các nốt đơn cô lập. Khi người dùng muốn sinh một câu luyến Đàn Bầu uốn từ nốt Đô lên nốt Rê rồi rung nhẹ, mô hình tĩnh hoàn toàn bất lực và chỉ tạo ra âm thanh thẳng đứng, cứng nhắc như đàn phím phương Tây.

## 2. Biểu Diễn Quỹ Đạo Cao Độ Động (Continuous Pitch Contour) :id=bieu-dien-pitch-contour

Để giải quyết bài toán trên, Đề xuất 4 xây dựng mô hình điều khiển dựa trên **Quỹ Đạo Cao Độ Động Liên Tục (Continuous Pitch Contour)**:

Thay vì một số vô hướng $F_0$, cao độ được biểu diễn dưới dạng chuỗi thời gian liên tục:
$$\mathbf{p} = [F_0(1), F_0(2), \dots, F_0(T)]^\top \in \mathbb{R}^T$$
trong đó:
- $T = 200$ bước khung (tương ứng với 4.0 giây ở tốc độ khung EnCodec $50\text{ Hz}$).
- Với các đoạn nghỉ / vô thanh (Unvoiced frames), $F_0(t) = 0$.
- Với các đoạn có thanh (Voiced frames), $F_0(t)$ ghi nhận giá trị tần số vật lý tức thời (Hz) hoặc giá trị chuẩn hóa theo thang bán âm liên tục (Continuous Semitones):
  $$s(t) = 69 + 12 \log_2\left(\frac{F_0(t)}{440}\right)$$

```mermaid
graph LR
    Audio["Đoạn âm thanh 4s"] --> PYIN["Thuật toán pYIN trích xuất F0 tức thời"]
    PYIN --> Spline["Nội suy Cubic Spline làm mượt đường cong"]
    Spline --> PitchContour["Chuỗi Quỹ Đạo Cao Độ F0(t) (T=200 bước, 50Hz)"]
    PitchContour --> Trajectory["Đường cong uốn cần Đàn Bầu: C4 -> D4 -> Vibrato 5Hz"]
```

## 3. Bộ Mã Hóa Quỹ Đạo F0 & Token Kỹ Thuật Diễn Tấu :id=bo-ma-hoa-quy-dao

Chuỗi quỹ đạo cao độ $\mathbf{p}$ và các kỹ thuật diễn tấu được mã hóa thông qua hai nhánh xử lý song song:

1. **Bộ mã hóa quỹ đạo 1D (1D Pitch Convolutional Encoder):**
   - Chuỗi $s(t) \in \mathbb{R}^{T \times 1}$ được đưa qua 3 tầng tích chập 1D (Kernel size 5, stride 1, padding 2) kết hợp kích hoạt GELU và chuẩn hóa LayerNorm để trích xuất biểu diễn biến thiên cục bộ:
     $$\mathbf{E}_{\text{pitch}} = \text{Conv1D}_{\text{stack}}(s) \in \mathbb{R}^{T \times d} \quad (d = 1024)$$
2. **Từ điển Token Kỹ thuật Diễn tấu (Ornamentation Special Tokens):**
   - Bổ sung vào từ vựng của bộ mã hóa T5 các token kỹ thuật chuyên biệt:
     - `[uon_can]`: Uốn cần biến thiên cao độ liên tục.
     - `[rung_can]`: Rung cần đàn dao động quanh cao độ trung tâm ($4 - 6\text{ Hz}$).
     - `[vuot_day]`: Vuốt dây glissando nhanh qua nhiều cao độ.
     - `[luyen_hoi]`: Luyến hơi sáo trúc mềm mại.
     - `[phi_ngon]`: Phi ngón tạo nốt lặp nhanh.

```mermaid
graph TD
    UserPrompt["Prompt: 'Đàn Bầu [uon_can] từ Đô lên Rê [rung_can]'"] --> T5Enc["Bộ mã hóa T5 mở rộng từ vựng"]
    T5Enc --> TextVecs["Text Embeddings E_text"]
    F0_Curve["Đường cong F0(t) uốn lượn (T=200)"] --> PitchConv["1D Conv Pitch Encoder"]
    PitchConv --> PitchVecs["Pitch Contour Embeddings E_pitch"]
    TextVecs & PitchVecs --> FiLM_Fusion["Khối Dung Hợp FiLM & Cross-Attention"]
    FiLM_Fusion --> Transformer["MusicGen LoRA Transformer Core"]
```

## 4. Cơ Chế Dung Hợp Điều Biến Tuyến Tính (FiLM & Cross-Attention) :id=co-che-dung-hop-film

Để kết hợp vector ngữ nghĩa văn bản $\mathbf{E}_{\text{text}}$ với vector quỹ đạo cao độ động $\mathbf{E}_{\text{pitch}}$, đề tài áp dụng cơ chế **Điều Biến Tuyến Tính Theo Đặc Trưng (Feature-wise Linear Modulation - FiLM)**:

Tại mỗi bước thời gian $t$, đặc trưng cao độ $\mathbf{E}_{\text{pitch}}(t)$ điều biến trạng thái ẩn của mô hình thông qua cặp hệ số co giãn $\gamma_t$ và dịch chuyển $\beta_t$:
$$\gamma_t = \mathbf{W}_\gamma \mathbf{E}_{\text{pitch}}(t), \quad \beta_t = \mathbf{W}_\beta \mathbf{E}_{\text{pitch}}(t)$$
$$\tilde{\mathbf{h}}_t = \gamma_t \odot \mathbf{h}_t + \beta_t$$

Đồng thời, $\mathbf{E}_{\text{pitch}}$ được đưa vào như một luồng khóa (Key) và trị (Value) thứ hai trong cơ chế Cross-Attention đa thể thức:
$$\text{Attention}(\mathbf{Q}, \mathbf{K}, \mathbf{V}) = \text{Softmax}\left(\frac{\mathbf{Q} [\mathbf{K}_{\text{text}}; \mathbf{K}_{\text{pitch}}]^\top}{\sqrt{d}}\right) [\mathbf{V}_{\text{text}}; \mathbf{V}_{\text{pitch}}]$$

Cơ chế này đảm bảo tại mỗi bước thời gian thứ $t$, mô hình tự hồi quy vừa hiểu ngữ cảnh phong cách của câu lệnh vừa bị ràng buộc chặt chẽ bởi cao độ tức thời $F_0(t)$ phải sinh ra.

## 5. Kết Quả Định Lượng Đường Cong Cao Độ & Độ Rung Vibrato :id=danh-gia-thuc-nghiem

Hiệu quả của Đề xuất 4 được kiểm chứng trên tập 150 đoạn âm thanh chứa kỹ thuật uốn lượn phức tạp của Đàn Bầu, Đàn Tranh và Sáo Trúc:

| Cấu Hình Thử Nghiệm | Hệ Số Tương Quan Quỹ Đạo ($r$) $\uparrow$ | Sai Số Tần Số Rung Vibrato (Hz) $\downarrow$ | Sai Số Biên Độ Uốn Nốt (Cent) $\downarrow$ | MOS Kỹ Thuật Diễn Tấu (1–5) $\uparrow$ |
|---|:---:|:---:|:---:|:---:|
| **MusicGen Gốc (Zero-Shot)** | 0.28 | 1.84 Hz | 142.5 Cent | 1.95 ± 0.38 |
| **LoRA Cơ Bản (Chỉ F0 tĩnh - Đề Xuất 3)** | 0.62 | 0.86 Hz | 64.2 Cent | 3.68 ± 0.32 |
| **MusicGen-VN + Đề Xuất 4 [Toàn Diện]** | **0.91** | **0.24 Hz** | **18.2 Cent** | **4.42 ± 0.24** |

```mermaid
graph LR
    Base["Chỉ dùng nốt F0 tĩnh: r = 0.62, MOS = 3.68"] --> Proposed["Đề Xuất 4 (Quỹ đạo động): r = 0.91, MOS = 4.42"]
    Proposed --> Gain["Tái hiện 91% độ tương đồng đường cong uốn cần Đàn Bầu!"]
```

> [!TIP]
> **Đóng góp khoa học then chốt:** Nhờ bổ sung cơ chế điều khiển quỹ đạo cao độ liên tục và token kỹ thuật diễn tấu, hệ thống nâng hệ số tương quan đường cong cao độ $r$ từ $0.62$ lên **$0.91$** và hạ sai số uốn nốt xuống chỉ **$18.2\text{ Cent}$**. Các nghệ nhân âm nhạc đánh giá âm thanh sinh ra đã thể hiện trọn vẹn "hồn cốt" của tiếng Đàn Bầu uốn lượn và tiếng Sáo Trúc luyến láy tự nhiên.
