<#
Stores the CurseForge API token on the user's clipboard as a GitHub repository's CF_API_KEY secret (the
release workflow uploads to CurseForge with it). The token is never printed, written to a file or put on a
command line: it goes to `gh secret set` on stdin. The clipboard is cleared afterwards.

    powershell -NoProfile -ExecutionPolicy Bypass -File set_cf_token.ps1 -Repo <owner>/<Name>
#>
param([Parameter(Mandatory = $true)][string]$Repo)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms

$token = [System.Windows.Forms.Clipboard]::GetText()
if ($null -ne $token) { $token = $token.Trim() }
if ([string]::IsNullOrEmpty($token)) {
	Write-Output "The clipboard is empty: copy the CurseForge API token first. Nothing was set."
	exit 1
}
# CurseForge author API tokens are GUIDs. Anything else is probably not the token - don't store it.
if ($token -notmatch '^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$') {
	Write-Output "The clipboard doesn't hold a CurseForge API token (expected the shape xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx). Nothing was set."
	exit 1
}

$gh = (Get-Command gh -ErrorAction Stop).Source
$start = New-Object System.Diagnostics.ProcessStartInfo
$start.FileName = $gh
$start.Arguments = "secret set CF_API_KEY --repo $Repo"
$start.UseShellExecute = $false
$start.RedirectStandardInput = $true
$start.RedirectStandardOutput = $true
$start.RedirectStandardError = $true
$process = [System.Diagnostics.Process]::Start($start)
$process.StandardInput.Write($token) # (no newline: the secret is exactly the token)
$process.StandardInput.Close()
$out = $process.StandardOutput.ReadToEnd()
$err = $process.StandardError.ReadToEnd()
$process.WaitForExit()
$token = $null

[System.Windows.Forms.Clipboard]::Clear()

if ($process.ExitCode -ne 0) {
	Write-Output "gh secret set failed: $err$out"
	exit 1
}
Write-Output "CF_API_KEY is set on $Repo (the clipboard is cleared). The repository's secrets now:"
& $gh secret list --repo $Repo
