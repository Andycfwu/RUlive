"""Dry-run the coordination checks without reserving real assignments or touching any master."""
import csv,json,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import board as b
from ground import sample

class Contract(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(b.verify(), b.snapshot())
        with patch.object(b,'sha',return_value='stale'),self.assertRaisesRegex(ValueError,'Protected files'):
            b.verify()

    def test_contact_replay(self):
        pts=b.read(b.ROOT/'master-round-8/assets/readback.csv')
        for r in pts:
            s=sample(float(r['E']),float(r['N']))
            self.assertIsNotNone(s['H'])
            self.assertLess(abs(s['H']-float(r['H'])),.001)
        print(len(pts),'released floor samples reproduced')
        self.assertIsNone(sample(1.,1.)['H'])
        self.assertIsNone(sample(155138.4547,187803.76975,layer='invalid')['H'])
        self.assertAlmostEqual(sample(155138.4547,187803.76975,layer='Commons / Plaza')['H'],35.123984,places=5)
        with self.assertRaises(ValueError):sample(float('nan'),1)

    def test_branch_ownership(self):
        from workspace import tree, branch, check_tree, CHECKOUT
        owners={v['owner'] for v in b.TASKS.values()}
        self.assertEqual(owners,set(b.PLAN['worktrees']))
        self.assertEqual(len({tree(o) for o in owners}),len(owners))
        self.assertEqual(len({branch(o) for o in owners}),len(owners))
        for o in owners:
            if CHECKOUT!=tree(o):
                with self.assertRaisesRegex(ValueError,'Expected'):check_tree(o)

    def test_wave_two(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(b,'WORK',Path(tmp)):
            k='S02'
            b.claim(k)
            d=b.packet(k)
            with (d/'findings.csv').open('a') as f:
                csv.writer(f).writerow(['S02-001','test','01','site','unknown','fixture','test','check'])
            (d/'HANDOFF.md').write_text('Test')
            with self.assertRaisesRegex(ValueError,'Missing handoff'):b.inspect(k)
            for name in b.TASKS[k]['required']:(d/name).write_text('fixture')
            study=d/'study.glb'
            study.write_bytes(b'invalid header'*3)
            with self.assertRaisesRegex(ValueError,'Invalid study'):b.inspect(k)
            study.write_bytes(b.struct.pack('<4sII',b'glTF',2,24)+bytes(12))
            self.assertIn('study.glb',b.inspect(k))
            study.rename(d/'copy.glb')
            with self.assertRaisesRegex(ValueError,'Evidence only'):b.inspect(k)

    def test_packets(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(b,'WORK',Path(tmp)):
            k='S01'
            b.claim(k)
            with self.assertRaises(FileExistsError):b.claim(k)
            d=b.WORK/k
            with self.assertRaises(ValueError):b.submit(k)
            (d/'HANDOFF.md').write_text('Test only')
            test=['S01-001','test','01','site','unknown','fixture','test','check']
            def findings(*rows):
                with (d/'findings.csv').open('w') as f:csv.writer(f).writerows([b.FIELDS,*rows])
            findings(test,test)
            with self.assertRaisesRegex(ValueError,'Duplicate'):b.submit(k)
            findings(test)
            (d/'model.glb').touch()
            with self.assertRaisesRegex(ValueError,'Evidence only'):b.submit(k)
            (d/'model.glb').unlink()
            original=(d/'ticket.json').read_text()
            (d/'ticket.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'Stale'):b.submit(k)
            (d/'ticket.json').write_text(original)
            with patch.dict(b.PLAN,vertical='unknown'),self.assertRaisesRegex(ValueError,'Stale'):
                b.submit(k)
            b.submit(k)
            (d/'.DS_Store').touch()
            b.status()
            (d/'HANDOFF.md').write_text('edit')
            with self.assertRaisesRegex(ValueError,'Changed after'):b.status()
            b.claim('G01')
            test[0]='G01-001'
            d=b.WORK/'G01'
            findings(test)
            with self.assertRaisesRegex(ValueError,'priority point'):b.submit('G01')

if __name__=='__main__':unittest.main()
