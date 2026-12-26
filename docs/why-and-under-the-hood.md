# So sánh giải pháp & Chi tiết kỹ thuật — Ualo

Tài liệu này dành cho người dùng muốn xem bảng so sánh đầy đủ với các giải pháp chạy Zalo khác trên Linux và danh sách các bản vá runtime mà `./install.sh` áp dụng.

---

## 1. So sánh với các giải pháp khác trên Ubuntu

| Tiêu chí | **Ualo** | Máy ảo Windows | Wine / Bottles | Trình duyệt Web thường | Bot / API không chính thức (`zca-js`) | AppImage thô đơn lẻ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Gọi thoại / Video & Gọi lại** | Có (native PipeWire + Opus) | Có | Hay lỗi âm thanh / mic | Bị VNG khóa trên Web | Không / dễ lỗi | Có |
| **RAM sử dụng** | **~380–560 MB** | 4–8 GB+ | 1.5–2.5 GB | ~400–800 MB theo tab | Nhẹ nhưng thiếu UI chuẩn | ~380 MB |
| **Ubuntu Wayland & tiếng Việt `fcitx5`** | Sẵn sàng | Không | Cấu hình phức tạp | Tùy trình duyệt | Không | Tự cấu hình flags/launcher |
| **An toàn tài khoản** | **Luồng Zalo gốc** | An toàn | An toàn | An toàn | Rủi ro khóa SĐT/tài khoản | An toàn |
| **Dual-Mode (Gọi + Web Lite)** | **3 chế độ / 1 lệnh `ualo`** | Không | Không | Chỉ Web | Không | Chỉ 1 chế độ |
| **An toàn hệ thống & nhận diện** | Icon **Ualo** riêng (4 biến thể), `SHA-256`, `0700`/`0600`, không `sudo` | Nặng | Phức tạp | Dễ lẫn tab | Rủi ro bảo mật cao | Thiếu MIME/Dock/bản vá |

---

## 2. Các bản vá Desktop mà `./install.sh` áp dụng

Khi cài đặt, `./install.sh` tải `VN-Linux-Family/zalo-for-linux` (`v26.12.10 + ZaDark`, `BSD 3-Clause`), xác thực đúng `SHA-256`, giải nén vào `~/.local/share/ualo/desktop/appdir`, và áp dụng bộ vá idempotent:

1. **Vá hộp đen trên Wayland:** Vô hiệu hóa cửa sổ thông báo phụ `znotification.html` (vốn dành cho Windows cũ, gây hộp đen rỗng trên Ubuntu Wayland) và chuẩn hóa điều hướng cửa sổ chính.
2. **Ổn định cuộc gọi đi `zcall`:** Nâng thời gian chờ thiết lập cuộc gọi đi từ `15s` lên `45s`, chuẩn hóa cổng P2P sang số nguyên, và bỏ cảnh báo giả `"Kết nối không ổn định"` khi đang đổ chuông (`build/plugins/zcall/ui/call.js`).
3. **Phục hồi tray icon GNOME:** Kết hợp `powerMonitor` (`unlock-screen`/`resume`), D-Bus `StatusNotifierWatcher` watchdog (phân biệt lỗi mất watcher thực sự với timeout tạm thời), và re-probe đồng bộ trong `tray-host`.
4. **Autostart & thoát sạch:** Định tuyến "Khởi động cùng hệ thống" qua `~/.local/bin/ualo --hidden` (giữ tương thích Ubuntu 24.04 AppArmor) và dọn sạch `app-ualo-*.scope` khi chạy `ualo --quit`.
5. **Attention Profiles & nhận diện riêng:** Thay 9 icon tray/badge/window sang bộ icon quang học **Ualo** (`Luminous Teal` `#14B8A6 -> #0F766E -> #115E59` + viền `#2DD4BF`, rõ nét trên cả nền tối Yaru lẫn nền sáng) và gắn cầu nối thông báo cho Ubuntu Notification Center.
6. **Cuộc gọi đến im lặng vẫn nghe máy được & VIP alias (`patch-v11`):** Giữ cuộc gọi đến ở chế độ `calm`/`deep_focus` luôn trả lời được mà không cướp phím đang gõ, đồng thời đánh giá lại quyền vượt chặn VIP (cả ở chế độ `calm` lẫn `deep_focus`) khi Zalo đổi từ alias sang tên thật.

---

## 3. Bảo mật & Quyền riêng tư

- **Quyền riêng tư (Zero Remote Telemetry):** xem [PRIVACY.md](../PRIVACY.md).
- **Mô hình bảo mật (`Tier: S1`), giới hạn `--no-sandbox` & báo cáo lỗ hổng:** xem [SECURITY.md](../SECURITY.md).
- **Giấy phép:** [LICENSE](../LICENSE) (`MIT` cho toàn bộ mã nguồn Ualo; `BSD 3-Clause` cho engine Desktop tải riêng khi cài đặt).
