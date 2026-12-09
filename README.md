# MWG Video Recap

API tạo bộ **recap cuối năm** cho từng khách hàng MWG: 5 slide ảnh động SVG
(720×1280, chỉ dùng CSS, chạy trực tiếp trong `<img src="...">`) hoặc gộp thành
**một file GIF** lặp lại; chữ trên slide cấu hình trong `.env`. PostgreSQL cho
biết số đơn của khách trong năm `SUMMARY_YEAR` và chuỗi khách mua nhiều nhất.

| `slide` | Nội dung | Nền |
| --- | --- | --- |
| `image_1` | "Sổ lưu niệm": tiêu đề viết tay, 7 chuỗi MWG trong các ô ảnh nghiêng (2 ô dán băng dính), xe đẩy lăn vào, dòng "Lật trang để xem" | kem, chấm bi |
| `image_2` | "Bản đồ hành trình": đường chấm vàng tự vẽ từ xe đẩy qua **các chuỗi khách đã mua** (mỗi chuỗi một trạm, theo thứ tự lần đầu ghé), trạm cuối là "ĐÍCH: RECAP"; vị trí xe và các trạm theo bố cục riêng cho 1–7 chuỗi (`JOURNEY_LAYOUTS`); **số đơn** của khách | xanh dương, lưới mờ |
| `image_3` | "Sao kê mua sắm": hóa đơn in ra từ khe máy, ghi **tên khách, số đơn, chuỗi ghé nhiều, tiền tiết kiệm**; dòng "TỔNG CHI TIÊU" hiện "???" rồi đổi thành **tổng chi tiêu** | navy |
| `image_4` | "Chuỗi cửa hàng được bạn mua nhiều nhất": ghim bản đồ rơi xuống, chứa logo **chuỗi mua nhiều nhất**, các chuỗi khác mờ xung quanh; **số lần check-in** | xanh nhạt, đường phố |
| `image_5` | Poster Tết: dê và hoa trên nền đỏ, năm mới tách 2 dòng, lời chúc, logo MWG | đỏ / vàng / navy / kem |

Thiết kế cố định 900×1600 (`viewBox`), co giãn theo `INTRO_IMAGE_SIZE`/`GIF_SIZE`;
chữ dùng Be Vietnam Pro, Dancing Script (dòng viết tay) và Roboto Mono (hóa đơn), nhúng sẵn. Ảnh cửa
hàng lấy từ `background/icons/store_<chuỗi>.png`, logo trong ghim từ
`background/brands/<chuỗi>.png`: thay file cùng tên để đổi hình.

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

`images` luôn gồm `image_1` → `image_5` theo thứ tự. Mỗi slide nằm trong `data_uri`
(`data:image/svg+xml;base64,...`), gán thẳng vào `<img src>`; cần base64 thô thì cắt
phần sau dấu phẩy đầu tiên. Mỗi lượt cũng ghi 5 file SVG
vào `output/` (volume `mwg-videorecap-output`); thư mục này không được public, cần
dọn định kỳ. Health: `GET /api/v1/health`.

### GIF: `GET /api/v1/recap/{customerId}/gif`

Trả thẳng file `image/gif` (không phải JSON): 5 slide nối nhau rồi lặp vô hạn.
Thời lượng từng slide theo `GIF_SLIDE_SECONDS` (mặc định `3,8,6,8,5`: `image_1` 3 giây,
`image_2` 8 giây, `image_3` 6 giây, `image_4` 8 giây, `image_5` 5 giây, tổng 30 giây).
Dạng cũ 4 giá trị (trước khi có slide hóa đơn) vẫn dùng được: khi đó `image_3` 6 giây.
Mặc định 1080×1920 (Full HD 9:16), 12 khung/giây, khoảng 48 MB (có thể chỉnh
`GIF_SIZE` / `GIF_FPS` trong `.env` nếu cần nhẹ và nhanh hơn).

Tốc độ: khung hình được chụp song song bởi `GIF_WORKERS` tiến trình Chromium riêng
(mặc định 4; nhiều tab trong cùng một Chromium dùng chung một bộ vẽ nên gần như
không chạy song song). Các Chromium được khởi động sẵn cùng API. `image_1` và
`image_5` chỉ lấy chữ từ `.env`, giống nhau cho mọi khách, nên được chụp một lần
lúc khởi động (chạy ngầm) rồi giữ khung trong RAM; `image_2`–`image_4` có số
liệu của khách nên được chụp theo từng request. GIF được cache theo nội dung trong
`output/gif_cache/`: chỉ khi gọi lại cùng khách (hoặc khách có y hệt tên và số liệu)
mới dùng lại file, trả về ngay khi `.env` không đổi; đổi chữ trong `.env` thì tự tạo GIF mới. Tắt bằng `GIF_CACHE=false`; dọn thư mục cache định kỳ.

```bash
curl --fail -o recap.gif http://localhost:8000/api/v1/recap/1053047337/gif
```

```html
<img src="http://localhost:8000/api/v1/recap/1053047337/gif" alt="Recap">
```

GIF được chụp từ chính 5 SVG bằng Chromium headless (Playwright), nên hình giống
hệt bản SVG. Hiệu ứng mở màn của mỗi slide xong trước khi hết thời lượng của nó
(`image_1` khoảng 2,3 giây, `image_2` khoảng 4 giây, `image_3` khoảng 3,6 giây,
`image_4` khoảng 2,5 giây),
phần còn lại là các chuyển động lặp nhẹ. GIF giới hạn 256 màu; mỗi slide dùng một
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

## Điều kiện nhận slide

Khách phải có ít nhất một đơn `orders.is_revenue_counted = TRUE` (bỏ đơn "Đã xóa")
có `order_date` trong năm `SUMMARY_YEAR`; nếu không, API trả `NO_ORDERS_MESSAGE`
thay cho slide. Slide hiển thị dữ liệu của khách: số đơn và các chuỗi đã mua
(`image_2`); tên khách (`customers.full_name`, trống thì ghi "Quý khách"), số đơn,
chuỗi ghé nhiều, tiền tiết kiệm và tổng chi tiêu trong năm, làm tròn đến đồng
(`image_3`); chuỗi có nhiều đơn nhất và số đơn ở chuỗi đó (`image_4`). Chuỗi không
nhận ra được tính là Điện máy XANH. Đơn không có `chain_name` không tạo trạm.
Tiết kiệm mỗi đơn = số lớn hơn giữa (giá niêm yết + phí giao − số tiền trả) và
`discount_amount`, tối thiểu 0.

## Cấu hình `.env`

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `INTRO_IMAGE_SIZE` | `720x1280` | Kích thước slide (`WxH`) |
| `SUMMARY_YEAR` | `2026` | Năm dùng để lọc đơn; `{year}` trong chữ các slide |
| `NO_ORDERS_MESSAGE` | `Bạn không có đơn hàng nào trong năm {year}` | Câu trả về khi khách không có đơn trong `SUMMARY_YEAR` (`{year}` = `SUMMARY_YEAR`) |
| `SCRAPBOOK_TITLE` | `Sổ lưu niệm` | Tiêu đề viết tay `image_1` |
| `SCRAPBOOK_SUBTITLE` | `{year} của bạn` | Dòng đậm dưới tiêu đề `image_1` |
| `SCRAPBOOK_HINT` | `Lật trang để xem / những kỷ niệm` | 2 dòng viết tay cuối `image_1`, ngăn bởi ` / `, kèm mũi tên |
| `JOURNEY_TITLE` | `Bản đồ hành trình` | Tiêu đề `image_2` |
| `JOURNEY_SUBTITLE` | `{year} của bạn` | Dòng 2 tiêu đề `image_2`; phần `{year}` tô vàng |
| `JOURNEY_STATS` | `{stops} điểm dừng · {orders} lần ghé` | `{stops}` = số chuỗi khách đã mua (= số trạm), `{orders}` = số đơn của khách trong năm (`1.024`) |
| `JOURNEY_GOAL` | `ĐÍCH: RECAP` | Nhãn vàng ở trạm cuối |
| `STATEMENT_TITLE` | `SAO KÊ MUA SẮM / của bạn` | Tiêu đề 2 dòng của `image_3`, ngăn bởi ` / ` |
| `STATEMENT_HINT` | `Vuốt để xem chi tiết →` | Dòng nhỏ trên mã vạch hóa đơn |
| `STATEMENT_FOOTER` | `Cảm ơn bạn đã mua sắm cùng MWG` | Dòng cảm ơn cuối `image_3` |
| `TOP_CHAIN_TITLE` | `Chuỗi cửa hàng được bạn mua nhiều nhất` | Tiêu đề `image_4` (tự xuống dòng, tối đa 2 dòng) |
| `TOP_CHAIN_CHECKIN` | `{visits} lần check-in` | `{visits}` = số đơn ở chuỗi mua nhiều nhất |
| `OUTRO_YEAR` | `2027` | Năm mới: số lớn tách 2 dòng trên nền vàng, dòng cuối tiêu đề; `{next_year}` trong chữ poster |
| `OUTRO_HEADER` | `MWG / Tết / {next_year}` | Dòng trên cùng `image_5` (tự viết hoa) |
| `OUTRO_ZODIAC` | `Xuân Đinh Mùi` | Góc trên phải: từ đầu ở dòng 1, phần còn lại ở dòng 2 |
| `OUTRO_TITLE_LINE1` | `Chúc mừng năm mới` | Tiêu đề vàng trên nền navy, mỗi từ một dòng (tự thu nhỏ nếu dài) |
| `OUTRO_THANKS` | `Cảm ơn bạn đã đồng hành cùng MWG suốt năm {year}.` | Lời cảm ơn trên nền kem (tự xuống dòng) |
| `OUTRO_WISH` | `Cùng MWG đón một năm an khang, thịnh vượng` | Lời chúc vàng cuối cột navy (tự xuống dòng) |
| `FONT_MEDIUM_FILE`, `FONT_SEMIBOLD_FILE`, `FONT_BLACK_FILE` | `BeVietnamPro-Medium.ttf` / `-SemiBold` / `-Black` | Phông chữ theo độ đậm 500/600/900: tên file `.ttf`/`.otf` trong `background/` (chỉ tên file). Thêm file mới cần `docker compose up -d --build` |
| `FONT_SCRIPT_FILE` | `DancingScript-Bold.ttf` | Phông viết tay của `image_1` |
| `FONT_MONO_FILE` | `RobotoMono-Variable.ttf` | Phông hóa đơn `image_3` (biến thiên độ đậm 100–700) |
| `GIF_SIZE` | `1080x1920` | Kích thước GIF (`WxH`); `720x1280` hoặc `540x960` nhẹ và nhanh hơn, kém nét hơn |
| `GIF_WORKERS` | `4` | Số tiến trình Chromium chụp song song (`1`–`8`); mỗi tiến trình tốn thêm RAM |
| `GIF_CACHE` | `true` | Dùng lại GIF đã tạo khi slide không đổi |
| `GIF_FPS` | `12` | Số khung/giây của GIF (`4`–`30`) |
| `GIF_SLIDE_SECONDS` | `3,8,6,8,5` | Số giây hiển thị của `image_1`…`image_5` trong GIF (mỗi giá trị `1`–`10`); 4 giá trị kiểu cũ thì `image_3` lấy 6 giây |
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
  imaging/tet_slides.py         # Dựng 5 slide SVG (CSS animation, nhúng ảnh/font)
  imaging/gif_render.py         # Chụp 5 SVG bằng Chromium headless -> 1 GIF
  schemas/recap.py              # Response model
  services/intro_recap_service.py  # Số liệu đơn trong DB + chữ .env thành 5 slide
background/                     # Icon, logo chuỗi, font Be Vietnam Pro, Roboto Mono (licenses/: SIL OFL)
data/                           # Excel khách mẫu, catalog JSON, link ảnh bổ sung
db/                             # Script sinh SQL + db/init/*.sql
tests/test_recap_api.py         # Endpoint SVG, 5 slide, cấu hình, lỗi
tests/test_recap_gif.py         # Endpoint GIF, bộ mã hóa GIF
```
