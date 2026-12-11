import unittest

import deadlock as dl
import disk_scheduling as disk
import game_engine as g
import process_monitoring as mon


class ScenarioTests(unittest.TestCase):
    def test_deterministic_and_valid(self):
        for d in g.DIFFICULTIES:
            for seed in range(1, 25):
                self.assertEqual(g.cpu_scenario(d, seed), g.cpu_scenario(d, seed))
                s = g.cpu_scenario(d, seed)
                self.assertTrue(all(p["bt"] >= 1 and p["at"] >= 0 for p in s["procs"]))
                self.assertGreaterEqual(len(s["procs"]), 4)
                m = g.mem_scenario(d, seed)
                self.assertTrue(2 <= m["best_frames"] <= m["max_frames"])
                b = g.banker_scenario(d, seed)
                self.assertEqual(dl.validate_system(b["alloc"], b["max"], b["avail"]), [])
                k = g.disk_scenario(d, seed)
                self.assertEqual(disk.parse_requests(" ".join(map(str, k["requests"])), k["low"], k["high"])[1], [])

    def test_best_choice_gets_three_stars(self):
        for d in g.DIFFICULTIES:
            for seed in range(1, 10):
                s = g.cpu_scenario(d, seed)
                best, choices = g.cpu_best(s["procs"])
                a, q = choices[0]
                r = g.cpu_evaluate(s, d, a, q)
                self.assertEqual(r["stars"], 3)
                self.assertEqual(r["points"], round(100 * g.MULTIPLIER[d]))
                k = g.disk_scenario(d, seed)
                _, dc = g.disk_best(k)
                self.assertEqual(g.disk_evaluate(k, d, *dc[0])["stars"], 3)

    def test_worse_choice_scores_less(self):
        s = g.cpu_scenario("Hard", 1)
        worst = max(g.cpu_options(), key=lambda o: g.cpu.simulate(o[0], s["procs"], o[1])["avg_wt"])
        r = g.cpu_evaluate(s, "Hard", *worst)
        self.assertLess(r["points"], 200)
        self.assertLess(r["stars"], 3)

    def test_memory_scoring(self):
        s = g.mem_scenario("Medium", 1)
        ok = g.mem_evaluate(s, "Medium", "Optimal", s["best_frames"])
        self.assertTrue(ok["met"])
        self.assertEqual(ok["stars"], 3)
        low = g.mem_evaluate(s, "Medium", "FIFO", 1)
        self.assertFalse(low["met"])
        self.assertEqual(low["stars"], 0)
        more = g.mem_evaluate(s, "Medium", "Optimal", s["max_frames"])
        self.assertTrue(more["met"] and more["stars"] in (1, 2))


class BankerGameTests(unittest.TestCase):
    def _game(self, safe):
        for seed in range(1, 200):
            sc = g.banker_scenario("Medium", seed)
            gm = g.banker_new_game(sc)
            if gm["truth_safe"] == safe:
                return gm
        self.fail("no scenario found")

    def test_perfect_safe_run(self):
        gm = self._game(True)
        truth = dl.safety_analysis(gm["alloc"], gm["max"], gm["work"])
        for i in truth["sequence"]:
            ok, _ = g.banker_pick(gm, i)
            self.assertTrue(ok)
        self.assertTrue(gm["finished"])
        self.assertEqual(gm["outcome"], "safe")
        res = g.banker_result(gm, "Medium")
        self.assertEqual((res["stars"], res["points"]), (3, 150))

    def test_unsafe_requires_declaration(self):
        gm = self._game(False)
        while g.banker_runnable(gm):
            self.assertTrue(g.banker_pick(gm, g.banker_runnable(gm)[0])[0])
        self.assertFalse(gm["finished"])
        ok, _ = g.banker_declare_unsafe(gm)
        self.assertTrue(ok)
        self.assertEqual(gm["outcome"], "unsafe")
        self.assertEqual(g.banker_result(gm, "Easy")["stars"], 3)

    def test_mistakes_cost_points(self):
        gm = self._game(True)
        bad = [i for i in range(len(gm["need"])) if not dl.fits(gm["need"][i], gm["work"])]
        if bad:
            self.assertFalse(g.banker_pick(gm, bad[0])[0])
            self.assertEqual(gm["mistakes"], 1)
        self.assertFalse(g.banker_declare_unsafe(gm)[0])          # still runnable processes
        self.assertEqual(g.banker_result(gm, "Easy")["points"], 100 - 20 * gm["mistakes"])


class ProfileTests(unittest.TestCase):
    def test_xp_levels_and_no_farming(self):
        p = g.new_profile()
        r1 = g.record_challenge(p, "cpu", "Easy", "cpu|Easy|1", 80, 2)
        self.assertEqual(r1["xp_gain"], 80)
        r2 = g.record_challenge(p, "cpu", "Easy", "cpu|Easy|1", 80, 2)       # same scenario, same score
        self.assertEqual(r2["xp_gain"], 0)
        r3 = g.record_challenge(p, "cpu", "Easy", "cpu|Easy|1", 100, 3)
        self.assertEqual(r3["xp_gain"], 20)
        self.assertEqual(p["xp"], 100)
        self.assertEqual((g.level_of(0), g.level_of(119), g.level_of(120)), (1, 1, 2))
        self.assertEqual(g.rank_of(0), "Rookie")
        self.assertIn("scheduler_ace", p["achievements"])

    def test_achievements(self):
        p = g.new_profile()
        self.assertEqual(g.record_simulation(p, "cpu")["new"], ["first_boot"])
        self.assertEqual(g.record_simulation(p, "cpu")["xp_gain"], 0)
        for m in ("mem", "dead", "disk"):
            g.record_simulation(p, m)
        self.assertIn("full_tour", g.record_simulation(p, "mon")["new"])
        self.assertIn("analyst", g.record_simulation(p, "cpu", compared=True)["new"])
        for i in range(3):
            res = g.record_challenge(p, "mem", "Hard", f"mem|Hard|{i}", 100, 2)
        self.assertIn("hot_streak", p["achievements"])
        self.assertIn("hard_mode", p["achievements"])
        g.record_challenge(p, "mem", "Hard", "x", 10, 0)
        self.assertEqual(p["streak"], 0)
        self.assertGreaterEqual(g.completed_missions(p), 1)

    def test_monitor_questions(self):
        snap = {"procs": [{"pid": 1, "ppid": 0, "user": "r", "stat": "S", "cpu": 0, "mem": 5.0, "name": "alpha"},
                          {"pid": 2, "ppid": 0, "user": "r", "stat": "S", "cpu": 0, "mem": 1.0, "name": "beta"},
                          {"pid": 3, "ppid": 0, "user": "r", "stat": "R", "cpu": 0, "mem": 0.5, "name": "gamma"}],
                "disks": [{"filesystem": "a", "size": "1G", "used": "1", "avail": "1", "use_pct": 80, "mount": "/"},
                          {"filesystem": "b", "size": "1G", "used": "1", "avail": "1", "use_pct": 10, "mount": "/tmp"}]}
        qs = g.monitor_questions(snap, "Hard", 1)
        self.assertEqual([q["id"] for q in qs], ["top_mem", "top_state", "top_disk"])
        self.assertEqual(qs[0]["answer"], "alpha")
        self.assertEqual(qs[1]["answer"], "S")
        self.assertEqual(qs[2]["answer"], "/")
        for q in qs:
            self.assertIn(q["answer"], q["options"])
            self.assertEqual(len(q["options"]), len(set(q["options"])))
        full = g.monitor_evaluate(qs, {q["id"]: q["answer"] for q in qs}, "Hard")
        self.assertEqual((full["stars"], full["points"]), (3, 200))
        self.assertEqual(g.monitor_evaluate(qs, {}, "Easy")["stars"], 0)
        self.assertEqual(g.monitor_questions({}, "Hard", 1), [])


if __name__ == "__main__":
    unittest.main()
