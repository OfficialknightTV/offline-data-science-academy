$ErrorActionPreference = 'Stop'
$repoPath = 'C:\Users\muham\OneDrive\Documents\apps\offline-data-science-academy'
$outputPath = Join-Path $repoPath 'outputs\01a18c5c-a701-7ae2-b3b7-a5b3d6814992\shop'
$nativePath = Join-Path $repoPath '.academy-sync\shop-native'
New-Item -ItemType Directory -Path $nativePath -Force | Out-Null
$checks = [System.Collections.Generic.List[string]]::new()
function Check-Value($actual,$expected,[string]$name) {
 if ($actual -ne $expected) { throw "$name expected [$expected], got [$actual]" }
 $checks.Add($name)
}
function Cents($value) { [int64][Math]::Round([double]$value * 100,0,[MidpointRounding]::AwayFromZero) }
$excel = $null
$owned = $false
try {
 $excel = New-Object -ComObject Excel.Application
 if ($excel.Workbooks.Count -ne 0) { throw 'Unexpected workbook state; refusing to touch an existing Excel session.' }
 $owned = $true
 $excel.Visible = $false
 $excel.DisplayAlerts = $false
 $excel.EnableEvents = $false
 $excel.AutomationSecurity = 3
 $version = $excel.Version
 foreach ($name in @('worked_sales','learner_template')) {
  $source = Join-Path $outputPath ($name+'.xlsx')
  $copy = Join-Path $nativePath ($name+'.xlsx')
  Copy-Item -LiteralPath $source -Destination $copy -Force
  $book = $excel.Workbooks.Open($copy,0,$false)
  $summary = $book.Worksheets.Item('Summary')
  $working = $book.Worksheets.Item('Working')
  $lookup = $book.Worksheets.Item('Lookup')
  $excel.CalculateFullRebuild()
  if ($name -eq 'worked_sales') {
   Check-Value (Cents $summary.Range('B9').Value2) 44209 'Native March net'
   Check-Value (Cents $summary.Range('C9').Value2) 30625 'Native April net'
   Check-Value (Cents $summary.Range('B14').Value2) 74834 'Native total net'
   Check-Value (Cents $working.Range('R18').Value2) -1799 'Return uses original price and one negative sign'
   $lookup.Range('D2').Value2 = 26.99
   $excel.CalculateFullRebuild()
   Check-Value (Cents $working.Range('T2').Value2) 2699 'Lookup edit recalculates the amount'
   Check-Value (Cents $summary.Range('B9').Value2) 44309 'Lookup edit recalculates summary'
   $lookup.Range('D2').ClearContents() | Out-Null
   $excel.CalculateFullRebuild()
   Check-Value $summary.Range('B9').Value2 'Review pending' 'Missing lookup price remains unavailable'
   $lookup.Range('D2').Value2 = 0
   $excel.CalculateFullRebuild()
   Check-Value $summary.Range('B9').Value2 'Review pending' 'Zero price violates the declared positive-price rule'
   $lookup.Range('D2').Value2 = 25.99
   $lookup.Range('A3').Value2 = 'P001'
   $excel.CalculateFullRebuild()
   Check-Value $working.Range('O2').Value2 'unresolved' 'Duplicate lookup key is not silently selected'
   $lookup.Range('A3').Value2 = 'P002'
   $lookup.Range('A2').Value2 = 'UNKNOWN'
   $excel.CalculateFullRebuild()
   Check-Value $summary.Range('B9').Value2 'Review pending' 'Unmatched key blocks dependent result'
   $lookup.Range('A2').Value2 = 'P001'
   $working.Range('M2').ClearContents() | Out-Null
   $excel.CalculateFullRebuild()
   Check-Value $summary.Range('B9').Value2 'Review pending' 'Unreviewed action does not become healthy zero'
   $working.Range('M2').Value2 = 'include'
   $date = $working.Range('N2').Value2
   $working.Range('N2').Value2 = ([DateTime]'2026-05-01').ToOADate()
   $excel.CalculateFullRebuild()
   Check-Value $summary.Range('B9').Value2 'Review pending' 'Included out-of-window date requires review'
   $working.Range('N2').ClearContents() | Out-Null
   $excel.CalculateFullRebuild()
   Check-Value $summary.Range('B9').Value2 'Review pending' 'Missing reviewed date blocks result'
   $working.Range('N2').Value2 = $date
   $excel.CalculateFullRebuild()
   Check-Value (Cents $summary.Range('B14').Value2) 74834 'Worked inputs restored before export'
  } else {
   Check-Value $summary.Range('B9').Value2 'Review pending' 'Unfinished independent template is labelled'
   $dataRoot = Join-Path $repoPath 'content\case-packs\shop-revenue-v1'
   $prices = @(Import-Csv -LiteralPath (Join-Path $dataRoot 'solutions\independent\resolved_product_lookup.csv'))
   $priceMatrix = New-Object 'object[,]' $prices.Count,5
   for ($rowIndex=0; $rowIndex -lt $prices.Count; $rowIndex++) {
    $r = $prices[$rowIndex]
    $priceMatrix[$rowIndex,0] = $r.product_id
    $priceMatrix[$rowIndex,1] = $r.product_name
    $priceMatrix[$rowIndex,2] = $r.category
    $priceMatrix[$rowIndex,3] = [double]$r.unit_price_cents / 100
    $priceMatrix[$rowIndex,4] = $r.currency
   }
   for ($rowIndex=0; $rowIndex -lt $prices.Count; $rowIndex++) { for ($columnIndex=0; $columnIndex -lt 5; $columnIndex++) { if ($columnIndex -eq 3) { $lookup.Cells.Item($rowIndex+2,$columnIndex+1).Value2 = [double]$priceMatrix[$rowIndex,$columnIndex] } else { $lookup.Cells.Item($rowIndex+2,$columnIndex+1).Value2 = [string]$priceMatrix[$rowIndex,$columnIndex] } } }
   $decisions = @(Import-Csv -LiteralPath (Join-Path $dataRoot 'solutions\independent\decision_log.csv'))
   $last = $decisions.Count+1
   $decisionMatrix = New-Object 'object[,]' $decisions.Count,2
   for ($rowIndex=0; $rowIndex -lt $decisions.Count; $rowIndex++) {
    $r = $decisions[$rowIndex]
    $decisionMatrix[$rowIndex,0] = $r.action
    if ($r.normalized_date) { $decisionMatrix[$rowIndex,1] = ([DateTime]::ParseExact($r.normalized_date,'yyyy-MM-dd',[Globalization.CultureInfo]::InvariantCulture)).ToOADate() }
   }
   for ($rowIndex=0; $rowIndex -lt $decisions.Count; $rowIndex++) { $working.Cells.Item($rowIndex+2,13).Value2 = [string]$decisionMatrix[$rowIndex,0]; if ($decisionMatrix[$rowIndex,1] -ne $null) { $working.Cells.Item($rowIndex+2,14).Value2 = [double]$decisionMatrix[$rowIndex,1] } }
   $excel.CalculateFullRebuild()
   Check-Value (Cents $summary.Range('B9').Value2) 498073 'Changed independent March result recalculates'
   Check-Value (Cents $summary.Range('C9').Value2) 452502 'Changed independent April result recalculates'
   Check-Value (Cents $summary.Range('B14').Value2) 950575 'Changed independent total recalculates'
   $lookup.Range('A2:E9').ClearContents() | Out-Null
   $working.Range("M2:N$last").ClearContents() | Out-Null
   $excel.CalculateFullRebuild()
   Check-Value $summary.Range('B9').Value2 'Review pending' 'Independent template blank inputs restored'
   Check-Value ([int]$summary.Range('B16').Value2) 214 'All independent decisions remain required'
  }
  $errors = 0
  foreach ($sheet in $book.Worksheets) {
   foreach ($cell in $sheet.UsedRange.Cells) {
    if ($cell.HasFormula -and $cell.Text -match '^#(REF!|DIV/0!|VALUE!|NAME\?|N/A|NUM!|NULL!|SPILL!|CALC!)$') { $errors++ }
   }
  }
  Check-Value $errors 0 ($name+' native formula error scan')
  $book.Save()
  $book.Close($false)
  Copy-Item -LiteralPath $copy -Destination $source -Force
 }
 # Import a frozen CSV as UTF-8 text fields in a separate disposable workbook.
 $csvPath = Join-Path $repoPath 'content\case-packs\shop-revenue-v1\raw\worked\sales_export.csv'
 $csvBook = $excel.Workbooks.Add()
 $csvSheet = $csvBook.Worksheets.Item(1)
 $query = $csvSheet.QueryTables.Add("TEXT;"+$csvPath,$csvSheet.Range('A1'))
 $query.TextFileParseType = 1
 $query.TextFileTextQualifier = 1
 $query.TextFileCommaDelimiter = $true
 $query.TextFileTabDelimiter = $false
 $query.TextFileColumnDataTypes = @(2,2,2,2,2,2,2,2,2,2,2,2)
 $query.TextFilePlatform = 65001
 $query.Refresh($false) | Out-Null
 Check-Value ([int]$csvSheet.UsedRange.Rows.Count) 26 'Native CSV import row count'
 Check-Value ([int]$csvSheet.UsedRange.Columns.Count) 12 'Native CSV import column count'
 Check-Value ([string]$csvSheet.Range('D4').Value2) '04/03/2026' 'Ambiguous date preserved as text during import'
 Check-Value ([string]$csvSheet.Range('H2').Value2) 'P001' 'Product identifier preserved during import'
 Check-Value ([string]$csvSheet.Range('J2').Value2) '' 'Missing price preserved during import'
 $csvBook.Close($false)
 $report = [ordered]@{engine='Microsoft Excel';version=$version;checks_passed=$checks.Count;checks=@($checks);calc_route='Documentation reviewed; LibreOffice is not installed';csv_import='UTF-8, comma delimiter, all original columns forced to text';verified_at=(Get-Date).ToUniversalTime().ToString('o')}
 $report | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $outputPath 'native-validation.json') -Encoding utf8
 $report | ConvertTo-Json -Depth 5
} finally {
 if ($excel -and $owned) { $excel.Quit() }
 if ($excel) { [Runtime.InteropServices.Marshal]::ReleaseComObject($excel) | Out-Null }
 [GC]::Collect()
}
