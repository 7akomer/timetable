#!/usr/bin/env python3
"""يبني ملف timetable.ics (اشتراك التقويم) من الجدول الأسبوعي + replacements.json.
يعمل تلقائياً عبر GitHub Actions عند كل تعديل على replacements.json."""
import json, datetime as dt, os

# ====== إعدادات يمكن تعديلها ======
UNTIL = "20270131"                      # آخر يوم تتكرر فيه الحصص الأسبوعية (YYYYMMDD)
ALARM = {"cr": 10, "td": 10, "tp": 15}  # التنبيه قبل الحصة بالدقائق (محاضرة / TD / TP)
# ==================================

T = [(480, 570), (580, 670), (680, 770), (790, 880), (890, 980), (990, 1080)]
LABEL = {"cr": "محاضرة", "td": "TD", "tp": "TP"}
LAB_PRE = "في المخبر نتاع كليتنا. وغير جيب طابليتك معاك"
# يوم JS: 0=الأحد ... 6=السبت | [slot, span, name, kind, room, prof]
D = {
 6: [[2,1,"Electronic Component Technology 2","cr","","Prf Moualdi"],[3,1,"Integrated Circuit Technology and Manufacturing","cr","","Prf Benathmane"],[4,1,"Wave Propagation and Antennas","cr","","Prf Aounallah"]],
 0: [[1,2,"Microprocessor Systems","tp","Laboratory 26","Prf Benathmane"],[3,1,"Pre-Project Work","tp",LAB_PRE,"Beddouda"]],
 1: [[2,1,"Microprocessor Systems","cr","Classroom 20","Prf Lati"],[3,1,"Local computer networks","td","Classroom 16","Prf Dhahraoui"],[4,1,"Electronic functions","td","Classroom 20","Prf Youcefa"]],
 2: [[1,1,"Electronic functions","cr","Classroom 20","Prf Youcefa"],[2,1,"Microprocessor Systems","cr","Classroom 20","Prf Lati"],[3,2,"Electronic functions","tp","Laboratory 21","Prf Othmani"]],
 3: [[1,1,"Pre-Project Work","cr","Classroom 19","Beddouda"],[2,1,"Local computer networks","cr","Classroom 20","Prf Dhahraoui"],[4,2,"Signal Processing / Local Networks","tp","Laboratory 26","Prf Dhahraoui"]],
 4: [[1,1,"Signal processing","cr","Classroom 19","Prf Mehaouchi"],[2,1,"Signal processing","td","Classroom 18","Prf Mehaouchi"],[3,1,"Microprocessor Systems","td","Classroom 17","Prf Bennacer"]],
}

def esc(t): return str(t).replace("\\","\\\\").replace(";","\\;").replace(",","\\,").replace("\n","\\n")

def fold(line):
    b = line.encode("utf-8"); out = []; limit = 75
    while len(b) > limit:
        cut = limit
        while (b[cut] & 0xC0) == 0x80: cut -= 1
        out.append(b[:cut].decode("utf-8")); b = b[cut:]; limit = 74
    out.append(b.decode("utf-8"))
    return "\r\n ".join(out)

def stamp(d, m): return d.strftime("%Y%m%d") + "T%02d%02d00" % (m // 60, m % 60)

def event(uid, d, a, b, summary, loc, desc, kind, rrule=None):
    L = ["BEGIN:VEVENT", "UID:" + uid, "DTSTAMP:" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
         "DTSTART;TZID=Africa/Algiers:" + stamp(d, a), "DTEND;TZID=Africa/Algiers:" + stamp(d, b)]
    if rrule: L.append(rrule)
    L += ["SUMMARY:" + esc(summary), "LOCATION:" + esc(loc), "DESCRIPTION:" + esc(desc),
          "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + esc("بعد %d دقيقة: %s" % (ALARM[kind], summary)),
          "TRIGGER:-PT%dM" % ALARM[kind], "END:VALARM", "END:VEVENT"]
    return L

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    today = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)).date()
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//L3 Electronics G1//AR", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
         "X-WR-CALNAME:جدول الفوج 1 - L3 إلكترونيك", "X-WR-TIMEZONE:Africa/Algiers",
         "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H",
         "BEGIN:VTIMEZONE", "TZID:Africa/Algiers", "BEGIN:STANDARD", "DTSTART:19700101T000000",
         "TZOFFSETFROM:+0100", "TZOFFSETTO:+0100", "TZNAME:CET", "END:STANDARD", "END:VTIMEZONE"]
    for jsday, sessions in D.items():
        pyday = (jsday - 1) % 7
        d = today + dt.timedelta(days=(pyday - today.weekday()) % 7)
        for s in sessions:
            a, b = T[s[0]-1][0], T[s[0]+s[1]-2][1]
            L += event("g1-%d-%d@timetable" % (jsday, s[0]), d, a, b, "[%s] %s" % (LABEL[s[3]], s[2]),
                       s[4], s[5], s[3], "RRULE:FREQ=WEEKLY;UNTIL=%sT225959Z" % UNTIL)
    try:
        R = json.load(open(os.path.join(here, "replacements.json"), encoding="utf-8"))
    except Exception:
        R = []
    for r in R if isinstance(R, list) else []:
        try:
            d = dt.date.fromisoformat(r["date"])
            h, m = map(int, r["start"].split(":")); a = h * 60 + m
            if r.get("end"): h, m = map(int, r["end"].split(":")); b = h * 60 + m
            else: b = a + 90
            kind = r.get("kind") if r.get("kind") in LABEL else "cr"
            if d < today or not r.get("name"): continue
            L += event("g1-rep-%s-%d@timetable" % (r["date"], a), d, a, b,
                       "[تعويض · %s] %s" % (LABEL[kind], r["name"]), r.get("place", ""),
                       " — ".join(x for x in (r.get("prof"), r.get("note")) if x), kind)
        except Exception:
            continue
    L.append("END:VCALENDAR")
    with open(os.path.join(here, "timetable.ics"), "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(fold(x) for x in L) + "\r\n")
    print("OK:", sum(1 for x in L if x == "BEGIN:VEVENT"), "events")

if __name__ == "__main__":
    main()
