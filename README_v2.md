# Paper pengangguran - versi 2 (panel 2015-2025)

## Cara menjalankan
    pip install -r requirements.txt
    jupyter notebook   # buka notebook/01_build_dataset.ipynb, Run All      # -> data_olahan/panel_tahunan.csv, audit_kelengkapan.csv, pemetaan_kota_provinsi.csv
    buka notebook/02_analisis.ipynb, Run All       # -> hasil/hasil_v2.xlsx, hasil/fig_event_study.png (bootstrap 499x)

## Perubahan penting dari v1
1. **Perbaikan kolom upah.** v1 membaca "kolom terakhir" sebagai upah Februari. Untuk 2020, 2021, 2022, dan 2024 kolom
   terakhir adalah Jumlah AGUSTUS; hanya 2023 dan 2025 yang benar-benar Februari. v2 membaca kolom dari header
   (Jumlah ke-1 = Februari, ke-2 = Agustus). Selisih Kaitz lama vs baru per provinsi sampai +-20%.
2. Periode diperluas ke 2015-2025; variabel baru: PDRB per kapita (laju), RLS, proporsi pekerja informal (2018+), TPAK (2021+).
3. Inflasi memakai 82 kota yang konsisten 2015-2025 (tanpa Dili). 9 provinsi hanya punya 1 kota.
   Pemetaan kota -> provinsi sudah diperiksa nama kotanya (lihat pemetaan_kota_provinsi.csv).

## Kekosongan data (perlu diisi dari BPS/sumber lain)
- UMP 2017 (semua provinsi) dan UMP 2016 untuk Jawa Tengah, DI Yogyakarta, Jawa Timur ("-" di tabel BPS).
- Upah rata-rata Februari 2015 (file tidak ada) dan Kalimantan Barat Februari 2025 (kosong di BPS).
- TPAK 2015-2020 (hanya 2021-2025). TPAK belum dipakai sebagai kontrol.
- "pdrb_pk" adalah laju PDRB PER KAPITA, bukan laju PDRB total; tulis begitu di paper.
- Papua dan Papua Barat: sejak 2024 wilayahnya menyusut karena pemekaran (kolom papua_break). Selalu sertakan uji tanpa Papua.

## Uji tambahan
    buka notebook/03_kaitz_upah_lag.ipynb, Run All         # Kaitz dengan upah Februari tahun sebelumnya (cek efek komposisi upah)
