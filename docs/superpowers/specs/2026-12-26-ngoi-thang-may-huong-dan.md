# Ngồi, thang máy và hướng dẫn chơi

Ngày: 2026-12-26. Người chơi yêu cầu sau khi chơi xong 5 đêm.

20 sai lệch, cách tính độ lấn, hai kết thúc và dạng file lưu giữ nguyên.

## 1. Ngồi (Ctrl)

- Hành động mới `crouch`, phím Ctrl trái. Giữ thì ngồi, thả thì đứng.
- Chỉ hạ tầm mắt từ 1,6 m xuống 0,9 m, chuyển trong khoảng 0,15 giây, mượt. **Khối va chạm giữ nguyên**, để không ai chui lọt lan can, cổng hay kẹt dưới gầm.
- Đang ngồi thì đi 1,1 m/s, Shift không có tác dụng. Tiếng bước chân thưa theo quãng đường như cũ.
- Đèn pin nằm trong `Head` nên hạ theo. Ngồi rồi vẫn giơ điện thoại và chụp được.
- Mất quyền điều khiển (menu, sổ, thang máy) thì giữ nguyên tư thế; lấy lại quyền thì theo phím đang giữ hay không. `respawn()` thì đứng ngay.
- Phép nội suy đầu ở `Player._process` phải còn đúng khi đang chuyển tư thế.

## 2. Thang máy

- Thang chạy được từ đầu, dừng ở tầng trệt (1) và tầng 2 đến 5. Sân thượng, nhà xe vẫn đi bộ.
- Mỗi tầng 2 đến 5 có thêm `cua_thang_may` và `bang_nut` ở tường bắc, thẳng hàng với cửa tầng trệt (x = 1,6; bảng nút x = 2,56). Đặt trong `tools/levelgen` rồi sinh lại cảnh, không sửa tay file sinh ra. Dời những thứ vướng chỗ (chậu cây tầng 2 và tầng 5, bàn thờ tầng 4 cùng đèn của nó) sang bên phải vừa đủ. Bảng nút tầng trên không bao giờ có nút 6.
- Đứng trước cửa thang (vùng Area3D chừng 1,6 × 1,4 m) thì hiện: `Thang máy: bấm phím 1, 2, 3 để chọn tầng`. Chỉ liệt kê tầng đang mở theo `AnomalyDB.opens` trong đêm đó, trừ tầng đang đứng. Lúc kết thúc thì mọi tầng đều mở.
- Bấm số (hàng trên hoặc bàn phím số): tối dần 0,3 giây, tiếng thang chừng 2 giây, đặt người chơi trước cửa thang tầng đó, mặt quay ra hành lang, đứng yên, sáng dần. Cả chuyến không quá 3 giây.
- Phím của tầng chưa mở thì báo `Tầng 4 chưa mở.` Phím 6 thì không làm gì cả, kể cả đêm 3.
- Đang đi thang thì không đi, không nhìn, không chụp, không mở sổ hay menu; không bị mắc kẹt nếu cửa sổ mất tiêu điểm giữa chừng. Đang giơ điện thoại hay đang chụp thì không gọi thang.
- Không bao giờ đưa người chơi tới khu chưa mở. Đồng hồ ca vẫn tính khu mới qua `area_zone` như đi bộ.
- Tiếng `thang_may.wav` sinh bằng `tools/assetgen`: máy kéo trầm, tiếng cửa sắt xếp. Không to đột ngột.
- Phần luật (tầng nào đi được, câu gợi ý) là hàm thuần trong một lớp riêng `src/world/elevator.gd`, test được không cần cảnh. `main.gd` chỉ nối.
- Ghi chú đêm 3 đổi từ "Thang máy hư, đừng bấm." thành "Thang máy chỉ có năm tầng thôi."

## 3. Hướng dẫn

- Menu có nút "Hướng dẫn" (lúc mở game và lúc bấm Esc), mở một trang riêng, Esc hoặc "Quay lại" để về. Nội dung ngắn, chia mục: Việc của bạn; Phím; Chụp ảnh; Sổ trực; Đi lại. Vừa ở 1280×720, không phải cuộn, hoặc cuộn được bằng phím.
- Các điều phải có: xem ảnh "Lúc bình thường" để so sánh; ảnh phải thấy rõ vật, đứng gần, không bị che; đánh dấu "Sai lệch" thì mới được tính, "Album" chỉ để giữ; về bàn trực bấm E để chốt sổ; bỏ sót hay báo nhầm thì tòa nhà đổi dần; đèn mờ, cửa hé thì khỏi chụp; tiến độ lưu khi chốt sổ.
- Không lộ điểm lạ nào, không nói mỗi đêm có mấy điểm, không nói cách ra từng kết thúc.
- Ca làm quen: thay dòng phím hiện 25 giây bằng hướng dẫn từng bước, mỗi bước ở lại tới khi làm xong: (1) lại bàn trực bấm E đọc ghi chú; (2) ra ngoài, giữ chuột phải, bấm chuột trái chụp một tấm; (3) giữ Ctrl ngồi xuống thử; (4) bấm Tab mở sổ, đánh dấu ảnh; (5) về bàn trực bấm E, chốt sổ. Làm trước bước nào thì bước đó tính là xong. Diễn tiến là lớp thuần dữ liệu `TutorialSteps`, test được.
- Dòng phím ngắn trong menu thêm "Ctrl: ngồi".
