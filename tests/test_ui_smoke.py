"""Smoke tests for main.py.

If Streamlit is installed, the real streamlit.testing AppTest runs the app. Otherwise a small
fake Streamlit (tests/fake_streamlit.py) drives every page and button flow, so Python errors
are caught even without a browser.
"""
import os
import runpy
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

try:
    from streamlit.testing.v1 import AppTest
    HAVE_STREAMLIT = True
except Exception:          # streamlit not installed
    HAVE_STREAMLIT = False


@unittest.skipUnless(HAVE_STREAMLIT, "streamlit is not installed")
class RealStreamlitTests(unittest.TestCase):
    def test_every_page_renders_without_exception(self):
        at = AppTest.from_file(os.path.join(ROOT, "main.py"), default_timeout=60).run()
        self.assertFalse(at.exception)
        nav = at.sidebar.radio[0]
        for option in nav.options:
            at.sidebar.radio[0].set_value(option).run()
            self.assertFalse(at.exception, option)
            self.assertFalse([m for m in at.markdown if "Something went wrong" in m.value], option)


@unittest.skipIf(HAVE_STREAMLIT, "real Streamlit available; fake not needed")
class FakeStreamlitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, ROOT)
        sys.path.insert(0, os.path.join(ROOT, "tests"))
        import fake_streamlit as fs
        cls.fs = fs
        sys.modules["streamlit"] = fs.ST
        import time
        time.sleep = lambda *_: None

    @classmethod
    def tearDownClass(cls):
        sys.modules.pop("streamlit", None)

    def setUp(self):
        st = self.fs.ST
        st.session_state.clear()
        st.OVERRIDES.clear()
        st.PRESSED.clear()
        st.TOASTS.clear()
        st.balloons_count = 0

    def run_app(self, pressed=(), overrides=None, nav=None):
        st = self.fs.ST
        st.HTML.clear()
        st.keys_seen.clear()
        st.PRESSED = set(pressed)
        st.OVERRIDES = dict(overrides or {})
        if nav:
            st.session_state["nav"] = nav
        runpy.run_path(os.path.join(ROOT, "main.py"))
        html = "\n".join(st.HTML)
        self.assertNotIn("Something went wrong", html)
        self.assertNotIn("Traceback", html)
        return html

    def test_all_pages_render(self):
        import main_nav
        for page in main_nav.NAV:
            html = self.run_app(nav=page)
            self.assertIn("OSLab", html)

    def test_cpu_flow(self):
        n = "1 \u00b7 CPU Scheduling"
        html = self.run_app(["cpu_run"], nav=n)
        self.assertIn("5.75", html)
        for algo in ("SJF", "Priority", "Round Robin"):
            html = self.run_app(["cpu_run"], {"cpu_algo": algo}, nav=n)
            self.assertIn("Average waiting time", html)
        html = self.run_app(["cpu_cmp"], nav=n)
        self.assertIn("Algorithm comparison", html)
        html = self.run_app(["cpu_run"], {"cpu_text": "P1 0 -4"}, nav=n)
        self.assertIn("Check your input", html)
        html = self.run_app(["cpu_run"], {"cpu_text": ""}, nav=n)
        self.assertIn("Check your input", html)
        html = self.run_app(["cpu_run"], {"cpu_algo": "Priority", "cpu_text": "P1 0 3"}, nav=n)
        self.assertIn("priority value is required", html)
        html = self.run_app(["cpu_run"], {"cpu_text": "P1 0 3\nP2 1 4", "cpu_algo": "FCFS"}, nav=n)
        self.assertIn("Total time", html)
        for diff in ("Easy", "Medium", "Hard"):
            for algo in ("FCFS", "Round Robin"):
                html = self.run_app([f"cpu_submit_{diff}"], {"cpu_diff": diff, f"cpu_ch_algo_{diff}": algo}, nav=n)
                self.assertIn("Best possible", html)
        self.assertGreater(self.fs.ST.session_state["profile"]["attempts"], 0)

    def test_memory_flow(self):
        n = "2 \u00b7 Memory Management"
        html = self.run_app(["mem_run"], nav=n)
        self.assertIn("Page faults", html)
        html = self.run_app(["mem_cmp"], {"mem_algo": "LRU"}, nav=n)
        self.assertIn("Algorithm comparison", html)
        for bad in ("", "a b c", "1 -2"):
            self.assertIn("Check your input", self.run_app(["mem_run"], {"mem_text": bad}, nav=n))
        self.assertIn("Page faults", self.run_app(["mem_run"], {"mem_text": "5", "mem_frames": 1}, nav=n))
        for diff in ("Easy", "Medium", "Hard"):
            for frames in (1, 3, 6):
                html = self.run_app([f"mem_submit_{diff}"], {"mem_diff": diff, f"mem_ch_frames_{diff}": frames}, nav=n)
                self.assertIn("Target", html)

    def test_deadlock_flow(self):
        n = "3 \u00b7 Deadlock Avoidance"
        html = self.run_app(["bank_run"], nav=n)
        self.assertIn("SAFE state", html)
        html = self.run_app(["bank_run"], {"bank_preset": "Unsafe variant (Available 0 1 1)"}, nav=n)
        self.assertIn("UNSAFE state", html)
        for bad in ({"bank_alloc": ""}, {"bank_alloc": "1 x"}, {"bank_avail": "1 2\n3 4"}, {"bank_max": "0 0 0\n0 0 0\n0 0 0\n0 0 0\n0 0 0"}):
            self.assertIn("Check your input", self.run_app(["bank_run"], bad, nav=n))
        # play the challenge: press every process repeatedly, then declare unsafe
        import game_engine as g
        for diff in ("Easy", "Medium", "Hard"):
            sid = g.scenario_id("dead", diff, 1)
            self.run_app([], {"dead_diff": diff}, nav=n)
            for _ in range(8):
                game = self.fs.ST.session_state["bank_games"][sid]
                if game["finished"]:
                    break
                can = g.banker_runnable(game)
                key = f"bank_pick_{sid}_{can[0]}" if can else f"bank_unsafe_{sid}"
                self.run_app([key], {"dead_diff": diff}, nav=n)
            html = self.run_app([], {"dead_diff": diff}, nav=n)
            self.assertTrue(self.fs.ST.session_state["bank_games"][sid]["finished"])
            self.assertIn("Score", html)
            # a wrong move on a fresh scenario
        self.run_app([f"bank_unsafe_{g.scenario_id('dead', 'Easy', 2)}"], {"dead_diff": "Easy"}, nav=n)

    def test_disk_flow(self):
        n = "4 \u00b7 Disk Scheduling"
        html = self.run_app(["disk_run"], nav=n)
        self.assertIn("Total head movement", html)
        for algo in ("SSTF", "SCAN", "C-SCAN"):
            for d in ("Up (towards higher cylinders)", "Down (towards lower cylinders)"):
                self.run_app(["disk_run"], {"disk_algo": algo, "disk_dir": d}, nav=n)
        self.assertIn("Algorithm comparison", self.run_app(["disk_cmp"], nav=n))
        for bad in ({"disk_reqs": ""}, {"disk_reqs": "5 x"}, {"disk_reqs": "500"}, {"disk_head": 300}, {"disk_high": 0}, {"disk_low": 300}):
            self.assertIn("Check your input", self.run_app(["disk_run"], bad, nav=n))
        self.assertIn("Total head movement", self.run_app(["disk_run"], {"disk_reqs": "53", "disk_head": 53, "disk_low": 0, "disk_high": 199}, nav=n))
        self.run_app([], {"disk_reqs": "98 183 37", "disk_head": 53, "disk_low": 0, "disk_high": 199}, nav=n)
        for diff in ("Easy", "Medium", "Hard"):
            for algo in ("FCFS", "SCAN"):
                html = self.run_app([f"disk_submit_{diff}"], {"disk_diff": diff, f"disk_ch_algo_{diff}": algo}, nav=n)
                self.assertIn("Best possible", html)

    def test_monitoring_flow(self):
        n = "5 \u00b7 Linux Monitoring"
        html = self.run_app(nav=n)
        self.assertIn("Running processes", html)
        self.run_app(["mon_refresh"], {"mon_sort": "Memory %", "mon_limit": 10}, nav=n)
        self.run_app(["mon_refresh"], {"mon_sort": "PID"}, nav=n)
        import game_engine as g
        for diff in ("Easy", "Medium", "Hard"):
            sid = g.scenario_id("mon", diff, 1)
            self.run_app([f"mon_start_{diff}"], {"mon_diff": diff}, nav=n)
            html = self.run_app([f"mon_submit_{diff}"], {"mon_diff": diff}, nav=n)
            self.assertIn("Answer every question first", html)
            qs = self.fs.ST.session_state["mon_games"][sid]["questions"]
            answers = {f"mon_q_{sid}_{q['id']}": q["answer"] for q in qs}
            html = self.run_app([f"mon_submit_{diff}"], {"mon_diff": diff, **answers}, nav=n)
            self.assertIn("Correct:", html)
        self.assertGreaterEqual(self.fs.ST.balloons_count, 1)

    def test_progress_reset_and_help(self):
        self.run_app(["cpu_run"], nav="1 \u00b7 CPU Scheduling")
        html = self.run_app(nav="Progress & Achievements")
        self.assertIn("Mission board", html)
        self.assertIn("First Boot", html)
        with self.assertRaises(self.fs.RerunException):
            self.run_app(["reset_btn"], {"reset_confirm": True}, nav="Progress & Achievements")
        self.assertEqual(self.fs.ST.session_state["profile"]["xp"], 0)
        self.assertIn("not an operating system", self.run_app(nav="Help & About").lower().replace("is not an operating system", "not an operating system"))

    def test_home_buttons_navigate(self):
        self.run_app(["go_disk"], nav="Mission Control")
        self.assertEqual(self.fs.ST.session_state["nav"], "4 \u00b7 Disk Scheduling")


if __name__ == "__main__":
    unittest.main()
