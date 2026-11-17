#!/usr/bin/env python3
"""
Messenger Timeline - challenge generator (Mobile Forensics, Medium)

Scenario: an insider at a hardware company is suspected of leaking an
unreleased product design to an outside contact. Players get a logical
extraction of the suspect's chat app and must reconstruct:
  * the handle of the outside contact who received the file  -> "bluefin"
  * the time the file was sent, HHMM in device local time    -> "0213"
  * the code word agreed for the handoff                     -> "falcon"
and assemble flag{bluefin_0213_falcon}.

Nothing in the data contains "flag{". The three answers live in three
different places (contacts db, message timestamp, an earlier message), so
the flag only exists once the timeline is reconstructed. Group chatter,
a second deleted-then-visible thread and decoy numbers are the noise.

Requirements: stdlib only
Usage:        python3 generate.py
"""
import sqlite3
import tempfile
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

FLAG = "flag{bluefin_0213_falcon}"

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "dist" / "chatapp_extract.zip"
TZ = timezone(timedelta(hours=3))          # device set to Africa/Nairobi, UTC+3
STAMP = (2026, 10, 29, 9, 0, 0)

# jid -> (display name from contacts, phone)
PEOPLE = {
    "254700111222@s.whatsapp.net": ("Me (suspect)", "+254700111222"),
    "254733445566@s.whatsapp.net": ("bluefin", "+254733445566"),   # saved under a handle, not a real name
    "254711223344@s.whatsapp.net": ("Amina HR", "+254711223344"),
    "254799887766@s.whatsapp.net": ("Dad", "+254799887766"),
    "254722334455@s.whatsapp.net": ("Night Pharmacy", "+254722334455"),
    "120363041122334455@g.us": ("Hardware Team \U0001F527", None),  # group
}
ME = "254700111222@s.whatsapp.net"


def ts(y, mo, d, h, mi, s=0):
    """device-local wall clock -> epoch milliseconds (what the app stores)."""
    return int(datetime(y, mo, d, h, mi, s, tzinfo=TZ).timestamp() * 1000)


# (jid, from_me, body, timestamp_ms, media_name_or_None)
MESSAGES = [
    # --- a few days of ordinary traffic (noise) ---
    ("254711223344@s.whatsapp.net", 0, "Reminder: timesheets due Friday EOD.", ts(2026, 10, 26, 10, 12), None),
    ("254711223344@s.whatsapp.net", 1, "Will do, thanks Amina.", ts(2026, 10, 26, 10, 31), None),
    ("254799887766@s.whatsapp.net", 0, "Call your mother.", ts(2026, 10, 26, 19, 2), None),
    ("120363041122334455@g.us", 0, "[Brian] standup moved to 9:30 tomorrow", ts(2026, 10, 27, 17, 40), None),
    ("120363041122334455@g.us", 0, "[Grace] the Falcon enclosure revision is in the shared drive", ts(2026, 10, 27, 17, 44), None),
    ("120363041122334455@g.us", 1, "thanks, pulling it now", ts(2026, 10, 27, 17, 51), None),
    ("120363041122334455@g.us", 0, "[Brian] please don't share Falcon outside the team, it's unreleased", ts(2026, 10, 27, 17, 53), None),
    ("254722334455@s.whatsapp.net", 1, "do you have cetirizine in stock?", ts(2026, 10, 27, 21, 15), None),
    ("254722334455@s.whatsapp.net", 0, "Yes, open till 11.", ts(2026, 10, 27, 21, 18), None),

    # --- the outside contact: handoff is arranged, then happens ---
    ("254733445566@s.whatsapp.net", 0, "got your message. same arrangement as before?", ts(2026, 10, 28, 22, 40), None),
    ("254733445566@s.whatsapp.net", 1, "yeah. the usual rate works", ts(2026, 10, 28, 22, 44), None),
    ("254733445566@s.whatsapp.net", 0, "good. send it tonight after everyone's asleep", ts(2026, 10, 28, 22, 46), None),
    ("254733445566@s.whatsapp.net", 1, "we should use a word so you know a file is from me and not a mistake", ts(2026, 10, 28, 22, 50), None),
    ("254733445566@s.whatsapp.net", 0, "sure. what do you want to use", ts(2026, 10, 28, 22, 51), None),
    ("254733445566@s.whatsapp.net", 1, "the project name is on the nose but i like it. falcon.", ts(2026, 10, 28, 22, 53), None),
    ("254733445566@s.whatsapp.net", 0, "falcon it is. i'll know it's the real one when i see it", ts(2026, 10, 28, 22, 54), None),
    # decoy: a boarding-pass photo sent to Dad, NOT the leak
    ("254799887766@s.whatsapp.net", 1, "here's my boarding pass for Saturday", ts(2026, 10, 29, 0, 20), "IMG-20261029-boardingpass.jpg"),
    ("254799887766@s.whatsapp.net", 0, "safe travels son", ts(2026, 10, 29, 0, 25), None),
    # the actual handoff, 02:13 device time
    ("254733445566@s.whatsapp.net", 1, "falcon", ts(2026, 10, 29, 2, 12), None),
    ("254733445566@s.whatsapp.net", 1, None, ts(2026, 10, 29, 2, 13), "Falcon_enclosure_revC_CONFIDENTIAL.step"),
    ("254733445566@s.whatsapp.net", 0, "got it. this is the final revision?", ts(2026, 10, 29, 2, 20), None),
    ("254733445566@s.whatsapp.net", 1, "yes. delete our chat after", ts(2026, 10, 29, 2, 21), None),
    ("254733445566@s.whatsapp.net", 0, "always do", ts(2026, 10, 29, 2, 22), None),
    # morning-after noise
    ("120363041122334455@g.us", 0, "[Grace] morning all", ts(2026, 10, 29, 8, 1), None),
    ("254711223344@s.whatsapp.net", 0, "Don't forget the all-hands at 2pm.", ts(2026, 10, 29, 8, 30), None),
]


def build_msgstore() -> bytes:
    with tempfile.NamedTemporaryFile(suffix=".db") as f:
        con = sqlite3.connect(f.name)
        c = con.cursor()
        c.execute("CREATE TABLE jid (_id INTEGER PRIMARY KEY AUTOINCREMENT, raw_string TEXT, type INTEGER)")
        c.execute("""CREATE TABLE chat (_id INTEGER PRIMARY KEY AUTOINCREMENT, jid_row_id INTEGER,
                     subject TEXT, created_timestamp INTEGER)""")
        c.execute("""CREATE TABLE message (_id INTEGER PRIMARY KEY AUTOINCREMENT, chat_row_id INTEGER,
                     from_me INTEGER, key_id TEXT, timestamp INTEGER, text_data TEXT,
                     message_type INTEGER)""")
        c.execute("""CREATE TABLE message_media (message_row_id INTEGER, file_path TEXT,
                     file_size INTEGER, mime_type TEXT, media_name TEXT)""")
        jid_id, chat_id = {}, {}
        for jid, (name, _phone) in PEOPLE.items():
            if jid == ME:
                continue
            c.execute("INSERT INTO jid (raw_string, type) VALUES (?,?)",
                      (jid, 1 if jid.endswith("g.us") else 0))
            jid_id[jid] = c.lastrowid
            c.execute("INSERT INTO chat (jid_row_id, subject, created_timestamp) VALUES (?,?,?)",
                      (jid_id[jid], name if jid.endswith("g.us") else None, ts(2026, 10, 20, 8, 0)))
            chat_id[jid] = c.lastrowid
        for i, (jid, from_me, body, t, media) in enumerate(MESSAGES):
            mtype = 1 if media and media.lower().endswith((".jpg", ".png")) else (9 if media else 0)
            c.execute("""INSERT INTO message (chat_row_id, from_me, key_id, timestamp, text_data, message_type)
                         VALUES (?,?,?,?,?,?)""",
                      (chat_id[jid], from_me, f"{i:032X}", t, body, mtype))
            if media:
                size = 2_400_000 if mtype == 1 else 184_320
                mime = "image/jpeg" if mtype == 1 else "application/octet-stream"
                c.execute("""INSERT INTO message_media (message_row_id, file_path, file_size, mime_type, media_name)
                             VALUES (?,?,?,?,?)""",
                          (c.lastrowid, f"Media/Sent/{media}", size, mime, media))
        con.commit()
        con.close()
        return Path(f.name).read_bytes()


def build_wa_contacts() -> bytes:
    with tempfile.NamedTemporaryFile(suffix=".db") as f:
        con = sqlite3.connect(f.name)
        con.execute("""CREATE TABLE wa_contacts (_id INTEGER PRIMARY KEY AUTOINCREMENT, jid TEXT,
                       display_name TEXT, number TEXT, is_whatsapp_user TEXT)""")
        for jid, (name, phone) in PEOPLE.items():
            if phone:
                con.execute("INSERT INTO wa_contacts (jid, display_name, number, is_whatsapp_user) VALUES (?,?,?,?)",
                            (jid, name, phone, "1"))
        con.commit()
        con.close()
        return Path(f.name).read_bytes()


def build_calllog() -> bytes:
    with tempfile.NamedTemporaryFile(suffix=".db") as f:
        con = sqlite3.connect(f.name)
        con.execute("""CREATE TABLE call_log (_id INTEGER PRIMARY KEY AUTOINCREMENT, jid TEXT,
                       from_me INTEGER, call_timestamp INTEGER, duration INTEGER, video_call INTEGER)""")
        calls = [
            ("254799887766@s.whatsapp.net", 0, ts(2026, 10, 26, 19, 0), 240, 0),
            ("254733445566@s.whatsapp.net", 0, ts(2026, 10, 28, 22, 30), 95, 0),   # outside contact called first
            ("254711223344@s.whatsapp.net", 1, ts(2026, 10, 29, 8, 35), 60, 0),
        ]
        con.executemany("INSERT INTO call_log (jid, from_me, call_timestamp, duration, video_call) VALUES (?,?,?,?,?)", calls)
        con.commit()
        con.close()
        return Path(f.name).read_bytes()


FILES = {
    "apps/com.whatsapp/db/msgstore.db": build_msgstore,
    "apps/com.whatsapp/db/wa.db": build_wa_contacts,
    "apps/com.whatsapp/db/calllog.db": build_calllog,
    "apps/com.whatsapp/Media/Sent/Falcon_enclosure_revC_CONFIDENTIAL.step": lambda:
        b"ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('Falcon enclosure rev C'),'2;1');\n"
        b"/* CONFIDENTIAL - internal only - do not distribute */\nENDSEC;\n",
    "apps/com.whatsapp/Media/Sent/IMG-20261029-boardingpass.jpg": lambda:
        b"\xff\xd8\xff\xe0\x00\x10JFIF(placeholder boarding pass image)\xff\xd9",
    "apps/com.whatsapp/shared_prefs/com.whatsapp_preferences.xml": lambda: (
        "<?xml version='1.0' encoding='utf-8' standalone='yes' ?>\n<map>\n"
        "    <string name=\"my_current_status\">at work</string>\n"
        "    <long name=\"message_store_backup\" value=\"0\" />\n"
        "    <string name=\"registration_jid\">254700111222</string>\n"
        "    <string name=\"device_timezone\">Africa/Nairobi</string>\n</map>\n").encode(),
    "README_extraction.txt": lambda: (
        "Logical extraction - com.whatsapp\n"
        "Device timezone: Africa/Nairobi (UTC+3). Timestamps in msgstore.db are\n"
        "epoch MILLISECONDS. Case ref: INS-2026-1104.\n").encode(),
}


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(FILES):
            info = zipfile.ZipInfo("chatapp_extract/" + path, STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, FILES[path]())
    print(f"[+] wrote {OUT}  (flag {FLAG})")


if __name__ == "__main__":
    main()
