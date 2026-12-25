# Xuất bản chơi cho Windows và Linux rồi nén thành hai file zip trong thư mục build\.
# Script không tải lên hay phát hành gì cả.
#
#   powershell -ExecutionPolicy Bypass -File tools\xuat_ban.ps1
#
# Thêm -Godot "đường\dẫn\tới\Godot..._console.exe" nếu Godot không nằm trong C:\Godot.
# Thêm -BanThu để vẫn xuất khi còn thiếu ảnh đối chiếu hoặc chưa bake ánh sáng.
param(
    [string]$Godot,
    [switch]$BanThu
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$build = Join-Path $root 'build'

if (-not $Godot) {
    $found = @(Get-ChildItem -Path 'C:\Godot' -Recurse -Filter '*_console.exe' -ErrorAction SilentlyContinue)
    if ($found.Count -ne 1) {
        Write-Host "Cần đúng một file *_console.exe trong C:\Godot, đang thấy $($found.Count)."
        $found | ForEach-Object { Write-Host "  $($_.FullName)" }
        Write-Host 'Chỉ rõ bằng: -Godot "đường\dẫn\tới\file_console.exe"'
        exit 2
    }
    $Godot = $found[0].FullName
}
if (-not (Test-Path -LiteralPath $Godot -PathType Leaf)) {
    Write-Host "Không thấy file Godot: $Godot"
    exit 2
}
$Godot = (Resolve-Path -LiteralPath $Godot).ProviderPath

# --- Mẫu xuất -----------------------------------------------------------------
$chuBan = (& $Godot --version | Out-String).Trim()
if ($chuBan -notmatch '(?m)^(\d+(\.\d+)+)\.([a-z]+\d*)\.') {
    Write-Host "Không đọc được phiên bản Godot: $chuBan"
    exit 2
}
$phienBanGodot = "$($Matches[1]).$($Matches[3])"
$thuMucGodot = Split-Path -Parent $Godot
# Chế độ tự chứa (có file ._sc_ hoặc _sc_ cạnh Godot) để mẫu xuất trong editor_data.
if ((Test-Path -LiteralPath (Join-Path $thuMucGodot '._sc_')) -or
        (Test-Path -LiteralPath (Join-Path $thuMucGodot '_sc_'))) {
    $mau = Join-Path $thuMucGodot "editor_data\export_templates\$phienBanGodot"
} else {
    $mau = Join-Path $env:APPDATA "Godot\export_templates\$phienBanGodot"
}
$thieuMau = @('windows_release_x86_64.exe', 'linux_release.x86_64' |
    Where-Object { -not (Test-Path -LiteralPath (Join-Path $mau $_) -PathType Leaf) })
if ($thieuMau.Count -gt 0) {
    Write-Host "Chưa cài mẫu xuất (export templates) cho Godot $phienBanGodot."
    Write-Host "Đang tìm trong: $mau"
    Write-Host "Thiếu: $($thieuMau -join ', ')"
    Write-Host 'Cách cài:'
    Write-Host '  1. Mở Godot bằng trình soạn thảo, mở dự án này.'
    Write-Host '  2. Menu Editor > Manage Export Templates...'
    Write-Host '  3. Bấm Download and Install, chờ tải và cài xong (khá nặng, cần mạng).'
    Write-Host '  4. Đóng hộp thoại rồi chạy lại script này.'
    exit 2
}

# --- Ảnh đối chiếu và ánh sáng đã bake ----------------------------------------
$anh = @('hanh_lang_bac', 'hanh_lang_nam', 'can_203', 'gieng_troi', 'mieu', 'thang_may', 'nha_xe',
    'tang3_bac', 'tang3_nam', 'tang4_bac', 'can_403', 'can_403_tivi', 'can_503', 'san_thuong', 'hem')
$canCo = @($anh | ForEach-Object { "assets\reference\$_.jpg" })
$canCo += @('src\main\main.lmbake', 'scenes\areas\nha_xe.lmbake', 'scenes\areas\hem.lmbake',
    'scenes\areas\tang4_dai.lmbake')
$thieu = @($canCo | Where-Object { -not (Test-Path -LiteralPath (Join-Path $root $_) -PathType Leaf) })
# Mỗi bake còn cần ảnh .exr và cảnh đã lưu (Ctrl+S) có trỏ tới file .lmbake.
foreach ($bake in @($canCo | Where-Object { $_ -like '*.lmbake' })) {
    $goc = $bake -replace '\.lmbake$', ''
    if (-not (Test-Path -Path (Join-Path $root "$goc*.exr"))) { $thieu += "$goc*.exr" }
    $canh = Join-Path $root "$goc.tscn"
    $ten = Split-Path -Leaf $bake
    if (-not (Select-String -LiteralPath $canh -SimpleMatch $ten -Quiet)) {
        $thieu += "$goc.tscn (chưa lưu cảnh sau khi bake)"
    }
}
if ($thieu.Count -gt 0) {
    Write-Host "CẢNH BÁO: còn thiếu $($thieu.Count) file mà bản phát hành cần:"
    $thieu | ForEach-Object { Write-Host "  $_" }
    Write-Host 'Ảnh: chạy tools\kiem_tra.ps1. Ánh sáng: bake đủ bốn cảnh, xem docs\checklists\thu-o-nha.md.'
    if (-not $BanThu) {
        Write-Host 'Muốn xuất thử dù thiếu thì thêm -BanThu (đừng phát hành bản đó).'
        exit 2
    }
}

# --- Xuất ---------------------------------------------------------------------
function Chay-Godot([string]$Ten, [string]$ThamSo) {
    Write-Host "Đang chạy: $Ten ..."
    $p = Start-Process -FilePath $Godot -ArgumentList $ThamSo -WorkingDirectory $root -NoNewWindow -PassThru
    $null = $p.Handle    # PowerShell 5.1: không đọc Handle thì ExitCode bị rỗng
    $p.WaitForExit()
    return $p.ExitCode
}

New-Item -ItemType Directory -Force -Path $build | Out-Null
# Để Godot không nhập các file trong build\ như tài nguyên của dự án.
New-Item -ItemType File -Force -Path (Join-Path $build '.gdignore') | Out-Null

$ma = Chay-Godot 'Nhập tài nguyên' '--headless --path . --import'
if ($ma -ne 0) {
    Write-Host "Nhập tài nguyên hỏng (mã thoát $ma)."
    exit 1
}

$phienBan = 'khong-ro'
$chuDuAn = [IO.File]::ReadAllText((Join-Path $root 'project.godot'))
if ($chuDuAn -match '(?m)^config/version="([^"]+)"') { $phienBan = $Matches[1] }
if ($BanThu -and $thieu.Count -gt 0) { $phienBan += '-thu' }

$banXuat = @(
    @{ Ten = 'Windows'; File = 'build\windows\so-truc-dem.exe'; Duoi = 'windows' },
    @{ Ten = 'Linux'; File = 'build\linux\so-truc-dem.x86_64'; Duoi = 'linux' }
)
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$tomTat = @()
$hong = 0

foreach ($ban in $banXuat) {
    $file = Join-Path $root $ban.File
    $thuMuc = Split-Path -Parent $file
    # Xóa zip cũ trước: xuất hỏng thì không còn bản lần trước để tải nhầm lên.
    $zip = Join-Path $build "so-truc-dem-$phienBan-$($ban.Duoi).zip"
    if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
    if (Test-Path -LiteralPath $thuMuc) { Remove-Item -LiteralPath $thuMuc -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $thuMuc | Out-Null

    $ma = Chay-Godot "Xuất $($ban.Ten)" "--headless --path . --export-release `"$($ban.Ten)`" `"$($ban.File)`""
    $pck = [IO.Path]::ChangeExtension($file, '.pck')
    $co = (Test-Path -LiteralPath $file) -and (Test-Path -LiteralPath $pck) -and
        ((Get-Item -LiteralPath $file).Length -gt 0) -and ((Get-Item -LiteralPath $pck).Length -gt 0)
    if ($ma -ne 0 -or -not $co) {
        $tomTat += "$($ban.Ten): HỎNG (mã thoát $ma), đọc các dòng ERROR ở trên"
        $hong++
        continue
    }

    # Đặt tên mục trong zip bằng dấu / để giải nén trên Linux vẫn ra thư mục.
    $muc = @{}
    Get-ChildItem -LiteralPath $thuMuc -File | ForEach-Object { $muc[$_.Name] = $_.FullName }
    foreach ($ten in 'LICENSE.md', 'CREDITS.md') { $muc[$ten] = Join-Path $root $ten }
    Get-ChildItem -LiteralPath (Join-Path $root 'LICENSES') -File |
        ForEach-Object { $muc["LICENSES/$($_.Name)"] = $_.FullName }
    foreach ($ten in 'GIAY-PHEP-GODOT.txt', 'HUONG-DAN-CHOI.txt') { $muc[$ten] = Join-Path $PSScriptRoot $ten }

    $nen = [IO.Compression.ZipFile]::Open($zip, 'Create')
    try {
        foreach ($ten in ($muc.Keys | Sort-Object)) {
            [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($nen, $muc[$ten], $ten)
        }
    } finally {
        $nen.Dispose()
    }
    $tomTat += '{0}: ĐẠT, file chạy {1:N1} MB, pck {2:N1} MB, zip {3:N1} MB ({4})' -f $ban.Ten,
        ((Get-Item -LiteralPath $file).Length / 1MB), ((Get-Item -LiteralPath $pck).Length / 1MB),
        ((Get-Item -LiteralPath $zip).Length / 1MB), $zip
}

Write-Host ''
Write-Host '===== TÓM TẮT ====='
$tomTat | ForEach-Object { Write-Host $_ }
Write-Host 'Chưa có gì được tải lên. Các bước tiếp theo: docs\phat-hanh.md'
if ($hong -gt 0) { exit 1 }
exit 0
