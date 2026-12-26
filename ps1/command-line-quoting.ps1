function ConvertTo-WindowsCommandLineArgument {
    [CmdletBinding()]
    param(
        [AllowNull()]
        [object]$Argument
    )

    $Value = if ($null -eq $Argument) { "" } else { [string]$Argument }
    $Builder = New-Object System.Text.StringBuilder
    [void]$Builder.Append('"')

    $BackslashCount = 0
    foreach ($Character in $Value.ToCharArray()) {
        if ($Character -eq [char]92) {
            $BackslashCount++
            continue
        }

        if ($Character -eq [char]34) {
            if ($BackslashCount -gt 0) {
                [void]$Builder.Append(('\' * (2 * $BackslashCount)))
            }
            [void]$Builder.Append('\')
            [void]$Builder.Append('"')
            $BackslashCount = 0
            continue
        }

        if ($BackslashCount -gt 0) {
            [void]$Builder.Append(('\' * $BackslashCount))
            $BackslashCount = 0
        }
        [void]$Builder.Append($Character)
    }

    if ($BackslashCount -gt 0) {
        [void]$Builder.Append(('\' * (2 * $BackslashCount)))
    }

    [void]$Builder.Append('"')
    return $Builder.ToString()
}
