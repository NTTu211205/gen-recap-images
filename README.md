# MWG Video Recap

API tạo bộ **recap cuối năm** cho từng khách hàng MWG: 5 slide ảnh động SVG
(720×1280, chỉ dùng CSS, chạy trực tiếp trong `<img src="...">`) hoặc gộp thành
**một file GIF** lặp lại; chữ trên slide cấu hình trong `.env`. PostgreSQL cho
biết số đơn của khách trong năm `SUMMARY_YEAR` và chuỗi khách mua nhiều nhất.

Phong cách "kính màu ghép" (stained glass): các mảnh kính màu ngọc (hồng ngọc,
lam ngọc, lục bảo, hổ phách, thạch anh tím, xanh nước biển) ghép bằng đường chì
tối, cửa sổ hoa hồng và mái vòm trên nền đêm; nội dung nằm trên tấm kính kem
viền chì. Ánh sáng xuyên qua từng mảnh (gradient tỏa tròn theo màu), các mảnh
sáng dần theo thứ tự, cửa sổ hoa hồng xoay rất chậm, một dải sáng quét ngang;
không dùng ảnh 3D. Mọi slide có viền mảnh kính, logo MWG trên tấm kính kem và
"RECAP <năm> · 0n / 05".

| `slide` | Nội dung | Nền |
| --- | --- | --- |
| `image_1` | Cửa sổ hoa hồng; "Cùng MWG nhìn lại" và năm `SUMMARY_YEAR` (đỏ hồng ngọc) trong mái vòm kem; nút hổ phách "BẮT ĐẦU NÀO →" | đêm |
| `image_2` | "Bạn đã chốt", **số đơn** trong huy chương hoa hồng, "giao dịch năm 2026"; 2 tấm kính kem: **tiết kiệm** (lục bảo) và **tổng chi tiêu** | đêm |
| `image_3` | "Mạng lưới MWG của bạn": "**n**/6" trong huy chương, "chuỗi MWG", 6 tấm logo chuỗi (**chuỗi đã mua** kem có viên ngọc tích, chuỗi chưa mua nét đứt, logo xám), dải 6 mảnh kính sáng theo số chuỗi | đêm |
| `image_4` | "Chuỗi cửa hàng được bạn mua nhiều nhất": mái vòm kính tia quạt, hoa hồng "#1", **logo** trên tấm kính kem, **tên chuỗi**, **số đơn** trên nút hổ phách | đêm |
| `image_5` | Cửa sổ hoa hồng có logo MWG ở tâm, "Chúc mừng năm mới", "2027" hổ phách, lời chúc, dải kính màu | đêm |

Thiết kế cố định 900×1600 (`viewBox`), co giãn theo `INTRO_IMAGE_SIZE`/`GIF_SIZE`;
chữ dùng Be Vietnam Pro (SemiBold, Black), nhúng sẵn. Logo chuỗi (`image_3`,
`image_4`) lấy từ `background/brands/<chuỗi>.png`: thay file cùng tên để đổi
hình. Mọi hình trang trí là vector vẽ trong code
(`src/imaging/mosaic_slides.py`; các bộ trước vẫn ở `wrapped_slides.py`,
`minimal_slides.py`).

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
phần sau dấu phẩy đầu tiên. Mỗi lượt cũng ghi 4 file SVG
vào `output/` (volume `mwg-videorecap-output`); thư mục này không được public, cần
dọn định kỳ. Health: `GET /api/v1/health`.

### GIF: `GET /api/v1/recap/{customerId}/gif`

Trả thẳng file `image/gif` (không phải JSON): 5 slide nối nhau rồi lặp vô hạn.
Thời lượng từng slide theo `GIF_SLIDE_SECONDS` (mặc định `4,6,7,6,5`: `image_1` 4 giây,
`image_2` 6 giây, `image_3` 7 giây, `image_4` 6 giây, `image_5` 5 giây, tổng 28 giây).
Dạng cũ 4 giá trị vẫn dùng được: khi đó `image_3` 6 giây.
Mặc định 1080×1920 (Full HD 9:16), 12 khung/giây, khoảng 48 MB (có thể chỉnh
`GIF_SIZE` / `GIF_FPS` trong `.env` nếu cần nhẹ và nhanh hơn).

Tốc độ: khung hình được chụp song song bởi `GIF_WORKERS` tiến trình Chromium riêng
(mặc định 4; nhiều tab trong cùng một Chromium dùng chung một bộ vẽ nên gần như
không chạy song song). Các Chromium được khởi động sẵn cùng API. `image_1` và
`image_5` chỉ lấy chữ từ `.env`, giống nhau cho mọi khách, nên được chụp một lần
lúc khởi động (chạy ngầm) rồi giữ khung trong RAM; `image_2`–`image_4` có số
liệu của khách nên được chụp theo từng request. GIF được cache theo nội dung trong
`output/gif_cache/`: chỉ khi gọi lại cùng khách (hoặc khách có y hệt số liệu)
mới dùng lại file, trả về ngay khi `.env` không đổi; đổi chữ trong `.env` thì tự tạo GIF mới. Tắt bằng `GIF_CACHE=false`; dọn thư mục cache định kỳ.

```bash
curl --fail -o recap.gif http://localhost:8000/api/v1/recap/1053047337/gif
```

```html
<img src="http://localhost:8000/api/v1/recap/1053047337/gif" alt="Recap">
```

GIF được chụp từ chính 5 SVG bằng Chromium headless (Playwright), nên hình giống
hệt bản SVG. Hiệu ứng mở màn của mỗi slide xong trong khoảng 2–2,8 giây, phần còn
lại là các chuyển động lặp nhẹ (ô icon bồng bềnh, ruy băng chạy chữ). GIF giới hạn 256 màu; mỗi slide dùng một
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
thay cho slide. Slide hiển thị dữ liệu của khách: số đơn, tiền tiết kiệm và tổng
chi tiêu trong năm, làm tròn đến đồng (`image_2`); các chuỗi đã mua (`image_3`);
chuỗi có nhiều đơn nhất và số đơn ở chuỗi đó (`image_4`). Chuỗi không nhận ra được
tính là Điện máy XANH. Đơn không có `chain_name` không làm sáng chuỗi nào (nếu
không chuỗi nào sáng thì chuỗi mua nhiều nhất được tính).
Tiết kiệm mỗi đơn = số lớn hơn giữa (giá niêm yết + phí giao − số tiền trả) và
`discount_amount`, tối thiểu 0.

## Cấu hình `.env`

| Biến | Mặc định | Ý nghĩa |
| --- | --- | --- |
| `INTRO_IMAGE_SIZE` | `720x1280` | Kích thước slide (`WxH`) |
| `SUMMARY_YEAR` | `2026` | Năm dùng để lọc đơn; `{year}` trong chữ các slide |
| `NO_ORDERS_MESSAGE` | `Bạn không có đơn hàng nào trong năm {year}` | Câu trả về khi khách không có đơn trong `SUMMARY_YEAR` (`{year}` = `SUMMARY_YEAR`) |
| `COVER_TITLE` | `Cùng MWG / nhìn lại` | Tiêu đề 2 dòng của `image_1`, ngăn bởi ` / ` |
| `COVER_RIBBON` | `BẮT ĐẦU NÀO` | Chữ chạy trên ruy băng `image_1` (xen kẽ ★) |
| `ORDERS_TITLE` | `Bạn đã chốt` | Dòng trên số đơn `image_2` |
| `ORDERS_SUBTITLE` | `giao dịch năm {year}` | Dòng dưới số đơn `image_2` |
| `SAVINGS_LABEL` | `TIẾT KIỆM` | Nhãn thẻ tiết kiệm `image_2` |
| `SPEND_LABEL` | `TỔNG CHI TIÊU` | Nhãn thẻ tổng chi tiêu `image_2` |
| `NETWORK_TITLE` | `Mạng lưới MWG / của bạn` | Tiêu đề 2 dòng `image_3` |
| `NETWORK_UNIT` | `chuỗi` | Chữ nhỏ sau "n/6" (để trống để ẩn) |
| `NETWORK_FOOTER` | `MWG` | Dòng dưới "n/6" (để trống để ẩn) |
| `TOP_CHAIN_TITLE` | `Chuỗi cửa hàng được bạn mua nhiều nhất` | Tiêu đề `image_4` (tự xuống dòng, tối đa 2 dòng) |
| `TOP_CHAIN_ORDERS` | `{orders} đơn hàng` | Nhãn vàng `image_4`; `{orders}` = số đơn ở chuỗi mua nhiều nhất |
| `OUTRO_YEAR` | `2027` | Năm mới trong khung lời chúc `image_5` (`{next_year}`) |
| `OUTRO_TITLE` | `Chúc mừng năm mới` | Dòng 1 khung lời chúc |
| `OUTRO_WISH` | `Cùng MWG đón một năm an khang, thịnh vượng` | Dòng nhỏ cuối khung lời chúc |
| `FONT_MEDIUM_FILE`, `FONT_SEMIBOLD_FILE`, `FONT_BLACK_FILE` | `BeVietnamPro-Medium.ttf` / `-SemiBold` / `-Black` | Phông chữ theo độ đậm 500/600/900: tên file `.ttf`/`.otf` trong `background/` (chỉ tên file). Thêm file mới cần `docker compose up -d --build` |
| `GIF_SIZE` | `1080x1920` | Kích thước GIF (`WxH`); `720x1280` hoặc `540x960` nhẹ và nhanh hơn, kém nét hơn |
| `GIF_WORKERS` | `4` | Số tiến trình Chromium chụp song song (`1`–`8`); mỗi tiến trình tốn thêm RAM |
| `GIF_CACHE` | `true` | Dùng lại GIF đã tạo khi slide không đổi |
| `GIF_FPS` | `12` | Số khung/giây của GIF (`4`–`30`) |
| `GIF_SLIDE_SECONDS` | `4,6,7,6,5` | Số giây hiển thị của `image_1`…`image_5` trong GIF (mỗi giá trị `1`–`10`); 4 giá trị kiểu cũ thì `image_3` lấy 6 giây |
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
  imaging/mosaic_slides.py      # Dựng 5 slide SVG kính màu ghép (đang dùng)
  imaging/wrapped_slides.py     # Bộ Wrapped trước đó
  imaging/minimal_slides.py     # Bộ phẳng trước đó
  imaging/recap_slides.py       # Bộ vàng/navy trước đó + helper dùng chung
  imaging/gif_render.py         # Chụp 5 SVG bằng Chromium headless -> 1 GIF
  schemas/recap.py              # Response model
  services/intro_recap_service.py  # Số liệu đơn trong DB + chữ .env thành 5 slide
background/                     # Icon, logo chuỗi, font Be Vietnam Pro (licenses/: SIL OFL)
data/                           # Excel khách mẫu, catalog JSON, link ảnh bổ sung
db/                             # Script sinh SQL + db/init/*.sql
tests/test_recap_api.py         # Endpoint SVG, 5 slide, cấu hình, lỗi
tests/test_recap_gif.py         # Endpoint GIF, bộ mã hóa GIF
```
