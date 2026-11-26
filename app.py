import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
from decimal import Decimal, InvalidOperation
import csv
import hashlib
import os
import subprocess
import pymysql
from pymysql import MySQLError

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "kos_manager"
}

BG = "#eef3f9"
NAVY = "#14213d"
BLUE = "#2563eb"
WHITE = "#ffffff"
TEXT = "#172033"
MUTED = "#64748b"


class KosApp:
    def __init__(self, root):
        self.root = root
        self.root.title("KosManager | Pengelolaan Kos dan Kontrakan")
        self.root.geometry("1280x760")
        self.root.minsize(1020, 680)
        self.root.configure(bg=BG)
        self.conn = None
        self.current_user = None
        try:
            self.connect_db()
            self.setup_admin_tables()
        except MySQLError as e:
            messagebox.showerror(
                "Koneksi Database Gagal",
                "MySQL belum bisa dihubungkan. Pastikan MySQL XAMPP aktif, "
                "database kos_manager tersedia, dan pengaturan DB_CONFIG benar.\n\n"
                f"Detail: {e}"
            )
            self.root.destroy()
            return
        if not self.show_login():
            self.root.destroy()
            return
        self.setup_style()
        self.build_layout()
        self.refresh_all()

    def connect_db(self):
        self.conn = pymysql.connect(
            **DB_CONFIG,
            connect_timeout=5,
            autocommit=False
        )

    def setup_admin_tables(self):
        self.run_query("""CREATE TABLE IF NOT EXISTS pengguna (
            id_pengguna INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) NOT NULL UNIQUE,
            password_hash VARCHAR(64) NOT NULL,
            nama_lengkap VARCHAR(100) NOT NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'admin'
        ) ENGINE=InnoDB""", commit=True)
        self.run_query("""CREATE TABLE IF NOT EXISTS riwayat (
            id_riwayat INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) NOT NULL,
            aksi VARCHAR(100) NOT NULL,
            detail TEXT,
            waktu TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB""", commit=True)
        password_hash = hashlib.sha256("wildan19".encode("utf-8")).hexdigest()
        self.run_query("""INSERT INTO pengguna(username,password_hash,nama_lengkap,role)
                          VALUES(%s,%s,%s,%s)
                          ON DUPLICATE KEY UPDATE
                          password_hash=VALUES(password_hash),
                          nama_lengkap=VALUES(nama_lengkap),
                          role=VALUES(role)""",
                       ("wildan", password_hash, "Wildan", "admin"), True)
        self.run_query("DELETE FROM pengguna WHERE username=%s", ("admin",), True)

    def show_login(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Login KosManager")
        dialog.geometry("390x330")
        dialog.resizable(False, False)
        dialog.configure(bg=WHITE)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)

        tk.Label(dialog, text="KOSMANAGER", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", 20, "bold")).pack(pady=(28, 3))
        tk.Label(dialog, text="Masuk untuk mengelola aplikasi",
                 bg=WHITE, fg=MUTED, font=("Segoe UI", 10)).pack(pady=(0, 18))
        tk.Label(dialog, text="Username", bg=WHITE, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=45)
        username = ttk.Entry(dialog)
        username.pack(fill="x", padx=45, pady=(4, 10), ipady=5)
        tk.Label(dialog, text="Password", bg=WHITE, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=45)
        password = ttk.Entry(dialog, show="*")
        password.pack(fill="x", padx=45, pady=(4, 18), ipady=5)
        username.focus_set()
        success = {"value": False}

        def authenticate(_=None):
            user = username.get().strip()
            password_hash = hashlib.sha256(password.get().encode("utf-8")).hexdigest()
            row = self.run_query("""SELECT username,nama_lengkap,role
                                    FROM pengguna
                                    WHERE username=%s AND password_hash=%s""",
                                 (user, password_hash))
            if not row:
                messagebox.showerror("Login Gagal", "Username atau password salah.", parent=dialog)
                password.delete(0, tk.END)
                password.focus_set()
                return
            self.current_user = {"username": row[0][0], "nama": row[0][1], "role": row[0][2]}
            self.record_history("Login", "Pengguna berhasil masuk")
            success["value"] = True
            dialog.destroy()

        ttk.Button(dialog, text="Masuk", command=authenticate).pack(fill="x", padx=45, ipady=4)
        tk.Label(dialog, text="Default: wildan / wildan19",
                 bg=WHITE, fg=MUTED, font=("Segoe UI", 8)).pack(pady=(12, 0))
        password.bind("<Return>", authenticate)
        username.bind("<Return>", lambda _: password.focus_set())
        dialog.bind("<Escape>", lambda _: dialog.destroy())
        self.root.wait_window(dialog)
        return success["value"]

    def cursor(self):
        if not self.conn or not self.conn.open:
            self.conn = pymysql.connect(
                **DB_CONFIG, connect_timeout=5, autocommit=False
            )
        return self.conn.cursor()

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=WHITE, foreground=TEXT,
                        rowheight=34, fieldbackground=WHITE, font=("Segoe UI", 10),
                        borderwidth=0)
        style.configure("Treeview.Heading", background="#e2e8f0",
                        foreground=NAVY, font=("Segoe UI", 10, "bold"),
                        padding=(8, 8), relief="flat")
        style.map("Treeview", background=[("selected", "#bfdbfe")],
                  foreground=[("selected", NAVY)])
        style.map("Treeview.Heading",
                  background=[("active", "#dbeafe")])
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(18, 10),
                        font=("Segoe UI", 10, "bold"))
        style.map("TNotebook.Tab",
                  background=[("selected", WHITE), ("!selected", "#dbe5f0")],
                  foreground=[("selected", BLUE), ("!selected", MUTED)])
        style.configure("TEntry", padding=(8, 7),
                        fieldbackground=WHITE,
                        foreground=TEXT)
        style.configure("Vertical.TScrollbar", arrowsize=12)
        style.configure("Horizontal.TScrollbar", arrowsize=12)

    def build_layout(self):
        header = tk.Frame(self.root, bg=NAVY, height=76)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="KOSMANAGER", bg=NAVY, fg="white",
                 font=("Segoe UI", 19, "bold")).pack(side="left", padx=25)
        tk.Label(header, text="Sistem Pengelolaan Kos dan Kontrakan",
                 bg=NAVY, fg="#cbd5e1", font=("Segoe UI", 10)).pack(side="left", padx=8)
        if self.current_user:
            account = tk.Label(header, text=f"{self.current_user['nama']}  •  Logout",
                               bg=NAVY, fg="#ffffff", font=("Segoe UI", 9, "bold"),
                               cursor="hand2")
            account.pack(side="right", padx=25)
            account.bind("<Button-1>", lambda _: self.logout())

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=18, pady=18)

        self.dashboard_tab = tk.Frame(self.tabs, bg=BG)
        self.kamar_tab = tk.Frame(self.tabs, bg=BG)
        self.penghuni_tab = tk.Frame(self.tabs, bg=BG)
        self.tagihan_tab = tk.Frame(self.tabs, bg=BG)
        self.bayar_tab = tk.Frame(self.tabs, bg=BG)
        self.laporan_tab = tk.Frame(self.tabs, bg=BG)
        self.audit_tab = tk.Frame(self.tabs, bg=BG)

        for frame, title in [
            (self.dashboard_tab, "Dashboard"), (self.kamar_tab, "Data Kamar"),
            (self.penghuni_tab, "Data Penghuni"), (self.tagihan_tab, "Tagihan"),
            (self.bayar_tab, "Pembayaran"), (self.laporan_tab, "Laporan"),
            (self.audit_tab, "Riwayat & Backup")
        ]:
            self.tabs.add(frame, text=title)

        self.build_dashboard()
        self.build_kamar()
        self.build_penghuni()
        self.build_tagihan()
        self.build_pembayaran()
        self.build_laporan()
        self.build_audit()

        footer = tk.Frame(self.root, bg="#dde6f2", height=28)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        tk.Label(footer, text="KosManager • Sistem Pengelolaan Kos",
                 bg="#dde6f2", fg=MUTED, font=("Segoe UI", 8)).pack(side="left", padx=18)

    def page_title(self, parent, title, subtitle):
        tk.Label(parent, text=title, bg=BG, fg=NAVY,
                 font=("Segoe UI", 20, "bold")).pack(anchor="w", padx=2, pady=(2, 2))
        tk.Label(parent, text=subtitle, bg=BG, fg=MUTED,
                 font=("Segoe UI", 10)).pack(anchor="w", padx=2, pady=(0, 12))

    def card(self, parent, title):
        box = tk.Frame(parent, bg=WHITE, highlightbackground="#dbe4f0",
                       highlightthickness=1)
        tk.Label(box, text=title, bg=WHITE, fg=MUTED,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=16, pady=(13, 3))
        value = tk.Label(box, text="0", bg=WHITE, fg=NAVY,
                         font=("Segoe UI", 23, "bold"))
        value.pack(anchor="w", padx=16, pady=(0, 13))
        return box, value

    def build_dashboard(self):
        p = self.dashboard_tab
        self.page_title(p, "Dashboard", "Ringkasan kondisi kos saat ini")
        cards = tk.Frame(p, bg=BG)
        cards.pack(fill="x", pady=8)
        self.stat_labels = {}
        for key, title in [("kamar", "Total Kamar"), ("terisi", "Kamar Terisi"),
                           ("penghuni", "Total Penghuni"), ("tunggakan", "Tagihan Belum Lunas"),
                           ("pendapatan", "Pendapatan Bulan Ini")]:
            box, val = self.card(cards, title)
            box.pack(side="left", fill="both", expand=True, padx=6)
            self.stat_labels[key] = val
        info = tk.Frame(p, bg=WHITE, highlightbackground="#dbe4f0", highlightthickness=1)
        info.pack(fill="both", expand=True, pady=12)
        info.grid_columnconfigure(0, weight=1)
        info.grid_columnconfigure(1, weight=1)
        info.grid_rowconfigure(0, weight=1)

        left = tk.Frame(info, bg=WHITE)
        left.grid(row=0, column=0, sticky="nsew", padx=(12, 6), pady=12)
        tk.Label(left, text="Pendapatan 6 Bulan Terakhir", bg=WHITE, fg=NAVY,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=8, pady=(4, 2))
        self.income_canvas = tk.Canvas(left, bg=WHITE, highlightthickness=0, height=210)
        self.income_canvas.pack(fill="both", expand=True, padx=8, pady=8)

        right = tk.Frame(info, bg="#fff7ed", highlightbackground="#fed7aa",
                         highlightthickness=1)
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 12), pady=12)
        tk.Label(right, text="Pengingat Tunggakan", bg="#fff7ed", fg="#9a3412",
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=14, pady=(12, 4))
        self.reminder_label = tk.Label(right, text="Memuat data...",
                                       bg="#fff7ed", fg=TEXT,
                                       justify="left", wraplength=420,
                                       font=("Segoe UI", 10))
        self.reminder_label.pack(anchor="nw", fill="both", expand=True,
                                 padx=14, pady=(4, 12))

    def make_form(self, parent, fields):
        form = tk.Frame(parent, bg=WHITE, padx=14, pady=12,
                        highlightbackground="#dbe4f0",
                        highlightthickness=1)
        form.pack(fill="x", pady=(0, 10))
        entries = {}
        for i, (key, label) in enumerate(fields):
            r, c = divmod(i, 3)
            cell = tk.Frame(form, bg=WHITE)
            cell.grid(row=r, column=c, sticky="ew", padx=7, pady=5)
            tk.Label(cell, text=label, bg=WHITE, fg=TEXT,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w")
            ent = ttk.Entry(cell)
            ent.pack(fill="x", pady=(3, 0))
            entries[key] = ent
            form.grid_columnconfigure(c, weight=1)
        return entries

    def add_buttons(self, parent, buttons):
        bar = tk.Frame(parent, bg=BG)
        bar.pack(fill="x", pady=(0, 8))
        for item in buttons:
            label, command = item[:2]
            color = item[2] if len(item) > 2 else BLUE
            tk.Button(bar, text=label, command=command, bg=color, fg="white",
                      activebackground="#b91c1c" if color == "#dc2626" else "#1d4ed8",
                      activeforeground="white",
                      relief="flat", padx=16, pady=9, borderwidth=0,
                      font=("Segoe UI", 9, "bold"), cursor="hand2").pack(side="left", padx=(0, 7))
        return bar

    def make_search(self, parent, placeholder, command, status=False):
        bar = tk.Frame(parent, bg=WHITE, padx=12, pady=9,
                       highlightbackground="#dbe4f0",
                       highlightthickness=1)
        bar.pack(fill="x", pady=(0, 8))
        tk.Label(bar, text="Cari", bg=WHITE, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        entry = ttk.Entry(bar, width=30)
        entry.insert(0, placeholder)
        entry.pack(side="left", padx=(8, 6))

        def entry_changed(_=None):
            text = entry.get().strip()
            if text == placeholder:
                text = ""
            status_value = status_var.get() if status else None
            command(text, status_value)

        entry.bind("<KeyRelease>", entry_changed)

        def clear_search():
            entry.delete(0, tk.END)
            entry_changed()

        tk.Button(bar, text="Bersihkan", command=clear_search,
                  bg="#e2e8f0", fg=TEXT, relief="flat",
                  padx=12, pady=6).pack(side="left")

        status_var = None
        if status:
            tk.Label(bar, text="Status", bg=WHITE, fg=TEXT,
                     font=("Segoe UI", 9, "bold")).pack(side="left", padx=(14, 6))
            status_var = tk.StringVar(value="Semua")
            combo = ttk.Combobox(bar, textvariable=status_var,
                                 values=("Semua", "Lunas", "Belum Lunas"),
                                 state="readonly", width=14)
            combo.pack(side="left")
            combo.bind("<<ComboboxSelected>>", entry_changed)

        return entry

    def make_tree(self, parent, columns, headings, widths=None, anchors=None):
        wrap = tk.Frame(parent, bg=WHITE, highlightbackground="#dbe4f0",
                        highlightthickness=1)
        wrap.pack(fill="both", expand=True)
        tree = ttk.Treeview(wrap, columns=columns, show="headings",
                            height=12)
        widths = widths or [130] * len(columns)
        anchors = anchors or ["w"] * len(columns)
        for col, heading in zip(columns, headings):
            tree.heading(col, text=heading)
            index = columns.index(col)
            tree.column(col, width=widths[index], minwidth=widths[index],
                        anchor=anchors[index], stretch=True)
        tree.tag_configure("odd", background="#f8fafc")
        tree.tag_configure("even", background=WHITE)
        sy = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        sx = ttk.Scrollbar(wrap, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        wrap.grid_rowconfigure(0, weight=1)
        wrap.grid_columnconfigure(0, weight=1)
        return tree

    def build_kamar(self):
        p = self.kamar_tab
        self.page_title(p, "Data Kamar", "Kelola kamar dan harga sewa")
        self.kamar_entries = self.make_form(p, [
            ("nomor", "Nomor kamar"), ("tipe", "Tipe kamar"),
            ("harga", "Harga sewa per bulan")
        ])
        self.add_buttons(p, [("Tambah Kamar", self.add_kamar),
                             ("Ubah Kamar Terpilih", self.update_kamar),
                             ("Hapus Kamar Terpilih", self.delete_kamar, "#dc2626"),
                             ("Bersihkan Form", lambda: self.clear(self.kamar_entries))])
        self.kamar_search = self.make_search(p, "Nomor, tipe, atau status...", self.search_kamar)
        self.kamar_tree = self.make_tree(p,
            ("id", "nomor", "tipe", "harga", "status"),
            ("ID", "Nomor Kamar", "Tipe", "Harga/Bulan", "Status"),
            widths=(55, 130, 160, 160, 110),
            anchors=("center", "center", "w", "e", "center"))
        self.kamar_tree.bind("<<TreeviewSelect>>", self.select_kamar)

    def build_penghuni(self):
        p = self.penghuni_tab
        self.page_title(p, "Data Penghuni", "Kelola penghuni kos")
        self.penghuni_entries = self.make_form(p, [
            ("nama", "Nama penghuni"), ("hp", "Nomor HP"),
            ("alamat", "Alamat"), ("kamar", "ID kamar"),
            ("tanggal", "Tanggal masuk (YYYY-MM-DD)")
        ])
        self.add_buttons(p, [("Tambah Penghuni", self.add_penghuni),
                             ("Ubah Penghuni Terpilih", self.update_penghuni),
                             ("Hapus Penghuni Terpilih", self.delete_penghuni, "#dc2626"),
                             ("Bersihkan Form", lambda: self.clear(self.penghuni_entries))])
        self.penghuni_search = self.make_search(p, "Nama, alamat, atau kamar...", self.search_penghuni)
        self.penghuni_tree = self.make_tree(p,
            ("id", "nama", "hp", "alamat", "kamar", "tanggal"),
            ("ID", "Nama", "No. HP", "Alamat", "ID Kamar", "Tanggal Masuk"),
            widths=(55, 180, 130, 240, 100, 145),
            anchors=("center", "w", "w", "w", "center", "center"))
        self.penghuni_tree.bind("<<TreeviewSelect>>", self.select_penghuni)

    def build_tagihan(self):
        p = self.tagihan_tab
        self.page_title(p, "Tagihan Bulanan", "Buat tagihan untuk seluruh penghuni yang aktif")
        bar = tk.Frame(p, bg=WHITE, padx=14, pady=12,
                       highlightbackground="#dbe4f0",
                       highlightthickness=1)
        bar.pack(fill="x", pady=(0, 10))
        tk.Label(bar, text="Bulan (YYYY-MM)", bg=WHITE, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        self.bulan_entry = ttk.Entry(bar, width=15)
        self.bulan_entry.insert(0, date.today().strftime("%Y-%m"))
        self.bulan_entry.pack(side="left", padx=10)
        tk.Button(bar, text="Buat Tagihan Bulan Ini", command=self.generate_tagihan,
                  bg=BLUE, fg="white", relief="flat", padx=12, pady=7).pack(side="left")
        tk.Label(bar, text="Filter bulan", bg=WHITE, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=(14, 6))
        self.tagihan_month = ttk.Entry(bar, width=12)
        self.tagihan_month.pack(side="left")
        tk.Button(bar, text="Terapkan", command=self.filter_tagihan_bulan,
                  bg="#e2e8f0", fg=TEXT, relief="flat", padx=10, pady=6).pack(side="left", padx=6)
        self.tagihan_search = self.make_search(p, "Nama atau bulan...", self.search_tagihan, status=True)
        self.tagihan_tree = self.make_tree(p,
            ("id", "nama", "bulan", "jumlah", "status", "tanggal"),
            ("ID Tagihan", "Penghuni", "Bulan", "Jumlah", "Status", "Dibuat"),
            widths=(90, 210, 100, 150, 130, 130),
            anchors=("center", "w", "center", "e", "center", "center"))

    def build_pembayaran(self):
        p = self.bayar_tab
        self.page_title(p, "Pembayaran", "Catat pembayaran berdasarkan ID tagihan")
        self.bayar_entries = self.make_form(p, [
            ("tagihan", "ID tagihan"), ("tanggal", "Tanggal bayar (YYYY-MM-DD)"),
            ("jumlah", "Jumlah dibayar"), ("metode", "Metode (Tunai/Transfer)"),
            ("ket", "Keterangan")
        ])
        self.bayar_entries["tanggal"].insert(0, date.today().isoformat())
        self.bayar_entries["metode"].insert(0, "Tunai")
        self.add_buttons(p, [("Simpan Pembayaran", self.add_pembayaran),
                             ("Bersihkan Form", lambda: self.clear(self.bayar_entries)),
                             ("Cetak Kwitansi", self.export_receipt)])
        self.pembayaran_search = self.make_search(p, "Nama, metode, atau ID tagihan...", self.search_pembayaran)
        self.bayar_tree = self.make_tree(p,
            ("id", "tagihan", "nama", "tanggal", "jumlah", "metode", "ket"),
            ("ID Bayar", "ID Tagihan", "Penghuni", "Tanggal", "Jumlah", "Metode", "Keterangan"),
            widths=(85, 100, 180, 115, 130, 110, 220),
            anchors=("center", "center", "w", "center", "e", "center", "w"))

    def build_laporan(self):
        p = self.laporan_tab
        self.page_title(p, "Laporan Tunggakan", "Daftar tagihan yang belum lunas")
        month_bar = tk.Frame(p, bg=WHITE, padx=14, pady=10,
                             highlightbackground="#dbe4f0", highlightthickness=1)
        month_bar.pack(fill="x", pady=(0, 8))
        tk.Label(month_bar, text="Bulan", bg=WHITE, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        self.laporan_month = ttk.Entry(month_bar, width=12)
        self.laporan_month.insert(0, "")
        self.laporan_month.pack(side="left", padx=(8, 8))
        tk.Button(month_bar, text="Filter Bulan", command=self.filter_laporan_bulan,
                  bg=BLUE, fg="white", relief="flat", padx=12, pady=6).pack(side="left")
        tk.Button(month_bar, text="Tampilkan Semua", command=self.load_laporan,
                  bg="#e2e8f0", fg=TEXT, relief="flat", padx=12, pady=6).pack(side="left", padx=(6, 0))
        self.add_buttons(p, [
            ("Muat Ulang Laporan", self.load_laporan),
            ("Export Laporan CSV", self.export_laporan_csv),
            ("Cetak/PDF", self.export_laporan_html)
        ])
        self.laporan_search = self.make_search(p, "Nama, kamar, atau bulan...", self.search_laporan)
        self.laporan_tree = self.make_tree(p,
            ("id", "nama", "kamar", "bulan", "jumlah", "terbayar", "sisa"),
            ("ID Tagihan", "Penghuni", "Kamar", "Bulan", "Tagihan", "Terbayar", "Sisa Tunggakan"),
            widths=(95, 210, 100, 100, 150, 150, 170),
            anchors=("center", "w", "center", "center", "e", "e", "e"))

    def build_audit(self):
        p = self.audit_tab
        self.page_title(p, "Riwayat & Backup", "Audit aktivitas, backup, dan restore database")
        self.add_buttons(p, [
            ("Muat Ulang Riwayat", self.load_history),
            ("Backup Database", self.backup_database),
            ("Restore Database", self.restore_database),
            ("Kelola Akun", self.manage_accounts)
        ])
        self.history_tree = self.make_tree(p,
            ("id", "username", "aksi", "detail", "waktu"),
            ("ID", "Pengguna", "Aksi", "Detail", "Waktu"),
            widths=(55, 120, 180, 420, 180),
            anchors=("center", "w", "w", "w", "center"))

    def clear(self, entries):
        for entry in entries.values():
            entry.delete(0, tk.END)

    def values(self, entries):
        return {k: v.get().strip() for k, v in entries.items()}

    def parse_amount(self, value):
        text = value.strip().replace("Rp", "").replace(" ", "")
        if "," in text and "." in text:
            text = text.replace(".", "").replace(",", ".")
        elif "," in text:
            text = text.replace(".", "").replace(",", "")
        else:
            text = text.replace(".", "")
        try:
            amount = Decimal(text)
        except InvalidOperation:
            raise ValueError("Jumlah harus berupa angka.")
        if not amount.is_finite():
            raise ValueError("Jumlah harus berupa angka.")
        return amount

    def validate_date(self, value, label):
        try:
            date.fromisoformat(value)
        except (TypeError, ValueError):
            raise ValueError(f"{label} harus menggunakan format YYYY-MM-DD.")

    def validate_phone(self, value):
        if value and (not value.isdigit() or len(value) < 8 or len(value) > 20):
            raise ValueError("Nomor HP harus 8-20 digit angka.")

    def record_history(self, action, detail):
        username = self.current_user["username"] if self.current_user else "system"
        self.run_query("""INSERT INTO riwayat(username,aksi,detail)
                          VALUES(%s,%s,%s)""",
                       (username, action, str(detail)), True)

    def selected_id(self, tree):
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Pilih Data", "Pilih salah satu baris pada tabel terlebih dahulu.")
            return None
        return tree.item(selected[0])["values"][0]

    def run_query(self, sql, params=(), commit=False):
        cur = self.cursor()
        cur.execute(sql, params)
        result = cur.fetchall() if cur.description else None
        if commit:
            self.conn.commit()
        cur.close()
        return result

    def add_kamar(self):
        d = self.values(self.kamar_entries)
        try:
            if not d["nomor"] or not d["tipe"] or not d["harga"]:
                raise ValueError("Semua data kamar wajib diisi.")
            if self.run_query("SELECT id_kamar FROM kamar WHERE nomor_kamar=%s", (d["nomor"],)):
                raise ValueError("Nomor kamar sudah digunakan.")
            harga = self.parse_amount(d["harga"])
            if harga <= 0: raise ValueError("Harga harus lebih dari 0.")
            self.run_query("INSERT INTO kamar(nomor_kamar,tipe_kamar,harga_sewa) VALUES(%s,%s,%s)",
                           (d["nomor"], d["tipe"], harga), True)
            self.record_history("Tambah Kamar", f"Nomor {d['nomor']}, harga {self.format_rupiah(harga)}")
            self.clear(self.kamar_entries); self.refresh_all()
            messagebox.showinfo("Berhasil", "Data kamar berhasil ditambahkan.")
        except Exception as e: messagebox.showerror("Gagal", str(e))

    def select_kamar(self, _):
        sel = self.kamar_tree.selection()
        if sel:
            vals = self.kamar_tree.item(sel[0])["values"]
            for key, val in zip(("nomor","tipe","harga"), vals[1:4]):
                self.kamar_entries[key].delete(0, tk.END); self.kamar_entries[key].insert(0, val)

    def update_kamar(self):
        ident = self.selected_id(self.kamar_tree)
        if ident is None: return
        d = self.values(self.kamar_entries)
        try:
            if not d["nomor"] or not d["tipe"] or not d["harga"]:
                raise ValueError("Semua data kamar wajib diisi.")
            duplicate = self.run_query(
                "SELECT id_kamar FROM kamar WHERE nomor_kamar=%s AND id_kamar<>%s",
                (d["nomor"], ident))
            if duplicate:
                raise ValueError("Nomor kamar sudah digunakan.")
            harga = self.parse_amount(d["harga"])
            if harga <= 0:
                raise ValueError("Harga harus lebih dari 0.")
            self.run_query("UPDATE kamar SET nomor_kamar=%s,tipe_kamar=%s,harga_sewa=%s WHERE id_kamar=%s",
                           (d["nomor"], d["tipe"], harga, ident), True)
            self.record_history("Ubah Kamar", f"ID {ident}, nomor {d['nomor']}")
            self.refresh_all(); messagebox.showinfo("Berhasil", "Data kamar diperbarui.")
        except Exception as e: messagebox.showerror("Gagal", str(e))

    def delete_kamar(self):
        ident = self.selected_id(self.kamar_tree)
        if ident is None: return
        if not messagebox.askyesno("Konfirmasi", "Hapus kamar yang dipilih?"): return
        try:
            self.run_query("DELETE FROM kamar WHERE id_kamar=%s", (ident,), True)
            self.record_history("Hapus Kamar", f"ID {ident}")
            self.refresh_all()
        except Exception as e: messagebox.showerror("Gagal", "Kamar tidak dapat dihapus jika masih digunakan penghuni.")

    def add_penghuni(self):
        d = self.values(self.penghuni_entries)
        try:
            if not all(d[k] for k in ("nama","kamar","tanggal")):
                raise ValueError("Nama, ID kamar, dan tanggal masuk wajib diisi.")
            self.validate_date(d["tanggal"], "Tanggal masuk")
            self.validate_phone(d["hp"])
            kamar = int(d["kamar"])
            status = self.run_query("SELECT status FROM kamar WHERE id_kamar=%s", (kamar,))
            if not status: raise ValueError("ID kamar tidak ditemukan.")
            if status[0][0] != "Kosong": raise ValueError("Kamar sudah terisi.")
            self.run_query("""INSERT INTO penghuni(nama,no_hp,alamat,id_kamar,tanggal_masuk)
                              VALUES(%s,%s,%s,%s,%s)""",
                           (d["nama"],d["hp"],d["alamat"],kamar,d["tanggal"]), True)
            self.run_query("UPDATE kamar SET status='Terisi' WHERE id_kamar=%s",(kamar,),True)
            self.record_history("Tambah Penghuni", f"{d['nama']} - kamar {kamar}")
            self.clear(self.penghuni_entries); self.refresh_all()
            messagebox.showinfo("Berhasil", "Penghuni berhasil ditambahkan.")
        except Exception as e: messagebox.showerror("Gagal", str(e))

    def select_penghuni(self, _):
        sel = self.penghuni_tree.selection()
        if sel:
            vals = self.penghuni_tree.item(sel[0])["values"]
            for key, val in zip(("nama","hp","alamat","kamar","tanggal"), vals[1:]):
                self.penghuni_entries[key].delete(0, tk.END)
                self.penghuni_entries[key].insert(0, val)

    def update_penghuni(self):
        ident = self.selected_id(self.penghuni_tree)
        if ident is None: return
        d = self.values(self.penghuni_entries)
        try:
            if not all(d[k] for k in ("nama","kamar","tanggal")):
                raise ValueError("Nama, ID kamar, dan tanggal masuk wajib diisi.")
            self.validate_date(d["tanggal"], "Tanggal masuk")
            self.validate_phone(d["hp"])
            old = self.run_query("SELECT id_kamar FROM penghuni WHERE id_penghuni=%s",(ident,))[0][0]
            new = int(d["kamar"])
            if new != old:
                st = self.run_query("SELECT status FROM kamar WHERE id_kamar=%s",(new,))
                if not st or st[0][0] != "Kosong": raise ValueError("Kamar baru tidak tersedia.")
            self.run_query("""UPDATE penghuni SET nama=%s,no_hp=%s,alamat=%s,id_kamar=%s,
                              tanggal_masuk=%s WHERE id_penghuni=%s""",
                           (d["nama"],d["hp"],d["alamat"],new,d["tanggal"],ident), True)
            if new != old:
                self.run_query("UPDATE kamar SET status='Kosong' WHERE id_kamar=%s",(old,),True)
                self.run_query("UPDATE kamar SET status='Terisi' WHERE id_kamar=%s",(new,),True)
            self.record_history("Ubah Penghuni", f"ID {ident}, nama {d['nama']}")
            self.refresh_all(); messagebox.showinfo("Berhasil", "Data penghuni diperbarui.")
        except Exception as e: messagebox.showerror("Gagal", str(e))

    def delete_penghuni(self):
        ident = self.selected_id(self.penghuni_tree)
        if ident is None: return
        if not messagebox.askyesno("Konfirmasi", "Hapus penghuni beserta tagihan dan riwayat pembayarannya?"): return
        try:
            kamar = self.run_query("SELECT id_kamar FROM penghuni WHERE id_penghuni=%s",(ident,))[0][0]
            tagihan = self.run_query("SELECT id_tagihan FROM tagihan WHERE id_penghuni=%s",(ident,))
            for (tid,) in tagihan:
                self.run_query("DELETE FROM pembayaran WHERE id_tagihan=%s",(tid,),True)
            self.run_query("DELETE FROM tagihan WHERE id_penghuni=%s",(ident,),True)
            self.run_query("DELETE FROM penghuni WHERE id_penghuni=%s",(ident,),True)
            self.run_query("UPDATE kamar SET status='Kosong' WHERE id_kamar=%s",(kamar,),True)
            self.record_history("Hapus Penghuni", f"ID {ident}")
            self.refresh_all()
        except Exception as e: messagebox.showerror("Gagal", str(e))

    def generate_tagihan(self):
        bulan = self.bulan_entry.get().strip()
        try:
            try:
                date.fromisoformat(bulan + "-01")
            except ValueError:
                raise ValueError("Format bulan harus YYYY-MM, contoh 2026-11.")
            penghuni = self.run_query("""SELECT p.id_penghuni,k.harga_sewa FROM penghuni p
                                         JOIN kamar k ON p.id_kamar=k.id_kamar""")
            dibuat = 0
            for pid, harga in penghuni:
                cur = self.cursor()
                cur.execute("""INSERT IGNORE INTO tagihan(id_penghuni,bulan,jumlah,tanggal_buat)
                               VALUES(%s,%s,%s,%s)""", (pid,bulan,harga,date.today()))
                dibuat += cur.rowcount
                self.conn.commit(); cur.close()
            self.record_history("Buat Tagihan", f"Bulan {bulan}, {dibuat} tagihan baru")
            self.refresh_all()
            messagebox.showinfo("Selesai", f"{dibuat} tagihan baru berhasil dibuat. Tagihan yang sudah ada tidak digandakan.")
        except Exception as e: messagebox.showerror("Gagal", str(e))

    def add_pembayaran(self):
        d = self.values(self.bayar_entries)
        try:
            if not d["tagihan"] or not d["tanggal"] or not d["jumlah"]:
                raise ValueError("ID tagihan, tanggal, dan jumlah wajib diisi.")
            self.validate_date(d["tanggal"], "Tanggal bayar")
            tid, jumlah = int(d["tagihan"]), self.parse_amount(d["jumlah"])
            if jumlah <= 0: raise ValueError("Jumlah pembayaran harus lebih dari 0.")
            tag = self.run_query("SELECT jumlah FROM tagihan WHERE id_tagihan=%s",(tid,))
            if not tag: raise ValueError("ID tagihan tidak ditemukan.")
            sudah_bayar = self.run_query(
                "SELECT COALESCE(SUM(jumlah_bayar),0) FROM pembayaran WHERE id_tagihan=%s", (tid,)
            )[0][0]
            sisa = Decimal(str(tag[0][0])) - Decimal(str(sudah_bayar))
            if sisa <= 0:
                raise ValueError("Tagihan ini sudah lunas.")
            if jumlah > sisa:
                raise ValueError(f"Pembayaran melebihi sisa tagihan. Sisa yang harus dibayar: {sisa:,.0f}")
            self.run_query("""INSERT INTO pembayaran(id_tagihan,tanggal_bayar,jumlah_bayar,metode,keterangan)
                              VALUES(%s,%s,%s,%s,%s)""",
                           (tid,d["tanggal"],jumlah,d["metode"] or "Tunai",d["ket"]),True)
            total = self.run_query("SELECT COALESCE(SUM(jumlah_bayar),0) FROM pembayaran WHERE id_tagihan=%s",(tid,))[0][0]
            status = "Lunas" if Decimal(str(total)) >= Decimal(str(tag[0][0])) else "Belum Lunas"
            self.run_query("UPDATE tagihan SET status=%s WHERE id_tagihan=%s",(status,tid),True)
            self.record_history("Catat Pembayaran",
                                f"Tagihan {tid}, {self.format_rupiah(jumlah)}, status {status}")
            self.clear(self.bayar_entries)
            self.bayar_entries["tanggal"].insert(0,date.today().isoformat())
            self.bayar_entries["metode"].insert(0,"Tunai")
            self.refresh_all()
            messagebox.showinfo("Berhasil", f"Pembayaran dicatat. Status tagihan: {status}.")
        except Exception as e: messagebox.showerror("Gagal", str(e))

    def export_receipt(self):
        selected = self.bayar_tree.selection()
        if not selected:
            messagebox.showwarning("Pilih Pembayaran",
                                   "Pilih satu pembayaran pada tabel terlebih dahulu.")
            return
        payment_id, tagihan_id, nama, tanggal, jumlah, metode, keterangan = \
            self.bayar_tree.item(selected[0])["values"]
        path = filedialog.asksaveasfilename(
            defaultextension=".html",
            filetypes=[("Kwitansi Cetak/PDF", "*.html")],
            initialfile=f"kwitansi-{payment_id}.html")
        if not path:
            return
        safe_keterangan = str(keterangan or "-").replace("<", "&lt;").replace(">", "&gt;")
        html = f"""<!doctype html><html><head><meta charset="utf-8">
        <title>Kwitansi {payment_id}</title><style>
        body{{font-family:Segoe UI,Arial;max-width:720px;margin:40px auto;color:#172033}}
        .receipt{{border:2px solid #14213d;padding:32px}}
        h1{{color:#14213d;margin-bottom:4px}}.muted{{color:#64748b}}
        table{{width:100%;margin-top:24px;border-collapse:collapse}}
        td{{padding:10px 4px;border-bottom:1px solid #dbe4f0}}
        td:first-child{{width:180px;font-weight:bold}}
        .amount{{font-size:26px;font-weight:bold;color:#2563eb;text-align:right}}
        @media print{{button{{display:none}}}}</style></head><body>
        <div class="receipt"><h1>KWITANSI PEMBAYARAN</h1>
        <div class="muted">KosManager • No. {payment_id}</div>
        <table>
        <tr><td>Nama Penghuni</td><td>{nama}</td></tr>
        <tr><td>ID Tagihan</td><td>{tagihan_id}</td></tr>
        <tr><td>Tanggal Bayar</td><td>{tanggal}</td></tr>
        <tr><td>Metode</td><td>{metode}</td></tr>
        <tr><td>Keterangan</td><td>{safe_keterangan}</td></tr>
        <tr><td>Jumlah Dibayar</td><td class="amount">{jumlah}</td></tr>
        </table><p style="margin-top:28px">Dicatat oleh: {self.current_user['nama']}</p>
        </div><button onclick="window.print()">Cetak / Simpan sebagai PDF</button>
        </body></html>"""
        with open(path, "w", encoding="utf-8") as file:
            file.write(html)
        self.record_history("Cetak Kwitansi", f"Pembayaran {payment_id}")
        messagebox.showinfo("Berhasil",
                            "Kwitansi siap dicetak atau disimpan sebagai PDF.")

    def load_tree(self, tree, rows):
        for item in tree.get_children(): tree.delete(item)
        for index, row in enumerate(rows):
            base_tag = "even" if index % 2 == 0 else "odd"
            status_tag = ""
            for value in row:
                if str(value) == "Lunas":
                    status_tag = "lunas"
                    break
                if str(value) == "Belum Lunas":
                    status_tag = "belum_lunas"
                    break
            tree.tag_configure("lunas", foreground="#15803d")
            tree.tag_configure("belum_lunas", foreground="#dc2626")
            tags = (base_tag, status_tag) if status_tag else (base_tag,)
            tree.insert("", "end", values=row, tags=tags)

    def format_rupiah(self, value):
        if value is None:
            return "Rp0"
        try:
            amount = Decimal(str(value))
            return f"Rp{amount:,.0f}".replace(",", ".")
        except Exception:
            return f"Rp{value}"

    def search_kamar(self, text="", _status=None):
        self.kamar_filter = text
        pattern = f"%{text}%"
        rows = self.run_query("""SELECT id_kamar,nomor_kamar,tipe_kamar,harga_sewa,status
                                 FROM kamar
                                 WHERE CAST(id_kamar AS CHAR) LIKE %s
                                    OR nomor_kamar LIKE %s OR tipe_kamar LIKE %s
                                    OR status LIKE %s
                                 ORDER BY nomor_kamar""",
                              (pattern, pattern, pattern, pattern))
        formatted = [tuple(list(row[:3]) + [self.format_rupiah(row[3]), row[4]]) for row in rows]
        self.load_tree(self.kamar_tree, formatted)

    def load_kamar(self):
        rows = self.run_query("SELECT id_kamar,nomor_kamar,tipe_kamar,harga_sewa,status FROM kamar ORDER BY nomor_kamar")
        formatted = [tuple(list(row[:3]) + [self.format_rupiah(row[3]), row[4]]) for row in rows]
        self.load_tree(self.kamar_tree, formatted)

    def search_penghuni(self, text="", _status=None):
        self.penghuni_filter = text
        pattern = f"%{text}%"
        rows = self.run_query("""SELECT id_penghuni,nama,no_hp,alamat,id_kamar,tanggal_masuk
                                 FROM penghuni
                                 WHERE CAST(id_penghuni AS CHAR) LIKE %s OR nama LIKE %s
                                    OR no_hp LIKE %s OR alamat LIKE %s
                                    OR CAST(id_kamar AS CHAR) LIKE %s
                                    OR CAST(tanggal_masuk AS CHAR) LIKE %s
                                 ORDER BY nama""",
                              (pattern, pattern, pattern, pattern, pattern, pattern))
        self.load_tree(self.penghuni_tree, rows)

    def load_penghuni(self):
        rows = self.run_query("SELECT id_penghuni,nama,no_hp,alamat,id_kamar,tanggal_masuk FROM penghuni ORDER BY nama")
        self.load_tree(self.penghuni_tree, rows)

    def search_tagihan(self, text="", status=None):
        self.tagihan_filter = text
        self.tagihan_status = status
        pattern = f"%{text}%"
        params = [pattern, pattern, pattern]
        sql = """SELECT t.id_tagihan,p.nama,t.bulan,t.jumlah,t.status,t.tanggal_buat
                 FROM tagihan t JOIN penghuni p ON t.id_penghuni=p.id_penghuni
                 WHERE (p.nama LIKE %s OR t.bulan LIKE %s OR CAST(t.id_tagihan AS CHAR) LIKE %s)"""
        bulan = getattr(self, "tagihan_month_filter", "")
        if bulan:
            sql += " AND t.bulan=%s"
            params.append(bulan)
        if status and status != "Semua":
            sql += " AND t.status=%s"
            params.append(status)
        sql += " ORDER BY t.bulan DESC,t.id_tagihan DESC"
        rows = self.run_query(sql, tuple(params))
        formatted = [tuple(list(row[:3]) + [self.format_rupiah(row[3]), row[4], row[5]]) for row in rows]
        self.load_tree(self.tagihan_tree, formatted)

    def load_tagihan(self):
        bulan = getattr(self, "tagihan_month_filter", "")
        if bulan:
            self.search_tagihan(getattr(self, "tagihan_filter", ""),
                                getattr(self, "tagihan_status", "Semua"))
            return
        rows = self.run_query("""SELECT t.id_tagihan,p.nama,t.bulan,t.jumlah,t.status,t.tanggal_buat
                                 FROM tagihan t JOIN penghuni p ON t.id_penghuni=p.id_penghuni
                                 ORDER BY t.bulan DESC,t.id_tagihan DESC""")
        formatted = [tuple(list(row[:3]) + [self.format_rupiah(row[3]), row[4], row[5]]) for row in rows]
        self.load_tree(self.tagihan_tree, formatted)

    def filter_tagihan_bulan(self):
        bulan = self.tagihan_month.get().strip()
        if not bulan:
            self.tagihan_month_filter = ""
            self.load_tagihan()
            return
        try:
            date.fromisoformat(bulan + "-01")
        except ValueError:
            messagebox.showerror("Format Salah", "Gunakan format bulan YYYY-MM.")
            return
        self.tagihan_month_filter = bulan
        self.search_tagihan(getattr(self, "tagihan_filter", ""),
                            getattr(self, "tagihan_status", "Semua"))

    def search_pembayaran(self, text="", _status=None):
        self.pembayaran_filter = text
        pattern = f"%{text}%"
        rows = self.run_query("""SELECT b.id_pembayaran,b.id_tagihan,p.nama,b.tanggal_bayar,
                                        b.jumlah_bayar,b.metode,b.keterangan
                                 FROM pembayaran b JOIN tagihan t ON b.id_tagihan=t.id_tagihan
                                 JOIN penghuni p ON t.id_penghuni=p.id_penghuni
                                 WHERE CAST(b.id_pembayaran AS CHAR) LIKE %s
                                    OR CAST(b.id_tagihan AS CHAR) LIKE %s OR p.nama LIKE %s
                                    OR b.metode LIKE %s OR b.keterangan LIKE %s
                                 ORDER BY b.id_pembayaran DESC""",
                              (pattern, pattern, pattern, pattern, pattern))
        formatted = [tuple(list(row[:4]) + [self.format_rupiah(row[4]), row[5], row[6]]) for row in rows]
        self.load_tree(self.bayar_tree, formatted)

    def load_pembayaran(self):
        rows = self.run_query("""SELECT b.id_pembayaran,b.id_tagihan,p.nama,b.tanggal_bayar,
                                 b.jumlah_bayar,b.metode,b.keterangan
                                 FROM pembayaran b JOIN tagihan t ON b.id_tagihan=t.id_tagihan
                                 JOIN penghuni p ON t.id_penghuni=p.id_penghuni
                                 ORDER BY b.id_pembayaran DESC""")
        formatted = [tuple(list(row[:4]) + [self.format_rupiah(row[4]), row[5], row[6]]) for row in rows]
        self.load_tree(self.bayar_tree, formatted)

    def search_laporan(self, text="", _status=None):
        self.laporan_filter = text
        pattern = f"%{text}%"
        rows = self.run_query("""SELECT t.id_tagihan,p.nama,k.nomor_kamar,t.bulan,t.jumlah,
                                        COALESCE(SUM(b.jumlah_bayar),0) AS terbayar,
                                        GREATEST(t.jumlah-COALESCE(SUM(b.jumlah_bayar),0),0) AS sisa
                                 FROM tagihan t JOIN penghuni p ON t.id_penghuni=p.id_penghuni
                                 JOIN kamar k ON p.id_kamar=k.id_kamar
                                 LEFT JOIN pembayaran b ON t.id_tagihan=b.id_tagihan
                                 WHERE p.nama LIKE %s OR k.nomor_kamar LIKE %s OR t.bulan LIKE %s
                                 GROUP BY t.id_tagihan,p.nama,k.nomor_kamar,t.bulan,t.jumlah
                                 HAVING sisa > 0 ORDER BY t.bulan DESC""",
                              (pattern, pattern, pattern))
        formatted = [tuple(list(row[:4]) + [self.format_rupiah(row[4]),
                                              self.format_rupiah(row[5]),
                                              self.format_rupiah(row[6])]) for row in rows]
        self.load_tree(self.laporan_tree, formatted)

    def load_laporan(self):
        rows = self.run_query("""SELECT t.id_tagihan,p.nama,k.nomor_kamar,t.bulan,t.jumlah,
                                 COALESCE(SUM(b.jumlah_bayar),0) AS terbayar,
                                 GREATEST(t.jumlah-COALESCE(SUM(b.jumlah_bayar),0),0) AS sisa
                                 FROM tagihan t JOIN penghuni p ON t.id_penghuni=p.id_penghuni
                                 JOIN kamar k ON p.id_kamar=k.id_kamar
                                 LEFT JOIN pembayaran b ON t.id_tagihan=b.id_tagihan
                                 GROUP BY t.id_tagihan,p.nama,k.nomor_kamar,t.bulan,t.jumlah
                                 HAVING sisa > 0 ORDER BY t.bulan DESC""")
        formatted = [tuple(list(row[:4]) + [self.format_rupiah(row[4]),
                                              self.format_rupiah(row[5]),
                                              self.format_rupiah(row[6])]) for row in rows]
        self.load_tree(self.laporan_tree, formatted)

    def filter_laporan_bulan(self):
        bulan = self.laporan_month.get().strip()
        if not bulan:
            self.load_laporan()
            return
        try:
            date.fromisoformat(bulan + "-01")
        except ValueError:
            messagebox.showerror("Format Salah", "Gunakan format bulan YYYY-MM.")
            return
        rows = self.run_query("""SELECT t.id_tagihan,p.nama,k.nomor_kamar,t.bulan,t.jumlah,
                                        COALESCE(SUM(b.jumlah_bayar),0) AS terbayar,
                                        GREATEST(t.jumlah-COALESCE(SUM(b.jumlah_bayar),0),0) AS sisa
                                 FROM tagihan t JOIN penghuni p ON t.id_penghuni=p.id_penghuni
                                 JOIN kamar k ON p.id_kamar=k.id_kamar
                                 LEFT JOIN pembayaran b ON t.id_tagihan=b.id_tagihan
                                 WHERE t.bulan=%s
                                 GROUP BY t.id_tagihan,p.nama,k.nomor_kamar,t.bulan,t.jumlah
                                 HAVING sisa > 0 ORDER BY t.bulan DESC""", (bulan,))
        formatted = [tuple(list(row[:4]) + [self.format_rupiah(row[4]),
                                              self.format_rupiah(row[5]),
                                              self.format_rupiah(row[6])]) for row in rows]
        self.load_tree(self.laporan_tree, formatted)

    def export_laporan_csv(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV / Excel", "*.csv")],
            initialfile="laporan-tunggakan.csv")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(["ID Tagihan", "Penghuni", "Kamar", "Bulan",
                             "Tagihan", "Terbayar", "Sisa"])
            for item in self.laporan_tree.get_children():
                writer.writerow(self.laporan_tree.item(item)["values"])
        self.record_history("Export Laporan", path)
        messagebox.showinfo("Berhasil", f"Laporan berhasil diekspor ke:\n{path}")

    def export_laporan_html(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".html",
            filetypes=[("Cetak / PDF", "*.html")],
            initialfile="laporan-tunggakan.html")
        if not path:
            return
        rows = [self.laporan_tree.item(item)["values"]
                for item in self.laporan_tree.get_children()]
        html_rows = "".join(
            "<tr>" + "".join(f"<td>{value}</td>" for value in row) + "</tr>"
            for row in rows)
        html = """<!doctype html><html><head><meta charset="utf-8">
        <title>Laporan Tunggakan</title><style>
        body{font-family:Segoe UI,Arial;margin:32px}h1{color:#14213d}
        table{border-collapse:collapse;width:100%}th,td{border:1px solid #ccc;padding:8px}
        th{background:#e2e8f0}td{text-align:right}td:nth-child(1),td:nth-child(2),
        td:nth-child(3),td:nth-child(4){text-align:left}
        @media print{button{display:none}}</style></head><body>
        <h1>Laporan Tunggakan KosManager</h1><p>Tanggal cetak: %s</p>
        <button onclick="window.print()">Cetak / Simpan sebagai PDF</button>
        <table><tr><th>ID Tagihan</th><th>Penghuni</th><th>Kamar</th><th>Bulan</th>
        <th>Tagihan</th><th>Terbayar</th><th>Sisa</th></tr>%s</table></body></html>""" % (
            date.today().isoformat(), html_rows)
        with open(path, "w", encoding="utf-8") as file:
            file.write(html)
        self.record_history("Cetak Laporan", path)
        messagebox.showinfo("Berhasil",
                            "Laporan siap dicetak. Gunakan browser untuk mencetak atau menyimpan PDF.")

    def load_history(self):
        rows = self.run_query("""SELECT id_riwayat,username,aksi,detail,waktu
                                 FROM riwayat ORDER BY waktu DESC,id_riwayat DESC""")
        self.load_tree(self.history_tree, rows)

    def manage_accounts(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Kelola Akun")
        dialog.geometry("640x460")
        dialog.configure(bg=BG)
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="Kelola Akun Pengguna", bg=BG, fg=NAVY,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=18, pady=(14, 8))
        form = tk.Frame(dialog, bg=WHITE, padx=14, pady=12,
                        highlightbackground="#dbe4f0", highlightthickness=1)
        form.pack(fill="x", padx=18, pady=(0, 10))

        fields = {}
        for label_text, key, password_field in [
            ("Username", "username", False),
            ("Nama Lengkap", "nama", False),
            ("Password Baru", "password", True),
        ]:
            tk.Label(form, text=label_text, bg=WHITE, fg=TEXT,
                     font=("Segoe UI", 9, "bold")).grid(row=0,
                                                        column=len(fields),
                                                        sticky="w", padx=6)
            entry = ttk.Entry(form, show="*" if password_field else "")
            entry.grid(row=1, column=len(fields) - 1 if False else len(fields),
                       sticky="ew", padx=6, pady=(4, 0))
            fields[key] = entry
        for index in range(3):
            form.grid_columnconfigure(index, weight=1)

        def add_or_update():
            username = fields["username"].get().strip()
            nama = fields["nama"].get().strip()
            password = fields["password"].get()
            if not username or not nama:
                messagebox.showerror("Gagal", "Username dan nama wajib diisi.", parent=dialog)
                return
            if not password:
                messagebox.showerror("Gagal", "Password baru wajib diisi.", parent=dialog)
                return
            if len(password) < 6:
                messagebox.showerror("Gagal", "Password minimal 6 karakter.", parent=dialog)
                return
            password_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
            try:
                self.run_query("""INSERT INTO pengguna(username,password_hash,nama_lengkap,role)
                                  VALUES(%s,%s,%s,'staff')
                                  ON DUPLICATE KEY UPDATE
                                  password_hash=VALUES(password_hash),
                                  nama_lengkap=VALUES(nama_lengkap)""",
                               (username, password_hash, nama), True)
                self.record_history("Kelola Akun", f"Menambah atau mengubah akun {username}")
                messagebox.showinfo("Berhasil", "Akun berhasil disimpan.", parent=dialog)
                self.load_account_list()
            except MySQLError as exc:
                messagebox.showerror("Gagal", str(exc), parent=dialog)

        def delete_account():
            selected = account_tree.selection()
            if not selected:
                messagebox.showwarning("Pilih Akun", "Pilih akun pada tabel.", parent=dialog)
                return
            username = account_tree.item(selected[0])["values"][0]
            if username == self.current_user["username"]:
                messagebox.showerror("Tidak Diizinkan",
                                     "Akun yang sedang login tidak dapat dihapus.", parent=dialog)
                return
            if not messagebox.askyesno("Konfirmasi",
                                       f"Hapus akun {username}?", parent=dialog):
                return
            self.run_query("DELETE FROM pengguna WHERE username=%s", (username,), True)
            self.record_history("Hapus Akun", f"Akun {username}")
            self.load_account_list()

        buttons = tk.Frame(dialog, bg=BG)
        buttons.pack(fill="x", padx=18, pady=(0, 8))
        tk.Button(buttons, text="Simpan Akun", command=add_or_update,
                  bg=BLUE, fg="white", relief="flat", padx=14, pady=8).pack(side="left")
        tk.Button(buttons, text="Hapus Akun Terpilih", command=delete_account,
                  bg="#dc2626", fg="white", relief="flat", padx=14, pady=8).pack(side="left", padx=8)

        account_tree = self.make_tree(dialog,
            ("username", "nama", "role"),
            ("Username", "Nama Lengkap", "Role"),
            widths=(150, 260, 120),
            anchors=("w", "w", "center"))

        def load_account_list():
            rows = self.run_query("""SELECT username,nama_lengkap,role
                                     FROM pengguna ORDER BY username""")
            self.load_tree(account_tree, rows)

        def select_account(_=None):
            selected = account_tree.selection()
            if not selected:
                return
            username, nama, _role = account_tree.item(selected[0])["values"]
            fields["username"].delete(0, tk.END)
            fields["username"].insert(0, username)
            fields["nama"].delete(0, tk.END)
            fields["nama"].insert(0, nama)
            fields["password"].delete(0, tk.END)

        account_tree.bind("<<TreeviewSelect>>", select_account)
        self.load_account_list = load_account_list
        load_account_list()

    def find_mysql_tool(self, executable):
        candidates = [
            os.path.join("C:\\xampp\\mysql\\bin", executable + ".exe"),
            os.path.join("C:\\laragon\\bin\\mysql", executable + ".exe"),
            executable
        ]
        for candidate in candidates:
            if candidate == executable or os.path.isfile(candidate):
                return candidate
        return executable

    def backup_database(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".sql",
            filetypes=[("SQL Backup", "*.sql")],
            initialfile=f"kos-manager-{date.today().isoformat()}.sql")
        if not path:
            return
        mysqldump = self.find_mysql_tool("mysqldump")
        command = [mysqldump, "-h", DB_CONFIG["host"], "-u", DB_CONFIG["user"]]
        if DB_CONFIG["password"]:
            command.append(f"-p{DB_CONFIG['password']}")
        command.append(DB_CONFIG["database"])
        try:
            with open(path, "wb") as file:
                subprocess.run(command, stdout=file, stderr=subprocess.PIPE, check=True)
            self.record_history("Backup Database", path)
            messagebox.showinfo("Berhasil", f"Backup tersimpan di:\n{path}")
        except (OSError, subprocess.SubprocessError) as exc:
            messagebox.showerror("Gagal Backup", str(exc))

    def restore_database(self):
        path = filedialog.askopenfilename(
            filetypes=[("SQL Backup", "*.sql")])
        if not path:
            return
        if not messagebox.askyesno("Konfirmasi",
                                   "Restore akan menulis data dari file backup ke database. Lanjutkan?"):
            return
        mysql = self.find_mysql_tool("mysql")
        command = [mysql, "-h", DB_CONFIG["host"], "-u", DB_CONFIG["user"]]
        if DB_CONFIG["password"]:
            command.append(f"-p{DB_CONFIG['password']}")
        command.append(DB_CONFIG["database"])
        try:
            with open(path, "rb") as file:
                subprocess.run(command, stdin=file, stderr=subprocess.PIPE, check=True)
            self.record_history("Restore Database", path)
            self.refresh_all()
            messagebox.showinfo("Berhasil", "Database berhasil direstore.")
        except (OSError, subprocess.SubprocessError) as exc:
            messagebox.showerror("Gagal Restore", str(exc))

    def load_dashboard(self):
        self.stat_labels["kamar"].config(text=self.run_query("SELECT COUNT(*) FROM kamar")[0][0])
        self.stat_labels["terisi"].config(text=self.run_query("SELECT COUNT(*) FROM kamar WHERE status='Terisi'")[0][0])
        self.stat_labels["penghuni"].config(text=self.run_query("SELECT COUNT(*) FROM penghuni")[0][0])
        self.stat_labels["tunggakan"].config(text=self.run_query("SELECT COUNT(*) FROM tagihan WHERE status='Belum Lunas'")[0][0])
        month = date.today().strftime("%Y-%m")
        income = self.run_query("""SELECT COALESCE(SUM(jumlah_bayar),0)
                                   FROM pembayaran
                                   WHERE DATE_FORMAT(tanggal_bayar,'%%Y-%%m')=%s""",
                                (month,))
        self.stat_labels["pendapatan"].config(text=self.format_rupiah(income[0][0]))
        self.load_income_chart()
        self.load_arrears_reminder()

    def load_income_chart(self):
        canvas = getattr(self, "income_canvas", None)
        if canvas is None:
            return
        canvas.delete("all")
        months = []
        values = []
        today = date.today()
        for offset in range(5, -1, -1):
            year = today.year
            month_number = today.month - offset
            while month_number <= 0:
                month_number += 12
                year -= 1
            month = f"{year}-{month_number:02d}"
            result = self.run_query("""SELECT COALESCE(SUM(jumlah_bayar),0)
                                       FROM pembayaran
                                       WHERE DATE_FORMAT(tanggal_bayar,'%%Y-%%m')=%s""",
                                    (month,))
            months.append(month)
            values.append(float(result[0][0]))
        canvas.update_idletasks()
        width = max(canvas.winfo_width(), 420)
        height = max(canvas.winfo_height(), 210)
        left, right, top, bottom = 45, 12, 18, 35
        chart_width = width - left - right
        chart_height = height - top - bottom
        maximum = max(values) if values and max(values) > 0 else 1
        canvas.create_line(left, height - bottom, width - right, height - bottom,
                           fill="#94a3b8")
        step = chart_width / max(len(values), 1)
        for index, (month, value) in enumerate(zip(months, values)):
            bar_width = min(42, step * 0.58)
            x_center = left + step * index + step / 2
            bar_height = chart_height * value / maximum
            y_top = height - bottom - bar_height
            canvas.create_rectangle(x_center - bar_width / 2, y_top,
                                    x_center + bar_width / 2, height - bottom,
                                    fill="#2563eb", outline="")
            canvas.create_text(x_center, y_top - 10,
                               text=self.format_rupiah(value),
                               fill=TEXT, font=("Segoe UI", 7))
            canvas.create_text(x_center, height - 18, text=month,
                               fill=MUTED, font=("Segoe UI", 8))

    def load_arrears_reminder(self):
        rows = self.run_query("""SELECT p.nama,k.nomor_kamar,t.bulan,
                                        GREATEST(t.jumlah-COALESCE(SUM(b.jumlah_bayar),0),0) AS sisa
                                 FROM tagihan t JOIN penghuni p ON t.id_penghuni=p.id_penghuni
                                 JOIN kamar k ON p.id_kamar=k.id_kamar
                                 LEFT JOIN pembayaran b ON t.id_tagihan=b.id_tagihan
                                 GROUP BY t.id_tagihan,p.nama,k.nomor_kamar,t.bulan,t.jumlah
                                 HAVING sisa > 0 ORDER BY t.bulan ASC LIMIT 5""")
        if not rows:
            text = "Tidak ada tunggakan saat ini."
        else:
            lines = [f"{index}. {nama} • Kamar {kamar} • {bulan} • {self.format_rupiah(sisa)}"
                     for index, (nama, kamar, bulan, sisa) in enumerate(rows, 1)]
            text = "\n".join(lines)
        self.reminder_label.config(text=text)

    def refresh_all(self):
        try:
            if getattr(self, "kamar_filter", ""):
                self.search_kamar(self.kamar_filter)
            else:
                self.load_kamar()
            if getattr(self, "penghuni_filter", ""):
                self.search_penghuni(self.penghuni_filter)
            else:
                self.load_penghuni()
            if getattr(self, "tagihan_filter", "") or getattr(self, "tagihan_status", "Semua") not in ("", "Semua", None):
                self.search_tagihan(getattr(self, "tagihan_filter", ""),
                                   getattr(self, "tagihan_status", "Semua"))
            else:
                self.load_tagihan()
            if getattr(self, "pembayaran_filter", ""):
                self.search_pembayaran(self.pembayaran_filter)
            else:
                self.load_pembayaran()
            if getattr(self, "laporan_filter", ""):
                self.search_laporan(self.laporan_filter)
            else:
                self.load_laporan()
            self.load_dashboard()
            if hasattr(self, "history_tree"):
                self.load_history()
        except MySQLError as e:
            messagebox.showerror("Database Error", str(e))

    def close(self):
        self.logout(record_close=True)

    def logout(self, record_close=False):
        if not messagebox.askyesno("Konfirmasi Logout", "Yakin ingin keluar dari akun ini?"):
            return
        if record_close:
            self.record_history("Logout", "Aplikasi ditutup")
        else:
            self.record_history("Logout", "Pengguna keluar")
        try:
            if self.conn and self.conn.open:
                self.conn.close()
        except MySQLError:
            pass
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = KosApp(root)
    if app.conn:
        root.protocol("WM_DELETE_WINDOW", app.close)
        root.mainloop()
