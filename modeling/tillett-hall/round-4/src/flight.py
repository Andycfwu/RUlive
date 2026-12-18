from site4146 import *
import laspy,hashlib
Path('.work').mkdir(exist_ok=True)
def run():
    frames=[]
    hashes={}
    for j,r in enumerate(rows(M/'coverage.csv')):
        k=r['tile']
        fp=(Path('../../../phase-1a/cache') if j<2 else shared)/(k+'.laz')
        with fp.open('rb') as f: hashes[k]=hashlib.file_digest(f,'sha256').hexdigest()
        assert hashes[k] in (shared/'extract.log').read_text()
        with laspy.open(fp) as f:
            assert f.header.parse_crs().sub_crs_list[0].to_epsg()==6527
            for a in f.chunk_iterator(650000):
                e=np.asarray(a.x)*1200/3937;n=np.asarray(a.y)*1200/3937
                mask=(e>155375)&(e<155501)&(n>187380)&(n<187504)&(np.asarray(a.withheld)==0)
                if mask.any():
                    names=['classification','point_source_id','scan_angle','intensity','return_number','number_of_returns','gps_time','overlap','synthetic']
                    frames.append(np.column_stack([e[mask],n[mask],np.asarray(a.z)[mask]*1200/3937,*[np.asarray(a[m])[mask] for m in names],np.full(mask.sum(),j)]))
        print(k,flush=True)
    q=np.vstack(frames)
    np.save('.work/all.npy',q)
    Path('flight-hashes.json').write_text(json.dumps(hashes,indent=2))
if __name__=='__main__':run()
