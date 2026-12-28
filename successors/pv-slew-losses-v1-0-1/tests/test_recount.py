"""Regression for a full export run with a partial profile coefficient."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from recount import check, corrected


class RecountTests(unittest.TestCase):
    def test_zero_loss_at_partial_profile_is_full_export(self):
        run = {"date":"fixture","start_quarter":0,"target_mW_bins":100,
               "unbuffered_loss_mW_bins":0,
               "results":{"capped":{"81/100":{"coefficient_ticks":[8,9],
                                              "necessary_loss_Wh":"0","witness_loss_Wh":"0"}}}}
        parent = {"rows":[run],"summary":{"capped":{"81/100":{
            "full_runs_witnessed":0,"full_runs_open":1,"full_runs_excluded":0}}}}
        summary,changed = corrected(parent,10)
        self.assertEqual(summary["capped"]["81/100"]["full_runs_witnessed"],1)
        self.assertEqual(check(parent,10,{"summary":summary,"added_full_runs":changed})["run_cases_checked"],1)
