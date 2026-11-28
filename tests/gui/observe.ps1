# Read-only observation of a running RustGIS window for Quick Field Keys.
#
#   pwsh -NoProfile -File tests/gui/observe.ps1 -Output json
#   pwsh -NoProfile -File tests/gui/observe.ps1 -ProcessId 1234
#
# It never clicks, types or changes anything: it walks the UI Automation tree of the main window
# and prints what is there, so a reviewer can check labels, control types, enabled state and
# on-screen bounds. Exits non-zero when no RustGIS window is found.

[CmdletBinding()]
param(
    [int]$ProcessId = 0,
    [string]$Output = 'json'
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

function Find-Window {
    param([int]$Id)
    $roots = [System.Windows.Automation.AutomationElement]::RootElement.FindAll(
        [System.Windows.Automation.TreeScope]::Children,
        [System.Windows.Automation.Condition]::TrueCondition)
    foreach ($element in $roots) {
        $current = $element.Current
        if (-not $current.Name) { continue }
        if ($current.Name -notlike '*RustGIS*') { continue }
        if ($Id -ne 0 -and $current.ProcessId -ne $Id) { continue }
        return $element
    }
    return $null
}

$window = Find-Window -Id $ProcessId
if ($null -eq $window) {
    [Console]::Out.WriteLine('{"error":"no RustGIS window found"}')
    exit 1
}

$walk = [System.Windows.Automation.TreeScope]::Descendants
$all = $window.FindAll($walk, [System.Windows.Automation.Condition]::TrueCondition)
$controls = New-Object System.Collections.Generic.List[object]
foreach ($element in $all) {
    try {
        $current = $element.Current
        $rect = $current.BoundingRectangle
        $controls.Add([ordered]@{
            name      = $current.Name
            type      = $current.ControlType.ProgrammaticName
            id        = $current.AutomationId
            enabled   = $current.IsEnabled
            offscreen = $current.IsOffscreen
            bounds    = @([int]$rect.X, [int]$rect.Y, [int]$rect.Width, [int]$rect.Height)
        })
    } catch {
        continue
    }
}

$report = [ordered]@{
    pid      = $window.Current.ProcessId
    title    = $window.Current.Name
    controls = $controls
}
[Console]::Out.WriteLine(($report | ConvertTo-Json -Depth 5 -Compress))
exit 0
