# Hướng dẫn sử dụng, CLI & Xử lý sự cố — Ualo

Tài liệu tham khảo đầy đủ cho các chế độ chạy, Attention Profiles, phím tắt Web Lite, kiểm tra hệ thống và gỡ cài đặt.

---

## 1. Các chế độ hoạt động

1. **Chế độ Desktop Gọi Điện (`ualo` hoặc `ualo --desktop` — mặc định):**
   - Hỗ trợ gọi thoại, gọi video, bấm "Gọi lại" từ cuộc gọi nhỡ, đổ chuông cuộc gọi đến, chia sẻ màn hình, chế độ tối ZaDark, E2EE, khay hệ thống (`--minimized` / `--hidden`), chụp màn hình Wayland (`zcap`), và gõ tiếng Việt `fcitx5`.
2. **Chế độ Web Siêu Nhẹ (`ualo --web`):**
   - Bọc `chat.zalo.me` bằng **GTK 3 + WebKit2GTK 4.1**, tối ưu cho chat nhanh và tiết kiệm tài nguyên.
   - Chặn chuyển hướng ngoài `ALLOWED_ZALO_DOMAINS`, chặn trang `zalo.me/pc` chiếm khung chat, bắt liên kết `zalo://` và có nút **`📞 Gọi điện`** để chuyển nhanh sang chế độ Desktop.
   - *(Zalo cho phép đăng nhập song song 1 PC + 1 Web + 1 Điện thoại.)*
3. **Chế độ Chrome dự phòng (`ualo --chrome`):**
   - Mở Google Chrome `--app` trong profile cô lập riêng tại `~/.local/share/ualo/chrome-profile`.

---

## 2. Điều phối Tập trung (Attention Profiles)

Điều chỉnh qua menu **Khay hệ thống (Tray)**, giao diện **`ualo --settings`**, hoặc CLI:

- **⚡ Tương tác nhanh (`active`):** Gộp tin liên tiếp theo từng người (`10s`), giãn âm thanh (`8s`), cuộc gọi đến nổi cửa sổ nghe máy ngay.
- **🌿 Cân bằng (`calm` — mặc định):** Gộp tin theo từng người (`15s`), giãn âm thanh (`15s`), chỉ nháy taskbar cho tin VIP/Khẩn; cuộc gọi đến hiện banner & popup **không cướp phím đang gõ**.
- **🔕 Tập trung sâu (`deep_focus`) & Tạm yên lặng (`--snooze`):** Im lặng hoàn toàn; gom 1 thẻ / 1 hội thoại trong **Ubuntu Notification Center** (nhấn vào thẻ để nhảy thẳng vào đúng hội thoại) và gửi **Tóm tắt giờ nghỉ** theo khung giờ tùy chỉnh (`11:30, 15:00, 17:30`).
- **Breakthrough (vượt chặn khẩn cấp):**
  - Liên hệ / Nhóm **VIP** (khớp không phân biệt dấu tiếng Việt; thêm nhanh từ người gửi / cuộc gọi gần đây qua **`+ Gần đây`** trong `ualo --settings`)
  - **Từ khóa khẩn** (`gấp, khẩn, urgent, asap, gọi ngay` — tùy chỉnh được)
  - **Cuộc gọi lặp lại** (gọi lại 2 lần trong vòng 3 phút)

---

## 3. Toàn bộ lệnh CLI

```bash
./install.sh            # Cài đặt / cập nhật Ualo (không cần sudo; tự chuyển dữ liệu bản cũ)
ualo                    # Chế độ mặc định (Desktop Gọi Điện + Chat)
ualo --web              # Chế độ Web Siêu Nhẹ (Chỉ Chat)
ualo --chrome           # Chế độ Google Chrome --app dự phòng
ualo --minimized        # Khởi động ẩn vào khay hệ thống (alias: --hidden)
ualo --settings         # Mở Cài đặt Tập trung, VIP, từ khóa & giờ nghỉ
ualo --mode calm        # Đổi nhanh chế độ: active | calm | deep_focus
ualo --snooze 30        # Tạm yên lặng 30 phút (0 để hủy)
ualo --self-test        # Kiểm tra WebKit2GTK + Tray + Settings (kỳ vọng SELF_TEST_OK)
ualo --version          # Xem phiên bản Ualo
ualo --quit             # Thoát sạch ứng dụng và scope đang chạy nền
./uninstall.sh          # Gỡ launcher/CLI/icon (giữ nguyên dữ liệu đăng nhập)
./uninstall.sh --purge  # Gỡ thêm ~/.config/ualo, ~/.local/share/ualo, ~/.local/state/ualo, ~/.cache/ualo
```

---

## 4. Phím tắt (Chế độ Web Siêu Nhẹ `ualo --web`)

| Phím tắt | Chức năng |
| :--- | :--- |
| `Ctrl+Shift+M` | Bật / tắt chế độ **Focus** (ẩn thanh tab trái) |
| `Ctrl+Shift+D` | Chuyển đổi giao diện **Dark / Light** |
| `Ctrl+V` | Dán ảnh chụp màn hình từ clipboard vào ô chat |
| `Ctrl+R` / `F5` | Tải lại trang Zalo |
| `Ctrl++` / `Ctrl+-` / `Ctrl+0` | Phóng to / Thu nhỏ / Đặt lại tỷ lệ 100% |
| `Ctrl+W` (hoặc nút `X`) | Ẩn xuống khay hệ thống (vẫn chạy nền) |
| `Ctrl+Q` | Thoát hoàn toàn ứng dụng |

---

## 5. Kiểm tra & Xử lý sự cố

- **Kiểm tra nhanh môi trường:** chạy `ualo --self-test` — kỳ vọng `SELF_TEST_OK ... desktop_engine_installed=True`.
- **Debug âm thanh / cuộc gọi:** kiểm tra log cục bộ tại `~/.config/ZaloData/call.log`.
- **Gọi Video:** cần thiết bị camera V4L2/PipeWire (`/dev/video*`). Nếu máy không gắn webcam, gọi thoại 2 chiều vẫn hoạt động bình thường.
- **Đăng xuất hoàn toàn khi gỡ bỏ:** `./uninstall.sh --purge` cố tình giữ nguyên `~/.config/ZaloData` để không làm mất phiên đăng nhập ngoài ý muốn; xóa thư mục này thủ công nếu bạn muốn đăng xuất sạch.
- **Báo lỗi:** mở issue tại [GitHub Issues](https://github.com/1dragon-xyz/ualo/issues) kèm kết quả `ualo --self-test` (không đính kèm `~/.config/ZaloData/` hay dữ liệu phiên cá nhân).
