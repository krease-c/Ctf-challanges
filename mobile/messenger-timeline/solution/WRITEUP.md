# Messenger Timeline: Writeup (Mobile Forensics, Medium)

**Flag:** `flag{bluefin_0213_falcon}`
**Skills:** Android chat-app artifacts, SQLite queries across tables, timestamp conversion, timeline reconstruction

The flag is built from three answers that live in three different places:

| Part | Answer | Where it comes from |
|---|---|---|
| handle | `bluefin` | `wa.db`, the saved name for the recipient's number |
| HHMM | `0213` | `msgstore.db`, the timestamp of the sent document |
| codeword | `falcon` | `msgstore.db`, the message just before the file |

## Solution path

1. **Unpack.** `chatapp_extract.zip` contains a WhatsApp-style extraction: `msgstore.db` (messages), `wa.db` (contacts), `calllog.db`, sent media and `shared_prefs`. `README_extraction.txt` notes the device timezone is **Africa/Nairobi (UTC+3)** and that timestamps are **epoch milliseconds**.
2. **Find the leaked file.** In `msgstore.db`, documents are `message_type = 9` (photos are type 1). Joining `message` -> `chat` -> `jid` -> `message_media` and filtering `from_me = 1 AND message_type = 9` returns one document: `Falcon_enclosure_revC_CONFIDENTIAL.step`, sent to `254733445566@s.whatsapp.net`.
   - A decoy image (`IMG-...boardingpass.jpg`) was sent to "Dad" around the same night. It's a photo (type 1), not the design file.
3. **Convert the timestamp.** The send time is `1,761,… ms`. Divided by 1000 and read in UTC+3, it is `2026-10-29 02:13`, so `HHMM = 0213`. Reading it in UTC (the common mistake) gives `2313` the previous day, which is wrong.
4. **Resolve the handle.** The recipient's number isn't saved under a real name. `wa.db` shows `display_name = bluefin` for that jid. That's the handle.
5. **Recover the code word.** Earlier in the same thread (28 Oct), the two agree to tag a genuine file with a word. The message immediately before the document, from the suspect, is `falcon`. (The project is also called Falcon, which is why they picked it, and the group chat warns not to share Falcon outside the team.)
6. **Assemble:** `flag{bluefin_0213_falcon}`.

Reference solver: `python3 solve.py ../dist/chatapp_extract.zip`
