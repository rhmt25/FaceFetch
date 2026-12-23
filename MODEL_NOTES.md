# Catatan model

| Komponen | Sumber | Ketentuan yang perlu diperiksa |
|---|---|---|
| SCRFD-10G | [InsightFace buffalo_l v0.7](https://github.com/deepinsight/insightface/releases/tag/v0.7) | [Dokumentasi InsightFace](https://github.com/deepinsight/insightface/blob/master/python-package/README.md#license) menyebut bobot pralatih untuk riset nonkomersial. Hubungi pemilik untuk izin penggunaan lain. |
| KP-RPE | [CVLFace WebFace4M](https://huggingface.co/minchul/cvlface_adaface_vit_base_kprpe_webface4m) | [Kode CVLFace](https://github.com/mk-minchul/CVLface/blob/main/LICENSE) memakai MIT. Kartu model meminta kepatuhan pada lisensi dataset pelatihan. Verifikasi ketentuan bobot untuk penggunaan Anda. |
| AdaFace IR101 | [CVLFace WebFace12M](https://huggingface.co/minchul/cvlface_adaface_ir101_webface12m) | Periksa ketentuan bobot dan [ketentuan AdaFace](https://github.com/mk-minchul/AdaFace#license). AdaFace menyebut riset nonkomersial dan lisensi tersendiri untuk penggunaan komersial. |

Notebook utama memakai IR101 secara bawaan. KP-RPE tersedia pada notebook lanjutan dan dapat memerlukan ekstensi C++/CUDA serta restart runtime.

Notebook meminta persetujuan sebelum mengunduh dan memakai model. Pemilik perlu memeriksa tujuan penggunaan dan hak atas foto. Persetujuan di form tidak memberikan lisensi pihak ketiga.

Saat runtime berjalan, manifest mencatat revisi repositori model dan SHA-256 berkas detektor. Revisi model dipakai kembali saat melanjutkan sesi. Implementasi KP-RPE memakai landmark SCRFD yang ditransformasikan ke ruang gambar selaras dan dinormalisasi. Kecocokan dengan masukan model masih perlu diuji pada runtime Colab.
