"""Acquisition windows for the actual clip, independent of publication dates."""
from site8 import *
import laspy
from datetime import datetime, timezone
from hashlib import file_digest
data=[]
for directory,tiles in [('phase-1a/cache',['H8D8','I8C5']),('research/livingston/_shared',['H8D12','I8C9'])]:
    for name in tiles:
        p=root/directory/(name+'.laz')
        with laspy.open(p) as reader:
            assert reader.header.global_encoding.gps_time_type.value==1
            start=np.inf;end=-np.inf;count=0;withheld=0;classes=Counter()
            for r in reader.chunk_iterator(1000000):
                e,n=r.x*(1200/3937)-155000,r.y*(1200/3937)-187000
                area=(e>-55)&(e<605)&(n>315)&(n<975)
                keep=area&(np.asarray(r.withheld)==0)
                withheld+=int(area.sum()-keep.sum())
                if keep.any():
                    t=r.gps_time[keep];start=min(start,t.min());end=max(end,t.max())
                    count+=len(t);labels,counts=np.unique(np.asarray(r.classification)[keep],return_counts=True)
                    classes.update(dict(zip(labels.astype(int),counts.astype(int))))
            def utc(t):return datetime.fromtimestamp(315964800+1000000000+t-18,timezone.utc).isoformat(timespec='seconds')
            data.append(dict(file=str(p.relative_to(root)),sha256=file_digest(p.open('rb'),'sha256').hexdigest(),start_UTC=utc(start),end_UTC=utc(end),points=count,withheld=withheld,ground=classes[2],unclassified=classes[1],buildings=classes[6]))
            print(name,count,withheld,utc(start),utc(end),flush=True)
assert sum(r['points'] for r in data)==len(np.load(work/'cloud.npy',mmap_mode='r'))
write('flights.csv',data)
