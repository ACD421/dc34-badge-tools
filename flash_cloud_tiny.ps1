# Flash Cloud Village ATtiny85 with all-LEDs-on firmware
# Programmer: usbasp | usbtiny | arduino (as ISP on COMx)
param(
  [ValidateSet('usbasp','usbtiny','arduino','atmelice_isp','avrisp')]
  [string]$Programmer = 'usbasp',
  [string]$Port = '',
  [ValidateSet('high','low','blink')]
  [string]$Mode = 'high'
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Users\andre\dc34-lights'
$hex = switch ($Mode) {
  'high'  { Join-Path $root 'cloud_solid_high\build\cloud_solid_high.ino.hex' }
  'low'   { Join-Path $root 'cloud_solid_low\build\cloud_solid_low.ino.hex' }
  'blink' { Join-Path $root 'cloud_allon\build\cloud_allon.ino.hex' }
}
if (-not (Test-Path $hex)) { throw "missing $hex" }
$avrdude = @(
  "$env:LOCALAPPDATA\Arduino15\packages\arduino\tools\avrdude\6.3.0-arduino18\bin\avrdude.exe",
  "$env:LOCALAPPDATA\Arduino15\packages\arduino\tools\avrdude\8.0.0-arduino1\bin\avrdude.exe",
  'C:\ProgramData\chocolatey\bin\avrdude.exe'
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $avrdude) { throw 'avrdude not found' }
$conf = Join-Path (Split-Path (Split-Path $avrdude)) 'etc\avrdude.conf'
if (-not (Test-Path $conf)) {
  $conf = Get-ChildItem "$env:LOCALAPPDATA\Arduino15\packages\arduino\tools\avrdude" -Recurse -Filter avrdude.conf | Select-Object -First 1 -Expand FullName
}
$args = @('-C', $conf, '-p', 't85', '-c', $Programmer, '-U', "flash:w:${hex}:i", '-B', '10')
if ($Port) { $args = @('-P', $Port) + $args }
Write-Host "FLASH $Mode -> $hex"
Write-Host "$avrdude $($args -join ' ')"
& $avrdude @args
