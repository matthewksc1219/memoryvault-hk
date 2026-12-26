# 自家相簿 MemoryVault HK

免費、冇廣告、任何人可用嘅私人相簿。相片留喺你自己嘅裝置／mini PC，
唔使交畀雲端公司。可以自己安裝，或者用 Docker 安裝。

- 產品比較：[docs/product-comparison.md](docs/product-comparison.md)
- 備份同還原（必讀）：[docs/backup-and-restore.md](docs/backup-and-restore.md)
- 功能路線圖：[docs/roadmap.md](docs/roadmap.md)

## 用 Docker 安裝（推薦）
```bash
docker compose up -d --build
```
然後開 http://127.0.0.1:8080 ，首次開啟建立管理員帳戶。
相片同資料庫放喺 `./data`，升級／搬機只要保留呢個資料夾（同備份）。

改 port：複製 `.env.example` 做 `.env`，改 `PORT`。

## 直接安裝（唔用 Docker）
需要 Python 3.10+。
- Linux／macOS：`./run.sh`
- Windows：雙擊 `run.bat`
然後開 http://127.0.0.1:8080 。

## 手機點上傳
1. 手機瀏覽器開你部伺服器地址（屋企 Wi-Fi 或 Tailscale），登入。
2. 撳底部大掣「＋上載」→ 揀相（可一次揀好多張）、影相、或由檔案 App 揀檔。
3. 預覽清單可剔除、揀相簿／標籤 → 「開始上傳」。
   有總進度、每檔進度、暫停／繼續、失敗重試；大檔分段上傳，斷線可接續。
4. 桌面電腦可以拖放檔案／資料夾，或者匯入 Google Takeout ZIP。
5. 唔想手打 IP：喺已登入裝置撳上載頁 QR，手機掃碼一次性配對登入。
6. 可由瀏覽器選單「加入主畫面」，好似 App 咁全屏用。
   iOS PWA 背景上傳受系統限制，唔保證即影即傳；上傳時保持頁面開啟，
   或用檔案 App／捷徑，之後會有 WebDAV 自動傳同原生 App（見 roadmap）。

支援格式：JPEG、PNG、HEIC／HEIF、WebP、GIF、MP4、MOV、WebM。
原檔唔壓縮，縮圖另生成。HEIC 以檔案內容核對；部分伺服器未必生成 HEIC 縮圖，
原檔照樣保留同下載。

## 安全建議
- 私人預設：未登入睇唔到任何相；分享連結可設到期同密碼，分享頁唔顯示 GPS。
- **唔好直接將 port 公開上網。**屋企外存取建議用 Tailscale，
  或反向代理加 HTTPS（並設定 `COOKIE_SECURE=1`）。
- 備份加密密碼／復原碼自己離線保存，唔好入聊天、唔好同備份放埋一齊。

## 備份（核心，唔好跳過）
本程式唔係備份本身。入「設定 → 備份中心」睇紅黃綠燈，
設定外置硬碟／NAS／異地目的地、手動或每日自動備份、保留代數。
完整 3-2-1 設計、工具比較（restic／Borg／rclone crypt）、還原步驟：
[docs/backup-and-restore.md](docs/backup-and-restore.md)

## 回顧影集同紀念日模式（v0.2.0 新功能）
喺時間軸、相簿、批量整理或當年今日撳「🎬 回顧影集」，或者首頁工具列入去：
1. 一般模式三步：揀場合／相片 → 揀版型 → 生成；「一鍵自動製作」會自動揀版型同標題。
2. 五版型：月曆、照片拼字、格子日記、漂浮照片、翻頁，即時預覽動畫。
3. 紀念日模式：結婚／拍拖／生日／BB 滿月百日／畢業／退休／教會機構周年／自訂，
   填主角名同紀念日期，自動計第幾年、相伴幾多日；可自動搵嗰段日子嘅相，
   你確認先入片；可加紀念日提醒（自己加先提醒，唔會自動公開分享）。
4. 同一批相一齊出真 MP4 影片（伺服器 ffmpeg 背景製作，有進度、可取消）
   同紀念海報 PNG（A4 列印／4:5 分享）；成品自動存入相簿，可下載或建立分享連結。
5. 音樂只可用你自己上載嘅檔案，程式唔內置任何音樂；無音樂都得。
   旁白／字幕係之後批次，呢版未有。
6. 私密相要先輸入 PIN 再驗證先入到回顧；分享前記得檢查人物同地點。

Docker 版已內置 ffmpeg 同中文字體。直接安裝如果冇 ffmpeg，程式會老實提示
安裝方法（例如 `sudo apt install ffmpeg` 或 `brew install ffmpeg`），海報照樣用到。
資源上限可用環境變數調整：`RECAP_MAX_PHOTOS`（預設 60）、`RECAP_MAX_SECONDS`
（預設 180）、`RECAP_PARALLEL`（預設 1）。

## 功能（v0.2.0）
批量上傳（分段續傳、去重、報告、成批撤銷）、時間軸、相簿、標籤評分、
搜尋、當年今日、封存／私密 PIN、清理中心、批量整理同改日期、幻燈片連 TV 模式、
分享連結、Google Takeout／ZIP 匯入、外部資料夾匯入、多用戶隔離、
備份中心、QR 配對、WebDAV 上傳端點、繁／簡／英三語、一般／進階雙模式。

未有（誠實列明）：人臉識別、智能搜尋、原生手機背景自動備份、回顧旁白／字幕、
端對端加密同步。排期見 roadmap。

## 名稱候選（工作名，待定案）
1. **自家相簿 MemoryVault HK**（推薦：白話、長者一聽就明）
2. 留影寶庫 Keepsake Vault HK
3. 屋企相簿 HomeAlbum HK

商標／域名／社交帳號未正式查冊，公開採用前要查。

## English summary
MemoryVault HK is a free, ad-free, self-hosted private photo library.
Install with `docker compose up -d --build` or `./run.sh`, open
http://127.0.0.1:8080, and create the admin account. Photos stay on your
own device. Batch chunked uploads, albums, tags, sharing links, Takeout
import, a built-in 3-2-1 backup centre, recap films in five layouts with
anniversary mode and posters (server-side ffmpeg), and Traditional Chinese /
Simplified Chinese / English UI. MIT licensed.
