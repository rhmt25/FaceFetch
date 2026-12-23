# Pencarian Foto Acara

Gunakan notebook utama `notebooks/pencarian_foto.ipynb` di Google Colab. Notebook lanjutan tersedia untuk pengaturan teknis dan evaluasi.

Notebook utama memakai AdaFace IR101 secara bawaan. KP-RPE tersedia di notebook lanjutan dan dapat memerlukan ekstensi native serta restart runtime. Jika notebook lama gagal saat memuat KP-RPE, unggah notebook utama terbaru dan mulai sesi baru.

## Cara menggunakan

1. Buka notebook utama melalui **File → Upload notebook** di Colab. Pilih GPU bila tersedia.
2. Di form paling atas, isi `link_foto_acara` dengan tautan folder foto acara dan `link_foto_referensi` dengan tautan folder berisi foto referensi.
3. Baca ketentuan model di notebook. Centang `izin_model` bila penggunaannya diizinkan. `link_sesi_lama` hanya diisi jika ingin melanjutkan sesi.
4. Pilih **Runtime → Run all** dan autentikasi akun Google. Notebook menunggu pilihan pada grid wajah.
5. Setiap wajah memiliki nomor. Centang satu, beberapa, atau semua wajah. Pilih identitas yang sama untuk wajah orang yang sama, lalu tekan **Gunakan wajah terpilih**. Kelompok yang disarankan perlu diperiksa.
6. Simpan tautan sesi yang ditampilkan. Setelah pemindaian, periksa identitas pada foto hasil. Tekan **Simpan dan salin ke Drive** pada halaman terakhir atau **Terima semua dan salin ke Drive**.

Hasil dibuat di My Drive dalam folder per kombinasi, misalnya `Wajah A`, `Wajah B`, dan `Wajah A + B`. Satu identitas dihitung sekali pada setiap foto. Nama dan isi berkas salinan dipertahankan. Google Drive mengizinkan nama berkas yang sama dalam satu folder.

Foto dengan skor di bawah batas pencarian dapat terlewat. Grid hasil menampilkan kandidat dan foto dengan skor mendekati batas. Hasil identitas perlu diperiksa karena pencocokan otomatis dapat keliru.

Untuk melanjutkan setelah runtime terputus, isi `link_sesi_lama` dan jalankan kembali dari awal. Pengaturan teknis memakai nilai bawaan.

## Notebook lanjutan

`notebooks/pencarian_foto_lanjutan.ipynb` menyediakan lokasi hasil khusus, pilihan model, pemindaian ulang, dan evaluasi. Untuk evaluasi, aktifkan `CREATE_LABEL_TEMPLATE` setelah pemindaian. Isi CSV dengan `label` 1 atau 0 dan `split` `calibration` atau `evaluation`. Pisahkan kelompok foto hampir identik ke bagian yang sama. Simpan CSV di Drive dan masukkan tautannya pada `LABELS_CSV_URL`.

Ambang bawaan bersifat sementara. Kategori yakin diaktifkan bila batas bawah interval kepercayaan presisi evaluasi mencapai 99%. Skor kemiripan bukan probabilitas. Perbandingan kandidat memakai label kalibrasi. Akurasi pada acara lain tetap perlu diperiksa.

## Privasi dan izin

Gunakan foto yang boleh diproses dan referensi dengan persetujuan orang terkait. Folder sesi berisi ID, nama, skor, koordinat, serta konfigurasi. Vektor wajah tidak disimpan. Batasi akses folder sesi dan hapus data sesuai kebutuhan. Bersihkan keluaran notebook sebelum membagikannya.

Ketentuan kode dan bobot dapat berbeda. Lihat [catatan model](MODEL_NOTES.md). Penggunaan pribadi tidak otomatis memberi izin atas bobot. Repositori ini tidak menyertakan bobot atau foto.

## Pengembangan

Modul berada di `src/pencarian_foto`. Setelah mengubah modul atau dependensi, jalankan `python tools/build_notebook.py` untuk membangun ulang kedua notebook.

Untuk menjalankan uji lokal, atur `PYTHONPATH` ke `src`, lalu jalankan `python -m unittest discover -s tests -v`. Uji lokal memakai Drive dan model tiruan. Integrasi Colab, akses Drive nyata, izin bobot, serta akurasi pada foto acara masih perlu diverifikasi.
