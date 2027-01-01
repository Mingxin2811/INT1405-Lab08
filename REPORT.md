# Lab 08 – Thiết kế đồng bộ năm bản sao

## Đường đi của yêu cầu

Client dùng QuorumClient làm đầu mối liên lạc với S1 đến S5. Mỗi máy có kho dữ liệu trong RAM, khóa theo từng khóa dữ liệu và luồng Gossip. Đọc cần NR máy. Ghi cần NW máy. Điều kiện NR + NW > N bảo đảm một tập đọc và một tập ghi luôn có giao. Điều kiện 2 × NW > N bảo đảm hai tập ghi cũng có giao. Các địa chỉ phải khác nhau để mỗi phiếu ứng với một máy.

Với N = 5 và NR = NW = 3, lần ghi đầu nhận xác nhận từ S1, S2, S3. Lần đọc theo thứ tự ngược nhận các phiên bản 0, 0, 1 từ S5, S4, S3. Giá trị Bob được chọn nhờ S3 thuộc cả hai tập. Khóa ghi độc quyền giữ cho các thao tác ghi có giao không cùng cập nhật một khóa tại một thời điểm.

## Hội tụ và xóa

Mỗi hai giây, từng máy chọn một máy khác và trao đổi tập bản ghi theo hai chiều. Bản ghi có cặp bộ đếm và mã người ghi lớn hơn được giữ lại. Khi các máy tiếp tục liên lạc và ngừng nhận thay đổi mới, giá trị mới nhất lan dần đến toàn cụm. Hai giây là chu kỳ trao đổi. Thời gian hội tụ có thể dài hơn một chu kỳ.

Xóa tạo bản ghi có cờ is_tombstone và phiên bản tăng lên 2. Dữ liệu phiên bản 1 gửi lại cho S5 bị bỏ qua. Việc giữ dấu xóa tiêu tốn bộ nhớ nhưng giúp máy cũ đồng bộ trở lại an toàn. Khi chỉ còn hai máy, cả hai thao tác đều thiếu một phiếu. Nếu client dừng giữa chừng, khóa chưa giải phóng có thể tồn tại đến khi khởi động lại cụm. Xem [nhật ký đồng bộ](demo_output.txt).
