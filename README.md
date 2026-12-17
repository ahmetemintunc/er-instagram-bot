# er-instagram-bot
@explorersroadmap için otomatik Reels paylaşımı: her gün 12:00 ve 18:30 (İstanbul).

- `queue.json`: sıra. Yalnızca `"onay": true` olan videolar paylaşılır. Onayı yalnızca Ahmet verir.
- `videos/`: paylaşılacak videolar (herkese açık yayınlanır).
- `muzik/klasik.py`: sessiz videolara, her birine ayrı olacak şekilde klasik eser gömer.

## Uygulamadaki "Bota uygulat"
`oto/plan` dokümanını bir JSON dosyasına yaz, `python apply_plan.py <dosya>` çalıştır, `queue.json`'u push et, sonra `oto/durum` yaz.
cron-job.org 5 dakikada bir workflow_dispatch (dry_run=false) çağırır, GitHub schedule yedektir; gecikirse paylaşım en fazla 4 saat sonrasına kadar yapılır.

## Yayın planından yeni video ekleme
1. "Explorer's Roadmap Yayın Planı" uygulamasındaki `uretim` kayıtlarını `queue.json` ve Instagram'daki paylaşılmış reel'lerle karşılaştır.
2. Tarihi geçmiş, hatalı veya daha önce paylaşılmış olanları ele.
3. Videoyu `videos/` içine koy, `queue.json` sonuna `{"dosya","aciklama","onay":false}` ekle.
4. `python muzik/klasik.py` çalıştır.
5. Listeyi Ahmet'e göster; onayladıklarında `"onay": true` yap ve push et.

Denemek için: Actions > Instagram paylasim > Run workflow (dry_run açık).
