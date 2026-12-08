param([Parameter(Mandatory=$true)][string]$InputPath,[Parameter(Mandatory=$true)][string]$OutputPath)
$ErrorActionPreference = 'Stop'
$sectionInput = (Resolve-Path -LiteralPath $InputPath).Path
$sectionOutput = [System.IO.Path]::GetFullPath($OutputPath)
$sectionApplication = $null
$sectionDocument = $null
try {
    $sectionApplication = New-Object -ComObject Word.Application
    $sectionApplication.Visible = $false
    $sectionApplication.DisplayAlerts = 0
    $sectionApplication.Options.PrintBackground = $false
    $sectionDocument = $sectionApplication.Documents.Open($sectionInput, $false, $true)
    $sectionDocument.Fields.Update() | Out-Null
    $sectionDocument.Repaginate()
    $sectionPageCount = $sectionDocument.ComputeStatistics(2)
    $sectionDocument.ExportAsFixedFormat($sectionOutput, 17)
    Write-Output "Exported $sectionPageCount pages to $sectionOutput"
} finally {
    if ($null -ne $sectionDocument) { $sectionDocument.Close(0); [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($sectionDocument) }
    if ($null -ne $sectionApplication) { $sectionApplication.Quit(0); [void][System.Runtime.InteropServices.Marshal]::FinalReleaseComObject($sectionApplication) }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
