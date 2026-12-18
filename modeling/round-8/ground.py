"""Shared read-only query against the released, finished Livingston mesh."""
import json, math, os, sys
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def _mesh():
    # site8 imports earlier scripts which change cwd at import. Restore the caller's cwd.
    old, paths = Path.cwd(), sys.path.copy()
    try:
        sys.path.insert(0, str(HERE))
        from workspace import ROOT
        sys.path.insert(0, str(ROOT / 'master-round-8/tools'))
        import site8
        from board import verify
        path = ROOT / verify()['campus_glb']
        return site8.surface(path), site8.offset
    finally:
        os.chdir(old)
        sys.path[:] = paths

def sample(e, n, *, layer=None):
    """EPSG:6526 metres -> highest NAVD88 metres and all distinct layer hits.

    With layer=, only that exact exported name is eligible. Multiple heights
    on the same layer may signal a step or stacked surface. Inspect hits.
    """
    import shapely as sh
    import numpy as np
    if not math.isfinite(e) or not math.isfinite(n):
        raise ValueError('Use finite absolute State Plane coordinates')
    surf, offset = _mesh()
    q = np.array([e,n])-offset
    ids = surf.tree.query(sh.Point(q),predicate='intersects')
    z = surf.t[ids,2,2]+((q-surf.t[ids,2,:2])*surf.slope[ids]).sum(1)
    pairs = sorted({(round(float(h),6),str(surf.names[i])) for i,h in zip(ids,z)
                    if layer is None or layer==surf.names[i]},reverse=True)
    if not pairs:
        return {'H':None,'mesh':None,'hits':[]}
    return {'H':pairs[0][0],'mesh':pairs[0][1],'hits':pairs}

if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('E',type=float)
    parser.add_argument('N',type=float)
    parser.add_argument('--layer')
    args=parser.parse_args()
    print(json.dumps(sample(args.E,args.N,layer=args.layer),ensure_ascii=False))
