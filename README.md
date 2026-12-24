# Local Sony LBT-XB60 Kumanda

Telefonundan YouTube Music'te şarkı ara, çalan parçayı değiştir ve sesi ayarla. Müzik Windows bilgisayarda çalar. Bilgisayarı Sony müzik setine 3,5 mm stereo → çift RCA kabloyla bağlayıp MD veya VIDEO girişini seç.

**[Windows için tek dosyalı kurulum](https://github.com/emreceleke/Local-Sony-LBT-XB60-Kumanda/releases/latest/download/Sony-Kur.cmd)** · [Hazır ZIP](https://github.com/emreceleke/Local-Sony-LBT-XB60-Kumanda/releases/latest/download/Sony-Lenovo.zip)

## İlk kullanım

1. Windows 10/11 x64 bilgisayarda `Sony-Kur.cmd` dosyasını çalıştır. Başlatıcı en güncel sürümü indirir, SHA-256 özetini doğrular ve kurar. İlk kurulumda ayrıca yaklaşık 238 MB büyüklüğünde [Pear Desktop](https://github.com/pear-devs/pear-desktop) indirilir.
2. YouTube Music'te oturum aç. Bir parça başlatıp duraklat, kurulum ekranında Enter'a bas ve Pear'daki XB60 isteğini onayla.
3. Telefonu aynı Wi-Fi ağına bağla. QR kodunu bir kez okut ve tam bağlantıyı kaydet. Sonraki Windows oturumlarında Pear arka planda başlar ve kumanda varsayılan tarayıcıda açılır. Masaüstündeki **Sony LBT-XB60** kısayolu aynı paneli açar.

Bilgisayardaki kısayol [yerel bağlantıyı](http://127.0.0.1:8765/remote) kullanır. Telefonda eşleştirmeden sonra aynı tarayıcıda [sony.local](http://sony.local:8765/) adresini kullanabilirsin. Yerel ad çözülmezse ikinci QR kodunu dene. Bağlantı anahtarını ve QR kodunu paylaşma. HTTP trafiği şifrelenmez. Yalnızca güvenilir ev ağında kullan ve internete port açma.

Pear için donanım hızlandırması varsayılan olarak kapalıdır. Değiştirmek için `%LOCALAPPDATA%\XB60-Kumanda` klasöründen `GPU-Ac.cmd` veya `GPU-Kapat.cmd` çalıştır. Ayar sonraki oturumda uygulanır. Tarayıcının ve Windows’un GPU ayarları değişmez.

## Kumanda

- Arama sonucuna dokunmak parçaya göre yeni bir radyo sırası oluşturur. Liste simgesi mevcut sırayı koruyarak seçimi hemen sonraya ekler.
- Ses çubuğunu sürükle veya ince ayar için artı ve eksi tuşlarını kullan. Kumanda bilgisayardaki oynatıcıyı yönetir.
- GitHub'dan güncellemek için başlatıcıyı yeniden çalıştır ve Windows oturumunu kapatıp aç.

[Kurulum ve sorun giderme](KURULUM.txt) · [Sürümler](https://github.com/emreceleke/Local-Sony-LBT-XB60-Kumanda/releases)

Bağımsız bir projedir. Sony veya YouTube'un resmî uygulaması değildir. Pear ve YouTube Music arayüzlerindeki değişiklikler işlevleri etkileyebilir. Kaynaktan paket oluşturmak için Python ile `python build.py` çalıştır.
