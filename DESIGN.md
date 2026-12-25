# DESIGN.md — Kana & Kosakata Trainer

Arah visual yang disepakati (sesi grill 24 Des 2026). Dipakai sebagai acuan build dan filter `unslop` / `antislop-ui`.

## Direction
- **Produk**: alat latihan harian satu orang untuk membaca & menulis kana dan kosakata JLPT N5, offline, satu file.
- **Karakter**: tekun, tenang, sedikit hangat.
- **Dunia**: buku latihan menulis anak SD Jepang (練習帳) — kertas berkotak dengan garis bantu silang, tinta sumi, pena merah guru.
- **Momen**: (1) kotak menulis = kertas latihan sungguhan; (2) grid penguasaan kana di Statistik.
- **Signature**: koreksi pena merah guru — ○ (hanamaru) untuk benar, coretan/label merah tepat di goresan yang menyimpang. Merah (shu) HANYA untuk koreksi.

## Token
| Peran | Nilai |
|---|---|
| Latar halaman | `#f7f4ee` |
| Kartu / kertas | `#fdfbf7` |
| Permukaan naik (input, baris aktif) | `#efe9df` |
| Garis rambut | `rgba(31,27,22,.08)` |
| Teks utama / sekunder / redup | `#1f1b16` / `#5e554a` / `#7b7266` |
| Tinta sumi (tombol utama, aksen UI) | `#1f1b16` |
| Shu — pena guru (koreksi saja) | `#c8402a` |
| Positif (teks status, redup) | `#3f7a4a` |
| Garis bantu kotak menulis | `#d9cfbf` putus-putus |
| Penguasaan: belum / belajar / kokoh | `#e7e1d6` / `#ecd9a0` / `#b9d3b0` |

- **Font kana/kanji**: Klee One (教科書体 — bentuk sesuai tulisan tangan; Mincho/Gothic dilarang untuk kana latihan karena bentuk き さ り ふ berbeda dari tulisan tangan).
- **Font UI**: Instrument Sans 400/500/600. Judul 500–600, tanpa uppercase-tracking, tanpa italic.
- `lang="id"` di root, `lang="ja"` di setiap elemen teks Jepang; `line-break: strict`.
- **Spasi**: skala 4px. **Radius**: kontrol 8, kartu 12, panel 16. Bukan pill di mana-mana.
- **Motion**: satu kurva `cubic-bezier(0.22,1,0.36,1)`, 120–180 ms untuk hover/press (warna saja). Animasi hanya yang menjelaskan: demo urutan goresan, gambar hanamaru saat benar.
- **Copy**: tanpa emoji, tanpa tanda seru, label tanpa titik. Ikon garis inline seadanya (undo, hapus, putar).
- Grid di kotak menulis sengaja ada: motif identitas kertas latihan, bukan dekorasi.
