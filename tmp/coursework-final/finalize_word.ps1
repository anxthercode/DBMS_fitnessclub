param(
    [Parameter(Mandatory=$true)][string]$InputPath,
    [Parameter(Mandatory=$true)][string]$OutputPath
)

$ErrorActionPreference = 'Stop'
$docxPath = (Resolve-Path -LiteralPath $InputPath).Path
$pdfPath = [IO.Path]::GetFullPath($OutputPath)
$app = $null
$doc = $null
try {
    $app = New-Object -ComObject Word.Application
    $app.Visible = $false
    $app.DisplayAlerts = 0
    $app.AutomationSecurity = 3
    $app.Options.PrintBackground = $false
    $doc = $app.Documents.Open($docxPath, $false, $false)
    if ($doc.ReadOnly) { throw 'The output DOCX is unexpectedly read-only.' }
    if ($doc.TablesOfContents.Count -ne 1) { throw 'Expected one native table of contents.' }
    $doc.Repaginate()
    $doc.TablesOfContents.Item(1).Update()
    $doc.Repaginate()
    $doc.TablesOfContents.Item(1).UpdatePageNumbers()
    $doc.Save()
    $doc.ExportAsFixedFormat($pdfPath, 17)
    "Rendered $($doc.ComputeStatistics(2)) pages with a refreshed table of contents."
} finally {
    if ($null -ne $doc) {
        $doc.Close(0)
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($doc)
    }
    if ($null -ne $app) {
        $app.Quit(0)
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($app)
    }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}
