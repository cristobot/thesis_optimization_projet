# Campagne CP-SAT a 60 s sur toutes les instances (methode 3, exploratoire).
# Duree : environ 32 minutes (30 instances x 60 s).
# Regle : AUCUN autre calcul lourd pendant le run (les temps muraux seraient fausses).

$instanceIds = (Import-Csv results\runs.csv | Select-Object -ExpandProperty instance_id -Unique) | Sort-Object
$n = ($instanceIds | Measure-Object).Count

Write-Host ""
Write-Host "Campagne CP-SAT : $n instances, 60 s chacune (environ $([math]::Round($n * 1.1)) minutes)." -ForegroundColor Cyan
Write-Host "Laisse tourner sans lancer d'autre calcul lourd." -ForegroundColor Cyan
Write-Host ""

$k = 0
foreach ($i in $instanceIds) {
    $k++
    Write-Host ""
    Write-Host "=== [$k/$n] $i ===" -ForegroundColor Yellow
    python scripts\cpsat_bound.py --instance $i --time 60
}

Write-Host ""
Write-Host "Campagne terminee : $n instances dans results\cpsat\. Dis 'c'est fini' a l'assistant." -ForegroundColor Green
