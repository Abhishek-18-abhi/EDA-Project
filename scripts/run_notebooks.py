from pathlib import Path
import nbformat
from nbclient import NotebookClient
from jupyter_client import KernelManager
import os
root=Path(__file__).resolve().parents[1]
for p in sorted((root/'notebooks').glob('*.ipynb')):
    nb=nbformat.read(p,as_version=4)
    km = KernelManager(kernel_name='python3', transport='ipc' if os.name!='nt' else 'tcp')
    NotebookClient(nb, km=km,timeout=180,kernel_name='python3',resources={'metadata':{'path':str(root)}}).execute()
    nbformat.write(nb,p)
    print('Executed:',p.name,flush=True)
