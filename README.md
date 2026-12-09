# Clash of Clans — ID & Asset Archive

Kho dữ liệu độc lập dành cho việc tra cứu ID và tích hợp tài nguyên Clash of Clans vào COC-LIO hoặc ứng dụng khác. Kho được thiết kế theo kiểu thư viện cộng đồng: dữ liệu có phiên bản, tài nguyên được lưu thành tệp thật, có manifest, ánh xạ ID, công cụ kiểm tra và hướng dẫn sử dụng.

> **Bắt buộc đọc trước khi tiếp tục dự án:** [PROJECT-REQUIREMENTS.md](PROJECT-REQUIREMENTS.md). Tài liệu này lưu các yêu cầu đã được chốt qua nhiều cuộc trò chuyện, bao gồm nguồn ID chỉ từ APK chủ dự án cung cấp, không trộn ID cộng đồng, và phạm vi đích gồm cả tài nguyên 2D + 3D cùng các dependency cần thiết. Một quyết định tạm gác 3D do dung lượng không có nghĩa là loại 3D khỏi phạm vi cuối cùng.

**Nguồn catalog chính:** APK Clash of Clans do chủ dự án cung cấp. Không trộn ID từ Wiki, Fandom, kho cộng đồng hoặc private server vào catalog APK chính.

> Đây là dự án độc lập, không phải sản phẩm, dịch vụ hoặc kho lưu trữ được Supercell chứng thực. Ảnh, mô hình, âm thanh và dữ liệu game có thể thuộc quyền sở hữu trí tuệ của Supercell. Việc kho đang để công khai không tự cấp quyền phân phối hoặc tái sử dụng các tài nguyên đó; chỉ công khai các tệp mà chủ kho có quyền chia sẻ.

## Phạm vi

- **ID và dữ liệu logic:** GlobalID, TID, tên nội bộ, thuộc tính, bảng logic, tham chiếu hình ảnh, phép, quân, công trình, anh hùng, trang bị, skin, chướng ngại vật, vật trang trí, Clan Capital, projectile, effect và các bảng khác có trong APK.
- **Tài nguyên 2D:** PNG, SCTX, SC, SI, JSON giao diện, ảnh và container/texture được đóng gói trong base-attachments.
- **Tài nguyên 3D:** GLB, texture SCTX, PNG đồng hành, bảng 3D và các tham chiếu 3D; giữ cả các dependency cần thiết để mở/xem mô hình, không chỉ lưu file mô hình đơn lẻ.
- **Âm thanh/video:** OGG, MP3 và các file video có trong APK hoặc base-attachments.
- **Định danh asset:** ShortID, UUID, assetType, path, assetFilename, ExportName và các khóa tham chiếu. Những namespace này được lưu riêng, không đánh tráo với GlobalID.
- **Ánh xạ:** liên kết entity GlobalID tới asset key, file thực, container và export name; giữ nguồn bảng/dòng để truy vết.

## Nguồn và phiên bản đang xử lý

## Nguồn và phiên bản đang xử lý

| Thuộc tính | Giá trị |
|---|---|
| APK | com.supercell.clashofclans_19.32.4.apk |
| APK build | 19.32.4 |
| Game-data fingerprint | 19.32.2 |
| APK SHA-256 | 99b5441d2a85602801d3eedb14f37240641716f6e295c1c8a8dac5809d210bb0 |
| Nguồn APK | [COC-LIO release — coc-apk-assets](https://github.com/HUY-HOA/COC-LIO/releases/tag/coc-apk-assets) |

Hai số phiên bản trên không đồng nghĩa: 19.32.4 là build APK, còn 19.32.2 là fingerprint dữ liệu game nằm trong APK. Catalog được lưu theo fingerprint để có thể giữ nhiều phiên bản song song.

## Số liệu kiểm kê APK

Kết quả đã kiểm tra từ manifest của APK nguồn:

| Nhóm | Số lượng đã kiểm kê |
|---|---:|
| File trực tiếp trong bucket 2D/UI | 317 |
| File trực tiếp trong bucket 3D | 631 |
| Payload SC/SCTX tách từ base-attachments | 1.122 |
| File trực tiếp trong nhóm 3D | 422 GLB, 138 SCTX, 71 PNG |
| Payload visual attachments | 341 SC, 781 SCTX |
| Base-attachments tổng cộng | 2.803 |
| Audio OGG trong base-attachments | 1.681 |
| Video trực tiếp trong APK | 2 MP4 |
| File đăng ký bổ sung từ assets.scdb | 36 |
| Font và font atlas | 24 |
| Shader | 92 |
| Fingerprint gốc | 1 |
| JSON/XML/CSV, Flutter, Android resources, logic và localization | 1.093 |

Đây là số liệu kiểm kê nguồn APK. Tài nguyên được coi là **đã lưu trong kho** chỉ khi manifest có storage_path, file thực tồn tại và validator xác nhận kích thước/hash. Workflow đã trích xuất tệp thật cho cả 1.681 audio attachment, 2 video, 24 font, 92 shader, fingerprint.json và 1.093 resource bổ sung (645 Flutter, 283 Android, 104 logic, 32 CSV, 23 localization và 6 metadata/runtime/support khác). Nhóm này gồm 635 JSON, 278 XML, 142 CSV và 17 SCINDEX cùng các định dạng hỗ trợ khác. Tất cả được ghi trong manifest có SHA-256.

Bản catalog đã xuất bản hiện ghi nhận **10.295 bản ghi asset**, trong đó **4.992 bản ghi có file thực được nối vào asset map**; có 357 ShortID và 6.515 UUID. Bản đồ ghi nhận **14.170 tham chiếu tài nguyên**, trong đó **14.036 khớp chính xác** và **134 unresolved**. Bộ kiểm tra đã xác minh **4.999/4.999 tệp nhị phân**, không có lỗi kích thước hoặc SHA-256. Các mục unresolved phải giữ để kiểm tra, không được tự đoán file. Một SCINDEX vẫn chưa giải mã được và 134 tham chiếu asset còn unresolved, vì vậy trạng thái coverage tổng thể còn là partial chứ không phải 100%. Các tệp cấu hình dịch vụ/đăng nhập và telemetry không cần thiết, thư viện nền tảng và dữ liệu opaque chưa xác định không được đưa vào nhóm public resource.

## Cấu trúc dữ liệu

Tất cả dữ liệu được phân vùng theo phiên bản trong data/generated/<game-data-version>/.

| Thư mục | Mục đích |
|---|---|
| tables/ | Bảng CSV đã giải mã, giữ header và chỉ số dòng |
| all-id-records/, id-index/ | Bản ghi ID và chỉ mục các trường định danh |
| scindex-catalog/, binary-indexes/ | Dữ liệu SCINDEX và trạng thái giải mã |
| assets-scdb/ | SQLite asset registry, ShortID, UUID và metadata |
| global-id-index/ | GlobalID đã hợp nhất, có tham chiếu nguồn |
| 2d-assets/files/ | Tệp 2D trực tiếp đã trích |
| 3d-assets/sc3d/ | Mô hình GLB và tệp 3D trực tiếp |
| attachment-assets/files/ | Tệp SC/SCTX lấy từ base-attachments |
| media-assets/files/ | Audio/video đã trích từ APK và attachment |
| registry-assets/files/ | Tài nguyên bổ sung được đăng ký trong assets.scdb |
| support-assets/files/ | Font, shader và fingerprint.json gốc để xác định phiên bản dữ liệu |
| apk-resource-assets/files/ | JSON/XML/CSV, Flutter/Android resources, logic, localization và cấu hình hỗ trợ |
| asset-map/ | Ánh xạ GlobalID, ShortID, UUID, path và asset thực |
| apk-assets/ | Kiểm kê đường dẫn APK, bao gồm tệp chưa giải nén |

Ở cấp gốc repo:
- data/latest.json: con trỏ tới catalog mới nhất sau khi workflow xuất bản thành công.
- scripts/: công cụ giải nén, lập chỉ mục, xây asset map, kiểm tra catalog.
- .github/workflows/build-apk-asset-catalog.yml: quy trình APK chính.
- docs/: hướng dẫn cấu trúc, định dạng, tích hợp và quy tắc nguồn.

## Bắt đầu tích hợp

Đọc theo thứ tự:
1. [Hướng dẫn lưu trữ và tra cứu asset](docs/ASSET-ARCHIVE.md)
2. [Hướng dẫn tích hợp Android/COC-LIO](docs/INTEGRATION.md)
3. [Giải thích định dạng tệp](docs/ASSET-FORMATS.md)
4. [Schema ID và metadata](docs/ID-SCHEMA.md)
5. [Chính sách nguồn và độ tin cậy](docs/SOURCE-POLICY.md)

Ứng dụng nên đọc data/latest.json, sau đó đọc asset-map/manifest.json của phiên bản đang hoạt động. Đừng hard-code phiên bản hoặc giả định mọi metadata đều có file nhị phân. Tệp asset-key-index.json trong asset-map cho phép tải chính xác các chunk chứa asset được truy vấn, không cần tải toàn bộ catalog.

Hiện kho cung cấp **catalog JSON tĩnh và file thô qua GitHub**; chưa triển khai REST API hoặc Cloudflare R2 public delivery. Hướng tích hợp riêng tư và phương án mở rộng được ghi trong INTEGRATION.md.

Tra cứu trực tiếp trên bản catalog đã tải về:

- `python3 scripts/query-assets.py --global-id 123456`
- `python3 scripts/query-assets.py --short-id 123`
- `python3 scripts/query-assets.py --uuid <asset-uuid>`
- `python3 scripts/query-assets.py --path sc/example.sctx`

Lệnh tự đọc data/latest.json; có thể chỉ định `--version-root data/generated/19.32.2` để truy vấn một phiên bản cũ.

## Chạy quy trình và kiểm tra

Workflow APK chính tự động chạy khi các script liên quan thay đổi hoặc khi được kích hoạt thủ công trong GitHub Actions. Quy trình gồm:
1. Tải đúng APK theo release và xác minh SHA.
2. Lập inventory toàn bộ APK.
3. Giải nén bảng CSV, SCINDEX và assets.scdb.
4. Giữ dữ liệu 2D + 3D với COC_INCLUDE_3D=1.
5. Trích xuất tệp 2D, 3D, SC/SCTX attachments, audio/video, font, shader, fingerprint, resource Flutter/Android, logic, CSV, localization và tài nguyên đăng ký.
6. Tạo asset map, kiểm tra đường dẫn, kích thước và SHA-256.
7. Xuất bản phiên bản trong data/generated/ và cập nhật data/latest.json.

Không coi quy trình là thành công chỉ vì có commit script. Xem trạng thái [GitHub Actions](https://github.com/HUY-HOA/Clash-of-Clans-ID/actions) và coverage.json, asset-map/manifest.json, data/latest.json của phiên bản mới.

## Nguyên tắc dữ liệu

- Không trộn dữ liệu cộng đồng vào catalog APK chính.
- Không gọi ShortID, UUID hoặc TID là GlobalID.
- Không gộp phiên bản game khác fingerprint.
- Chỉ đánh dấu file đã lưu khi bytes thực được đưa vào repo và kiểm tra được.
- Không suy luận asset map bằng fuzzy matching; giữ unresolved để xử lý.
- Mọi bản ghi giữ nguồn, bảng, dòng hoặc đường dẫn APK khi có thể.
- Không tuyên bố 100% dữ liệu game nếu APK không chứa tài nguyên server-delivered, có bảng chưa giải mã hoặc có tham chiếu unresolved.

## Chế độ Public/Private

Repo có thể để public để làm thư viện cộng đồng, hoặc đổi sang private trong GitHub Settings khi bạn chỉ muốn dùng cá nhân. Không cần thiết kế lại catalog khi đổi visibility. Khi repo private, không nhúng GitHub token vào APK; dùng backend có xác thực hoặc Cloudflare R2/Worker với quyền truy cập được kiểm soát.

## Cập nhật phiên bản mới

Đưa APK mới vào release nguồn COC-LIO theo quy ước hiện tại, cập nhật checksum/build trong workflow, chạy workflow và kiểm tra báo cáo coverage. Phiên bản cũ được giữ trong thư mục versioned; không ghi đè dữ liệu của bản game trước.
