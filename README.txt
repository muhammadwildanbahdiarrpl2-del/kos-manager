KOSMANAGER - DATABASE kos_manager

1. Ekstrak folder ini.
2. Buka folder KosManager_kos_manager di VS Code.
3. Jalankan MySQL dari XAMPP.
4. Buka phpMyAdmin, pilih tab Import, lalu import database.sql.
   Skrip menggunakan CREATE TABLE IF NOT EXISTS dan tidak menghapus tabel/data.
5. Pastikan nama database di app.py adalah kos_manager.
6. Buka terminal VS Code dan jalankan:
   python -m pip install pymysql
   python -u app.py

Konfigurasi default:
host=localhost
user=root
password kosong
database=kos_manager

Jika MySQL Anda memakai password, ubah nilai password di DB_CONFIG pada app.py.
