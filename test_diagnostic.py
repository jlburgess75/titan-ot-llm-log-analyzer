import unittest
from diagnostic import diagnose


def event(i,phase,value,**kw):
    return dict(dict(id=str(i),ts=f'2026-12-06T12:00:{i:02d}Z',bus='synthetic',device='demo',actor='operator',unit=1,reg=5,phase=phase,fc=6 if phase=='write' else 3,value=value,status='ok'),**kw)


def sequence(): return [event(1,'baseline',10),event(2,'write',20),event(3,'verify',20)]


def approval(decision='allow'):
    return dict(id='A1',bus='synthetic',device='demo',actor='operator',unit=1,reg=5,value=20,start='2026-12-06T12:00:00Z',end='2026-12-06T12:01:00Z',decision=decision)


class Tests(unittest.TestCase):
    def finding(self,events,approvals=(),window=30): return diagnose(events,approvals,window)['findings'][0]
    def test_verified(self): self.assertEqual(self.finding(sequence())['diagnosis'],'change_verified_in_telemetry')
    def test_unknown_authorization(self): self.assertEqual(self.finding(sequence())['authorization'],'unknown')
    def test_allow(self): self.assertEqual(self.finding(sequence(),[approval()])['authorization'],'approval_record_matched')
    def test_deny(self): self.assertEqual(self.finding(sequence(),[approval('deny')])['authorization'],'denial_record_matched')
    def test_conflict(self): self.assertEqual(self.finding(sequence(),[approval(),dict(approval('deny'),id='A2')])['authorization'],'unknown')
    def test_wrong_actor(self): self.assertEqual(self.finding(sequence(),[dict(approval(),actor='other')])['authorization'],'unknown')
    def test_missing_readback(self): self.assertEqual(self.finding(sequence()[:2])['diagnosis'],'verification_missing_or_failed')
    def test_mismatch(self): self.assertEqual(self.finding(sequence()[:2]+[event(3,'verify',10)])['diagnosis'],'readback_mismatch')
    def test_no_change(self): self.assertEqual(self.finding([event(1,'baseline',20)]+sequence()[1:])['diagnosis'],'target_already_present')
    def test_no_baseline(self): self.assertEqual(self.finding(sequence()[1:])['diagnosis'],'target_observed_baseline_unknown')
    def test_failed_write(self): self.assertEqual(self.finding([sequence()[0],event(2,'write',20,status='error'),sequence()[2]])['diagnosis'],'write_not_acknowledged')
    def test_stale(self): self.assertEqual(self.finding(sequence()[:2]+[event(40,'verify',20)])['diagnosis'],'verification_missing_or_failed')
    def test_other_unit(self): self.assertEqual(self.finding(sequence()[:2]+[event(3,'verify',20,unit=2)])['diagnosis'],'verification_missing_or_failed')
    def test_intervening_write(self): self.assertEqual(self.finding(sequence()[:2]+[event(3,'write',30),event(4,'verify',20)])['diagnosis'],'verification_missing_or_failed')
    def test_duplicate(self):
        with self.assertRaises(ValueError): diagnose(sequence()+[sequence()[0]])
    def test_invalid_value(self):
        with self.assertRaises(ValueError): diagnose([event(1,'write',65536)])
    def test_tied_timestamp(self): self.assertEqual(self.finding(sequence()[:2]+[event(3,'verify',20,ts=sequence()[1]['ts'])])['diagnosis'],'ambiguous_order')
    def test_alert_independent(self): self.assertTrue(self.finding(sequence(),[approval()])['register_5_alert'])
    def test_order_independent(self): self.assertEqual(diagnose(sequence()),diagnose(list(reversed(sequence()))))
    def test_expired_approval(self): self.assertEqual(self.finding(sequence(),[dict(approval(),end='2026-12-06T12:00:01Z')])['authorization'],'unknown')
    def test_failed_readback(self): self.assertEqual(self.finding(sequence()[:2]+[event(3,'verify',20,status='error')])['diagnosis'],'verification_missing_or_failed')
    def test_non_target(self): self.assertFalse(self.finding([dict(e,reg=6) for e in sequence()])['register_5_alert'])

if __name__=='__main__': unittest.main()
