import unittest
from unittest import mock

import cpu_scheduling as cpu
import deadlock as dl
import disk_scheduling as disk
import memory_management as mem
import process_monitoring as mon

SAMPLE = "P1 0 5 2\nP2 1 3 4\nP3 2 8 1\nP4 3 6 3"
BANK_A = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
BANK_M = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
QUEUE = [98, 183, 37, 122, 14, 124, 65, 67]


class CpuTests(unittest.TestCase):
    def setUp(self):
        self.p, errs = cpu.parse_process_text(SAMPLE, True)
        self.assertEqual(errs, [])

    def test_sample_averages(self):
        exp = {"FCFS": (5.75, 11.25), "SJF": (5.25, 10.75), "Priority": (7.75, 13.25), "Round Robin": (8.5, 14.0)}
        for a, (wt, tat) in exp.items():
            r = cpu.simulate(a, self.p, 3)
            self.assertAlmostEqual(r["avg_wt"], wt)
            self.assertAlmostEqual(r["avg_tat"], tat)

    def test_gantt_round_robin(self):
        g = cpu.simulate("Round Robin", self.p, 3)["gantt"]
        self.assertEqual(g, [("P1", 0, 3), ("P2", 3, 6), ("P3", 6, 9), ("P4", 9, 12), ("P1", 12, 14),
                             ("P3", 14, 17), ("P4", 17, 20), ("P3", 20, 22)])

    def test_single_process_and_idle(self):
        p, _ = cpu.parse_process_text("A 4 3")
        r = cpu.simulate("FCFS", p)
        self.assertEqual(r["gantt"], [("Idle", 0, 4), ("A", 4, 7)])
        self.assertEqual(r["rows"][0]["wt"], 0)

    def test_ties_use_arrival_then_input_order(self):
        p, _ = cpu.parse_process_text("A 0 4\nB 0 4\nC 0 2")
        self.assertEqual([x[0] for x in cpu.simulate("SJF", p)["gantt"]], ["C", "A", "B"])

    def test_rr_quantum_larger_than_burst_equals_fcfs_order(self):
        order = [x[0] for x in cpu.simulate("Round Robin", self.p, 50)["gantt"]]
        self.assertEqual(order, ["P1", "P2", "P3", "P4"])

    def test_invalid_inputs(self):
        bad = ["", "   \n ", "P1 0", "P1 a 3", "P1 -1 3", "P1 0 0", "P1 0 -2", "P1 0 3\nP1 1 2", "P1 0 3 x"]
        for text in bad:
            procs, errs = cpu.parse_process_text(text)
            self.assertTrue(errs, text)
            self.assertEqual(procs, [])
        self.assertTrue(cpu.parse_process_text("P1 0 3", True)[1])          # priority required
        self.assertTrue(cpu.validate_quantum(0))
        self.assertTrue(cpu.validate_quantum(-1))

    def test_states(self):
        r = cpu.simulate("FCFS", self.p)
        self.assertEqual(cpu.states_at(r, 0)["P2"], "Not arrived")
        self.assertEqual(cpu.states_at(r, 1)["P2"], "Ready")
        s = cpu.states_at(r, 6)
        self.assertEqual((s["P1"], s["P2"], s["P3"]), ("Terminated", "Running", "Ready"))
        self.assertTrue(all(v == "Terminated" for v in cpu.states_at(r, 22).values()))


class MemoryTests(unittest.TestCase):
    def test_textbook_totals(self):
        self.assertEqual([mem.simulate(a, REFS, 3)["faults"] for a in mem.ALGORITHMS], [15, 12, 9])

    def test_proposal_example(self):
        r = mem.simulate("FIFO", [1, 2, 1, 3], 2)
        self.assertEqual((r["faults"], r["hits"]), (3, 1))
        self.assertEqual(r["steps"][3]["evicted"], 1)

    def test_boundaries(self):
        for a in mem.ALGORITHMS:
            self.assertEqual(mem.simulate(a, [4, 4, 4], 1)["faults"], 1)
            self.assertEqual(mem.simulate(a, [1, 2, 3, 1, 2, 3], 5)["faults"], 3)   # frames >= distinct pages
            self.assertEqual(mem.simulate(a, [5], 2)["faults"], 1)

    def test_invalid(self):
        for t in ["", "  ", "a b", "1 -2 3", "1.5"]:
            self.assertTrue(mem.parse_reference_string(t)[1], t)
        self.assertTrue(mem.parse_reference_string(" ".join(["1"] * 51))[1])
        for f in (0, -1, 11):
            self.assertTrue(mem.validate_frames(f))


class DeadlockTests(unittest.TestCase):
    def test_safe(self):
        r = dl.safety_analysis(BANK_A, BANK_M, [3, 3, 2])
        self.assertTrue(r["safe"])
        self.assertEqual(r["sequence"], [1, 3, 4, 0, 2])
        self.assertEqual(r["need"][0], [7, 4, 3])
        self.assertEqual(r["final_work"], [10, 5, 7])
        # replaying the sequence must be valid
        work = [3, 3, 2]
        for i in r["sequence"]:
            self.assertTrue(dl.fits(r["need"][i], work))
            work = [work[j] + BANK_A[i][j] for j in range(3)]

    def test_unsafe(self):
        r = dl.safety_analysis(BANK_A, BANK_M, [0, 1, 1])
        self.assertFalse(r["safe"])
        self.assertEqual(r["stuck"], [0, 2, 4])

    def test_edge_cases(self):
        self.assertTrue(dl.safety_analysis([[1]], [[1]], [0])["safe"])          # zero need
        self.assertTrue(dl.safety_analysis([[0]], [[2]], [1])["safe"] is False)  # single process, can't finish

    def test_validation(self):
        self.assertTrue(dl.parse_matrix("", "Allocation")[1])
        self.assertTrue(dl.parse_matrix("1 a", "Allocation")[1])
        self.assertTrue(dl.parse_matrix("1 -1", "Allocation")[1])
        self.assertTrue(dl.parse_vector("1 2\n3 4", "Available")[1])
        self.assertTrue(dl.validate_system([[1, 2]], [[1]], [1, 1]))            # dimension mismatch
        self.assertTrue(dl.validate_system([[3]], [[2]], [1]))                  # allocation > maximum
        with self.assertRaises(ValueError):
            dl.safety_analysis([[3]], [[2]], [1])


class DiskTests(unittest.TestCase):
    def test_sample_totals(self):
        got = {a: disk.simulate(a, 53, QUEUE, 0, 199, "up")["total"] for a in disk.ALGORITHMS}
        self.assertEqual(got, {"FCFS": 640, "SSTF": 236, "SCAN": 331, "C-SCAN": 382})
        self.assertEqual(disk.simulate("SCAN", 53, QUEUE, 0, 199, "down")["total"], 236)
        c = disk.simulate("C-SCAN", 53, QUEUE, 0, 199, "up")
        self.assertEqual((c["return_seek"], c["total_without_return"]), (199, 183))

    def test_edges(self):
        self.assertEqual(disk.simulate("FCFS", 50, [50], 0, 199)["total"], 0)
        self.assertEqual(disk.simulate("SSTF", 50, [40, 60], 0, 199)["order"], [40, 60])      # tie -> lower
        r = disk.simulate("SCAN", 50, [60, 70], 0, 199, "up")                                 # nothing below head
        self.assertEqual(r["path"], [50, 60, 70, 199])
        r = disk.simulate("C-SCAN", 100, [0, 199, 100], 0, 199, "up")
        self.assertEqual(r["order"], [100, 199, 0])
        self.assertEqual(disk.simulate("FCFS", 5, [5, 5, 9], 0, 20)["total"], 4)              # duplicates

    def test_validation(self):
        self.assertTrue(disk.parse_requests("", 0, 199)[1])
        self.assertTrue(disk.parse_requests("5 x", 0, 199)[1])
        self.assertTrue(disk.parse_requests("-5", 0, 199)[1])
        self.assertTrue(disk.parse_requests("250", 0, 199)[1])
        self.assertTrue(disk.validate_range(10, 10))
        self.assertTrue(disk.validate_range(-1, 10))
        self.assertTrue(disk.validate_head(300, 0, 199))


PS_TEXT = "  PID  PPID USER STAT %CPU %MEM COMMAND\n    1     0 root Ss    0.1  0.2 systemd\n  22  1 bob  R+  5.5 3.1 my app\n"
FREE_TEXT = "              total        used        free      shared  buff/cache   available\nMem:           1000         400         100          10         500         550\nSwap:           200          20         180\n"
DF_TEXT = "Filesystem Size Used Avail Use% Mounted on\n/dev/sda1 20G 10G 9G 53% /\ntmpfs 1G 0 1G 0% /mnt/my disk\n"


class MonitorTests(unittest.TestCase):
    def test_parsers(self):
        p = mon.parse_ps(PS_TEXT)
        self.assertEqual(p[1]["name"], "my app")                    # command names may contain spaces
        self.assertEqual(mon.sort_processes(p, "CPU %", 1)[0]["pid"], 22)
        f = mon.parse_free(FREE_TEXT)
        self.assertEqual((f["mem"]["total"], f["mem"]["available"], f["swap"]["used"]), (1000, 550, 20))
        d = mon.parse_df(DF_TEXT)
        self.assertEqual(d[1]["mount"], "/mnt/my disk")
        self.assertEqual(mon.state_counts(p), {"R": 1, "S": 1})

    def test_only_whitelisted_read_only_commands(self):
        self.assertEqual({c[0] for c in mon.COMMANDS.values()}, {"ps", "free", "df"})
        with self.assertRaises(mon.MonitorError):
            mon.run_command("rm")

    def test_failures_are_handled(self):
        with mock.patch("subprocess.run", side_effect=FileNotFoundError):
            snap, errs = mon.get_snapshot()
        self.assertEqual(len(errs), 3)
        with mock.patch("subprocess.run", side_effect=__import__("subprocess").TimeoutExpired("ps", 5)):
            self.assertTrue(mon.get_snapshot()[1])

    def test_live_snapshot_if_linux(self):
        snap, errs = mon.get_snapshot()
        if not errs:
            self.assertTrue(snap["procs"] and snap["mem"]["mem"]["total"] > 0 and snap["disks"])


if __name__ == "__main__":
    unittest.main()
