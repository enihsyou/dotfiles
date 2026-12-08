$ErrorActionPreference = 'Stop'

$domain = 'amd-9700x-lan.lan.kokomi.site'
$pfx = Join-Path $PSScriptRoot 'aria2.pfx'
$newPfx = "$pfx.new"
$cert = "/etc/letsencrypt/live/$domain/cert.pem"
$key = "/etc/letsencrypt/live/$domain/privkey.pem"

& wsl.exe -d Ubuntu -u root -- /usr/local/bin/certbot renew --cert-name $domain --dns-cloudflare-propagation-seconds 30 --non-interactive
if ($LASTEXITCODE -ne 0) { throw 'Certbot renewal failed.' }

$sourceFingerprint = & wsl.exe -d Ubuntu -u root -- openssl x509 -in $cert -noout -fingerprint -sha1
if ($LASTEXITCODE -ne 0) { throw 'Could not read the renewed certificate.' }
$sourceFingerprint = ($sourceFingerprint -split '=')[1].Replace(':', '').Trim()

if (-not (Test-Path $pfx) -or (Get-PfxCertificate $pfx).Thumbprint -ne $sourceFingerprint) {
    $wslPfx = & wsl.exe -d Ubuntu -- wslpath -a $newPfx.Replace('\', '/')
    if ($LASTEXITCODE -ne 0) { throw 'Could not translate the PFX path.' }
    & wsl.exe -d Ubuntu -u root -- openssl pkcs12 -export -passout pass: -out $wslPfx -in $cert -inkey $key
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the PFX.' }
    if ((Get-PfxCertificate $newPfx).Thumbprint -ne $sourceFingerprint) { throw 'PFX certificate does not match the source.' }
    Move-Item -LiteralPath $newPfx -Destination $pfx -Force
}
