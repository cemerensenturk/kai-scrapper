Proje Tanımı

Bu proje, verilen bir web sayfasının ana içeriğini otomatik olarak çıkaran, temizleyen ve yapısal bir dokümana dönüştüren bir içerik extraction aracıdır. Çıkarılan içerik Markdown formatında hazırlanır ve PDF olarak export edilebilir.

Tool’un temel amacı web sayfalarındaki ana metni header, footer, navigation gibi gürültülerden arındırarak okunabilir ve düzenli bir doküman üretmektir.

Proje Kapsamı
Tool aşağıdaki işlemleri gerçekleştirir:
-URL üzerinden web sayfasını indirir
-Ana içeriği tespit eder
-Gereksiz HTML bloklarını temizler
-Metni yapısal bloklara ayırır (başlık, paragraf, liste)
-Markdown dokümanı oluşturur
-PDF çıktısı üretir


Çalışma Akışı
-Kullanıcı URL girer
-Sayfa içeriği indirilir
-Hybrid extraction pipeline çalışır (Readability + semantic container + fallback)
-Ana içerik tespit edilir ve gürültü blokları temizlenir
-HTML yapı parse edilir
-Metin normalize edilir ve tekrarlar azaltılır
-Yapısal bloklar oluşturulur (başlık / paragraf / liste)
-Markdown dokümanı üretilir
-PDF export edilir


Proje Dosya Yapısı
-app.py
Uygulamanın giriş noktasıdır. Streamlit tabanlı kullanıcı arayüzünü oluşturur ve extraction, preview ve PDF export akışını yönetir.

crawler.py
crawler.py modülü verilen başlangıç URL’den aynı domain içindeki sayfaları belirli bir derinlik ve sayfa limiti ile gezer. Her sayfa için mevcut extraction pipeline çalıştırılır ve sonuçlar birleşik markdown olarak döndürülür.

-scraper.py
Web sayfasını indirir ve ana içeriği çıkarır. Readability algoritmasını kullanarak sayfanın ana metin bölümünü belirler ve fallback mekanizması ile alternatif extraction sağlar.

-structure_engine.py
Extraction sonrası elde edilen HTML içeriği parse ederek yapısal bloklara ayırır. Başlık, paragraf ve liste elemanlarını tespit eder, duplicate içerikleri filtreler ve Markdown üretimi için uygun formatta veri döndürür.
Bu modül içerik kalitesini belirleyen en kritik bileşendir.

-markdown_generator.py
Yapısal blokları Markdown dokümanına dönüştürür. Başlık hiyerarşisini ve paragraf düzenini koruyarak düzenli bir çıktı üretir.

-pdf_generator.py
Markdown içeriğini PDF formatına çevirir ve indirilebilir dosya üretir.


Kullanılan Teknolojiler
-Streamlit
Python ile hızlı şekilde web arayüzü oluşturmayı sağlayan lightweight UI framework’tür. Tool’un kullanıcı arayüzü ve etkileşim katmanı bu teknoloji ile oluşturulmuştur.

-BeautifulSoup
HTML parse etmek ve DOM yapısı üzerinde işlem yapmak için kullanılan bir kütüphanedir. Sayfa içeriğinden metin ve link çıkarmak için kullanılır.

-Readability
Web sayfasının ana içeriğini otomatik olarak tespit eden algoritmadır. Header, footer ve navigation gibi gürültüleri ayıklamak için kullanılır.

-Markdown tabanlı doküman üretimi
Metni yapısal ve hafif bir formatta temsil etmek için kullanılan doküman formatıdır. PDF üretiminden önce içerik bu formatta hazırlanır.

-Collections deque 
Crawler algoritmasında BFS traversal için kullanılmıştır

-urllib.parse 
URL normalizasyonu ve domain kontrolü için kullanılmıştır


Mevcut Durum
Tool şu anda Minimum Viable Product seviyesindedir ve aşağıdaki özellikler stabil olarak çalışmaktadır:
-Web sayfası extraction
-Hybrid içerik tespiti (readability + semantic fallback)
-Gürültü temizleme ve metin normalizasyonu
-Yapısal parsing
-Markdown üretimi
-PDF export
-Multi page crawling


Gelecek Geliştirmeler
İleride aşağıdaki geliştirmeler eklenebilir:
-RAG pipeline için chunk generator
-gelişmiş deduplication layer
-semantic section detection
-template bazlı extraction optimizasyonu
-crawl raporlama
-CLI modu
-içerik kalite skorlama
-batch extraction


KURULUM
Projeyi çalıştırmak için:
git clone <repo-url>
cd content-extraction-tool
pip install -r requirements.txt

Uygulamayı başlatmak için:
streamlit run app.py


Deneme Linkleri:
https://docs.python.org/3/tutorial/index.html
https://blog.cloudflare.com/what-is-cloudflare/
https://kubernetes.io/docs/concepts/overview/what-is-kubernetes/
https://www.ibm.com/topics/artificial-intelligence
https://afd.calpoly.edu/web/sample-tables