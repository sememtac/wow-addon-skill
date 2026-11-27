<#
Puts an HTML fragment (a CurseForge description) on the clipboard as rich text, so the user pastes it into
CurseForge's editor with Ctrl+V and keeps the formatting. Plain text goes along for apps without HTML.

    powershell -NoProfile -ExecutionPolicy Bypass -File clip_html.ps1 -Path media/listing/curseforge-description.html

Builds Windows' "HTML Format" itself with UTF-8 byte offsets, so letters outside ASCII survive (the
clipboard format counts bytes; Set-Clipboard -AsHtml in Windows PowerShell 5.1 can get them wrong).
#>
param([Parameter(Mandatory = $true)][string]$Path, [string]$OutFile)  # (-OutFile: write the clipboard data to a file instead - for checking)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms

$fragment = [System.IO.File]::ReadAllText((Resolve-Path $Path), [System.Text.Encoding]::UTF8)
$fragment = [regex]::Replace($fragment, '(?s)^\s*<!--.*?-->\s*', '') # (a note at the top isn't for pasting)

$utf8 = New-Object System.Text.UTF8Encoding($false)
$pre = "<html><body>`r`n<!--StartFragment-->"
$post = "<!--EndFragment-->`r`n</body></html>"
$headerTemplate = "Version:0.9`r`nStartHTML:{0:D10}`r`nEndHTML:{1:D10}`r`nStartFragment:{2:D10}`r`nEndFragment:{3:D10}`r`n"
$headerLength = $utf8.GetByteCount(($headerTemplate -f 0, 0, 0, 0))
$startHtml = $headerLength
$startFragment = $startHtml + $utf8.GetByteCount($pre)
$endFragment = $startFragment + $utf8.GetByteCount($fragment)
$endHtml = $endFragment + $utf8.GetByteCount($post)
$cfHtml = ($headerTemplate -f $startHtml, $endHtml, $startFragment, $endFragment) + $pre + $fragment + $post

$plain = [regex]::Replace($fragment, '(?i)<br\s*/?>|</p>|</h\d>|</li>|</tr>', "`r`n")
$plain = [regex]::Replace($plain, '(?i)<li>', '- ')
$plain = [regex]::Replace($plain, '<[^>]+>', '')
$plain = [System.Net.WebUtility]::HtmlDecode($plain).Trim()

if ($OutFile) {
	[System.IO.File]::WriteAllBytes($OutFile, $utf8.GetBytes($cfHtml))
	[System.IO.File]::WriteAllText($OutFile + ".txt", $plain, $utf8)
	Write-Output "Wrote $OutFile (HTML Format) and $OutFile.txt (plain text); the clipboard is untouched."
	exit 0
}

$data = New-Object System.Windows.Forms.DataObject
$data.SetData("HTML Format", (New-Object System.IO.MemoryStream(, $utf8.GetBytes($cfHtml))))
$data.SetData([System.Windows.Forms.DataFormats]::UnicodeText, $plain)
[System.Windows.Forms.Clipboard]::SetDataObject($data, $true)

Write-Output ("On the clipboard as rich text: {0} ({1} characters). In CurseForge: the project's Description editor, select all, Ctrl+V." -f (Split-Path $Path -Leaf), $fragment.Length)
