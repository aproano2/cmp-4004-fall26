# Full benchmark (Windows PowerShell). Resumable: re-run it after an interruption.
# Main model: qwen2.5:7b -> results/ ; model-size comparison: qwen2.5:3b -> results/3b/
$ErrorActionPreference = "Continue"  # PS 5.1 treats any stderr text (e.g. pandas warnings) as fatal under "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)  # project root; this script lives in code/
.\.venv\Scripts\Activate.ps1
New-Item -ItemType Directory -Force logs | Out-Null

python code/run_benchmark.py --arm classical *>> logs/classical.log

$env:LLM_MODEL = "qwen2.5:7b"
python code/run_benchmark.py --arm hybrid --seeds 0 1 2 *>> logs/7b_hybrid.log
python code/run_benchmark.py --arm llm --style cot --seeds 0 1 2 *>> logs/7b_llm.log
python code/run_benchmark.py --arm hybrid --phrasing unseen --limit 5 --seeds 0 1 2 *>> logs/7b_hybrid_unseen.log
python code/run_benchmark.py --arm hybrid --levels K6 K9 --limit 10 --seeds 0 1 2 --noloc --norepair *>> logs/7b_hybrid_noloc.log
python code/run_benchmark.py --arm hybrid --hybrid whole --limit 5 --seeds 0 1 2 *>> logs/7b_hybrid_whole.log

$env:LLM_MODEL = "qwen2.5:3b"
python code/run_benchmark.py --arm hybrid --seeds 0 1 2 --out results/3b *>> logs/3b_hybrid.log
python code/run_benchmark.py --arm llm --style cot --seeds 0 1 2 --out results/3b *>> logs/3b_llm.log

python code/analyze.py *>> logs/analyze.log
"DONE" | Out-File logs/DONE.txt
