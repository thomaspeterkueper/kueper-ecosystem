import datetime as dt
import hashlib
import json
import unittest
from dataclasses import replace
from unittest import mock

import anthropic_direct as a

NOW = dt.datetime(2026, 12, 26, tzinfo=dt.timezone.utc)
END = NOW + dt.timedelta(days=1)
RATE = a.Rate("fixture-model", "fixture-rate", 1_000_000, 2_000_000, END)
POLICY = a.Policy("fixture-cycle", END, 1000, 100, 100, 1000, True)


class FakeAtomicGate:
    # Single-process fixture only; not a production persistence or concurrency proof.
    def __init__(self):
        self.state = {}
        self.events = []
        self.deny = False

    def reserve(self, **kw):
        self.events.append(("reserve", kw))
        if self.deny:
            return None
        key = kw["operation_id"]
        old = self.state.get(key)
        if old is not None:
            return key if old[0] == kw else None
        self.state[key] = (kw, "reserved")
        return key

    def begin_dispatch(self, key):
        self.events.append(("begin", key))
        kw, state = self.state[key]
        if state != "reserved":
            return False
        self.state[key] = (kw, "dispatching")
        return True

    def settle(self, key, actual, message_id):
        self.events.append(("settle", key, actual, message_id))
        kw, state = self.state[key]
        assert state == "dispatching" and actual <= kw["maximum_micro_usd"]
        self.state[key] = (kw, "settled")

    def mark_unknown(self, key):
        self.events.append(("unknown", key))
        kw, state = self.state[key]
        if state != "settled":
            self.state[key] = (kw, "unknown")


def reply():
    return {"type": "message", "model": "fixture-model", "id": "fixture-msg",
            "content": [{"type": "text", "text": "ok"}],
            "usage": {"input_tokens": 10, "output_tokens": 5}}


class DirectContractTest(unittest.TestCase):
    def setUp(self):
        self.gate = FakeAtomicGate()
        self.token = mock.Mock(return_value="fixture-token")
        self.transport = mock.Mock(return_value=reply())
        self.kw = dict(operation_id="attempt-1", prompt="fixture", model=RATE.model,
                       max_output_tokens=20, rate=RATE, policy=POLICY,
                       bound=a.TrustedInputBound(hashlib.sha256(a.build_body(RATE.model, "fixture", 20)).hexdigest(), 30),
                       budget=self.gate, token_supplier=self.token, transport=self.transport, now=NOW)

    def rejected(self, **changes):
        with self.assertRaises(a.Rejected):
            a.execute_text(**(self.kw | changes))
        self.token.assert_not_called()
        self.transport.assert_not_called()

    def test_default_disabled(self):
        self.rejected(policy=replace(POLICY, enabled=False))
        self.assertEqual(self.gate.events, [])

    def test_expired_cycle_and_rate(self):
        self.rejected(policy=replace(POLICY, cycle_end=NOW))
        self.rejected(rate=replace(RATE, valid_until=NOW))
        self.assertEqual(self.gate.events, [])

    def test_model_allowlist(self):
        self.rejected(model="other")
        self.assertEqual(self.gate.events, [])

    def test_body_bound_and_output_limit(self):
        self.rejected(prompt="changed")
        self.rejected(max_output_tokens=101)
        self.rejected(bound=replace(self.kw["bound"], maximum_tokens=101))
        self.assertEqual(self.gate.events, [])

    def test_cost_limit_and_reservation_denial(self):
        self.rejected(policy=replace(POLICY, max_call_micro_usd=1))
        self.gate.deny = True
        self.rejected()
        self.assertEqual([x[0] for x in self.gate.events], ["reserve"])

    def test_quote_ceiling(self):
        self.assertEqual(a.quote(replace(RATE, input_micro_usd_per_million=1, output_micro_usd_per_million=1), 1, 1), 2)

    def test_reservation_before_dispatch_and_settlement(self):
        def send(req):
            self.assertEqual([x[0] for x in self.gate.events], ["reserve", "begin"])
            self.assertEqual(req.full_url, a.API_URL)
            self.assertEqual(req.get_header("Authorization"), "Bearer fixture-token")
            self.assertEqual(json.loads(req.data)["max_tokens"], 20)
            self.assertEqual(set(json.loads(req.data)), {"model", "max_tokens", "messages"})
            return reply()
        self.transport.side_effect = send
        r = a.execute_text(**self.kw)
        self.assertEqual((r.text, r.micro_usd), ("ok", 20))
        self.assertEqual(self.gate.events[0][1]["maximum_micro_usd"], 70)
        self.assertEqual(self.gate.events[-1], ("settle", "attempt-1", 20, "fixture-msg"))

    def test_same_operation_cannot_dispatch_twice(self):
        a.execute_text(**self.kw)
        with self.assertRaises(a.Rejected):
            a.execute_text(**self.kw)
        self.transport.assert_called_once()

    def test_timeout_remains_unknown_and_not_retried(self):
        self.transport.side_effect = TimeoutError("do not expose fixture secret")
        with self.assertRaisesRegex(a.Uncertain, "reconciliation") as ctx:
            a.execute_text(**self.kw)
        self.assertNotIn("fixture", str(ctx.exception))
        self.assertEqual(self.gate.state["attempt-1"][1], "unknown")
        with self.assertRaises(a.Rejected):
            a.execute_text(**self.kw)
        self.transport.assert_called_once()

    def test_token_failure_is_conservative(self):
        self.token.side_effect = RuntimeError("private token failure")
        with self.assertRaises(a.Uncertain):
            a.execute_text(**self.kw)
        self.transport.assert_not_called()
        self.assertEqual(self.gate.state["attempt-1"][1], "unknown")

    def test_unexpected_usage_blocks_settlement(self):
        bad = reply()
        bad["usage"]["cache_creation_input_tokens"] = 1
        self.transport.return_value = bad
        with self.assertRaises(a.Uncertain):
            a.execute_text(**self.kw)
        self.assertEqual(self.gate.state["attempt-1"][1], "unknown")
        self.assertNotIn("settle", [x[0] for x in self.gate.events])

    def test_over_bound_usage_blocks_settlement(self):
        bad = reply()
        bad["usage"]["input_tokens"] = 31
        self.transport.return_value = bad
        with self.assertRaises(a.Uncertain):
            a.execute_text(**self.kw)
        self.assertEqual(self.gate.state["attempt-1"][1], "unknown")

    def test_settlement_failure_retains_reservation(self):
        self.gate.settle = mock.Mock(side_effect=RuntimeError("db unreachable"))
        with self.assertRaises(a.Uncertain):
            a.execute_text(**self.kw)
        self.assertEqual(self.gate.state["attempt-1"][1], "unknown")

    def test_transport_refuses_alternate_hosts_without_network(self):
        req = a.urllib.request.Request("https://example.invalid", data=b"{}", method="POST")
        with mock.patch.object(a.urllib.request, "build_opener") as opener:
            with self.assertRaises(a.Rejected):
                a.https_json(req)
            opener.assert_not_called()

if __name__ == "__main__":
    unittest.main()
