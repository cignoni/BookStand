from model import mesh, Path, sys
import os,subprocess,tempfile
h=float(sys.argv[1])
folder=Path(tempfile.mkdtemp(prefix='stand07-'))
print(folder,flush=True)
os.chdir(folder)
mesh(h,2 if "--double" in sys.argv else 1)
for name in ['grip','slide']:
    with open(name+'.log','w') as log:
        subprocess.run([os.environ.get('CCX','ccx'),name],stdout=log,stderr=subprocess.STDOUT,
                       env=dict(os.environ,OMP_NUM_THREADS='3',OPENBLAS_NUM_THREADS='1'),check=True)
    assert 'Job finished' in Path(name+'.log').read_text()
    print(name,'finished',flush=True)
