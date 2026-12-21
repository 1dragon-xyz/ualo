# UZalo — Zalo cho Ubuntu

**UZalo** (**U** trong **Ubuntu**) là ứng dụng khách desktop cho Zalo được tối ưu riêng cho Ubuntu (Wayland/X11), kết hợp **chế độ gọi điện native** và **chế độ Web siêu nhẹ** trong một bộ cài đặt gọn sạch, không cần bật máy ảo Windows.

## Tại sao nên dùng UZalo? (Điểm mạnh & So sánh)

| Tiêu chí | **UZalo** | Máy ảo Windows | Wine / Bottles | Trình duyệt Web thường | Bot / Thư viện không chính thức (`zca-js`) | AppImage thô đơn lẻ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Gọi thoại / Video & Gọi lại** | Có (native PipeWire + Opus) | Có | Hay lỗi âm thanh / mic | Bị VNG khóa trên Web | Không / dễ lỗi | Có |
| **RAM sử dụng** | **~380–560 MB** | 4–8 GB+ | 1.5–2.5 GB | ~400–800 MB theo tab | Nhẹ nhưng thiếu UI chuẩn | ~380 MB |
| **Thuần Ubuntu Wayland & tiếng Việt `fcitx5`** | Có sẵn | Không | Cấu hình phức tạp | Tùy trình duyệt | Không | Cần tự cấu hình flags/launcher |
| **An toàn tài khoản** | **100% luồng chính chủ** (Desktop/Web) | An toàn | An toàn | An toàn | Rủi ro khóa SĐT/tài khoản | An toàn |
| **Dual-Mode linh hoạt (Gọi điện + Web Siêu Nhẹ)** | **Có** (3 chế độ trong 1 lệnh `uzalo`) | Không | Không | Chỉ Web | Không | Chỉ 1 chế độ |
| **Nhận diện & An toàn hệ thống** | Icon/Brand **UZalo** riêng, xác thực SHA-256, quyền `0700`/`0600`, không cần `sudo` | Cài đặt cồng kềnh | Phức tạp | Dễ lẫn tab | Rủi ro bảo mật cao | Dễ trùng brand, thiếu MIME/menu Dock |

### 6 điểm mạnh cốt lõi của UZalo
1. **Dual-Mode linh hoạt trong 1 ứng dụng:** Mặc định dùng engine Desktop hỗ trợ gọi thoại/video/chia sẻ màn hình, đồng thời có sẵn chế độ **Web Siêu Nhẹ (`uzalo --web`)** bọc bằng GTK 3 + WebKit2GTK 4.1 (chặn banner mời tải Zalo PC, tự bắt link `zalo://` và có nút chuyển nhanh sang gọi điện) + **Chrome `--app` dự phòng (`uzalo --chrome`)**. *(Zalo cho phép đăng nhập song song 1 PC + 1 Web + 1 Điện thoại.)*
2. **Tối ưu thuần cho Ubuntu hiện đại:** Chạy trực tiếp trên **Wayland + PipeWire/PulseAudio + Opus + gõ tiếng Việt `fcitx5`**, chụp màn hình Wayland (`zcap`), dán ảnh trực tiếp từ clipboard (`Ctrl+V` ở chế độ Web), và giao diện tối ZaDark / Dark-Light.
3. **Nhẹ gấp nhiều lần máy ảo Windows:** Tiêu tốn khoảng **~380–560 MB RAM** thay vì phải khởi động cả hệ điều hành Windows tốn 4–8 GB RAM.
4. **An toàn tài khoản & bảo mật dữ liệu:** Chỉ chạy giao thức/giao diện chính chủ (không giả lập API trái điều khoản), kiểm tra **SHA-256** khi tải AppImage, cô lập cấu hình/cache với quyền riêng tư `0700`/`0600`, và làm sạch tên file tải về tránh path traversal.
5. **Nhận diện tối giản, hòa hợp trên Ubuntu:** Biểu tượng **UZ** tông xám đá than (`#475569 -> #0F172A`) kết hợp điểm nhấn ngọc (`#0D9488`) hài hòa với nền sáng/tối của Zalo mà không trùng lặp logo xanh của Zalo, tích hợp sẵn menu chuột phải trên Dock và System Tray.
6. **Cài đặt sạch trong thư mục người dùng:** Cài đặt và gỡ bỏ gọn gàng dưới `~/.local` và `~/.config` — **không cần quyền `sudo`**.

## Các chế độ hoạt động & Tinh chỉnh Desktop sẵn có
1. **Chế độ Desktop Gọi Điện (Mặc định — `uzalo` hoặc `uzalo --desktop`):**
   - Dùng engine `VN-Linux-Family/zalo-for-linux` (`v26.12.10 + ZaDark`) chạy trực tiếp trên **PipeWire / PulseAudio + Opus** (không dùng Wine).
   - Hỗ trợ: **Gọi thoại, Gọi video, bấm "Gọi lại" từ cuộc gọi nhỡ, đổ chuông cuộc gọi đến, chia sẻ màn hình, chế độ tối ZaDark, E2EE, khay hệ thống (`--minimized` / `--hidden`), chụp màn hình Wayland (`zcap`) và gõ tiếng Việt `fcitx5`**.
   - **Tối ưu đóng gói khi cài đặt (`./install.sh`):** Tự giải nén AppImage vào `~/.local/share/uzalo/desktop/appdir` (sau khi khớp SHA-256), thay thế toàn bộ 9 icon tray/badge/window sang bộ icon **UZalo**, áp dụng bản vá idempotent cho `build/plugins/zcall/ui/call.js` để không hiện cảnh báo giả `"Kết nối không ổn định"` khi đang đổ chuông, tự phục hồi tray icon sau khi GNOME mở khóa màn hình (`powerMonitor` + D-Bus `StatusNotifierWatcher` watchdog), vô hiệu hóa cửa sổ thông báo phụ `znotification.html` (vốn chỉ dùng cho Windows cũ, gây lỗi hộp đen rỗng trên Wayland), nâng thời gian chờ thiết lập cuộc gọi đi `zcall` trước khi đổ chuông từ `15s` lên `45s` kèm chuẩn hóa cổng P2P số nguyên (tránh tự ngắt sớm và báo nhầm `"Bạn đã hủy"`), và dọn sạch các scope `app-uzalo-*.scope` khi thoát bằng `uzalo --quit`.
2. **Chế độ Web Siêu Nhẹ (`uzalo --web`):**
   - Bọc `chat.zalo.me` bằng **GTK 3 + WebKit2GTK 4.1**, cực nhẹ để chat và làm việc nhanh.
   - Đã chặn các trang `zalo.me/pc` chiếm khung chat, bắt hộp thoại gọi điện trên Web và thêm nút **`📞 Gọi điện`** để mở nhanh chế độ Desktop.
3. **Chế độ Chrome dự phòng (`uzalo --chrome`):** Mở Google Chrome `--app` với profile riêng biệt.

## Điều phối Tập trung & Chống làm phiền (Attention Profiles)
UZalo tôn trọng sự chú ý của bạn trên cả chế độ **Desktop** lẫn **Web** thông qua menu **Khay hệ thống (Tray)**, **Ubuntu Notification Center** (thẻ thông báo giữ nguyên theo từng hội thoại — bấm trực tiếp vào thông báo để nhảy thẳng vào đúng thread), cửa sổ **Cài đặt Tập trung (`uzalo --settings`)**, hoặc dòng lệnh:
* **⚡ Tương tác nhanh (`active`):** Phù hợp người thường xuyên trao đổi (Sales / CS) — gộp nhiều tin liên tiếp theo từng người (mặc định `10s`), giãn âm thanh `8s`, cuộc gọi đến nổi cửa sổ nghe máy ngay.
* **🌿 Cân bằng (`calm` — mặc định):** Gộp tin theo từng người (`15s`), giãn âm `15s`, chỉ nháy taskbar cho tin VIP/Khẩn; cuộc gọi đến hiện banner & popup **không cướp phím đang gõ** (dễ phớt lờ hoặc bấm nghe ngay).
* **🔕 Tập trung sâu (`deep_focus`) & Tạm yên lặng (`--snooze`):** Hoàn toàn im lặng không bật pop-up/âm thanh để làm việc sâu; mọi tin nhắn/cuộc gọi nhỡ được gom gọn (1 thẻ / 1 hội thoại) trực tiếp trong **Ubuntu Notification Center** (chế độ im lặng, nhấn vào để mở thẳng đúng hội thoại) và gửi **Tóm tắt giờ nghỉ** theo khung giờ bạn chọn (`11:30, 15:00, 17:30`). Vẫn hỗ trợ **Breakthrough** cho:
  * **Liên hệ / Nhóm VIP** (khớp không phân biệt dấu tiếng Việt)
  * **Từ khóa khẩn** (`gấp, khẩn, urgent, asap, gọi ngay` — tùy chỉnh được)
  * **Cuộc gọi lặp lại** (gọi lại 2 lần trong vòng 3 phút)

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

## Cài đặt, Khởi chạy & Gỡ bỏ
```bash
./install.sh          # Cài đặt / cập nhật UZalo (không cần sudo)
uzalo                 # Chế độ mặc định (hỗ trợ Gọi Thoại / Video)
uzalo --web           # Chế độ Web Siêu Nhẹ (Chỉ Chat)
uzalo --chrome        # Chế độ Google Chrome --app dự phòng
uzalo --settings      # Mở Cài đặt Tập trung, VIP, từ khóa & giờ nghỉ
uzalo --mode calm     # Đổi nhanh chế độ: active | calm | deep_focus
uzalo --snooze 30     # Tạm yên lặng 30 phút (0 để hủy)
uzalo --version       # Xem phiên bản UZalo
uzalo --quit          # Thoát sạch ứng dụng và scope đang chạy nền
./uninstall.sh        # Gỡ launcher/CLI (giữ nguyên dữ liệu đăng nhập)
./uninstall.sh --purge # Gỡ thêm ~/.config/uzalo, ~/.local/share/uzalo, ~/.cache/uzalo
```

## Dogfooding & Kiểm tra nhanh
* **Kiểm tra hệ thống WebView + Tray + Settings:** chạy `uzalo --self-test` (kỳ vọng `SELF_TEST_OK ... desktop_engine_installed=True`).
* **Kiểm tra log cuộc gọi (khi debug audio/mạng):** xem `~/.config/ZaloData/call.log`.
* **Lưu ý khi gọi Video:** cần máy có thiết bị camera V4L2/PipeWire (`/dev/video*`); nếu máy bàn không gắn webcam thì gọi thoại 2 chiều vẫn hoạt động bình thường.

## Giấy phép, Quyền riêng tư & Miễn trừ trách nhiệm
* Mã nguồn shell, installer, bộ vá và icon của **UZalo** trong repository này được phát hành theo giấy phép **MIT** (xem [LICENSE](./LICENSE)).
* **Quyền riêng tư:** Không telemetry, không thu thập dữ liệu, lưu cấu hình cục bộ quyền `0700`/`0600` (xem [PRIVACY.md](./PRIVACY.md)).
* Engine Desktop (`Zalo.AppImage`) không đóng gói trong repository này mà được tải trực tiếp tại bước `./install.sh` kèm xác thực **SHA-256** từ dự án mã nguồn mở [`VN-Linux-Family/zalo-for-linux`](https://github.com/VN-Linux-Family/zalo-for-linux) (giấy phép **BSD 3-Clause**).
* **Miễn trừ:** **UZalo** là dự án độc lập không chính thức và không liên kết với, không được xác nhận bởi, hay tài trợ bởi Zalo hoặc Tập đoàn VNG. Mọi thương hiệu thuộc về chủ sở hữu tương ứng.
