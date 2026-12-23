# Pencarian Foto Acara di Google Colab — Daftar Pekerjaan

Mengacu pada `plan.md` versi 1.4. Status awal 23 Desember 2026.

Legenda `[ ]` belum, `[~]` implementasi tersedia dan perlu verifikasi runtime, `[x]` selesai secara lokal, `[!]` membutuhkan pemilik. Tandai tugas saat mulai dan selesai. Tugas pemilik tetap terbuka sampai hasilnya diberikan.

## M0 · Persiapan dan kelayakan

- [x] M0.1 Buat struktur notebook, modul Python, uji, README, dan aturan pengecualian data pribadi dari Git.
- [!] M0.2 Periksa ketentuan kode dan bobot SCRFD, CVLFace, serta model pembanding. Catat sumber, versi, dan izin penggunaan masing-masing.
- [!] M0.3 Uji pemasangan dependensi pada runtime Colab baru. Catat versi Python, PyTorch, CUDA, dan GPU yang benar-benar digunakan.
- [~] M0.4 Periksa masukan resmi KP-RPE WebFace4M, format landmark, normalisasi, dan pemuatan bobot WebFace4M. Uji inferensi pada contoh yang boleh dipakai.
- [~] M0.5 Uji AdaFace IR101 WebFace12M sebagai cadangan. Catat keputusan model dan hambatan integrasi.

**Kriteria selesai** Model yang diizinkan dapat memproses satu contoh dengan praproses yang sesuai. Bila izin atau bobot belum tersedia, tandai hambatan sebelum melanjutkan pemakaian model tersebut.

## M1 · Akses Google Drive

- [x] M1.1 Buat form Colab untuk tautan folder acara dan referensi, lokasi hasil dan sesi, pilihan subfolder, serta mode lanjut sesi. Terima ID langsung dan tautan dengan parameter tambahan. Jangan tanam ID pribadi dalam kode.
- [!] M1.2 Hubungkan autentikasi Colab dengan akun pengguna dan tampilkan hasil pemeriksaan akses folder.
- [~] M1.3 Daftarkan seluruh halaman hasil API, termasuk folder bersama dan penanganan pintasan yang didukung. Hindari pengulangan ID.
- [~] M1.4 Baca isi foto bertahap ke memori atau ruang sementara. Batasi jumlah pembacaan serentak dan ulangi kegagalan sementara dengan jeda.
- [~] M1.5 Uji folder kosong, nama sama, akses ditolak, kuota, dan foto yang berubah. Catat berkas yang tidak dapat dibaca.
- [~] M1.6 Tampilkan nama dan jenis folder setelah pemeriksaan akses. Sediakan pembuatan folder hasil dan sesi di lokasi pilihan pengguna di luar sumber, serta input tautan sesi lama untuk pemulihan.

**Kriteria selesai** Daftar berkas lengkap pada folder uji dan satu foto dapat dibaca tanpa mengubah sumber.

## M2 · Deteksi dan pengenalan

- [~] M2.1 Tambahkan dekode JPEG, PNG, WebP dan uji dukungan HEIC. Tangani orientasi EXIF, gambar rusak, dan batas memori.
- [~] M2.2 Integrasikan SCRFD-10G dan uji beberapa resolusi deteksi pada foto kelompok.
- [~] M2.3 Uji deteksi per bagian untuk foto besar. Kembalikan koordinat ke gambar asli dan gabungkan deteksi ganda.
- [~] M2.4 Integrasikan penyelarasan dan KP-RPE sesuai implementasi resmi. Pastikan landmark dan urutan warna benar.
- [~] M2.5 Integrasikan IR101 sebagai pembanding dan pastikan hasil deterministik dalam mode evaluasi.
- [~] M2.6 Validasi 3–5 referensi, tampilkan wajah untuk dipilih bila ada lebih dari satu, lalu hitung skor kemiripan.
- [~] M2.7 Uji penggabungan referensi, ambang yakin dan review, serta penanganan foto tanpa deteksi.
- [!] M2.8 Lakukan evaluasi awal pada sampel kecil yang diizinkan. Bandingkan model dan resolusi sebelum membangun pemindaian penuh. Tetapkan pilihan model otomatis dari hasil yang telah tervalidasi.

**Kriteria selesai** Satu foto menghasilkan kotak wajah dan skor yang dapat diperiksa. Uji mencakup orientasi, beberapa wajah, dan kegagalan deteksi.

## M3 · Pemindaian dan pemulihan

- [~] M3.1 Bangun antrean foto dengan status, versi berkas, konfigurasi model, dan alasan kegagalan.
- [~] M3.2 Tampilkan progres, kecepatan aktual, estimasi waktu, serta jumlah kegagalan.
- [~] M3.3 Simpan hasil dalam bagian kecil ke folder sesi terpisah di Drive. Validasi kelengkapan setiap bagian saat dibaca.
- [~] M3.4 Lanjutkan sesi setelah runtime baru. Proses ulang berkas berubah dan pekerjaan yang belum selesai.
- [~] M3.5 Uji putus saat menulis progres dan saat membaca foto. Pastikan hasil lengkap tetap dapat digunakan.

**Kriteria selesai** Pemindaian yang terputus dapat dilanjutkan tanpa memproses ulang semua foto yang tidak berubah.

## M4 · Review dan hasil

- [~] M4.1 Buat pratinjau kategori yakin dan meragukan beserta skor dan kotak wajah.
- [~] M4.2 Sediakan pilihan manual untuk menambah atau mengeluarkan foto. Simpan keputusan pada sesi.
- [~] M4.3 Salin berkas asli terpilih ke folder output baru. Pertahankan kualitas asli dan tangani nama yang sama.
- [~] M4.4 Catat ID sumber dan tujuan. Periksa hasil yang sudah disalin sebelum mengulang pekerjaan yang terputus.
- [~] M4.5 Tampilkan tautan folder output dan ringkasan berhasil, dilewati, serta gagal.
- [~] M4.6 Sediakan daftar terpisah untuk foto tanpa wajah terdeteksi dan foto gagal diproses, dengan pilihan pemeriksaan atau pemindaian ulang.

**Kriteria selesai** Foto sumber tidak berubah dan pengulangan tidak membuat salinan ganda pada uji pemutusan.

## M5 · Kalibrasi dan evaluasi

- [!] M5.1 Pemilik menyediakan foto acara yang boleh diproses, referensi terpisah, dan label manual target atau bukan target untuk 200–500 foto.
- [~] M5.2 Bagi data menjadi kalibrasi dan evaluasi. Hindari foto duplikat atau hampir identik pada kedua bagian.
- [~] M5.3 Bandingkan model, resolusi, dan deteksi per bagian pada data yang sama. Catat waktu, transfer data, dan kegagalan deteksi.
- [~] M5.4 Pilih ambang dari data kalibrasi dengan sasaran awal presisi 99% untuk kategori yakin. Ukur recall dan jumlah foto terlewat.
- [~] M5.5 Ukur hasil pada data evaluasi terpisah. Laporkan jumlah sampel, salah cocok, terlewat, dan keterbatasan statistik.
- [~] M5.6 Uji pembalikan horizontal atau model kedua bila perlu. Pertahankan hanya bila hasil evaluasi mendukung manfaatnya.
- [!] M5.7 Pemilik meninjau contoh kesalahan dan menyetujui ambang akhir atau kebutuhan pengujian tambahan.
- [~] M5.8 Laporkan jumlah positif dan negatif, jumlah hasil tiap kategori, interval kepercayaan presisi, serta recall sebelum dan sesudah review.

**Kriteria selesai** Laporan memuat presisi, recall, kesalahan, waktu, dan konfigurasi. Bila bukti belum cukup untuk sasaran presisi, nyatakan demikian dan arahkan hasil ke review.

## M6 · Penyelesaian notebook

- [~] M6.1 Susun sel berurutan untuk persiapan, akses, referensi, scan, pemulihan, review, dan ekspor.
- [~] M6.2 Uji runtime bersih, GPU tidak tersedia, serta batas memori. Tampilkan pilihan melanjutkan dengan CPU bila layak.
- [~] M6.3 Jalankan uji otomatis modul memakai data sintetis atau contoh yang diizinkan. Uji sumber tidak berubah dan hasil tidak ganda.
- [!] M6.4 Kunci versi dependensi yang telah diuji dan dokumentasikan cara mengganti versi model.
- [~] M6.5 Tulis README bahasa Indonesia untuk penggunaan, batas akurasi, privasi, dan ketentuan model.
- [~] M6.6 Periksa notebook tanpa keluaran foto, token, atau data biometrik sebelum publikasi. Pastikan bobot dan data sesi tidak ikut masuk.
- [!] M6.7 Pemilik mencoba alur pada akun dan folder uji sendiri, lalu memutuskan publikasi repositori.
- [~] M6.8 Sediakan form dan kontrol yang jelas untuk memulai pemindaian, melanjutkan sesi, dan menyalin hasil. Teruskan konfigurasi form ke modul sebagai parameter.

**Kriteria selesai** Notebook dapat dijalankan dari runtime baru, hasil dapat diperiksa dan diunduh, serta petunjuk dan batas penggunaan tersedia.

## M7 · Notebook banyak identitas

- [x] Tampilkan grid wajah bernomor dengan pilihan satu, beberapa, atau semua.
- [x] Usulkan kelompok identitas dan izinkan pengguna menyamakan label wajah orang yang sama.
- [x] Hitung setiap identitas sekali per foto dan kelompokkan hasil berdasarkan kombinasi.
- [x] Pertahankan nama serta isi berkas salinan, termasuk nama ganda.
- [x] Satukan alur utama dengan jeda input dan konfirmasi grid.
- [x] Uji pengelompokan dan penyalinan dengan Drive serta model tiruan secara lokal.
- [!] Verifikasi grid interaktif, pemuatan model, dan penyalinan pada Colab dan Drive nyata.

## M8 · Perbaikan pemuatan model

- [x] Gunakan IR101 sebagai model bawaan notebook utama dan mode otomatis.
- [x] Ubah penghentian dari pemuatan model menjadi pesan kegagalan yang dapat ditangani.
- [x] Uji penanganan penghentian model secara lokal.
- [!] Verifikasi inferensi IR101 dan alur grid di runtime Colab baru.

## Catatan pelaksanaan

Implementasi notebook dan modul tersedia. Uji lokal mencakup logika pencocokan, tautan, pagination Drive tiruan, checkpoint, pemulihan, penyalinan tiruan, evaluasi, serta kompilasi sel notebook. Pengujian model, dekoder, autentikasi Drive, GPU, dan runtime Colab nyata masih menunggu pemilik. Dependensi belum dikunci ke versi runtime yang telah diuji. Model utama sementara menggunakan WebFace4M. Pilihan model, resolusi, dan ambang masih memerlukan validasi. Catat hasil nyata serta kendala izin di sini setelah pengujian Colab.
