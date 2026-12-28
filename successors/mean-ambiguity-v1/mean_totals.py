"""Shared serialization and integer aggregation;not an independent arithmetic proof."""
import hashlib
from fractions import Fraction as Q
import mean_records as record
class Aggregate:
    def __init__(self):self.hours=0;self.incident=Q(0);self.values={};self.digest=hashlib.sha256()
    def push(self,stamp,values,roots,cert):
        self.hours+=1;self.incident+=sum(values[:3]);self.digest.update(record.encoded([stamp,roots,cert]))
        for k,pair in cert.items():
            slot=self.values.setdefault(k,[0,0]);slot[0]+=pair[0];slot[1]+=pair[1]
    def result(self):return {'hours':self.hours,'incident_POA_Wh_m2_exact':str(self.incident),'certificate_sha256':self.digest.hexdigest(),'energy_microWh':self.values}
