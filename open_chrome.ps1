param(
  [switch]$Incognito,
  [string]$ProfilePath
)

# Determine Chrome executable
$chrome = $env:CHROME_PATH
if (-not $chrome) {
  $chrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
  if (-not (Test-Path $chrome)) {
    $chrome = 'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe'
  }
}

if (-not (Test-Path $chrome)) {
  Write-Error "Chrome executable not found. Set CHROME_PATH env var to chrome.exe location or install Chrome in the default path."
  exit 1
}

$url = 'http://127.0.0.1:5000'
$args = @()
if ($Incognito) { $args += '--incognito' }
if ($ProfilePath) { $args += "--user-data-dir=`"$ProfilePath`"" }
$args += $url

Start-Process -FilePath $chrome -ArgumentList $args
