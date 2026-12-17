import runpy
import unittest
from pathlib import Path


def load_guard():
    path = Path(__file__).resolve().parents[1] / "skills/retry-guard/scripts/guarded_reads.py"
    return runpy.run_path(str(path))


guard = load_guard()
Read = guard["Read"]
Stopped = guard["BatchStopped"]
Temporary = guard["TemporaryReadError"]
run = guard["guarded_reads"]


def same(item, value):
    return item == value


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.calls = []

    def test_shared_path_stops_first_of_eight_without_prefetch(self):
        def read(item):
            self.calls.append(item)
            raise FileNotFoundError("sample private path")
        with self.assertRaises(Stopped) as err:
            run(range(8), read, same, notice=self.events.append)
        self.assertEqual((self.calls, err.exception.attempts), ([0], 1))
        self.assertEqual(len(self.events), 1)
        self.assertNotIn("private", self.events[0])

    def test_optional_warning_across_batches_keeps_results(self):
        seen = set()
        def read(item):
            self.calls.append(item)
            return Read(item, optional_warning="optional-hook")
        for batch in (range(3), range(3, 8)):
            self.assertEqual(run(batch, read, same, warned=seen, notice=self.events.append), list(batch))
        self.assertEqual((self.calls, len(self.events)), (list(range(8)), 1))

    def test_two_transient_failures_stop_without_third(self):
        def read(item):
            self.calls.append(item)
            raise Temporary(2)
        delays = []
        with self.assertRaises(Stopped) as err:
            run(range(8), read, same, notice=self.events.append, wait=delays.append)
        self.assertEqual((self.calls, delays, err.exception.attempts), ([0, 0], [2], 2))
        self.assertEqual(len(self.events), 1)

    def test_safe_read_recovers_once(self):
        def read(item):
            self.calls.append(item)
            if len(self.calls) == 1:
                raise Temporary(1)
            return Read(item)
        self.assertEqual(run([1, 2], read, same, wait=self.events.append), [1, 2])
        self.assertEqual((self.calls, self.events), ([1, 1, 2], [1]))

    def test_unknown_or_excessive_delay(self):
        for delay in (None, -1, 0, 61, float("nan"), True):
            def read(item):
                raise Temporary(delay)
            with self.assertRaises(Stopped) as err:
                run(range(2), read, same, notice=self.events.append, wait=self.fail)
            self.assertEqual(err.exception.attempts, 1)

    def test_verify_before_next_and_resume(self):
        def read(item):
            self.calls.append(item)
            return Read(item if self.calls != [1, 2, 3] else -1)
        items = [1, 2, 3, 4]
        with self.assertRaises(Stopped) as err:
            run(items, read, same, notice=self.events.append)
        stop = err.exception
        self.assertEqual((stop.index, stop.verified), (2, (1, 2)))
        rest = run(items[stop.index:], read, same)
        self.assertEqual(list(stop.verified) + rest, items)
        self.assertEqual(self.calls, [1, 2, 3, 3, 4])

    def test_success_code_alone_cannot_override_protection_or_invalid_data(self):
        for reply in (Read(1, protection_missing=True, optional_warning="optional-hook"),
                      Read(1, code=3), Read(2), Read(1, code=False), None):
            with self.assertRaises(Stopped) as err:
                run([1, 2], lambda i: reply, same, notice=self.events.append)
            self.assertEqual((err.exception.attempts, err.exception.verified), (1, ()))

    def test_normal_progress_and_empty(self):
        def read(i):
            return Read(i)
        for items in ([], [20, 45, 80, 100]):
            self.assertEqual(run(iter(items), read, same, notice=self.events.append), items)
        self.assertEqual(self.events, [])

    def test_parser_error_does_not_retry(self):
        def check(i, x):
            raise Temporary(2)
        with self.assertRaises(Stopped) as err:
            run(range(5), Read, check, notice=self.events.append, wait=self.fail)
        self.assertEqual(err.exception.attempts, 1)
