"""Run Streamlit interaction tests in a clean process after AST/audit loaders."""
import os,subprocess,sys
from pathlib import Path

def test_recovery_ui_interactions_in_isolated_process():
    result=subprocess.run([sys.executable,str(Path(__file__).with_name('recovery_ui_cases.py'))],
                          cwd=Path(__file__).parent,env={**os.environ,'PYTHONUTF8':'1'},capture_output=True,text=True,encoding='utf-8',timeout=90)
    assert result.returncode==0,result.stdout+result.stderr

