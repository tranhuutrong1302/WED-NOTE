"""Export Lan Chi's owner notebook to a local D1 import file (standard library only)."""
from datetime import datetime
from getpass import getpass
from pathlib import Path
from uuid import uuid4
import json
import os
import re
import sys
import urllib.error
import urllib.request

SOURCE = "https://lan-chi-so-tay.featheryapricot1.chatgpt.site"
BACKUP = Path(__file__).resolve().parents[1] / "backups" / "lan-chi-notes.sql"


class SameSiteOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, new_url):
        raise RuntimeError("Trang nguồn chuyển hướng. Đã dừng để bảo vệ PIN.")


def fetch(path, token=None, body=None):
    headers = {"Accept": "application/json", "User-Agent": "LanChiNote-Export/1.0"}
    payload = None
    if token:
        headers["Authorization"] = "Bearer " + token
    if body is not None:
        headers["Content-Type"] = "application/json"
        payload = json.dumps(body).encode()
    req = urllib.request.Request(SOURCE + path, data=payload, headers=headers)
    try:
        with urllib.request.build_opener(SameSiteOnly()).open(req, timeout=45) as res:
            return json.load(res)
    except urllib.error.HTTPError as err:
        if err.code == 401:
            raise RuntimeError("Sai PIN hoặc phiên đã hết hiệu lực.") from None
        raise RuntimeError("Trang nguồn trả về HTTP " + str(err.code)) from None


def sql_text(value):
    return "CAST(X'" + value.encode("utf-8").hex() + "' AS TEXT)"


def write_record(out, stage, n):
    slug = n["slug"]
    if not re.fullmatch("[a-f0-9]{24}", slug):
        raise ValueError("Mã trang không hợp lệ.")
    if type(n["is_private"]) is not int or n["is_private"] not in (0, 1):
        raise ValueError("Quyền chia sẻ không hợp lệ.")
    if any(type(n[k]) is not int for k in ("created_at", "updated_at", "version")):
        raise ValueError("Thông tin phiên bản không hợp lệ.")
    # Each D1 SQL statement stays below its size limit even for long Vietnamese notes.
    out.write(f"INSERT INTO {stage}(body) VALUES ('');\n")
    for i in range(0, len(n["content"]), 6000):
        chunk = sql_text(n["content"][i:i+6000])
        out.write(f"UPDATE {stage} SET body=body || {chunk};\n")
    out.write("INSERT INTO notes(slug,title,content,kind,is_private,created_at,updated_at,version) SELECT ")
    columns = [sql_text(slug), sql_text(n["title"]), "body", sql_text(n["kind"]),
               *(str(n[k]) for k in ("is_private", "created_at", "updated_at", "version"))]
    out.write(",".join(columns) + f" FROM {stage} WHERE 1 ON CONFLICT(slug) DO NOTHING;\n")
    out.write(f"DELETE FROM {stage};\n")


def snapshot(rows):
    return {row["slug"]: row["version"] for row in rows}


def main():
    print("Sổ nguồn:", SOURCE)
    token = fetch("/api/verify-pin", body={"pin": getpass("PIN của sổ nguồn: ")})["token"]
    rows = fetch("/api/notes", token)["notes"]
    BACKUP.parent.mkdir(exist_ok=True)
    stage = "lcn_import_" + uuid4().hex
    temp = BACKUP.with_suffix("." + uuid4().hex + ".tmp")
    try:
        with temp.open("x", encoding="utf-8", newline="\n") as out:
            out.write(f"CREATE TABLE {stage}(body TEXT NOT NULL);\n")
            for index, row in enumerate(rows, 1):
                if not re.fullmatch("[a-f0-9]{24}", row["slug"]):
                    raise ValueError("Mã trang không hợp lệ.")
                n = fetch("/api/note?slug=" + row["slug"], token)["note"]
                if n["version"] != row["version"] or n["slug"] != row["slug"]:
                    raise RuntimeError("Có trang vừa thay đổi. Hãy tạm dừng sửa và chạy lại.")
                write_record(out, stage, n)
                print(f"Đã đọc {index}/{len(rows)} trang.")
            out.write(f"DROP TABLE {stage};\n")
        if snapshot(rows) != snapshot(fetch("/api/notes", token)["notes"]):
            raise RuntimeError("Sổ đã thay đổi trong lúc sao chép. Hãy chạy lại.")
        if BACKUP.exists():
            previous = BACKUP.with_name("lan-chi-notes-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".sql")
            BACKUP.rename(previous)
            print("Bản sao trước:", previous)
        os.replace(temp, BACKUP)
    finally:
        temp.unlink(missing_ok=True)
    print(f"Đã xuất {len(rows)} trang. Tệp nhập D1:", BACKUP)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, KeyError) as err:
        sys.exit("Chưa xuất xong: " + str(err))
