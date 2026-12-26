# Local Sony LBT-XB60 Kumanda

Telefonundan YouTube Music'te şarkı ara, çalan parçayı değiştir ve sesi ayarla. Müzik Windows bilgisayarda çalar. Bilgisayarı Sony müzik setine 3,5 mm stereo → çift RCA kabloyla bağlayıp MD veya VIDEO girişini seç.

**[Windows için tek dosyalı kurulum](https://github.com/emreceleke/Local-Sony-LBT-XB60-Kumanda/releases/latest/download/Sony-Kur.cmd)** · [Hazır ZIP](https://github.com/emreceleke/Local-Sony-LBT-XB60-Kumanda/releases/latest/download/Sony-Lenovo.zip)

## İlk kullanım

1. Windows 10/11 x64 bilgisayarda `Sony-Kur.cmd` dosyasını çalıştır. Başlatıcı en güncel sürümü indirir, SHA-256 özetini doğrular ve kurar. İlk kurulumda ayrıca yaklaşık 238 MB büyüklüğünde [Pear Desktop](https://github.com/pear-devs/pear-desktop) indirilir.
2. YouTube Music'te oturum aç. İlk kez kullanıyorsan bir başlangıç parçası seç. Kurulum ekranında Enter'a bas ve Pear'daki XB60 isteğini onayla.
3. Telefonu aynı Wi-Fi ağına bağla. QR kodunu bir kez okut ve tam bağlantıyı kaydet. Sonraki Windows oturumlarında Pear arka planda başlar ve kumanda varsayılan tarayıcıda açılır. Masaüstündeki **Sony LBT-XB60** kısayolu aynı paneli açar.

Bilgisayardaki kısayol [yerel bağlantıyı](http://127.0.0.1:8765/remote) kullanır. Telefonda eşleştirmeden sonra aynı tarayıcıda [sony.local](http://sony.local:8765/) adresini kullanabilirsin. Yerel ad çözülmezse ikinci QR kodunu dene. Bağlantı anahtarını ve QR kodunu paylaşma. HTTP trafiği şifrelenmez. Yalnızca güvenilir ev ağında kullan ve internete port açma.

Pear için donanım hızlandırması varsayılan olarak kapalıdır. Değiştirmek için `%LOCALAPPDATA%\XB60-Kumanda` klasöründen `GPU-Ac.cmd` veya `GPU-Kapat.cmd` çalıştır. Ayar sonraki oturumda uygulanır. Tarayıcının ve Windows’un GPU ayarları değişmez.

## Kumanda

- Arama sonucuna dokunmak parçaya göre yeni bir radyo sırası oluşturur. Liste simgesi mevcut sırayı koruyarak seçimi hemen sonraya ekler.
- Ses çubuğunu sürükle veya ince ayar için artı ve eksi tuşlarını kullan. Kumanda bilgisayardaki oynatıcıyı yönetir.

## Açılışta müzik

Bilgisayarı kapatmadan önce müziği duraklatmış olsan bile Pear açıldığında son şarkı otomatik başlatılır. Kumanda çalma süresini kontrol eder ve gerekirse yeniden dener. Kumandadan duraklatmak bu denemeleri sonlandırır. Ses seviyesi değişmez. İlk kullanımda kayıtlı parça yoksa bir şarkı seç.

## Otomatik güncelleme

v1.0.3 veya üzeri kurulduktan sonra her Windows oturum açılışında GitHub’daki son kararlı sürüm kontrol edilir. Çalışan sürüm sayfanın en altında, QR kodunun altında gösterilir. Yeni paket boyut ve SHA-256 kontrolünden sonra ayrı bir klasörde denenir. İnternet yoksa veya güncelleme başarısız olursa kurulu sürümle devam edilir. Telefon anahtarı, GPU tercihi ve Pear profili korunur.

Daha eski bir sürümden geçmek için bir kez `Sony-Kur.cmd` çalıştır ve Windows oturumunu kapatıp aç. Güncelleme kaydı `%LOCALAPPDATA%\XB60-Kumanda\kumanda.log` dosyasındadır.

[Kurulum ve sorun giderme](KURULUM.txt) · [Sürümler](https://github.com/emreceleke/Local-Sony-LBT-XB60-Kumanda/releases)

Bağımsız bir projedir. Sony veya YouTube'un resmî uygulaması değildir. Pear ve YouTube Music arayüzlerindeki değişiklikler işlevleri etkileyebilir. Kaynaktan paket oluşturmak için Python ile `python build.py` çalıştır.
