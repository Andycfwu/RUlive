"""Inventory exported exterior sill centers. Geometry counts are not field counts."""
import csv
from fit import triangles, np

def inventory(path):
    rows=[]
    for n,m,t in triangles(path):
        if n not in ('RUL_C_Upper','RUL_C_Joyce') or m!='RUL_C_Silver':
            continue
        for level in range(1,8):
            h=37.82 if level==1 else 41.87+3.25*(level-2)
            s=t[(abs(t[:,:,2]-h-.017)<1e-5).all(1)]
            if n=='RUL_C_Upper':
                runs=[('north',s[s[:,:,1].min(1)>54.5],0,[24,23,23,21,21,21,21][level-1]),
                      ('east',s[(s[:,:,0].min(1)>181)&(s[:,:,1].min(1)>10)],1,15)]
            else:
                runs=[('east-short',s[(s[:,:,0].min(1)>188)&(s[:,:,1].max(1)<10)],1,5 if level<=5 else 0)]
            for face,a,axis,count in runs:
                bounds=np.stack([a[:,:,axis].min(1),a[:,:,axis].max(1)],1)
                twins=bounds[bounds.mean(1).argsort()].reshape(-1,2,2)
                pairs=twins.mean(1)
                assert (np.ptp(twins,axis=1)<.02).all(), (face,level,pairs)
                status=('interpreted upper plan' if level>=4 and face!='east-short' else
                        'paired marks visible on L3 plan, position provisional' if level==3 and face!='east-short' else
                        'unverified return' if face=='east-short' else
                        'obscured or ambiguous on L1 plan' if level==1 else 'unverified L2')
                for lo,hi in pairs:
                    rows.append([face,level,h,'UV'[axis],round((lo+hi)/2,4),round(hi-lo,4),status])
    return sorted(rows)

rows=inventory('model.glb')
old=inventory('../round-3/model.glb')
assert [r for r in rows if r[0]!='north']==[r for r in old if r[0]!='north']
print('unchanged',len(set(map(tuple,old))&set(map(tuple,rows))))
with open('exterior.csv','w',newline='') as out:
    writer=csv.writer(out)
    writer.writerow(['wall','level','sill_H_m','axis','center_m','sill_span_m','evidence'])
    writer.writerows(rows)
print(len(rows),'remaining punched exterior sill stations')
