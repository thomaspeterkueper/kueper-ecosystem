"""Offline standard library tests; no host, network, scheduler or DB."""
import unittest
from reconcile_local_job import Read, ReadState as R, State, reconcile, bounded_read

H="a"*64
J="cafe-v020"
F=frozenset({"a.glb", "b.png"})
GOOD={"job":J,"generator_sha256":H,"files":{f:{"sha256":H} for f in F}}
HASH={f:H for f in F}
MISSING=Read(R.MISSING)
DOWN=Read(R.TRANSIENT)

class Contract(unittest.TestCase):
    def check(self, receipt=MISSING, hashes=MISSING, task=MISSING):
        return reconcile(job_id=J, source_hash=H, expected_files=F,
                         receipt=receipt, verified_hashes=hashes, task=task)
    def test_completed_after_disconnect(self):
        self.assertEqual(self.check(Read(R.OK, GOOD), Read(R.OK, HASH), MISSING).state, State.VERIFIED)
    def test_transport_timeout_unknown(self):
        self.assertEqual(self.check(DOWN, task=Read(R.OK,"terminal_failure")).state, State.UNKNOWN)
    def test_missing_task_is_not_failure(self):
        self.assertEqual(self.check().state, State.UNKNOWN)
    def test_running(self):
        self.assertEqual(self.check(task=Read(R.OK,"running")).state, State.RUNNING)
    def test_explicit_local_failure(self):
        self.assertEqual(self.check(task=Read(R.OK,"terminal_failure")).state, State.FAILED)
    def test_success_without_receipt_unknown(self):
        self.assertEqual(self.check(task=Read(R.OK,"terminal_success")).state, State.UNKNOWN)
    def test_pending_hashes(self):
        self.assertEqual(self.check(Read(R.OK,GOOD),DOWN).state, State.VERIFY_PENDING)
    def test_hash_conflict(self):
        self.assertEqual(self.check(Read(R.OK,GOOD),Read(R.OK,{"a.glb":H})).state, State.QUARANTINE)
    def test_wrong_job(self):
        self.assertEqual(self.check(Read(R.OK,dict(GOOD,job="other"))).state, State.QUARANTINE)
    def test_wrong_source(self):
        self.assertEqual(self.check(Read(R.OK,dict(GOOD,generator_sha256="b"*64))).state, State.QUARANTINE)
    def test_task_conflict(self):
        self.assertEqual(self.check(Read(R.OK,GOOD),Read(R.OK,HASH),Read(R.OK,"running")).state, State.QUARANTINE)
    def test_retry_once(self):
        calls=[]
        def read(): calls.append(1);return DOWN
        self.assertEqual(bounded_read(read,lambda:True), DOWN)
        self.assertEqual(len(calls),2)
    def test_no_retry_on_denied(self):
        def nope(): self.fail("must not reconnect")
        self.assertEqual(bounded_read(lambda:Read(R.DENIED),nope).state,R.DENIED)
    def test_reconnect_not_available(self):
        calls=[]
        def read(): calls.append(1);return DOWN
        self.assertEqual(bounded_read(read,lambda:False),DOWN)
        self.assertEqual(len(calls),1)
if __name__=="__main__": unittest.main()
