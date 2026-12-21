# CRM phòng khám đa khoa

Ứng dụng quản lý khách hàng (CRM) cho phòng khám đa khoa, chạy hoàn toàn trên trình duyệt, không cần cài đặt hay máy chủ.

## Chức năng

- **Hồ sơ khách hàng**: họ tên, số điện thoại, email, giới tính, ngày sinh (tự tính tuổi), địa chỉ, nguồn khách, nhóm (cá nhân, gia đình, doanh nghiệp, VIP), chuyên khoa quan tâm, nhân viên phụ trách, số thẻ BHYT, cơ quan, nhãn, tiền sử bệnh và dị ứng, ghi chú. Mã khách hàng tự sinh (KH-0001…), cảnh báo khi trùng số điện thoại.
- **Lịch sử tương tác**: cuộc gọi, Zalo, khám tại phòng khám, tư vấn trực tiếp, email, Messenger; kèm kết quả và người thực hiện.
- **Cơ hội bán hàng**: bảng kanban 6 giai đoạn (Mới → Đã tư vấn → Đã báo giá → Đã đặt lịch → Thành công / Thất bại), kéo thả hoặc bấm ‹ › để chuyển giai đoạn, tổng giá trị và giá trị theo xác suất chốt. Khi chốt thành công, khách “Tiềm năng” tự chuyển thành “Khách mới”.
- **Lịch chăm sóc**: tái khám, hỏi thăm sau khám, nhắc điều trị, nhắc tiêm chủng, xét nghiệm định kỳ, chúc mừng sinh nhật… Nhóm theo Quá hạn / Hôm nay / Ngày mai / 7 ngày tới / Sau đó. Khi bấm **Hoàn thành**: ghi kết quả, tự lưu vào lịch sử tương tác và lên lịch tiếp theo (sau 3 ngày đến 6 tháng).
- **Tìm kiếm và lọc**: tìm theo tên (gõ không dấu vẫn được), số điện thoại, mã KH, email, nhãn; lọc theo trạng thái, nguồn, nhóm, nhân viên; sắp xếp theo tên (theo tên gọi kiểu Việt Nam), mới cập nhật, tương tác gần nhất, lịch chăm sóc gần nhất.
- **Dashboard**: số lịch cần làm hôm nay, khách hàng mới trong tháng, giá trị cơ hội đang mở, doanh thu chốt trong tháng, tỷ lệ chốt 90 ngày, danh sách việc cần làm, sinh nhật 7 ngày tới, biểu đồ quy trình bán hàng, doanh thu 6 tháng, lịch chăm sóc 14 ngày, nguồn khách và trạng thái khách hàng, tương tác gần đây.
- Thêm, sửa, xoá mọi bản ghi; **Hoàn tác** ngay sau mỗi thao tác (nút trên thông báo hoặc Ctrl/⌘+Z). Xoá hồ sơ sẽ hỏi xác nhận và xoá kèm tương tác, cơ hội, lịch chăm sóc của khách đó.
- Sao chép bảng khách hàng để dán vào Excel/Google Sheets; sao lưu và nhập lại toàn bộ dữ liệu dạng JSON.
- Giao diện dùng tốt trên điện thoại, hỗ trợ chế độ sáng và tối.

## Cách dùng

Mở `index.html` bằng trình duyệt (hoặc bật GitHub Pages cho repo). Lần đầu, bấm **Xem thử với dữ liệu mẫu** để có 18 khách hàng mẫu (tên và số điện thoại hư cấu), sau đó xoá bằng nút **Xoá dữ liệu mẫu** ở cuối trang khi bắt đầu nhập dữ liệu thật.

## Lưu trữ dữ liệu

- Khi mở dưới dạng artifact trên claude.ai, dữ liệu lưu trong cơ sở dữ liệu của trang và đồng bộ trực tiếp giữa những người được chia sẻ. Hồ sơ chỉ hiển thị cho người có quyền Contributor trở lên.
- Khi mở trực tiếp tệp `index.html` hoặc qua GitHub Pages, dữ liệu lưu trong bộ nhớ của trình duyệt (localStorage) trên máy đó. Hãy dùng **Sao chép bản sao lưu** định kỳ.

Đây là dữ liệu sức khoẻ của khách hàng: chỉ chia sẻ trang cho nhân viên cần dùng.

## Cấu trúc

| Tệp | Nội dung |
|---|---|
| `index.html` | Khung trang và các màn hình |
| `styles.css` | Giao diện |
| `app.js` | Toàn bộ logic: lưu trữ, hiển thị, biểu mẫu, kéo thả |
| `demo.js` | Dữ liệu mẫu, chỉ được ghi khi người dùng bấm nút |
