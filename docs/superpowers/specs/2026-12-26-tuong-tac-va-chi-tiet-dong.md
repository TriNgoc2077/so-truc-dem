# Tương tác và chi tiết động: bản thiết kế

Ngày: 2026-12-26. Trạng thái: đã duyệt ngày 2026-12-26.

Bổ sung cho `2026-12-24-ma-trong-chung-cu-design.md`, theo góp ý sau lần chơi thử đầu: game chỉ có phím E ở bàn trực, và thiếu chi tiết động gây rợn.

## 1. Nguyên tắc chung

- 20 sai lệch, cách tính độ lấn và hai kết thúc giữ nguyên.
- Không thứ nào ở đây là sai lệch, và không thứ nào đụng vào vật có thể sai lệch hay vật trong ảnh đối chiếu.
- Vẫn rợn, không hù giật: không tiếng nổ to, không thứ gì lao vào mặt, không chặn đường.
- Không thêm đèn động có bóng. Vẫn từ 60 FPS ở 1080p.

## 2. Tương tác (4E)

Nhìn vào một vật trong tầm 1,8 m thì hiện dòng "E: ...". Bấm E để làm. Đang giơ điện thoại thì không tương tác được.

| Việc | Ở đâu | Chuyện gì xảy ra |
|---|---|---|
| Gõ cửa | Các cửa đóng ở mọi tầng | Phần lớn im lặng. Vài cửa có tiếng dép, tiếng tivi nhỏ lại, hoặc gõ đáp. Mỗi đêm mỗi khác |
| Đọc giấy | Bảng tin, thiệp cưới ở 303, sổ của chú Bảy ở 503 | Hiện chữ to dễ đọc. Dùng đúng chữ đã có trong cảnh |
| Bật, tắt quạt bàn | Phòng bảo vệ | Quạt chậm dần rồi dừng, tiếng cũng dừng |
| Ngồi nghỉ | Ghế bố trên sân thượng | Hạ tầm nhìn, ngắm thành phố. Bấm phím đi để đứng dậy |

Bảng tin là chỗ có sai lệch ở đêm 2, nên chữ hiện ra phải theo đúng tờ đang dán, và không nhắc rằng nó lạ.

Thang máy nay chạy được, dùng phím số: xem `2026-12-26-ngoi-thang-may-huong-dan.md`. Tương tác, bóng người và thang máy không được chồng nhau: đang đi thang thì không tương tác, và bóng đang hiện thì mất khi bắt đầu đi thang.

Trang "Hướng dẫn" có thêm một dòng về phím E. Không nhắc gì tới bóng người.

## 3. Thoáng thấy (4F)

Thứ nhìn thấy từ xa mà tới nơi thì không còn gì.

| Tên | Thấy từ đâu | Thấy gì | Từ đêm |
|---|---|---|---|
| Người bên kia giếng trời | Hành lang tầng 2, 3 | Một bóng đứng ở lan can đối diện, tầng trên | 1 |
| Chạy ngang cuối hành lang | Hành lang tầng 3, 4 | Bóng băng qua góc rẽ, có tiếng chân trần nhỏ dần | 2 |
| Nhìn xuống sân | Lan can tầng 3 đến 5 | Có người đứng giữa sân mưa, ngửa mặt lên | 3 |
| Nhìn lên cầu thang | Hành lang tây tầng 2 đến 4 | Có người ló ra từ mép tường cầu thang tầng trên, đứng nhìn rồi rút vào | 3 |
| Trên sân thượng nhìn từ hẻm | Con hẻm | Một bóng đứng sát tường chắn trên mái | 5 |

**Luật**

- Ca làm quen không có. Mỗi đêm nhiều nhất hai lần, cách nhau ít nhất ba phút, chọn ngẫu nhiên, không lặp lại trong một đêm.
- Chỉ hiện ra khi người chơi đang nhìn chỗ khác, ở cách từ 8 m trở lên.
- Mất khi người chơi tới gần dưới 8 m, hoặc nhìn đi chỗ khác sau khi đã thấy. Bóng chạy thì tự khuất sau góc tường.
- **Giơ điện thoại lên là bóng không còn ở đó**, nên không bao giờ có trong ảnh. Nhờ vậy không lẫn với sai lệch và không phải đổi luật tính điểm. Riêng bóng người ngồi ở phòng bảo vệ đêm 5 là sai lệch, nên vẫn chụp được.
- Tùy chọn có mục "Bóng thoáng qua: Tắt, Bật", mặc định bật.

## 4. Thêm vào menu (5A)

"Giới hạn FPS": Không, 30, 60, 120. "Hiện FPS": Tắt, Bật.

## 5. Cách làm

- `Interactable` (Area3D trên một lớp va chạm riêng) báo câu gợi ý và phát tín hiệu; một tia từ camera chọn vật đang nhìn. `main.gd` chỉ nối tín hiệu.
- `Glimpse` giữ một bóng và luật hiện, mất. `GlimpseDirector` chọn lúc và chỗ. Phần luật là hàm thuần, test được không cần cảnh.
- Hình bóng sinh bằng `tools/propgen`, tiếng sinh bằng `tools/assetgen`, không tải gì.
- Thứ tự: menu FPS, tương tác, rồi thoáng thấy. Mỗi việc Codex viết, Claude review và chạy trong Godot.
