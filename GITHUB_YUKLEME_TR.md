# Durabilis GitHub'a Yükleme (Windows)

1. ZIP paketini tamamen bir klasöre çıkarın.
2. `Durabilis` klasörünün içine girin. Bu klasörde `README.md` ve `wallet/durabilis_cli.py` bulunmalı.
3. Git for Windows kurulu değilse https://git-scm.com/download/win adresinden kurun.
4. Bu klasörde `publish_to_github.ps1` dosyasına sağ tıklayıp PowerShell ile çalıştırın. Gerekirse PowerShell açıp şu komutu verin:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\publish_to_github.ps1
```

Script yalnızca `https://github.com/durabilisteam-lgtm/Durabilis.git` deposuna push yapar.
Başka bir `origin` bulursa durur; force push yapmaz.

İlk push sırasında GitHub oturumu istenebilir. GitHub CLI veya Git Credential Manager ile oturum açın.
Yükleme sonrası Actions sekmesinden `Build wallet release` iş akışının görünür olduğunu kontrol edin.

## İlk sürümü üretme

Önce `main` üzerindeki GitHub Actions kontrollerinin sonucunu inceleyin. Her şey beklenen şekildeyse,
PowerShell'de proje kökünden:

```powershell
git tag wallet-v0.1.0
git push origin wallet-v0.1.0
```

Bu etiket, Windows/Linux/macOS paketlerini derlemeyi ve GitHub Release oluşturmayı tetikler.
Derleme ve testler başarılı olmadan sürümü topluluğa dağıtmayın.

## Güvenlik notu

İlk paket deneysel CLI cüzdanıdır; grafik arayüz değildir. Bağımsız güvenlik denetimi yapılmamıştır.
Yalnızca yeni oluşturulmuş test cüzdanları ve BSC testnet kullanın. Seed phrase, özel anahtar,
keystore veya state dosyalarını GitHub'a/Issue'lara yüklemeyin.
