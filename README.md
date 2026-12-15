# Zalo Lite cho Ubuntu

Ứng dụng desktop tối giản (lightweight) chạy **Zalo chính chủ** (`https://chat.zalo.me`) trên Ubuntu bằng **GTK 3 + WebKit2GTK 4.1**, tích hợp khay hệ thống (System Tray), thông báo native, gõ tiếng Việt (`fcitx5`), và dán ảnh chụp màn hình (`Ctrl+V`).

## Điểm nổi bật
- **An toàn tài khoản (0% rủi ro khóa nick):** Sử dụng trực tiếp nền tảng web chính chủ `chat.zalo.me`, không dùng API giả lập không chính thức (`zca-js`).
- **Gọn nhẹ trên Ubuntu (~560 MB PSS thực tế):** Tận dụng WebKit2GTK có sẵn trên Ubuntu thay vì Electron hoặc máy ảo Windows nhiều GB RAM.
- **Thu gọn vào System Tray:** Bấm nút `X` hoặc `Ctrl+W` sẽ thu nhỏ xuống khay hệ thống để tiếp tục nhận tin nhắn; chấm đỏ và số tin chưa đọc hiển thị ngay trên icon tray.
- **Chế độ Focus (`Ctrl+Shift+M`):** Ẩn thanh công cụ xanh ngoài cùng bên trái để tối đa không gian chat khi chia đôi màn hình.
- **Dán ảnh chụp màn hình (`Ctrl+V`):** Hỗ trợ dán trực tiếp ảnh PNG từ clipboard (PrintScreen / GNOME Screenshot) vào khung chat.
- **Chế độ Chrome dự phòng (`zalo-lite --chrome`):** Mở bằng Google Chrome `--app` profile riêng cho các phiên gọi video hoặc chia sẻ màn hình nặng.

## Phím tắt nhanh
| Phím tắt | Chức năng |
| :--- | :--- |
| `Ctrl+Shift+M` | Bật / tắt chế độ **Focus** (ẩn thanh tab trái) |
| `Ctrl+Shift+D` | Chuyển đổi giao diện **Dark / Light** |
| `Ctrl+V` | Dán ảnh chụp màn hình từ clipboard vào ô chat |
| `Ctrl+R` / `F5` | Tải lại trang Zalo |
| `Ctrl++` / `Ctrl+-` / `Ctrl+0` | Phóng to / Thu nhỏ / Đặt lại tỷ lệ 100% |
| `Ctrl+W` (hoặc nút `X`) | Ẩn xuống khay hệ thống (vẫn chạy nền) |
| `Ctrl+Q` | Thoát hoàn toàn ứng dụng |

## Cài đặt & Khởi chạy
```bash
./install.sh
zalo-lite          # Khởi chạy ứng dụng native
zalo-lite --chrome # Chế độ Google Chrome --app dự phòng
zalo-lite --quit   # Thoát ứng dụng đang chạy nền
```
