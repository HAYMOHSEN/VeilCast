"""Fictional desktop apps used by the end-to-end tests and the Store screenshots (Linux/X11).

Every name, number and address here is invented. Each window sets the X
property _VEILCAST_DEMO_EXE so VeilCast's development backend sees it as a
Windows program file (e.g. "teamchat.exe").

usage: python demo_desktop.py [en|ar] [scene]
scenes: all (default), chat, notes
"""
from __future__ import annotations

import sys

from PySide6.QtCore import QRect, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter
from PySide6.QtWidgets import QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

LANG = sys.argv[1] if len(sys.argv) > 1 else "en"
SCENE = sys.argv[2] if len(sys.argv) > 2 else "all"
AR = LANG == "ar"

T = {
    "chat_title": ("Team Chat — Design team", "Team Chat — فريق التصميم"),
    "mail_title": ("Inbox (12) — Mail", "Inbox (12) — البريد"),
    "slides_title": ("Q4 Roadmap — Slides", "خطة الربع الرابع — Slides"),
    "notes_title": ("Client handover notes — Notes", "ملاحظات تسليم العميل — Notes"),
    "bank_title": ("Cedar Bank — Online Banking", "بنك السنديان — Online Banking"),
}


def t(k):
    return T[k][1 if AR else 0]


def set_demo_exe(w: QWidget, exe: str) -> None:
    try:
        from Xlib import X, display

        d = display.Display()
        win = d.create_resource_object("window", int(w.winId()))
        atom = d.intern_atom("_VEILCAST_DEMO_EXE")
        win.change_property(atom, d.intern_atom("STRING"), 8, exe.encode())
        d.sync()  # make sure the request reached the server before closing
        d.close()
    except Exception as exc:  # pragma: no cover
        print("could not tag", exe, exc)


BASE = """
QWidget { background: #FFFFFF; color: #1E2330; font-size: 14px; }
QLabel#h { font-size: 18px; font-weight: 700; }
QLabel#muted { color: #6B7285; }
QFrame#side { background: #F2F4F8; }
QFrame#bubbleMe { background: #DCF2EA; border-radius: 12px; }
QFrame#bubble { background: #F1F2F6; border-radius: 12px; }
QFrame#row { border-bottom: 1px solid #ECEEF3; }
QFrame#rowSel { background: #EEF1FF; border-bottom: 1px solid #E3E7FF; }
"""


def avatar(text, color):
    lb = QLabel(text)
    lb.setFixedSize(36, 36)
    lb.setAlignment(Qt.AlignCenter)
    lb.setStyleSheet(f"background:{color}; color:white; border-radius:18px; font-weight:700;")
    return lb


def L(text, obj="", wrap=True):
    lb = QLabel(text)
    if obj:
        lb.setObjectName(obj)
    lb.setWordWrap(wrap)
    return lb


class ChatApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(t("chat_title"))
        self.setStyleSheet(BASE)
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(250)
        sv = QVBoxLayout(side)
        sv.setContentsMargins(14, 16, 14, 16)
        sv.addWidget(L("Team Chat", "h"))
        people = [("Lina Haddad", "LH", "#E4572E"), ("Omar Saleh", "OS", "#3F88C5"), ("Design team", "DT", "#7C6CFF"),
                  ("Sara Nasser", "SN", "#2BA84A"), ("Finance", "FI", "#F2A541")]
        if AR:
            people = [("لينا حداد", "ل", "#E4572E"), ("عمر صالح", "ع", "#3F88C5"), ("فريق التصميم", "ف", "#7C6CFF"),
                      ("سارة ناصر", "س", "#2BA84A"), ("المالية", "م", "#F2A541")]
        for i, (n, ini, c) in enumerate(people):
            r = QHBoxLayout()
            r.addWidget(avatar(ini, c))
            col = QVBoxLayout()
            col.setSpacing(0)
            col.addWidget(L(n, wrap=False))
            col.addWidget(L(("Typing…" if i == 0 else "Seen 2m ago") if not AR else ("يكتب…" if i == 0 else "شوهد قبل دقيقتين"), "muted", False))
            r.addLayout(col, 1)
            sv.addLayout(r)
            sv.addSpacing(6)
        sv.addStretch(1)
        h.addWidget(side)
        main = QVBoxLayout()
        main.setContentsMargins(20, 16, 20, 16)
        main.addWidget(L("Lina Haddad" if not AR else "لينا حداد", "h"))
        msgs = [
            (False, "Hi! Can you send the signed contract for the Horizon account before 5?"),
            (True, "Sure — I'll forward it now. Call me on +962 79 555 0142 if anything's missing."),
            (False, "Thanks. Also, the client asked us to keep the price confidential until Monday."),
            (True, "Understood. I'll share the deck in the meeting but not the pricing tab."),
        ]
        if AR:
            msgs = [
                (False, "مرحباً! هل يمكنك إرسال العقد الموقّع لحساب الأفق قبل الخامسة؟"),
                (True, "بالتأكيد — سأرسله الآن. اتصلي بي على ‎+962 79 555 0142 إذا نقص شيء."),
                (False, "شكراً. طلب العميل أيضاً إبقاء السعر سرياً حتى يوم الاثنين."),
                (True, "مفهوم. سأعرض الشرائح في الاجتماع دون صفحة الأسعار."),
            ]
        for me, m in msgs:
            fr = QFrame()
            fr.setObjectName("bubbleMe" if me else "bubble")
            fl = QVBoxLayout(fr)
            fl.setContentsMargins(12, 8, 12, 8)
            fl.addWidget(L(m))
            row = QHBoxLayout()
            if me:
                row.addStretch(1)
            row.addWidget(fr, 4)
            if not me:
                row.addStretch(1)
            main.addLayout(row)
        main.addStretch(1)
        h.addLayout(main, 1)


class MailApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(t("mail_title"))
        self.setStyleSheet(BASE)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        top = QFrame()
        top.setObjectName("side")
        tl = QHBoxLayout(top)
        tl.addWidget(L("Inbox" if not AR else "البريد الوارد", "h"))
        tl.addStretch(1)
        tl.addWidget(L("12 unread" if not AR else "12 غير مقروءة", "muted", False))
        v.addWidget(top)
        items = [("Payroll team", "November payslips are ready", "Your net salary and bank details are attached…"),
                 ("Dana Khoury", "Re: Falcon launch budget", "Here are the revised numbers we discussed…"),
                 ("Cedar Bank", "Your statement is available", "Statement for account ending 0302…"),
                 ("HR", "Performance review schedule", "Please confirm your slot for next week…"),
                 ("Omar Saleh", "Contract draft v3", "Legal flagged two clauses in section 4…")]
        if AR:
            items = [("فريق الرواتب", "قسائم رواتب نوفمبر جاهزة", "تجد صافي الراتب وبيانات الحساب مرفقة…"),
                     ("دانة خوري", "رد: ميزانية إطلاق فالكون", "إليك الأرقام المعدّلة التي ناقشناها…"),
                     ("بنك السنديان", "كشف حسابك متاح", "كشف الحساب المنتهي بـ 0302…"),
                     ("الموارد البشرية", "جدول تقييم الأداء", "يرجى تأكيد موعدك الأسبوع القادم…"),
                     ("عمر صالح", "مسودة العقد 3", "أشار القسم القانوني إلى بندين في الفقرة 4…")]
        for i, (a, s, p) in enumerate(items):
            fr = QFrame()
            fr.setObjectName("rowSel" if i == 0 else "row")
            fl = QVBoxLayout(fr)
            fl.setContentsMargins(16, 10, 16, 10)
            fl.setSpacing(2)
            r = QHBoxLayout()
            nm = L(a, wrap=False)
            f = nm.font()
            f.setBold(True)
            nm.setFont(f)
            r.addWidget(nm)
            r.addStretch(1)
            r.addWidget(L("09:4%d" % i, "muted", False))
            fl.addLayout(r)
            fl.addWidget(L(s, wrap=False))
            fl.addWidget(L(p, "muted", False))
            v.addWidget(fr)
        v.addStretch(1)


class SlidesApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(t("slides_title"))

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect()
        p.fillRect(r, QColor("#E9ECF2"))
        slide = QRect(40, 30, r.width() - 80, r.height() - 60)
        p.fillRect(slide, QColor("#FFFFFF"))
        p.fillRect(QRect(slide.left(), slide.top(), 12, slide.height()), QColor("#5B4BF0"))
        p.setPen(QColor("#151A2B"))
        f = QFont()
        f.setFamilies(["Inter", "Noto Sans Arabic UI"])
        f.setPixelSize(40)
        f.setBold(True)
        p.setFont(f)
        title = "Q4 Product Roadmap" if not AR else "خطة المنتج للربع الرابع"
        flags = Qt.AlignRight if AR else Qt.AlignLeft
        p.drawText(slide.adjusted(60, 50, -60, 0), flags | Qt.AlignTop, title)
        f.setPixelSize(22)
        f.setBold(False)
        p.setFont(f)
        p.setPen(QColor("#4A5168"))
        pts = ["Ship offline mode to all customers", "Cut onboarding time by 40%", "Launch in three new markets"]
        if AR:
            pts = ["إطلاق الوضع دون اتصال لكل العملاء", "تقليل وقت الإعداد بنسبة 40٪", "الإطلاق في ثلاثة أسواق جديدة"]
        for i, s in enumerate(pts):
            p.drawText(slide.adjusted(70, 140 + i * 48, -60, 0), flags | Qt.AlignTop, ("•  " if not AR else "") + s + ("  •" if AR else ""))
        # bar chart
        base_y = slide.bottom() - 60
        x0 = slide.left() + 80 if not AR else slide.left() + 80
        for i, hgt in enumerate((120, 170, 150, 230)):
            p.fillRect(QRect(x0 + i * 90, base_y - hgt, 56, hgt), QColor("#7C6CFF" if i == 3 else "#C9C3FF"))
        p.end()


class NotesApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(t("notes_title"))
        self.setStyleSheet(BASE + "QWidget { font-size: 17px; }")
        v = QVBoxLayout(self)
        v.setContentsMargins(36, 28, 36, 28)
        v.setSpacing(12)
        v.addWidget(L("Client handover notes" if not AR else "ملاحظات تسليم العميل", "h"))
        lines = [
            "Client: Horizon Trading — Project Falcon",
            "Wire to IBAN GB82 WEST 1234 5698 7654 32",
            "Billing contact: accounts@horizon-trading.example",
            "Mobile: +962 79 555 0142",
            "Corporate card: 4111 1111 1111 1111",
            "Portal password: Falcon-2026!",
            "Next review: 14 December, 10:00",
        ]
        if AR:
            lines = [
                "العميل: Horizon Trading — Project Falcon",
                "التحويل إلى IBAN GB82 WEST 1234 5698 7654 32",
                "جهة الفواتير: accounts@horizon-trading.example",
                "الجوال: +962 79 555 0142",
                "بطاقة الشركة: 4111 1111 1111 1111",
                "Portal password: Falcon-2026!",
                "المراجعة القادمة: 14 ديسمبر، 10:00",
            ]
        for s in lines:
            v.addWidget(L(s))
        v.addStretch(1)


class BankApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(t("bank_title"))
        self.setStyleSheet(BASE)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        bar = QFrame()
        bar.setStyleSheet("background:#0F5257; color:white;")
        bl = QHBoxLayout(bar)
        bl.addWidget(L("Cedar Bank" if not AR else "بنك السنديان", "h"))
        v.addWidget(bar)
        body = QVBoxLayout()
        body.setContentsMargins(28, 20, 28, 20)
        body.addWidget(L("Current account balance" if not AR else "رصيد الحساب الجاري", "muted"))
        bal = L("JOD 18,420.55")
        bal.setStyleSheet("font-size: 34px; font-weight: 800;")
        body.addWidget(bal)
        body.addStretch(1)
        v.addLayout(body, 1)


def main():
    app = QApplication(sys.argv[:1])
    for f in ("/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
              "/usr/share/fonts/truetype/noto/NotoSansArabicUI-Regular.ttf", "/usr/share/fonts/truetype/noto/NotoSansArabicUI-Bold.ttf"):
        QFontDatabase.addApplicationFont(f)
    f = QFont()
    f.setFamilies(["Inter", "Noto Sans Arabic UI"])
    f.setPixelSize(14)
    app.setFont(f)
    if AR:
        app.setLayoutDirection(Qt.RightToLeft)
    wins = []
    # (class, exe, x, y, w, h) in logical pixels for a 1920x1080 desktop
    layout = {
        "all": [(SlidesApp, "slides.exe", 40, 40, 1180, 720), (BankApp, "browser.exe", 1260, 60, 620, 360),
                (MailApp, "mailapp.exe", 980, 470, 900, 520), (ChatApp, "teamchat.exe", 120, 520, 900, 500)],
        "chat": [(SlidesApp, "slides.exe", 40, 40, 1180, 720), (ChatApp, "teamchat.exe", 700, 300, 900, 520)],
        "notes": [(SlidesApp, "slides.exe", 40, 40, 1100, 680), (NotesApp, "notes.exe", 760, 220, 820, 560)],
        "none": [],
    }[SCENE]
    for cls, exe, x, y, w, h in layout:
        win = cls()
        win.setGeometry(x, y, w, h)
        win.show()
        wins.append((win, exe))
    app.processEvents()

    def tag():
        for win, exe in wins:
            set_demo_exe(win, exe)
        print("tagged", flush=True)

    QTimer.singleShot(300, tag)
    QTimer.singleShot(int(sys.argv[3]) * 1000 if len(sys.argv) > 3 else 600_000, app.quit)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
