$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
.venv/Scripts/ruff check src scripts tests
if ($LASTEXITCODE) { throw 'Lint' }
.venv/Scripts/ruff format --check src scripts tests
if ($LASTEXITCODE) { throw 'Formato' }
.venv/Scripts/mypy src
if ($LASTEXITCODE) { throw 'Tipos' }
$before=$env:QT_SCALE_FACTOR
try {
    foreach ($scale in '1.25','1.5','2','1') {
        $env:QT_SCALE_FACTOR=$scale
        if ($scale -eq '1') { .venv/Scripts/python -m pytest -q }
        else { .venv/Scripts/python -m pytest tests/test_ui.py::test_flow -q }
        if ($LASTEXITCODE) { throw "Teste em escala $scale" }
    }
} finally { $env:QT_SCALE_FACTOR=$before }
