# TK-DDP1-D03
# Panda Pet

**Panda Pet: Gamified Habit Tracker & Healthy Pomodoro Pet** adalah aplikasi desktop berbasis Python yang menggabungkan timer Pomodoro, pelacak kebiasaan (habit) harian, dan hewan peliharaan virtual. Setiap sesi fokus, habit yang diselesaikan, dan misi istirahat sehat memberi hadiah berupa Coin dan EXP untuk merawat pet, sehingga kebiasaan sehat terasa seperti permainan.

Proyek Kelompok 3 Kelas D (D03) untuk mata kuliah Dasar-dasar Pemrograman 1 (DDP1).
Anggota Kelompok:
1. Joaquin Mulia Rahardjo
2. Najla Hashifah Efendi
3. Muhammad Lutfi

## Daftar Isi

- [Latar Belakang](#latar-belakang)
- [Fitur](#fitur)
- [Teknologi](#teknologi)
- [Struktur Proyek](#struktur-proyek)
- [Arsitektur](#arsitektur)
- [Penjelasan Modul](#penjelasan-modul)
- [Format Data Simpanan](#format-data-simpanan)
- [Instalasi dan Menjalankan](#instalasi-dan-menjalankan)
- [Panduan Demo](#panduan-demo)
- [Pengujian](#pengujian)
- [Pemecahan Masalah](#pemecahan-masalah)
- [Tim](#tim)
- [Lisensi](#lisensi)

## Latar Belakang

Bekerja atau belajar berjam-jam tanpa jeda membuat tubuh dan fokus cepat lelah, sementara kebiasaan sehat sulit dijaga konsisten. Timer Pomodoro biasa mudah diabaikan dan tidak memberi motivasi jangka panjang.

Panda Pet menjawabnya dengan gamifikasi:

- **Pomodoro** mengatur ritme fokus dan istirahat.
- **Misi istirahat sehat** (minum air, peregangan, istirahatkan mata) membuat waktu break benar-benar dipakai untuk merawat diri.
- **Habit harian** membangun konsistensi lewat hadiah.
- **Pet, toko, dan inventaris** memberi alasan untuk terus menjaga rutinitas: status pet menurun setiap siklus fokus, dan pemain harus merawatnya memakai Coin hasil kerja sendiri.

## Fitur

- **Timer Pomodoro**: fokus 25 menit dan break 5 menit secara default, durasi dapat diatur (maksimal 180 menit fokus dan 60 menit break), pause, resume, reset, dan skip.
- **Mode demo (fast-forward 60x)**: 1 detik asli sama dengan 1 menit, berguna untuk presentasi dan pengujian.
- **Habit harian**: maksimal 5 habit aktif, nama kembar ditolak (tidak peka huruf besar-kecil), dan centang habit di-reset otomatis saat hari berganti.
- **Pet virtual (Panda)**: status Hunger, Thirst, dan Mood (0 sampai 100), sistem Level dan EXP, serta ekspresi pet (happy, hungry, thirsty, sad) yang berganti sesuai status terendah.
- **Misi istirahat sehat**: setiap fokus selesai, 3 misi acak dari 7 katalog muncul. Selesaikan untuk hadiah, atau lewati dengan konsekuensi mood turun.
- **Toko dan inventaris**: 9 item (makanan, minuman, mainan) yang dibeli dengan Coin lalu dipakai untuk memulihkan status pet.
- **Notifikasi desktop dan efek suara** saat fokus dan break selesai.
- **Penyimpanan otomatis**: progres tersimpan di banyak titik, autosave setiap 30 detik, dan penyimpanan saat keluar. File simpanan yang rusak ditangani tanpa membuat aplikasi crash.
- **Pengaturan**: durasi timer, notifikasi, dan suara. Tersedia juga reset save dengan konfirmasi dua klik.

### Aturan permainan

| Kejadian | Efek |
|---|---|
| Menyelesaikan habit | +10 Coins, +20 EXP |
| Menyelesaikan misi istirahat | +5 Coins, +10 EXP |
| Melewati misi istirahat | Mood -10 |
| Satu siklus fokus selesai | Hunger -10, Thirst -15, Mood -5 |
| Kebutuhan EXP naik level | 100 + (level - 1) x 50 |
| Status dianggap rendah | di bawah 40 (ekspresi pet berubah) |

Pada skala status, **100 berarti penuh atau senang** dan 0 berarti kosong atau sedih. Jadi Hunger yang tinggi berarti pet kenyang.

### Katalog toko

| Kategori | Item | Harga | Efek |
|---|---|---|---|
| Makanan (Hunger) | Apel | 10 | +15 |
| | Nasi Goreng | 20 | +30 |
| | Burger | 35 | +50 |
| Minuman (Thirst) | Air Putih | 5 | +15 |
| | Teh Manis | 10 | +25 |
| | Jus Jeruk | 20 | +40 |
| Mainan (Mood) | Bola | 15 | +15 |
| | Boneka | 30 | +30 |
| | Konsol Mini | 50 | +50 |

## Teknologi

| Pustaka | Fungsi |
|---|---|
| `pygame-ce` (>= 2.5.0) | Game loop, render, dan audio |
| `pygame_gui` (>= 0.6.14) | Komponen antarmuka (tombol, label, jendela pop-up) |
| `plyer` (>= 2.1.0) | Notifikasi desktop |

## Struktur Proyek

```
TK-DDP1-D03/
├── main.py                # Titik masuk: merakit sesi dan menjalankan game loop
├── requirements.txt
├── test_models.py         # Tes logika Models (terminal)
├── test_integration.py    # Tes integrasi Systems + UI (unittest)
├── assets/
│   ├── theme.json         # Tema pygame_gui
│   ├── pet_happy.png      # Sprite pet (happy, hungry, thirsty, sad)
│   └── sfx/               # Efek suara: button, break, level_up
├── data/
│   └── save_data.json     # Data simpanan pemain (dibuat otomatis)
└── src/
    ├── models/            # Logika permainan
    │   ├── pet.py
    │   ├── habit.py
    │   ├── mission.py
    │   └── shop.py
    ├── systems/           # Layanan pendukung
    │   ├── pomodoro.py
    │   ├── notifier.py
    │   └── data_manager.py
    └── ui/                # Antarmuka
        ├── ui_manager.py
        └── views.py
```

## Arsitektur

Aplikasi dibagi menjadi tiga lapisan dengan tanggung jawab terpisah, dirakit oleh `main.py`:

- **Models** berisi aturan permainan (Pet, Habit, Mission, Shop). Tidak bergantung pada UI.
- **Systems** berisi layanan pendukung (waktu, pemberitahuan, penyimpanan). Tidak mengenal UI.
- **UI** menampilkan state dan meneruskan aksi pemain ke Models dan Systems.

Timer hanya menerbitkan event (pola Observer). Notifier dan GameUI berlangganan lewat `subscribe`, sehingga timer tidak perlu mengenal keduanya dan callback yang error tidak mematikan timer.

### Alur data simpanan

1. Saat start, `create_game_session()` memanggil `DataManager.load_game(Pet, Habit)`.
2. Jika ini hari baru, habit harian di-reset.
3. Pengaturan Pomodoro dan Notifier dipulihkan dari `settings`.
4. Selama bermain, `GameUI.build_save_snapshot()` mengumpulkan state dan `DataManager.save_game()` menuliskannya.

`DataManager` tidak meng-import model. Kelas `Pet` dan `Habit` dioper sebagai parameter dan dipulihkan lewat `from_dict`, sedangkan penyimpanan memakai `to_dict`. Karena itu Models bisa berubah tanpa mengubah `DataManager`.

## Penjelasan Modul

### Models (`src/models/`)

- **`pet.py`**: kelas `Pet` mengelola status (hunger, thirst, mood), EXP dan level, serta Coin. Nilai status dijaga di rentang 0 sampai 100 (`_clamp`). `spend_coins` melempar `InsufficientCoinsError` jika Coin kurang. `get_expression()` menentukan ekspresi dari status terendah.
- **`habit.py`**: `Habit` dan `HabitManager` (maksimal 5 habit). Validasi nama kosong, duplikat, dan batas maksimal dilakukan lewat `ValueError`.
- **`mission.py`**: `BreakMission` (status pending, completed, atau skipped) dan `BreakMissionManager` yang memilih misi acak tanpa duplikat dari katalog.
- **`shop.py`**: `Item`, `Inventory`, dan `Shop`. Membeli mengurangi Coin dan menambah stok. Memakai item mengurangi stok dan memulihkan status (maksimal 100).

### Systems (`src/systems/`)

- **`pomodoro.py`**: `PomodoroTimer` adalah state machine dengan tiga keadaan (IDLE, FOCUS, BREAK).
  - Dimajukan lewat `update(dt)` dari game loop, sehingga tampilan tidak membeku.
  - Event: `focus_end`, `break_start`, dan `break_end`.
  - `auto_start_break=True`, tetapi `auto_start_focus=False` agar pemain yang menentukan kapan lanjut.
  - Fast-forward dan `skip()` tersedia untuk demo dan pengujian.
  - Bisa dijalankan sendiri di terminal: `python -m src.systems.pomodoro`.
- **`notifier.py`**: `Notifier` menangani notifikasi desktop (`plyer`, dikirim lewat thread agar game tidak tersendat) dan efek suara (`pygame.mixer`, file `button`, `break`, `level_up` berformat `.wav`, `.ogg`, atau `.mp3`). Jika `plyer`, perangkat audio, atau file suara tidak tersedia, aplikasi hanya mencatat peringatan dan tetap berjalan. `connect_timer()` mendaftarkan callback ke Pomodoro.
- **`data_manager.py`**: `DataManager` menyimpan dan memuat progres dalam JSON.
  - **Penulisan atomik**: serialisasi dulu, tulis ke file `.tmp`, `fsync`, lalu `os.replace`, sehingga save lama tidak rusak walau aplikasi mati di tengah penyimpanan.
  - **Pemuatan tangguh**: `load_game` tidak melempar error karena file hilang atau rusak. File rusak dicadangkan ke `save_data.corrupt-<waktu>.json` lalu game baru dimulai. Satu habit yang rusak hanya dilewati. Semua masalah dikumpulkan di `GameData.warnings` dan ditampilkan di status UI.
  - **Autosave**: `autosave_tick(dt, snapshot_fn)` menyimpan setiap 30 detik.
  - **Hari baru**: `GameData.is_new_day` membandingkan tanggal terakhir aplikasi dibuka.

### UI (`src/ui/`)

- **`ui_manager.py`**: `GameUI` membangun panel pet, Pomodoro, dan habit, serta menangani event dan menyimpan state. Aplikasi mengecek pergantian hari juga saat tetap terbuka melewati tengah malam. Jika objek backend tidak diberikan, UI berjalan dalam mode dummy.
- **`views.py`**: pop-up `ShopView`, `BreakMissionView`, dan `SettingsView`.
- **`assets/theme.json`**: warna dan font antarmuka.

## Format Data Simpanan

Lokasi default: `data/save_data.json` (dibuat otomatis).

```json
{
  "version": 1,
  "saved_at": "2026-12-07T23:06:31",
  "last_open_date": "2026-12-07",
  "pet": {
    "name": "Guppy", "hunger": 90, "thirst": 85, "mood": 95,
    "exp": 30, "level": 1, "coins": 15
  },
  "habits": [],
  "inventory": {},
  "coins": 15,
  "settings": {
    "focus_minutes": 25.0,
    "break_minutes": 5.0,
    "completed_focus_sessions": 1,
    "notifications_enabled": true,
    "sound_enabled": true,
    "volume": 0.7
  }
}
```

Penyimpanan terjadi saat habit ditambah, diselesaikan, atau dihapus, setelah transaksi toko dan misi, setelah pengaturan disimpan, saat fokus dan break selesai, saat tombol **Save Game** ditekan, setiap 30 detik (autosave), dan ketika aplikasi ditutup.

## Instalasi dan Menjalankan

### Yang dibutuhkan

- **Python 3** (disarankan 3.9 atau lebih baru). Cek dengan `python --version`. Di macOS dan Linux, perintahnya bisa `python3`.
- **pip** (biasanya sudah ikut terpasang bersama Python).
- **Git** (opsional, hanya untuk `git clone`. Repo juga bisa diunduh sebagai ZIP dari GitHub).

### Langkah 1: Unduh proyek

```bash
git clone https://github.com/JoaquinRahardjo/TK-DDP1-D03.git
cd TK-DDP1-D03
```

### Langkah 2 (disarankan): Buat virtual environment

Supaya pustaka proyek ini tidak bercampur dengan proyek lain.

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### Langkah 3: Instal semua pustaka yang dibutuhkan

Jika **belum memiliki** `pygame-ce`, `pygame_gui`, atau `plyer`, pasang semuanya sekaligus dari `requirements.txt`:

```bash
pip install -r requirements.txt
```

Jika `pip` tidak dikenali, pakai `python -m pip install -r requirements.txt` (di macOS dan Linux: `python3 -m pip install -r requirements.txt`).

Atau pasang satu per satu:

```bash
pip install "pygame-ce>=2.5.0" "pygame_gui>=0.6.14" "plyer>=2.1.0"
```

| Pustaka | Dipakai untuk | Kalau belum terpasang |
|---|---|---|
| `pygame-ce` | Jendela game, game loop, audio | Aplikasi tidak bisa dijalankan |
| `pygame_gui` | Tombol, label, dan jendela pop-up | Aplikasi tidak bisa dijalankan |
| `plyer` | Notifikasi desktop | Aplikasi tetap jalan, hanya tanpa notifikasi |

Pastikan pemasangan berhasil:

```bash
pip show pygame-ce pygame_gui plyer
```

### Langkah 4: Jalankan aplikasi

```bash
python main.py
```

Jendela "Panda Pet" (960 x 600) akan terbuka. Pada pertama kali dijalankan, game baru dimulai dan file `data/save_data.json` dibuat otomatis.

Catatan:

- Jalankan dari **folder root repo**. Tema dan sprite dibaca lewat path relatif (`assets/...`), sehingga dari folder lain tampilan akan memakai warna polos.
- `pygame-ce` memakai nama modul yang sama dengan `pygame`. Jika sebelumnya memasang `pygame` biasa, hapus dulu dengan `pip uninstall pygame`.

## Panduan Demo

Untuk memperlihatkan seluruh fitur dalam waktu singkat:

1. **Persiapan.** Ganti isi `data/save_data.json` dengan save awal (misalnya pet dengan `thirst: 45`, `coins: 0`, `habits: []`), atau hapus file tersebut untuk game baru.
2. **Habit.** Tambah habit, coba nama kembar (ditolak), lalu tekan **Done** untuk mendapat Coin dan EXP. Lima habit selesai menghasilkan 100 EXP, yaitu naik ke Level 2.
3. **Timer.** Klik **Demo: 1x** untuk mengaktifkan 60x, lalu **Start**. Saat fokus selesai muncul notifikasi, suara, penurunan status pet, dan pop-up misi.
4. **Misi.** Selesaikan satu misi dan lewati satu misi untuk melihat hadiah dan penalti.
5. **Toko.** Buka **Open Shop**, beli item, lalu **Use** untuk memulihkan pet.
6. **Persistensi.** Buka **Settings** dan simpan pengaturan, lalu tutup dan jalankan lagi aplikasi. Data tetap ada.
7. **Ketahanan data (opsional).** Ubah `last_open_date` menjadi kemarin untuk melihat reset hari baru. Isi `save_data.json` dengan teks acak untuk melihat penanganan file rusak (cadangan dibuat dan game baru dimulai).

Simpan **Reset Save (Game Baru)** untuk paling akhir, karena menghapus data simpanan.

## Pengujian

```bash
python test_models.py        # Logika Models: Pet, Habit, Mission, Shop
python test_integration.py   # Integrasi DataManager, Pomodoro, Notifier, dan GameUI
```

- `test_models.py` memakai `assert` biasa dan tidak membutuhkan layar.
- `test_integration.py` memakai `unittest` dengan driver SDL dummy, sehingga berjalan tanpa jendela dan perangkat audio. Cakupannya mencakup simpan dan muat, reset hari baru, file rusak, autosave, alur habit-toko-simpan, siklus fokus yang memicu misi dan Notifier, pengaturan, reset save, serta pemeriksaan peringatan label UI.

## Pemecahan Masalah

| Gejala | Kemungkinan penyebab dan solusi |
|---|---|
| Notifikasi desktop tidak muncul | `plyer` membutuhkan backend sistem operasi. Aplikasi tetap berjalan dan mencatat peringatan di log. Periksa juga mode Do Not Disturb atau Focus Assist. |
| Tidak ada suara | Pastikan file `button`, `break`, dan `level_up` ada di `assets/sfx`, dan SFX aktif di **Settings**. Tanpa perangkat audio, SFX dimatikan otomatis. |
| Pet tampil sebagai kotak warna | File sprite `assets/pet_happy.png`, `pet_hungry.png`, `pet_thirsty.png`, dan `pet_sad.png` tidak ditemukan, atau aplikasi dijalankan bukan dari folder root. |
| Muncul "Peringatan save (n) - cek log" | File simpanan rusak atau sebagian datanya tidak valid. Lihat log di terminal. File rusak dicadangkan sebagai `save_data.corrupt-<waktu>.json`. |
| Error saat impor `pygame` | Bentrok dengan paket `pygame` biasa. Jalankan `pip uninstall pygame`, lalu `pip install -r requirements.txt`. |

## Tim

| Peran | Bagian | Nama |
|---|---|---|
| Anggota 1 | Models: Pet, Habit, Mission, Shop (Core OOP dan ekonomi game) | Najla Hashifah Efendi |
| Anggota 2 | Systems: DataManager, Notifier, PomodoroTimer | Muhammad Lutfi |
| Anggota 3 | UI: GameUI, views, tema, dan sprite, beserta main.py, assets, dan data | Joaquin Mulia Rahardjo |

## Lisensi

Dirilis di bawah [Lisensi MIT](LICENSE).