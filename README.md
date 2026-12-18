# Upah Minimum, Inflasi, dan Pengangguran Terbuka Pasca-Pandemi
Panel 34 provinsi Indonesia, 2020-2025 — paket data mentah, kode, dan hasil.

## Struktur folder
```
data_mentah/                  Data asli BPS (tidak diubah)
  Data Pengangguran BPS/        TPT per provinsi, Feb & Agu, 2020-2025
  Data UMP/                     Upah minimum provinsi, 2020-2025
  Data Inflasi/                 Inflasi bulanan (m-to-m) per kota IHK, 2020-2025
  Data Upah/                    Rata-rata upah/gaji bersih buruh per provinsi (2020-22, 2024-25)
                                  (file 2023 di folder ini hanya per kelompok umur nasional -> tidak dipakai)
  Data Upah 2023 (tambahan)/    Upah per provinsi 2023, diunduh terpisah dari BPS
  Pengangguran Menurut Golongan Umur (Orang)/   Nasional, 2021-2025 (hanya untuk arsip/eksplorasi)
kode/
  01_build_dataset.ipynb           
  02_analisis_ringkas.ipynb        
data_olahan/
  panel_tahunan.csv             Panel utama 34 provinsi x 6 tahun (204 baris)
  panel_semesteran.csv          Versi semesteran (hanya untuk arsip)
  umur_nasional.csv             Pengangguran menurut umur, nasional (hanya untuk arsip)
hasil/
  hasil_ringkas.xlsx            Semua tabel (satu sheet per tabel)
  fig1_tren.png                 Tren TPT, inflasi, Kaitz Index
arsip_analisis_lengkap/         Analisis eksplorasi yang TIDAK dipakai di paper utama
                                (model dinamis, panel semesteran, data umur)
```

## Cara menjalankan
```
pip install -r requirements.txt
python kode/01_build_dataset.py        # membuat data_olahan/
python kode/02_analisis_ringkas.py     # membuat hasil/  (bootstrap 999x, beberapa detik)
```
Python 3.10 atau lebih baru. Skrip memakai jalur relatif, jadi jalankan dari folder mana pun.
Versi yang dipakai saat analisis: pandas 3.0, numpy 2.5, statsmodels 0.15, linearmodels 7.1.

## Kamus variabel (data_olahan/panel_tahunan.csv)
| Kolom | Arti |
|---|---|
| provinsi, tahun | Unit panel (34 provinsi induk) |
| tpt_feb, tpt_agu, tpt | TPT Februari, Agustus (%), dan rata-ratanya (variabel terikat) |
| ump | UMP nominal (Rp/bulan) |
| upah_feb, upah_agu | Rata-rata upah/gaji bersih sebulan buruh/karyawan/pegawai (kolom Jumlah); Agu hanya ada untuk 2023 dan 2025 |
| inflasi | Inflasi tahunan Des-Des (%), memajemukkan m-to-m, rata-rata kota per provinsi |
| infl_feb, infl_agu | Inflasi kumulatif 6 bulan sebelum survei (untuk panel semesteran) |
| n_kota | Jumlah kota IHK yang dipakai untuk inflasi provinsi (1-8) |
| kaitz | UMP / upah_feb (Kaitz Index) |
| ihk_idx, ump_riil | Indeks harga provinsi (2020=100) dan UMP riil |
| ln_ump, ln_ump_riil, ln_upah | Logaritma natural |
| covid | 1 untuk 2020-2021 |

## Keputusan pengolahan yang perlu diketahui
- **Provinsi:** 34 provinsi induk. Empat provinsi pemekaran Papua tidak dimasukkan (baru ada sejak 2024). Kota-kota di wilayah pemekaran dipetakan ke provinsi induk (Papua / Papua Barat). Papua dan Papua Barat diuji ulang dengan dikeluarkan.
- **Inflasi:** data mentah per kota tanpa kolom provinsi. Pemetaan kota -> provinsi dibuat dari urutan kota di file BPS (daftar jumlah kota per provinsi ada di variabel `sizes` pada 01_build_dataset.py). **Periksa pemetaan ini sebelum publikasi.** Hanya 90 kota yang memiliki data lengkap 2020-2025 dipakai, agar perluasan cakupan IHK menjadi 150 kota pada 2024 tidak menimbulkan patahan. Kota Dili (Timor Leste) dibuang. Inflasi provinsi adalah rata-rata sederhana tanpa bobot; 6 provinsi hanya punya 1 kota (DKI Jakarta, DI Yogyakarta, Bengkulu, Gorontalo, Sulawesi Barat, Maluku Utara).
- **Upah:** format kolom berbeda antartahun. Yang dipakai selalu kolom total ("Jumlah"). 2025 memakai kolom Februari. Kalimantan Barat 2025 kosong di data mentah (Kaitz memakai 203 observasi).
- **Pasca-pandemi:** variabel `post` = 1 untuk 2022-2025 (dibuat di 02_analisis_ringkas.py). Titik pemisah alternatif 2023 diuji.

## Ringkasan hasil (lihat hasil/hasil_ringkas.xlsx)
- Two-way FE: inflasi (-0,048) dan ln UMP (1,887) tidak signifikan. FE tanpa efek tahun memberi ln UMP -4,888*** (semu, karena tren bersama).
- Eksploratif: Kaitz x pasca-2021 = 1,707*** (SE klaster 0,481; bootstrap per provinsi CI95 0,65-2,59), tahan terhadap uji tanpa 2020, titik pemisah 2023, tanpa Papua, dan tanpa DKI. Efek total Kaitz pasca-2021 = 3,53 (p=0,080).

## Catatan penting
- Pertanyaan penelitian 3 (Kaitz x pasca) dirumuskan setelah eksplorasi data: tulis sebagai analisis eksploratif.
- Kaitz berpotensi bias komposisi (upah rata-rata hanya dari yang masih bekerja).
- Tidak ada variabel kontrol (PDRB, TPAK, struktur sektor).
- Draf paper ada di Claude Doc "Draf Paper: Upah Minimum, Inflasi, dan Pengangguran Pasca-Pandemi" (dapat diunduh sebagai Word/PDF dari dokumennya). Sitasi dalam draf ditandai [verifikasi] dan harus dicek ke teks lengkap.
- Sumber data: Badan Pusat Statistik (BPS). Cantumkan tabel dan tanggal akses di bagian data pada paper.
