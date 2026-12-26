#!/usr/bin/env python3
"""自家相簿 MemoryVault HK v0.2.0 — private, self-hosted photo library.
Original implementation. Photos stay on the owner's device/server.
"""
import hashlib, hmac, io, json, math, mimetypes, os, re, secrets, shutil, sqlite3, subprocess, tempfile, threading, time, zipfile
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path
from flask import (Flask, abort, flash, g, jsonify, redirect, render_template_string,
                   request, send_file, session, url_for)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

VERSION = "0.2.0"
BASE = Path(__file__).resolve().parent

# ---------------------------------------------------------------- i18n
T = {
"zh-Hant": dict(app="自家相簿", tagline="相片留在自己屋企，安心又私隱", photos="相片", albums="相簿", upload="上載", search="搜尋", settings="設定", trash="回收筒", favorites="收藏", login="登入", logout="登出", setup="首次設定", setup_intro="建立管理員帳戶。密碼只會以強雜湊儲存，唔會上傳去任何地方。", username="用戶名", display_name="顯示名稱", password="密碼", create_admin="建立管理員並開始", welcome="歡迎返嚟", login_intro="登入你嘅私人相簿", invalid_login="用戶名或密碼唔正確", locked="嘗試次數太多，請稍後再試", account_disabled="帳戶已停用，請聯絡管理員", no_photos="未有相片", no_photos_hint="撳「上載」加入第一批相片，佢哋只會存喺呢部裝置。", upload_now="立即上載", upload_title="上載相片／影片", upload_hint="可拖放檔案到呢度，或撳下面揀相。原檔會完整保留，重複檔案會自動略過。", choose_files="揀相片／影片", uploading="上載中…", upload_done="上載完成", search_hint="搜尋檔名、描述、相簿或日期（例如 2026-12）", search_btn="搜尋", all="全部", images="相片", videos="影片", results="個結果", create_album="建立相簿", album_name="相簿名稱", create="建立", no_albums="未有相簿", items="項", add_to_album="加入相簿", remove_from_album="由相簿移除", favorite="收藏", unfavorite="取消收藏", download="下載原檔", delete="刪除", restore="還原", delete_forever="永久刪除", confirm_delete="確定永久刪除？呢個動作唔可以復原。", description="描述", save="儲存", taken="拍攝日期", uploaded="上載日期", filename="檔名", size="大小", dimensions="尺寸", hash="SHA-256 雜湊", camera="相機", gps="GPS 位置", gps_warn="位置資料只會喺進階模式顯示畀你本人，分享頁唔會顯示。", share="分享", share_title="建立分享連結", share_days="有效日數", share_password="分享密碼（可留空）", create_share="建立連結", share_created="分享連結已建立，請即刻複製保存：", revoke="撤銷", shares="我嘅分享連結", expires="到期", revoked="已撤銷", active="有效", copy="複製", copied="已複製", shared_album="分享相簿", shared_photo="分享相片", enter_share_password="呢個分享需要密碼", open_share="開啟分享", share_invalid="連結無效、已到期或已撤銷", trash_hint="刪除嘅相片會先放喺呢度，唔會即刻消失。", trash_empty="回收筒係空嘅", import_title="匯入 Google Takeout／ZIP", import_hint="上載 Takeout ZIP，系統會讀取 JSON 日期同描述，資料夾會變成相簿，重複相片會略過。", choose_zip="揀 ZIP 檔案", import_btn="開始匯入", import_report="匯入報告", imported="成功匯入", skipped="略過（重複或不支援）", failed="失敗", settings_title="設定", language="語言", mode="使用模式", mode_general="一般模式（大字大掣）", mode_advanced="進階模式（顯示檔案資訊）", storage="儲存用量", version="版本", users="用戶管理", create_user="建立用戶", disable="停用", enable="啟用", admin="管理員", member="成員", backup="備份", backup_db="下載資料庫備份", backup_full="下載完整備份（資料庫＋原檔）", backup_hint="本程式唔係備份本身。請跟 3-2-1 原則：至少 3 份副本、2 種媒體、1 份異地。", general="一般", advanced="進階", back="返回", close="關閉", play_video="播放影片", photo="相片", video="影片", month_photos="張相片／影片", error_generic="發生錯誤，請再試一次", file_too_big="檔案太大", unsupported="不支援嘅檔案類型", duplicate="重複檔案，已略過", added="已加入", removed="已移除", saved="已儲存", user_created="用戶已建立", weak_password="密碼至少要 8 個字元", username_taken="用戶名已被使用", required="請填寫所有必填欄位", csrf_error="表單已過期，請重新載入再試", private_note="私人預設 · 冇廣告 · 相片唔會離開呢部裝置", install_hint="可由瀏覽器選單「加入主畫面」，好似 App 咁用。", today="今日", select_album="揀相簿", no_description="未有描述", edit_description="編輯描述", storage_photos="相片／影片", storage_originals="原檔總大小", roadmap_note="人臉識別、智能搜尋同手機背景自動備份係下一批功能，呢版未有，唔會扮做到。"),
"zh-Hans": dict(app="自家相册", tagline="照片留在自己家里，安心又私隐", photos="照片", albums="相册", upload="上传", search="搜索", settings="设置", trash="回收站", favorites="收藏", login="登录", logout="退出", setup="首次设置", setup_intro="建立管理员账户。密码只会以强哈希储存，不会上传到任何地方。", username="用户名", display_name="显示名称", password="密码", create_admin="建立管理员并开始", welcome="欢迎回来", login_intro="登录你的私人相册", invalid_login="用户名或密码不正确", locked="尝试次数太多，请稍后再试", account_disabled="账户已停用，请联系管理员", no_photos="还没有照片", no_photos_hint="点「上传」加入第一批照片，它们只会存在这台设备。", upload_now="立即上传", upload_title="上传照片／影片", upload_hint="可拖放档案到这里，或点下面选照片。原档会完整保留，重复档案会自动略过。", choose_files="选照片／影片", uploading="上传中…", upload_done="上传完成", search_hint="搜索档名、描述、相册或日期（例如 2026-12）", search_btn="搜索", all="全部", images="照片", videos="影片", results="个结果", create_album="建立相册", album_name="相册名称", create="建立", no_albums="还没有相册", items="项", add_to_album="加入相册", remove_from_album="从相册移除", favorite="收藏", unfavorite="取消收藏", download="下载原档", delete="删除", restore="还原", delete_forever="永久删除", confirm_delete="确定永久删除？此动作不可复原。", description="描述", save="保存", taken="拍摄日期", uploaded="上传日期", filename="档名", size="大小", dimensions="尺寸", hash="SHA-256 哈希", camera="相机", gps="GPS 位置", gps_warn="位置资料只会在进阶模式显示给你本人，分享页不会显示。", share="分享", share_title="建立分享链接", share_days="有效天数", share_password="分享密码（可留空）", create_share="建立链接", share_created="分享链接已建立，请立即复制保存：", revoke="撤销", shares="我的分享链接", expires="到期", revoked="已撤销", active="有效", copy="复制", copied="已复制", shared_album="分享相册", shared_photo="分享照片", enter_share_password="这个分享需要密码", open_share="开启分享", share_invalid="链接无效、已到期或已撤销", trash_hint="删除的照片会先放在这里，不会立即消失。", trash_empty="回收站是空的", import_title="汇入 Google Takeout／ZIP", import_hint="上传 Takeout ZIP，系统会读取 JSON 日期和描述，资料夹会变成相册，重复照片会略过。", choose_zip="选 ZIP 档案", import_btn="开始汇入", import_report="汇入报告", imported="成功汇入", skipped="略过（重复或不支持）", failed="失败", settings_title="设置", language="语言", mode="使用模式", mode_general="一般模式（大字大按钮）", mode_advanced="进阶模式（显示档案资讯）", storage="储存用量", version="版本", users="用户管理", create_user="建立用户", disable="停用", enable="启用", admin="管理员", member="成员", backup="备份", backup_db="下载数据库备份", backup_full="下载完整备份（数据库＋原档）", backup_hint="本程式不是备份本身。请跟 3-2-1 原则：至少 3 份副本、2 种媒体、1 份异地。", general="一般", advanced="进阶", back="返回", close="关闭", play_video="播放影片", photo="照片", video="影片", month_photos="张照片／影片", error_generic="发生错误，请再试一次", file_too_big="档案太大", unsupported="不支持的档案类型", duplicate="重复档案，已略过", added="已加入", removed="已移除", saved="已保存", user_created="用户已建立", weak_password="密码至少要 8 个字元", username_taken="用户名已被使用", required="请填写所有必填栏位", csrf_error="表单已过期，请重新载入再试", private_note="私人预设 · 没广告 · 照片不会离开这台设备", install_hint="可由浏览器菜单「加入主画面」，像 App 一样用。", today="今天", select_album="选相册", no_description="没有描述", edit_description="编辑描述", storage_photos="照片／影片", storage_originals="原档总大小", roadmap_note="人脸识别、智能搜索和手机背景自动备份是下一批功能，这一版还没有，不会假装做到。"),
"en": dict(app="MemoryVault HK", tagline="Your photos stay at home — private and calm", photos="Photos", albums="Albums", upload="Upload", search="Search", settings="Settings", trash="Trash", favorites="Favorites", login="Sign in", logout="Sign out", setup="First-time setup", setup_intro="Create the administrator account. Your password is stored only as a strong hash and is never uploaded anywhere.", username="Username", display_name="Display name", password="Password", create_admin="Create admin and start", welcome="Welcome back", login_intro="Sign in to your private library", invalid_login="Incorrect username or password", locked="Too many attempts. Please try again later.", account_disabled="This account is disabled. Please contact the administrator.", no_photos="No photos yet", no_photos_hint="Tap Upload to add your first photos. They stay on this device.", upload_now="Upload now", upload_title="Upload photos / videos", upload_hint="Drag files here, or choose below. Originals are kept intact and duplicates are skipped automatically.", choose_files="Choose photos / videos", uploading="Uploading…", upload_done="Upload complete", search_hint="Search filename, description, album or date (e.g. 2026-12)", search_btn="Search", all="All", images="Photos", videos="Videos", results="results", create_album="Create album", album_name="Album name", create="Create", no_albums="No albums yet", items="items", add_to_album="Add to album", remove_from_album="Remove from album", favorite="Favorite", unfavorite="Remove favorite", download="Download original", delete="Delete", restore="Restore", delete_forever="Delete forever", confirm_delete="Delete forever? This cannot be undone.", description="Description", save="Save", taken="Date taken", uploaded="Date uploaded", filename="Filename", size="Size", dimensions="Dimensions", hash="SHA-256 hash", camera="Camera", gps="GPS location", gps_warn="Location is shown only to you in Advanced mode, never on share pages.", share="Share", share_title="Create share link", share_days="Valid for (days)", share_password="Share password (optional)", create_share="Create link", share_created="Share link created — copy it now:", revoke="Revoke", shares="My share links", expires="Expires", revoked="Revoked", active="Active", copy="Copy", copied="Copied", shared_album="Shared album", shared_photo="Shared photo", enter_share_password="This share needs a password", open_share="Open share", share_invalid="This link is invalid, expired or revoked", trash_hint="Deleted photos wait here first — they do not vanish at once.", trash_empty="Trash is empty", import_title="Import Google Takeout / ZIP", import_hint="Upload a Takeout ZIP. JSON dates and descriptions are read, folders become albums, duplicates are skipped.", choose_zip="Choose ZIP file", import_btn="Start import", import_report="Import report", imported="Imported", skipped="Skipped (duplicate or unsupported)", failed="Failed", settings_title="Settings", language="Language", mode="Mode", mode_general="General mode (large text & buttons)", mode_advanced="Advanced mode (file details)", storage="Storage", version="Version", users="User management", create_user="Create user", disable="Disable", enable="Enable", admin="Administrator", member="Member", backup="Backup", backup_db="Download database backup", backup_full="Download full backup (database + originals)", backup_hint="This app is not a backup by itself. Follow 3-2-1: 3 copies, 2 media, 1 off-site.", general="General", advanced="Advanced", back="Back", close="Close", play_video="Play video", photo="Photo", video="Video", month_photos="photos / videos", error_generic="Something went wrong. Please try again.", file_too_big="File too large", unsupported="Unsupported file type", duplicate="Duplicate skipped", added="Added", removed="Removed", saved="Saved", user_created="User created", weak_password="Password must be at least 8 characters", username_taken="Username already taken", required="Please fill in all required fields", csrf_error="Form expired. Please reload and try again.", private_note="Private by default · No ads · Photos never leave this device", install_hint="Use your browser menu to Add to Home Screen and use it like an app.", today="Today", select_album="Choose album", no_description="No description", edit_description="Edit description", storage_photos="Photos / videos", storage_originals="Originals total size", roadmap_note="Face recognition, smart search and phone background backup are planned next — not in this version, and we will not pretend otherwise."),
}
LANGS = list(T.keys())

def lang():
    l = request.cookies.get("mv_lang") or session.get("lang") or "zh-Hant"
    return l if l in T else "zh-Hant"
def t(key):
    return T[lang()].get(key) or T["zh-Hant"].get(key) or key
def mode():
    m = request.cookies.get("mv_mode") or "general"
    return m if m in ("general", "advanced") else "general"

# ---------------------------------------------------------------- app/db
def create_app(data_dir=None, testing=False):
    app = Flask(__name__, static_folder=str(BASE / "static"), static_url_path="/static")
    data = Path(data_dir or os.environ.get("MEMORYVAULT_DATA") or (BASE / "data")).resolve()
    (data / "originals").mkdir(parents=True, exist_ok=True)
    (data / "thumbs").mkdir(parents=True, exist_ok=True)
    secret_file = data / ".secret_key"
    if os.environ.get("SECRET_KEY"):
        app.secret_key = os.environ["SECRET_KEY"]
    elif secret_file.exists():
        app.secret_key = secret_file.read_text().strip()
    else:
        app.secret_key = secrets.token_hex(32)
        secret_file.write_text(app.secret_key)
        try: secret_file.chmod(0o600)
        except OSError: pass
    app.config.update(
        DATA_DIR=data, DB_PATH=data / "memoryvault.db", TESTING=testing,
        MAX_UPLOAD_MB=int(os.environ.get("MAX_UPLOAD_MB", "200")),
        MAX_IMPORT_MB=int(os.environ.get("MAX_IMPORT_MB", "2048")),
        MAX_CONTENT_LENGTH=int(os.environ.get("MAX_IMPORT_MB", "2048")) * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "").lower() in ("1", "true", "yes"),
        PERMANENT_SESSION_LIFETIME=timedelta(days=14),
    )
    init_db(app)

    @app.before_request
    def _before():
        g.db = db_conn(app)
        g.user = None
        uid = session.get("uid")
        if uid:
            row = g.db.execute("SELECT * FROM users WHERE id=? AND is_active=1", (uid,)).fetchone()
            g.user = row
            if row is None: session.pop("uid", None)
        if "csrf" not in session: session["csrf"] = secrets.token_urlsafe(32)
        if request.method == "POST" and request.endpoint not in (None,):
            sent = request.form.get("csrf") or request.headers.get("X-CSRF-Token", "")
            if not hmac.compare_digest(str(sent), str(session.get("csrf", ""))):
                if request.path.startswith("/api/") or request.headers.get("X-Requested-With") == "fetch":
                    return jsonify(ok=False, error=t("csrf_error")), 400
                flash(t("csrf_error"), "error"); return redirect(request.referrer or url_for("index"))
    @app.teardown_request
    def _teardown(exc):
        db = g.pop("db", None)
        if db: db.close()
    @app.context_processor
    def _ctx():
        return dict(t=t, lang=lang(), mode=mode(), user=g.get("user"), csrf=session.get("csrf", ""), version=VERSION)
    register_routes(app)
    return app

def db_conn(app):
    conn = sqlite3.connect(app.config["DB_PATH"], timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON"); conn.execute("PRAGMA journal_mode=WAL")
    return conn

def init_db(app):
    conn = db_conn(app)
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
      display_name TEXT NOT NULL, pw_hash TEXT NOT NULL, is_admin INTEGER NOT NULL DEFAULT 0,
      is_active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS assets(id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id),
      sha256 TEXT NOT NULL, original_name TEXT NOT NULL, stored_rel TEXT NOT NULL, thumb_rel TEXT,
      mime TEXT NOT NULL, kind TEXT NOT NULL, size INTEGER NOT NULL, width INTEGER, height INTEGER,
      taken_at TEXT NOT NULL, uploaded_at TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',
      favorite INTEGER NOT NULL DEFAULT 0, trashed_at TEXT, exif_json TEXT NOT NULL DEFAULT '{}',
      UNIQUE(owner_id, sha256));
    CREATE TABLE IF NOT EXISTS albums(id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id),
      name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL,
      UNIQUE(owner_id, name));
    CREATE TABLE IF NOT EXISTS album_assets(album_id INTEGER NOT NULL REFERENCES albums(id) ON DELETE CASCADE,
      asset_id INTEGER NOT NULL REFERENCES assets(id) ON DELETE CASCADE, PRIMARY KEY(album_id, asset_id));
    CREATE TABLE IF NOT EXISTS shares(id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id),
      token_hash TEXT UNIQUE NOT NULL, asset_id INTEGER REFERENCES assets(id) ON DELETE CASCADE,
      album_id INTEGER REFERENCES albums(id) ON DELETE CASCADE, title TEXT NOT NULL DEFAULT '',
      pw_hash TEXT, expires_at TEXT, revoked INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS login_attempts(key TEXT PRIMARY KEY, count INTEGER NOT NULL, locked_until REAL NOT NULL DEFAULT 0);
    CREATE INDEX IF NOT EXISTS idx_assets_owner_taken ON assets(owner_id, trashed_at, taken_at DESC);
    CREATE TABLE IF NOT EXISTS asset_tags(asset_id INTEGER NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
      tag TEXT NOT NULL, PRIMARY KEY(asset_id, tag));
    """)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(assets)")}
    for col, ddl in (("rating", "INTEGER NOT NULL DEFAULT 0"), ("archived", "INTEGER NOT NULL DEFAULT 0"),
                     ("is_private", "INTEGER NOT NULL DEFAULT 0"), ("origin", "TEXT NOT NULL DEFAULT ''")):
        if col not in cols: conn.execute(f"ALTER TABLE assets ADD COLUMN {col} {ddl}")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS recap_jobs(id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id),
      title TEXT NOT NULL, layout TEXT NOT NULL, ratio TEXT NOT NULL, seconds_per REAL NOT NULL DEFAULT 2.5,
      fill TEXT NOT NULL DEFAULT 'blur', show_date INTEGER NOT NULL DEFAULT 1, show_desc INTEGER NOT NULL DEFAULT 1,
      cover_asset_id INTEGER, source_label TEXT NOT NULL DEFAULT '', asset_ids TEXT NOT NULL DEFAULT '[]',
      occasion TEXT NOT NULL DEFAULT '', names TEXT NOT NULL DEFAULT '', anniv_date TEXT NOT NULL DEFAULT '',
      blessing TEXT NOT NULL DEFAULT '', music_name TEXT NOT NULL DEFAULT '',
      status TEXT NOT NULL DEFAULT 'queued', progress INTEGER NOT NULL DEFAULT 0, message TEXT NOT NULL DEFAULT '',
      result_asset_id INTEGER, poster_asset_id INTEGER, created_at TEXT NOT NULL, finished_at TEXT);
    CREATE TABLE IF NOT EXISTS anniversaries(id INTEGER PRIMARY KEY, owner_id INTEGER NOT NULL REFERENCES users(id),
      occasion TEXT NOT NULL, names TEXT NOT NULL DEFAULT '', anniv_date TEXT NOT NULL,
      remind_days INTEGER NOT NULL DEFAULT 7, enabled INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
    """)
    ucols = {r[1] for r in conn.execute("PRAGMA table_info(users)")}
    if "pin_hash" not in ucols: conn.execute("ALTER TABLE users ADD COLUMN pin_hash TEXT")
    conn.commit(); conn.close()

def now_iso(): return datetime.now(timezone.utc).isoformat(timespec="seconds")
def human_size(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB": return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024

# ---------------------------------------------------------------- media
IMAGE_EXT = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".gif": "image/gif",
             ".webp": "image/webp", ".bmp": "image/bmp", ".heic": "image/heic", ".heif": "image/heif"}
VIDEO_EXT = {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm", ".m4v": "video/x-m4v"}
MAGIC = [(b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "image/png"),
         (b"GIF87a", "image/gif"), (b"GIF89a", "image/gif"), (b"BM", "image/bmp")]

def sniff_mime(path, ext):
    with open(path, "rb") as f: head = f.read(64)
    for magic, mime in MAGIC:
        if head.startswith(magic): return mime
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP": return "image/webp"
    if len(head) > 12 and head[4:8] == b"ftyp":
        brand = head[8:12].decode("latin1", "ignore")
        if brand.startswith(("heic", "heix", "mif1", "msf1", "heim")): return "image/heic"
        return "video/mp4"
    if head[:4] == b"\x1a\x45\xdf\xa3": return "video/webm"
    return None

def exif_info(path):
    info, taken, w, h = {}, None, None, None
    try:
        with Image.open(path) as im:
            w, h = im.size
            ex = im.getexif() or {}
            def s(v):
                try: return str(v)[:120]
                except Exception: return ""
            if ex.get(271): info["make"] = s(ex.get(271))
            if ex.get(272): info["model"] = s(ex.get(272))
            if ex.get(274): info["orientation"] = int(ex.get(274))
            for tag in (36867, 36868, 306):
                if ex.get(tag):
                    try:
                        taken = datetime.strptime(str(ex.get(tag)).strip(), "%Y:%m:%d %H:%M:%S").replace(tzinfo=timezone.utc).isoformat(timespec="seconds")
                        break
                    except ValueError: pass
            try:
                gps = ex.get_ifd(0x8825) if hasattr(ex, "get_ifd") else {}
            except Exception: gps = {}
            if gps:
                def dms(vals, ref):
                    try:
                        d = float(vals[0]) + float(vals[1]) / 60 + float(vals[2]) / 3600
                        return -d if ref in ("S", "W") else d
                    except Exception: return None
                lat = dms(gps.get(2, []), gps.get(1, "N")); lon = dms(gps.get(4, []), gps.get(3, "E"))
                if lat is not None and lon is not None:
                    info["gps"] = {"lat": round(lat, 6), "lon": round(lon, 6)}
    except Exception:
        pass
    return info, taken, w, h

def make_thumb(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        if im.mode not in ("RGB", "L"): im = im.convert("RGB")
        im.thumbnail((720, 720))
        im.save(dst, "JPEG", quality=82, optimize=True)

def store_asset(app, db, owner_id, src_path, original_name, description="", taken_override=None, album_id=None):
    """Validate + store one file. Returns (status, asset_id|None, message_key)."""
    ext = Path(original_name).suffix.lower()
    if ext not in IMAGE_EXT and ext not in VIDEO_EXT:
        return "skipped", None, "unsupported"
    size = Path(src_path).stat().st_size
    if size == 0: return "failed", None, "unsupported"
    if size > app.config["MAX_UPLOAD_MB"] * 1024 * 1024 and not taken_override:
        return "skipped", None, "file_too_big"
    mime = sniff_mime(src_path, ext)
    expected = IMAGE_EXT.get(ext) or VIDEO_EXT.get(ext)
    if mime is None: return "skipped", None, "unsupported"
    if ext in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp") and mime != expected:
        return "skipped", None, "unsupported"
    if ext in VIDEO_EXT and not mime.startswith("video/"):
        return "skipped", None, "unsupported"
    kind = "image" if ext in IMAGE_EXT else "video"
    if kind == "image" and ext not in (".heic", ".heif"):
        try:
            with Image.open(src_path) as im: im.verify()
        except Exception: return "failed", None, "unsupported"
    sha = hashlib.sha256()
    with open(src_path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""): sha.update(chunk)
    sha = sha.hexdigest()
    existing = db.execute("SELECT id FROM assets WHERE owner_id=? AND sha256=?", (owner_id, sha)).fetchone()
    if existing:
        if album_id:
            db.execute("INSERT OR IGNORE INTO album_assets VALUES(?,?)", (album_id, existing["id"])); db.commit()
        return "duplicate", existing["id"], "duplicate"
    info, taken, w, h = ({}, None, None, None)
    if kind == "image": info, taken, w, h = exif_info(src_path)
    taken = taken_override or taken or now_iso()
    rel = f"{owner_id}/{sha[:2]}/{sha}{ext}"
    dest = app.config["DATA_DIR"] / "originals" / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists(): shutil.copyfile(src_path, dest)
    thumb_rel = None
    if kind == "image" and ext not in (".heic", ".heif"):
        thumb_rel = f"{owner_id}/{sha}.jpg"
        try: make_thumb(dest, app.config["DATA_DIR"] / "thumbs" / thumb_rel)
        except Exception: thumb_rel = None
    safe_name = Path(original_name).name[:180] or f"{sha}{ext}"
    cur = db.execute("""INSERT INTO assets(owner_id,sha256,original_name,stored_rel,thumb_rel,mime,kind,size,
      width,height,taken_at,uploaded_at,description,exif_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
      (owner_id, sha, safe_name, rel, thumb_rel, mime, kind, size, w, h, taken, now_iso(),
       (description or "")[:2000], json.dumps(info, ensure_ascii=False)))
    if album_id:
        db.execute("INSERT OR IGNORE INTO album_assets VALUES(?,?)", (album_id, cur.lastrowid))
    db.commit()
    return "imported", cur.lastrowid, "added"

def asset_path(app, asset):
    p = (app.config["DATA_DIR"] / "originals" / asset["stored_rel"]).resolve()
    root = (app.config["DATA_DIR"] / "originals").resolve()
    if root not in p.parents: abort(404)
    return p

# ---------------------------------------------------------------- backup core
BACKUP_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS backup_destinations(id INTEGER PRIMARY KEY, name TEXT NOT NULL,
  kind TEXT NOT NULL, path TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS backup_runs(id INTEGER PRIMARY KEY, destination_id INTEGER,
  destination_name TEXT NOT NULL DEFAULT '', kind TEXT NOT NULL DEFAULT 'manual',
  status TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT, files INTEGER NOT NULL DEFAULT 0,
  bytes INTEGER NOT NULL DEFAULT 0, message TEXT NOT NULL DEFAULT '', snapshot TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS app_settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""
def ensure_backup_tables(db):
    db.executescript(BACKUP_TABLES_SQL); db.commit()
def get_setting(db, key, default=""):
    ensure_backup_tables(db)
    r = db.execute("SELECT value FROM app_settings WHERE key=?", (key,)).fetchone()
    return r["value"] if r else default
def set_setting(db, key, value):
    ensure_backup_tables(db)
    db.execute("INSERT INTO app_settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value))); db.commit()

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""): h.update(chunk)
    return h.hexdigest()

def create_backup(app, dest_root, kind="manual", destination_id=None, destination_name=""):
    """Incremental snapshot: unchanged originals are hard-linked from the previous
    snapshot when possible (same filesystem), otherwise copied. DB via backup API."""
    data = app.config["DATA_DIR"]; dest_root = Path(dest_root).expanduser()
    if not dest_root.is_absolute(): raise ValueError("destination must be an absolute path")
    dest_root.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    snap = dest_root / f"memoryvault-backup-{stamp}"
    n = 1
    while snap.exists(): n += 1; snap = dest_root / f"memoryvault-backup-{stamp}-{n}"
    (snap / "originals").mkdir(parents=True)
    prev = None
    snaps = sorted([p for p in dest_root.glob("memoryvault-backup-*") if p.is_dir() and p != snap])
    if snaps: prev = snaps[-1]
    prev_manifest = {}
    if prev and (prev / "manifest.json").exists():
        try:
            for e in json.loads((prev / "manifest.json").read_text(encoding="utf-8")).get("files", []):
                prev_manifest[e["path"]] = e
        except Exception: prev_manifest = {}
    entries, total = [], 0
    for src in sorted((data / "originals").rglob("*")):
        if not src.is_file(): continue
        rel = "originals/" + src.relative_to(data / "originals").as_posix()
        dst = snap / rel; dst.parent.mkdir(parents=True, exist_ok=True)
        digest = sha256_file(src); size = src.stat().st_size
        linked = False
        if prev and prev_manifest.get(rel, {}).get("sha256") == digest and (prev / rel).exists():
            try: os.link(prev / rel, dst); linked = True
            except OSError: linked = False
        if not linked: shutil.copyfile(src, dst)
        entries.append({"path": rel, "sha256": digest, "size": size, "hardlinked": linked}); total += size
    # consistent DB snapshot (never copy a live DB file)
    db_dst = snap / "memoryvault.db"
    src_conn = sqlite3.connect(app.config["DB_PATH"]); dst_conn = sqlite3.connect(db_dst)
    with dst_conn: src_conn.backup(dst_conn)
    dst_conn.close(); src_conn.close()
    entries.append({"path": "memoryvault.db", "sha256": sha256_file(db_dst), "size": db_dst.stat().st_size})
    config = {"app": "MemoryVault HK", "version": VERSION, "created_at": now_iso(),
              "thumbs_included": False, "thumbs_note": "Thumbnails are rebuildable and excluded.",
              "secrets_included": False, "secrets_note": ".env / secret key / backup password are NOT in this backup. Keep them separately, offline."}
    (snap / "config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    entries.append({"path": "config.json", "sha256": sha256_file(snap / "config.json"), "size": (snap / "config.json").stat().st_size})
    manifest = {"created_at": now_iso(), "kind": kind, "files": entries}
    (snap / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (snap / "RESTORE.txt").write_text(
        "MemoryVault HK restore\n1) Install the app (Docker or direct).\n"
        "2) Stop the app. Copy memoryvault.db and originals/ into the data folder.\n"
        "3) Start the app; thumbnails rebuild automatically.\n"
        "4) Verify with: python scripts/verify_backup.py <this folder>\n", encoding="utf-8")
    ok, checked, errors = verify_backup(snap)
    if not ok: raise RuntimeError("backup verification failed: " + "; ".join(errors[:3]))
    return {"snapshot": str(snap), "files": len(entries), "bytes": total, "verified_files": checked}

def verify_backup(snap):
    snap = Path(snap); errors, checked = [], 0
    mf = snap / "manifest.json"
    if not mf.exists(): return False, 0, ["manifest.json missing"]
    try: entries = json.loads(mf.read_text(encoding="utf-8")).get("files", [])
    except Exception as e: return False, 0, [f"manifest unreadable: {e}"]
    for e in entries:
        p = snap / e["path"]
        if not p.exists(): errors.append(f"missing {e['path']}"); continue
        if sha256_file(p) != e["sha256"]: errors.append(f"hash mismatch {e['path']}"); continue
        checked += 1
    return not errors, checked, errors

def restore_backup(snap, target_data):
    snap, target = Path(snap), Path(target_data)
    ok, checked, errors = verify_backup(snap)
    if not ok: raise RuntimeError("verify failed: " + "; ".join(errors[:3]))
    (target / "originals").mkdir(parents=True, exist_ok=True); (target / "thumbs").mkdir(parents=True, exist_ok=True)
    for src in (snap / "originals").rglob("*"):
        if src.is_file():
            dst = target / "originals" / src.relative_to(snap / "originals")
            dst.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(src, dst)
    shutil.copyfile(snap / "memoryvault.db", target / "memoryvault.db")
    return checked

def prune_backups(dest_root, keep_daily=7, keep_weekly=4, keep_monthly=6):
    dest_root = Path(dest_root)
    snaps = sorted([p for p in dest_root.glob("memoryvault-backup-*") if p.is_dir()], reverse=True)
    keep, seen_week, seen_month = set(), set(), set()
    for i, p in enumerate(snaps):
        if i < keep_daily: keep.add(p); continue
        m = re.search(r"(\d{4})(\d{2})(\d{2})", p.name)
        if not m: keep.add(p); continue
        d = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        wk = d.strftime("%G-%V"); mo = d.strftime("%Y-%m")
        if wk not in seen_week and len(seen_week) < keep_weekly:
            seen_week.add(wk); keep.add(p); continue
        if mo not in seen_month and len(seen_month) < keep_monthly:
            seen_month.add(mo); keep.add(p); continue
    removed = []
    for p in snaps:
        if p not in keep and p.parent.resolve() == dest_root.resolve() and p.name.startswith("memoryvault-backup-"):
            shutil.rmtree(p); removed.append(p.name)
    return removed

def backup_status(db):
    ensure_backup_tables(db)
    dests = db.execute("SELECT * FROM backup_destinations WHERE enabled=1").fetchall()
    runs = db.execute("SELECT * FROM backup_runs ORDER BY id DESC LIMIT 20").fetchall()
    last_ok = db.execute("SELECT * FROM backup_runs WHERE status='success' ORDER BY id DESC LIMIT 1").fetchone()
    ok_dests = {r["destination_id"] for r in db.execute(
        "SELECT DISTINCT destination_id FROM backup_runs WHERE status='success' AND finished_at>=?",
        ((datetime.now(timezone.utc) - timedelta(hours=48)).isoformat(timespec="seconds"),)).fetchall()}
    offsite = any(d["kind"] in ("cloud", "offline") and d["id"] in ok_dests for d in dests)
    if len(ok_dests) >= 2 and offsite: light = "green"
    elif last_ok: light = "yellow"
    else: light = "red"
    return dict(dests=dests, runs=runs, last_ok=last_ok, light=light, offsite=offsite, ok_count=len(ok_dests))

def run_backup_recorded(app, db, dest):
    ensure_backup_tables(db)
    cur = db.execute("INSERT INTO backup_runs(destination_id,destination_name,kind,status,started_at) VALUES(?,?,?,?,?)",
                     (dest["id"], dest["name"], "manual", "running", now_iso())); db.commit()
    run_id = cur.lastrowid
    try:
        result = create_backup(app, dest["path"], "manual", dest["id"], dest["name"])
        removed = prune_backups(dest["path"], int(get_setting(db, "keep_daily", "7")),
                                int(get_setting(db, "keep_weekly", "4")), int(get_setting(db, "keep_monthly", "6")))
        db.execute("UPDATE backup_runs SET status='success',finished_at=?,files=?,bytes=?,snapshot=?,message=? WHERE id=?",
                   (now_iso(), result["files"], result["bytes"], result["snapshot"],
                    f"verified {result['verified_files']} files; pruned {len(removed)} old snapshots", run_id)); db.commit()
        return True, result
    except Exception as e:
        db.execute("UPDATE backup_runs SET status='failed',finished_at=?,message=? WHERE id=?",
                   (now_iso(), str(e)[:500], run_id)); db.commit()
        return False, str(e)

# ---------------------------------------------------------------- recap film
# Integrated from Kenny's own RecapFilm HK concepts (five layouts, one-tap auto,
# no-crop fill, cover/title/end cards). Original server-side implementation;
# no third-party code, music or assets bundled. Music is user-supplied only.
RT = {
"zh-Hant": dict(recap="回顧影集", recap_intro="揀相、揀版型，一鍵整成回顧影片同紀念海報。相片只喺你部伺服器處理，唔上傳第三方。",
 auto_make="一鍵自動製作", make="開始製作影片", layout="版型", ratio="比例", seconds="每張秒數", fill="填邊方式",
 fill_blur="唔裁切・模糊填邊", fill_color="唔裁切・純色填邊", fill_cover="填滿（或裁邊）",
 title="標題", subtitle="副題／祝福語", show_date="顯示日期", show_desc="顯示說明", cover="封面相",
 music="背景音樂（自己上載，可留空）", music_note="只用你自己有權使用嘅音樂；程式唔內置任何音樂。無音樂都得。",
 poster_a4="海報 PNG（A4 列印）", poster_45="海報 PNG（4:5 分享）", preview="預覽", jobs="我嘅回顧影集",
 queued="排隊中", running="製作中", done="完成", failed="失敗", cancelled="已取消", cancel="取消製作",
 no_ffmpeg="伺服器未安裝 ffmpeg，暫時整唔到影片。Docker 版已內置；直接安裝請先安裝 ffmpeg（例如 sudo apt install ffmpeg / brew install ffmpeg）再重試。海報仍然可以匯出。",
 need_photos="請至少揀 2 張相片", too_many="相片太多，已超出上限", private_blocked="有私密相片未解鎖：請先去「私密」輸入 PIN 再驗證，先可以加入回顧。",
 share_warn="分享前請檢查相入面嘅人物同地點係咪適合公開畀人睇；分享連結可設到期同密碼。",
 anniversary="紀念日模式", occasion="場合", names="主角名（例如：阿明 ❤ 阿珍）", anniv_date="紀念日期",
 remind="提前提醒（日）", save_anniv="儲存紀念日提醒", remind_off="唔提醒", upcoming="就快到紀念日，要唔要整回顧？",
 find_photos="自動搵相", date_from="由", date_to="至", tag="標籤", confirm_pick="搵到嘅相會先剔好畀你確認，唔會自動入片。",
 step1="1 揀場合／相片", step2="2 揀版型", step3="3 生成影片＋海報", years_together="相伴 {days} 日",
 nth_year="第 {n} 年", today_anniv="今日就係紀念日！", days_until="仲有 {n} 日", source="來源",
 result_saved="成品已存入你嘅相簿", poster_saved="海報已存入相簿", voice_later="旁白／字幕係之後批次，呢版未有，唔會扮做到。",
 order_hint="進階：改數字排次序，唔剔就唔入片。", font_size="字體大小", tone="色調"),
"zh-Hans": dict(recap="回顾影集", recap_intro="选照片、选版型，一键做成回顾影片和纪念海报。照片只在你的服务器处理，不上传第三方。",
 auto_make="一键自动制作", make="开始制作影片", layout="版型", ratio="比例", seconds="每张秒数", fill="填边方式",
 fill_blur="不裁切・模糊填边", fill_color="不裁切・纯色填边", fill_cover="填满（或裁边）",
 title="标题", subtitle="副题／祝福语", show_date="显示日期", show_desc="显示说明", cover="封面照片",
 music="背景音乐（自己上传，可留空）", music_note="只用你自己有权使用的音乐；程式不内置任何音乐。无音乐也可以。",
 poster_a4="海报 PNG（A4 列印）", poster_45="海报 PNG（4:5 分享）", preview="预览", jobs="我的回顾影集",
 queued="排队中", running="制作中", done="完成", failed="失败", cancelled="已取消", cancel="取消制作",
 no_ffmpeg="服务器未安装 ffmpeg，暂时做不了影片。Docker 版已内置；直接安装请先安装 ffmpeg（例如 sudo apt install ffmpeg / brew install ffmpeg）再重试。海报仍然可以汇出。",
 need_photos="请至少选 2 张照片", too_many="照片太多，已超出上限", private_blocked="有私密照片未解锁：请先去「私密」输入 PIN 再验证，才可以加入回顾。",
 share_warn="分享前请检查照片里的人物和地点是否适合公开；分享链接可设到期和密码。",
 anniversary="纪念日模式", occasion="场合", names="主角名（例如：阿明 ❤ 阿珍）", anniv_date="纪念日期",
 remind="提前提醒（日）", save_anniv="保存纪念日提醒", remind_off="不提醒", upcoming="快到纪念日了，要不要做回顾？",
 find_photos="自动找照片", date_from="由", date_to="至", tag="标签", confirm_pick="找到的照片会先勾好给你确认，不会自动入片。",
 step1="1 选场合／照片", step2="2 选版型", step3="3 生成影片＋海报", years_together="相伴 {days} 日",
 nth_year="第 {n} 年", today_anniv="今天就是纪念日！", days_until="还有 {n} 日", source="来源",
 result_saved="成品已存入你的相册", poster_saved="海报已存入相册", voice_later="旁白／字幕是之后批次，这一版还没有，不会假装做到。",
 order_hint="进阶：改数字排次序，不勾就不入片。", font_size="字体大小", tone="色调"),
"en": dict(recap="Recap Film", recap_intro="Pick photos and a layout; make a recap video and keepsake poster in one tap. Photos are processed only on your server.",
 auto_make="One-tap auto make", make="Make video", layout="Layout", ratio="Ratio", seconds="Seconds per photo", fill="Fill style",
 fill_blur="No crop · blurred fill", fill_color="No crop · solid fill", fill_cover="Fill frame (may crop)",
 title="Title", subtitle="Subtitle / blessing", show_date="Show dates", show_desc="Show captions", cover="Cover photo",
 music="Background music (your own upload, optional)", music_note="Use only music you have rights to; none is bundled. Silence is fine.",
 poster_a4="Poster PNG (A4 print)", poster_45="Poster PNG (4:5 share)", preview="Preview", jobs="My recap films",
 queued="Queued", running="Rendering", done="Done", failed="Failed", cancelled="Cancelled", cancel="Cancel render",
 no_ffmpeg="ffmpeg is not installed on this server, so video cannot be rendered yet. The Docker image includes it; for direct installs, install ffmpeg first (e.g. sudo apt install ffmpeg / brew install ffmpeg). Posters still work.",
 need_photos="Please choose at least 2 photos", too_many="Too many photos — over the limit", private_blocked="Some selected photos are private and locked: unlock Private with your PIN first.",
 share_warn="Before sharing, check the people and places in the film are OK to show others; share links can expire and use a password.",
 anniversary="Anniversary mode", occasion="Occasion", names="Names (e.g. Ming ❤ Jan)", anniv_date="Anniversary date",
 remind="Remind me (days before)", save_anniv="Save anniversary reminder", remind_off="No reminder", upcoming="An anniversary is coming — make a recap?",
 find_photos="Find photos for me", date_from="From", date_to="To", tag="Tag", confirm_pick="Found photos are pre-ticked for your confirmation — nothing is added automatically.",
 step1="1 Occasion / photos", step2="2 Layout", step3="3 Make video + poster", years_together="{days} days together",
 nth_year="Year {n}", today_anniv="Today is the day!", days_until="{n} days to go", source="Source",
 result_saved="Saved to your library", poster_saved="Poster saved to library", voice_later="Voiceover/subtitles come in a later batch — not in this version.",
 order_hint="Advanced: edit numbers to reorder; untick to exclude.", font_size="Text size", tone="Tone"),
}
def rt(k): return RT[lang()].get(k) or RT["zh-Hant"].get(k) or k

RECAP_LAYOUTS = ("calendar", "mosaic", "diary", "floating", "flip")
LAYOUT_NAMES = {
 "zh-Hant": {"calendar": "月曆", "mosaic": "照片拼字", "diary": "格子日記", "floating": "漂浮照片", "flip": "翻頁"},
 "zh-Hans": {"calendar": "月历", "mosaic": "照片拼字", "diary": "格子日记", "floating": "漂浮照片", "flip": "翻页"},
 "en": {"calendar": "Calendar", "mosaic": "Photo mosaic", "diary": "Grid diary", "floating": "Floating photos", "flip": "Page flip"},
}
# occasion templates: layout / tone suggestion, title + blessing examples (editable)
OCCASIONS = {
 "wedding":   dict(layout="floating", tone="#b5546c", icon="💍",
   title={"zh-Hant": "結婚紀念日", "zh-Hans": "结婚纪念日", "en": "Wedding Anniversary"},
   blessing={"zh-Hant": "願我哋年年今日，都記得當初嘅承諾。", "zh-Hans": "愿我们年年今日，都记得当初的承诺。", "en": "May we remember our promise, year after year."}),
 "dating":    dict(layout="diary", tone="#e07856", icon="💕",
   title={"zh-Hant": "拍拖紀念日", "zh-Hans": "拍拖纪念日", "en": "Dating Anniversary"},
   blessing={"zh-Hant": "多謝你，令平凡日子都變得特別。", "zh-Hans": "多谢你，让平凡日子都变得特别。", "en": "Thank you for making ordinary days special."}),
 "birthday":  dict(layout="mosaic", tone="#e8a33d", icon="🎂",
   title={"zh-Hant": "生日快樂", "zh-Hans": "生日快乐", "en": "Happy Birthday"},
   blessing={"zh-Hant": "祝身體健康、心想事成、笑口常開！", "zh-Hans": "祝身体健康、心想事成、笑口常开！", "en": "Wishing you health, joy and many smiles!"}),
 "baby":      dict(layout="calendar", tone="#7fb3d5", icon="👶",
   title={"zh-Hant": "BB 成長紀念", "zh-Hans": "宝宝成长纪念", "en": "Baby Milestone"},
   blessing={"zh-Hant": "願你健康快樂，慢慢長大。", "zh-Hans": "愿你健康快乐，慢慢长大。", "en": "Grow healthy and happy, little one."}),
 "graduation":dict(layout="flip", tone="#2e6f8e", icon="🎓",
   title={"zh-Hant": "畢業快樂", "zh-Hans": "毕业快乐", "en": "Happy Graduation"},
   blessing={"zh-Hant": "前程似錦，勇敢追夢！", "zh-Hans": "前程似锦，勇敢追梦！", "en": "Bright future ahead — chase your dreams!"}),
 "retirement":dict(layout="floating", tone="#0f5132", icon="🌿",
   title={"zh-Hant": "榮休誌慶", "zh-Hans": "荣休誌庆", "en": "Happy Retirement"},
   blessing={"zh-Hant": "多謝多年付出，祝退休生活悠然自在。", "zh-Hans": "多谢多年付出，祝退休生活悠然自在。", "en": "Thank you for years of service — enjoy a peaceful retirement."}),
 "church":    dict(layout="calendar", tone="#6b5b95", icon="⛪",
   title={"zh-Hant": "周年感恩", "zh-Hans": "周年感恩", "en": "Anniversary Thanksgiving"},
   blessing={"zh-Hant": "感恩同行，願祝福滿滿。", "zh-Hans": "感恩同行，愿祝福满满。", "en": "Grateful for the journey together."}),
 "custom":    dict(layout="diary", tone="#0f5132", icon="✨",
   title={"zh-Hant": "紀念日", "zh-Hans": "纪念日", "en": "Anniversary"},
   blessing={"zh-Hant": "值得記住嘅一日。", "zh-Hans": "值得记住的一天。", "en": "A day worth remembering."}),
}

def _anniv_day(year, month, day):
    """Anniversary date in a given year; 29 Feb is observed on 28 Feb in non-leap years."""
    try:
        return datetime(year, month, day).date()
    except ValueError:
        return datetime(year, month, 28).date()

def anniversary_info(date_str, today=None):
    """Years completed, days together, next date and days until. Pure + testable."""
    start = datetime.strptime(str(date_str)[:10], "%Y-%m-%d").date()
    today = today or datetime.now().date()
    days_together = (today - start).days
    this_year = _anniv_day(today.year, start.month, start.day)
    if today >= this_year:
        years = today.year - start.year
        next_date = _anniv_day(today.year + 1, start.month, start.day)
        is_today = today == this_year and years > 0 or (today == start)
    else:
        years = today.year - start.year - 1
        next_date = this_year
        is_today = False
    if today == start:
        years, is_today = 0, True
        next_date = _anniv_day(today.year + 1, start.month, start.day)
    return dict(start=start.isoformat(), years=max(years, 0), days_together=days_together,
                next_date=next_date.isoformat(), days_until=(next_date - today).days,
                is_today=bool(is_today), upcoming_year=max(years, 0) + (0 if is_today and years > 0 else 1))

def recap_limits():
    return dict(max_photos=int(os.environ.get("RECAP_MAX_PHOTOS", "60")),
                max_seconds=int(os.environ.get("RECAP_MAX_SECONDS", "180")),
                parallel=max(1, int(os.environ.get("RECAP_PARALLEL", "1"))))

_recap_semaphore = threading.BoundedSemaphore(recap_limits()["parallel"])
_recap_procs = {}
_recap_lock = threading.Lock()

def _font(size, bold=False):
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc" if bold else "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/System/Library/Fonts/PingFang.ttc",
        "C:/Windows/Fonts/msjh.ttc" if bold else "C:/Windows/Fonts/msjh.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try: return ImageFont.truetype(path, size)
            except Exception: pass
    return ImageFont.load_default()

def _hex_rgb(h, default=(15, 81, 50)):
    try:
        h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    except Exception: return default

def _load_photo(path, max_side=1600):
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im.thumbnail((max_side, max_side))
        return im.copy()

def _fit(photo, w, h, fill="blur", tone=(15, 81, 50)):
    """Return w×h image: cover-crop, blurred fill (no crop) or solid fill (no crop)."""
    if fill == "cover":
        return ImageOps.fit(photo, (w, h), Image.LANCZOS)
    if fill == "blur":
        bg = ImageOps.fit(photo, (w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(28))
        bg = Image.blend(bg, Image.new("RGB", (w, h), (0, 0, 0)), 0.18)
    else:
        bg = Image.new("RGB", (w, h), tuple(min(255, c + 190) for c in tone))
    fg = photo.copy(); fg.thumbnail((w, h), Image.LANCZOS)
    bg.paste(fg, ((w - fg.width) // 2, (h - fg.height) // 2))
    return bg

def _clean_text(text):
    """Strip emoji/symbols the bundled CJK font cannot render (avoid tofu boxes)."""
    text = str(text or "").replace("❤", "·").replace("♥", "·")
    return "".join(ch for ch in text if ord(ch) < 0x2500 or 0x3400 <= ord(ch) <= 0x9FFF
                   or 0xF900 <= ord(ch) <= 0xFAFF or 0xFF00 <= ord(ch) <= 0xFFEF
                   or ch in "，。！？、；：「」『』（）【】·…—")

def _wrap(draw, text, font, max_w):
    text = _clean_text(text)
    lines, line = [], ""
    for ch in str(text or ""):
        if draw.textlength(line + ch, font=font) > max_w and line:
            lines.append(line); line = ch
        else: line += ch
    if line: lines.append(line)
    return lines[:4]

def _caption(img, text, tone, big=False):
    if not text: return img
    d = ImageDraw.Draw(img, "RGBA"); w, h = img.size
    font = _font(max(26, w // 18) if big else max(22, w // 24), bold=big)
    lines = _wrap(d, text, font, w - 80)
    lh = font.size + 10; box_h = lh * len(lines) + 28
    d.rectangle([0, h - box_h, w, h], fill=(0, 0, 0, 150))
    y = h - box_h + 14
    for ln in lines:
        tw = d.textlength(ln, font=font)
        d.text(((w - tw) / 2, y), ln, font=font, fill=(255, 255, 255)); y += lh
    return img

def _title_card(cover, w, h, title, subtitle, tone, fill):
    img = _fit(cover, w, h, "blur" if fill != "color" else "color", tone) if cover else Image.new("RGB", (w, h), tone)
    img = Image.blend(img, Image.new("RGB", (w, h), (0, 0, 0)), 0.32)
    d = ImageDraw.Draw(img)
    tf = _font(max(44, w // 11), bold=True); sf = _font(max(26, w // 22))
    lines = _wrap(d, title, tf, w - 100); lh = tf.size + 14
    total = lh * len(lines) + (sf.size + 30 if subtitle else 0)
    y = (h - total) // 2
    for ln in lines:
        tw = d.textlength(ln, font=tf); d.text(((w - tw) / 2, y), ln, font=tf, fill=(255, 255, 255)); y += lh
    if subtitle:
        for ln in _wrap(d, subtitle, sf, w - 120):
            tw = d.textlength(ln, font=sf); d.text(((w - tw) / 2, y + 8), ln, font=sf, fill=(255, 236, 200)); y += sf.size + 8
    return img

def _grid_page(photos, metas, w, h, title, tone, cols, caption_mode, show_date, show_desc):
    img = Image.new("RGB", (w, h), (255, 250, 242)); d = ImageDraw.Draw(img)
    head = max(70, h // 12)
    d.rectangle([0, 0, w, head], fill=tone)
    tf = _font(max(30, w // 20), bold=True)
    tw = d.textlength(title, font=tf); d.text(((w - tw) / 2, (head - tf.size) / 2), title, font=tf, fill=(255, 255, 255))
    rows = math.ceil(len(photos) / cols); pad = 14
    cw = (w - pad * (cols + 1)) // cols; ch = (h - head - pad * (rows + 1)) // rows
    cf = _font(max(20, w // 34))
    for i, (ph, meta) in enumerate(zip(photos, metas)):
        x = pad + (i % cols) * (cw + pad); y = head + pad + (i // cols) * (ch + pad)
        cell = ImageOps.fit(ph, (cw, ch), Image.LANCZOS); img.paste(cell, (x, y))
        label = ""
        if caption_mode == "calendar" and meta.get("day"): label = str(meta["day"])
        elif caption_mode == "diary":
            bits = []
            if show_date and meta.get("date"): bits.append(meta["date"])
            if show_desc and meta.get("desc"): bits.append(meta["desc"])
            label = " ".join(bits)
        if label:
            d.rectangle([x, y + ch - cf.size - 16, x + cw, y + ch], fill=(0, 0, 0))
            d.text((x + 8, y + ch - cf.size - 9), label[:28], font=cf, fill=(255, 255, 255))
    return img

def build_recap_scenes(photos, metas, opts):
    """Return list of (PIL image, duration_seconds). Five distinct layouts."""
    ratio = opts["ratio"]; w, h = {"9:16": (720, 1280), "1:1": (960, 960), "16:9": (1280, 720)}[ratio]
    tone = _hex_rgb(opts.get("tone") or "#0f5132"); sp = float(opts["seconds_per"])
    title, subtitle = opts["title"], opts.get("blessing") or ""
    cover = photos[opts.get("cover_index", 0)] if photos else None
    scenes = [(_title_card(cover, w, h, title, subtitle, tone, opts["fill"]), max(2.0, sp))]
    layout = opts["layout"]
    if layout in ("calendar", "mosaic", "diary"):
        per = 12 if layout == "calendar" else 9 if layout == "mosaic" else 4
        cols = 3 if ratio != "16:9" else 4
        if layout == "diary": cols = 2 if ratio != "16:9" else 4
        for i in range(0, len(photos), per):
            chunk, cm = photos[i:i+per], metas[i:i+per]
            head = title
            if layout == "calendar" and cm and cm[0].get("month"): head = cm[0]["month"]
            page = _grid_page(chunk, cm, w, h, head, tone, cols,
                              "calendar" if layout == "calendar" else "diary" if layout == "diary" else "none",
                              opts["show_date"], opts["show_desc"])
            if layout == "mosaic":
                d = ImageDraw.Draw(page, "RGBA"); bf = _font(max(60, w // 7), bold=True)
                big = (opts.get("big_text") or title)[:8]
                tw = d.textlength(big, font=bf)
                d.rectangle([(w-tw)/2-24, h//2-bf.size//2-18, (w+tw)/2+24, h//2+bf.size//2+18], fill=(0,0,0,110))
                d.text(((w-tw)/2, h//2-bf.size//2), big, font=bf, fill=(255,255,255))
            scenes.append((page, max(2.5, sp * min(len(chunk), 4) / 2)))
    elif layout == "floating":
        for i, (ph, meta) in enumerate(zip(photos, metas)):
            bg = Image.new("RGB", (w, h), tuple(min(255, c + 175) for c in tone))
            d = ImageDraw.Draw(bg); yf = _font(max(70, w // 6), bold=True)
            year = (meta.get("date") or "")[:4] or title[:4]
            tw = d.textlength(year, font=yf)
            d.text(((w-tw)/2, h//14), year, font=yf, fill=tone)
            card_w, card_h = int(w*0.78), int(h*0.62)
            card = Image.new("RGB", (card_w, card_h), (255,255,255))
            inner = _fit(ph, card_w-36, card_h-110, opts["fill"], tone); card.paste(inner, (18, 18))
            cap = " ".join(x for x in [(meta.get("date") if opts["show_date"] else ""),
                                       (meta.get("desc") if opts["show_desc"] else "")] if x)
            if cap:
                cd = ImageDraw.Draw(card); cf = _font(max(24, w//28))
                cd.text((24, card_h-72), cap[:30], font=cf, fill=(60,60,60))
            card = card.rotate(-2.5 if i % 2 == 0 else 2.5, expand=True, fillcolor=tuple(min(255,c+175) for c in tone))
            bg.paste(card, ((w-card.width)//2, (h-card.height)//2 + h//16))
            scenes.append((bg, sp))
    else:  # flip
        for i, (ph, meta) in enumerate(zip(photos, metas)):
            img = Image.new("RGB", (w, h), (243, 234, 214)); d = ImageDraw.Draw(img)
            spine = max(26, w//22); d.rectangle([0,0,spine,h], fill=tone)
            page_w, page_h = w-spine-56, h-150
            inner = _fit(ph, page_w, page_h, opts["fill"], tone)
            img.paste(inner, (spine+28, 56))
            cap = " ".join(x for x in [(meta.get("date") if opts["show_date"] else ""),
                                       (meta.get("desc") if opts["show_desc"] else "")] if x)
            cf = _font(max(24, w//28))
            if cap: d.text((spine+32, h-82), cap[:34], font=cf, fill=(70,60,40))
            d.text((w-90, h-82), f"{i+1}/{len(photos)}", font=cf, fill=(70,60,40))
            scenes.append((img, sp))
    scenes.append((_title_card(cover, w, h, subtitle or title, title if subtitle else "", tone, opts["fill"]), max(2.0, sp)))
    return scenes

def make_poster(photos, metas, opts, size="4:5"):
    w, h = (1240, 1754) if size == "a4" else (1080, 1350)
    tone = _hex_rgb(opts.get("tone") or "#0f5132")
    img = Image.new("RGB", (w, h), (255, 250, 242)); d = ImageDraw.Draw(img)
    tf = _font(w // 14, bold=True); sf = _font(w // 27)
    title_lines = _wrap(d, opts["title"], tf, w - 110)
    bless_lines = _wrap(d, opts.get("blessing") or "", sf, w - 140)[:2]
    head = max(int(h * 0.18), 50 + len(title_lines) * (tf.size + 10) + len(bless_lines) * (sf.size + 8) + 36)
    d.rectangle([0, 0, w, head], fill=tone)
    y = 42
    for ln in title_lines:
        tw = d.textlength(ln, font=tf); d.text(((w-tw)/2, y), ln, font=tf, fill=(255,255,255)); y += tf.size + 10
    for ln in bless_lines:
        tw = d.textlength(ln, font=sf); d.text(((w-tw)/2, y+4), ln, font=sf, fill=(255,236,200)); y += sf.size + 8
    grid_photos = photos[:12]; cols = 3; rows = math.ceil(len(grid_photos)/cols) or 1
    pad = 22; top = head + pad; bottom = h - int(h*0.07)
    cw = (w - pad*(cols+1))//cols; ch = (bottom-top-pad*(rows-1))//rows
    for i, ph in enumerate(grid_photos):
        x = pad + (i%cols)*(cw+pad); yy = top + (i//cols)*(ch+pad)
        img.paste(ImageOps.fit(ph, (cw, ch), Image.LANCZOS), (x, yy))
    foot = _clean_text(opts.get("footer") or "MemoryVault HK · 回顧影集")
    ff = _font(w//30); tw = d.textlength(foot, font=ff)
    d.text(((w-tw)/2, h-int(h*0.055)), foot, font=ff, fill=tone)
    return img

def _job_update(app, job_id, **fields):
    db = db_conn(app)
    sets = ",".join(f"{k}=?" for k in fields)
    db.execute(f"UPDATE recap_jobs SET {sets} WHERE id=?", list(fields.values()) + [job_id])
    db.commit(); db.close()

def run_recap_job(app, job_id, music_path=None):
    """Background render: scenes -> ffmpeg MP4 -> store in owner's library."""
    with _recap_semaphore:
        db = db_conn(app)
        job = db.execute("SELECT * FROM recap_jobs WHERE id=?", (job_id,)).fetchone(); db.close()
        if not job or job["status"] == "cancelled": return
        tmpdir = app.config["DATA_DIR"] / "recap_tmp" / str(job_id)
        try:
            if not shutil.which("ffmpeg"):
                raise RuntimeError("ffmpeg not installed on server")
            _job_update(app, job_id, status="running", progress=5, message="preparing")
            ids = json.loads(job["asset_ids"])
            db = db_conn(app); assets = []
            for aid in ids:
                a = db.execute("SELECT * FROM assets WHERE id=? AND owner_id=? AND trashed_at IS NULL",
                               (aid, job["owner_id"])).fetchone()
                if not a: raise RuntimeError("photo no longer available")
                assets.append(a)
            db.close()
            photos, metas = [], []
            for a in assets:
                photos.append(_load_photo(asset_path(app, a)))
                taken = (a["taken_at"] or "")[:10]
                metas.append(dict(date=taken, month=taken[:7], day=int(taken[8:10]) if len(taken) == 10 else None,
                                  desc=a["description"] or ""))
            cover_index = ids.index(job["cover_asset_id"]) if job["cover_asset_id"] in ids else 0
            opts = dict(layout=job["layout"], ratio=job["ratio"], seconds_per=job["seconds_per"],
                        fill=job["fill"], show_date=bool(job["show_date"]), show_desc=bool(job["show_desc"]),
                        title=job["title"], blessing=job["blessing"],
                        tone=(OCCASIONS.get(job["occasion"]) or {}).get("tone", "#0f5132"),
                        cover_index=cover_index,
                        big_text=(job["anniv_date"] or "")[:4] or job["title"])
            scenes = build_recap_scenes(photos, metas, opts)
            total_dur = sum(d for _, d in scenes)
            if total_dur > recap_limits()["max_seconds"] + 10:
                raise RuntimeError("film too long")
            tmpdir.mkdir(parents=True, exist_ok=True)
            lines = []
            for i, (img, dur) in enumerate(scenes):
                p = tmpdir / f"scene-{i:03d}.jpg"; img.save(p, "JPEG", quality=88)
                lines.append(f"file '{p}'\nduration {dur:.2f}")
                _job_update(app, job_id, progress=5 + int(35 * (i+1) / len(scenes)), message="scenes")
            lines.append(f"file '{tmpdir}/scene-{len(scenes)-1:03d}.jpg'")
            concat = tmpdir / "concat.txt"; concat.write_text("\n".join(lines))
            out = tmpdir / "recap.mp4"
            cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat)]
            if music_path and Path(music_path).exists():
                cmd += ["-stream_loop", "-1", "-i", str(music_path)]
            else:
                cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
            cmd += ["-map", "0:v", "-map", "1:a", "-vf", "fps=24,format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
                    "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart",
                    "-progress", "pipe:1", "-nostats", str(out)]
            _job_update(app, job_id, progress=45, message="encoding")
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            with _recap_lock: _recap_procs[job_id] = proc
            tail = []
            for line in proc.stdout:
                tail.append(line.strip()); tail = tail[-8:]
                if line.startswith("out_time_ms="):
                    try:
                        done_s = int(line.split("=")[1]) / 1_000_000
                        pct = 45 + min(50, int(50 * done_s / max(total_dur, 1)))
                        _job_update(app, job_id, progress=pct, message="encoding")
                    except ValueError: pass
                db = db_conn(app)
                st = db.execute("SELECT status FROM recap_jobs WHERE id=?", (job_id,)).fetchone()["status"]; db.close()
                if st == "cancelled":
                    proc.terminate(); break
            proc.wait(timeout=60)
            try: proc.stdout.close()
            except Exception: pass
            with _recap_lock: _recap_procs.pop(job_id, None)
            db = db_conn(app)
            st = db.execute("SELECT status FROM recap_jobs WHERE id=?", (job_id,)).fetchone()["status"]; db.close()
            if st == "cancelled":
                _job_update(app, job_id, progress=0, message="cancelled", finished_at=now_iso()); return
            if proc.returncode != 0 or not out.exists() or out.stat().st_size == 0:
                raise RuntimeError("ffmpeg failed: " + " ".join(tail)[-300:])
            # store film + 4:5 poster into owner's library
            db = db_conn(app)
            safe_title = re.sub(r"[^\w\- ]+", "", job["title"], flags=re.UNICODE).strip()[:60] or "recap"
            desc = f"回顧影集 · {job['source_label']} · {len(ids)} photos"
            if job["occasion"]: desc += f" · {job['occasion']} {job['anniv_date']}"
            status, result_id, _m = store_asset(app, db, job["owner_id"], str(out),
                f"{safe_title}-recap.mp4", description=desc, taken_override=now_iso())
            if not result_id: raise RuntimeError("could not store film")
            db.execute("UPDATE assets SET origin='recap' WHERE id=?", (result_id,))
            for tag in ("回顧影集", "recap"):
                db.execute("INSERT OR IGNORE INTO asset_tags VALUES(?,?)", (result_id, tag))
            poster = make_poster(photos, metas, dict(opts, footer=f"{job['title']} · MemoryVault HK"), "4:5")
            poster_path = tmpdir / "poster.png"; poster.save(poster_path, "PNG")
            _ps, poster_id, _pm = store_asset(app, db, job["owner_id"], str(poster_path),
                f"{safe_title}-poster.png", description=desc + " · poster", taken_override=now_iso())
            if poster_id:
                db.execute("UPDATE assets SET origin='recap-poster' WHERE id=?", (poster_id,))
                for tag in ("回顧海報", "recap"):
                    db.execute("INSERT OR IGNORE INTO asset_tags VALUES(?,?)", (poster_id, tag))
            db.commit(); db.close()
            _job_update(app, job_id, status="done", progress=100, message="done",
                        result_asset_id=result_id, poster_asset_id=poster_id, finished_at=now_iso())
        except Exception as e:
            _job_update(app, job_id, status="failed", message=str(e)[:400], finished_at=now_iso())
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
            if music_path:
                try: os.unlink(music_path)
                except OSError: pass


# ---------------------------------------------------------------- templates
BT = {
"zh-Hant": dict(backup_center="備份中心", green="備份健康：已有本地＋異地副本", yellow="備份未完整：未做到 3-2-1", red="未有成功備份，請盡快設定", last_ok="上次成功備份", never="從未", destinations="備份目的地", add_dest="新增目的地", dest_name="名稱（例如：外置硬碟）", dest_kind="類型", dest_path="絕對路徑（例如 /mnt/backup/memoryvault）", local="本地／外置硬碟", nas="NAS", cloud="異地加密雲端（用戶自選）", offline="離線硬碟（異地保存）", backup_now="即刻備份", schedule="每日自動備份", schedule_hour="每日時間（0–23 時）", retention="保留代數", daily="每日保留", weekly="每週保留", monthly="每月保留", runs="備份紀錄", status="狀態", success="成功", failed="失敗", running="進行中", free_space="目的地剩餘空間", warn_same="注意：第二隻 SSD 喺同一部機唔算異地；同步唔等於備份；回收筒唔等於備份。", warn_secret="備份加密密碼／復原碼要自己離線保存，唔好入聊天、唔好同備份放埋一齊。唔見咗，加密備份可能永遠開唔返。", save_settings="儲存備份設定", enable_schedule="啟用每日排程", no_dest="未設定目的地 — 未完成 3-2-1，唔好當已備份。", copies="已驗證副本目的地", drill="還原演練：定期抽查還原到臨時資料夾，核對數量同雜湊。"),
"zh-Hans": dict(backup_center="备份中心", green="备份健康：已有本地＋异地副本", yellow="备份未完整：未做到 3-2-1", red="还没有成功备份，请尽快设置", last_ok="上次成功备份", never="从未", destinations="备份目的地", add_dest="新增目的地", dest_name="名称（例如：外置硬盘）", dest_kind="类型", dest_path="绝对路径（例如 /mnt/backup/memoryvault）", local="本地／外置硬盘", nas="NAS", cloud="异地加密云端（用户自选）", offline="离线硬盘（异地保存）", backup_now="立即备份", schedule="每日自动备份", schedule_hour="每日时间（0–23 时）", retention="保留代数", daily="每日保留", weekly="每周保留", monthly="每月保留", runs="备份记录", status="状态", success="成功", failed="失败", running="进行中", free_space="目的地剩余空间", warn_same="注意：第二只 SSD 在同一台机不算异地；同步不等于备份；回收站不等于备份。", warn_secret="备份加密密码／复原码要自己离线保存，不要入聊天、不要和备份放一起。遗失后，加密备份可能永远打不开。", save_settings="保存备份设置", enable_schedule="启用每日排程", no_dest="未设置目的地 — 未完成 3-2-1，不要当已备份。", copies="已验证副本目的地", drill="还原演练：定期抽查还原到临时资料夹，核对数量和哈希。"),
"en": dict(backup_center="Backup centre", green="Backup healthy: local + off-site copies exist", yellow="Backup incomplete: 3-2-1 not yet met", red="No successful backup yet — set one up soon", last_ok="Last successful backup", never="Never", destinations="Backup destinations", add_dest="Add destination", dest_name="Name (e.g. External drive)", dest_kind="Type", dest_path="Absolute path (e.g. /mnt/backup/memoryvault)", local="Local / external drive", nas="NAS", cloud="Off-site encrypted cloud (your choice)", offline="Offline drive (stored off-site)", backup_now="Back up now", schedule="Daily automatic backup", schedule_hour="Daily hour (0–23)", retention="Retention", daily="Keep daily", weekly="Keep weekly", monthly="Keep monthly", runs="Backup history", status="Status", success="Success", failed="Failed", running="Running", free_space="Free space at destination", warn_same="Note: a second SSD in the same machine is not off-site; sync is not backup; the trash is not backup.", warn_secret="Keep the backup encryption password / recovery code offline, never in chat and never with the backup. If lost, an encrypted backup may never open again.", save_settings="Save backup settings", enable_schedule="Enable daily schedule", no_dest="No destination set — 3-2-1 is not complete. Do not treat this as backed up.", copies="Verified copy destinations", drill="Restore drill: regularly restore to a temporary folder and check counts and hashes."),
}
def bt(k): return BT[lang()].get(k) or BT["zh-Hant"].get(k) or k

BASE_HTML = """<!doctype html><html lang="{{ lang }}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{{ title }} · {{ t('app') }}</title>
<link rel="manifest" href="/manifest.webmanifest"><link rel="icon" href="/static/icons/favicon.png">
<meta name="theme-color" content="#0f5132"><link rel="stylesheet" href="/static/app.css"></head>
<body class="mode-{{ mode }}">
<header class="topbar"><a class="brand" href="/"><img src="/static/icons/icon-192.png" alt="" width="34" height="34"><span>{{ t('app') }}</span></a>
{% if user %}<form class="top-search" action="/search" role="search"><input name="q" type="search" placeholder="{{ t('search_hint') }}" aria-label="{{ t('search') }}"></form>{% endif %}
<div class="top-actions">
<select id="langSelect" aria-label="{{ t('language') }}">
<option value="zh-Hant" {% if lang=='zh-Hant' %}selected{% endif %}>繁體</option>
<option value="zh-Hans" {% if lang=='zh-Hans' %}selected{% endif %}>简体</option>
<option value="en" {% if lang=='en' %}selected{% endif %}>EN</option></select>
<button id="modeToggle" type="button" aria-label="{{ t('mode') }}">{{ t('general') if mode=='general' else t('advanced') }}</button>
{% if user %}<form method="post" action="/logout"><input type="hidden" name="csrf" value="{{ csrf }}"><button type="submit">{{ t('logout') }}</button></form>{% endif %}
</div></header>
<main class="wrap">
{% with msgs=get_flashed_messages(with_categories=true) %}{% for cat,msg in msgs %}<div class="flash {{cat}}" role="status">{{ msg }}</div>{% endfor %}{% endwith %}
{{ body|safe }}
<p class="private-note">{{ t('private_note') }} · v{{ version }}</p>
</main>
{% if user %}<nav class="bottom-nav" aria-label="main">
<a href="/" class="{{ 'on' if nav=='photos' }}">{{ t('photos') }}</a>
<a href="/albums" class="{{ 'on' if nav=='albums' }}">{{ t('albums') }}</a>
<a href="/upload" class="upload-btn {{ 'on' if nav=='upload' }}" aria-label="{{ t('upload') }}">＋<span>{{ t('upload') }}</span></a>
<a href="/search" class="{{ 'on' if nav=='search' }}">{{ t('search') }}</a>
<a href="/settings" class="{{ 'on' if nav=='settings' }}">{{ t('settings') }}</a></nav>{% endif %}
<script>window.MV={csrf:{{ csrf|tojson }},lang:{{ lang|tojson }},mode:{{ mode|tojson }},
strings:{uploading:{{ t('uploading')|tojson }},copied:{{ t('copied')|tojson }},confirmDelete:{{ t('confirm_delete')|tojson }}}}</script>
<script src="/static/app.js"></script></body></html>"""

def page(title, body, nav=""):
    return render_template_string(BASE_HTML, title=title, body=body, nav=nav)

def esc(s):
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))

def asset_card(a, share_token=None):
    if share_token:
        thumb = f"/share/{share_token}/thumb/{a['id']}"; link = f"/share/{share_token}/view/{a['id']}"
    else:
        thumb = f"/thumb/{a['id']}"; link = f"/asset/{a['id']}"
    fav = "★" if a["favorite"] else ""
    if a["kind"] == "video":
        media = f'<span class="video-badge" aria-label="{esc(t("play_video"))}">▶</span>'
    else: media = ""
    return (f'<a class="card" href="{link}" title="{esc(a["description"])}"><img loading="lazy" src="{thumb}" alt="{esc(a["original_name"])}">'
            f'{media}<span class="card-meta"><span>{esc(a["original_name"])}</span><span>{fav}</span></span></a>')

def grid(assets, share_token=None):
    if not assets:
        return f'<div class="empty"><div class="empty-icon">🖼️</div><h2>{t("no_photos")}</h2><p>{t("no_photos_hint")}</p><a class="btn primary big" href="/upload">{t("upload_now")}</a></div>'
    return '<div class="grid">' + "".join(asset_card(a, share_token) for a in assets) + "</div>"

def login_required(fn):
    @wraps(fn)
    def wrap(*a, **kw):
        if not g.user: return redirect(url_for("login"))
        return fn(*a, **kw)
    return wrap
def admin_required(fn):
    @wraps(fn)
    def wrap(*a, **kw):
        if not g.user: return redirect(url_for("login"))
        if not g.user["is_admin"]: abort(403)
        return fn(*a, **kw)
    return wrap
def own_asset(asset_id):
    a = g.db.execute("SELECT * FROM assets WHERE id=? AND owner_id=?", (asset_id, g.user["id"])).fetchone()
    if not a: abort(404)
    return a
def own_album(album_id):
    a = g.db.execute("SELECT * FROM albums WHERE id=? AND owner_id=?", (album_id, g.user["id"])).fetchone()
    if not a: abort(404)
    return a

# ---------------------------------------------------------------- routes
def register_routes(app):
    @app.route("/healthz")
    def healthz(): return jsonify(ok=True, version=VERSION)
    @app.route("/manifest.webmanifest")
    def manifest():
        return jsonify(name="自家相簿 MemoryVault HK", short_name="自家相簿", start_url="/",
            display="standalone", background_color="#fffaf2", theme_color="#0f5132",
            icons=[{"src": "/static/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
                   {"src": "/static/icons/icon-512.png", "sizes": "512x512", "type": "image/png"}],
            share_target={"action": "/share-target", "method": "POST", "enctype": "multipart/form-data",
                          "params": {"files": [{"name": "files", "accept": ["image/*", "video/*"]}]}})
    @app.route("/sw.js")
    def sw():
        return send_file(BASE / "static" / "sw.js", mimetype="application/javascript")
    @app.route("/set-lang/<code>")
    def set_lang(code):
        if code not in LANGS: abort(404)
        session["lang"] = code
        resp = redirect(request.referrer or "/")
        resp.set_cookie("mv_lang", code, max_age=31536000, samesite="Lax"); return resp
    @app.route("/set-mode/<code>")
    def set_mode(code):
        if code not in ("general", "advanced"): abort(404)
        resp = redirect(request.referrer or "/")
        resp.set_cookie("mv_mode", code, max_age=31536000, samesite="Lax"); return resp

    @app.route("/setup", methods=["GET", "POST"])
    def setup():
        if g.db.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]:
            return redirect(url_for("login"))
        if request.method == "POST":
            username = request.form.get("username", "").strip().lower()
            display = request.form.get("display_name", "").strip() or username
            pw = request.form.get("password", "")
            if not username or not pw: flash(t("required"), "error")
            elif len(pw) < 8: flash(t("weak_password"), "error")
            else:
                g.db.execute("INSERT INTO users(username,display_name,pw_hash,is_admin,created_at) VALUES(?,?,?,?,?)",
                    (username, display, generate_password_hash(pw, method="scrypt"), 1, now_iso())); g.db.commit()
                session.clear(); session["csrf"] = secrets.token_urlsafe(32)
                session["uid"] = g.db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()["id"]
                session.permanent = True; return redirect("/")
        body = f"""<section class="hero"><img class="hero-icon" src="/static/icons/icon-512.png" alt="">
        <h1>{t('app')}</h1><p class="tagline">{t('tagline')}</p><h2>{t('setup')}</h2><p>{t('setup_intro')}</p>
        <form method="post" class="form"><input type="hidden" name="csrf" value="{session['csrf']}">
        <label>{t('username')}<input name="username" required autocomplete="username"></label>
        <label>{t('display_name')}<input name="display_name" autocomplete="name"></label>
        <label>{t('password')}<input name="password" type="password" required minlength="8" autocomplete="new-password"></label>
        <button class="btn primary big" type="submit">{t('create_admin')}</button></form>
        <p class="hint">{t('install_hint')}</p></section>"""
        return page(t("setup"), body)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if not g.db.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]:
            return redirect(url_for("setup"))
        if g.user: return redirect("/")
        if request.method == "POST":
            ensure_backup_tables(g.db)
            username = request.form.get("username", "").strip().lower(); pw = request.form.get("password", "")
            key = f"{request.remote_addr}:{username}"
            row = g.db.execute("SELECT * FROM login_attempts WHERE key=?", (key,)).fetchone()
            if row and row["locked_until"] > time.time():
                flash(t("locked"), "error")
            else:
                user = g.db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
                if user and not user["is_active"]:
                    flash(t("account_disabled"), "error")
                elif user and check_password_hash(user["pw_hash"], pw):
                    g.db.execute("DELETE FROM login_attempts WHERE key=?", (key,)); g.db.commit()
                    session.clear(); session["csrf"] = secrets.token_urlsafe(32)
                    session["uid"] = user["id"]; session.permanent = True; return redirect("/")
                else:
                    count = (row["count"] + 1) if row else 1
                    locked = time.time() + 300 if count >= 5 else 0
                    g.db.execute("INSERT INTO login_attempts VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET count=?,locked_until=?",
                                 (key, count, locked, count, locked)); g.db.commit()
                    flash(t("locked") if locked else t("invalid_login"), "error")
        body = f"""<section class="hero"><img class="hero-icon" src="/static/icons/icon-512.png" alt="">
        <h1>{t('welcome')}</h1><p class="tagline">{t('login_intro')}</p>
        <form method="post" class="form"><input type="hidden" name="csrf" value="{session['csrf']}">
        <label>{t('username')}<input name="username" required autocomplete="username"></label>
        <label>{t('password')}<input name="password" type="password" required autocomplete="current-password"></label>
        <button class="btn primary big" type="submit">{t('login')}</button></form></section>"""
        return page(t("login"), body)

    @app.route("/logout", methods=["POST"])
    def logout():
        session.clear(); return redirect(url_for("login"))

    @app.route("/")
    @login_required
    def index():
        assets = g.db.execute("SELECT * FROM assets WHERE owner_id=? AND trashed_at IS NULL AND archived=0 AND is_private=0 ORDER BY taken_at DESC, id DESC LIMIT 600",
                              (g.user["id"],)).fetchall()
        if not assets:
            return page(t("photos"), f'<h1 class="page-title">{t("photos")}</h1>' + grid([]), "photos")
        groups, order = {}, []
        for a in assets:
            key = (a["taken_at"] or "")[:7] or "—"
            if key not in groups: groups[key] = []; order.append(key)
            groups[key].append(a)
        banners = "".join(f'<div class="flash" role="status">{occ["icon"]} {rt("upcoming")} '
                          f'<a href="/recap">{esc(r["names"] or occ["title"][lang()])}</a></div>'
                          for r, info, occ in anniversary_banners())
        body = f'<h1 class="page-title">{t("photos")}</h1>' + banners + home_tools()
        for key in order:
            body += f'<h2 class="month">{esc(key)} <span>{len(groups[key])} {t("month_photos")}</span></h2>' + grid(groups[key])
        return page(t("photos"), body, "photos")

    @app.route("/albums", methods=["GET", "POST"])
    @login_required
    def albums():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            if not name: flash(t("required"), "error")
            else:
                try:
                    g.db.execute("INSERT INTO albums(owner_id,name,created_at) VALUES(?,?,?)", (g.user["id"], name[:120], now_iso())); g.db.commit()
                    flash(t("added"), "ok")
                except sqlite3.IntegrityError: flash(t("username_taken"), "error")
            return redirect("/albums")
        rows = g.db.execute("""SELECT al.*, COUNT(aa.asset_id) n,
            (SELECT asset_id FROM album_assets WHERE album_id=al.id ORDER BY asset_id DESC LIMIT 1) cover
            FROM albums al LEFT JOIN album_assets aa ON aa.album_id=al.id
            WHERE al.owner_id=? GROUP BY al.id ORDER BY al.name""", (g.user["id"],)).fetchall()
        cards = ""
        for r in rows:
            cover = f'<img loading="lazy" src="/thumb/{r["cover"]}" alt="">' if r["cover"] else '<span class="album-empty">🗂️</span>'
            cards += f'<a class="album-card" href="/albums/{r["id"]}">{cover}<strong>{esc(r["name"])}</strong><span>{r["n"]} {t("items")}</span></a>'
        if not rows: cards = f'<div class="empty"><h2>{t("no_albums")}</h2></div>'
        body = f"""<h1 class="page-title">{t('albums')}</h1><div class="album-grid">{cards}</div>
        <form method="post" class="inline-form"><input type="hidden" name="csrf" value="{session['csrf']}">
        <label class="sr-only" for="albumName">{t('album_name')}</label>
        <input id="albumName" name="name" placeholder="{t('album_name')}" required>
        <button class="btn primary" type="submit">＋ {t('create_album')}</button></form>"""
        return page(t("albums"), body, "albums")

    @app.route("/albums/<int:album_id>")
    @login_required
    def album_detail(album_id):
        al = own_album(album_id)
        assets = g.db.execute("""SELECT a.* FROM assets a JOIN album_assets aa ON aa.asset_id=a.id
            WHERE aa.album_id=? AND a.owner_id=? AND a.trashed_at IS NULL ORDER BY a.taken_at DESC""",
            (album_id, g.user["id"])).fetchall()
        body = f"""<a class="back" href="/albums">← {t('albums')}</a><h1 class="page-title">{esc(al['name'])}</h1>
        <p>{len(assets)} {t('items')}</p>
        <p><a class="btn primary big" href="/recap?album_id={album_id}">🎬 {rt('recap')}</a></p>
        {share_form(album_id=album_id)}{grid(assets)}"""
        return page(al["name"], body, "albums")

    @app.route("/upload", methods=["GET"])
    @login_required
    def upload_page():
        albums_rows = g.db.execute("SELECT * FROM albums WHERE owner_id=? ORDER BY name", (g.user["id"],)).fetchall()
        opts = "".join(f'<option value="{r["id"]}">{esc(r["name"])}</option>' for r in albums_rows)
        steps = {"zh-Hant": "1 揀相 → 2 開始上傳 → 3 完成", "zh-Hans": "1 选照片 → 2 开始上传 → 3 完成",
                 "en": "1 Choose → 2 Upload → 3 Done"}[lang()]
        body = f"""<h1 class="page-title">{t('upload_title')}</h1><p class="steps">{steps}</p>
        <div id="dropZone" class="drop"><p>{t('upload_hint')}</p>
        <div class="actions center">
        <label class="btn primary big" for="fileInput">🖼️ {t('choose_files')}</label>
        <label class="btn big" for="cameraInput">📷</label>
        <label class="btn big" for="folderInput">📁</label></div>
        <input id="fileInput" type="file" multiple accept="image/*,video/*,.heic,.heif" class="sr-only">
        <input id="cameraInput" type="file" accept="image/*,video/*" capture="environment" class="sr-only">
        <input id="folderInput" type="file" multiple webkitdirectory class="sr-only">
        <div class="panel queue-opts">
        <label>{t('select_album')}<select id="upAlbum"><option value="">—</option>{opts}</select></label>
        <label>Tag<input id="upTags" placeholder="family, travel"></label>
        <label>{t('description')}<input id="upDesc"></label>
        <label class="check"><input type="checkbox" id="wifiOnly"> Wi-Fi only</label>
        <label class="advanced-only">Parallel<select id="upParallel">
        <option>1</option><option selected>2</option><option>3</option><option>4</option></select></label>
        </div>
        <div id="queueList" aria-live="polite"></div>
        <div class="progress-wrap"><div id="totalBar" class="progress"></div></div>
        <p id="queueStatus" role="status"></p>
        <div class="actions center">
        <button class="btn primary big" id="startUpload" type="button">▶ {t('upload')}</button>
        <button class="btn big" id="pauseUpload" type="button">⏸</button>
        <button class="btn big" id="retryUpload" type="button">↻</button>
        <button class="btn big" id="undoBatch" type="button" hidden>↩ {t('trash')}</button></div>
        <p class="hint">JPEG · PNG · HEIC/HEIF · WebP · GIF · MP4 · MOV · WebM — {t('private_note')}</p></div>
        <section class="panel"><h2>📱 QR</h2>
        <form method="post" action="/pair/new"><input type="hidden" name="csrf" value="{session['csrf']}">
        <button class="btn big" type="submit">QR</button></form>
        <p class="hint">iOS: PWA background upload is limited by iOS; keep this page open, or use Files / Shortcuts. Android share target is supported.</p></section>
        <section class="panel"><h2>{t('import_title')}</h2><p>{t('import_hint')}</p>
        <form method="post" action="/import" enctype="multipart/form-data" class="form">
        <input type="hidden" name="csrf" value="{session['csrf']}">
        <label>{t('choose_zip')}<input type="file" name="zipfile" accept=".zip" required></label>
        <button class="btn" type="submit">{t('import_btn')}</button></form></section>
        {'<section class="panel advanced-only"><h2>📁</h2><form method="post" action="/import-folder" class="form"><input type="hidden" name="csrf" value="%s"><label>Path<input name="path" placeholder="/mnt/photos" required></label><button class="btn" type="submit">Import folder (copy)</button></form></section>' % session['csrf'] if g.user['is_admin'] else ''}"""
        return page(t("upload"), body, "upload")

    @app.route("/api/upload", methods=["POST"])
    @login_required
    def api_upload():
        files = request.files.getlist("files")
        if not files: return jsonify(ok=False, error=t("required")), 400
        results = []
        for f in files:
            if not f.filename: continue
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(f.filename).suffix.lower()) as tmp:
                f.save(tmp.name); tmp_path = tmp.name
            try:
                status, aid, msg = store_asset(app, g.db, g.user["id"], tmp_path, f.filename)
                results.append({"name": Path(f.filename).name, "status": status, "id": aid, "message": t(msg)})
            finally: os.unlink(tmp_path)
        return jsonify(ok=True, results=results,
                       imported=sum(1 for r in results if r["status"] == "imported"),
                       skipped=sum(1 for r in results if r["status"] != "imported"))

    @app.route("/search")
    @login_required
    def search():
        q = request.args.get("q", "").strip(); kind = request.args.get("kind", "all")
        fav = request.args.get("fav") == "1"
        sql = """SELECT DISTINCT a.* FROM assets a LEFT JOIN album_assets aa ON aa.asset_id=a.id
                 LEFT JOIN albums al ON al.id=aa.album_id LEFT JOIN asset_tags at ON at.asset_id=a.id
                 WHERE a.owner_id=? AND a.trashed_at IS NULL AND a.archived=0 AND a.is_private=0"""
        params = [g.user["id"]]
        if q:
            sql += " AND (a.original_name LIKE ? OR a.description LIKE ? OR a.taken_at LIKE ? OR al.name LIKE ? OR at.tag LIKE ?)"
            params += [f"%{q}%"] * 5
        if kind in ("image", "video"): sql += " AND a.kind=?"; params.append(kind)
        if fav: sql += " AND a.favorite=1"
        sql += " ORDER BY a.taken_at DESC LIMIT 600"
        assets = g.db.execute(sql, params).fetchall() if (q or kind != "all" or fav) else []
        body = f"""<h1 class="page-title">{t('search')}</h1>
        <form class="search-form" role="search"><input name="q" value="{esc(q)}" placeholder="{t('search_hint')}" aria-label="{t('search')}">
        <select name="kind" aria-label="{t('all')}"><option value="all">{t('all')}</option>
        <option value="image" {'selected' if kind=='image' else ''}>{t('images')}</option>
        <option value="video" {'selected' if kind=='video' else ''}>{t('videos')}</option></select>
        <label class="check"><input type="checkbox" name="fav" value="1" {'checked' if fav else ''}> ★ {t('favorites')}</label>
        <button class="btn primary" type="submit">{t('search_btn')}</button></form>
        <p>{len(assets)} {t('results')}</p>{grid(assets) if assets else ''}"""
        return page(t("search"), body, "search")

    @app.route("/asset/<int:asset_id>")
    @login_required
    def asset_detail(asset_id):
        a = own_asset(asset_id)
        albums_rows = g.db.execute("SELECT * FROM albums WHERE owner_id=? ORDER BY name", (g.user["id"],)).fetchall()
        in_albums = {r["album_id"] for r in g.db.execute("SELECT album_id FROM album_assets WHERE asset_id=?", (asset_id,)).fetchall()}
        exif = json.loads(a["exif_json"] or "{}")
        if a["kind"] == "video":
            media = f'<video class="detail-media" controls playsinline preload="metadata" src="/media/{a["id"]}"></video>'
        else:
            media = f'<img class="detail-media" src="/media/{a["id"]}" alt="{esc(a["original_name"])}">'
        album_options = "".join(f'<option value="{r["id"]}">{esc(r["name"])}</option>' for r in albums_rows)
        album_chips = ""
        for r in albums_rows:
            if r["id"] in in_albums:
                album_chips += f"""<form method="post" action="/asset/{a['id']}/album/remove" class="chip-form">
                <input type="hidden" name="csrf" value="{session['csrf']}"><input type="hidden" name="album_id" value="{r['id']}">
                <span>{esc(r['name'])}</span><button type="submit" aria-label="{t('remove_from_album')}">✕</button></form>"""
        gps_html = ""
        if exif.get("gps"):
            gps_html = f'<div class="advanced-only"><dt>{t("gps")}</dt><dd>{exif["gps"]["lat"]}, {exif["gps"]["lon"]}<br><small>{t("gps_warn")}</small></dd></div>'
        camera = " ".join(x for x in [exif.get("make", ""), exif.get("model", "")] if x)
        body = f"""<a class="back" href="/">← {t('photos')}</a><h1 class="page-title small">{esc(a['original_name'])}</h1>{media}
        <div class="actions">
        <form method="post" action="/asset/{a['id']}/favorite"><input type="hidden" name="csrf" value="{session['csrf']}">
        <button class="btn" type="submit">{'★ ' + t('unfavorite') if a['favorite'] else '☆ ' + t('favorite')}</button></form>
        <a class="btn" href="/media/{a['id']}?download=1">{t('download')}</a>
        {'<form method="post" action="/asset/%d/restore"><input type="hidden" name="csrf" value="%s"><button class="btn" type="submit">%s</button></form>' % (a['id'], session['csrf'], t('restore')) if a['trashed_at'] else
         '<form method="post" action="/asset/%d/trash"><input type="hidden" name="csrf" value="%s"><button class="btn danger" type="submit">%s</button></form>' % (a['id'], session['csrf'], t('delete'))}
        </div>
        <form method="post" action="/asset/{a['id']}/description" class="form panel">
        <input type="hidden" name="csrf" value="{session['csrf']}">
        <label>{t('edit_description')}<textarea name="description" rows="2" placeholder="{t('no_description')}">{esc(a['description'])}</textarea></label>
        <button class="btn" type="submit">{t('save')}</button></form>
        <section class="panel"><h2>{t('albums')}</h2><div class="chips">{album_chips}</div>
        <form method="post" action="/asset/{a['id']}/album/add" class="inline-form">
        <input type="hidden" name="csrf" value="{session['csrf']}">
        <select name="album_id" aria-label="{t('select_album')}">{album_options}</select>
        <button class="btn" type="submit">{t('add_to_album')}</button></form></section>
        <form method="post" action="/asset/{a['id']}/tags" class="form panel">
        <input type="hidden" name="csrf" value="{session['csrf']}">
        <label>Tag<input name="tags" value="{esc(', '.join(r['tag'] for r in g.db.execute('SELECT tag FROM asset_tags WHERE asset_id=?', (a['id'],)).fetchall()))}"></label>
        <label>★<select name="rating">{''.join(f'<option value="{i}" {"selected" if a["rating"]==i else ""}>{"★"*i or "—"}</option>' for i in range(6))}</select></label>
        <button class="btn" type="submit">{t('save')}</button></form>
        {share_form(asset_id=a['id'])}
        <dl class="meta"><div><dt>{t('taken')}</dt><dd>{esc((a['taken_at'] or '')[:16].replace('T',' '))}</dd></div>
        <div><dt>{t('uploaded')}</dt><dd>{esc((a['uploaded_at'] or '')[:16].replace('T',' '))}</dd></div>
        <div><dt>{t('size')}</dt><dd>{human_size(a['size'])}</dd></div>
        {'<div><dt>%s</dt><dd>%s × %s</dd></div>' % (t('dimensions'), a['width'], a['height']) if a['width'] else ''}
        {'<div><dt>%s</dt><dd>%s</dd></div>' % (t('camera'), esc(camera)) if camera else ''}
        <div class="advanced-only"><dt>{t('filename')}</dt><dd>{esc(a['original_name'])}</dd></div>
        <div class="advanced-only"><dt>{t('hash')}</dt><dd class="mono">{esc(a['sha256'])}</dd></div>
        {gps_html}</dl>"""
        return page(a["original_name"], body, "photos")

    @app.route("/media/<int:asset_id>")
    @login_required
    def media(asset_id):
        a = own_asset(asset_id)
        return send_file(asset_path(app, a), mimetype=a["mime"], conditional=True,
                         as_attachment=request.args.get("download") == "1",
                         download_name=a["original_name"])
    @app.route("/thumb/<int:asset_id>")
    @login_required
    def thumb(asset_id):
        a = own_asset(asset_id)
        if a["kind"] == "video" or not a["thumb_rel"]:
            return send_file(BASE / "static" / "icons" / "video-placeholder.svg", mimetype="image/svg+xml")
        p = app.config["DATA_DIR"] / "thumbs" / a["thumb_rel"]
        if not p.exists():
            try: make_thumb(asset_path(app, a), p)
            except Exception: return send_file(BASE / "static" / "icons" / "video-placeholder.svg", mimetype="image/svg+xml")
        return send_file(p, mimetype="image/jpeg", conditional=True)

    def _asset_post(asset_id, fn):
        a = own_asset(asset_id); fn(a); g.db.commit(); return redirect(f"/asset/{asset_id}")
    @app.route("/asset/<int:asset_id>/favorite", methods=["POST"])
    @login_required
    def fav(asset_id):
        return _asset_post(asset_id, lambda a: g.db.execute(
            "UPDATE assets SET favorite=1-favorite WHERE id=?", (asset_id,)))
    @app.route("/asset/<int:asset_id>/trash", methods=["POST"])
    @login_required
    def trash_asset(asset_id):
        own_asset(asset_id)
        g.db.execute("UPDATE assets SET trashed_at=? WHERE id=?", (now_iso(), asset_id)); g.db.commit()
        flash(t("added") + " · " + t("trash"), "ok"); return redirect("/")
    @app.route("/asset/<int:asset_id>/restore", methods=["POST"])
    @login_required
    def restore_asset(asset_id):
        return _asset_post(asset_id, lambda a: g.db.execute(
            "UPDATE assets SET trashed_at=NULL WHERE id=?", (asset_id,)))
    @app.route("/asset/<int:asset_id>/delete-forever", methods=["POST"])
    @login_required
    def delete_forever(asset_id):
        a = own_asset(asset_id)
        for p in [asset_path(app, a)] + ([app.config["DATA_DIR"] / "thumbs" / a["thumb_rel"]] if a["thumb_rel"] else []):
            try: p.unlink()
            except OSError: pass
        g.db.execute("DELETE FROM assets WHERE id=?", (asset_id,)); g.db.commit()
        return redirect("/trash")
    @app.route("/asset/<int:asset_id>/description", methods=["POST"])
    @login_required
    def set_desc(asset_id):
        own_asset(asset_id)
        g.db.execute("UPDATE assets SET description=? WHERE id=?",
                     (request.form.get("description", "")[:2000], asset_id)); g.db.commit()
        flash(t("saved"), "ok"); return redirect(f"/asset/{asset_id}")
    @app.route("/asset/<int:asset_id>/album/add", methods=["POST"])
    @login_required
    def album_add(asset_id):
        own_asset(asset_id); al = own_album(int(request.form.get("album_id", 0)))
        g.db.execute("INSERT OR IGNORE INTO album_assets VALUES(?,?)", (al["id"], asset_id)); g.db.commit()
        flash(t("added"), "ok"); return redirect(f"/asset/{asset_id}")
    @app.route("/asset/<int:asset_id>/album/remove", methods=["POST"])
    @login_required
    def album_remove(asset_id):
        own_asset(asset_id); al = own_album(int(request.form.get("album_id", 0)))
        g.db.execute("DELETE FROM album_assets WHERE album_id=? AND asset_id=?", (al["id"], asset_id)); g.db.commit()
        flash(t("removed"), "ok"); return redirect(f"/asset/{asset_id}")

    @app.route("/trash")
    @login_required
    def trash():
        assets = g.db.execute("SELECT * FROM assets WHERE owner_id=? AND trashed_at IS NOT NULL ORDER BY trashed_at DESC",
                              (g.user["id"],)).fetchall()
        cards = ""
        for a in assets:
            cards += f"""<div class="trash-row">{asset_card(a)}<div class="actions">
            <form method="post" action="/asset/{a['id']}/restore"><input type="hidden" name="csrf" value="{session['csrf']}">
            <button class="btn" type="submit">{t('restore')}</button></form>
            <form method="post" action="/asset/{a['id']}/delete-forever" data-confirm="1">
            <input type="hidden" name="csrf" value="{session['csrf']}">
            <button class="btn danger" type="submit">{t('delete_forever')}</button></form></div></div>"""
        body = f"<h1 class='page-title'>{t('trash')}</h1><p>{t('trash_hint')}</p>" + (
            cards or f'<div class="empty"><h2>{t("trash_empty")}</h2></div>')
        return page(t("trash"), body, "settings")
    # ---- share links ----
    @app.route("/share/create", methods=["POST"])
    @login_required
    def share_create():
        asset_id = request.form.get("asset_id", type=int); album_id = request.form.get("album_id", type=int)
        if asset_id: own_asset(asset_id)
        if album_id: own_album(album_id)
        if not asset_id and not album_id: abort(400)
        days = min(max(request.form.get("days", 7, type=int), 1), 365)
        pw = request.form.get("password", "")
        token = secrets.token_urlsafe(32)
        g.db.execute("""INSERT INTO shares(owner_id,token_hash,asset_id,album_id,title,pw_hash,expires_at,created_at)
            VALUES(?,?,?,?,?,?,?,?)""", (g.user["id"], hashlib.sha256(token.encode()).hexdigest(), asset_id, album_id,
            request.form.get("title", "")[:120], generate_password_hash(pw, method="scrypt") if pw else None,
            (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(timespec="seconds"), now_iso()))
        g.db.commit()
        link = request.host_url.rstrip("/") + "/share/" + token
        body = f"""<h1 class="page-title">{t('share_title')}</h1><div class="panel">
        <p>{t('share_created')}</p><div class="copy-row"><input id="shareLink" readonly value="{esc(link)}">
        <button class="btn primary" type="button" data-copy="shareLink">{t('copy')}</button></div>
        <p class="hint">{t('expires')}: {days} · {t('gps_warn')}</p>
        <a class="btn" href="/settings">{t('shares')}</a></div>"""
        return page(t("share"), body, "settings")

    @app.route("/share/<int:share_id>/revoke", methods=["POST"])
    @login_required
    def share_revoke(share_id):
        g.db.execute("UPDATE shares SET revoked=1 WHERE id=? AND owner_id=?", (share_id, g.user["id"])); g.db.commit()
        return redirect("/settings")

    def find_share(token):
        s = g.db.execute("SELECT * FROM shares WHERE token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
        if not s or s["revoked"]: return None
        if s["expires_at"] and s["expires_at"] < now_iso(): return None
        return s
    def share_assets(s):
        if s["asset_id"]:
            return g.db.execute("SELECT * FROM assets WHERE id=? AND trashed_at IS NULL", (s["asset_id"],)).fetchall()
        return g.db.execute("""SELECT a.* FROM assets a JOIN album_assets aa ON aa.asset_id=a.id
            WHERE aa.album_id=? AND a.trashed_at IS NULL ORDER BY a.taken_at DESC""", (s["album_id"],)).fetchall()
    def share_unlocked(s):
        return (not s["pw_hash"]) or (s["id"] in session.get("share_unlocks", []))

    @app.route("/share/<token>", methods=["GET", "POST"])
    def share_page(token):
        s = find_share(token)
        if not s:
            return page(t("share"), f'<div class="empty"><h2>{t("share_invalid")}</h2></div>'), 404
        if request.method == "POST":
            if s["pw_hash"] and check_password_hash(s["pw_hash"], request.form.get("password", "")):
                unlocks = session.get("share_unlocks", []); unlocks.append(s["id"]); session["share_unlocks"] = unlocks
                return redirect(f"/share/{token}")
            flash(t("invalid_login"), "error")
        if not share_unlocked(s):
            body = f"""<section class="hero"><h1>{t('share')}</h1><p>{t('enter_share_password')}</p>
            <form method="post" class="form"><input type="hidden" name="csrf" value="{session['csrf']}">
            <label>{t('password')}<input type="password" name="password" required></label>
            <button class="btn primary big" type="submit">{t('open_share')}</button></form></section>"""
            return page(t("share"), body)
        assets = share_assets(s)
        title = s["title"] or (t("shared_album") if s["album_id"] else t("shared_photo"))
        body = f"<h1 class='page-title'>{esc(title)}</h1><p>{len(assets)} {t('items')}</p>" + grid(assets, token)
        return page(title, body)

    @app.route("/share/<token>/view/<int:asset_id>")
    def share_view(token, asset_id):
        s = find_share(token)
        if not s or not share_unlocked(s): abort(404)
        assets = {a["id"]: a for a in share_assets(s)}
        a = assets.get(asset_id)
        if not a: abort(404)
        media = (f'<video class="detail-media" controls playsinline src="/share/{token}/media/{a["id"]}"></video>'
                 if a["kind"] == "video" else
                 f'<img class="detail-media" src="/share/{token}/media/{a["id"]}" alt="{esc(a["original_name"])}">')
        body = f"""<a class="back" href="/share/{token}">← {t('back')}</a>
        <h1 class="page-title small">{esc(a['original_name'])}</h1>{media}
        <p>{esc(a['description'])}</p><p>{esc((a['taken_at'] or '')[:10])}</p>
        <a class="btn" href="/share/{token}/media/{a['id']}?download=1">{t('download')}</a>"""
        return page(a["original_name"], body)

    @app.route("/share/<token>/media/<int:asset_id>")
    def share_media(token, asset_id):
        s = find_share(token)
        if not s or not share_unlocked(s): abort(404)
        assets = {a["id"]: a for a in share_assets(s)}; a = assets.get(asset_id)
        if not a: abort(404)
        return send_file(asset_path(app, a), mimetype=a["mime"], conditional=True,
                         as_attachment=request.args.get("download") == "1", download_name=a["original_name"])
    @app.route("/share/<token>/thumb/<int:asset_id>")
    def share_thumb(token, asset_id):
        s = find_share(token)
        if not s or not share_unlocked(s): abort(404)
        assets = {a["id"]: a for a in share_assets(s)}; a = assets.get(asset_id)
        if not a: abort(404)
        if a["kind"] == "video" or not a["thumb_rel"]:
            return send_file(BASE / "static" / "icons" / "video-placeholder.svg", mimetype="image/svg+xml")
        p = app.config["DATA_DIR"] / "thumbs" / a["thumb_rel"]
        if not p.exists():
            try: make_thumb(asset_path(app, a), p)
            except Exception: abort(404)
        return send_file(p, mimetype="image/jpeg", conditional=True)

    # ---- ZIP / Takeout import ----
    @app.route("/import", methods=["POST"])
    @login_required
    def import_zip():
        f = request.files.get("zipfile")
        if not f or not f.filename.lower().endswith(".zip"):
            flash(t("unsupported"), "error"); return redirect("/upload")
        report = {"imported": 0, "skipped": 0, "failed": 0, "details": []}
        with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
            f.save(tmp.name); zip_path = tmp.name
        try:
            with zipfile.ZipFile(zip_path) as z:
                infos = z.infolist()
                if len(infos) > 20000: raise ValueError("too many entries")
                total_uncompressed = sum(i.file_size for i in infos)
                if total_uncompressed > app.config["MAX_IMPORT_MB"] * 1024 * 1024:
                    raise ValueError("archive too large when extracted")
                sidecars = {}
                for info in infos:
                    name = info.filename.replace("\\", "/")
                    if name.lower().endswith(".json") and info.file_size < 1024 * 1024:
                        try:
                            data = json.loads(z.read(info).decode("utf-8", "ignore"))
                            base = Path(name).name
                            for suffix in (".supplemental-metadata.json", ".json"):
                                if base.lower().endswith(suffix): base = base[:-len(suffix)]; break
                            sidecars[(str(Path(name).parent), base)] = data
                            sidecars[("", base)] = data
                        except Exception: pass
                album_cache = {}
                def album_for(folder):
                    parts = [p for p in folder.split("/") if p and p not in ("Takeout", "Google Photos", "Google 相簿")]
                    if not parts: return None
                    name = parts[-1]
                    if re.match(r"(Photos from \d{4}|\d{4})$", name): return None
                    if name not in album_cache:
                        g.db.execute("INSERT OR IGNORE INTO albums(owner_id,name,created_at) VALUES(?,?,?)",
                                     (g.user["id"], name[:120], now_iso())); g.db.commit()
                        album_cache[name] = g.db.execute("SELECT id FROM albums WHERE owner_id=? AND name=?",
                                                         (g.user["id"], name[:120])).fetchone()["id"]
                    return album_cache[name]
                for info in infos:
                    name = info.filename.replace("\\", "/")
                    parts = Path(name).parts
                    if info.is_dir() or name.lower().endswith(".json"): continue
                    if name.startswith("/") or ".." in parts:
                        report["skipped"] += 1; report["details"].append(f"skipped unsafe path: {name}"); continue
                    if info.file_size > 0 and info.compress_size > 0 and info.file_size / max(info.compress_size, 1) > 200:
                        report["skipped"] += 1; continue
                    ext = Path(name).suffix.lower()
                    if ext not in IMAGE_EXT and ext not in VIDEO_EXT:
                        report["skipped"] += 1; continue
                    meta = sidecars.get((str(Path(name).parent), Path(name).name)) or sidecars.get(("", Path(name).name)) or {}
                    desc = meta.get("description", "") if isinstance(meta, dict) else ""
                    taken = None
                    try:
                        ts = int(meta.get("photoTakenTime", {}).get("timestamp", 0))
                        if ts > 0: taken = datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds")
                    except Exception: pass
                    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as out:
                        with z.open(info) as src: shutil.copyfileobj(src, out, 1024 * 1024)
                        tmp_file = out.name
                    try:
                        status, aid, msg = store_asset(app, g.db, g.user["id"], tmp_file, Path(name).name,
                                                       description=desc, taken_override=taken or "import",
                                                       album_id=album_for(str(Path(name).parent)))
                        if status == "imported": report["imported"] += 1
                        elif status == "duplicate": report["skipped"] += 1
                        else: report["failed" if status == "failed" else "skipped"] += 1
                    finally: os.unlink(tmp_file)
        except Exception as e:
            flash(f"{t('error_generic')}: {e}", "error"); return redirect("/upload")
        finally: os.unlink(zip_path)
        details = "".join(f"<li>{esc(d)}</li>" for d in report["details"][:50])
        body = f"""<h1 class="page-title">{t('import_report')}</h1><div class="stats">
        <div><strong>{report['imported']}</strong><span>{t('imported')}</span></div>
        <div><strong>{report['skipped']}</strong><span>{t('skipped')}</span></div>
        <div><strong>{report['failed']}</strong><span>{t('failed')}</span></div></div>
        <ul>{details}</ul><a class="btn primary big" href="/">{t('photos')}</a>"""
        return page(t("import_report"), body, "upload")

    # ---- settings / users / backup centre ----
    @app.route("/settings")
    @login_required
    def settings():
        stats = g.db.execute("SELECT COUNT(*) n, COALESCE(SUM(size),0) bytes FROM assets WHERE owner_id=? AND trashed_at IS NULL",
                             (g.user["id"],)).fetchone()
        shares = g.db.execute("SELECT * FROM shares WHERE owner_id=? ORDER BY id DESC", (g.user["id"],)).fetchall()
        share_rows = ""
        for s in shares:
            state = t("revoked") if s["revoked"] else (t("active") if not s["expires_at"] or s["expires_at"] > now_iso() else t("share_invalid"))
            share_rows += f"""<li>{esc(s['title'] or ('#'+str(s['id'])))} · {state} · {t('expires')} {esc((s['expires_at'] or '')[:10])}
            {'<form method="post" action="/share/%d/revoke" class="inline"><input type="hidden" name="csrf" value="%s"><button class="btn small" type="submit">%s</button></form>' % (s['id'], session['csrf'], t('revoke')) if not s['revoked'] else ''}</li>"""
        users_html = ""
        if g.user["is_admin"]:
            users = g.db.execute("SELECT * FROM users ORDER BY id").fetchall()
            rows = ""
            for u in users:
                rows += f"""<li>{esc(u['display_name'])} (@{esc(u['username'])}) · {t('admin') if u['is_admin'] else t('member')}
                {'<form method="post" action="/admin/users/%d/toggle" class="inline"><input type="hidden" name="csrf" value="%s"><button class="btn small" type="submit">%s</button></form>' % (u['id'], session['csrf'], t('disable') if u['is_active'] else t('enable')) if u['id'] != g.user['id'] else ''}</li>"""
            users_html = f"""<section class="panel"><h2>{t('users')}</h2><ul class="plain">{rows}</ul>
            <form method="post" action="/admin/users" class="form">
            <input type="hidden" name="csrf" value="{session['csrf']}">
            <label>{t('username')}<input name="username" required></label>
            <label>{t('display_name')}<input name="display_name"></label>
            <label>{t('password')}<input name="password" type="password" required minlength="8"></label>
            <button class="btn primary" type="submit">{t('create_user')}</button></form></section>"""
        usage = shutil.disk_usage(app.config["DATA_DIR"])
        warn = usage.free < 5 * 1024**3 or usage.free / usage.total < 0.10
        body = f"""<h1 class="page-title">{t('settings_title')}</h1>
        <section class="panel"><h2>{t('storage')}</h2><div class="stats">
        <div><strong>{stats['n']}</strong><span>{t('storage_photos')}</span></div>
        <div><strong>{human_size(stats['bytes'])}</strong><span>{t('storage_originals')}</span></div>
        <div><strong>{human_size(usage.free)}</strong><span>{bt('free_space')}</span></div></div>
        {'<p class="warn">⚠️ ' + bt('red') + '</p>' if warn else ''}
        <p>{t('version')} v{VERSION} · {t('roadmap_note')}</p>
        <p class="hint">{t('install_hint')}</p></section>
        <section class="panel"><h2>{t('language')} / {t('mode')}</h2>
        <p><a class="btn" href="/set-lang/zh-Hant">繁體中文</a> <a class="btn" href="/set-lang/zh-Hans">简体中文</a>
        <a class="btn" href="/set-lang/en">English</a></p>
        <p><a class="btn" href="/set-mode/general">{t('mode_general')}</a>
        <a class="btn" href="/set-mode/advanced">{t('mode_advanced')}</a></p></section>
        <section class="panel"><h2>{bt('backup_center')}</h2><p>{t('backup_hint')}</p>
        <p><a class="btn primary big" href="/backup">{bt('backup_center')}</a></p>
        <p><a class="btn" href="/admin/backup?mode=db">{t('backup_db')}</a>
        <a class="btn" href="/admin/backup?mode=full">{t('backup_full')}</a></p></section>
        <section class="panel"><h2>{t('shares')}</h2><ul class="plain">{share_rows or '<li>—</li>'}</ul></section>
        <section class="panel"><h2>{t('trash')} / {t('import_title')}</h2>
        <p><a class="btn" href="/trash">{t('trash')}</a> <a class="btn" href="/upload">{t('import_title')}</a></p></section>
        <section class="panel"><h2>🔑 WebDAV / PhotoSync</h2>
        <form method="post" action="/device-tokens" class="inline-form">
        <input type="hidden" name="csrf" value="{session['csrf']}">
        <input name="name" placeholder="iPhone" aria-label="device">
        <button class="btn" type="submit">Token</button></form>
        <p class="hint">PUT /dav/ — upload-only, revocable per device.</p></section>
        {users_html}"""
        return page(t("settings_title"), body, "settings")

    @app.route("/admin/users", methods=["POST"])
    @admin_required
    def admin_create_user():
        username = request.form.get("username", "").strip().lower()
        display = request.form.get("display_name", "").strip() or username
        pw = request.form.get("password", "")
        if not username or len(pw) < 8:
            flash(t("weak_password") if pw else t("required"), "error"); return redirect("/settings")
        try:
            g.db.execute("INSERT INTO users(username,display_name,pw_hash,created_at) VALUES(?,?,?,?)",
                         (username, display, generate_password_hash(pw, method="scrypt"), now_iso())); g.db.commit()
            flash(t("user_created"), "ok")
        except sqlite3.IntegrityError: flash(t("username_taken"), "error")
        return redirect("/settings")
    @app.route("/admin/users/<int:user_id>/toggle", methods=["POST"])
    @admin_required
    def admin_toggle_user(user_id):
        if user_id != g.user["id"]:
            g.db.execute("UPDATE users SET is_active=1-is_active WHERE id=?", (user_id,)); g.db.commit()
        return redirect("/settings")

    @app.route("/admin/backup")
    @admin_required
    def admin_backup_zip():
        mode_q = request.args.get("mode", "db")
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".zip"); tmp.close()
        with zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_DEFLATED) as z:
            db_copy = Path(tempfile.mkdtemp()) / "memoryvault.db"
            src = sqlite3.connect(app.config["DB_PATH"]); dst = sqlite3.connect(db_copy)
            with dst: src.backup(dst)
            dst.close(); src.close()
            z.write(db_copy, "memoryvault.db")
            z.writestr("RESTORE.txt", "Stop app, copy memoryvault.db (+ originals/ if full) into data folder, start app. Thumbnails rebuild.\n")
            z.writestr("config.json", json.dumps({"version": VERSION, "created_at": now_iso(),
                        "secrets_included": False, "thumbs_included": False}, indent=2))
            if mode_q == "full":
                manifest = []
                for p in sorted((app.config["DATA_DIR"] / "originals").rglob("*")):
                    if p.is_file():
                        rel = "originals/" + p.relative_to(app.config["DATA_DIR"] / "originals").as_posix()
                        z.write(p, rel); manifest.append({"path": rel, "sha256": sha256_file(p), "size": p.stat().st_size})
                z.writestr("manifest.json", json.dumps({"files": manifest}, indent=2))
        return send_file(tmp.name, as_attachment=True,
                         download_name=f"memoryvault-backup-{datetime.now():%Y%m%d-%H%M%S}.zip",
                         mimetype="application/zip")

    @app.route("/backup", methods=["GET"])
    @admin_required
    def backup_center():
        st = backup_status(g.db)
        dest_html = ""
        for d in st["dests"]:
            try: free = human_size(shutil.disk_usage(d["path"]).free) if Path(d["path"]).exists() else "—"
            except OSError: free = "—"
            dest_html += f"""<li><strong>{esc(d['name'])}</strong> · {esc(bt(d['kind']))}<br>
            <span class="mono">{esc(d['path'])}</span><br>{bt('free_space')}: {free}
            <form method="post" action="/backup/run/{d['id']}" class="inline">
            <input type="hidden" name="csrf" value="{session['csrf']}">
            <button class="btn primary" type="submit">{bt('backup_now')}</button></form></li>"""
        runs_html = "".join(
            f"<li>{esc((r['started_at'] or '')[:16].replace('T',' '))} · {esc(r['destination_name'])} · "
            f"{bt(r['status']) if r['status'] in ('success','failed','running') else esc(r['status'])} · "
            f"{r['files']} {t('items')} · {human_size(r['bytes'])}<br><small>{esc(r['message'])}</small></li>"
            for r in st["runs"])
        body = f"""<h1 class="page-title">{bt('backup_center')}</h1>
        <section class="panel light-{st['light']}"><div class="traffic" aria-hidden="true">●</div>
        <h2>{bt(st['light'])}</h2>
        <p>{bt('last_ok')}: {esc((st['last_ok']['finished_at'] or '')[:16].replace('T',' ')) if st['last_ok'] else bt('never')}
        · {bt('copies')}: {st['ok_count']}</p>
        <p class="warn">{bt('warn_same')}</p><p class="warn">{bt('warn_secret')}</p>
        <p>{bt('drill')}</p></section>
        <section class="panel"><h2>{bt('destinations')}</h2>
        {'<ul class="plain">' + dest_html + '</ul>' if dest_html else '<p class="warn">' + bt('no_dest') + '</p>'}
        <form method="post" action="/backup/destinations" class="form">
        <input type="hidden" name="csrf" value="{session['csrf']}">
        <label>{bt('dest_name')}<input name="name" required></label>
        <label>{bt('dest_kind')}<select name="kind">
        <option value="local">{bt('local')}</option><option value="nas">{bt('nas')}</option>
        <option value="cloud">{bt('cloud')}</option><option value="offline">{bt('offline')}</option></select></label>
        <label>{bt('dest_path')}<input name="path" required placeholder="/mnt/backup/memoryvault"></label>
        <button class="btn primary" type="submit">{bt('add_dest')}</button></form></section>
        <section class="panel advanced-only"><h2>{bt('schedule')} / {bt('retention')}</h2>
        <form method="post" action="/backup/settings" class="form">
        <input type="hidden" name="csrf" value="{session['csrf']}">
        <label class="check"><input type="checkbox" name="schedule_enabled" value="1"
          {'checked' if get_setting(g.db,'schedule_enabled','0')=='1' else ''}> {bt('enable_schedule')}</label>
        <label>{bt('schedule_hour')}<input name="schedule_hour" type="number" min="0" max="23"
          value="{esc(get_setting(g.db,'schedule_hour','3'))}"></label>
        <label>{bt('daily')}<input name="keep_daily" type="number" min="1" max="60" value="{esc(get_setting(g.db,'keep_daily','7'))}"></label>
        <label>{bt('weekly')}<input name="keep_weekly" type="number" min="0" max="52" value="{esc(get_setting(g.db,'keep_weekly','4'))}"></label>
        <label>{bt('monthly')}<input name="keep_monthly" type="number" min="0" max="60" value="{esc(get_setting(g.db,'keep_monthly','6'))}"></label>
        <button class="btn" type="submit">{bt('save_settings')}</button></form></section>
        <section class="panel"><h2>{bt('runs')}</h2><ul class="plain">{runs_html or '<li>—</li>'}</ul></section>"""
        return page(bt("backup_center"), body, "settings")

    @app.route("/backup/destinations", methods=["POST"])
    @admin_required
    def backup_add_dest():
        ensure_backup_tables(g.db)
        name = request.form.get("name", "").strip(); kind = request.form.get("kind", "local")
        path = request.form.get("path", "").strip()
        if kind not in ("local", "nas", "cloud", "offline") or not Path(path).is_absolute():
            flash(t("required"), "error"); return redirect("/backup")
        g.db.execute("INSERT INTO backup_destinations(name,kind,path,created_at) VALUES(?,?,?,?)",
                     (name[:120], kind, path, now_iso())); g.db.commit()
        flash(t("added"), "ok"); return redirect("/backup")

    @app.route("/backup/run/<int:dest_id>", methods=["POST"])
    @admin_required
    def backup_run(dest_id):
        ensure_backup_tables(g.db)
        dest = g.db.execute("SELECT * FROM backup_destinations WHERE id=?", (dest_id,)).fetchone()
        if not dest: abort(404)
        ok, result = run_backup_recorded(app, g.db, dest)
        flash(bt("success") if ok else f"{bt('failed')}: {result}", "ok" if ok else "error")
        return redirect("/backup")

    @app.route("/backup/settings", methods=["POST"])
    @admin_required
    def backup_settings():
        set_setting(g.db, "schedule_enabled", "1" if request.form.get("schedule_enabled") else "0")
        for key, lo, hi, default in (("schedule_hour", 0, 23, 3), ("keep_daily", 1, 60, 7),
                                     ("keep_weekly", 0, 52, 4), ("keep_monthly", 0, 60, 6)):
            try: val = min(max(int(request.form.get(key, default)), lo), hi)
            except ValueError: val = default
            set_setting(g.db, key, val)
        flash(t("saved"), "ok"); return redirect("/backup")
    # ---- batch 1: memories / organise / cleanup / slideshow / private ----
    @app.route("/memories")
    @login_required
    def memories():
        today = datetime.now()
        assets = g.db.execute("""SELECT * FROM assets WHERE owner_id=? AND trashed_at IS NULL
            AND archived=0 AND is_private=0 AND substr(taken_at,6,5)=? ORDER BY taken_at DESC""",
            (g.user["id"], today.strftime("%m-%d"))).fetchall()
        body = (f"<h1 class='page-title'>🕰️ {t('photos')} · {today:%m-%d}</h1>"
                f'<p><a class="btn primary big" href="/recap?source=memories">🎬 {rt("recap")}</a></p>') + (
            grid(assets) if assets else f'<div class="empty"><h2>{t("no_photos")}</h2></div>')
        return page(t("photos"), body, "photos")

    @app.route("/organise")
    @login_required
    def organise():
        assets = g.db.execute("""SELECT * FROM assets WHERE owner_id=? AND trashed_at IS NULL
            ORDER BY taken_at DESC LIMIT 600""", (g.user["id"],)).fetchall()
        albums_rows = g.db.execute("SELECT * FROM albums WHERE owner_id=? ORDER BY name", (g.user["id"],)).fetchall()
        opts = "".join(f'<option value="{r["id"]}">{esc(r["name"])}</option>' for r in albums_rows)
        cards = "".join(f"""<label class="select-card"><input type="checkbox" name="ids" value="{a['id']}">
            <img loading="lazy" src="/thumb/{a['id']}" alt="{esc(a['original_name'])}">
            <span>{esc(a['original_name'])}</span></label>""" for a in assets)
        body = f"""<h1 class="page-title">🧹 {t('albums')} / {t('search')}</h1>
        <form method="post" action="/bulk" id="bulkForm">
        <input type="hidden" name="csrf" value="{session['csrf']}">
        <div class="panel bulk-bar">
        <label>{t('select_album')}<select name="album_id"><option value="">—</option>{opts}</select></label>
        <label>Tag<input name="tag" placeholder="family"></label>
        <label>★<select name="rating"><option value="">—</option>{''.join(f'<option>{i}</option>' for i in range(6))}</select></label>
        <label>{t('taken')}<input name="set_date" type="date"></label>
        <label>± days<input name="shift_days" type="number" placeholder="0"></label>
        <div class="actions">
        <button class="btn" name="action" value="album">{t('add_to_album')}</button>
        <button class="btn" name="action" value="favorite">★ {t('favorite')}</button>
        <button class="btn" name="action" value="tag">Tag</button>
        <button class="btn" name="action" value="rating">★</button>
        <button class="btn" name="action" value="date">{t('taken')}</button>
        <button class="btn" name="action" value="archive">🗄️</button>
        <button class="btn" name="action" value="private">🔒</button>
        <button class="btn" name="action" value="export">{t('download')} ZIP</button>
        <button class="btn primary" name="action" value="recap">🎬 {rt('recap')}</button>
        <button class="btn danger" name="action" value="trash">{t('delete')}</button>
        </div></div><div class="grid select-grid">{cards}</div></form>"""
        return page(t("albums"), body, "albums")

    @app.route("/bulk", methods=["POST"])
    @login_required
    def bulk():
        ids = [int(x) for x in request.form.getlist("ids") if x.isdigit()]
        action = request.form.get("action", "")
        if not ids:
            flash(t("required"), "error"); return redirect("/organise")
        marks = ",".join("?" * len(ids))
        owned = [r["id"] for r in g.db.execute(
            f"SELECT id FROM assets WHERE owner_id=? AND id IN ({marks})", [g.user["id"]] + ids).fetchall()]
        if action == "recap":
            return redirect("/recap?ids=" + ",".join(str(i) for i in owned))
        if action == "export":
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".zip"); tmp.close()
            with zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_DEFLATED) as z:
                for aid in owned:
                    a = own_asset(aid); z.write(asset_path(app, a), a["original_name"])
            return send_file(tmp.name, as_attachment=True, download_name="memoryvault-export.zip", mimetype="application/zip")
        for aid in owned:
            if action == "album" and request.form.get("album_id"):
                al = own_album(int(request.form["album_id"]))
                g.db.execute("INSERT OR IGNORE INTO album_assets VALUES(?,?)", (al["id"], aid))
            elif action == "favorite":
                g.db.execute("UPDATE assets SET favorite=1 WHERE id=?", (aid,))
            elif action == "tag" and request.form.get("tag", "").strip():
                g.db.execute("INSERT OR IGNORE INTO asset_tags VALUES(?,?)",
                             (aid, request.form["tag"].strip()[:60]))
            elif action == "rating" and request.form.get("rating") != "":
                g.db.execute("UPDATE assets SET rating=? WHERE id=?", (int(request.form["rating"]), aid))
            elif action == "archive":
                g.db.execute("UPDATE assets SET archived=1 WHERE id=?", (aid,))
            elif action == "private":
                g.db.execute("UPDATE assets SET is_private=1 WHERE id=?", (aid,))
            elif action == "trash":
                g.db.execute("UPDATE assets SET trashed_at=? WHERE id=?", (now_iso(), aid))
            elif action == "date":
                a = own_asset(aid)
                try:
                    base = datetime.fromisoformat((a["taken_at"] or now_iso()).replace("Z", "+00:00"))
                except ValueError: base = datetime.now(timezone.utc)
                if request.form.get("set_date"):
                    d = datetime.strptime(request.form["set_date"], "%Y-%m-%d")
                    base = base.replace(year=d.year, month=d.month, day=d.day)
                if request.form.get("shift_days"):
                    base += timedelta(days=int(request.form["shift_days"]))
                g.db.execute("UPDATE assets SET taken_at=? WHERE id=?",
                             (base.isoformat(timespec="seconds"), aid))
        g.db.commit(); flash(t("saved"), "ok"); return redirect("/organise")

    @app.route("/cleanup")
    @login_required
    def cleanup():
        large = g.db.execute("""SELECT * FROM assets WHERE owner_id=? AND trashed_at IS NULL
            ORDER BY size DESC LIMIT 30""", (g.user["id"],)).fetchall()
        videos = g.db.execute("""SELECT * FROM assets WHERE owner_id=? AND trashed_at IS NULL AND kind='video'
            ORDER BY size DESC LIMIT 30""", (g.user["id"],)).fetchall()
        shots = g.db.execute("""SELECT * FROM assets WHERE owner_id=? AND trashed_at IS NULL AND
            (lower(original_name) LIKE '%screenshot%' OR original_name LIKE '%截圖%' OR original_name LIKE '%截图%')
            ORDER BY taken_at DESC LIMIT 60""", (g.user["id"],)).fetchall()
        def section(title, rows):
            if not rows: return f"<section class='panel'><h2>{title}</h2><p>—</p></section>"
            cards = "".join(f"""<label class="select-card"><input type="checkbox" name="ids" value="{a['id']}">
                <img loading="lazy" src="/thumb/{a['id']}" alt="{esc(a['original_name'])}">
                <span>{esc(a['original_name'])}<br>{human_size(a['size'])}</span></label>""" for a in rows)
            return f"<section class='panel'><h2>{title}</h2><div class='grid select-grid'>{cards}</div></section>"
        body = f"""<h1 class="page-title">🧹 {t('trash')}</h1>
        <p class="warn">{t('trash_hint')}</p>
        <form method="post" action="/bulk"><input type="hidden" name="csrf" value="{session['csrf']}">
        {section('📦 ' + t('size'), large)}{section('🎬 ' + t('videos'), videos)}{section('📱 Screenshot', shots)}
        <button class="btn danger big" name="action" value="trash" type="submit">{t('delete')} → {t('trash')}</button></form>"""
        return page(t("trash"), body, "settings")

    @app.route("/archive")
    @login_required
    def archive():
        assets = g.db.execute("SELECT * FROM assets WHERE owner_id=? AND archived=1 AND trashed_at IS NULL ORDER BY taken_at DESC",
                              (g.user["id"],)).fetchall()
        return page("Archive", f"<h1 class='page-title'>🗄️</h1>" + grid(assets), "albums")

    @app.route("/private", methods=["GET", "POST"])
    @login_required
    def private():
        user = g.db.execute("SELECT * FROM users WHERE id=?", (g.user["id"],)).fetchone()
        if request.method == "POST":
            pin = request.form.get("pin", "")
            if not user["pin_hash"]:
                if len(pin) < 4: flash(t("weak_password"), "error")
                else:
                    g.db.execute("UPDATE users SET pin_hash=? WHERE id=?",
                                 (generate_password_hash(pin, method="scrypt"), g.user["id"])); g.db.commit()
                    session["private_until"] = time.time() + 600; return redirect("/private")
            elif check_password_hash(user["pin_hash"], pin):
                session["private_until"] = time.time() + 600; return redirect("/private")
            else: flash(t("invalid_login"), "error")
        if session.get("private_until", 0) < time.time():
            body = f"""<section class="hero"><h1>🔒</h1><form method="post" class="form">
            <input type="hidden" name="csrf" value="{session['csrf']}">
            <label>PIN<input name="pin" type="password" inputmode="numeric" required></label>
            <button class="btn primary big" type="submit">{t('open_share')}</button></form></section>"""
            return page("Private", body, "albums")
        assets = g.db.execute("SELECT * FROM assets WHERE owner_id=? AND is_private=1 AND trashed_at IS NULL ORDER BY taken_at DESC",
                              (g.user["id"],)).fetchall()
        return page("Private", "<h1 class='page-title'>🔒</h1>" + grid(assets), "albums")

    @app.route("/slideshow")
    @login_required
    def slideshow():
        assets = g.db.execute("""SELECT * FROM assets WHERE owner_id=? AND trashed_at IS NULL
            AND archived=0 AND is_private=0 AND kind='image' ORDER BY taken_at DESC LIMIT 200""",
            (g.user["id"],)).fetchall()
        slides = json.dumps([{"src": f"/media/{a['id']}", "name": a["original_name"],
                              "desc": a["description"]} for a in assets], ensure_ascii=False)
        body = f"""<h1 class="page-title">📺</h1>
        <div id="slideshow" class="slideshow" data-slides='{esc(slides)}'>
        <img id="slideImg" alt=""><div id="slideCap" class="slide-cap"></div>
        <div class="actions"><button class="btn big" id="slidePrev" type="button">←</button>
        <button class="btn primary big" id="slidePlay" type="button">▶ / ⏸</button>
        <button class="btn big" id="slideNext" type="button">→</button>
        <button class="btn big" id="slideTv" type="button">TV</button></div></div>"""
        return page("Slideshow", body, "photos")

    @app.route("/albums/<int:album_id>/export")
    @login_required
    def album_export(album_id):
        al = own_album(album_id)
        assets = g.db.execute("""SELECT a.* FROM assets a JOIN album_assets aa ON aa.asset_id=a.id
            WHERE aa.album_id=? AND a.owner_id=? AND a.trashed_at IS NULL""", (album_id, g.user["id"])).fetchall()
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".zip"); tmp.close()
        with zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_DEFLATED) as z:
            for a in assets: z.write(asset_path(app, a), a["original_name"])
        return send_file(tmp.name, as_attachment=True,
                         download_name=f"{secure_filename(al['name']) or 'album'}.zip", mimetype="application/zip")

    @app.route("/import-folder", methods=["POST"])
    @admin_required
    def import_folder():
        folder = Path(request.form.get("path", "")).expanduser()
        if not folder.is_absolute() or not folder.is_dir():
            flash(t("required"), "error"); return redirect("/upload")
        counts = {"imported": 0, "skipped": 0, "failed": 0}
        for p in sorted(folder.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in IMAGE_EXT and p.suffix.lower() not in VIDEO_EXT:
                continue
            status, aid, msg = store_asset(app, g.db, g.user["id"], str(p), p.name, taken_override="import")
            counts["imported" if status == "imported" else "failed" if status == "failed" else "skipped"] += 1
            if counts["imported"] + counts["skipped"] + counts["failed"] >= 5000: break
        flash(f"{t('imported')} {counts['imported']} · {t('skipped')} {counts['skipped']} · {t('failed')} {counts['failed']}", "ok")
        return redirect("/")

    @app.route("/asset/<int:asset_id>/tags", methods=["POST"])
    @login_required
    def asset_tags(asset_id):
        own_asset(asset_id)
        tags = [x.strip()[:60] for x in re.split(r"[,，]", request.form.get("tags", "")) if x.strip()]
        g.db.execute("DELETE FROM asset_tags WHERE asset_id=?", (asset_id,))
        for tag in tags: g.db.execute("INSERT OR IGNORE INTO asset_tags VALUES(?,?)", (asset_id, tag))
        if request.form.get("rating") not in (None, ""):
            g.db.execute("UPDATE assets SET rating=? WHERE id=?",
                         (min(max(int(request.form["rating"]), 0), 5), asset_id))
        g.db.commit(); flash(t("saved"), "ok"); return redirect(f"/asset/{asset_id}")
    # ---- mobile batch / chunked resumable upload ----
    def ensure_upload_tables(db):
        db.executescript("""
        CREATE TABLE IF NOT EXISTS uploads(id TEXT PRIMARY KEY, owner_id INTEGER NOT NULL,
          filename TEXT NOT NULL, size INTEGER NOT NULL, sha256 TEXT NOT NULL DEFAULT '',
          chunk_size INTEGER NOT NULL, total_chunks INTEGER NOT NULL, received TEXT NOT NULL DEFAULT '[]',
          album_id INTEGER, tags TEXT NOT NULL DEFAULT '', description TEXT NOT NULL DEFAULT '',
          status TEXT NOT NULL DEFAULT 'active', created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS pairing_codes(code_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
          expires_at REAL NOT NULL, used INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS device_tokens(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,
          name TEXT NOT NULL, token_hash TEXT UNIQUE NOT NULL, scope TEXT NOT NULL DEFAULT 'upload',
          created_at TEXT NOT NULL, revoked INTEGER NOT NULL DEFAULT 0, last_used TEXT);
        """); db.commit()

    @app.route("/api/uploads/init", methods=["POST"])
    @login_required
    def upload_init():
        ensure_upload_tables(g.db)
        data = request.get_json(force=True, silent=True) or {}
        filename = Path(str(data.get("filename", ""))).name
        size = int(data.get("size", 0)); chunk_size = min(max(int(data.get("chunk_size", 2 * 1024 * 1024)), 65536), 8 * 1024 * 1024)
        if not filename or size <= 0: return jsonify(ok=False, error=t("required")), 400
        if size > app.config["MAX_UPLOAD_MB"] * 1024 * 1024:
            return jsonify(ok=False, error=t("file_too_big")), 413
        album_id = data.get("album_id") or None
        if album_id: own_album(int(album_id))
        # server-side dedupe by client hash before transferring bytes
        sha = str(data.get("sha256", "")).lower()
        if re.fullmatch(r"[0-9a-f]{64}", sha or ""):
            existing = g.db.execute("SELECT id FROM assets WHERE owner_id=? AND sha256=?",
                                    (g.user["id"], sha)).fetchone()
            if existing:
                if album_id:
                    g.db.execute("INSERT OR IGNORE INTO album_assets VALUES(?,?)", (int(album_id), existing["id"])); g.db.commit()
                return jsonify(ok=True, duplicate=True, asset_id=existing["id"], message=t("duplicate"))
        upload_id = secrets.token_urlsafe(24)
        total = (size + chunk_size - 1) // chunk_size
        g.db.execute("INSERT INTO uploads VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (upload_id, g.user["id"], filename, size, sha, chunk_size, total, "[]",
             int(album_id) if album_id else None, str(data.get("tags", ""))[:300],
             str(data.get("description", ""))[:2000], "active", now_iso())); g.db.commit()
        (app.config["DATA_DIR"] / "uploads" / upload_id).mkdir(parents=True, exist_ok=True)
        return jsonify(ok=True, upload_id=upload_id, chunk_size=chunk_size, total_chunks=total, received=[])

    def own_upload(upload_id):
        ensure_upload_tables(g.db)
        u = g.db.execute("SELECT * FROM uploads WHERE id=? AND owner_id=?", (upload_id, g.user["id"])).fetchone()
        if not u: abort(404)
        return u

    @app.route("/api/uploads/<upload_id>/chunk/<int:n>", methods=["POST"])
    @login_required
    def upload_chunk(upload_id, n):
        u = own_upload(upload_id)
        if u["status"] != "active" or n < 0 or n >= u["total_chunks"]: abort(400)
        body = request.get_data()
        expected = u["chunk_size"] if n < u["total_chunks"] - 1 else u["size"] - u["chunk_size"] * (u["total_chunks"] - 1)
        if len(body) != expected: return jsonify(ok=False, error="chunk size mismatch"), 400
        folder = app.config["DATA_DIR"] / "uploads" / upload_id; folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{n:06d}.part").write_bytes(body)
        received = sorted(set(json.loads(u["received"])) | {n})
        g.db.execute("UPDATE uploads SET received=? WHERE id=?", (json.dumps(received), upload_id)); g.db.commit()
        return jsonify(ok=True, received=received, total_chunks=u["total_chunks"])

    @app.route("/api/uploads/<upload_id>/status")
    @login_required
    def upload_status(upload_id):
        u = own_upload(upload_id)
        return jsonify(ok=True, received=json.loads(u["received"]), total_chunks=u["total_chunks"], status=u["status"])

    @app.route("/api/uploads/<upload_id>/complete", methods=["POST"])
    @login_required
    def upload_complete(upload_id):
        u = own_upload(upload_id); received = set(json.loads(u["received"]))
        if received != set(range(u["total_chunks"])):
            return jsonify(ok=False, error="missing chunks", received=sorted(received)), 409
        folder = app.config["DATA_DIR"] / "uploads" / upload_id
        assembled = folder / "assembled.bin"
        with open(assembled, "wb") as out:
            for n in range(u["total_chunks"]):
                out.write((folder / f"{n:06d}.part").read_bytes())
        if assembled.stat().st_size != u["size"]:
            return jsonify(ok=False, error="size mismatch"), 422
        digest = sha256_file(assembled)
        if u["sha256"] and digest != u["sha256"]:
            return jsonify(ok=False, error="hash mismatch"), 422
        status, aid, msg = store_asset(app, g.db, g.user["id"], str(assembled), u["filename"],
                                       description=u["description"], album_id=u["album_id"])
        if aid and u["tags"]:
            for tag in [x.strip()[:60] for x in re.split(r"[,，]", u["tags"]) if x.strip()]:
                g.db.execute("INSERT OR IGNORE INTO asset_tags VALUES(?,?)", (aid, tag))
        g.db.execute("UPDATE uploads SET status='done' WHERE id=?", (upload_id,)); g.db.commit()
        shutil.rmtree(folder, ignore_errors=True)
        return jsonify(ok=True, status=status, asset_id=aid, message=t(msg), sha256=digest)

    @app.route("/api/uploads/<upload_id>", methods=["DELETE"])
    @login_required
    def upload_cancel(upload_id):
        own_upload(upload_id)
        g.db.execute("UPDATE uploads SET status='cancelled' WHERE id=?", (upload_id,)); g.db.commit()
        shutil.rmtree(app.config["DATA_DIR"] / "uploads" / upload_id, ignore_errors=True)
        return jsonify(ok=True)

    @app.route("/api/batch/trash", methods=["POST"])
    @login_required
    def batch_trash():
        ids = [int(x) for x in (request.get_json(force=True, silent=True) or {}).get("ids", [])]
        for aid in ids:
            g.db.execute("UPDATE assets SET trashed_at=? WHERE id=? AND owner_id=?", (now_iso(), aid, g.user["id"]))
        g.db.commit(); return jsonify(ok=True, trashed=len(ids))

    # ---- recap film + anniversary mode (v0.2.0) ----
    def recap_pick(ids):
        """Own image assets in given order; returns (assets, private_blocked)."""
        assets, blocked = [], False
        seen = set()
        for aid in ids:
            if aid in seen: continue
            seen.add(aid)
            a = g.db.execute("SELECT * FROM assets WHERE id=? AND owner_id=? AND trashed_at IS NULL AND kind='image'",
                             (aid, g.user["id"])).fetchone()
            if not a: continue
            if a["is_private"] and session.get("private_until", 0) < time.time():
                blocked = True; continue
            assets.append(a)
        return assets, blocked

    def recap_default_ids():
        if request.args.get("ids"):
            return [int(x) for x in request.args["ids"].split(",") if x.strip().isdigit()], "selected"
        if request.args.get("album_id", type=int):
            al = own_album(request.args["album_id"])
            rows = g.db.execute("""SELECT a.id FROM assets a JOIN album_assets aa ON aa.asset_id=a.id
                WHERE aa.album_id=? AND a.owner_id=? AND a.trashed_at IS NULL AND a.kind='image'
                ORDER BY a.taken_at LIMIT 60""", (al["id"], g.user["id"])).fetchall()
            return [r["id"] for r in rows], al["name"]
        if request.args.get("from") or request.args.get("to") or request.args.get("tag"):
            sql = """SELECT DISTINCT a.id FROM assets a LEFT JOIN asset_tags at ON at.asset_id=a.id
                     WHERE a.owner_id=? AND a.trashed_at IS NULL AND a.kind='image' AND a.is_private=0"""
            params = [g.user["id"]]
            if request.args.get("from"): sql += " AND substr(a.taken_at,1,10)>=?"; params.append(request.args["from"][:10])
            if request.args.get("to"): sql += " AND substr(a.taken_at,1,10)<=?"; params.append(request.args["to"][:10])
            if request.args.get("tag"): sql += " AND at.tag=?"; params.append(request.args["tag"][:60])
            sql += " ORDER BY a.taken_at LIMIT 60"
            return [r["id"] for r in g.db.execute(sql, params).fetchall()], "found"
        if request.args.get("source") == "memories":
            rows = g.db.execute("""SELECT id FROM assets WHERE owner_id=? AND trashed_at IS NULL AND kind='image'
                AND is_private=0 AND substr(taken_at,6,5)=? ORDER BY taken_at LIMIT 60""",
                (g.user["id"], datetime.now().strftime("%m-%d"))).fetchall()
            return [r["id"] for r in rows], "memories"
        rows = g.db.execute("""SELECT id FROM assets WHERE owner_id=? AND trashed_at IS NULL AND kind='image'
            AND is_private=0 AND archived=0 ORDER BY taken_at DESC LIMIT 24""", (g.user["id"],)).fetchall()
        return [r["id"] for r in reversed(rows)], "timeline"

    def anniversary_banners():
        rows = g.db.execute("SELECT * FROM anniversaries WHERE owner_id=? AND enabled=1 ORDER BY anniv_date",
                            (g.user["id"],)).fetchall()
        out = []
        for r in rows:
            try: info = anniversary_info(r["anniv_date"])
            except Exception: continue
            if info["is_today"] or info["days_until"] <= r["remind_days"]:
                occ = OCCASIONS.get(r["occasion"], OCCASIONS["custom"])
                out.append((r, info, occ))
        return out

    @app.route("/recap")
    @login_required
    def recap_page():
        ids, source_label = recap_default_ids()
        assets, blocked = recap_pick(ids)
        albums_rows = g.db.execute("SELECT * FROM albums WHERE owner_id=? ORDER BY name", (g.user["id"],)).fetchall()
        album_opts = "".join(f'<option value="{r["id"]}">{esc(r["name"])}</option>' for r in albums_rows)
        occ_opts = "".join(
            f'<option value="{k}">{v["icon"]} {esc(v["title"][lang()])}</option>' for k, v in OCCASIONS.items())
        layout_opts = "".join(
            f'<option value="{k}">{esc(LAYOUT_NAMES[lang()][k])}</option>' for k in RECAP_LAYOUTS)
        cards = ""
        for i, a in enumerate(assets):
            cards += f"""<label class="select-card recap-card">
            <input type="checkbox" name="ids" value="{a['id']}" checked>
            <img loading="lazy" src="/thumb/{a['id']}" alt="{esc(a['original_name'])}">
            <span>{esc((a['taken_at'] or '')[:10])} {esc(a['description'][:18])}</span>
            <span class="advanced-only">{rt('order_hint')[:4]} <input type="number" name="order_{a['id']}" value="{i+1}" min="1" style="width:4.5rem"></span>
            <span class="check"><input type="radio" name="cover_id" value="{a['id']}" {'checked' if i == 0 else ''}> ☆ {rt('cover')}</span>
            </label>"""
        jobs = g.db.execute("SELECT * FROM recap_jobs WHERE owner_id=? ORDER BY id DESC LIMIT 12",
                            (g.user["id"],)).fetchall()
        job_rows = ""
        for j in jobs:
            link = f' · <a href="/asset/{j["result_asset_id"]}">{rt("result_saved")}</a>' if j["result_asset_id"] else ""
            poster = f' · <a href="/asset/{j["poster_asset_id"]}">{rt("poster_saved")}</a>' if j["poster_asset_id"] else ""
            cancel = (f'<form method="post" action="/recap/jobs/{j["id"]}/cancel" class="inline">'
                      f'<input type="hidden" name="csrf" value="{session["csrf"]}">'
                      f'<button class="btn small" type="submit">{rt("cancel")}</button></form>'
                      if j["status"] in ("queued", "running") else "")
            job_rows += (f'<li><a href="/recap/jobs/{j["id"]}">{esc(j["title"])}</a> · '
                         f'{esc(LAYOUT_NAMES[lang()].get(j["layout"], j["layout"]))} · {rt(j["status"]) if j["status"] in RT["zh-Hant"] else esc(j["status"])} '
                         f'{j["progress"]}%{link}{poster} {cancel}'
                         f'{"<br><small>" + esc(j["message"]) + "</small>" if j["status"] == "failed" else ""}</li>')
        annivs = g.db.execute("SELECT * FROM anniversaries WHERE owner_id=? ORDER BY anniv_date",
                              (g.user["id"],)).fetchall()
        anniv_rows = ""
        for r in annivs:
            try: info = anniversary_info(r["anniv_date"])
            except Exception: info = {"years": 0, "days_together": 0, "days_until": 0, "is_today": False, "upcoming_year": 1}
            occ = OCCASIONS.get(r["occasion"], OCCASIONS["custom"])
            when = rt("today_anniv") if info["is_today"] else rt("days_until").format(n=info["days_until"])
            anniv_rows += f"""<li>{occ['icon']} {esc(r['names'] or occ['title'][lang()])} · {esc(r['anniv_date'])}
            · {rt('nth_year').format(n=info['upcoming_year'])} · {rt('years_together').format(days=info['days_together'])} · {when}
            <form method="post" action="/anniversaries/{r['id']}/toggle" class="inline">
            <input type="hidden" name="csrf" value="{session['csrf']}">
            <button class="btn small" type="submit">{'🔔' if r['enabled'] else '🔕'}</button></form>
            <form method="post" action="/anniversaries/{r['id']}/delete" class="inline">
            <input type="hidden" name="csrf" value="{session['csrf']}">
            <button class="btn small danger" type="submit">{t('delete')}</button></form></li>"""
        banners = "".join(
            f'<div class="flash" role="status">{occ["icon"]} {rt("upcoming")} '
            f'{esc(r["names"] or occ["title"][lang()])} · '
            f'{rt("today_anniv") if info["is_today"] else rt("days_until").format(n=info["days_until"])}</div>'
            for r, info, occ in anniversary_banners())
        preview_data = json.dumps([{"src": f"/thumb/{a['id']}", "date": (a["taken_at"] or "")[:10],
                                    "desc": a["description"]} for a in assets], ensure_ascii=False)
        occ_data = json.dumps({k: {"title": v["title"][lang()], "blessing": v["blessing"][lang()],
                                   "layout": v["layout"], "tone": v["tone"]} for k, v in OCCASIONS.items()},
                              ensure_ascii=False)
        ffmpeg_warn = "" if shutil.which("ffmpeg") else f'<p class="warn">⚠️ {rt("no_ffmpeg")}</p>'
        body = f"""<h1 class="page-title">🎬 {rt('recap')}</h1><p>{rt('recap_intro')}</p>{banners}{ffmpeg_warn}
        {'<p class="warn">🔒 ' + rt('private_blocked') + '</p>' if blocked else ''}
        <p class="steps">{rt('step1')} → {rt('step2')} → {rt('step3')}</p>
        <section class="panel"><h2>{rt('preview')}</h2>
        <div class="recap-preview-wrap"><canvas id="recapCanvas" width="540" height="960"
          aria-label="{rt('preview')}"></canvas></div>
        <div class="actions center"><button class="btn big" id="recapPlay" type="button">▶ / ⏸</button>
        <button class="btn big" id="recapNext" type="button">→</button></div>
        <p class="hint">{rt('share_warn')} {rt('voice_later')}</p></section>
        <form method="post" action="/recap/create" enctype="multipart/form-data" id="recapForm">
        <input type="hidden" name="csrf" value="{session['csrf']}">
        <input type="hidden" name="source_label" value="{esc(source_label)}">
        <section class="panel"><h2>🎂 {rt('anniversary')}</h2>
        <div class="queue-opts">
        <label>{rt('occasion')}<select name="occasion" id="occasionSel"><option value="">—</option>{occ_opts}</select></label>
        <label>{rt('names')}<input name="names" id="namesInput" maxlength="80"></label>
        <label>{rt('anniv_date')}<input name="anniv_date" id="annivDate" type="date"></label>
        <label class="advanced-only">{rt('tone')}<input name="tone" id="toneInput" type="color" value="#0f5132"></label>
        </div><p id="annivInfo" class="hint" aria-live="polite"></p></section>
        <section class="panel"><h2>{rt('layout')}</h2><div class="queue-opts">
        <label>{rt('layout')}<select name="layout" id="layoutSel">{layout_opts}</select></label>
        <label>{rt('ratio')}<select name="ratio" id="ratioSel">
          <option value="9:16" selected>9:16</option><option value="1:1">1:1</option><option value="16:9">16:9</option></select></label>
        <label>{rt('title')}<input name="title" id="titleInput" maxlength="80"></label>
        <label>{rt('subtitle')}<input name="blessing" id="blessingInput" maxlength="160"></label>
        <label class="advanced-only">{rt('seconds')}<input name="seconds_per" type="number" step="0.5" min="1" max="6" value="2.5"></label>
        <label class="advanced-only">{rt('fill')}<select name="fill">
          <option value="blur">{rt('fill_blur')}</option><option value="color">{rt('fill_color')}</option>
          <option value="cover">{rt('fill_cover')}</option></select></label>
        <label class="check advanced-only"><input type="checkbox" name="show_date" value="1" checked> {rt('show_date')}</label>
        <label class="check advanced-only"><input type="checkbox" name="show_desc" value="1" checked> {rt('show_desc')}</label>
        <label>{rt('music')}<input type="file" name="music" accept="audio/*,.mp3,.m4a,.wav,.ogg"></label>
        </div><p class="hint">{rt('music_note')}</p></section>
        <section class="panel"><h2>{t('photos')} ({len(assets)})</h2>
        <p class="hint advanced-only">{rt('order_hint')}</p>
        <div class="grid select-grid">{cards or '<p>' + rt('need_photos') + '</p>'}</div></section>
        <div class="actions center">
        <button class="btn primary big" type="submit" name="auto" value="1">✨ {rt('auto_make')}</button>
        <button class="btn big" type="submit">🎬 {rt('make')}</button>
        <button class="btn big" type="submit" formaction="/recap/poster" name="size" value="a4">🖼️ {rt('poster_a4')}</button>
        <button class="btn big" type="submit" formaction="/recap/poster" name="size" value="4:5">🖼️ {rt('poster_45')}</button>
        </div></form>
        <section class="panel"><h2>🔎 {rt('find_photos')}</h2><p class="hint">{rt('confirm_pick')}</p>
        <form method="get" action="/recap" class="inline-form">
        <label>{rt('date_from')}<input type="date" name="from"></label>
        <label>{rt('date_to')}<input type="date" name="to"></label>
        <label>{rt('tag')}<input name="tag"></label>
        <label>{t('albums')}<select name="album_id"><option value="">—</option>{album_opts}</select></label>
        <button class="btn" type="submit">{rt('find_photos')}</button></form></section>
        <section class="panel"><h2>🔔 {rt('anniversary')}</h2>
        <form method="post" action="/anniversaries" class="inline-form">
        <input type="hidden" name="csrf" value="{session['csrf']}">
        <label>{rt('occasion')}<select name="occasion">{occ_opts}</select></label>
        <label>{rt('names')}<input name="names" maxlength="80"></label>
        <label>{rt('anniv_date')}<input name="anniv_date" type="date" required></label>
        <label>{rt('remind')}<select name="remind_days">
          <option value="0">{rt('remind_off')}</option><option value="1">1</option>
          <option value="3">3</option><option value="7" selected>7</option><option value="14">14</option></select></label>
        <button class="btn primary" type="submit">{rt('save_anniv')}</button></form>
        <ul class="plain">{anniv_rows or '<li>—</li>'}</ul></section>
        <section class="panel"><h2>{rt('jobs')}</h2><ul class="plain">{job_rows or '<li>—</li>'}</ul></section>
        <script>window.MV_RECAP={{photos:{preview_data},occasions:{occ_data},
        strings:{{yearsTogether:{json.dumps(rt('years_together'))},nthYear:{json.dumps(rt('nth_year'))},
        today:{json.dumps(rt('today_anniv'))},daysUntil:{json.dumps(rt('days_until'))}}}}}</script>
        <script src="/static/recap.js"></script>"""
        return page(rt("recap"), body, "photos")

    def recap_form_assets():
        ids = [int(x) for x in request.form.getlist("ids") if x.isdigit()]
        ids.sort(key=lambda aid: int(request.form.get(f"order_{aid}", 9999) or 9999))
        return recap_pick(ids)

    def recap_form_opts(assets):
        occasion = request.form.get("occasion", "")
        if occasion not in OCCASIONS: occasion = ""
        names = request.form.get("names", "").strip()[:80]
        anniv_date = request.form.get("anniv_date", "")[:10]
        title = request.form.get("title", "").strip()[:80]
        blessing = request.form.get("blessing", "").strip()[:160]
        layout = request.form.get("layout", "")
        if layout not in RECAP_LAYOUTS:
            layout = OCCASIONS[occasion]["layout"] if occasion else (
                "floating" if len(assets) <= 8 else "diary" if len(assets) <= 16 else "calendar")
        if request.form.get("auto") and occasion:
            layout = OCCASIONS[occasion]["layout"]
        info = None
        if anniv_date:
            try: info = anniversary_info(anniv_date)
            except Exception: anniv_date = ""
        if not title:
            if occasion:
                title = OCCASIONS[occasion]["title"][lang()]
                if names: title = f"{names} · {title}"
                if info and info["years"] > 0: title += f" · {rt('nth_year').format(n=info['years'])}"
            else:
                months = sorted({(a["taken_at"] or "")[:7] for a in assets if a["taken_at"]})
                title = (months[0] + " " if months else "") + rt("recap")
        if not blessing and occasion:
            blessing = OCCASIONS[occasion]["blessing"][lang()]
            if info: blessing += " " + rt("years_together").format(days=info["days_together"])
        ratio = request.form.get("ratio", "9:16")
        if ratio not in ("9:16", "1:1", "16:9"): ratio = "9:16"
        try: seconds = min(max(float(request.form.get("seconds_per", 2.5)), 1.0), 6.0)
        except ValueError: seconds = 2.5
        fill = request.form.get("fill", "blur")
        if fill not in ("blur", "color", "cover"): fill = "blur"
        tone = request.form.get("tone", "")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", tone or ""):
            tone = OCCASIONS[occasion]["tone"] if occasion else "#0f5132"
        return dict(occasion=occasion, names=names, anniv_date=anniv_date, title=title,
                    blessing=blessing, layout=layout, ratio=ratio, seconds_per=seconds,
                    fill=fill, tone=tone,
                    show_date=1 if request.form.get("show_date") or mode() == "general" else 0,
                    show_desc=1 if request.form.get("show_desc") or mode() == "general" else 0)

    @app.route("/recap/create", methods=["POST"])
    @login_required
    def recap_create():
        assets, blocked = recap_form_assets()
        if blocked:
            flash(rt("private_blocked"), "error"); return redirect("/private")
        if len(assets) < 2:
            flash(rt("need_photos"), "error"); return redirect("/recap")
        if len(assets) > recap_limits()["max_photos"]:
            flash(rt("too_many"), "error"); return redirect("/recap")
        if not shutil.which("ffmpeg"):
            flash(rt("no_ffmpeg"), "error"); return redirect("/recap")
        opts = recap_form_opts(assets)
        music_path, music_name = None, ""
        mf = request.files.get("music")
        if mf and mf.filename:
            ext = Path(mf.filename).suffix.lower()
            if ext not in (".mp3", ".m4a", ".wav", ".ogg", ".aac"):
                flash(t("unsupported"), "error"); return redirect("/recap")
            tmpdir = app.config["DATA_DIR"] / "recap_tmp"; tmpdir.mkdir(parents=True, exist_ok=True)
            music_path = str(tmpdir / f"music-{secrets.token_urlsafe(12)}{ext}")
            mf.save(music_path)
            if Path(music_path).stat().st_size > 30 * 1024 * 1024:
                os.unlink(music_path); flash(t("file_too_big"), "error"); return redirect("/recap")
            music_name = Path(mf.filename).name[:120]
        cover_id = request.form.get("cover_id", type=int)
        if cover_id not in [a["id"] for a in assets]: cover_id = assets[0]["id"]
        cur = g.db.execute("""INSERT INTO recap_jobs(owner_id,title,layout,ratio,seconds_per,fill,show_date,show_desc,
            cover_asset_id,source_label,asset_ids,occasion,names,anniv_date,blessing,music_name,created_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (g.user["id"], opts["title"], opts["layout"], opts["ratio"], opts["seconds_per"], opts["fill"],
             opts["show_date"], opts["show_desc"], cover_id,
             request.form.get("source_label", "selected")[:80],
             json.dumps([a["id"] for a in assets]), opts["occasion"], opts["names"], opts["anniv_date"],
             opts["blessing"], music_name, now_iso()))
        g.db.commit(); job_id = cur.lastrowid
        if os.environ.get("RECAP_SYNC") == "1":
            run_recap_job(app, job_id, music_path)
        else:
            threading.Thread(target=run_recap_job, args=(app, job_id, music_path),
                             daemon=True, name=f"recap-{job_id}").start()
        return redirect(f"/recap/jobs/{job_id}")

    @app.route("/recap/poster", methods=["POST"])
    @login_required
    def recap_poster():
        assets, blocked = recap_form_assets()
        if blocked:
            flash(rt("private_blocked"), "error"); return redirect("/private")
        if len(assets) < 1:
            flash(rt("need_photos"), "error"); return redirect("/recap")
        opts = recap_form_opts(assets)
        photos = [_load_photo(asset_path(app, a)) for a in assets[:12]]
        metas = [dict(date=(a["taken_at"] or "")[:10], desc=a["description"]) for a in assets[:12]]
        size = "a4" if request.form.get("size") == "a4" else "4:5"
        poster = make_poster(photos, metas, dict(opts, footer=f"{opts['title']} · MemoryVault HK"), size)
        buf = io.BytesIO(); poster.save(buf, "PNG"); buf.seek(0)
        return send_file(buf, mimetype="image/png", as_attachment=True,
                         download_name=f"recap-poster-{size.replace(':', 'x')}.png")

    def own_job(job_id):
        job = g.db.execute("SELECT * FROM recap_jobs WHERE id=? AND owner_id=?",
                           (job_id, g.user["id"])).fetchone()
        if not job: abort(404)
        return job

    @app.route("/recap/jobs/<int:job_id>")
    @login_required
    def recap_job_page(job_id):
        job = own_job(job_id)
        media = ""
        if job["result_asset_id"]:
            media = f"""<video class="detail-media" controls playsinline src="/media/{job['result_asset_id']}"></video>
            <p class="warn">{rt('share_warn')}</p>
            <div class="actions"><a class="btn primary big" href="/media/{job['result_asset_id']}?download=1">{t('download')} MP4</a>
            <a class="btn big" href="/asset/{job['result_asset_id']}">{rt('result_saved')}</a>
            {'<a class="btn big" href="/media/%d?download=1">%s PNG</a>' % (job['poster_asset_id'], rt('poster_45')) if job['poster_asset_id'] else ''}
            </div>{share_form(asset_id=job['result_asset_id'])}"""
        cancel = (f'<form method="post" action="/recap/jobs/{job["id"]}/cancel">'
                  f'<input type="hidden" name="csrf" value="{session["csrf"]}">'
                  f'<button class="btn danger big" type="submit">{rt("cancel")}</button></form>'
                  if job["status"] in ("queued", "running") else "")
        body = f"""<a class="back" href="/recap">← {rt('recap')}</a>
        <h1 class="page-title">{esc(job['title'])}</h1>
        <p>{esc(LAYOUT_NAMES[lang()].get(job['layout'], job['layout']))} · {esc(job['ratio'])} ·
        {rt('source')}: {esc(job['source_label'])} · {len(json.loads(job['asset_ids']))} {t('items')}</p>
        <div class="progress-wrap"><div id="jobBar" class="progress" style="width:{job['progress']}%"></div></div>
        <p id="jobStatus" role="status">{rt(job['status']) if job['status'] in RT['zh-Hant'] else esc(job['status'])} {job['progress']}%
        {'· ' + esc(job['message']) if job['status'] == 'failed' else ''}</p>
        {media}{cancel}
        <script>window.MV_JOB={job['id']}</script><script src="/static/recap.js"></script>"""
        return page(job["title"], body, "photos")

    @app.route("/api/recap/jobs/<int:job_id>")
    @login_required
    def recap_job_api(job_id):
        job = own_job(job_id)
        return jsonify(ok=True, id=job["id"], status=job["status"], progress=job["progress"],
                       message=job["message"], result_asset_id=job["result_asset_id"],
                       poster_asset_id=job["poster_asset_id"])

    @app.route("/recap/jobs/<int:job_id>/cancel", methods=["POST"])
    @login_required
    def recap_job_cancel(job_id):
        job = own_job(job_id)
        if job["status"] in ("queued", "running"):
            g.db.execute("UPDATE recap_jobs SET status='cancelled',finished_at=? WHERE id=?",
                         (now_iso(), job_id)); g.db.commit()
            with _recap_lock: proc = _recap_procs.get(job_id)
            if proc:
                try: proc.terminate()
                except Exception: pass
        return redirect(f"/recap/jobs/{job_id}")

    @app.route("/anniversaries", methods=["POST"])
    @login_required
    def anniversary_create():
        occasion = request.form.get("occasion", "custom")
        if occasion not in OCCASIONS: occasion = "custom"
        anniv_date = request.form.get("anniv_date", "")[:10]
        try: anniversary_info(anniv_date)
        except Exception:
            flash(t("required"), "error"); return redirect("/recap")
        try: remind = min(max(int(request.form.get("remind_days", 7)), 0), 60)
        except ValueError: remind = 7
        g.db.execute("INSERT INTO anniversaries(owner_id,occasion,names,anniv_date,remind_days,enabled,created_at) VALUES(?,?,?,?,?,?,?)",
                     (g.user["id"], occasion, request.form.get("names", "").strip()[:80],
                      anniv_date, remind, 1 if remind > 0 else 0, now_iso()))
        g.db.commit(); flash(t("saved"), "ok"); return redirect("/recap")

    @app.route("/anniversaries/<int:anniv_id>/toggle", methods=["POST"])
    @login_required
    def anniversary_toggle(anniv_id):
        g.db.execute("UPDATE anniversaries SET enabled=1-enabled WHERE id=? AND owner_id=?",
                     (anniv_id, g.user["id"])); g.db.commit()
        return redirect("/recap")

    @app.route("/anniversaries/<int:anniv_id>/delete", methods=["POST"])
    @login_required
    def anniversary_delete(anniv_id):
        g.db.execute("DELETE FROM anniversaries WHERE id=? AND owner_id=?", (anniv_id, g.user["id"]))
        g.db.commit(); return redirect("/recap")


    # ---- QR pairing + device tokens + WebDAV upload endpoint ----
    @app.route("/pair/new", methods=["POST"])
    @login_required
    def pair_new():
        ensure_upload_tables(g.db)
        code = secrets.token_urlsafe(32)
        g.db.execute("INSERT INTO pairing_codes VALUES(?,?,?,0)",
                     (hashlib.sha256(code.encode()).hexdigest(), g.user["id"], time.time() + 600)); g.db.commit()
        url = request.host_url.rstrip("/") + "/pair?code=" + code
        qr_svg = ""
        try:
            import segno
            buf = io.BytesIO(); segno.make(url, error="m").save(buf, kind="svg", scale=6, border=2)
            qr_svg = buf.getvalue().decode()
        except Exception: qr_svg = ""
        body = f"""<h1 class="page-title">📱 QR</h1><div class="panel center">
        <div class="qr">{qr_svg}</div><p class="mono break">{esc(url)}</p>
        <p class="hint">10 min · one-time</p><a class="btn" href="/upload">{t('upload')}</a></div>"""
        return page("QR", body, "upload")

    @app.route("/pair")
    def pair():
        ensure_upload_tables(g.db)
        code = request.args.get("code", "")
        row = g.db.execute("SELECT * FROM pairing_codes WHERE code_hash=? AND used=0 AND expires_at>?",
                           (hashlib.sha256(code.encode()).hexdigest(), time.time())).fetchone()
        if not row: abort(404)
        g.db.execute("UPDATE pairing_codes SET used=1 WHERE code_hash=?", (row["code_hash"],)); g.db.commit()
        session.clear(); session["csrf"] = secrets.token_urlsafe(32)
        session["uid"] = row["user_id"]; session.permanent = True
        return redirect("/upload")

    @app.route("/device-tokens", methods=["POST"])
    @login_required
    def device_token_create():
        ensure_upload_tables(g.db)
        token = secrets.token_urlsafe(32)
        g.db.execute("INSERT INTO device_tokens(user_id,name,token_hash,created_at) VALUES(?,?,?,?)",
                     (g.user["id"], request.form.get("name", "device")[:80],
                      hashlib.sha256(token.encode()).hexdigest(), now_iso())); g.db.commit()
        body = f"""<h1 class="page-title">🔑</h1><div class="panel">
        <div class="copy-row"><input id="devToken" readonly value="{esc(token)}">
        <button class="btn primary" type="button" data-copy="devToken">{t('copy')}</button></div>
        <p class="hint">WebDAV: PUT {esc(request.host_url.rstrip('/'))}/dav/filename.jpg · Basic auth username = token, password = token</p>
        <a class="btn" href="/settings">{t('settings')}</a></div>"""
        return page("Token", body, "settings")

    @app.route("/device-tokens/<int:token_id>/revoke", methods=["POST"])
    @login_required
    def device_token_revoke(token_id):
        ensure_upload_tables(g.db)
        g.db.execute("UPDATE device_tokens SET revoked=1 WHERE id=? AND user_id=?", (token_id, g.user["id"])); g.db.commit()
        return redirect("/settings")

    @app.route("/dav/<path:filename>", methods=["PUT", "PROPFIND", "OPTIONS"])
    def dav(filename):
        ensure_upload_tables(g.db)
        if request.method == "OPTIONS":
            resp = app.make_response(""); resp.headers["DAV"] = "1"; resp.headers["Allow"] = "PUT, PROPFIND, OPTIONS"; return resp
        auth = request.authorization
        token = (auth.password or auth.username) if auth else request.headers.get("X-Device-Token", "")
        row = g.db.execute("SELECT * FROM device_tokens WHERE token_hash=? AND revoked=0",
                           (hashlib.sha256(str(token).encode()).hexdigest(),)).fetchone() if token else None
        if not row:
            resp = app.make_response("unauthorized", 401)
            resp.headers["WWW-Authenticate"] = 'Basic realm="MemoryVault"'; return resp
        if request.method == "PROPFIND":
            xml = ('<?xml version="1.0"?><d:multistatus xmlns:d="DAV:"><d:response>'
                   '<d:href>/dav/</d:href><d:propstat><d:prop><d:resourcetype><d:collection/>'
                   '</d:resourcetype></d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response></d:multistatus>')
            return app.make_response((xml, 207, {"Content-Type": "application/xml"}))
        name = Path(filename).name
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(name).suffix.lower()) as tmp:
            tmp.write(request.get_data()); tmp_path = tmp.name
        try:
            status, aid, msg = store_asset(app, g.db, row["user_id"], tmp_path, name)
        finally: os.unlink(tmp_path)
        g.db.execute("UPDATE device_tokens SET last_used=? WHERE id=?", (now_iso(), row["id"])); g.db.commit()
        return app.make_response((status, 201 if status == "imported" else 200))

    @app.route("/share-target", methods=["POST"])
    @login_required
    def share_target():
        count = 0
        for f in request.files.getlist("files"):
            if not f.filename: continue
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(f.filename).suffix.lower()) as tmp:
                f.save(tmp.name); tmp_path = tmp.name
            try:
                status, aid, msg = store_asset(app, g.db, g.user["id"], tmp_path, f.filename)
                count += 1 if status == "imported" else 0
            finally: os.unlink(tmp_path)
        flash(f"{t('imported')} {count}", "ok"); return redirect("/")

def share_form(asset_id=None, album_id=None):
    hidden = ""
    if asset_id: hidden += f'<input type="hidden" name="asset_id" value="{asset_id}">'
    if album_id: hidden += f'<input type="hidden" name="album_id" value="{album_id}">'
    export = f'<a class="btn" href="/albums/{album_id}/export">{t("download")} ZIP</a>' if album_id else ""
    return f"""<section class="panel"><h2>{t('share_title')}</h2>
    <form method="post" action="/share/create" class="inline-form">
    <input type="hidden" name="csrf" value="{session.get('csrf','')}">{hidden}
    <label>{t('share_days')}<input name="days" type="number" value="7" min="1" max="365"></label>
    <label>{t('share_password')}<input name="password" type="password" autocomplete="off"></label>
    <button class="btn primary" type="submit">{t('create_share')}</button>{export}</form></section>"""

def home_tools():
    labels = {"zh-Hant": ("當年今日", "批量整理", "清理中心", "幻燈片", "封存", "私密"),
              "zh-Hans": ("当年今日", "批量整理", "清理中心", "幻灯片", "封存", "私密"),
              "en": ("Memories", "Organise", "Cleanup", "Slideshow", "Archive", "Private")}
    a, b, c, d, e, f = labels[lang()]
    return (f'<nav class="tools" aria-label="tools"><a class="btn primary" href="/recap">🎬 {rt("recap")}</a>'
            f'<a class="btn" href="/memories">🕰️ {a}</a>'
            f'<a class="btn" href="/organise">☑️ {b}</a><a class="btn" href="/cleanup">🧹 {c}</a>'
            f'<a class="btn" href="/slideshow">📺 {d}</a><a class="btn" href="/archive">🗄️ {e}</a>'
            f'<a class="btn" href="/private">🔒 {f}</a></nav>')

def start_scheduler(app):
    import threading
    if os.environ.get("MEMORYVAULT_SCHEDULER", "1") == "0": return
    def loop():
        while True:
            time.sleep(60)
            try:
                with app.app_context():
                    db = db_conn(app); ensure_backup_tables(db)
                    if get_setting(db, "schedule_enabled", "0") != "1": db.close(); continue
                    hour = int(get_setting(db, "schedule_hour", "3"))
                    now = datetime.now()
                    if now.hour < hour: db.close(); continue
                    today = now.strftime("%Y-%m-%d")
                    done = db.execute("SELECT COUNT(*) c FROM backup_runs WHERE status='success' AND substr(started_at,1,10)=?",
                                      (today,)).fetchone()["c"]
                    if done: db.close(); continue
                    for dest in db.execute("SELECT * FROM backup_destinations WHERE enabled=1").fetchall():
                        run_backup_recorded(app, db, dest)
                    db.close()
            except Exception:
                pass
    threading.Thread(target=loop, daemon=True, name="memoryvault-backup-scheduler").start()

app = None
if __name__ == "__main__":
    app = create_app(); start_scheduler(app)
    app.run(host=os.environ.get("HOST", "0.0.0.0"), port=int(os.environ.get("PORT", "8080")))
else:
    # WSGI entry (gunicorn app:app) — create lazily only when imported by a server
    if os.environ.get("MEMORYVAULT_WSGI") == "1":
        app = create_app(); start_scheduler(app)
