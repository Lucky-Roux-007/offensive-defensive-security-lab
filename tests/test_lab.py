"""Loopback and offline tests. No VMs, privileges or third-party modules."""
import contextlib
import io
import json
from pathlib import Path
import socket
import sys
import tempfile
import threading
import unittest
from unittest.mock import Mock

KIT = Path(__file__).resolve().parents[1] / "lab-kit"
DET = KIT / "3-youssef-detection"
sys.path[:0] = [str(KIT / "4-yassine-honeypot"), str(DET)]
import honeypot as hp
import log_analyzer


class LabTests(unittest.TestCase):
    def test_log_failure_returns_capacity(self):
        log = Mock()
        log.write.side_effect = OSError("disk full")
        pot = hp.Honeypot({}, log, per_ip=1)
        pot.slots = threading.BoundedSemaphore(1)
        ip = "127.0.0.1"
        self.assertTrue(pot.reserve(ip))
        server, client = socket.socketpair()
        with client, contextlib.redirect_stderr(io.StringIO()) as errors:
            client.sendall(b"GET / HTTP/1.0\r\n\r\n")
            pot.handle(server, (ip, 1234), "http", 8080)
        self.assertIn("disk full", errors.getvalue())
        self.assertEqual(pot.active, {})
        self.assertTrue(pot.reserve(ip))
        pot.release(ip)

    def test_limits(self):
        pot = hp.Honeypot({}, None, per_ip=1)
        pot.slots = threading.BoundedSemaphore(2)
        self.assertTrue(pot.reserve("a"))
        self.assertFalse(pot.reserve("a"))
        self.assertTrue(pot.reserve("b"))
        self.assertFalse(pot.reserve("c"))
        pot.release("a")
        self.assertTrue(pot.reserve("c"))
        pot.release("b")
        pot.release("c")
        self.assertFalse(pot.active)

    def test_silent_client_does_not_block_second_client(self):
        log = Mock()
        done = threading.Event()
        log.write.side_effect = lambda event: done.set()
        pot = hp.Honeypot({"ftp": 0}, log, "127.0.0.1", timeout=5)
        pot.start()
        try:
            address = pot.listeners[0].getsockname()
            with socket.create_connection(address, timeout=2) as slow:
                self.assertTrue(slow.recv(128).startswith(b"220"))
                with socket.create_connection(address, timeout=2) as fast:
                    self.assertTrue(fast.recv(128).startswith(b"220"))
                    fast.sendall(b"QUIT\r\n")
                    self.assertTrue(fast.recv(128).startswith(b"530"))
                    self.assertTrue(done.wait(2))
                    self.assertEqual(log.write.call_args.args[0]["data"], "QUIT")
                done.clear()
            self.assertTrue(done.wait(2))
            self.assertEqual(log.write.call_count, 2)
        finally:
            pot.stop()

    def test_read_deadline(self):
        a, b = socket.socketpair()
        with a, b, self.assertRaises(socket.timeout):
            hp.receive(a, b"\n", 0)

    def test_redaction_and_length(self):
        raw = b"PASS example\r\nAuthorization: example\r\nCookie: example\r\n?token=example"
        self.assertNotIn("example", hp.clean(raw))
        self.assertEqual(len(hp.clean(b"a" * 2000)), hp.MAX_LOGGED)

    def test_json_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = hp.JsonLog(Path(tmp) / "events.json")
            workers = [threading.Thread(target=log.write, args=({"id": i},)) for i in range(20)]
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join()
            ids = [json.loads(line)["id"] for line in log.path.read_text().splitlines()]
            self.assertCountEqual(ids, range(20))

    def test_sample_analysis(self):
        events, errors = log_analyzer.load(DET / "sample_events.json")
        self.assertEqual(len(events), 9)
        self.assertEqual([n for n, _ in errors], [8, 10])
        rows = log_analyzer.scores(events, set(hp.REAL_PORTS.values()))
        self.assertEqual(rows[0][0], "192.0.2.10")
        self.assertEqual(rows[0][-1], 65.0)
