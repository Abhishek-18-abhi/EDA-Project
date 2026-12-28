"""Execute notebook cells in-process for environments without kernel sockets.
Captures stdout, rich tables and figures, saving outputs in the notebook.
"""
import os
from pathlib import Path
import nbformat
from IPython.core.interactiveshell import InteractiveShell
from IPython.utils.capture import capture_output
from matplotlib_inline.backend_inline import configure_inline_support
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
for p in sorted((ROOT/'notebooks').glob('*.ipynb')):
    shell=InteractiveShell.instance()
    shell.reset(new_session=True)
    import matplotlib
    matplotlib.use("module://matplotlib_inline.backend_inline")
    configure_inline_support(shell, "module://matplotlib_inline.backend_inline")
    nb=nbformat.read(p,as_version=4); seq=0
    for c in nb.cells:
        if c.cell_type!='code':continue
        seq+=1
        with capture_output(stdout=True,stderr=True,display=True) as captured:
            res=shell.run_cell(c.source,store_history=False)
        if not res.success:raise RuntimeError(f"{p.name} cell {seq}: {res.error_before_exec or res.error_in_exec}")
        c.execution_count=seq;c.outputs=[]
        if captured.stdout:c.outputs.append(nbformat.v4.new_output('stream',name='stdout',text=captured.stdout))
        if captured.stderr:c.outputs.append(nbformat.v4.new_output('stream',name='stderr',text=captured.stderr))
        for item in captured.outputs:c.outputs.append(nbformat.v4.new_output('display_data',data=item.data,metadata=item.metadata))
    nbformat.write(nb,p)
    print("Verified and populated:",p.name,flush=True)
