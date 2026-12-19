# Durabilis – Windows 11 kurulum rehberi (Aşama 1)

Bu paket mevcut kod tabanını yerel geliştirme ve test için hazırlar. Ana ağa dağıtım yapmaz ve gerçek fonlarla kullanılmamalıdır.

## 1. Gereksinimler

- Windows 11
- Python 3.13 (Python Launcher: `py`)
- Node.js 22 ve npm (yalnızca Solidity sözleşmelerini yeniden derlemek için)
- İnternet bağlantısı (ilk bağımlılık kurulumunda)

## 2. ZIP'i çıkarma

ZIP içindeki `Durabilis` klasörünü örneğin `C:\Durabilis` konumuna çıkarın. PowerShell açıp:

```powershell
cd C:\Durabilis
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\setup_windows.ps1
```

Kurulum tamamlandıktan sonra yeni PowerShell oturumlarında:

```powershell
cd C:\Durabilis
.\.venv\Scripts\Activate.ps1
```

## 3. İlk kontroller

```powershell
python --version
python wallet\durabilis_cli.py --help
python -m compileall -q wallet tests scripts
python -m pytest -q
```

Beklenen ilk temel test sonucu: `2 passed`. Bu testler SHRINCS'in yerel referans uygulamasında stateful ve stateless imza doğrulamasını kontrol eder. Henüz tam güvenlik denetimi değildir.

## 4. Genişletilmiş testler

```powershell
python scripts\manual_tests\test_shrincs.py
python scripts\manual_tests\test_wallet.py
python scripts\manual_tests\test_contracts.py
python scripts\manual_tests\test_integration.py
```

Son iki test yerel EVM ve ek Python paketleri gerektirir. Gerekli paketler `requirements.txt` içinde listelenmiştir.

## 5. Solidity sözleşmelerini yeniden derleme

Node.js 22 kurulu olmalıdır:

```powershell
npm install
python scripts\compile_contracts.py
```

Derleme çıktıları `contracts\build` içine yazılır. Kaynak sözleşmelerin sürüm kontrolü ve bağımsız denetimi tamamlanmadan bu çıktılar mainnet dağıtımı için kullanılmamalıdır.

## 6. Güvenlik uyarıları

- Gerçek seed phrase veya özel anahtarınızı test çıktılarıyla, ekran görüntüleriyle ya da sohbet mesajlarıyla paylaşmayın.
- İlk denemelerde yalnızca test verisi ve testnet kullanın.
- Stateful SHRINCS imzalarında aynı imza sayacının yeniden kullanılmasına izin vermeyin.
- Bu aşamada mainnet dağıtımı, ön satış veya likidite işlemi yapmayın.


## 7. Tarayıcıdan indirilebilir paket

Cüzdanın mevcut sürümü grafik arayüzlü değil, komut satırı (CLI) uygulamasıdır. GitHub deposu oluşturulduktan sonra `.github/workflows/wallet-release.yml` dosyası Windows, Linux ve macOS için paket üretir. `wallet-v0.1.0` gibi bir etiket gönderildiğinde GitHub Release yayımlanır.

Web sitesindeki `website/downloads.html` son GitHub Release dosyalarını otomatik listeler. Önce `website/downloads-config.js` içindeki `YOUR_GITHUB_USERNAME/Durabilis-Community-Testing` değerini gerçek `OWNER/REPOSITORY` ile değiştirin.

İlk paketler kod imzalı/noter onaylı değildir ve bağımsız güvenlik denetiminden geçmemiştir. Bu nedenle yalnızca yeni oluşturulmuş test cüzdanları ve BSC testnet kullanılmalıdır. İndirme dosyasının yanındaki SHA-256 dosyasını doğrulayın.
