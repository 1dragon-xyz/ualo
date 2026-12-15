# Zalo Lite cho Ubuntu

Ứng dụng Zalo tối giản cho Ubuntu hỗ trợ **2 chế độ linh hoạt**, giúp bạn nhắn tin, nhận thông báo, chụp/dán ảnh và **gọi thoại / gọi video ngay trên Linux** mà không cần bật máy ảo Windows.

## Hai chế độ hoạt động
1. **Chế độ Desktop Gọi Điện (Mặc định — `zalo-lite` hoặc `zalo-lite --desktop`):**
   - Dùng engine `VN-Linux-Family/zalo-for-linux` (`v26.12.10 + ZaDark`) chạy trực tiếp trên **PipeWire / PulseAudio + Opus** (không dùng Wine).
   - Hỗ trợ đầy đủ: **Gọi thoại, Gọi video, bấm "Gọi lại" từ cuộc gọi nhỡ, đổ chuông cuộc gọi đến, chia sẻ màn hình, chế độ tối ZaDark, E2EE, khay hệ thống (`--hidden`), chụp màn hình Wayland (`zcap`) và gõ tiếng Việt `fcitx5`**.
2. **Chế độ Web Siêu Nhẹ (`zalo-lite --web`):**
   - Bọc `chat.zalo.me` bằng **GTK 3 + WebKit2GTK 4.1**, cực nhẹ để chat và làm việc nhanh.
   - Đã chặn các trang `zalo.me/pc` chiếm khung chat và thêm nút **`📞 Gọi điện`** để chuyển nhanh sang chế độ Desktop khi cần gọi.
3. **Chế độ Chrome dự phòng (`zalo-lite --chrome`):** Mở Google Chrome `--app` profile riêng biệt.

*(Lưu ý: Zalo cho phép đăng nhập song song 1 PC + 1 Web + 1 Điện thoại nên hai chế độ không đá nhau.)*

## Phím tắt nhanh (Chế độ Web Siêu Nhẹ)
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
zalo-lite            # Chế độ mặc định (hỗ trợ Gọi Thoại / Video)
zalo-lite --web      # Chế độ Web Siêu Nhẹ (Chỉ Chat)
zalo-lite --chrome   # Chế độ Google Chrome --app dự phòng
zalo-lite --quit     # Thoát ứng dụng đang chạy nền
```
