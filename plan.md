# Pencarian Foto Acara di Google Colab — Rencana Proyek

Versi 1.4 · 23 Desember 2026

## Pembaruan notebook utama

Notebook utama mendukung beberapa identitas sekaligus. Grid referensi menampilkan nomor setiap wajah, pilihan penggunaan, dan label identitas. Kemiripan menghasilkan usulan kelompok yang perlu dikonfirmasi pengguna. Identitas yang sama dihitung sekali per foto.

Hasil disalin ke folder kombinasi seperti `Wajah A`, `Wajah B`, dan `Wajah A + B`. Nama dan isi foto dipertahankan. Salinan dengan nama sama diperbolehkan oleh Drive. Notebook menunggu input dan konfirmasi grid dalam satu alur **Run all**. Notebook lanjutan tetap menyediakan alur lama satu identitas dan evaluasi.

## 1. Tujuan dan batasan

Notebook pribadi mencari foto seseorang dalam folder Google Drive menggunakan beberapa foto referensi. Pemrosesan berlangsung di runtime Colab. Pengguna mengunduh hasil asli yang telah dipilih tanpa mengunduh seluruh koleksi ke PC.

- Satu pengguna dan satu pencarian aktif per sesi. Sumber foto hanya dibaca. Hasil berupa salinan, daftar hasil, dan pratinjau untuk pemeriksaan.
- Prioritas adalah foto target tidak terlewat, disusul ketepatan hasil dan waktu pemrosesan. Foto meragukan harus terlihat untuk diperiksa.
- Versi pertama tidak mencakup layanan web, pengenalan otomatis semua peserta, video, atau perubahan foto sumber.
- Kode notebook boleh berada di GitHub publik tanpa lisensi sesuai pilihan pemilik. Bobot model dan foto tidak masuk repositori. Publikasi kode tidak memberikan hak atas bobot pihak lain.

## 2. Arsitektur pilihan

Gunakan notebook sebagai antarmuka, dengan modul Python yang dapat diuji terpisah. Colab menjalankan inferensi GPU bila tersedia. Google Drive menyimpan sumber, referensi, hasil, dan progres. Penyimpanan sementara runtime digunakan untuk membaca satu foto atau kelompok kecil foto pada satu waktu.

```text
Folder Drive → daftar berkas → antrean pemrosesan
                                   ↓
                        baca foto sementara
                                   ↓
                    deteksi wajah + landmark
                                   ↓
                    penyelarasan + embedding
                                   ↓
                  pencocokan dengan referensi
                                   ↓
                 catatan hasil + titik lanjut
                                   ↓
                  review → salin foto terpilih
```

Gunakan Google Drive API untuk daftar berkas dan pembacaan isi, dengan autentikasi akun pengguna melalui Colab. Simpan ID berkas dan metadata agar nama yang sama tidak tertukar. Uji akses folder bersama dan pintasan secara eksplisit. Mount Drive boleh menjadi pilihan tambahan untuk referensi dan keluaran, dengan pertimbangan kinerja dan perilaku runtime.

Tidak ada janji kecepatan tetap dari Drive ke Colab. Baca bertahap, batasi unduhan serentak, dan ulangi kegagalan sementara dengan jeda. Kuota API dan ketersediaan GPU diperiksa saat uji coba. File sementara dilepas setelah pemrosesan; foto asli tetap di Drive.

## 3. Pilihan model

| Tahap | Pilihan awal | Cara memastikan |
| --- | --- | --- |
| Deteksi | SCRFD-10G, resolusi tinggi | Uji wajah kecil dan foto kelompok pada beberapa ukuran |
| Pengenalan utama | AdaFace IR101 WebFace12M | Uji dengan praproses resmi dan data validasi yang sama |
| Pilihan lanjutan | CVLFace ViT-KP-RPE AdaFace WebFace4M | Verifikasi landmark dan kompatibilitas ekstensi sebelum dipakai |
| Cadangan | ArcFace IR101 WebFace4M | Dipakai sebagai pembanding tambahan bila bobot dan izin sesuai |

KP-RPE WebFace4M memerlukan ekstensi native pada jalur pemuatan yang diuji di Colab. Karena ekstensi tersebut memicu penghentian runtime, notebook utama menggunakan IR101. KP-RPE tetap tersedia sebagai pilihan lanjutan setelah kompatibilitasnya diuji.

Mode otomatis menggunakan IR101. Pemilihan berdasarkan akurasi memerlukan evaluasi berlabel. Catat revisi model dan hash detektor pada sesi.

Jalankan model dalam mode evaluasi tanpa pelatihan. Simpan identitas model, versi bobot dan praproses dalam setiap sesi. Uji pembalikan horizontal atau model kedua hanya bila meningkatkan hasil validasi dan biaya waktu dapat diterima.

## 4. Alur pengguna

1. Buka notebook di Colab, pilih runtime, lalu autentikasi akun Google yang memiliki akses ke folder.
2. Tempel tautan folder acara dan referensi pada form Colab. ID folder langsung juga diterima. Pilih apakah subfolder disertakan serta lokasi folder hasil dan sesi. Gunakan 3–5 foto referensi yang jelas dan bervariasi, dengan satu wajah target per foto.
3. Notebook menampilkan jumlah berkas dan estimasi berdasarkan sampel kecil. Pengguna memeriksa referensi yang terdeteksi sebelum pemindaian.
4. Jalankan pemindaian. Tampilkan jumlah selesai, gagal, tersisa, waktu berjalan, dan perkiraan waktu selesai.
5. Tinjau hasil yakin dan meragukan. Pengguna dapat menambah atau mengeluarkan foto dari pilihan tanpa mengubah sumber.
6. Salin foto asli yang dipilih ke folder output baru di Drive. Tampilkan tautan folder dan daftar berkas. Pengguna dapat mengunduh folder lewat Drive.
7. Jika sesi putus, buka notebook lagi dan lanjutkan sesi yang tersimpan.

Form menerima tautan folder Google Drive, termasuk tautan dengan parameter tambahan. Notebook mengambil ID, memeriksa jenis dan akses folder, lalu menampilkan nama folder untuk dikonfirmasi. Folder pribadi tidak ditulis permanen dalam kode. Lokasi hasil dan sesi dapat dipilih pengguna atau dibuat otomatis di lokasi yang ditentukan pengguna, di luar folder sumber. Saat melanjutkan sesi, pengguna memasukkan tautan folder sesi yang sudah ada.

Konfigurasi notebook memuat tautan acara, referensi, lokasi hasil dan sesi, pilihan subfolder, model, serta mode lanjut sesi. Modul menerima nilai tersebut sebagai parameter. Pilihan model otomatis menggunakan model yang telah lolos uji kompatibilitas dan evaluasi proyek.

## 5. Pemrosesan gambar

- Daftarkan foto berdasarkan tipe MIME dan dukungan dekoder. Mulai dengan JPEG, PNG, WebP dan HEIC bila dekoder tersedia. Catat format yang tidak didukung dan gambar rusak.
- Perhatikan orientasi EXIF. Batasi ukuran gambar yang didekode agar penggunaan memori terkendali. Jangan ubah berkas sumber.
- Deteksi pada resolusi yang diuji. Untuk gambar besar dengan wajah kecil, uji deteksi per bagian yang saling tumpang tindih dan gabungkan kotak ganda.
- Selaraskan wajah sesuai model. Simpan vektor hasil yang diperlukan untuk pencocokan serta ukuran wajah dan skor deteksi. Hindari menyimpan foto lengkap dalam catatan progres.
- Tolak referensi tanpa wajah atau dengan beberapa wajah sampai pengguna memilih target. Gabungkan beberapa referensi melalui perbandingan skor per referensi dan uji opsi rata-rata vektor ternormalisasi.
- Skor foto berasal dari kecocokan wajah terbaik terhadap referensi. Tetapkan ambang yakin dan ambang review dari validasi. Skor kemiripan bukan persentase probabilitas.
- Kegagalan deteksi atau kualitas buruk dicatat terpisah. Sediakan pemindaian ulang beresolusi lebih tinggi untuk kasus sulit. Foto tanpa deteksi tetap dapat terlewat.
- Kelompokkan hasil menjadi yakin, perlu review, dan tidak cocok. Sediakan daftar terpisah untuk foto tanpa wajah terdeteksi dan gagal diproses agar pengguna dapat memeriksa atau mengulangnya.

## 6. Progres dan pemulihan

Gunakan folder sesi terpisah di Drive, di luar folder sumber. Setiap sesi mempunyai ID unik dan manifest berisi ID foto, versi atau waktu perubahan, status, skor, kotak wajah bila diperlukan, dan alasan kegagalan. Simpan titik lanjut berkala secara bertahap agar runtime yang hilang tidak menghapus semua progres.

Status meliputi menunggu, selesai, gagal sementara, gagal permanen, dan perlu review. Pada pemulihan, cocokkan identitas berkas dan konfigurasi model. Proses ulang berkas yang berubah atau belum selesai. Simpan hasil per bagian dan baca hanya bagian yang lengkap untuk menghindari catatan setengah tertulis. Jangan mengandalkan SQLite yang ditulis langsung pada mount Drive.

Pisahkan status pemindaian dari penyalinan hasil. Penyalinan memakai ID sumber dan mencatat ID tujuan supaya pengulangan tidak membuat duplikat. Jika status salinan tidak pasti akibat putus, periksa tujuan sebelum mencoba lagi. Nama bentrok diberi akhiran unik. Jangan menghapus atau menimpa sumber.

## 7. Privasi dan lisensi

- Gunakan hanya koleksi yang boleh diproses dan referensi dengan persetujuan orang terkait. Wajah dan embedding dapat termasuk data biometrik. Batasi akses folder sesi dan tetapkan kapan data perlu dihapus oleh pemilik.
- Simpan data sesi di Drive pribadi, bukan dalam notebook publik. Jangan tampilkan foto, token, atau embedding pada keluaran notebook yang dibagikan. Bersihkan keluaran sebelum mengunggah notebook.
- Periksa ketentuan setiap bobot dan dataset sebelum pemakaian. CVLFace memiliki lisensi kode MIT; ketentuan bobot dapat berbeda. AdaFace menyebut penggunaan riset nonkomersial dan lisensi tersendiri untuk penggunaan komersial. InsightFace membatasi bobot publiknya untuk riset akademik nonkomersial. Penggunaan pribadi tidak otomatis memenuhi ketentuan tersebut.
- Unduh bobot dari sumber resmi saat diperlukan jika penggunaannya diizinkan. Jangan bundel bobot, foto, hasil, atau data biometrik ke GitHub. Bila ketentuan tidak mencakup penggunaan yang direncanakan, pilih bobot dengan izin yang sesuai sebelum menjalankan pemrosesan.
- Tanpa lisensi kode sendiri, hak penggunaan ulang oleh pihak lain tidak diberikan secara otomatis. Tetap patuhi lisensi komponen pihak ketiga yang disertakan.

## 8. Pengujian dan kriteria penerimaan

Siapkan 200–500 foto yang mewakili acara, mencakup target, bukan target, foto kelompok, wajah kecil, buram, dan sudut sulit. Pemilik memberi label manual. Pisahkan data kalibrasi dan evaluasi, termasuk referensi yang tidak berasal dari foto evaluasi.

Ukur presisi, recall, jumlah salah cocok, jumlah target terlewat, tingkat kegagalan deteksi, waktu, dan data yang ditransfer. Bandingkan model pada daftar foto dan pembagian data yang sama. Laporkan jumlah sampel dan keterbatasan hasil. Gunakan ambang berdasarkan data kalibrasi, lalu ukur sekali pada evaluasi terpisah.

Target awal presisi minimal 99% untuk kategori yakin, dengan recall setinggi mungkin. Ini sasaran pengujian, bukan jaminan. Bila sampel tidak cukup atau target gagal, pindahkan hasil yang belum memenuhi kriteria ke review dan laporkan hasil sebenarnya.

Lakukan evaluasi awal pada sampel kecil segera setelah pencocokan satu foto berjalan. Gunakan hasilnya untuk memilih model dan resolusi sebelum membangun pemindaian penuh. Pada evaluasi akhir, laporkan jumlah positif dan negatif, jumlah hasil tiap kategori, interval kepercayaan presisi, recall sebelum dan sesudah review, serta kesalahan deteksi. Sampel kecil dapat menghasilkan interval yang lebar meski tidak ditemukan kesalahan.

Uji juga folder kosong, nama ganda, foto rusak, akses ditolak, kuota, runtime putus, berkas berubah, penyalinan terputus, dan GPU tidak tersedia. Pastikan sumber tidak berubah dan hasil tidak terduplikasi. Ukur pemindaian sampel sebelum memperkirakan waktu koleksi besar.

## 9. Struktur proyek usulan

```text
project/
  notebooks/pencarian_foto.ipynb
  src/pencarian_foto/
    drive.py          # daftar, baca, dan salin berkas
    images.py         # dekode dan orientasi
    detection.py      # deteksi dan landmark
    recognition.py    # penyelarasan dan embedding
    matching.py       # skor dan kategori
    session.py        # manifest dan pemulihan
    review.py         # tampilan dan pilihan
  tests/              # uji tanpa foto pribadi
  requirements.txt    # versi dependensi yang telah diuji
  README.md           # cara penggunaan dan batasan
  .gitignore          # keluaran dan data pribadi
```

Notebook mengatur langkah dan menampilkan hasil. Modul memuat logika agar pengujian dapat dilakukan tanpa menjalankan seluruh notebook. Pilih versi dependensi setelah uji kompatibilitas Colab dan model; catat versi runtime dan GPU pada laporan.

## 10. Sumber rujukan

- [CVLFace dan tabel benchmark](https://github.com/mk-minchul/CVLface)
- [AdaFace dan ketentuan penggunaan](https://github.com/mk-minchul/AdaFace)
- [InsightFace Model Zoo](https://github.com/deepinsight/insightface/blob/master/model_zoo/README.md)
- [Unduhan Google Drive API](https://developers.google.com/workspace/drive/api/guides/manage-downloads)
- [Kuota Google Drive API](https://developers.google.com/workspace/drive/api/guides/quotas)
- [FAQ Google Colab](https://research.google.com/colaboratory/faq.html)

## 11. Urutan pelaksanaan

Mulai dari uji kompatibilitas model dan izin penggunaan. Lanjutkan akses Drive dan pemrosesan satu foto, lalu evaluasi awal pada sampel kecil. Bangun pemrosesan bertahap dan pemulihan setelah model layak digunakan. Setelah review dan penyalinan berjalan, lakukan kalibrasi serta evaluasi akhir pada foto acara. Versi pertama selesai ketika alur dapat dijalankan dari notebook baru, sumber tetap utuh, hasil dapat ditinjau, dan laporan akurasi tersedia.
