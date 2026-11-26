CREATE DATABASE IF NOT EXISTS kos_manager
  CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
USE kos_manager;

-- Skrip aman: tidak menghapus tabel atau data yang sudah ada.
CREATE TABLE IF NOT EXISTS kamar (
  id_kamar INT AUTO_INCREMENT PRIMARY KEY,
  nomor_kamar VARCHAR(20) NOT NULL UNIQUE,
  tipe_kamar VARCHAR(50) NOT NULL,
  harga_sewa DECIMAL(12,2) NOT NULL,
  status ENUM('Kosong','Terisi') NOT NULL DEFAULT 'Kosong'
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS penghuni (
  id_penghuni INT AUTO_INCREMENT PRIMARY KEY,
  nama VARCHAR(100) NOT NULL,
  no_hp VARCHAR(20),
  alamat TEXT,
  id_kamar INT NOT NULL,
  tanggal_masuk DATE NOT NULL,
  CONSTRAINT fk_penghuni_kamar FOREIGN KEY (id_kamar)
    REFERENCES kamar(id_kamar) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS tagihan (
  id_tagihan INT AUTO_INCREMENT PRIMARY KEY,
  id_penghuni INT NOT NULL,
  bulan VARCHAR(7) NOT NULL,
  jumlah DECIMAL(12,2) NOT NULL,
  status ENUM('Belum Lunas','Lunas') NOT NULL DEFAULT 'Belum Lunas',
  tanggal_buat DATE NOT NULL,
  UNIQUE KEY unik_tagihan (id_penghuni, bulan),
  CONSTRAINT fk_tagihan_penghuni FOREIGN KEY (id_penghuni)
    REFERENCES penghuni(id_penghuni) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pembayaran (
  id_pembayaran INT AUTO_INCREMENT PRIMARY KEY,
  id_tagihan INT NOT NULL,
  tanggal_bayar DATE NOT NULL,
  jumlah_bayar DECIMAL(12,2) NOT NULL,
  metode VARCHAR(30) DEFAULT 'Tunai',
  keterangan VARCHAR(255),
  CONSTRAINT fk_pembayaran_tagihan FOREIGN KEY (id_tagihan)
    REFERENCES tagihan(id_tagihan) ON UPDATE CASCADE ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS pengguna (
  id_pengguna INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) NOT NULL UNIQUE,
  password_hash VARCHAR(64) NOT NULL,
  nama_lengkap VARCHAR(100) NOT NULL,
  role VARCHAR(20) NOT NULL DEFAULT 'admin'
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS riwayat (
  id_riwayat INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) NOT NULL,
  aksi VARCHAR(100) NOT NULL,
  detail TEXT,
  waktu TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

INSERT IGNORE INTO pengguna(username,password_hash,nama_lengkap,role)
VALUES (
  'wildan',
  'f54494bbd9fdc2a61d2b639a6038cc6f4cffbc18143372e2d429419e712ccd1f',
  'Wildan',
  'admin'
);
