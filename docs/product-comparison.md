# 產品比較 — 自家相簿 MemoryVault HK

查核日期：2026-12-25。只借鑑模式，唔抄程式碼、介面素材、商標或文案。
價格以查核當日公開資料為準，購買前請再核實。

## 逐項比較

| 項目 | Immich | Ente Photos | PhotoPrism | Nextcloud Memories | Synology Photos | Google 相簿／iCloud | MemoryVault HK v0.2.0 |
|---|---|---|---|---|---|---|---|
| 定位 | 自架 Google 相簿代替，功能最齊 | 端對端加密雲端（亦可自架） | 自架 AI 相簿庫 | Nextcloud 內的相簿 App | Synology NAS 專用相簿 | 雲端相簿 | 香港長者／SEN 易用、自架、私人預設 |
| 功能 | 背景備份、人臉、CLIP 智能搜尋、地圖、回憶、partner sharing | 背景備份、人臉、語意搜尋、協作相簿、家庭計劃 | AI 標籤、人臉、地圖、強搜尋、RAW | 時間軸、人臉／物件（另裝 App）、地圖、HLS 轉碼、Takeout 匯入 | 人臉／物件、個人＋共享空間、自動上載 | AI 搜尋、回憶、分享最成熟 | 上載（批量分段續傳）、時間軸、相簿、標籤評分、回憶、清理中心、分享連結、Takeout 匯入、備份中心、**回顧影集五版型＋紀念日模式＋海報（v0.2.0 整合自家 RecapFilm）**；**未有**人臉／智能搜尋／背景備份 |
| 易用 | 接近 Google 相簿，但要維護多個 container | 接近一般雲端 App，唔使維護伺服器 | PWA 為主，冇原生手機 App，靠 PhotoSync 備份 | 要先有 Nextcloud，設定較多 | 有 NAS 時最省事 | 最省事 | 一般模式大字大掣、底部大上載掣、白話步驟；單一 container |
| 一般／進階雙模式 | 冇明確長者模式 | 冇明確長者模式 | 進階取向 | 進階取向 | 一般家庭取向 | 一般取向 | **有**：一般（大字大掣）／進階（雜湊、EXIF、備份排程） |
| 長者／SEN／不同人士 | 多語言；無障礙靠平台 | 多語言 | 多語言 | 多語言 | 多語言 | 多語言、無障礙成熟 | 繁／簡／英、鍵盤焦點、aria、減少動畫、低刺激幻燈片、TV 大字模式 |
| 價格 | 免費；可選支持者 key US$25/用戶或 US$100/伺服器，唔解鎖功能；硬件自付 | 10GB 免費；50GB US$2.49/月起（年繳折算），2TB US$19.99/月 | Community 免費；Essentials €2/月、Plus €6/月起 | 免費（Nextcloud 本身另計硬件） | 軟件免費，要買 Synology NAS | Google One／iCloud+ 月費 | 免費、冇廣告；硬件／硬碟自付 |
| 平台 | Docker Compose（4+ container）、iOS／Android App；建議 6GB RAM 起 | iOS／Android／桌面／Web；可自架全套 | 單一 Docker container、PWA、WebDAV | Nextcloud + PHP + DB + Redis + ffmpeg | 只限 Synology NAS（DSM 7+） | 全平台 | 單一 Docker container 或直接安裝；手機 PWA（加到主畫面）、Android share target、WebDAV 上傳端點 |
| 私隱 | 相片留自己伺服器，ML 本地運行 | 端對端加密，連 metadata 都加密；唔見密碼／復原碼可能救唔返 | 本地 AI，唔主動送去大公司 | 留自己 Nextcloud | 留自己 NAS；QuickConnect 經 Synology 中繼 | 相片喺 Google／Apple 雲端 | 留自己裝置；私人預設、分享頁唔顯示 GPS、SW 唔快取私人相、冇追蹤冇廣告；**未有**端對端加密 |
| 備份 | 官方強調 3-2-1，本身唔係備份；DB dump 唔包相片 | 雲端多副本（付費 3 份）；自架要自己備份 | 自己負責備份 | 自己負責備份 | NAS 備份工具另設 | 雲端副本，但帳戶風險仍在 | **備份中心內建**：紅黃綠燈、增量快照（硬連結去重）、SHA-256 manifest、保留代數、還原演練指引；異地加密用 restic／Borg／rclone crypt 可選整合 |
| 授權 | AGPL-3.0 | AGPL-3.0 | AGPL-3.0（付費版另有條款） | AGPL-3.0 | 專有軟件 | 專有服務 | MIT（原創實作） |

## 我哋嘅強項
- 回顧影片喺自己伺服器渲染（ffmpeg），唔使上傳雲端剪輯；紀念日範本＋海報一齊出，
  係其他自架相簿未見嘅組合。
- 香港用字繁體預設、長者／SEN 一般模式、底部大掣批量上傳，係其他產品冇刻意做嘅。
- 安裝最輕：單一 container 或直接安裝，唔使 PostgreSQL／Redis／Nextcloud 全套；舊 mini PC 都行到。
- 備份係核心而唔係事後指引：狀態燈、增量快照、完整性驗證、保留代數、還原演練。
- 私人預設、冇廣告、MIT 開源、原檔唔壓縮、去重同匯入報告清楚。

## 缺口（誠實列明，唔扮做到）
- 人臉識別、中文智能語意搜尋、OCR：第三批本地 AI 可選模組。
- 原生 iOS／Android 背景自動備份 App：第三批；iOS PWA 背景上傳受系統限制，現以 WebDAV／捷徑／檔案 App 後備。
- 端對端加密雲端同步、partner sharing、活動 QR 上載、地圖瀏覽、離線收藏、廣東話語音、2FA／Passkey、列印相簿 PDF：第二批。
- HEIC 可上載保留原檔（以檔案內容核對），但伺服器未必生成縮圖；Live Photo 配對、RAW+JPEG stacks 後續評估。
- 影片唔轉碼，播放靠瀏覽器支援格式。

## 定位同優化排隊
定位唔係「打敗 Immich」，而係畀香港家庭／長者一個**自己話事、易用、備份做得足**嘅自家相簿。
排隊：第一批（批量操作、標籤、回憶、私密封存、清理、幻燈片、匯出、健康預警）已入 v0.1.0；
第二批家人共享／活動 QR／地圖離線／廣東話語音／保安／列印／格式；
第三批本地 AI 同原生手機背景備份。詳見 `docs/roadmap.md`。

## 來源（查核 2026-12-25）
- Immich：https://immich.app/features 、https://docs.immich.app/install/docker-compose/
- Ente：https://ente.com/pricing 、https://github.com/ente/ente
- PhotoPrism：https://www.photoprism.app/features/
- Nextcloud Memories：https://github.com/pulsejet/memories 、https://memories.gallery/
- Synology Photos：https://www.synology.com/en-eu/dsm/7.3/software_spec/synology_photos
