# VideoStudio Offline

App cài trên máy tính để **tự dựng video dọc 9:16, chạy offline**, theo đúng 3 skill dựng video sẵn có:

| Tab trong app | Theo skill | Dùng khi |
|---|---|---|
| 🎙 **Talking-head · CEO Neon** | `edit-video-ceo-neon` | Có video người nói trước máy: tự cắt khoảng lặng, zoom xen kẽ giấu jump-cut, thẻ chữ hồng neon phát sáng, thanh tiêu đề, chuẩn -14 LUFS |
| 📊 **Bản tin số liệu**, style *EditVideoPro* | `edit-video-pro` | Video phân tích/tin tức: giọng đọc chạy suốt, nền b-roll tối, con số đỏ khổng lồ, thẻ viền, chữ mono, chip nguồn |
| 📊 **Bản tin số liệu**, style *VideoMedic* | `videomedic` | Như trên nhưng màu thương hiệu navy/xanh/vàng, logo góc, tick/whoosh, nhạc nền tự duck, nhịp nhanh |
| 🧰 **Công cụ** | `videomedic` (prep) | Tách nền trắng logo, tạo nhạc nền không bản quyền, nền minh hoạ (đường đèo, bản làng, bản đồ), phụ đề .srt, tải giọng offline |

Mọi thứ chạy trên máy bạn: ffmpeg, font Inter/Liberation Mono (đủ dấu tiếng Việt), giọng đọc nữ Bắc **VAIS1000** đều có sẵn trong bộ cài.

## Cài đặt (Windows)

1. Mở tab **Actions** của repo này → chọn lần chạy **Build Windows app** mới nhất (dấu ✅ xanh) → mục **Artifacts** → tải **VideoStudio-Windows**.
2. Giải nén, chạy `VideoStudio-Setup-x.y.z.exe` → Next… → có biểu tượng ngoài Desktop.
   (Hoặc dùng `VideoStudio-portable.zip`: giải nén ra đâu cũng được, chạy `VideoStudio.exe`, không cần cài.)
3. Windows SmartScreen có thể báo "Unknown publisher" vì app chưa ký số → bấm **More info → Run anyway**.

Muốn có link tải cố định (không cần đăng nhập GitHub): gắn tag `v1.0.0` cho commit, workflow sẽ tự tạo **Release** kèm file cài.

## Cách dùng nhanh

### Talking-head (CEO Neon)
1. **Chọn video** quay thô → **Cắt khoảng lặng** (ngưỡng -35 dB, lặng ≥ 0,30s; có nhạc/ồn nền thì tăng lên -30 dB).
2. Nhập **thanh tiêu đề** (phần trắng + cụm hồng).
3. (Tuỳ chọn) **Chép lời** bằng Whisper offline → nhấp đúp một câu để thêm thẻ đúng lúc câu đó được nói.
4. Sửa bảng **thẻ chữ**: 1–4 từ lấy đúng từ khoá trong câu; kiểu *Thẻ tối / Badge hồng / Chữ trần*; vị trí trái/phải để không che mặt. Bấm một dòng để **xem trước**.
5. **RENDER VIDEO**. Hoặc **Xuất PNG cho CapCut** nếu muốn tự kéo thả.

### Bản tin số liệu (EditVideoPro / VideoMedic)
1. Tab *Style*: chọn **EditVideoPro** (đỏ/đen) hoặc **VideoMedic** (navy/vàng); chọn logo, nhạc nền (hoặc bấm tự tạo).
2. Tab *Kịch bản & giọng*: mỗi dòng 1 câu; số viết bằng chữ. Chọn nguồn giọng:
   - **File giọng có sẵn** — ví dụ file MP3 tải từ Vbee "HN - Minh Quân" (ngắt câu 0,5s) hoặc tự thu âm, ngừng ~1s giữa các câu. App tự tách đúng từng dòng và rút lặng cho nhịp nhanh.
   - **Giọng offline VAIS1000** — không cần mạng.
   - Hoài My / Nam Minh (Microsoft) — cần Internet.
   Bấm **Tạo giọng + mốc thời gian**, rồi **Tạo storyboard nháp**.
3. Mỗi cảnh: chọn dòng lời đọc, nền (ảnh/clip hoặc **Tạo nền minh hoạ**), bố cục *Full / Split*, chip nguồn.
   Thẻ: `kicker`, `headline` (`*cụm*` tô màu nhấn), `bignum`, `tag`, `card`, `alert`, `statrow`, `bars`, `logo`.
   Cột **Bật lúc** ghi *từ khoá trong lời đọc* → thẻ bật đúng lúc từ đó được đọc (hoặc ghi số giây).
4. **Xem trước cảnh** → **RENDER VIDEO**.

### Mở file từ Claude
App mở được trực tiếp `plan.json` / `storyboard.json` mà các skill tạo ra (nút **Mở dự án**), nên có thể nhờ Claude soạn storyboard rồi render offline trên máy.

## Chạy từ mã nguồn (Windows / macOS / Linux)

Cần Python 3.10+ và ffmpeg (Windows: `winget install Gyan.FFmpeg`, macOS: `brew install ffmpeg`).

```bash
pip install -r requirements.txt
python run_app.py               # mở giao diện
```
Windows: nhấp đúp `chay_tu_ma_nguon.bat`.

Dòng lệnh (không giao diện):
```bash
python -m videostudio neon-cut raw.mp4 -35 0.30            # in các đoạn giữ lại
python -m videostudio neon plan.json out.mp4               # CEO neon
python -m videostudio voice script.txt vo.wav --piper      # giọng offline + mốc thời gian
python -m videostudio voice script.txt vo.wav --from vbee.mp3
python -m videostudio news storyboard.json out.mp4 --marks vo.wav.json
python -m videostudio prep logo logo.jpg logo.png | prep bed nhac.wav 90 112 | prep bg map nen.png
```

## Ghi chú
- **Chép lời (Whisper)**: lần đầu tải mô hình (~460MB cho `small`) rồi dùng offline mãi.
- Dữ liệu app (giọng, mô hình) lưu ở `%APPDATA%\VideoStudio` (Windows) hoặc `~/.videostudio`.
- Font Inter & Liberation (giấy phép OFL, xem `videostudio/assets/fonts/LICENSE-*.txt`). Bộ cài Windows kèm ffmpeg bản GPL (gyan.dev / BtbN).
- Quy tắc nội dung từ skill vẫn áp dụng: không bịa số liệu, mọi số liệu có nguồn; video y tế không cam kết khỏi bệnh; không dùng ảnh người nổi tiếng/logo người khác khi chưa có quyền.

## Cấu trúc
```
videostudio/
  core/          ffmpeg, font, đường dẫn
  styles/neon/   cắt lặng, thẻ neon, render talking-head
  styles/news/   theme (EditVideoPro/VideoMedic), element, storyboard→plan, giọng đọc, prep, render
  gui/           giao diện PySide6
packaging/       PyInstaller spec, bộ cài Inno Setup, kiểm tra nhanh
.github/workflows/build-windows.yml   tự build bộ cài Windows
```
