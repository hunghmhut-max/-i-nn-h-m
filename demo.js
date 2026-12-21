/* Dữ liệu mẫu cho CRM phòng khám — chỉ được ghi khi người dùng bấm "Tải dữ liệu mẫu".
   Mọi bản ghi đều có demo:true để có thể xoá bằng một nút. Tên, số điện thoại và
   doanh nghiệp đều là hư cấu. Ngày tháng tính tương đối theo hôm nay. */
window.CRM_DEMO = function (H) {
  'use strict';
  const t = H.today;
  const iso = days => new Date(Date.now() - days * 864e5).toISOString();
  const at = (days, h, m) => H.addDays(t, -days) + 'T' + String(h).padStart(2, '0') + ':' + String(m || 0).padStart(2, '0');
  const S = ['BS. Nguyễn Hữu Phúc', 'Lễ tân Thu Trang', 'CSKH Mai Anh', 'CSKH Đức Long'];
  const bday = (y, inDays) => y + H.addDays(t, inDays).slice(4);

  // [tên, giới tính, ngày sinh, nguồn, nhóm, trạng thái, chuyên khoa, phụ trách, địa chỉ, nhãn, tiền sử, ghi chú, cơ quan, tạo cách đây (ngày)]
  const C = [
    ['Nguyễn Thị Lan', 'Nữ', '1984-03-12', 'Facebook', 'Cá nhân', 'than-thiet', 'Sản phụ khoa', 2, 'Cầu Giấy, Hà Nội', ['khám định kỳ'], 'Dị ứng penicillin', '', '', 240],
    ['Trần Văn Minh', 'Nam', bday(1962, 3), 'Người quen giới thiệu', 'Gia đình', 'dieu-tri', 'Tim mạch', 2, 'Đống Đa, Hà Nội', ['huyết áp'], 'Tăng huyết áp, đang dùng amlodipin 5 mg', 'Con gái thường đưa đi khám', '', 12],
    ['Lê Thu Hương', 'Nữ', '1991-07-08', 'Zalo', 'Cá nhân', 'moi', 'Da liễu', 2, 'Thanh Xuân, Hà Nội', [], '', 'Quan tâm điều trị nám', '', 18],
    ['Phạm Quốc Bảo', 'Nam', '2019-05-20', 'Facebook', 'Gia đình', 'dieu-tri', 'Nhi khoa', 1, 'Hà Đông, Hà Nội', ['trẻ em'], 'Viêm phế quản tái phát', 'Bố: anh Phạm Quốc Tuấn, liên hệ qua số này', '', 21],
    ['Hoàng Thị Mai', 'Nữ', '1958-09-02', 'Người quen giới thiệu', 'VIP', 'than-thiet', 'Cơ xương khớp', 2, 'Ba Đình, Hà Nội', ['khám định kỳ', 'người cao tuổi'], 'Thoái hoá khớp gối, tiểu đường type 2', '', '', 60],
    ['Vũ Đức Anh', 'Nam', '1995-01-15', 'Website', 'Cá nhân', 'tiem-nang', 'Khám tổng quát', 3, 'Long Biên, Hà Nội', [], '', 'Hỏi gói khám qua form website', '', 3],
    ['Đặng Ngọc Ánh', 'Nữ', '1993-11-30', 'Facebook', 'Cá nhân', 'dieu-tri', 'Sản phụ khoa', 0, 'Hoàng Mai, Hà Nội', ['thai sản'], 'Mang thai tuần 24, thai đơn', '', '', 40],
    ['Bùi Thanh Tùng', 'Nam', '1979-04-18', 'Hợp đồng doanh nghiệp', 'Doanh nghiệp', 'tiem-nang', 'Khám tổng quát', 2, 'Nam Từ Liêm, Hà Nội', ['doanh nghiệp'], '', 'Đầu mối khám sức khoẻ định kỳ cho 60 nhân viên', 'Công ty CP Xây dựng An Phát', 15],
    ['Đỗ Thị Hạnh', 'Nữ', '1970-06-06', 'Khách vãng lai', 'Cá nhân', 'moi', 'Tiêu hoá', 3, 'Hai Bà Trưng, Hà Nội', [], 'Viêm dạ dày', '', '', 25],
    ['Ngô Minh Khoa', 'Nam', '1988-08-25', 'Zalo', 'Cá nhân', 'ngung', 'Răng hàm mặt', 3, 'Tây Hồ, Hà Nội', [], '', 'Đã chuyển công tác vào TP.HCM', '', 200],
    ['Dương Thị Thảo', 'Nữ', '1999-02-14', 'Facebook', 'Cá nhân', 'tiem-nang', 'Da liễu', 2, 'Cầu Giấy, Hà Nội', [], '', 'Nhắn tin qua fanpage', '', 2],
    ['Lý Gia Huy', 'Nam', '2024-03-03', 'Website', 'Gia đình', 'dieu-tri', 'Tiêm chủng', 1, 'Thanh Xuân, Hà Nội', ['trẻ em', 'tiêm chủng'], '', 'Mẹ: chị Nguyễn Minh Thư', '', 300],
    ['Mai Phương Linh', 'Nữ', '1986-10-10', 'Người quen giới thiệu', 'VIP', 'than-thiet', 'Khám tổng quát', 2, 'Hoàn Kiếm, Hà Nội', ['VIP'], '', 'Ưu tiên lịch sáng thứ Bảy', '', 45],
    ['Trịnh Văn Hoà', 'Nam', bday(1955, 6), 'Bảo hiểm', 'Cá nhân', 'dieu-tri', 'Tim mạch', 0, 'Đống Đa, Hà Nội', ['người cao tuổi'], 'Rối loạn nhịp tim, đang theo dõi', '', '', 130],
    ['Phan Thị Yến', 'Nữ', '1975-05-05', 'Zalo', 'Cá nhân', 'moi', 'Mắt', 3, 'Long Biên, Hà Nội', [], '', '', '', 7],
    ['Võ Hoàng Nam', 'Nam', '1990-09-19', 'Hợp đồng doanh nghiệp', 'Doanh nghiệp', 'tiem-nang', 'Xét nghiệm', 3, 'Cầu Giấy, Hà Nội', ['doanh nghiệp'], '', 'Phụ trách nhân sự, cần báo giá theo nhóm tuổi', 'Công ty TNHH Phần mềm Lạc Hồng', 10],
    ['Đinh Thị Ngọc', 'Nữ', '1982-07-22', 'Facebook', 'Cá nhân', 'tiem-nang', 'Vật lý trị liệu', 1, 'Hà Đông, Hà Nội', [], 'Đau thắt lưng mạn tính', '', '', 4],
    ['Hồ Quang Vinh', 'Nam', '1968-02-28', 'Khách vãng lai', 'Cá nhân', 'moi', 'Tai mũi họng', 3, 'Hoàng Mai, Hà Nội', [], 'Viêm xoang', '', '', 14],
  ];
  const cid = i => 'mau-kh-' + String(i + 1).padStart(2, '0');

  // [khách, cách đây (ngày), giờ, hình thức, nội dung, kết quả, nhân viên]
  const I = [
    [0, 240, 9, 'Khám tại phòng khám', 'Khám phụ khoa lần đầu, siêu âm bình thường', 'Tích cực', 0],
    [0, 75, 10, 'Khám tại phòng khám', 'Khám phụ khoa định kỳ, đăng ký gói định kỳ 6 tháng', 'Tích cực', 0],
    [0, 30, 15, 'Cuộc gọi', 'Gọi báo kết quả xét nghiệm, khách hài lòng', 'Tích cực', 2],
    [1, 9, 8, 'Khám tại phòng khám', 'Khám tim mạch, điều chỉnh liều thuốc huyết áp', 'Bình thường', 0],
    [1, 6, 14, 'Tư vấn trực tiếp', 'Tư vấn và đăng ký gói tầm soát tim mạch', 'Tích cực', 2],
    [2, 18, 11, 'Zalo / tin nhắn', 'Hỏi về điều trị nám, gửi ảnh vùng da', 'Bình thường', 2],
    [2, 16, 9, 'Khám tại phòng khám', 'Khám da liễu, kê đơn bôi 2 tuần', 'Tích cực', 0],
    [2, 4, 10, 'Zalo / tin nhắn', 'Gửi báo giá gói chăm sóc da chuyên sâu', 'Bình thường', 2],
    [3, 21, 8, 'Khám tại phòng khám', 'Khám nhi: viêm phế quản, kê thuốc 7 ngày', 'Bình thường', 0],
    [3, 14, 18, 'Zalo / tin nhắn', 'Nhắc phụ huynh cho bé uống thuốc đủ liều', 'Tích cực', 1],
    [4, 60, 9, 'Khám tại phòng khám', 'Khám cơ xương khớp, chụp X-quang gối', 'Bình thường', 0],
    [4, 20, 9, 'Khám tại phòng khám', 'Tiêm khớp gối mũi 1', 'Tích cực', 0],
    [4, 10, 16, 'Cuộc gọi', 'Hỏi thăm sau tiêm, đau khớp giảm nhiều', 'Tích cực', 2],
    [5, 3, 20, 'Facebook / Messenger', 'Hỏi giá gói khám tổng quát qua fanpage', 'Bình thường', 3],
    [6, 40, 9, 'Khám tại phòng khám', 'Khám thai tuần 18, mọi chỉ số bình thường', 'Tích cực', 0],
    [6, 12, 9, 'Khám tại phòng khám', 'Khám thai tuần 22, tư vấn gói theo dõi 3 tháng cuối', 'Tích cực', 0],
    [7, 15, 10, 'Email', 'Nhận yêu cầu báo giá khám sức khoẻ cho 60 nhân viên', 'Bình thường', 2],
    [7, 8, 14, 'Tư vấn trực tiếp', 'Gặp đầu mối, gửi báo giá 900.000 ₫/người', 'Tích cực', 2],
    [8, 25, 15, 'Khám tại phòng khám', 'Khám tiêu hoá, nội soi dạ dày: viêm nhẹ', 'Bình thường', 0],
    [9, 35, 11, 'Cuộc gọi', 'Khách báo chuyển vào TP.HCM, dừng kế hoạch niềng răng', 'Bình thường', 3],
    [10, 2, 21, 'Facebook / Messenger', 'Hỏi liệu trình trị mụn, đã tư vấn sơ bộ', 'Tích cực', 2],
    [11, 30, 9, 'Khám tại phòng khám', 'Tiêm mũi 6 trong 1 nhắc lại', 'Tích cực', 1],
    [12, 45, 8, 'Khám tại phòng khám', 'Khám sức khoẻ VIP, kết quả tốt', 'Tích cực', 0],
    [12, 44, 15, 'Email', 'Gửi kết quả khám và lời khuyên dinh dưỡng', 'Tích cực', 2],
    [13, 5, 9, 'Khám tại phòng khám', 'Gắn Holter điện tim 24 giờ', 'Bình thường', 0],
    [14, 7, 10, 'Khám tại phòng khám', 'Khám mắt: cận 1,5 độ, tư vấn cắt kính', 'Bình thường', 0],
    [15, 10, 11, 'Email', 'Công ty hỏi gói xét nghiệm cho nhân viên', 'Bình thường', 3],
    [16, 4, 17, 'Cuộc gọi', 'Đau lưng lâu năm, tư vấn liệu trình vật lý trị liệu', 'Tích cực', 1],
    [16, 1, 9, 'Zalo / tin nhắn', 'Khách đồng ý đặt lịch buổi trị liệu đầu tiên', 'Tích cực', 1],
    [17, 14, 10, 'Khám tại phòng khám', 'Khám tai mũi họng: viêm xoang', 'Bình thường', 0],
    [17, 12, 16, 'Cuộc gọi', 'Tư vấn nội soi, khách chọn cơ sở gần nhà', 'Bình thường', 3],
  ];

  // [khách, tên, chuyên khoa, giá trị, giai đoạn, ngày dự kiến (+ngày), đóng cách đây (ngày), phụ trách, ghi chú]
  const DL = [
    [7, 'Khám sức khoẻ định kỳ cho 60 nhân viên', 'Khám tổng quát', 54000000, 'bao-gia', 10, null, 2, 'Báo giá 900.000 ₫/người, chờ duyệt ngân sách'],
    [15, 'Gói xét nghiệm tầm soát cho 35 nhân viên', 'Xét nghiệm', 24500000, 'tu-van', 20, null, 3, ''],
    [5, 'Gói khám sức khoẻ tổng quát nâng cao', 'Khám tổng quát', 2800000, 'moi', 7, null, 3, ''],
    [10, 'Liệu trình điều trị mụn 6 buổi', 'Da liễu', 4200000, 'tu-van', 5, null, 2, ''],
    [16, 'Vật lý trị liệu cột sống 10 buổi', 'Vật lý trị liệu', 3500000, 'dat-lich', 2, null, 1, ''],
    [6, 'Gói theo dõi thai kỳ 3 tháng cuối', 'Sản phụ khoa', 9800000, 'dat-lich', 4, null, 0, ''],
    [2, 'Gói chăm sóc da chuyên sâu', 'Da liễu', 6500000, 'bao-gia', -2, null, 2, 'Khách cần thêm thời gian cân nhắc'],
    [11, 'Gói tiêm chủng 12–24 tháng', 'Tiêm chủng', 8700000, 'moi', 14, null, 1, ''],
    [14, 'Khám mắt chuyên sâu và cắt kính', 'Mắt', 1500000, 'tu-van', 3, null, 3, ''],
    [1, 'Gói tầm soát tim mạch', 'Tim mạch', 3200000, 'thanh-cong', 0, 6, 0, ''],
    [4, 'Liệu trình tiêm khớp gối 3 mũi', 'Cơ xương khớp', 7500000, 'thanh-cong', 0, 20, 0, ''],
    [12, 'Gói khám sức khoẻ VIP', 'Khám tổng quát', 12000000, 'thanh-cong', 0, 45, 2, ''],
    [0, 'Gói khám phụ khoa định kỳ', 'Sản phụ khoa', 1900000, 'thanh-cong', 0, 75, 0, ''],
    [3, 'Điều trị viêm phế quản trọn gói', 'Nhi khoa', 2600000, 'thanh-cong', 0, 100, 0, ''],
    [13, 'Holter điện tim 24 giờ', 'Tim mạch', 1800000, 'thanh-cong', 0, 130, 0, ''],
    [4, 'Gói theo dõi tiểu đường định kỳ', 'Nội khoa', 4500000, 'thanh-cong', 0, 160, 2, ''],
    [9, 'Niềng răng mắc cài sứ', 'Răng hàm mặt', 32000000, 'that-bai', 0, 35, 3, 'Khách chuyển vào TP.HCM'],
    [17, 'Nội soi tai mũi họng', 'Tai mũi họng', 650000, 'that-bai', 0, 12, 3, 'Chọn cơ sở gần nhà'],
  ];

  // [khách, hạn (+ngày), giờ, loại, kênh, người thực hiện, nội dung, trạng thái, kết quả]
  const CS = [
    [1, -2, '09:00', 'Gọi hỏi thăm sau khám', 'Gọi điện', 2, 'Hỏi chỉ số huyết áp sau 1 tuần đổi liều', 'cho', ''],
    [6, -1, '15:00', 'Nhắc lịch điều trị', 'Zalo', 0, 'Nhắc lịch siêu âm hình thái tuần 24', 'cho', ''],
    [3, 0, '08:30', 'Tái khám', 'Tại phòng khám', 0, 'Tái khám viêm phế quản, nghe phổi', 'cho', ''],
    [16, 0, '10:00', 'Tư vấn gói dịch vụ', 'Gọi điện', 1, 'Xác nhận giờ buổi trị liệu đầu tiên', 'cho', ''],
    [5, 0, '16:00', 'Tư vấn gói dịch vụ', 'Zalo', 3, 'Gửi báo giá gói khám nâng cao', 'cho', ''],
    [11, 1, '09:30', 'Nhắc tiêm chủng', 'Zalo', 1, 'Mũi sởi – quai bị – rubella', 'cho', ''],
    [4, 2, '14:00', 'Xét nghiệm định kỳ', 'Gọi điện', 2, 'Nhắc xét nghiệm HbA1c 3 tháng', 'cho', ''],
    [1, 3, '08:00', 'Chúc mừng sinh nhật', 'SMS', 2, 'Gửi lời chúc và ưu đãi khám tim mạch', 'cho', ''],
    [7, 4, '10:30', 'Tư vấn gói dịch vụ', 'Tại phòng khám', 2, 'Gặp trực tiếp chốt danh sách và lịch khám', 'cho', ''],
    [2, 5, '19:00', 'Gọi hỏi thăm sau khám', 'Gọi điện', 2, 'Hỏi tình trạng da sau 2 tuần dùng thuốc', 'cho', ''],
    [15, 6, '14:00', 'Tư vấn gói dịch vụ', 'Email', 3, 'Gửi lại báo giá chi tiết theo nhóm tuổi', 'cho', ''],
    [13, 7, '09:00', 'Tái khám', 'Tại phòng khám', 0, 'Tái khám tim mạch, đọc kết quả Holter', 'cho', ''],
    [14, 9, '', 'Gọi hỏi thăm sau khám', 'Gọi điện', 3, 'Hỏi thăm sau khi đeo kính mới', 'cho', ''],
    [0, 12, '', 'Xét nghiệm định kỳ', 'Zalo', 2, 'Nhắc khám phụ khoa định kỳ 6 tháng', 'cho', ''],
    [12, 20, '', 'Tái khám', 'Gọi điện', 2, 'Nhắc khám sức khoẻ VIP quý I', 'cho', ''],
    [8, 30, '', 'Tái khám', 'Gọi điện', 3, 'Tái khám dạ dày sau 1 tháng dùng thuốc', 'cho', ''],
    [4, -10, '16:00', 'Gọi hỏi thăm sau khám', 'Gọi điện', 2, 'Hỏi thăm sau tiêm khớp gối', 'done', 'Đau khớp giảm nhiều, hẹn tiêm mũi 2'],
    [0, -30, '15:00', 'Gọi hỏi thăm sau khám', 'Gọi điện', 2, 'Báo kết quả xét nghiệm', 'done', 'Kết quả bình thường, khách hài lòng'],
    [3, -14, '18:00', 'Nhắc lịch điều trị', 'Zalo', 1, 'Nhắc uống thuốc đủ 7 ngày', 'done', 'Phụ huynh xác nhận bé uống đủ thuốc'],
    [17, -12, '16:00', 'Gọi hỏi thăm sau khám', 'Gọi điện', 3, 'Tư vấn nội soi', 'done', 'Khách chọn cơ sở khác gần nhà'],
    [13, -5, '09:00', 'Nhắc lịch điều trị', 'Gọi điện', 2, 'Nhắc lịch gắn Holter', 'done', 'Đã gắn Holter, hẹn đọc kết quả'],
    [9, -20, '', 'Tái khám', 'Gọi điện', 3, 'Tái khám răng', 'huy', 'Khách đã chuyển vào TP.HCM'],
  ];

  const lastTouch = i => Math.min(C[i][13], ...I.filter(x => x[0] === i).map(x => x[1]));
  const customers = C.map((r, i) => ({
    id: cid(i), code: 'KH-' + String(i + 1).padStart(4, '0'), name: r[0], gender: r[1], dob: r[2],
    phone: (i % 2 ? '0912' : '0986') + ' 555 ' + String(101 + i * 7).padStart(3, '0'),
    email: i % 3 === 0 ? 'khachhang' + (i + 1) + '@example.com' : '',
    source: r[3], group: r[4], status: r[5], specialty: r[6], owner: S[r[7]], address: r[8], tags: r[9],
    medical: r[10], note: r[11], company: r[12], insurance: r[4] === 'VIP' || r[3] === 'Bảo hiểm' ? 'HN40101' + String(2000 + i * 37) : '',
    createdAt: iso(r[13]), updatedAt: iso(lastTouch(i)), demo: true,
  }));
  const interactions = I.map((r, i) => ({
    id: 'mau-it-' + String(i + 1).padStart(2, '0'), customerId: cid(r[0]), at: at(r[1], r[2], (i * 17) % 60),
    type: r[3], content: r[4], outcome: r[5], staff: S[r[6]], createdAt: iso(r[1]), demo: true,
  }));
  const deals = DL.map((r, i) => ({
    id: 'mau-ch-' + String(i + 1).padStart(2, '0'), customerId: cid(r[0]), title: r[1], specialty: r[2], value: r[3],
    stage: r[4], expected: r[6] == null ? H.addDays(t, r[5]) : H.addDays(t, -r[6]),
    closedAt: r[6] == null ? undefined : H.addDays(t, -r[6]), owner: S[r[7]], note: r[8],
    createdAt: iso((r[6] || 0) + 14), demo: true,
  }));
  const care = CS.map((r, i) => ({
    id: 'mau-cs-' + String(i + 1).padStart(2, '0'), customerId: cid(r[0]), due: H.addDays(t, r[1]), time: r[2],
    type: r[3], channel: r[4], staff: S[r[5]], note: r[6], status: r[7], result: r[8],
    doneAt: r[7] === 'cho' ? undefined : H.addDays(t, r[1]) + 'T' + (r[2] || '10:00'),
    createdAt: iso(Math.max(1, -r[1] + 3)), demo: true,
  }));
  return { customers, interactions, deals, care };
};
