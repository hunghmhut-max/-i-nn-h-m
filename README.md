# Nhắn Tin Fanpage

Ứng dụng gửi tin nhắn tới những người **đã nhắn tin cho Fanpage**, với nội dung do bạn tự soạn. Cài được trên máy tính (Windows, macOS) và điện thoại (Android, iPhone).

App dùng **Messenger API chính thức của Facebook** (Graph API), không đăng nhập bằng mật khẩu, không dùng cookie, không giả lập thao tác bấm chuột trên facebook.com. Vì vậy page không bị khoá vì dùng công cụ lạ, miễn là bạn tuân thủ quy định nhắn tin ở mục 5.

## 1. App làm được gì

- Kết nối Fanpage bằng access token. Nếu bạn quản lý nhiều page, app liệt kê để bạn chọn.
- Tự tải danh sách hội thoại trong hộp thư của page, cho biết mỗi người nhắn page lần cuối lúc nào và còn trong khung 24 giờ hay không.
- Lọc theo thời gian, tìm theo tên, chọn tất cả hoặc chọn từng người.
- Soạn tin có biến cá nhân hoá:
  - `{ten}`: tên đầy đủ, ví dụ Nguyễn Văn An
  - `{ten_goi}`: chữ cuối của tên, ví dụ An
  - `{page}`: tên page
  - `{Chào|Xin chào|Dạ chào}`: mỗi người nhận một câu ngẫu nhiên, để các tin không giống hệt nhau
- Đính kèm 1 ảnh qua link https.
- Lưu mẫu tin để dùng lại.
- Gửi lần lượt từng người, nghỉ ngẫu nhiên giữa các tin (mặc định 4–8 giây). Có nút Dừng. App tự dừng khi token hết hạn hoặc khi Facebook báo giới hạn tốc độ.
- Đánh dấu người đã gửi để tránh gửi trùng. Nhật ký thành công và lỗi xuất được ra file CSV mở bằng Excel.

## 2. Chuẩn bị: lấy access token

Làm một lần duy nhất.

1. Vào [developers.facebook.com](https://developers.facebook.com), đăng nhập bằng tài khoản Facebook đang quản trị page.
2. **My Apps → Create App**. Chọn mục đích nhắn tin với khách hàng trên Messenger, loại app **Business**.
3. Trong app vừa tạo, mở phần cài đặt **Messenger API** → mục **Generate access tokens** → **Connect** (hoặc **Add page**) để kết nối Fanpage → bấm **Generate** cạnh tên page → sao chép token.
4. Dán token vào app ở bước **1. Kết nối**.

Cách khác: mở **Graph API Explorer** (Tools → Graph API Explorer), chọn app của bạn, thêm các quyền `pages_show_list`, `pages_messaging`, `pages_read_engagement`, `pages_manage_metadata`, bấm **Generate Access Token**. Dán token người dùng này vào app, app sẽ tự lấy token của từng page.

**Để token không hết hạn:** token người dùng thường chỉ sống khoảng 1–2 giờ. Mở **Access Token Debugger** (Tools → Access Token Debugger), dán token, bấm **Extend Access Token** để được token 60 ngày. Dán token 60 ngày đó vào app. Token page mà app lấy từ token này thường không hết hạn.

**Để nhắn được cho khách thật:** khi app Facebook còn ở chế độ Development, hoặc quyền `pages_messaging` mới có Standard Access, Facebook chỉ cho gửi tới người có vai trò trong app (admin, developer, tester). Dùng giai đoạn này để thử. Muốn gửi cho khách hàng, gửi **App Review** xin **Advanced Access** cho quyền `pages_messaging`, rồi chuyển app sang **Live**.

## 3. Mở và cài app

Toàn bộ app nằm trong thư mục [`app/`](app/). Không cần máy chủ, không cần cài thêm gì.

### Trên máy tính, cách nhanh nhất

Mở file `app/index.html` bằng Chrome hoặc Edge (bấm đúp). App chạy ngay. Cách này không hiện nút "Cài ứng dụng", nhưng dùng đầy đủ tính năng.

### Đưa lên mạng để cài trên điện thoại và máy tính

Điện thoại cần một đường link `https://` để cài app. Có hai cách miễn phí:

- **Netlify Drop:** vào [app.netlify.com/drop](https://app.netlify.com/drop), kéo thả cả thư mục `app` vào. Vài giây sau bạn có link dạng `https://ten-ngau-nhien.netlify.app`.
- **GitHub Pages:** vào Settings → Pages của kho mã này, chọn nhánh và thư mục chứa app. Với kho riêng tư, tính năng này cần gói GitHub trả phí.

Sau khi có link:

| Thiết bị | Cách cài |
|---|---|
| Android (Chrome) | Mở link → menu ⋮ → **Cài đặt ứng dụng** hoặc **Thêm vào màn hình chính** |
| iPhone, iPad (Safari) | Mở link → nút **Chia sẻ** → **Thêm vào MH chính** |
| Windows, macOS (Chrome, Edge) | Mở link → bấm nút **Cài ứng dụng** trên đầu app, hoặc biểu tượng cài đặt ở cuối thanh địa chỉ |

App cài xong có biểu tượng riêng và mở trong cửa sổ riêng như ứng dụng bình thường.

## 4. Cách dùng

1. **Kết nối:** dán token, bấm **Kết nối**. App tự chuyển sang bước 2 và tải hộp thư.
2. **Người nhận:** chọn khoảng thời gian (mặc định 7 ngày), lọc "Nhắn page trong 24 giờ", bấm **Chọn tất cả** hoặc tick từng người.
3. **Soạn & gửi:** viết tin, xem trước, chọn loại tin, chỉnh thời gian chờ, bấm **Bắt đầu gửi** rồi xác nhận.
4. **Nhật ký:** xem ai đã nhận, ai bị lỗi và vì sao. Người gửi lỗi vẫn được giữ trong danh sách chọn, để gửi lại sau nếu muốn.

Trên điện thoại, giữ màn hình mở và để app ở trên cùng trong lúc gửi. Nếu chuyển sang app khác, hệ điều hành có thể tạm dừng việc gửi.

## 5. Quy định của Facebook, nên đọc kỹ

- **Khung 24 giờ:** page chỉ được gửi tin thường cho người đã nhắn page trong vòng 24 giờ qua. Quá 24 giờ, Facebook từ chối tin đó và app ghi lỗi "Ngoài khung cho phép".
- **Thẻ tin (message tag):** ngoài 24 giờ chỉ được gửi các thông báo **không mang tính quảng cáo**:
  - `CONFIRMED_EVENT_UPDATE`: nhắc lịch hẹn hoặc sự kiện khách đã đăng ký
  - `POST_PURCHASE_UPDATE`: cập nhật đơn hàng khách đã mua
  - `ACCOUNT_UPDATE`: cập nhật tài khoản hoặc hồ sơ của khách
  - `HUMAN_AGENT`: nhân viên trả lời khách trong vòng 7 ngày; app phải được Facebook duyệt riêng quyền này
- Dùng thẻ tin để gửi khuyến mãi, quảng cáo là vi phạm. Page có thể bị chặn tính năng nhắn tin.
- Đừng gửi quá dày. Giữ thời gian chờ vài giây mỗi tin. Nếu nhiều người bấm "báo cáo spam", page sẽ bị hạn chế.

## 6. Bảo mật

- Token chỉ được gửi tới `graph.facebook.com`. App không có máy chủ riêng và không gửi dữ liệu đi đâu khác. Trang có Content-Security-Policy chặn mọi kết nối ngoài Facebook.
- Nếu tick "Ghi nhớ token", token được lưu trong bộ nhớ trình duyệt của chính thiết bị đó. Trên máy dùng chung, bỏ tick, hoặc bấm **Xoá token** khi dùng xong.
- Ai có token page thì nhắn tin được dưới tên page. Không gửi token cho người khác.

## 7. Lỗi thường gặp

| Thông báo | Nguyên nhân và cách xử lý |
|---|---|
| Token đã hết hạn hoặc không hợp lệ | Lấy token mới, nên dùng token 60 ngày như ở mục 2 |
| Thiếu quyền pages_messaging | Token thiếu quyền, hoặc app chưa được duyệt Advanced Access |
| Ngoài khung cho phép | Người đó nhắn page đã quá 24 giờ. Chỉ gửi được nếu đúng trường hợp dùng thẻ tin |
| Người này hiện không nhận được tin | Khách đã chặn page hoặc khoá tài khoản |
| Facebook đang giới hạn tốc độ gửi | Đợi 15–30 phút rồi gửi tiếp, tăng thời gian chờ giữa các tin |
| Không thấy hội thoại nào | Kiểm tra lại token là của đúng page. Hội thoại trong mục Tin nhắn chờ không hoạt động quá 30 ngày sẽ không được trả về |

## Cấu trúc thư mục

```
app/
├── index.html            giao diện
├── css/style.css         kiểu dáng (tự đổi sáng/tối theo máy)
├── js/app.js             xử lý: kết nối, tải hội thoại, gửi tin
├── manifest.webmanifest  thông tin để cài app
├── sw.js                 service worker để cài và mở nhanh
└── icons/                biểu tượng app
```
