. (Join-Path $PSScriptRoot "..\ps1\command-line-quoting.ps1")

$Cases = @(
    @{ Name = "empty"; Input = ""; Expected = '""' },
    @{ Name = "plain"; Input = "plain"; Expected = '"plain"' },
    @{ Name = "spaces"; Input = "two words"; Expected = '"two words"' },
    @{ Name = "embedded quote"; Input = 'a"b'; Expected = '"a\"b"' },
    @{ Name = "slash before quote"; Input = 'a\"b'; Expected = '"a\\\"b"' },
    @{ Name = "trailing slash"; Input = 'C:\folder with space\'; Expected = '"C:\folder with space\\"' }
)

foreach ($Case in $Cases) {
    $Actual = ConvertTo-WindowsCommandLineArgument -Argument $Case.Input
    if ($Actual -cne $Case.Expected) {
        throw "$($Case.Name): expected [$($Case.Expected)], got [$Actual]"
    }
}

Write-Host "Windows command-line quoting tests passed ($($Cases.Count) cases)." -ForegroundColor Green
