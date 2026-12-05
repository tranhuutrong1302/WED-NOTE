# Chuyển Lan Chi’s Note sang Cloudflare Free

Gói này là bản triển khai độc lập của Lan Chi’s Note phiên bản 2, có giao diện iPhone và iPad, đăng nhập PIN, D1 và trang chia sẻ chỉ đọc. Giao diện và Worker đã được biên dịch. Bạn triển khai vào tài khoản Cloudflare của chính mình. Ghi chú cá nhân được sao chép ở bước 5.

## 1. Chuẩn bị trên Windows

1. Đăng nhập Cloudflare tại https://dash.cloudflare.com/ và dùng gói **Workers Free**. Đảm bảo bạn chọn đúng tài khoản nếu có nhiều tài khoản.
2. Cài bản **Node.js LTS 22 trở lên** cho Windows từ https://nodejs.org/en/download . Đóng rồi mở lại PowerShell. Wrangler hỗ trợ chính thức Windows 11. Nếu dùng Windows 10, xem phần WSL ở cuối.
3. Tải ZIP về Downloads. Mở PowerShell, chạy từng dòng. Ví dụ dùng ổ D và một thư mục mới.

~~~powershell
Expand-Archive -LiteralPath "$env:USERPROFILE\Downloads\Lan-Chi-Note-Cloudflare.zip" -DestinationPath "D:\LanChiNote-CF"
Set-Location "D:\LanChiNote-CF"
node --version
npm.cmd ci
~~~

Sau khi giải nén, thư mục đang đứng phải chứa cả wrangler.json và package.json. Nếu đã giải nén bằng chuột thì chỉ cần mở PowerShell ở thư mục chứa hai tệp này rồi chạy npm.cmd ci.

## 2. Cho Wrangler truy cập tài khoản

~~~powershell
npx.cmd wrangler login
npx.cmd wrangler whoami
~~~

Đăng nhập, chọn **Allow** trong trình duyệt và quay lại PowerShell. Kiểm tra tài khoản hiển thị. Với nhiều tài khoản, bạn có thể chọn một tài khoản cho cửa sổ PowerShell hiện tại bằng lệnh bên dưới. Thay phần trong ngoặc kép bằng ID của chính bạn từ whoami.

~~~powershell
$env:CLOUDFLARE_ACCOUNT_ID = "ID-tai-khoan-da-chon"
~~~

Tên Worker mặc định là lan-chi-note. Kiểm tra trong **Workers & Pages**. Nếu tài khoản đã có một ứng dụng khác mang tên này, sửa thuộc tính name trong wrangler.json thành một tên riêng còn trống trước khi triển khai.

## 3. Tạo cơ sở dữ liệu ghi chú

Chạy lệnh create một lần để tạo cơ sở dữ liệu mới. DB là tên kết nối mà ứng dụng đọc. Wrangler sẽ tự ghi mã cơ sở dữ liệu thật vào wrangler.json.

~~~powershell
npx.cmd wrangler d1 create lan-chi-notes --binding DB --update-config --location apac
npx.cmd wrangler d1 migrations apply DB --remote
~~~

Chọn **Yes** khi được hỏi có áp dụng 0001_notebook.sql. Lệnh migrations ghi nhớ những lần đã chạy. Nếu chạy tiếp vào ngày khác và wrangler.json đã có mục d1_databases với binding DB, tiếp tục với lệnh migrations hoặc bước 4.

Nếu tên cơ sở dữ liệu đã được dùng cho dự án khác, chọn một tên mới, ví dụ lan-chi-notes-2, trong lệnh create. Vẫn dùng --binding DB. Nếu chính bạn vừa tạo database nhưng mất tệp cấu hình, chạy npx.cmd wrangler d1 list để tìm ID. Thêm d1_databases vào đối tượng ngoài cùng của wrangler.json và giữ các trường cấu hình khác. Ví dụ:

~~~json
"d1_databases": [
  {
    "binding": "DB",
    "database_name": "lan-chi-notes",
    "database_id": "UUID-thuc-tu-d1-list"
  }
]
~~~

## 4. Xuất bản và đặt mã PIN

~~~powershell
npx.cmd wrangler deploy
npx.cmd wrangler secret put OWNER_PIN
node tools/session-key.mjs
~~~

- Lần đầu dùng Workers, Wrangler có thể hỏi chọn tên miền phụ workers.dev cho tài khoản. Làm theo lời nhắc hoặc vào **Workers & Pages** trong Cloudflare để đặt tên miền phụ rồi chạy lại deploy.
- Lệnh deploy in đường dẫn HTTPS thật. Tên mặc định có dạng https://lan-chi-note.<ten-mien-phu-tai-khoan>.workers.dev.
- Khi thấy yêu cầu nhập OWNER_PIN, gõ hoặc dán mã PIN bạn chọn cho sổ mới rồi nhấn Enter. Bạn có thể dùng lại PIN đang quen dùng. Đây là mã bảo vệ quyền chủ nhân. Hãy giữ mã trong trình quản lý mật khẩu.
- Lệnh cuối tự sinh khóa ngẫu nhiên SESSION_KEY và gửi thẳng tới Wrangler. Chạy một lần lúc khởi tạo. Đổi khóa về sau làm hết hiệu lực các phiên chủ nhân hiện có. Hai bí mật là riêng cho Worker trong tài khoản mới.
- Để đổi PIN sau này, chỉ cần chạy lại npx.cmd wrangler secret put OWNER_PIN tại thư mục dự án.
- Mở đúng link do Wrangler in ra. Chọn **LC → Mở sổ riêng bằng PIN** để dùng lưu trữ trên máy chủ.

## 5. Sao chép dữ liệu từ trang cũ

Nếu muốn bắt đầu với sổ mới hoàn toàn, có thể sang bước 6. Để mang theo các ghi chú trên máy chủ cũ, tạm dừng chỉnh sửa ở cả hai nơi trong lúc chuyển. Công cụ đọc sổ chủ nhân từ đúng địa chỉ https://lan-chi-so-tay.featheryapricot1.chatgpt.site. Dùng Python 3.9 trở lên, chỉ cần thư viện chuẩn.

~~~powershell
py -3 tools/export_notes.py
~~~

Nhập PIN của **sổ cũ** khi công cụ hỏi. Kết quả là số trang đọc được và tệp backups/lan-chi-notes.sql. Tệp này chứa cả nội dung riêng tư dạng có thể khôi phục. Giữ ở nơi riêng. Cấu hình chỉ đưa thư mục app/client lên máy chủ tệp công khai.

Sau khi thấy dòng **Đã xuất ... trang**, nhập tệp vào cơ sở dữ liệu Cloudflare của bạn:

~~~powershell
npx.cmd wrangler d1 execute DB --remote --file=backups/lan-chi-notes.sql
npx.cmd wrangler d1 execute DB --remote --command="SELECT COUNT(*) AS so_trang FROM notes"
~~~

Mỗi trang giữ mã mục, tiêu đề, nội dung, định dạng, thời điểm tạo/sửa và quyền riêng tư. Lần nhập kế tiếp bỏ qua mã trang đã tồn tại ở đích. Bản nhập là bản chụp tại thời điểm xuất. Các ghi chú cũ chỉnh sửa tiếp sau đó sẽ cần được đối chiếu riêng. Số dòng có thể gồm trang công khai minh họa ban đầu đã ẩn ở thanh bên, hoặc trang trắng mà sổ mới tạo khi mở lần đầu.

**Ghi chú ở “Sổ tay mẫu”** thuộc trình duyệt và địa chỉ web cũ. Trên thiết bị đã viết, mở lại trang cũ để xuất từng trang bằng **Xuất file**, hoặc chuyển trang mẫu vào sổ riêng bằng **Chia sẻ → nhập PIN** trước khi chạy bước xuất. Khi chuyển mẫu sang sổ riêng, trang được lưu riêng tư. Nếu bạn dùng tệp .txt hoặc .md, hãy tạo một ghi chú mới rồi dán nội dung vào.

## 6. Kiểm tra và chuyển sang sử dụng

1. Trên địa chỉ workers.dev, mở sổ riêng và tìm một ghi chú đã chuyển.
2. Tạo một trang thử, gõ vài chữ và đợi **Đã lưu**. Tải lại trang để kiểm tra.
3. Nhấn **Chia sẻ**, đặt công khai riêng trang thử rồi mở link trong cửa sổ ẩn danh. Kiểm tra nhãn **Chỉ đọc**.
4. Đưa trang về **Riêng tư** rồi tải lại cửa sổ ẩn danh. Lúc này phải xuất hiện thông báo trang riêng tư.
5. Chia sẻ liên kết mới cho người đọc. Phần mã ?n= của trang đã nhập được giữ lại. Địa chỉ cũ chatgpt.site vẫn trỏ vào hệ thống cũ.
6. Có thể giữ bản sao dữ liệu và gói triển khai để khôi phục sau này. Khi muốn tạo bản sao của **sổ Cloudflare mới**, dùng lệnh bên dưới từ thư mục đã kết nối DB. Đặt tên tệp mới cho từng lần sao lưu.

~~~powershell
npx.cmd wrangler d1 export DB --remote --output=backups/so-cloudflare.sql
~~~

Tạo thư mục backups trước nếu bạn đã bỏ qua bước 5: New-Item -ItemType Directory -Force backups.

## Nếu dùng Windows 10 với WSL

Dùng môi trường Ubuntu 24.04 trong WSL2. Giải nén bằng Windows trước; mở Terminal Ubuntu, chuyển đến /mnt/d/LanChiNote-CF. Cài Node.js LTS 22 trở lên và npm **trong Ubuntu**, rồi chạy npm ci tại đó. Dùng npm, npx và python3 thay cho npm.cmd, npx.cmd và py -3. Các đối số Cloudflare giữ nguyên. Nếu bạn đã cài node_modules bằng Windows, npm ci trong Ubuntu sẽ cài lại các gói đúng nền tảng. Có thể sao chép thư mục dự án vào thư mục cá nhân trong WSL để tăng tốc cài đặt.

## Tài liệu chính thức

- Bắt đầu với Wrangler — https://developers.cloudflare.com/workers/get-started/guide/
- Điều kiện hệ điều hành và Node.js — https://developers.cloudflare.com/workers/wrangler/install-and-update/
- Tạo, nhập và xuất D1 — https://developers.cloudflare.com/d1/wrangler-commands/
- Quản lý migrations — https://developers.cloudflare.com/d1/reference/migrations/
- Secrets — https://developers.cloudflare.com/workers/configuration/secrets/
- Miền phụ workers.dev — https://developers.cloudflare.com/workers/configuration/routing/workers-dev/
