# Kiểm tra game trên máy có Godot, gom mọi chữ in ra vào ket-qua.txt.
#
#   powershell -ExecutionPolicy Bypass -File tools\kiem_tra.ps1          (kiểm tra và đo)
#   powershell -ExecutionPolicy Bypass -File tools\kiem_tra.ps1 -Choi    (mở game đi dạo)
#
# Thêm -Godot "đường\dẫn\tới\Godot..._console.exe" nếu Godot không nằm trong C:\Godot.
param(
    [string]$Godot,
    [switch]$Choi
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $root 'ket-qua.txt'
$utf8 = New-Object System.Text.UTF8Encoding($true)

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

function Ghi([string]$Chu) {
    [IO.File]::AppendAllText($log, $Chu + "`r`n", $utf8)
}

# Godot in ra UTF-8. Mở kiểu cho chia sẻ để đọc được cả khi tiến trình vừa bị tắt.
function Doc-File([string]$DuongDan) {
    $stream = New-Object IO.FileStream($DuongDan, 'Open', 'Read', 'ReadWrite')
    $reader = New-Object IO.StreamReader($stream, [Text.Encoding]::UTF8)
    try { return $reader.ReadToEnd() } finally { $reader.Dispose() }
}

# Chạy Godot một lần. Chữ in ra đi thẳng vào file tạm, nên chữ lỗi không làm dừng
# script. PhutToiDa = 0 là không giới hạn thời gian.
function Chay-Buoc([string]$Ten, [string]$ThamSo, [string]$CanCo, [int]$PhutToiDa) {
    Write-Host "Đang chạy: $Ten ..."
    $fileOut = [IO.Path]::GetTempFileName()
    $fileErr = [IO.Path]::GetTempFileName()
    $maThoat = $null
    $quaGio = $false
    $chuOut = ''
    $chuErr = ''
    try {
        $p = Start-Process -FilePath $Godot -ArgumentList $ThamSo -WorkingDirectory $root `
            -NoNewWindow -PassThru `
            -RedirectStandardOutput $fileOut -RedirectStandardError $fileErr
        $null = $p.Handle    # PowerShell 5.1: không đọc Handle thì ExitCode bị rỗng
        if ($PhutToiDa -gt 0 -and -not $p.WaitForExit($PhutToiDa * 60000)) {
            $quaGio = $true
            $p.Kill()        # bản _console.exe tắt theo cả cửa sổ game
        }
        $p.WaitForExit()
        $maThoat = $p.ExitCode
        $chuOut = Doc-File $fileOut
        $chuErr = Doc-File $fileErr
    } catch {
        $chuErr = "Không chạy được Godot: $_"
    } finally {
        Remove-Item -LiteralPath $fileOut, $fileErr -ErrorAction SilentlyContinue
    }

    Ghi ''
    Ghi "===== $Ten ====="
    Ghi "Tham số: $ThamSo"
    Ghi $chuOut
    if ($chuErr) {
        Ghi '--- stderr ---'
        Ghi $chuErr
    }
    Ghi "Mã thoát: $maThoat"

    $tatCa = $chuOut + "`n" + $chuErr
    $loi = @([regex]::Matches($tatCa, '(?m)^\s*(SCRIPT |USER |SHADER )?ERROR:.*'))
    $dat = (-not $quaGio) -and ($maThoat -eq 0) -and ((-not $CanCo) -or ($tatCa -match $CanCo))

    # Lỗi in ra không làm hỏng bước (lần nhập đầu có thể in lỗi vô hại), nhưng phải thấy.
    $ketLuan = if (-not $dat) { 'CHƯA ĐẠT' }
        elseif ($loi.Count -gt 0) { "ĐẠT, nhưng có $($loi.Count) dòng lỗi" }
        else { 'ĐẠT' }
    $dong = "${Ten}: $ketLuan (mã thoát $maThoat, $($loi.Count) dòng ERROR)"
    if ($quaGio) { $dong += ", bị tắt vì quá $PhutToiDa phút" }
    $tomTat = @($dong)
    $mau = '(?m)^(PASS \d+|LOAD OK \d+|REFERENCE OK \d+|BENCH |BENCH_KHU |.*Using Device).*'
    $tomTat += @([regex]::Matches($tatCa, $mau) | ForEach-Object { '    ' + $_.Value.TrimEnd() })
    $tomTat += @([regex]::Matches($tatCa, '(?m)^(FAIL|WARN) .*') |
        Select-Object -First 10 | ForEach-Object { '    ' + $_.Value.TrimEnd() })
    $tomTat += @($loi | Select-Object -First 5 | ForEach-Object { '    ' + $_.Value.Trim() })

    return New-Object PSObject -Property @{ Dat = $dat; TomTat = $tomTat }
}

if ($Choi) {
    if (-not (Test-Path -LiteralPath (Join-Path $root '.godot\imported') -PathType Container)) {
        Write-Host 'Dự án chưa được nhập tài nguyên (không có thư mục .godot\imported).'
        Write-Host 'Chạy lệnh kiểm tra trước, xong mới chạy lại -Choi (thêm -Godot "..." nếu cần):'
        Write-Host '  powershell -ExecutionPolicy Bypass -File tools\kiem_tra.ps1'
        exit 2
    }
    if (-not (Test-Path -LiteralPath $log)) { [IO.File]::WriteAllText($log, '', $utf8) }
    Write-Host 'Mở game. Alt+F4 để thoát, Esc để mở menu.'
    $ketQua = @(Chay-Buoc 'Đi dạo' '--path . -- --choi' '' 0)
} else {
    [IO.File]::WriteAllText($log, "Kiểm tra lúc $(Get-Date -Format 'yyyy-MM-dd HH:mm')`r`nGodot: $Godot`r`n", $utf8)
    # Bước nào hỏng thì các bước sau vẫn chạy.
    $ketQua = @(
        Chay-Buoc 'Nhập tài nguyên' '--headless --path . --import' '' 15
        Chay-Buoc 'Nạp thử mọi file' '--headless --path . --script tests/load_all.gd' '(?m)^LOAD OK \d+' 5
        Chay-Buoc 'Test' '--headless --path . --script tests/run_tests.gd' '(?m)^PASS \d+' 5
        Chay-Buoc 'Chụp ảnh đối chiếu' '--path . -- --capture-reference' '(?m)^REFERENCE OK \d+' 5
        Chay-Buoc 'Nhập ảnh vừa chụp' '--headless --path . --import' '' 15
        Chay-Buoc 'Đo tốc độ' '--path . -- --bench' '(?m)^BENCH_KHU ten=hem ' 10
    )
}

Ghi ''
Ghi '===== TÓM TẮT ====='
Write-Host ''
Write-Host '===== TÓM TẮT ====='
foreach ($buoc in $ketQua) {
    foreach ($dong in $buoc.TomTat) {
        Ghi $dong
        Write-Host $dong
    }
}
Write-Host ''
Write-Host "Toàn bộ chữ in ra nằm trong: $log"
if (@($ketQua | Where-Object { -not $_.Dat }).Count -gt 0) { exit 1 }
exit 0
