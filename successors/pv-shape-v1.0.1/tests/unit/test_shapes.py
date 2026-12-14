"""Exact small controls for partial orders and degenerate inputs."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import audit
import record
import study

FAMILIES={f.name:f for f in record.FAMILIES}


def rows(values):
    return [record.Row(i,'authored',Q(g),Q(w),Q(0),Q(d),()) for i,(g,w,d) in enumerate(values)]


class ShapeTest(unittest.TestCase):
    def estimate(self,case,family):
        sample=rows(case)
        f=FAMILIES[family]
        error,fit,proof,pairs=study.solve(sample,f)
        audit.check_lower({'lower_certificate':proof},{r.source_row:r for r in sample},f,error)
        return error,fit,proof,pairs

    def test_actual_parent_has_distinct_study_and_audit_statuses(self):
        self.assertEqual(record.parent()['status'],'COMPLETE_CONDITIONAL_MODEL_CLASS_PROOF')

    def test_weighted_order_pair(self):
        err,fit,_,_=self.estimate([(3,2,9),(1,1,1)],'monotone_wind_coefficient')
        self.assertEqual(err,Q(3,2))
        self.assertEqual(fit,{0:Q(15,2),1:Q(5,2)})

    def test_tied_wind_bidirectional_constraint(self):
        err,fit,proof,count=self.estimate([(10,1,1),(5,1,4)],'arbitrary_wind_coefficient')
        self.assertEqual((err,count),(Q(7,3),2))
        self.assertEqual(proof['source_rows'],[1,0])

    def test_dark_and_negative_floors(self):
        x=self.estimate([(0,1,5),(2,0,-4)],'joint_order_rise')
        self.assertEqual((x[0],x[2]['kind']),(5,'ZERO_IRRADIANCE'))
        y=self.estimate([(0,1,1),(2,0,-4)],'joint_order_rise')
        self.assertEqual((y[0],y[2]['kind']),(4,'NEGATIVE_RISE'))

    def test_joint_shape_requires_cross_input_order(self):
        case=[(100,3,19),(200,2,7)]
        self.assertEqual(self.estimate(case,'joint_order_rise')[0],6)
        for f in ('arbitrary_static_rise','irradiance_order_rise','wind_order_rise'):
            self.assertEqual(self.estimate(case,f)[0],0)

    def test_incomparable_product_points(self):
        case=[(100,1,19),(200,2,7)]
        self.assertEqual(self.estimate(case,'joint_order_rise')[0],0)

    def test_static_equivalence_uses_both_coordinates(self):
        case=[(100,1,2),(100,1,6),(200,1,70)]
        self.assertEqual(self.estimate(case,'arbitrary_static_rise')[0],2)

    def test_exact_zero_error_and_only_dark(self):
        self.assertEqual(self.estimate([(1,2,2),(2,3,4)],'constant_coefficient')[0],0)
        self.assertEqual(self.estimate([(0,1,-3)],'monotone_wind_coefficient')[0],3)

    def test_independent_product_prefix_checks_order_and_count(self):
        groups={():{(1,1):(Q(2),Q(2),2),(1,3):(Q(4),Q(4),1),
            (2,2):(Q(2),Q(1),1),(2,3):(Q(4),Q(0),1)}}
        self.assertEqual(audit.check_order(groups,2),(4,10))
        groups[()][(2,2)]=(Q(1),Q(1),1)
        with self.assertRaisesRegex(ValueError,'least order-respecting'):
            audit.check_order(groups,2)


if __name__=='__main__':
    unittest.main()
