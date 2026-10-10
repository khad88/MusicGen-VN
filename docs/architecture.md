# Kiến Trúc Hệ Thống: MusicGen-VN

<div class="toc-card">
  <div class="toc-title">📑 Mục Lục Nội Dung</div>
  <ul>
    <li><a href="#tong-quan-kien-truc">1. Tổng Quan Kiến Trúc Nền Tảng</a></li>
    <li><a href="#co-che-encodec">2. Tầng Lượng Tử Hóa Mã Âm Thanh (EnCodec & RVQ)</a></li>
    <li><a href="#kien-truc-lora">3. Kiến Trúc Tinh Chỉnh LoRA Trên Transformer</a></li>
    <li><a href="#so-do-luong-du-lieu">4. Sơ Đồ Luồng Dữ Liệu Chi Tiết (DFD)</a></li>
    <li><a href="#giao-thuc-dieu-khien">5. Giao Thức Điều Khiển Đa Điều Kiện (Multi-Conditioning)</a></li>
  </ul>
</div>

## 1. Tổng Quan Kiến Trúc Nền Tảng :id=tong-quan-kien-truc

Hệ thống **MusicGen-VN** hoạt động theo kiến trúc mô hình ngôn ngữ cho âm thanh (Audio Language Modeling) kết hợp bộ thích ứng tham số hạng thấp:

```mermaid
graph TB
    subgraph Input_Stage ["Giai Đoạn Đầu Vào"]
        Prompt["Mô tả văn bản tự nhiên"] --> TextEncoder["Bộ mã hóa T5 / CLAP Text"]
        TextEncoder --> TextEmbed["Text Conditioning Vectors E_text"]
    end

    subgraph Transformer_Backbone ["Khối Transformer Tự Hồi Quy (Frozen MusicGen + LoRA)"]
        PrevTokens["Mã âm thanh bước trước (t-1)"] --> CodecEmbed["Bảng tra mã Codebook Embeddings"]
        CodecEmbed --> SelfAttn["Tầng Self-Attention + LoRA (W_q, W_v)"]
        TextEmbed --> CrossAttn["Tầng Cross-Attention + LoRA (W_k, W_v)"]
        SelfAttn --> FFN["Feed-Forward Network (FFN)"]
        CrossAttn --> FFN
        FFN --> NextTokenPred["Dự đoán xác suất mã âm thanh bước t"]
    end

    subgraph Decoding_Stage ["Giai Đoạn Tái Tạo Sóng Âm (Neural Audio Decoder)"]
        NextTokenPred --> RVQ_Codes["Chuỗi mã lượng tử hóa đa tầng (4 codebooks)"]
        RVQ_Codes --> EnCodecDec["Bộ giải mã mạng nơ-ron tích chập EnCodec Decoder"]
        EnCodecDec --> AudioOutput["Tín hiệu âm thanh 4s (24kHz Waveform)"]
    end
```

## 2. Tầng Lượng Tử Hóa Mã Âm Thanh (EnCodec & RVQ) :id=co-che-encodec

Thay vì dự đoán trực tiếp dạng sóng thô (Raw Waveform - 24.000 điểm mẫu/giây) hay biểu đồ phổ Mel, hệ thống nén âm thanh thông qua bộ mã hóa EnCodec sử dụng **Lượng Tử Hóa Vector Phần Dư (Residual Vector Quantization - RVQ)**:

- Một đoạn âm thanh 4 giây ở tần số 24 kHz gồm $96.000$ mẫu số thực được nén xuống chỉ còn $T = 200$ bước thời gian rời rạc (tương đương 50Hz).
- Mỗi bước thời gian được biểu diễn bằng $K = 4$ tầng mã rời rạc:
  $$\mathbf{z}_t = [c_{t, 1}, c_{t, 2}, c_{t, 3}, c_{t, 4}]^\top, \quad c_{t, k} \in \{0, 1, \dots, 2047\}$$
- Tầng đầu tiên ($k=1$) chứa thông tin cấu trúc cơ bản và âm vực thô; các tầng tiếp theo ($k \in \{2, 3, 4\}$) bù đắp các chi tiết họa âm và âm sắc vi mô của nhạc cụ dân tộc.

## 3. Kiến Trúc Tinh Chỉnh LoRA Trên Transformer :id=kien-truc-lora

Thay vì huấn luyện lại toàn bộ mô hình MusicGen (khoảng 300 triệu đến 1.5 tỷ tham số), hệ thống đóng băng hoàn toàn ma trận trọng số gốc $\mathbf{W}_0 \in \mathbb{R}^{d \times k}$ và thêm vào nhánh song song gồm hai ma trận hạng thấp:

$$\mathbf{W} = \mathbf{W}_0 + \Delta \mathbf{W} = \mathbf{W}_0 + \frac{\alpha}{r} \mathbf{B} \mathbf{A}$$

trong đó:
- $\mathbf{A} \in \mathbb{R}^{r \times k}$ được khởi tạo ngẫu nhiên theo phân phối Gaussian $\mathcal{N}(0, \sigma^2)$.
- $\mathbf{B} \in \mathbb{R}^{d \times r}$ được khởi tạo bằng 0 để bảo đảm khi bắt đầu huấn luyện, $\Delta \mathbf{W} = 0$.
- Hạng ma trận (Rank) $r = 16$, hệ số co giãn $\alpha = 32$.
- LoRA được tích hợp vào các ma trận chiếu $\mathbf{W}_q, \mathbf{W}_v$ trong khối Self-Attention và $\mathbf{W}_k, \mathbf{W}_v$ trong khối Cross-Attention.

```mermaid
graph LR
    Input["Đầu vào ẩn x (Chiều d)"] --> Frozen["Trọng số gốc đóng băng W_0 (d x k)"]
    Input --> LoRA_A["Ma trận A (Hạng r x k)"]
    LoRA_A --> LoRA_B["Ma trận B (Hạng d x r)"]
    LoRA_B --> Scale["Nhân tỷ lệ alpha / r"]
    Frozen --> Sum["Phép cộng vector (+)"]
    Scale --> Sum
    Sum --> Output["Đầu ra h (Chiều k)"]
```

## 4. Sơ Đồ Luồng Dữ Liệu Chi Tiết (DFD) :id=so-do-luong-du-lieu

```mermaid
sequenceDiagram
    autonumber
    actor Musician as Người Dùng / Nhạc Sĩ
    participant UI as Web Studio
    participant TextCore as T5 Text Encoder
    participant GenCore as MusicGen + LoRA Engine
    participant Codec as EnCodec Neural Decoder

    Musician->>UI: Nhập mô tả: "Tiếng sáo trúc nốt La, thổi nhẹ, ngân vang"
    UI->>TextCore: Trích xuất embedding văn bản
    TextCore-->>GenCore: Vector điều kiện hóa E_text
    GenCore->>GenCore: Sinh chuỗi mã RVQ tự hồi quy (Delay Pattern, 200 bước)
    GenCore-->>Codec: Chuỗi mã lượng tử z_{1:200}
    Codec->>Codec: Khôi phục tín hiệu miền thời gian (Transposed Conv)
    Codec-->>UI: File âm thanh .wav 4 giây (24kHz)
    UI-->>Musician: Phát âm thanh + Hiển thị biểu đồ phổ sóng âm
```

## 5. Giao Thức Điều Khiển Đa Điều Kiện (Multi-Conditioning) :id=giao-thuc-dieu-khien

Để mô hình nắm bắt chính xác các nốt nhạc và kỹ thuật diễn tấu dân gian, câu mô tả văn bản được chuẩn hóa theo định dạng ngữ pháp mẫu (Template-based Conditioning):

```
[Họ nhạc cụ] + [Tên nốt/Cao độ] + [Đặc tính âm sắc] + [Kỹ thuật biểu diễn]
```
Ví dụ:
- `Đàn bầu, nốt Sol quãng 4, âm sắc mượt mà ngân vang, kỹ thuật uốn cần rung nhẹ`
- `Đàn tranh, nốt Rê quãng 5, âm sắc trong trẻo đanh thép, kỹ thuật vuốt dây nhanh`
- `Sáo trúc, nốt Đô quãng 4, âm sắc mộc mạc thoáng hơi, kỹ thuật phi ngón`
