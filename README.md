# MWG Video Recap

API tạo bộ **recap mua sắm cuối năm** cho từng khách hàng MWG: 4 slide ảnh động
SVG (720×1280, chỉ dùng CSS, chạy trực tiếp trong `<img src="...">`) hoặc gộp
thành **một file GIF** lặp lại; số liệu lấy từ PostgreSQL, chữ trên slide cấu
hình trong `.env`.

| `slide` | Nội dung | Số liệu |
| --- | --- | --- |
| `image_1` | Bìa story nền vàng "Năm nay bạn **đã** mua gì?", năm viền chữ chạy dọc, thanh tiến trình, giỏ hàng | — |
| `image_2` | "Giỏ hàng 2026 đầy ắp rồi!": giỏ hàng + đồng xu, thẻ tổng chi tiêu, số giao dịch và tiền tiết kiệm | DB |
| `image_3` | "Và ngôi sao năm 2026 là…": logo chuỗi mua nhiều nhất dưới đèn sân khấu + số đơn | DB |
| `image_4` | Chúc mừng năm mới 2027: khung vàng, năm viền chữ, linh vật dê, lời chúc | — |

Thiết kế cố định 900×1600 (`viewBox`), co giãn theo `INTRO_IMAGE_SIZE`/`GIF_SIZE`;
toàn bộ chữ dùng Be Vietnam Pro (4 độ đậm, nhúng sẵn trong SVG).

## Chạy bằng Docker Compose

```bash
cp -n .env.example .env      # lần đầu
docker compose up -d --build
```

| Service | Địa chỉ | Ghi chú |
| --- | --- | --- |
| `api` | <http://localhost:8000/api/docs> | FastAPI (Swagger), cổng `APP_PORT` |
| `adminer` | <http://localhost:8081> | System `PostgreSQL`, server `postgres`, user/pass/DB theo `.env` |
| `postgres` | `localhost:5432` | PostgreSQL 16, dữ liệu trong volume `mwg-recap-pgdata` |
| `db-migrate` | — | Chạy `db/init/*.sql` rồi thoát, trước khi `api` khởi động |

Mỗi lần `docker compose up`, `db-migrate` chạy lại toàn bộ `db/init/*.sql` (đều
idempotent), nên cả volume DB cũ cũng có đủ cột, catalog và link ảnh mới; không
cần `down -v`. Dữ liệu các bảng có trong seed sẽ được đồng bộ lại theo file seed.

```bash
docker compose logs --tail 80 db-migrate api   # xem log
docker compose down                            # dừng, giữ dữ liệu
docker compose down -v                         # xóa cả volume DB
```

Đổi `.env` thì chạy lại `docker compose up -d` (tạo lại container); đổi code hoặc
ảnh trong `background/` thì thêm `--build`.

## API

`GET /api/v1/recap/{customerId}`, không cần body:

```bash
curl --fail-with-body http://localhost:8000/api/v1/recap/1053047337
```

```json
{
  "customer_id": "1053047337",
  "total_images": 4,
  "images": [
    {
      "slide": "image_1",
      "mime_type": "image/svg+xml",
      "data_uri": "data:image/svg+xml;base64,PD94bWwg...",
      "is_animated": true,
      "frames": 1
    }
  ]
}
```

`images` luôn gồm `image_1` → `image_4` theo thứ tự. Mỗi slide nằm trong `data_uri`
(`data:image/svg+xml;base64,...`), gán thẳng vào `<img src>`; cần base64 thô thì cắt
phần sau dấu phẩy đầu tiên. Mỗi lượt cũng ghi 4 file SVG
vào `output/` (volume `mwg-videorecap-output`); thư mục này không được public, cần
dọn định kỳ. Health: `GET /api/v1/health`.

### GIF: `GET /api/v1/recap/{customerId}/gif`

Trả thẳng file `image/gif` (không phải JSON): 4 slide nối nhau rồi lặp vô hạn.
Thời lượng từng slide theo `GIF_SLIDE_SECONDS` (mặc định `3,8,8,5`: `image_1` 3 giây,
`image_2` và `image_3` mỗi slide 8 giây, `image_4` 5 giây, tổng 24 giây).
Mặc định 1080×1920 (Full HD 9:16), 12 khung/giây, khoảng 48 MB (có thể chỉnh
`GIF_SIZE` / `GIF_FPS` trong `.env` nếu cần nhẹ và nhanh hơn).

Tốc độ: khung hình được chụp song song bởi `GIF_WORKERS` tiến trình Chromium riêng
(mặc định 4; nhiều tab trong cùng một Chromium dùng chung một bộ vẽ nên gần như
không chạy song song). Các Chromium được khởi động sẵn cùng API. `image_1` và
`image_4` chỉ lấy chữ từ `.env`, giống nhau cho mọi khách, nên được chụp một lần
lúc khởi động (chạy ngầm, khoảng 40 giây) rồi giữ khung trong RAM; mỗi khách chỉ
cần chụp `image_2` và `image_3`. Lần tạo đầu của một khách mất khoảng 1 phút ở
1080×1920 (đo trên Apple M4, Docker 10 CPU), nhanh hơn khi container có nhiều CPU
hơn (Docker Desktop → Settings → Resources → CPUs). GIF được cache
theo nội dung trong `output/gif_cache/`: gọi lại cùng khách khi số liệu và cấu hình
không đổi trả về ngay (khoảng 0,03 giây); số liệu DB hoặc `.env` đổi thì tự tạo GIF
mới. Tắt bằng `GIF_CACHE=false`; dọn thư mục cache định kỳ.

```bash
curl --fail -o recap.gif http://localhost:8000/api/v1/recap/1053047337/gif
```

```html
<img src="http://localhost:8000/api/v1/recap/1053047337/gif" alt="Recap">
```

GIF được chụp từ chính 4 SVG bằng Chromium headless (Playwright), nên hình giống
hệt bản SVG. Slide chúc mừng năm mới có hiệu ứng mở màn khoảng 5,5 giây nên được
phát nhanh 1,25 lần (`GIF_SLIDE_SPEED` trong `intro_recap_service.py`) để vừa trọn
5 giây và giữ lại nhịp nghỉ ngắn ở cuối. GIF giới hạn 256 màu; mỗi slide dùng một
bảng màu `FASTOCTREE` riêng (lấy mẫu 6 khung, dithering Floyd-Steinberg, giữ nguyên
điểm ảnh tĩnh) và chỉ lưu vùng thay đổi giữa các khung. File GIF được lưu trong
`output/gif_cache/`.

| HTTP | Ý nghĩa |
| --- | --- |
| 404 | Không tìm thấy `customerId` trong DB |
| 422 | `customerId` không hợp lệ (chỉ `A-Z a-z 0-9 _ -`, tối đa 64 ký tự) |
| 503 | Đang tạo một recap khác (kèm `Retry-After`) hoặc không kết nối được PostgreSQL |
| 500 | Lỗi xử lý cục bộ |

Cả hai endpoint áp dụng chung bảng lỗi trên.

### Khách không có đơn hàng trong năm

Nếu khách có trong DB nhưng không có đơn nào được tính trong năm `SUMMARY_YEAR`,
cả hai endpoint trả **HTTP 200, dạng JSON** (endpoint GIF cũng vậy, client phân
biệt bằng `Content-Type: application/json` hoặc `has_orders`), không có slide:

```json
{
  "customer_id": "1053047337",
  "has_orders": false,
  "message": "Bạn không có đơn hàng nào trong năm 2026",
  "total_images": 0,
  "images": []
}
```

Câu thông báo lấy từ `NO_ORDERS_MESSAGE` (`{year}` được thay bằng `SUMMARY_YEAR`).
Khi khách có đơn, response SVG có thêm `"has_orders": true, "message": null`. Mỗi process chỉ tạo một recap tại
một thời điểm (SVG hoặc GIF); request đồng thời nhận `503`.

## Cách tính số liệu

Chỉ tính đơn `orders.is_revenue_counted = TRUE` (bỏ đơn "Đã xóa") có `order_date`
trong năm `SUMMARY_YEAR`:

- **Số giao dịch** (`image_2`): số đơn thỏa điều kiện trên. Đơn chỉ chứa quà tặng
  0đ cũng là một đơn.
- **Tổng chi tiêu**: `SUM(total_amount)` (thẻ nghiêng màu navy trên `image_2`).
- **Tiết kiệm** (`image_2`): cộng `GREATEST(subtotal + shipping_fee - total_amount,
  discount_amount, 0)` của từng đơn.
- **Chuỗi mua nhiều nhất** (`image_3`): chuỗi có nhiều đơn nhất, hòa thì lấy chuỗi
  chi nhiều tiền hơn; số hiển thị là số đơn tại chuỗi đó.

Các biến `SUMMARY_TRANSACTIONS`, `SUMMARY_TOTAL_SPEND`, `SUMMARY_TOTAL_SAVINGS`,
`TOP_BRAND_DEFAULT_*` chỉ dùng khi service chạy không có DB (trong test).

## Cấu hình `.env`

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `INTRO_IMAGE_SIZE` | `720x1280` | Kích thước slide (`WxH`) |
| `INTRO_INCLUDE_CART` | `true` | Bật/tắt giỏ hàng (`image_1`, `image_2`) |
| `INTRO_INCLUDE_STARS` | `true` | Bật/tắt đồng xu và lấp lánh (`image_2`–`image_4`) |
| `STORY_HANDLE` | `mwg.recap` | Tên cạnh avatar trên bìa `image_1` |
| `INTRO_HEADLINE` | `Năm nay bạn đã mua gì?` | Tiêu đề bìa: mỗi từ một dòng, tự viết hoa và tự thu nhỏ nếu dài |
| `INTRO_HEADLINE_HIGHLIGHT` | `đã` | Từ của tiêu đề nằm trong ô navy (trống = không có) |
| `INTRO_CTA` | `Chạm để xem câu trả lời` | Dòng cuối bìa (mũi tên vẽ sẵn) |
| `SUMMARY_YEAR` | `2026` | Năm dùng để lọc đơn và thay `{year}` trong chữ |
| `SUMMARY_TITLE_LINE1`, `SUMMARY_TITLE_HIGHLIGHT`, `SUMMARY_TITLE_END` | `Giỏ hàng {year}` / `đầy ắp` / `rồi!` | Tiêu đề `image_2`; phần highlight màu vàng |
| `SUMMARY_SPEND_LABEL`, `SUMMARY_ORDERS_LABEL`, `SUMMARY_SAVINGS_LABEL` | `Tổng chi tiêu` / `Giao dịch` / `Tiết kiệm` | Nhãn ba thẻ số liệu `image_2` |
| `NO_ORDERS_MESSAGE` | `Bạn không có đơn hàng nào trong năm {year}` | Câu trả về khi khách không có đơn trong `SUMMARY_YEAR` |
| `TOP_BRAND_KICKER` | `Và ngôi sao năm {year} là…` | Dòng trên cùng `image_3` (tự viết hoa) |
| `TOP_BRAND_CAPTION`, `TOP_BRAND_UNIT` | `Chuỗi cửa hàng được bạn mua nhiều nhất` / `đơn hàng` | Chú thích và đơn vị dưới logo `image_3` |
| `OUTRO_TITLE_LINE1`, `OUTRO_YEAR` | `Chúc mừng năm mới` / `2027` | Tiêu đề `image_4` và năm viền chữ phía sau linh vật |
| `OUTRO_WISH`, `OUTRO_ZODIAC` | `Cùng MWG đón một năm an khang, thịnh vượng` / `Xuân Đinh Mùi` | Lời chúc và dòng cuối `image_4` |
| `FONT_MEDIUM_FILE`, `FONT_SEMIBOLD_FILE`, `FONT_BOLD_FILE`, `FONT_EXTRABOLD_FILE` | `BeVietnamPro-Medium.ttf` / `-SemiBold` / `-Bold` / `-ExtraBold` | Phông chữ theo độ đậm 500/600/700/800: tên file `.ttf`/`.otf` trong `background/` (chỉ tên file). Thêm file mới cần `docker compose up -d --build` |
| `GIF_SIZE` | `1080x1920` | Kích thước GIF (`WxH`); `720x1280` hoặc `540x960` nhẹ và nhanh hơn, kém nét hơn |
| `GIF_WORKERS` | `4` | Số tiến trình Chromium chụp song song (`1`–`8`); mỗi tiến trình tốn thêm RAM |
| `GIF_CACHE` | `true` | Dùng lại GIF đã tạo khi slide không đổi |
| `GIF_FPS` | `12` | Số khung/giây của GIF (`4`–`30`) |
| `GIF_SLIDE_SECONDS` | `3,8,8,5` | Số giây hiển thị của `image_1`,`image_2`,`image_3`,`image_4` trong GIF (mỗi giá trị `1`–`10`) |
| `CORS_ALLOW_ORIGINS` | *(trống)* | Danh sách origin, cách nhau bởi dấu phẩy, được gọi API từ trình duyệt. Chỉ đọc từ `.env`; để trống thì không bật CORS |
| `POSTGRES_*`, `DATABASE_URL` | *(bắt buộc)* | Kết nối DB, chỉ đọc từ `.env` (không gán cứng trong code; thiếu hoặc không kết nối được sẽ báo lỗi). Dùng `POSTGRES_HOST=postgres` khi chạy Docker Compose, `localhost` khi chạy local |
| `DB_CONNECT_TIMEOUT_SECONDS` | `5` | Thời gian chờ kết nối PostgreSQL (`1`–`60` giây) |

## Dữ liệu

`db/init/` (chạy theo thứ tự tên file):

- `01_schema.sql`: 4 bảng `customers`, `products`, `orders`, `order_details`.
- `02_seed.sql`: dữ liệu khách mẫu, sinh từ `data/KH_1053047337.xlsx`.
- `03_catalog.sql`: 17.5k sản phẩm từ `data/api_crawl_infor_new.json` (cột
  `url_image`, `brand`, `catalog_category_id`, `catalog_category_name`) và link ảnh
  bổ sung thủ công trong `data/product_url_overrides.csv`.

Tạo lại các file init (chỉ dùng thư viện chuẩn Python):

```bash
python3 db/import_excel.py data/KH_1053047337.xlsx -o db/init/02_seed.sql
python3 db/import_catalog.py data/api_crawl_infor_new.json -o db/init/03_catalog.sql
```

Nạp thêm file Excel của khách khác vào DB đang chạy:

```bash
python3 db/import_excel.py /path/to/KH_xxx.xlsx | docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U mwg -d mwg_recap
```

`data/product_url_overrides.csv` (`product_code,product_name,url_image,source_url`)
dùng cho sản phẩm không có trong file crawl; link `img.tgdd.vn/imgt/...` được tự đổi
về ảnh gốc `cdn.tgdd.vn`.

## Chạy local (không Docker)

Cần PostgreSQL đã chạy các file `db/init/*.sql` và `.env` trỏ tới DB đó
(`POSTGRES_HOST`, `POSTGRES_PORT`…):

```bash
uv sync
uv run python app.py
```

## Kiểm tra

```bash
uv run python -m unittest discover -s tests -q
uv run flake8 app.py src tests
```

## Cấu trúc

```text
app.py                          # Khởi tạo FastAPI, CORS, kiểm tra ảnh/font lúc khởi động
src/
  api/v1/endpoints/recap.py     # GET /api/v1/recap/{customerId}
  api/v1/endpoints/health.py    # GET /api/v1/health
  core/config.py                # Settings đọc từ .env
  core/paths.py                 # Đường dẫn ảnh, font, output
  db/orders_repository.py       # Truy vấn chi tiêu, tiết kiệm, chuỗi mua nhiều nhất
  imaging/svg_animation.py      # Dựng 4 slide SVG (CSS animation, nhúng ảnh/font)
  imaging/gif_render.py         # Chụp 4 SVG bằng Chromium headless -> 1 GIF
  schemas/recap.py              # Response model
  services/intro_recap_service.py  # Ghép số liệu DB + chữ .env thành 4 slide
background/                     # Icon, logo chuỗi, font Be Vietnam Pro
background/licenses/            # Giấy phép SIL OFL của Be Vietnam Pro
data/                           # Excel khách mẫu, catalog JSON, link ảnh bổ sung
db/                             # Script sinh SQL + db/init/*.sql
tests/test_recap_api.py         # Endpoint SVG, số liệu DB, lỗi
tests/test_recap_gif.py         # Endpoint GIF, bộ mã hóa GIF
```
