# -*- coding: utf-8 -*-
"""
Smart Daily & Future Task Dashboard   (කාර්යාල දෛනික සහ අනාගත කාර්ය Dashboard)

* Python 3.8+ (Windows 7 / 8 / 10 / 11), tkinter + ttk + sqlite3 පමණයි (අමතර පැකේජ අවශ්‍ය නැත).
* දත්ත සුරැකෙන්නේ  %APPDATA%\\SmartTaskDashboard\\  තුළ (Program Files තුළ ලිවීමේ ගැටලුව නැත).
* ස්වයංක්‍රීය දෛනික backup (අවසන් 14), manual Backup / Restore.
* මතක් කිරීම්: නියමිත වේලාවට (හෝ මිනිත්තු N කට පෙර) එකම popup එකක්, sound සමඟ; Snooze; නැවත ආරම්භ කළත් නැවත නොඑයි.
"""
import os
import shutil
import socket
import sqlite3
import sys
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

try:
    import winsound  # Windows only
except ImportError:  # pragma: no cover
    winsound = None

APP_NAME = "Smart Task Dashboard"
APP_VERSION = "1.0.0"
APP_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "SmartTaskDashboard")
DB_PATH = os.path.join(APP_DIR, "office_smart_dashboard.db")
BACKUP_DIR = os.path.join(APP_DIR, "backups")
LEGACY_DB_NAME = "office_smart_dashboard.db"
FMT_DATE = "%Y-%m-%d"
FMT_DT = "%Y-%m-%d %H:%M"

# Support for PyInstaller frozen executable
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CATEGORIES = ["විශේෂ අවස්ථා", "විශේෂ ගමන්", "රාජකාරි", "පිරිස් / සැපයුම්", "රැස්වීම්", "හදිසි"]
AUTO_CAT = "ස්වයංක්‍රීය (Preset අනුව)"
DEFAULT_PRESETS = [
    ("හෙට විශේෂ අවස්ථාවක් ඇත", "විශේෂ අවස්ථා"),
    ("හෙට විශේෂ ගමනක් යාමට ඇත", "විශේෂ ගමන්"),
    ("කාර්යාලයේ විශේෂ රාජකාරියක් ඇත", "රාජකාරි"),
    ("අදාළ ස්ථානයට පිරිස් / ද්‍රව්‍ය යැවීමට ඇත", "පිරිස් / සැපයුම්"),
    ("වැදගත් රැස්වීමක් (Meeting) පැවැත්වීමට ඇත", "රැස්වීම්"),
    ("වාර්තා / ලේඛන භාරදීමට ඇත", "රාජකාරි"),
]
CAT_COLOR = {
    "හදිසි": "#c92a2a", "රාජකාරි": "#1d63b8", "රැස්වීම්": "#1d63b8",
    "විශේෂ ගමන්": "#198754", "විශේෂ අවස්ථා": "#d97706", "පිරිස් / සැපයුම්": "#0f766e",
}
WEEKDAYS = ["සඳුදා", "අඟහරුවාදා", "බදාදා", "බ්‍රහස්පතින්දා", "සිකුරාදා", "සෙනසුරාදා", "ඉරිදා"]
LEAD_CHOICES = ["0", "5", "10", "15", "30", "60"]


# =============================================================================
# Data layer (UI එකෙන් වෙන්ව; පරීක්ෂා කළ හැකිය)
# =============================================================================
class Store:
    def __init__(self, path=DB_PATH, legacy_dirs=None):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self._migrate_legacy(legacy_dirs or [])
        self._init()

    def _conn(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def _run(self, sql, args=(), fetch=None):
        conn = self._conn()
        try:
            cur = conn.execute(sql, args)
            if fetch == "all":
                res = cur.fetchall()
            elif fetch == "one":
                res = cur.fetchone()
            else:
                res = cur.lastrowid
            conn.commit()
            return res
        finally:
            conn.close()

    def _migrate_legacy(self, dirs):
        """පැරණි අනුවාදය (වත්මන් ෆෝල්ඩරයේ ඇති DB) ස්වයංක්‍රීයව ගෙන එයි."""
        if os.path.exists(self.path):
            return
        for d in dirs:
            cand = os.path.join(d, LEGACY_DB_NAME)
            if os.path.isfile(cand):
                try:
                    shutil.copy2(cand, self.path)
                    return
                except OSError:
                    pass

    def _columns(self, conn, table):
        return [r["name"] for r in conn.execute("PRAGMA table_info(%s)" % table).fetchall()]

    def _init(self):
        conn = self._conn()
        try:
            conn.execute("""CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, target_date TEXT NOT NULL,
                target_time TEXT NOT NULL, category TEXT NOT NULL, status TEXT DEFAULT 'Pending',
                created_at TEXT NOT NULL)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS presets (
                id INTEGER PRIMARY KEY AUTOINCREMENT, label TEXT UNIQUE NOT NULL)""")
            conn.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)")
            cols = self._columns(conn, "tasks")
            for name, ddl in (("notified", "INTEGER DEFAULT 0"), ("alert_at", "TEXT"), ("completed_at", "TEXT")):
                if name not in cols:
                    conn.execute("ALTER TABLE tasks ADD COLUMN %s %s" % (name, ddl))
            if "category" not in self._columns(conn, "presets"):
                conn.execute("ALTER TABLE presets ADD COLUMN category TEXT DEFAULT 'රාජකාරි'")
            for label, cat in DEFAULT_PRESETS:
                conn.execute("INSERT OR IGNORE INTO presets (label, category) VALUES (?, ?)", (label, cat))
            conn.commit()
        finally:
            conn.close()

    # ---- settings ----------------------------------------------------------
    def get_setting(self, key, default=None):
        row = self._run("SELECT value FROM settings WHERE key=?", (key,), "one")
        return row["value"] if row else default

    def set_setting(self, key, value):
        self._run("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, str(value)))

    def lead_minutes(self):
        try:
            return max(0, int(self.get_setting("lead_minutes", "0")))
        except ValueError:
            return 0

    # ---- presets -----------------------------------------------------------
    def presets(self):
        return [(r["label"], r["category"] or "රාජකාරි")
                for r in self._run("SELECT label, category FROM presets ORDER BY id ASC", fetch="all")]

    def add_preset(self, label, category):
        self._run("INSERT OR IGNORE INTO presets (label, category) VALUES (?, ?)", (label, category))

    def delete_presets(self, labels):
        conn = self._conn()
        try:
            conn.executemany("DELETE FROM presets WHERE label=?", [(x,) for x in labels])
            conn.commit()
        finally:
            conn.close()

    # ---- tasks -------------------------------------------------------------
    @staticmethod
    def _alert_at(date_s, time_s, lead):
        due = datetime.strptime("%s %s" % (date_s, time_s), FMT_DT)
        return (due - timedelta(minutes=lead)).strftime(FMT_DT)

    def add_tasks(self, items, date_s, time_s):
        """items: [(title, category), ...]  -> එක් කළ ගණන"""
        alert = self._alert_at(date_s, time_s, self.lead_minutes())
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rows = [(t, date_s, time_s, c, now, alert) for t, c in items]
        conn = self._conn()
        try:
            conn.executemany(
                "INSERT INTO tasks (title, target_date, target_time, category, status, created_at, alert_at, notified) "
                "VALUES (?, ?, ?, ?, 'Pending', ?, ?, 0)", rows)
            conn.commit()
        finally:
            conn.close()
        return len(rows)

    def update_task(self, tid, title, date_s, time_s, category):
        alert = self._alert_at(date_s, time_s, self.lead_minutes())
        self._run("UPDATE tasks SET title=?, target_date=?, target_time=?, category=?, alert_at=?, notified=0 WHERE id=?",
                  (title, date_s, time_s, category, alert, tid))

    def set_status(self, tid, status):
        if status == "Done":
            self._run("UPDATE tasks SET status='Done', completed_at=? WHERE id=?",
                      (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), tid))
        else:
            self._run("UPDATE tasks SET status='Pending', completed_at=NULL, notified=0 WHERE id=?", (tid,))

    def delete_task(self, tid):
        self._run("DELETE FROM tasks WHERE id=?", (tid,))

    def get_task(self, tid):
        return self._run("SELECT * FROM tasks WHERE id=?", (tid,), "one")

    def list_tasks(self, which="pending"):
        where = {"pending": "WHERE status='Pending'", "done": "WHERE status='Done'", "all": ""}[which]
        return self._run("SELECT * FROM tasks %s ORDER BY target_date ASC, target_time ASC, id ASC" % where, fetch="all")

    # ---- reminders ---------------------------------------------------------
    def due_alerts(self, now):
        now_s = now.strftime(FMT_DT)
        return self._run(
            "SELECT * FROM tasks WHERE status='Pending' AND notified=0 "
            "AND COALESCE(alert_at, target_date || ' ' || target_time) <= ? ORDER BY target_date, target_time, id",
            (now_s,), "all")

    def mark_notified(self, ids):
        conn = self._conn()
        try:
            conn.executemany("UPDATE tasks SET notified=1 WHERE id=?", [(i,) for i in ids])
            conn.commit()
        finally:
            conn.close()

    def snooze(self, ids, minutes, now=None):
        at = ((now or datetime.now()) + timedelta(minutes=minutes)).strftime(FMT_DT)
        conn = self._conn()
        try:
            conn.executemany("UPDATE tasks SET notified=0, alert_at=? WHERE id=?", [(at, i) for i in ids])
            conn.commit()
        finally:
            conn.close()

    # ---- backups -----------------------------------------------------------
    def backup_to(self, dest):
        src = sqlite3.connect(self.path)
        dst = sqlite3.connect(dest)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()

    def auto_backup(self, keep=14):
        os.makedirs(BACKUP_DIR, exist_ok=True)
        dest = os.path.join(BACKUP_DIR, "auto_%s.db" % datetime.now().strftime("%Y%m%d"))
        if not os.path.exists(dest):
            self.backup_to(dest)
        autos = sorted(f for f in os.listdir(BACKUP_DIR) if f.startswith("auto_") and f.endswith(".db"))
        for old in autos[:-keep]:
            try:
                os.remove(os.path.join(BACKUP_DIR, old))
            except OSError:
                pass
        return dest

    def restore_from(self, src_path):
        probe = sqlite3.connect(src_path)
        try:
            ok = probe.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='tasks'").fetchone()
        finally:
            probe.close()
        if not ok:
            raise ValueError("මෙය වලංගු Task Dashboard backup ෆයිල් එකක් නොවේ.")
        os.makedirs(BACKUP_DIR, exist_ok=True)
        self.backup_to(os.path.join(BACKUP_DIR, "before_restore_%s.db" % datetime.now().strftime("%Y%m%d_%H%M%S")))
        src = sqlite3.connect(src_path)
        dst = sqlite3.connect(self.path)
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
        self._init()


def acquire_single_instance(port=48731):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        s.bind(("127.0.0.1", port))
        s.listen(1)
        return s
    except OSError:
        s.close()
        return None


def pick_font(root):
    try:
        fams = set(tkfont.families(root))
    except Exception:  # noqa: BLE001
        fams = set()
    for f in ("Iskoola Pota", "Nirmala UI", "Segoe UI", "Arial"):
        if f in fams:
            return f
    return "TkDefaultFont"


def weekday_name(date_s):
    try:
        return WEEKDAYS[datetime.strptime(date_s, FMT_DATE).weekday()]
    except ValueError:
        return ""


# =============================================================================
# UI
# =============================================================================
class SmartTaskDashboard:
    def __init__(self, root, store):
        self.root = root
        self.store = store
        self.ff = pick_font(root)
        self.root.title("Smart Daily & Future Task Dashboard  v%s" % APP_VERSION)
        self.root.geometry("1160x740")
        self.root.minsize(980, 640)

        self.bg_main, self.bg_card, self.bg_header = "#eef2f7", "#ffffff", "#162438"
        self.accent_blue, self.accent_green = "#1d63b8", "#198754"
        self.accent_red, self.accent_amber = "#c92a2a", "#d97706"
        self.text_dark, self.text_muted = "#1e293b", "#64748b"
        self.root.configure(bg=self.bg_main)

        self.preset_vars = {}
        self.preset_cats = {}
        self.popup = None
        self.tick_count = 0

        self.setup_styles()
        self.build_ui()
        self.refresh_all()
        try:
            self.store.auto_backup()
        except Exception:  # noqa: BLE001
            pass
        self.root.after(1000, self.tick)

    # ---------------------------------------------------------------- helpers
    def F(self, size=10, bold=False):
        return (self.ff, size, "bold") if bold else (self.ff, size)

    def setup_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TCombobox", padding=4, font=self.F(10))
        style.configure("Treeview", rowheight=28, font=self.F(10), fieldbackground="#ffffff")
        style.configure("Treeview.Heading", font=self.F(10, True), background="#dbe4f0", foreground=self.text_dark)

    def btn(self, parent, text, bg, cmd, fg="#ffffff", **kw):
        return tk.Button(parent, text=text, bg=bg, fg=fg, relief=tk.FLAT, activebackground=bg,
                         font=kw.pop("font", self.F(9, True)), command=cmd, **kw)

    # ---------------------------------------------------------------- build
    def build_ui(self):
        header = tk.Frame(self.root, bg=self.bg_header, height=64)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        tk.Label(header, text="කාර්යාල දෛනික සහ අනාගත කාර්ය Dashboard", bg=self.bg_header, fg="#ffffff",
                 font=self.F(16, True)).pack(side=tk.LEFT, padx=20)
        self.clock_label = tk.Label(header, text="", bg=self.bg_header, fg="#cbd5e1", font=("Segoe UI", 10, "bold"))
        self.clock_label.pack(side=tk.RIGHT, padx=20)
        self.btn(header, "Restore", "#2b4c7e", self.restore_database, padx=10, pady=4).pack(side=tk.RIGHT, padx=3)
        self.btn(header, "Backup DB", "#2b4c7e", self.backup_database, padx=10, pady=4).pack(side=tk.RIGHT, padx=3)
        self.lead_var = tk.StringVar(value=str(self.store.lead_minutes()))
        lead_cb = ttk.Combobox(header, textvariable=self.lead_var, values=LEAD_CHOICES, width=4, state="readonly")
        lead_cb.pack(side=tk.RIGHT, padx=(0, 6))
        lead_cb.bind("<<ComboboxSelected>>", self.on_lead_changed)
        tk.Label(header, text="මතක් කිරීම (මිනි. කලින්):", bg=self.bg_header, fg="#cbd5e1",
                 font=self.F(9)).pack(side=tk.RIGHT)

        kpi_bar = tk.Frame(self.root, bg=self.bg_main)
        kpi_bar.pack(fill=tk.X, padx=16, pady=(12, 6))
        self.kpi_today = self.kpi_card(kpi_bar, "අද කාර්යයන්", self.accent_blue)
        self.kpi_tomorrow = self.kpi_card(kpi_bar, "හෙට කාර්යයන්", self.accent_amber)
        self.kpi_day_after = self.kpi_card(kpi_bar, "අනිද්දා කාර්යයන්", self.accent_green)
        self.kpi_overdue = self.kpi_card(kpi_bar, "කාලය ඉක්මවා ගිය / හදිසි", self.accent_red)

        pane = tk.PanedWindow(self.root, orient=tk.HORIZONTAL, bg=self.bg_main, sashwidth=6)
        pane.pack(fill=tk.BOTH, expand=True, padx=16, pady=(4, 14))
        left = tk.Frame(pane, bg=self.bg_card, bd=1, relief=tk.SOLID, width=420)
        right = tk.Frame(pane, bg=self.bg_main)
        pane.add(left, minsize=380)
        pane.add(right, minsize=540)
        self.build_left(left)
        self.build_right(right)

    def kpi_card(self, parent, title, color):
        card = tk.Frame(parent, bg=self.bg_card, bd=1, relief=tk.SOLID)
        card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        tk.Frame(card, bg=color, height=5).pack(fill=tk.X)
        tk.Label(card, text=title, bg=self.bg_card, fg=self.text_muted, font=self.F(10, True)).pack(anchor="w", padx=12, pady=(8, 0))
        lbl = tk.Label(card, text="0", bg=self.bg_card, fg=color, font=("Segoe UI", 20, "bold"))
        lbl.pack(anchor="w", padx=12, pady=(0, 8))
        return lbl

    def build_left(self, parent):
        tk.Label(parent, text="ඉක්මන් කරුණු තෝරා දිනය යොදන්න", bg=self.bg_card, fg=self.text_dark,
                 font=self.F(12, True)).pack(anchor="w", padx=14, pady=(12, 6))

        meta = tk.Frame(parent, bg=self.bg_card)
        meta.pack(fill=tk.X, padx=14, pady=4)
        tk.Label(meta, text="දිනය (YYYY-MM-DD):", bg=self.bg_card, fg=self.text_dark, font=self.F(10)).grid(row=0, column=0, sticky="w")
        self.date_var = tk.StringVar(value=(datetime.now() + timedelta(days=1)).strftime(FMT_DATE))
        dfr = tk.Frame(meta, bg=self.bg_card)
        dfr.grid(row=0, column=1, sticky="w", padx=4)
        self.btn(dfr, "◀", "#e2e8f0", lambda: self.nudge_date(-1), fg="#1e293b", padx=5).pack(side=tk.LEFT)
        tk.Entry(dfr, textvariable=self.date_var, width=12, font=("Segoe UI", 10), justify="center").pack(side=tk.LEFT, padx=2)
        self.btn(dfr, "▶", "#e2e8f0", lambda: self.nudge_date(1), fg="#1e293b", padx=5).pack(side=tk.LEFT)
        self.weekday_lbl = tk.Label(meta, text="", bg=self.bg_card, fg=self.text_muted, font=self.F(10))
        self.weekday_lbl.grid(row=0, column=2, sticky="w", padx=6)
        self.date_var.trace("w", lambda *_: self.weekday_lbl.config(text=weekday_name(self.date_var.get().strip())))
        self.weekday_lbl.config(text=weekday_name(self.date_var.get()))

        quick = tk.Frame(meta, bg=self.bg_card)
        quick.grid(row=1, column=0, columnspan=3, sticky="w", pady=(4, 6))
        for text, bg, off in (("අද", "#e2e8f0", 0), ("හෙට", "#fde68a", 1), ("අනිද්දා", "#bbf7d0", 2), ("+ සතියක්", "#dbeafe", 7)):
            self.btn(quick, text, bg, lambda o=off: self.set_day_offset(o), fg="#1e293b", padx=8).pack(side=tk.LEFT, padx=2)

        tk.Label(meta, text="වෙලාව:", bg=self.bg_card, fg=self.text_dark, font=self.F(10)).grid(row=2, column=0, sticky="w", pady=2)
        tfr = tk.Frame(meta, bg=self.bg_card)
        tfr.grid(row=2, column=1, sticky="w", padx=4)
        self.hour_var = tk.StringVar(value="09")
        self.min_var = tk.StringVar(value="00")
        tk.Spinbox(tfr, from_=0, to=23, width=3, format="%02.0f", textvariable=self.hour_var, wrap=True, justify="center").pack(side=tk.LEFT)
        tk.Label(tfr, text=":", bg=self.bg_card).pack(side=tk.LEFT)
        tk.Spinbox(tfr, from_=0, to=59, increment=5, width=3, format="%02.0f", textvariable=self.min_var, wrap=True, justify="center").pack(side=tk.LEFT)

        tk.Label(meta, text="වර්ගය:", bg=self.bg_card, fg=self.text_dark, font=self.F(10)).grid(row=3, column=0, sticky="w", pady=2)
        self.category_cb = ttk.Combobox(meta, values=[AUTO_CAT] + CATEGORIES, width=22, state="readonly")
        self.category_cb.set(AUTO_CAT)
        self.category_cb.grid(row=3, column=1, columnspan=2, sticky="w", padx=4)

        tk.Label(parent, text="සූදානම් කරුණු (Tick කරන්න):", bg=self.bg_card, fg=self.text_dark,
                 font=self.F(10, True)).pack(anchor="w", padx=14, pady=(8, 4))
        box = tk.Frame(parent, bg="#f8fafc", bd=1, relief=tk.GROOVE)
        box.pack(fill=tk.BOTH, expand=True, padx=14)
        cv = tk.Canvas(box, bg="#f8fafc", highlightthickness=0, height=150)
        sb = ttk.Scrollbar(box, orient="vertical", command=cv.yview)
        self.presets_container = tk.Frame(cv, bg="#f8fafc")
        self.presets_container.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.create_window((0, 0), window=self.presets_container, anchor="nw")
        cv.configure(yscrollcommand=sb.set)
        cv.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.load_preset_checkboxes()

        row = tk.Frame(parent, bg=self.bg_card)
        row.pack(fill=tk.X, padx=14, pady=(6, 2))
        self.new_preset_entry = tk.Entry(row, font=self.F(10))
        self.new_preset_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self.btn(row, "+ Preset", "#e2e8f0", self.save_new_preset, fg="#1e293b", padx=8).pack(side=tk.LEFT, padx=2)
        self.btn(row, "– තෝරාගත් Preset මකන්න", "#fecaca", self.delete_ticked_presets, fg="#7f1d1d", padx=6).pack(side=tk.LEFT)

        tk.Label(parent, text="අමතර කරුණක් ඇත්නම් මෙහි ලියන්න:", bg=self.bg_card, fg=self.text_dark,
                 font=self.F(10)).pack(anchor="w", padx=14, pady=(6, 2))
        self.custom_entry = tk.Entry(parent, font=self.F(10))
        self.custom_entry.pack(fill=tk.X, padx=14)
        self.btn(parent, "Dashboard එකට එකතු කරන්න", self.accent_blue, self.add_selected_tasks,
                 font=self.F(11, True), pady=8).pack(fill=tk.X, padx=14, pady=12)

    def build_right(self, parent):
        dash = tk.Frame(parent, bg=self.bg_card, bd=1, relief=tk.SOLID)
        dash.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        tk.Label(dash, text="දිනය අනුව වෙන් වූ කාර්ය Dashboard (හෙට / අනිද්දා / ඉදිරි දින)", bg=self.bg_card,
                 fg=self.text_dark, font=self.F(12, True)).pack(anchor="w", padx=12, pady=(10, 4))
        wrap = tk.Frame(dash, bg=self.bg_card)
        wrap.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.cards_canvas = tk.Canvas(wrap, bg="#f8fafc", highlightthickness=0)
        sc = ttk.Scrollbar(wrap, orient="vertical", command=self.cards_canvas.yview)
        self.cards_inner = tk.Frame(self.cards_canvas, bg="#f8fafc")
        self.cards_inner.bind("<Configure>", lambda e: self.cards_canvas.configure(scrollregion=self.cards_canvas.bbox("all")))
        self.cards_win = self.cards_canvas.create_window((0, 0), window=self.cards_inner, anchor="nw")
        self.cards_canvas.bind("<Configure>", lambda e: self.cards_canvas.itemconfigure(self.cards_win, width=e.width))
        self.cards_canvas.configure(yscrollcommand=sc.set)
        self.cards_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sc.pack(side=tk.RIGHT, fill=tk.Y)

        def wheel(event):
            self.cards_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        self.cards_canvas.bind("<Enter>", lambda e: self.cards_canvas.bind_all("<MouseWheel>", wheel))
        self.cards_canvas.bind("<Leave>", lambda e: self.cards_canvas.unbind_all("<MouseWheel>"))

        table = tk.Frame(parent, bg=self.bg_card, bd=1, relief=tk.SOLID)
        table.pack(fill=tk.BOTH, expand=True)
        bar = tk.Frame(table, bg=self.bg_card)
        bar.pack(fill=tk.X, padx=12, pady=8)
        tk.Label(bar, text="සියලු කාර්ය ලැයිස්තුව", bg=self.bg_card, fg=self.text_dark, font=self.F(11, True)).pack(side=tk.LEFT)
        self.filter_var = tk.StringVar(value="පොරොත්තු (Pending)")
        fcb = ttk.Combobox(bar, textvariable=self.filter_var, width=18, state="readonly",
                           values=["පොරොත්තු (Pending)", "සම්පූර්ණ (Done)", "සියල්ල"])
        fcb.pack(side=tk.LEFT, padx=10)
        fcb.bind("<<ComboboxSelected>>", lambda e: self.render_table())
        self.btn(bar, "මකන්න", "#e03131", self.delete_selected_task, padx=10, pady=3).pack(side=tk.RIGHT, padx=3)
        self.btn(bar, "සංස්කරණය", "#475569", self.edit_selected_task, padx=10, pady=3).pack(side=tk.RIGHT, padx=3)
        self.btn(bar, "නැවත Pending", "#d97706", self.mark_selected_pending, padx=10, pady=3).pack(side=tk.RIGHT, padx=3)
        self.btn(bar, "සම්පූර්ණයි (Done)", self.accent_green, self.mark_selected_done, padx=10, pady=3).pack(side=tk.RIGHT, padx=3)

        cols = ("ID", "Date", "Time", "Category", "Task", "Status")
        self.tree = ttk.Treeview(table, columns=cols, show="headings", height=7)
        for c, t, w, a in (("ID", "ID", 45, "center"), ("Date", "දිනය", 95, "center"), ("Time", "වෙලාව", 70, "center"),
                           ("Category", "වර්ගය", 120, "center"), ("Task", "කාර්යය", 300, "w"), ("Status", "තත්ත්වය", 90, "center")):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor=a)
        self.tree.tag_configure("overdue", background="#ffe3e3", foreground="#a61e4d")
        self.tree.tag_configure("done", background="#ebfbee", foreground="#2b8a3e")
        self.tree.tag_configure("pending", background="#ffffff", foreground=self.text_dark)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 10))
        self.tree.bind("<Double-1>", lambda e: self.edit_selected_task())

    # ---------------------------------------------------------------- presets
    def load_preset_checkboxes(self):
        for w in self.presets_container.winfo_children():
            w.destroy()
        self.preset_vars.clear()
        self.preset_cats.clear()
        for label, cat in self.store.presets():
            var = tk.BooleanVar(value=False)
            tk.Checkbutton(self.presets_container, text=label, variable=var, bg="#f8fafc", fg=self.text_dark,
                           activebackground="#f8fafc", font=self.F(10), anchor="w", justify=tk.LEFT,
                           wraplength=340).pack(fill=tk.X, padx=8, pady=2, anchor="w")
            self.preset_vars[label] = var
            self.preset_cats[label] = cat

    def save_new_preset(self):
        label = self.new_preset_entry.get().strip()
        if not label:
            return
        sel = self.category_cb.get()
        self.store.add_preset(label, "රාජකාරි" if sel == AUTO_CAT else sel)
        self.new_preset_entry.delete(0, tk.END)
        self.load_preset_checkboxes()

    def delete_ticked_presets(self):
        labels = [l for l, v in self.preset_vars.items() if v.get()]
        if not labels:
            messagebox.showinfo("Preset", "මකන්නට අවශ්‍ය Preset වලට Tick එකක් දමන්න.")
            return
        if messagebox.askyesno("Preset මකන්න", "තෝරාගත් Preset %d ක් ලැයිස්තුවෙන් මකන්නද? (දැනටමත් එක් කළ කාර්ය වලට බලපාන්නේ නැත)" % len(labels)):
            self.store.delete_presets(labels)
            self.load_preset_checkboxes()

    # ---------------------------------------------------------------- date/time inputs
    def set_day_offset(self, days):
        self.date_var.set((datetime.now() + timedelta(days=days)).strftime(FMT_DATE))

    def nudge_date(self, delta):
        try:
            d = datetime.strptime(self.date_var.get().strip(), FMT_DATE)
        except ValueError:
            d = datetime.now()
        self.date_var.set((d + timedelta(days=delta)).strftime(FMT_DATE))

    def read_time(self):
        return "%02d:%02d" % (int(self.hour_var.get()), int(self.min_var.get()))

    def on_lead_changed(self, _e=None):
        self.store.set_setting("lead_minutes", self.lead_var.get())

    # ---------------------------------------------------------------- add
    def add_selected_tasks(self):
        date_s = self.date_var.get().strip()
        try:
            time_s = self.read_time()
            due = datetime.strptime("%s %s" % (date_s, time_s), FMT_DT)
        except ValueError:
            messagebox.showwarning("දිනය / වෙලාව වැරදියි", "කරුණාකර දිනය YYYY-MM-DD ආකෘතියෙන් සහ වෙලාව නිවැරදිව ඇතුළත් කරන්න.")
            return
        sel_cat = self.category_cb.get()
        items = []
        for label, var in self.preset_vars.items():
            if var.get():
                items.append((label, self.preset_cats.get(label, "රාජකාරි") if sel_cat == AUTO_CAT else sel_cat))
        custom = self.custom_entry.get().strip()
        if custom:
            items.append((custom, "රාජකාරි" if sel_cat == AUTO_CAT else sel_cat))
        if not items:
            messagebox.showinfo("කරුණක් තෝරන්න", "කරුණාකර ලැයිස්තුවෙන් කරුණකට Tick එකක් දමන්න හෝ අලුත් කරුණක් ලියන්න.")
            return
        if due < datetime.now() and not messagebox.askyesno("අතීත වේලාවක්", "තෝරා ඇති වේලාව දැනටමත් ඉක්මවා ඇත. එසේ වුවත් එක් කරන්නද?"):
            return
        n = self.store.add_tasks(items, date_s, time_s)
        for v in self.preset_vars.values():
            v.set(False)
        self.custom_entry.delete(0, tk.END)
        self.refresh_all()
        messagebox.showinfo("සාර්ථකයි", "%s (%s) දිනය සඳහා කාර්ය %d ක් Dashboard එකට එකතු විය." % (date_s, weekday_name(date_s), n))

    # ---------------------------------------------------------------- render
    def refresh_all(self):
        self.update_kpis()
        self.render_date_cards()
        self.render_table()

    def update_kpis(self):
        now = datetime.now()
        today, tom, after = (now + timedelta(days=i) for i in (0, 1, 2))
        t_s, tm_s, a_s = today.strftime(FMT_DATE), tom.strftime(FMT_DATE), after.strftime(FMT_DATE)
        now_s = now.strftime(FMT_DT)
        rows = self.store.list_tasks("pending")
        self.kpi_today.config(text=str(sum(1 for r in rows if r["target_date"] == t_s)))
        self.kpi_tomorrow.config(text=str(sum(1 for r in rows if r["target_date"] == tm_s)))
        self.kpi_day_after.config(text=str(sum(1 for r in rows if r["target_date"] == a_s)))
        self.kpi_overdue.config(text=str(sum(1 for r in rows if ("%s %s" % (r["target_date"], r["target_time"])) < now_s
                                             or r["category"] == "හදිසි")))

    def render_date_cards(self):
        for w in self.cards_inner.winfo_children():
            w.destroy()
        now = datetime.now()
        now_s = now.strftime(FMT_DT)
        t_s = now.strftime(FMT_DATE)
        tm_s = (now + timedelta(days=1)).strftime(FMT_DATE)
        a_s = (now + timedelta(days=2)).strftime(FMT_DATE)
        rows = self.store.list_tasks("pending")
        if not rows:
            tk.Label(self.cards_inner, text="දැනට Pending කාර්යයන් නොමැත.", bg="#f8fafc", fg=self.text_muted,
                     font=self.F(11)).pack(pady=20)
            return
        grouped = {}
        for r in rows:
            grouped.setdefault(r["target_date"], []).append(r)
        for d_s in sorted(grouped):
            wd = weekday_name(d_s)
            if d_s < t_s:
                title, hdr = "කාලය ඉක්මවා ගිය කාර්ය (%s %s):" % (d_s, wd), "#fecaca"
            elif d_s == t_s:
                title, hdr = "අද (%s %s) - අද දිනට කරන්න තියෙන වැඩ:" % (d_s, wd), "#dbeafe"
            elif d_s == tm_s:
                title, hdr = "හෙට (%s %s) - හෙට දිනට සැලසුම් කළ වැඩ:" % (d_s, wd), "#fef3c7"
            elif d_s == a_s:
                title, hdr = "අනිද්දා (%s %s) - අනිද්දා දිනට වෙන් වූ වැඩ:" % (d_s, wd), "#dcfce7"
            else:
                title, hdr = "නියමිත දිනය (%s %s):" % (d_s, wd), "#e2e8f0"
            card = tk.Frame(self.cards_inner, bg="#ffffff", bd=1, relief=tk.SOLID)
            card.pack(fill=tk.X, padx=6, pady=5)
            top = tk.Frame(card, bg=hdr)
            top.pack(fill=tk.X)
            tk.Label(top, text=title, bg=hdr, fg=self.text_dark, font=self.F(10, True)).pack(side=tk.LEFT, padx=10, pady=4)
            for r in grouped[d_s]:
                is_past = ("%s %s" % (r["target_date"], r["target_time"])) < now_s
                row_bg = "#fff5f5" if is_past else "#ffffff"
                line = tk.Frame(card, bg=row_bg)
                line.pack(fill=tk.X, padx=8, pady=2)
                tk.Label(line, text=" %s " % r["category"], bg=CAT_COLOR.get(r["category"], "#475569"), fg="#ffffff",
                         font=self.F(8, True)).pack(side=tk.LEFT, padx=(0, 6))
                txt = "%s  %s%s" % (r["target_time"], "[කාලය ඉක්මවා ඇත!] " if is_past else "", r["title"])
                tk.Label(line, text=txt, bg=row_bg, fg=self.accent_red if is_past else self.text_dark,
                         font=self.F(10, is_past), anchor="w", justify=tk.LEFT, wraplength=470).pack(side=tk.LEFT, fill=tk.X, expand=True)
                self.btn(line, "✔", self.accent_green, lambda i=r["id"]: self.quick_done(i), padx=6).pack(side=tk.RIGHT)

    def render_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        which = {"පොරොත්තු (Pending)": "pending", "සම්පූර්ණ (Done)": "done", "සියල්ල": "all"}.get(self.filter_var.get(), "pending")
        now_s = datetime.now().strftime(FMT_DT)
        for r in self.store.list_tasks(which):
            if r["status"] == "Done":
                tag = "done"
            elif ("%s %s" % (r["target_date"], r["target_time"])) < now_s:
                tag = "overdue"
            else:
                tag = "pending"
            self.tree.insert("", tk.END, values=(r["id"], r["target_date"], r["target_time"], r["category"], r["title"], r["status"]), tags=(tag,))

    # ---------------------------------------------------------------- actions
    def get_selected_id(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("තෝරන්න", "කරුණාකර පහත වගුවෙන් කාර්යයක් තෝරන්න.")
            return None
        return int(self.tree.item(sel[0], "values")[0])

    def quick_done(self, tid):
        self.store.set_status(tid, "Done")
        self.refresh_all()

    def mark_selected_done(self):
        tid = self.get_selected_id()
        if tid is not None:
            self.store.set_status(tid, "Done")
            self.refresh_all()

    def mark_selected_pending(self):
        tid = self.get_selected_id()
        if tid is not None:
            self.store.set_status(tid, "Pending")
            self.refresh_all()

    def delete_selected_task(self):
        tid = self.get_selected_id()
        if tid is not None and messagebox.askyesno("මකන්න", "මෙම කාර්යය සදහටම මකන්නද?"):
            self.store.delete_task(tid)
            self.refresh_all()

    def edit_selected_task(self):
        tid = self.get_selected_id()
        if tid is None:
            return
        row = self.store.get_task(tid)
        win = tk.Toplevel(self.root)
        win.title("කාර්යය සංස්කරණය")
        win.configure(bg=self.bg_card)
        win.transient(self.root)
        win.grab_set()
        title_v, date_v = tk.StringVar(value=row["title"]), tk.StringVar(value=row["target_date"])
        h, m = row["target_time"].split(":")
        hv, mv = tk.StringVar(value=h), tk.StringVar(value=m)
        tk.Label(win, text="කාර්යය:", bg=self.bg_card, font=self.F(10)).grid(row=0, column=0, sticky="w", padx=10, pady=6)
        tk.Entry(win, textvariable=title_v, width=52, font=self.F(10)).grid(row=0, column=1, columnspan=3, padx=10)
        tk.Label(win, text="දිනය:", bg=self.bg_card, font=self.F(10)).grid(row=1, column=0, sticky="w", padx=10, pady=6)
        tk.Entry(win, textvariable=date_v, width=14, justify="center").grid(row=1, column=1, sticky="w", padx=10)
        tk.Label(win, text="වෙලාව:", bg=self.bg_card, font=self.F(10)).grid(row=1, column=2, sticky="e")
        tf = tk.Frame(win, bg=self.bg_card)
        tf.grid(row=1, column=3, sticky="w", padx=6)
        tk.Spinbox(tf, from_=0, to=23, width=3, format="%02.0f", textvariable=hv, wrap=True).pack(side=tk.LEFT)
        tk.Label(tf, text=":", bg=self.bg_card).pack(side=tk.LEFT)
        tk.Spinbox(tf, from_=0, to=59, increment=5, width=3, format="%02.0f", textvariable=mv, wrap=True).pack(side=tk.LEFT)
        tk.Label(win, text="වර්ගය:", bg=self.bg_card, font=self.F(10)).grid(row=2, column=0, sticky="w", padx=10, pady=6)
        cat_cb = ttk.Combobox(win, values=CATEGORIES, width=22, state="readonly")
        cat_cb.set(row["category"])
        cat_cb.grid(row=2, column=1, columnspan=2, sticky="w", padx=10)

        def save():
            try:
                t_s = "%02d:%02d" % (int(hv.get()), int(mv.get()))
                datetime.strptime("%s %s" % (date_v.get().strip(), t_s), FMT_DT)
            except ValueError:
                messagebox.showwarning("වැරදියි", "දිනය/වෙලාව නිවැරදි ආකෘතියෙන් ඇතුළත් කරන්න.", parent=win)
                return
            if not title_v.get().strip():
                return
            self.store.update_task(tid, title_v.get().strip(), date_v.get().strip(), t_s, cat_cb.get())
            win.destroy()
            self.refresh_all()
        self.btn(win, "සුරකින්න", self.accent_blue, save, padx=18, pady=5).grid(row=3, column=1, pady=12, sticky="w", padx=10)
        self.btn(win, "අවලංගු", "#64748b", win.destroy, padx=14, pady=5).grid(row=3, column=2, sticky="w")

    def backup_database(self):
        dest = filedialog.asksaveasfilename(defaultextension=".db", initialfile="backup_%s.db" % datetime.now().strftime("%Y%m%d_%H%M"),
                                            filetypes=[("SQLite DB", "*.db")])
        if dest:
            self.store.backup_to(dest)
            messagebox.showinfo("Backup සාර්ථකයි", "Database Backup එක සුරැකුණා.")

    def restore_database(self):
        src = filedialog.askopenfilename(title="Restore කළ යුතු backup (.db) තෝරන්න", filetypes=[("SQLite DB", "*.db")])
        if not src:
            return
        if not messagebox.askyesno("Restore", "වත්මන් දත්ත මෙම backup එකෙන් ප්‍රතිස්ථාපනය කරන්නද?\n(වත්මන් දත්තවල backup එකක් ස්වයංක්‍රීයව සුරකිනු ලැබේ)"):
            return
        try:
            self.store.restore_from(src)
        except Exception as ex:  # noqa: BLE001
            messagebox.showerror("Restore අසාර්ථකයි", str(ex))
            return
        self.load_preset_checkboxes()
        self.refresh_all()
        messagebox.showinfo("Restore", "දත්ත ප්‍රතිස්ථාපනය කළා.")

    # ---------------------------------------------------------------- reminders
    def tick(self):
        self.tick_count += 1
        self.clock_label.config(text=datetime.now().strftime("%Y-%m-%d  |  %H:%M:%S"))
        if self.tick_count % 20 == 0:
            self.check_reminders()
        if self.tick_count % 60 == 0:
            self.refresh_all()
        self.root.after(1000, self.tick)

    def play_sound(self):
        try:
            if winsound:
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                winsound.Beep(1000, 250)
                winsound.Beep(1300, 250)
            else:
                self.root.bell()
        except Exception:  # noqa: BLE001
            self.root.bell()

    def check_reminders(self):
        if self.popup is not None:
            return
        rows = self.store.due_alerts(datetime.now())
        if rows:
            self.show_reminder(rows)

    def show_reminder(self, rows):
        ids = [r["id"] for r in rows]
        self.store.mark_notified(ids)  # නැවත ආරම්භ කළත් එකම මතක් කිරීම නැවත නොඑයි
        self.play_sound()
        win = tk.Toplevel(self.root)
        self.popup = win
        win.title("කාර්ය මතක් කිරීම (Reminder)")
        win.configure(bg="#fff7ed")
        win.attributes("-topmost", True)
        win.geometry("640x380")
        tk.Label(win, text="ඔබට පහත කාර්යයන් සම්පූර්ණ කිරීමට ඇත!", bg="#fff7ed", fg=self.accent_red, font=self.F(13, True)).pack(pady=(12, 6))
        lb = tk.Listbox(win, selectmode=tk.EXTENDED, font=self.F(10), activestyle="none")
        lb.pack(fill=tk.BOTH, expand=True, padx=14)
        for r in rows:
            lb.insert(tk.END, "%s %s | %s | %s" % (r["target_date"], r["target_time"], r["category"], r["title"]))
            
        def chosen():
            sel = list(lb.curselection())
            return [ids[i] for i in sel] if sel else ids

        def close():
            self.popup = None
            win.destroy()
            self.refresh_all()

        def done():
            for i in chosen():
                self.store.set_status(i, "Done")
            close()

        def snooze():
            self.store.snooze(chosen(), 10)
            close()

        bar = tk.Frame(win, bg="#fff7ed")
        bar.pack(fill=tk.X, padx=14, pady=10)
        self.btn(bar, "සම්පූර්ණයි ලෙස සලකුණු කරන්න", self.accent_green, done, padx=10, pady=5).pack(side=tk.LEFT)
        self.btn(bar, "මිනිත්තු 10කින් නැවත මතක් කරන්න", self.accent_amber, snooze, padx=10, pady=5).pack(side=tk.LEFT, padx=8)
        self.btn(bar, "වසන්න", "#64748b", close, padx=14, pady=5).pack(side=tk.RIGHT)
        win.protocol("WM_DELETE_WINDOW", close)


def main():
    lock = acquire_single_instance()
    root = tk.Tk()
    if lock is None:
        root.withdraw()
        messagebox.showinfo(APP_NAME, "Smart Task Dashboard දැනටමත් ක්‍රියාත්මක වේ.")
        return 0
    legacy_dirs = [os.getcwd(), BASE_DIR, os.path.dirname(os.path.abspath(sys.argv[0]))]
    store = Store(legacy_dirs=legacy_dirs)
    SmartTaskDashboard(root, store)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
