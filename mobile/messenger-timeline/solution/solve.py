#!/usr/bin/env python3
"""Reference solver for Messenger Timeline. Usage: python3 solve.py ../dist/chatapp_extract.zip"""
import sqlite3
import sys
import tempfile
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

TZ = timezone(timedelta(hours=3))   # from shared_prefs / README: Africa/Nairobi
z = zipfile.ZipFile(sys.argv[1])
tmp = Path(tempfile.mkdtemp())


def db(name):
    p = tmp / Path(name).name
    p.write_bytes(z.read("chatapp_extract/" + name))
    return sqlite3.connect(p)


# 1. find the sent file (message_type 9 = document) and who received it
m = db("apps/com.whatsapp/db/msgstore.db")
row = m.execute("""
    SELECT j.raw_string, msg.timestamp, md.media_name
    FROM message msg
    JOIN chat c   ON c._id = msg.chat_row_id
    JOIN jid  j   ON j._id = c.jid_row_id
    JOIN message_media md ON md.message_row_id = msg._id
    WHERE msg.from_me = 1 AND msg.message_type = 9
    ORDER BY msg.timestamp
""").fetchone()
jid, t_ms, fname = row
when = datetime.fromtimestamp(t_ms / 1000, TZ)
print(f"[*] leaked file : {fname}")
print(f"[*] sent to jid : {jid}")
print(f"[*] sent at     : {when:%Y-%m-%d %H:%M} device time  -> HHMM {when:%H%M}")

# 2. resolve the jid to the saved handle via the contacts db
w = db("apps/com.whatsapp/db/wa.db")
handle = w.execute("SELECT display_name FROM wa_contacts WHERE jid = ?", (jid,)).fetchone()[0]
print(f"[*] saved as    : {handle}")

# 3. the code word: the message that immediately precedes the file in that thread
code = m.execute("""
    SELECT msg.text_data FROM message msg
    JOIN chat c ON c._id = msg.chat_row_id
    JOIN jid j  ON j._id = c.jid_row_id
    WHERE j.raw_string = ? AND msg.from_me = 1 AND msg.text_data IS NOT NULL AND msg.timestamp < ?
    ORDER BY msg.timestamp DESC LIMIT 1
""", (jid, t_ms)).fetchone()[0]
print(f"[*] code word   : {code}")

print(f"\nflag{{{handle}_{when:%H%M}_{code}}}")
