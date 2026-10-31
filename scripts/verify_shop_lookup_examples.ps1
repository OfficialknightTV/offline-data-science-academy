$ErrorActionPreference='Stop'
$repoPath=Split-Path -Parent $PSScriptRoot
$excel=$null
$owned=$false
try {
 $excel=New-Object -ComObject Excel.Application
 if($excel.Workbooks.Count -ne 0){throw 'Unexpected existing workbook; preserve this session.'}
 $owned=$true;$excel.Visible=$false;$excel.DisplayAlerts=$false;$excel.AutomationSecurity=3
 $path=Join-Path $repoPath 'outputs\01a18c5c-a701-7ae2-b3b7-a5b3d6814992\shop\worked_sales.xlsx'
 $book=$excel.Workbooks.Open($path,0,$true);$working=$book.Worksheets.Item('Working');$lookup=$book.Worksheets.Item('Lookup')
 $working.Range('O2').Formula='=IF(COUNTIF(Lookup!$A$2:$A$9,UPPER(TRIM(H2)))=1,IF(COUNTIFS(Lookup!$A$2:$A$9,UPPER(TRIM(H2)),Lookup!$D$2:$D$9,">0")=1,INDEX(Lookup!$D$2:$D$9,MATCH(UPPER(TRIM(H2)),Lookup!$A$2:$A$9,0)),"UNRESOLVED"),"UNRESOLVED")'
 $excel.CalculateFullRebuild();if([Math]::Round([double]$working.Range('O2').Value2*100)-ne2599){throw 'INDEX/MATCH positive baseline failed'}
 $lookup.Range('D2').ClearContents()|Out-Null;$excel.CalculateFullRebuild();if($working.Range('O2').Value2-ne'UNRESOLVED'){throw 'INDEX/MATCH blank guard failed'}
 $lookup.Range('D2').Value2=0;$excel.CalculateFullRebuild();if($working.Range('O2').Value2-ne'UNRESOLVED'){throw 'INDEX/MATCH zero guard failed'}
 $lookup.Range('D2').Value2=25.99;$lookup.Range('A3').Value2='P001';$excel.CalculateFullRebuild();if($working.Range('O2').Value2-ne'UNRESOLVED'){throw 'INDEX/MATCH duplicate guard failed'}
 $book.Close($false)
 $reportPath=Join-Path $repoPath 'docs\SHOP_WORKBOOK_VALIDATION.json'
 $report=Get-Content -LiteralPath $reportPath -Raw | ConvertFrom-Json
 $extra=@('Displayed INDEX/MATCH positive lookup','Displayed INDEX/MATCH blank-price guard','Displayed INDEX/MATCH zero-price guard','Displayed INDEX/MATCH duplicate-key guard')
 $report.checks=@($report.checks)+@($extra|Where-Object {$_ -notin $report.checks});$report.checks_passed=$report.checks.Count
 $report|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $reportPath -Encoding utf8
 Write-Output ('Native workbook and displayed formula checks: '+$report.checks_passed)
}finally{if($excel-and$owned){$excel.Quit()};if($excel){[Runtime.InteropServices.Marshal]::ReleaseComObject($excel)|Out-Null};[GC]::Collect()}
