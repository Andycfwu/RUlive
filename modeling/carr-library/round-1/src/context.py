"""Review context only. Preserve the actual faces of the fit export."""
from mesh import *
from contact import site
group("ReadOnlyFit")
for n,t in site(FIT):
    face('Lawn' if 'Lawn' in n else 'Paving' if 'Walk' in n else 'Pavers',*(t if np.linalg.det(t[:2,:2]-t[2:,:2])>0 else t[::-1]))
write('previews/FitGround.glb','CONTEXT')
