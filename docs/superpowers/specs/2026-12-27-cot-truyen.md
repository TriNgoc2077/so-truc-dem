# Cốt truyện và các tờ giấy

Ngày: 2026-12-27. Trạng thái: người chơi đã duyệt cốt truyện và chỗ đặt.

## 1. Cốt truyện

Ai bị quên thì khu nhà giữ người đó, lần nào cũng lúc 3 giờ 40 sáng. Trước mỗi lần, đồ vật bị đổi. Thứ gì được chụp và ghi vào sổ trực thì khu nhà không lấy được.

- **Văn Toàn**, chồng sắp cưới của cô Hạnh (303). Đêm trước lễ cưới 12.12.1998, Toàn vào thang máy, bấm nút số 6 không có thật. Sáng ra không ai nhớ anh, trừ Hạnh và cụ Tư. Xe phủ bạt ở ô số 7 là của anh.
- **Cụ Tư** (203) thấy Toàn vào thang. **Vợ cụ** tin cụ, đi tìm Toàn, mất ngày 17 tháng 3; dấu tay trong bồn nước là của bà. Cụ dọn cơm hai người để khỏi quên.
- **Bé Na** (403) hay chơi với chú Bảy. Đêm chú ngủ quên không ghi sổ, em biến mất.
- **Chú Bảy** (503) chụp cả khu nhà để tìm Na, tới đêm thứ năm thì sổ dừng giữa dòng. Ghi chú "Bảy" mỗi đêm là của người đã bị giữ lại.
- **Cáo phó** để trống tên: báo trước người tiếp theo, là người trực, tức người chơi.
- **Bóng không đầu**: người đã bị quên, không còn ai nhớ mặt.

## 2. Cách đọc trong game

- Chữ của các tờ giấy nằm trong `data/papers.json`: id, night, place (`ban_truc`, `hop_thu`, `203`, `303`, `403`, `503`), title, text. Chữ đúng như mục 3.
- **Bàn trực:** một tờ giấy cũ đặt riêng trên bàn, không che đèn, sổ, ghi chú. Nhìn thẳng vào thì `E: đọc trang sổ cũ`; nhìn chỗ khác vẫn là `E: mở sổ trực`.
- **Hộp thư:** dãy hộp thư ở hành lang bắc tầng trệt, `E: xem hộp thư`. Không đụng khoảng tường và ô của kết thúc Ở lại.
- **Căn 203, 303, 403, 503:** tờ giấy có hình trong cảnh, đặt ở chỗ hợp lý, `E: đọc giấy`. 503 dùng quyển sổ đang mở: giữ nét bút đang có, thêm chữ đọc được. Không đụng đồ thuộc sai lệch, không lọt vào ảnh đối chiếu nếu tránh được.
- Bàn trực và hộp thư: có mọi tờ từ đêm 1 tới đêm đang chơi. Bấm E hiện tờ cũ nhất chưa đọc; đọc hết rồi thì hiện tờ mới nhất. Tờ trong căn hộ có từ lúc căn đó mở. Ca làm quen chưa có tờ nào, vật giấy trên bàn trực ẩn đi, hộp thư không có gợi ý.
- Còn tờ chưa đọc ở bàn trực hay hộp thư thì có dấu hiệu nhìn thấy được trong cảnh (mép giấy trắng thò ra ở hộp thư), không có chữ hay mũi tên nổi.
- Lần đầu đọc một tờ thì hiện dòng "Đã cất vào mục Giấy tờ (Tab)."
- **Sổ trực có thêm mục "Giấy tờ"** cạnh các mục hiện có: danh sách tờ đã đọc theo thứ tự đêm, chọn thì đọc lại; tờ chưa có thì không hiện, chỉ hiện "Đã tìm được n trên 14 tờ". Dùng được bằng chuột và phím.
- Tờ đã đọc lưu trong file lưu ngay khi đọc, thêm một mục tùy chọn: file lưu cũ thiếu mục này vẫn đọc được, số đêm và độ lấn không đổi khi lưu giữa đêm. Ca mới thì xóa.
- Chữ to, dễ đọc như giấy đang có, vừa một màn hình ở 1280×720, không cuộn. Tên tờ ở trên.
- Trang Hướng dẫn thêm: "Đọc giấy trên bàn trực, trong hộp thư và trong các căn để biết chuyện gì đã xảy ra. Đọc lại ở mục Giấy tờ trong sổ."
- Ghi chú đêm 1 nối thêm câu: "Có trang sổ cũ trên bàn, đọc đi. Hộp thư ở tầng trệt cũng nên ngó." đặt trước chữ ký "Bảy."
- Giấy chỉ kể chuyện, không chỉ ra điểm lạ nào cần chụp.

## 3. Chữ

### ban_1 (đêm 1, ban_truc) "Trang sổ cũ: luật trực"
Ai nhận ca này thì nhớ giùm tôi mấy điều.
Nhà này hay đổi đồ. Đổi đồ là sắp có chuyện.
Thấy cái gì khác thì chụp, rồi ghi vào sổ. Thứ gì đã ghi thì nó không lấy được.
Nó chỉ lấy thứ không ai để ý. Người cũng vậy.
Bảy.

### thu_1 (đêm 1, hop_thu) "Đơn của cụ Tư, căn 203"
Kính gửi ban quản lý,
Đêm 11 tháng 12 năm 1998, tôi thấy cậu Toàn, chồng sắp cưới của cô Hạnh, bước vào thang máy. Cậu ấy bấm số 6. Nhà mình chỉ có năm tầng.
Cửa đóng lại, rồi không ai thấy cậu ấy nữa. Sáng ra hỏi, cả nhà đều nói không có ai tên Toàn.
Tôi già nhưng chưa lẫn. Xe của cậu ấy còn ở ô số 7.
(Bút đỏ bên lề: Không có người này. Không giải quyết.)

### can_203 (đêm 1, 203) "Giấy dưới đĩa, căn 203"
Bà nó à,
Cả nhà này có mình bà tin tôi. Bà nói để bà đi tìm cậu Toàn, chắc cậu ấy còn quanh đây.
Bà đi lúc hơn ba giờ sáng ngày 17 tháng 3. Tới giờ tôi vẫn nghe nước trong bồn trên mái có tiếng đập.
Tôi dọn cơm hai người. Ngày nào còn dọn thì ngày đó tôi còn nhớ mặt bà.

### ban_2 (đêm 2, ban_truc) "Trang sổ cũ: 3 giờ 40"
Tôi lật hết sổ cũ. Ba lần có người mất ở nhà này.
Cậu Toàn, 303. Bà Tư, 203. Bé Na, 403.
Cả ba lần đều lúc 3 giờ 40 sáng. Hôm trước đó, bảng tin đều có một tờ cáo phó để trống tên.
Tờ đó không phải báo người đã mất. Nó báo người sắp mất.

### thu_2 (đêm 2, hop_thu) "Thư trả lại, căn 303"
Anh Toàn,
Em gửi thư này về nhà ba mẹ anh ở quê. Mai là tròn một tháng rồi.
Áo cưới em còn cái lai chưa lên xong. Anh về thử áo sơ mi rồi em ráp tay.
Người ta nói em tự nghĩ ra anh. Vậy chiếc xe dưới ô số 7 là của ai?
Hạnh.
(Dấu bưu điện: Trả lại người gửi. Địa chỉ không có ai tên này.)

### can_303 (đêm 2, 303) "Sổ tay của cô Hạnh"
11 tháng 12. Anh Toàn nói xuống lấy bó hoa để quên trên xe, đi năm phút.
12 tháng 12. Không ai tới. Má hỏi em may áo cưới cho khách nào.
13 tháng 12. Trong hình chụp chung, chỗ anh đứng chỉ còn bức tường.
Em không gửi thiệp nữa. Chỉ có cụ Tư còn nhớ anh, em để tấm của cụ lên trên cùng.
Hôm nay em cố nhớ mặt anh mà không ra.

### ban_3 (đêm 3, ban_truc) "Trang sổ cũ: lỗi của tôi"
Đêm đó tôi mệt quá nên ngủ quên trên ghế này. Tivi phòng 403 đổi hình mà tôi không ghi.
Tỉnh dậy là 3 giờ 45. Cửa 403 mở, hai cái ghế nhỏ còn quay vào nhau.
Bé Na sợ tối nên hay ngồi chờ tôi đi tuần ngang qua. Đêm đó tôi không đi.
Trang sổ ngày đó để trống. Lỗi này của tôi.

### thu_3 (đêm 3, hop_thu) "Giấy của trường"
Kính gửi phụ huynh em Na, căn 403,
Em Na nghỉ học đã hai tuần không phép. Nhà trường gọi nhiều lần không được.
Khi cô chủ nhiệm hỏi thì các bạn trong lớp đều nói lớp không có ai tên Na. Trong sổ điểm, dòng của em cũng đang mờ dần.
Mong gia đình liên lạc sớm, trước khi nhà trường phải gạch tên em.

### can_403 (đêm 3, 403) "Vở tập viết của Na"
Đề bài: Em hãy tả một người mà em quý.
Em quý chú Bảy bảo vệ. Ba mẹ em làm ca đêm nên chú hay lên coi tivi với em. Chú đo cho em, em cao 1 mét 12.
Chú dặn nếu có ai đứng ngoài hành lang thì đừng mở cửa.
Nhưng người đó không có mặt nên em không biết là ai. Người đó biết tên em.

### ban_4 (đêm 4, ban_truc) "Trang sổ cũ: gửi người trực sau"
Tôi nhận ca lại để tìm Na. Tôi chụp hết cả nhà, dán kín phòng tôi trên tầng 5. Cứ vào coi.
Mấy cái bóng cậu thấy là người bị quên. Không ai nhớ mặt thì họ không còn mặt. Có người không còn cả cái đầu.
Họ chạy theo vì muốn được nhìn thấy. Nhìn họ rồi thì họ đi.
Người trực cũng nằm trong số nó muốn lấy. Đừng bỏ sót.
Bảy.

### thu_4 (đêm 4, hop_thu) "Thư nhà gửi chú Bảy"
Anh Bảy,
Sao lâu quá anh không về? Tháng trước em gọi lên, người ta nói phòng bảo vệ bỏ trống từ lâu rồi, không có ai tên Bảy.
Mà đêm nào em cũng nhận được tin nhắn của anh, lúc 3 giờ 40, chỉ có một câu: "Đêm nay yên."
Anh còn ở đó thì về nhà đi.
Em Tám.

### can_503 (đêm 4, 503) "Sổ trực của chú Bảy"
Đêm 1. Ghi đủ. Nghe tiếng con nít cười trên trần tầng 4.
Đêm 2. Ghi đủ. Cáo phó lại treo lên, để trống tên.
Đêm 3. Sót hai chỗ. Đèn mờ đi.
Đêm 4. Sót nhiều. Soi gương thấy mặt mình nhòe.
Đêm 5. Na đứng ngoài cửa kính, vẫy tôi. Tôi biết không phải nó, nhưng lỡ đâu. Tôi ra mở cửa, bây giờ là 3 giờ 4

### ban_5 (đêm 5, ban_truc) "Cáo phó"
CÁO PHÓ
Khu nhà đau đớn báo tin người trực ca đêm của chúng tôi là
B_o v_ c_ đ_m
đã mất lúc 3 giờ 40 sáng ngày mai.
(Chữ ở chỗ tên còn ướt, đang hiện ra từng nét. Nét chữ giống của bạn.)

### thu_5 (đêm 5, hop_thu) "Thư gửi bảo vệ ca đêm"
Gửi bảo vệ ca đêm,
Tôi không viết được tên cậu, vì nó đang làm cho tôi quên.
Ghi chú cậu nhận mỗi đêm là tôi viết, hay cậu viết, tôi cũng không chắc nữa. Tôi ở trong này lâu rồi.
Đêm nay chụp cho đủ. Sáng ra cổng mở thì đi luôn, đừng quay lại nhìn phòng bảo vệ.
Gặp ai hỏi thì kể giùm: Toàn, bà Tư, Na, Bảy.

## 4. Màn hình cuối

Dưới dòng thắng hay thua của spec `2026-12-27-thang-may-that-va-rung-ron.md`:

- **Thắng:** "Bạn mang cuốn sổ ra khỏi cổng. Trong đó có tên Toàn, bà Tư, Na và Bảy. Còn người nhớ thì khu nhà không giữ họ được nữa."
- **Thua:** "Tờ cáo phó đã có tên. Sáng mai sẽ không ai nhớ khu nhà từng có một người trực đêm như bạn. Tối mai, có người mới tới nhận ca."

Đoạn phim thua, phần chữ trên nền đen đổi thành: `Cáo phó đã điền tên.` / `Người trực ca đêm: bạn.` / `3 giờ 40 sáng.`
