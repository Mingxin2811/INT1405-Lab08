# Lab 08 – Gifford Quorum và Gossip

| Thông tin | Nội dung |
|---|---|
| Trường | Học viện Công nghệ Bưu chính Viễn thông – Phân hiệu Thành phố Hồ Chí Minh |
| Khoa | Công nghệ Thông tin 2 |
| Học phần | INT1405 – Hệ thống Phân tán |
| Lớp học phần | Nhóm 2 · Học kỳ 1 · Năm học 2026–2027 |
| Sinh viên | Nguyễn Minh Tâm |
| Mã sinh viên | N23DCCN053 |
| Email trường | [n23dccn053@student.ptithcm.edu.vn](mailto:n23dccn053@student.ptithcm.edu.vn) |

## Mở nhanh

**Nhấp đúp `CHAY.bat` trong thư mục này.** Nếu dùng bản ZIP, hãy giải nén toàn bộ trước. Chương trình tự mở các tiến trình trên máy, chạy kịch bản và giữ kết quả trên màn hình. Nhấn Enter để đóng cửa sổ sau khi xem.

## Đề bài chương 08 · Giữa kỳ

**Distributed Gossip & Quorum KV Store Simulator**

Xây dựng năm máy chủ bản sao S1–S5 và một proxy cho kho khóa–giá trị. Cho phép cấu hình ngưỡng đọc và ghi theo Gifford, chọn phiên bản mới nhất khi đọc. Mỗi hai giây, mỗi bản sao chọn ngẫu nhiên một máy khác và trao đổi dữ liệu theo cả hai chiều. Khi xóa, lan truyền dấu xóa có phiên bản để bản ghi cũ không xuất hiện lại. Nhật ký và báo cáo cần cho thấy quá trình hội tụ.

## Cài đặt và thực thi

Tải mã nguồn về máy và giải nén toàn bộ nếu dùng ZIP. Nếu tải riêng bài này, cài [Python 3.10 trở lên](https://www.python.org/downloads/) và bật tùy chọn thêm Python vào PATH. Chương trình dùng thư viện chuẩn. Nếu có bộ `runtime` đi kèm nhóm bài trên Windows x64, có thể mở ngay mà không cần cài Python.

Trên Windows, nhấp đúp `CHAY.bat`. Cũng có thể mở terminal ở thư mục chứa README và chạy `python demo.py`.

## Ảnh chụp chương trình

**Hình 1.** Các máy đồng bộ Bob rồi lan truyền dấu xóa. Khi chỉ còn hai máy, cả đọc và ghi đều thiếu phiếu.

![Các máy đồng bộ Bob rồi lan truyền dấu xóa. Khi chỉ còn hai máy, cả đọc và ghi đều thiếu phiếu.](minh-chung/lab-08-1.png)

[Nhật ký đầy đủ của phiên trong ảnh](demo_output.txt)

## Theo dõi trên màn hình

- Ghi `user1 = Bob` lên S1, S2 và S3. Lúc này S4 và S5 còn trống. Khi đọc từ S5, S4, S3, phiên bản mới nhất từ S3 cho kết quả **Bob**.
- Bật Gossip. Mỗi máy chọn ngẫu nhiên một máy khác sau mỗi 2 giây để trao đổi cập nhật hai chiều. Đợi cả năm máy có Bob rồi quan sát dấu xóa lan đến mọi máy.
- Gửi lại dữ liệu cũ cho S5. Dấu xóa có phiên bản mới hơn nên Bob vẫn bị xóa.
- Dừng hai máy vẫn ghi được. Dừng thêm một máy, hai dòng `quorum unavailable: 2/3` cho biết số máy còn lại thấp hơn ngưỡng đọc và ghi.

## Cơ chế

`QuorumClient(peers, nr, nw)` trong `quorum.py` yêu cầu các địa chỉ riêng biệt, NR + NW > N và 2 × NW > N. Ví dụ dùng N = 5 và NR = NW = 3. Client lấy khóa đọc chung hoặc khóa ghi độc quyền trên đủ số bản sao. Mỗi bản ghi có giá trị, phiên bản `[counter, writer_id]` và cờ `is_tombstone`. Ghi tăng bộ đếm từ phiên bản cao nhất đã thấy. Đọc chọn phiên bản lớn nhất.

Gossip tôn trọng khóa và truyền cả dấu xóa. Máy giữ dấu xóa để ngăn bản cũ khôi phục dữ liệu. Dữ liệu nằm trong RAM. Nếu client dừng khi đang giữ khóa, cần khởi động lại cụm. Nếu chỉ một phần máy đã nhận ghi trước khi mất liên lạc, kết quả ghi có thể chưa xác định.

Xem [nhật ký mẫu](demo_output.txt) và bài giảng 08, trang 13–16, 26–27 và 41–43.

Xem thêm [báo cáo thiết kế](REPORT.md).
