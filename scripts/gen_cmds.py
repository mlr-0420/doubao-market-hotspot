#!/usr/bin/env python3
# encoding: utf-8
import os, sys
base = os.getcwd()
tmpl = r'''<#
.SYNOPSIS doubao-market-hotspot repeatable commands
.DESCRIPTION Premarket(7:50) and closing(19:45) data collection.
#>
param([Parameter(Position=0)][ValidateSet("premarket","closing","serve","list","help")][string]$Action="help")
$ROOT="PLACEHOLDER";$PY="C:\Users\malig\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe";$SD="$ROOT\scripts";$RD="$ROOT\reports";$WD="$ROOT\website"
function B($T){{$l="="*70;Write-Host "`n$l" -F Cyan;Write-Host " $T" -F Yellow;Write-Host "$l`n" -F Cyan}}
function S($M,$S="RUNNING"){{$m=@{{"RUNNING"="[>]";"OK"="[v]";"WARN"="[!]";"ERROR"="[x]"}};$p=$m[$S];if(!$p){{$p="[ ]"}};$c=switch($S){{"RUNNING"{{"DarkCyan"}}"OK"{{"Green"}}"WARN"{{"Yellow"}}"ERROR"{{"Red"}}default{{"Gray"}}}};Write-Host "$p $M" -F $c}}
function Pr(){{B "Premarket (7:50)";S "Check day..." "RUNNING";& $PY -c "import sys;sys.path.insert(0,'$SD');from collect_utils import is_trading_day;t,r=is_trading_day();print(r)";S "Collecting..." "RUNNING";& $PY "$SD\premarket_collect.py";if($LASTEXITCODE-eq0){{S "Done" "OK"}}else{{S "Failed" "ERROR"}}}}
function Cl(){{B "Closing (19:45)";S "Check day..." "RUNNING";& $PY -c "import sys;sys.path.insert(0,'$SD');from collect_utils import is_trading_day;t,r=is_trading_day();print(r)";S "Collecting..." "RUNNING";& $PY "$SD\closing_collect.py";if($LASTEXITCODE-eq0){{S "Done" "OK"}}else{{S "Failed" "ERROR"}}}}
function Sv(){{B "Website";S "http://localhost:8080" "RUNNING";Write-Host "  Ctrl+C to stop" -F DarkYellow;& $PY -m http.server 8080 -d "$WD"}}
function Ls(){{B "Reports";if(Test-Path $RD){{$a=(gci "$RD\*_premarket.json" -EA 0).Count;$b=(gci "$RD\*_closing.json" -EA 0).Count;Write-Host "  AM:$a PM:$b" -F Cyan;gci "$RD\*.json"|Sort Name -Desc|Select -First 20|%{{$t=if($_.Name-match"premarket"){{"AM"}}else{{"PM"}};$k=[math]::Round($_.Length/1KB,1);Write-Host "  [$t] $($_.Name) ($k KB)" -F Gray}};if((gci "$RD\*.json").Count-gt20){{Write-Host "  ... last 20" -F DarkGray}}}}else{{S "No reports" "WARN"}}}}
function Hp(){{B "Help";Write-Host "  premarket  Premarket (7:50)" -F Green;Write-Host "  closing    Closing (19:45)" -F Green;Write-Host "  serve      Start website" -F Green;Write-Host "  list       List reports" -F Green;Write-Host "  help       This help" -F Green}}
Set-Location $ROOT;switch($Action){{"premarket"{{Pr}}"closing"{{Cl}}"serve"{{Sv}}"list"{{Ls}}"help"{{Hp}}default{{Hp}}}};Write-Host ""
'''
content = tmpl.replace("PLACEHOLDER", base)
target = os.path.join(base, "commands.ps1")
with open(target, "w", encoding="utf-8") as f:
    f.write(content)
print("OK:" + target)
#encoding: utf-8
import os, sys
base = os.getcwd()
tmpl = r'''<#
.SYNOPSIS doubao-market-hotspot repeatable commands
.DESCRIPTION Premarket(7:50) and closing(19:45) data collection.
#>
param([Parameter(Position=0)][ValidateSet("premarket","closing","serve","list","help")][string]$Action="help")
$ROOT="PLACEHOLDER";$PY="C:\Users\malig\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe";$SD="$ROOT\scripts";$RD="$ROOT\reports";$WD="$ROOT\website"
function B($T){$l="="*70;Write-Host "`n$l" -F Cyan;Write-Host " $T" -F Yellow;Write-Host "$l`n" -F Cyan}
function S($M,$S="RUNNING"){$m=@{"RUNNING"="[>]";"OK"="[v]";"WARN"="[!]";"ERROR"="[x]"};$p=$m[$S];if(!$p){$p="[ ]"};$c=switch($S){"RUNNING"{"DarkCyan"}"OK"{"Green"}"WARN"{"Yellow"}"ERROR"{"Red"}default{"Gray"}};Write-Host "$p $M" -F $c}
function Pr(){B "Premarket (7:50)";S "Check day..." "RUNNING";& $PY -c "import sys;sys.path.insert(0,'$SD');from collect_utils import is_trading_day;t,r=is_trading_day();print(r)";S "Collecting..." "RUNNING";& $PY "$SD\premarket_collect.py";if($LASTEXITCODE-eq0){S "Done" "OK"}else{S "Failed" "ERROR"}}
function Cl(){B "Closing (19:45)";S "Check day..." "RUNNING";& $PY -c "import sys;sys.path.insert(0,'$SD');from collect_utils import is_trading_day;t,r=is_trading_day();print(r)";S "Collecting..." "RUNNING";& $PY "$SD\closing_collect.py";if($LASTEXITCODE-eq0){S "Done" "OK"}else{S "Failed" "ERROR"}}
function Sv(){B "Website";S "http://localhost:8080" "RUNNING";Write-Host "  Ctrl+C to stop" -F DarkYellow;& $PY -m http.server 8080 -d "$WD"}
function Ls(){B "Reports";if(Test-Path $RD){$a=(gci "$RD\*_premarket.json" -EA 0).Count;$b=(gci "$RD\*_closing.json" -EA 0).Count;Write-Host "  AM:$a PM:$b" -F Cyan;gci "$RD\*.json"|Sort Name -Desc|Select -First 20|%{$t=if($_.Name-match"premarket"){"AM"}else{"PM"};$k=[math]::Round($_.Length/1KB,1);Write-Host "  [$t] $($_.Name) ($k KB)" -F Gray};if((gci "$RD\*.json").Count-gt20){Write-Host "  ... last 20" -F DarkGray}}else{S "No reports" "WARN"}}
function Hp(){B "Help";Write-Host "  premarket  Premarket (7:50)" -F Green;Write-Host "  closing    Closing (19:45)" -F Green;Write-Host "  serve      Start website" -F Green;Write-Host "  list       List reports" -F Green;Write-Host "  help       This help" -F Green}
Set-Location $ROOT;switch($Action){"premarket"{Pr}"closing"{Cl}"serve"{Sv}"list"{Ls}"help"{Hp}default{Hp}};Write-Host ""
'''
content = tmpl.replace("PLACEHOLDER", base)
target = os.path.join(base, "commands.ps1")
with open(target, "w", encoding="utf-8") as f:
    f.write(content)
print("OK:" + target)
