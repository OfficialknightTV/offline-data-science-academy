param(
    [Parameter(Mandatory=$true)][int]$CurrentBuild,
    [Parameter(Mandatory=$true)][string]$CurrentRun,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$output = (Resolve-Path -LiteralPath (Join-Path $repo 'outputs\ios')).Path
$prefix = $output + [System.IO.Path]::DirectorySeparatorChar
function Checked-OutputPath([string]$Value) {
    $absolute = [System.IO.Path]::GetFullPath($Value)
    if (Test-Path -LiteralPath $absolute) { $absolute = (Resolve-Path -LiteralPath $absolute).Path }
    if (-not $absolute.StartsWith($prefix,[System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Archive path escaped outputs/ios: $absolute"
    }
    $ancestor = $absolute
    while ($ancestor.StartsWith($prefix,[System.StringComparison]::OrdinalIgnoreCase)) {
        if (Test-Path -LiteralPath $ancestor) {
            if ((Get-Item -LiteralPath $ancestor).LinkType -in @('SymbolicLink','Junction')) { throw 'Archive paths must not traverse links.' }
        }
        $ancestor = Split-Path -Parent $ancestor
    }
    return $absolute
}
if ($CurrentRun -notmatch '^\d+$') { throw 'Use the numeric verified iOS workflow run ID.' }
$latest = Get-Content -LiteralPath (Join-Path $output 'latest-ios-build.json') -Raw | ConvertFrom-Json
if ([int]$latest.build -ne $CurrentBuild) { throw 'The current build does not match verified metadata.' }
$ipa = Checked-OutputPath (Join-Path $repo $latest.artifact)
if ((Get-FileHash -LiteralPath $ipa -Algorithm SHA256).Hash.ToLowerInvariant() -ne $latest.sha256) {
    throw 'The current IPA must pass its SHA256 verification before archiving.'
}
$kit = Get-Content -LiteralPath (Join-Path $output 'build-kit.json') -Raw | ConvertFrom-Json
$kitPath = Checked-OutputPath (Join-Path $output $kit.artifact)
if ($kit.artifact -notlike "*-build$CurrentBuild-*" -or
    -not $kit.native_build_verified -or $kit.hosted_tested_source_commit -ne $latest.source_commit -or
    (Get-FileHash -LiteralPath $kitPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $kit.sha256) {
    throw 'Verify the current source kit before archiving.'
}
$changelog = Join-Path $output 'CHANGELOG.md'
if (-not (Test-Path -LiteralPath $changelog)) { throw 'The current release needs a CHANGELOG.md.' }
if ((Get-Content -LiteralPath $changelog -Raw) -notmatch "(?m)^## \[iOS .+ build $CurrentBuild\] - ") {
    throw 'The current build is missing its changelog entry.'
}
$currentFolder = Checked-OutputPath (Join-Path $output "native-run-$CurrentRun")
$runValidation = Get-Content -LiteralPath (Join-Path $currentFolder 'device\local-verification.json') -Raw | ConvertFrom-Json
if ($runValidation.sha256 -ne $latest.sha256 -or $runValidation.source_commit -ne $latest.source_commit) { throw 'The workflow run does not match the current IPA.' }
$ipaName = Split-Path -Leaf $ipa
$keep = @($ipaName,"$ipaName.sha256",$kit.artifact,
          "native-run-$CurrentRun","native-preview-build$CurrentBuild",'obsolete',
          'CHANGELOG.md','latest-ios-build.json','device-ipa-validation.json','build-kit.json')
$archive = Checked-OutputPath (Join-Path $output "obsolete\before-build-$CurrentBuild")
$candidates = @(Get-ChildItem -LiteralPath $output | Where-Object {
    $_.Name -notin $keep -and (
        ($_.PSIsContainer -and $_.Name -match '^(native-run-\d+|device-run-\d+|hosted-run-\d+|export-(evidence|review)-\d+|native-preview-build\d+)$') -or
        (-not $_.PSIsContainer -and $_.Name -match '^MBANI-Academy-.+\.(ipa|ipa\.sha256|zip)$')
    )
})
$plan = @($candidates | ForEach-Object {
    $source = Checked-OutputPath $_.FullName
    if ($_.LinkType -in @('SymbolicLink','Junction')) { throw 'Archive only ordinary generated files/folders.' }
    $destination = Checked-OutputPath (Join-Path $archive $_.Name)
    if (Test-Path -LiteralPath $destination) { throw "Archive destination already exists: $destination" }
    [PSCustomObject]@{source=$source;destination=$destination;directory=$_.PSIsContainer}
})
if ($DryRun) { $plan | ConvertTo-Json -Depth 4; return }
if ($plan.Count -gt 0) {
    New-Item -ItemType Directory -Force -Path $archive | Out-Null
    $plan | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $archive 'archive-index.json') -Encoding utf8NoBOM
    foreach ($entry in $plan) {
        # Both resolved absolute paths were checked before any folder move.
        Move-Item -LiteralPath $entry.source -Destination $entry.destination
        if (-not (Test-Path -LiteralPath $entry.destination)) { throw 'Archive readback failed.' }
    }
}
# Completed transfer fragments are disposable. Remove only known fragment names
# inside the verified current run; keep its hosted ZIP and extracted evidence.
$removed = 0
foreach ($part in @(Get-ChildItem -LiteralPath $currentFolder -File -Recurse -Filter '*.part')) {
    if ($part.Name -notmatch '^\d+-[0-3]\.part$') { continue }
    $checked = Checked-OutputPath $part.FullName
    if (-not $checked.StartsWith($currentFolder+'\',[System.StringComparison]::OrdinalIgnoreCase)) { throw 'Fragment escaped the current run.' }
    Remove-Item -LiteralPath $checked
    $removed++
}
[PSCustomObject]@{current_build=$CurrentBuild;archived=$plan.Count;obsolete_folder=$archive;removed_transfer_fragments=$removed} | ConvertTo-Json
