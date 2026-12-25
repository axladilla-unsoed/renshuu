# Renshū 練習

Buku latihan membaca dan menulis aksara Jepang (hiragana, katakana) serta kosakata JLPT N5, dalam Bahasa Indonesia.

**Coba langsung:** https://axladilla-unsoed.github.io/renshuu/

Satu halaman web tanpa akun dan tanpa jadwal wajib. Bisa dipasang di layar utama HP atau tablet dan dipakai offline. Progress tersimpan di peramban.

## Fitur

- **Menulis kana berlevel.** Lima level panduan, dari menjiplak dengan nomor dan arah goresan sampai menulis kata tanpa contoh. Setiap goresan diperiksa urutan, arah, dan bentuknya, dan goresan yang salah ditunjukkan langsung.
- **Kuis kana.** Kana ke romaji atau sebaliknya, dengan pengecoh dari huruf yang mirip (ぬ/め, シ/ツ, dan lainnya).
- **Flashcard** dengan pengulangan berjarak (sistem Leitner).
- **Kuis kosakata N5.** 674 kata, bentuk sopan dan kasual, arti Inggris asli, dan kalimat contoh.
- **Statistik** penguasaan membaca dan menulis per kana.
- Cadangan progress ke file JSON dan pemulihannya.

## Menjalankan sendiri

Aplikasi jadi ada di `docs/`: buka `docs/index.html` di peramban, atau sajikan folder itu dengan server web statis apa pun.

Membangun ulang dari sumber (Python 3, tanpa dependency):

```
python3 tools/build_data.py
```

Hasilnya `index.html` dan folder `dist/`. Sumber tampilan dan logika ada di `src/`, data kosakata di `data/`, terjemahan arti di `tools/translations/`, arah visual di `DESIGN.md`.

### Sinkron antar perangkat (opsional)

`server/sync_server.py` adalah server sinkron kecil (Python stdlib). Sajikan `dist/` dan teruskan `/api/*` ke server ini di domain yang sama, sebaiknya di balik autentikasi seperti basic auth di reverse proxy. Aplikasi mendeteksi server itu sendiri dan menampilkan menu sinkron bila tersedia. Contoh unit systemd ada di `server/renshuu-sync.service`, dan tesnya di `server/test_sync_server.py`.

## Sumber data dan lisensi

- Urutan dan bentuk goresan: [KanjiVG](https://kanjivg.tagaini.net/) oleh Ulrich Apel, CC BY-SA 3.0
- Kosakata, arti Inggris, dan kalimat contoh: [OpenJLPT](https://github.com/evanclan/OpenJLPT) (CC BY-SA 4.0), bersumber dari JMdict/EDICT (EDRDG, CC BY-SA 4.0) dan Tatoeba (CC BY 2.0 FR). Sebagian kalimat contoh dan romaji dibuat AI dan diberi label
- Font: Klee One dan Instrument Sans (SIL Open Font License)

Kode berlisensi MIT. Data di atas tetap mengikuti lisensi masing-masing. Rincian ada di [LICENSE](LICENSE).
