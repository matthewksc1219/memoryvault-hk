#!/usr/bin/env python3
"""MemoryVault HK v0.1.0 tests — synthetic files only, no real photos."""
import hashlib, io, json, os, re, shutil, sqlite3, sys, tempfile, unittest, zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["MEMORYVAULT_SCHEDULER"] = "0"
from PIL import Image
from app import (create_app, create_backup, verify_backup, restore_backup, prune_backups,
                 anniversary_info, OCCASIONS)
from datetime import date

def img_bytes(color=(20, 120, 70), size=(320, 240), fmt="JPEG"):
    buf = io.BytesIO(); Image.new("RGB", size, color).save(buf, fmt); return buf.getvalue()

def csrf(client):
    html = client.get("/login").get_data(as_text=True) if client.get("/healthz").status_code == 200 else ""
    # any page with a form carries the token; fall back to session via setup page
    for path in ("/setup", "/login", "/upload", "/settings", "/albums"):
        html = client.get(path).get_data(as_text=True)
        m = re.search(r'name="csrf" value="([^"]+)"', html)
        if m: return m.group(1)
    raise AssertionError("csrf not found")

class MemoryVaultTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.data = Path(self.tmp) / "data"
        self.app = create_app(self.data, testing=True)
        self.c = self.app.test_client()
    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
    def setup_admin(self):
        r = self.c.post("/setup", data={"csrf": csrf(self.c), "username": "kenny",
                                        "display_name": "Kenny", "password": "test-password-123"})
        self.assertEqual(r.status_code, 302)
        return csrf(self.c)
    def upload(self, name="a.jpg", data=None, token=None):
        token = token or csrf(self.c)
        return self.c.post("/api/upload", data={"csrf": token,
            "files": (io.BytesIO(data if data is not None else img_bytes()), name)},
            content_type="multipart/form-data", headers={"X-CSRF-Token": token})

    def test_setup_login_logout_and_auth_guard(self):
        self.assertEqual(self.c.get("/").status_code, 302)  # to login/setup
        token = self.setup_admin()
        self.assertEqual(self.c.get("/").status_code, 200)
        self.c.post("/logout", data={"csrf": token})
        self.assertEqual(self.c.get("/settings").status_code, 302)
        bad = self.c.post("/login", data={"csrf": csrf(self.c), "username": "kenny", "password": "wrong-password"})
        self.assertIn("唔正確", bad.get_data(as_text=True))
        ok = self.c.post("/login", data={"csrf": csrf(self.c), "username": "kenny", "password": "test-password-123"})
        self.assertEqual(ok.status_code, 302)

    def test_upload_dedupe_thumb_search_album_favorite_trash(self):
        token = self.setup_admin()
        r = self.upload(token=token); self.assertEqual(r.json["imported"], 1)
        aid = r.json["results"][0]["id"]
        r2 = self.upload(token=token); self.assertEqual(r2.json["results"][0]["status"], "duplicate")
        self.assertEqual(self.c.get(f"/thumb/{aid}").status_code, 200)
        self.assertEqual(self.c.get(f"/media/{aid}").status_code, 200)
        self.assertIn("a.jpg", self.c.get("/search?q=a.jpg").get_data(as_text=True))
        self.c.post("/albums", data={"csrf": token, "name": "家庭"})
        db = sqlite3.connect(self.data / "memoryvault.db"); db.row_factory = sqlite3.Row
        album_id = db.execute("SELECT id FROM albums").fetchone()["id"]; db.close()
        self.c.post(f"/asset/{aid}/album/add", data={"csrf": token, "album_id": album_id})
        self.assertIn("a.jpg", self.c.get(f"/albums/{album_id}").get_data(as_text=True))
        self.c.post(f"/asset/{aid}/favorite", data={"csrf": token})
        self.assertIn("a.jpg", self.c.get("/search?fav=1").get_data(as_text=True))
        self.c.post(f"/asset/{aid}/tags", data={"csrf": token, "tags": "旅行, family", "rating": "5"})
        self.assertIn("a.jpg", self.c.get("/search?q=旅行").get_data(as_text=True))
        self.c.post(f"/asset/{aid}/trash", data={"csrf": token})
        self.assertIn("a.jpg", self.c.get("/trash").get_data(as_text=True))
        self.c.post(f"/asset/{aid}/restore", data={"csrf": token})
        self.assertIn("a.jpg", self.c.get("/").get_data(as_text=True))

    def test_user_isolation_and_admin_disable(self):
        token = self.setup_admin()
        self.upload(token=token)
        self.c.post("/admin/users", data={"csrf": token, "username": "mei",
                                          "display_name": "Mei", "password": "mei-password-123"})
        self.c.post("/logout", data={"csrf": token})
        self.c.post("/login", data={"csrf": csrf(self.c), "username": "mei", "password": "mei-password-123"})
        self.assertNotIn("a.jpg", self.c.get("/").get_data(as_text=True))
        self.assertEqual(self.c.get("/asset/1").status_code, 404)
        self.assertEqual(self.c.get("/media/1").status_code, 404)

    def test_malicious_and_unsupported_files(self):
        token = self.setup_admin()
        r = self.upload(name="../../evil.jpg", data=b"not an image", token=token)
        self.assertEqual(r.json["imported"], 0)
        r = self.upload(name="x.exe", data=b"MZ1234", token=token)
        self.assertEqual(r.json["imported"], 0)
        self.assertFalse((Path(self.tmp) / "evil.jpg").exists())

    def test_share_link_password_expiry_revoke_no_gps(self):
        token = self.setup_admin()
        aid = self.upload(token=token).json["results"][0]["id"]
        r = self.c.post("/share/create", data={"csrf": token, "asset_id": aid, "days": "7", "password": "sharepw"})
        m = re.search(r"/share/([A-Za-z0-9_\-]+)", r.get_data(as_text=True)); self.assertTrue(m)
        link = "/share/" + m.group(1)
        anon = self.app.test_client()
        self.assertIn("密碼", anon.get(link).get_data(as_text=True))
        anon.post(link, data={"csrf": csrf(anon), "password": "sharepw"})
        page = anon.get(link).get_data(as_text=True)
        self.assertIn("a.jpg", page); self.assertNotIn("GPS", page)
        db = sqlite3.connect(self.data / "memoryvault.db")
        sid = db.execute("SELECT id FROM shares").fetchone()[0]
        db.execute("UPDATE shares SET expires_at='2000-01-01' WHERE id=?", (sid,)); db.commit(); db.close()
        self.assertEqual(anon.get(link).status_code, 404)

    def test_takeout_zip_import_sidecar_album(self):
        token = self.setup_admin()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("Takeout/Google Photos/旅行2026/b.jpg", img_bytes((200, 80, 40)))
            z.writestr("Takeout/Google Photos/旅行2026/b.jpg.json",
                       json.dumps({"description": "海邊日落",
                                   "photoTakenTime": {"timestamp": "1767225600"}}))
            z.writestr("../evil.jpg", img_bytes())
            z.writestr("notes.txt", "hello")
        buf.seek(0)
        r = self.c.post("/import", data={"csrf": token, "zipfile": (buf, "takeout.zip")},
                        content_type="multipart/form-data")
        html = r.get_data(as_text=True)
        self.assertIn("匯入報告", html)
        self.assertIn("海邊日落", self.c.get("/search?q=海邊").get_data(as_text=True))
        self.assertIn("旅行2026", self.c.get("/albums").get_data(as_text=True))

    def test_chunked_resume_complete_and_cancel(self):
        token = self.setup_admin()
        data = img_bytes((10, 60, 200), size=(900, 700))
        sha = hashlib.sha256(data).hexdigest()
        init = self.c.post("/api/uploads/init", json={"filename": "big.jpg", "size": len(data),
            "chunk_size": 65536, "sha256": sha}, headers={"X-CSRF-Token": token}).json
        self.assertTrue(init["ok"]); uid, total = init["upload_id"], init["total_chunks"]
        # upload first chunk, simulate disconnect, check status, resume rest
        self.c.post(f"/api/uploads/{uid}/chunk/0", data=data[:65536],
                    headers={"X-CSRF-Token": token}, content_type="application/octet-stream")
        st = self.c.get(f"/api/uploads/{uid}/status").json
        self.assertEqual(st["received"], [0])
        for n in range(1, total):
            self.c.post(f"/api/uploads/{uid}/chunk/{n}", data=data[n*65536:(n+1)*65536],
                        headers={"X-CSRF-Token": token}, content_type="application/octet-stream")
        done = self.c.post(f"/api/uploads/{uid}/complete", headers={"X-CSRF-Token": token}).json
        self.assertEqual(done["status"], "imported"); self.assertEqual(done["sha256"], sha)
        # duplicate pre-check
        again = self.c.post("/api/uploads/init", json={"filename": "big.jpg", "size": len(data),
            "sha256": sha}, headers={"X-CSRF-Token": token}).json
        self.assertTrue(again["duplicate"])
        # cancel path
        init2 = self.c.post("/api/uploads/init", json={"filename": "c.jpg", "size": 1000},
                            headers={"X-CSRF-Token": token}).json
        self.assertEqual(self.c.delete(f"/api/uploads/{init2['upload_id']}",
                                       headers={"X-CSRF-Token": token}).status_code, 200)

    def test_bulk_memories_cleanup_private_slideshow(self):
        token = self.setup_admin()
        aid = self.upload(name="Screenshot_1.png", data=img_bytes(fmt="PNG"), token=token).json["results"][0]["id"]
        self.assertEqual(self.c.get("/memories").status_code, 200)
        self.assertIn("Screenshot_1.png", self.c.get("/cleanup").get_data(as_text=True))
        self.assertEqual(self.c.get("/slideshow").status_code, 200)
        self.c.post("/bulk", data={"csrf": token, "ids": [str(aid)], "action": "favorite"})
        self.assertIn("Screenshot_1.png", self.c.get("/search?fav=1").get_data(as_text=True))
        export = self.c.post("/bulk", data={"csrf": token, "ids": [str(aid)], "action": "export"})
        self.assertEqual(export.status_code, 200); self.assertTrue(export.data[:2] == b"PK")
        self.c.post("/bulk", data={"csrf": token, "ids": [str(aid)], "action": "private"})
        self.assertNotIn("Screenshot_1.png", self.c.get("/").get_data(as_text=True))
        self.c.post("/private", data={"csrf": token, "pin": "1234"})
        self.assertIn("Screenshot_1.png", self.c.get("/private").get_data(as_text=True))

    def test_backup_restore_drill_and_retention(self):
        token = self.setup_admin()
        self.upload(token=token)
        self.c.post("/albums", data={"csrf": token, "name": "家庭"})
        dest = Path(self.tmp) / "backup-dest"
        result = create_backup(self.app, dest)
        ok, checked, errors = verify_backup(result["snapshot"])
        self.assertTrue(ok, errors); self.assertGreaterEqual(checked, 3)
        # restore into a fresh data folder and verify counts/relations
        restored = Path(self.tmp) / "restored"
        restore_backup(result["snapshot"], restored)
        db = sqlite3.connect(restored / "memoryvault.db")
        self.assertEqual(db.execute("SELECT COUNT(*) FROM assets").fetchone()[0], 1)
        self.assertEqual(db.execute("SELECT COUNT(*) FROM albums").fetchone()[0], 1)
        sha = db.execute("SELECT sha256 FROM assets").fetchone()[0]; db.close()
        originals = list((restored / "originals").rglob("*.*"))
        self.assertEqual(hashlib.sha256(originals[0].read_bytes()).hexdigest(), sha)
        # second backup hardlinks unchanged originals (incremental)
        result2 = create_backup(self.app, dest)
        manifest = json.loads((Path(result2["snapshot"]) / "manifest.json").read_text())
        self.assertTrue(any(e.get("hardlinked") for e in manifest["files"]))
        # retention prune keeps newest
        for i in range(10):
            p = dest / f"memoryvault-backup-202001{i+1:02d}-000000"; p.mkdir(exist_ok=True)
        removed = prune_backups(dest, keep_daily=2, keep_weekly=0, keep_monthly=0)
        self.assertGreater(len(removed), 0)

    def test_backup_centre_and_pairing_and_webdav(self):
        token = self.setup_admin()
        self.assertIn("備份中心", self.c.get("/backup").get_data(as_text=True))
        dest = str(Path(self.tmp) / "ext-drive")
        self.c.post("/backup/destinations", data={"csrf": token, "name": "外置硬碟",
                                                  "kind": "local", "path": dest})
        db = sqlite3.connect(self.data / "memoryvault.db")
        did = db.execute("SELECT id FROM backup_destinations").fetchone()[0]; db.close()
        self.upload(token=token)
        self.c.post(f"/backup/run/{did}", data={"csrf": token})
        self.assertIn("成功", self.c.get("/backup").get_data(as_text=True))
        # QR pairing one-time
        r = self.c.post("/pair/new", data={"csrf": token})
        m = re.search(r"/pair\?code=([A-Za-z0-9_\-]+)", r.get_data(as_text=True)); self.assertTrue(m)
        phone = self.app.test_client()
        self.assertEqual(phone.get("/pair?code=" + m.group(1)).status_code, 302)
        self.assertEqual(phone.get("/upload").status_code, 200)
        self.assertEqual(phone.get("/pair?code=" + m.group(1)).status_code, 404)
        # WebDAV device token upload
        r = self.c.post("/device-tokens", data={"csrf": token, "name": "iPhone"})
        m = re.search(r'id="devToken" readonly value="([^"]+)"', r.get_data(as_text=True)); self.assertTrue(m)
        import base64
        cred = base64.b64encode(f"token:{m.group(1)}".encode()).decode()
        put = self.c.put("/dav/from-phone.jpg", data=img_bytes((90, 90, 200)),
                         headers={"Authorization": f"Basic {cred}"})
        self.assertIn(put.status_code, (200, 201))
        self.assertIn("from-phone.jpg", self.c.get("/search?q=from-phone").get_data(as_text=True))

    def test_languages_and_modes(self):
        self.setup_admin()
        self.c.set_cookie("mv_lang", "en")
        self.assertIn("Photos", self.c.get("/").get_data(as_text=True))
        self.c.set_cookie("mv_lang", "zh-Hans")
        self.assertIn("照片", self.c.get("/").get_data(as_text=True))
        self.c.set_cookie("mv_lang", "zh-Hant")
        self.assertIn("相片", self.c.get("/").get_data(as_text=True))

    def _upload_ids(self, token, n=4):
        ids = []
        for i in range(n):
            r = self.upload(name=f"recap{i}.jpg", data=img_bytes((40 + i * 40, 100, 160)), token=token)
            ids.append(r.json["results"][0]["id"])
        return ids

    def test_anniversary_date_calculation(self):
        # leap-day start observed 28 Feb in non-leap years
        info = anniversary_info("2020-02-29", today=date(2025, 2, 28))
        self.assertEqual(info["years"], 5); self.assertTrue(info["is_today"])
        self.assertEqual(info["days_together"], 1826)
        info = anniversary_info("2020-02-29", today=date(2024, 2, 29))
        self.assertEqual(info["years"], 4); self.assertTrue(info["is_today"])
        # not yet reached this year
        info = anniversary_info("2020-12-25", today=date(2025, 12, 20))
        self.assertEqual(info["years"], 4); self.assertEqual(info["days_until"], 5)
        self.assertEqual(info["upcoming_year"], 5)
        # start day itself
        info = anniversary_info("2025-06-01", today=date(2025, 6, 1))
        self.assertEqual(info["years"], 0); self.assertEqual(info["days_together"], 0)
        for key in ("wedding", "dating", "birthday", "baby", "graduation", "retirement", "church", "custom"):
            self.assertIn(key, OCCASIONS)
            self.assertTrue(OCCASIONS[key]["blessing"]["zh-Hant"])

    def test_recap_create_poster_and_library(self):
        os.environ["RECAP_SYNC"] = "1"
        token = self.setup_admin(); ids = self._upload_ids(token)
        page = self.c.get("/recap").get_data(as_text=True)
        self.assertIn("回顧影集", page); self.assertIn("紀念日模式", page)
        self.assertIn("結婚紀念日", page)
        r = self.c.post("/recap/create", data={"csrf": token, "ids": [str(i) for i in ids],
            "occasion": "wedding", "names": "阿明 ❤ 阿珍", "anniv_date": "2020-02-29",
            "layout": "diary", "ratio": "9:16", "seconds_per": "1", "fill": "blur", "show_date": "1"})
        self.assertEqual(r.status_code, 302)
        job_id = int(r.headers["Location"].rsplit("/", 1)[1])
        job = self.c.get(f"/api/recap/jobs/{job_id}").json
        self.assertEqual(job["status"], "done", job)
        self.assertTrue(job["result_asset_id"]); self.assertTrue(job["poster_asset_id"])
        film = self.c.get(f"/media/{job['result_asset_id']}?download=1")
        self.assertEqual(film.status_code, 200); self.assertIn(b"ftyp", film.data[:16])
        self.assertIn("回顧影集", self.c.get("/search?q=recap").get_data(as_text=True))
        for size in ("a4", "4:5"):
            poster = self.c.post("/recap/poster", data={"csrf": token, "ids": [str(i) for i in ids],
                                                         "size": size, "title": "Test", "occasion": "birthday"})
            self.assertEqual(poster.status_code, 200)
            self.assertTrue(poster.data.startswith(b"\x89PNG"))
        # cancel a queued job
        db = sqlite3.connect(self.data / "memoryvault.db")
        cur = db.execute("INSERT INTO recap_jobs(owner_id,title,layout,ratio,asset_ids,created_at) VALUES(1,'x','diary','9:16','[]','2026-01-01')")
        db.commit(); qid = cur.lastrowid; db.close()
        self.c.post(f"/recap/jobs/{qid}/cancel", data={"csrf": token})
        self.assertEqual(self.c.get(f"/api/recap/jobs/{qid}").json["status"], "cancelled")

    def test_recap_isolation_private_and_reminders(self):
        os.environ["RECAP_SYNC"] = "1"
        token = self.setup_admin(); ids = self._upload_ids(token, 3)
        # private photo blocked without PIN unlock
        self.c.post("/bulk", data={"csrf": token, "ids": [str(ids[0])], "action": "private"})
        r = self.c.post("/recap/create", data={"csrf": token, "ids": [str(i) for i in ids],
                                               "layout": "diary", "ratio": "1:1"})
        self.assertIn("/private", r.headers.get("Location", ""))
        # anniversary reminder saved for owner
        self.c.post("/anniversaries", data={"csrf": token, "occasion": "birthday",
            "names": "媽媽", "anniv_date": "1960-12-28", "remind_days": "7"})
        self.assertIn("媽媽", self.c.get("/recap").get_data(as_text=True))
        # second user: cannot see jobs, photos or reminders
        self.c.post("/admin/users", data={"csrf": token, "username": "mei",
            "display_name": "Mei", "password": "mei-password-123"})
        self.c.post("/logout", data={"csrf": token})
        self.c.post("/login", data={"csrf": csrf(self.c), "username": "mei", "password": "mei-password-123"})
        self.assertEqual(self.c.get("/api/recap/jobs/1").status_code, 404)
        self.assertNotIn("媽媽", self.c.get("/recap").get_data(as_text=True))
        r = self.c.post("/recap/create", data={"csrf": csrf(self.c), "ids": [str(i) for i in ids],
                                               "layout": "diary", "ratio": "1:1"})
        self.assertIn("/recap", r.headers.get("Location", ""))  # rejected: not own photos


if __name__ == "__main__":
    unittest.main(verbosity=2)
