"""Versioned signed-decimal display correction;original exact study/CSVs retained."""
import argparse
from fractions import Fraction as Q
from pathlib import Path
import analyze_poa_bridge as first

record = first.record; OUT = first.OUT
FREEZE, ACQUISITION, STUDY, AUDIT = first.FREEZE, first.ACQUISITION, first.STUDY, first.AUDIT


def signed(q, upper=False):
    x = Q(q)*1000; n = -((-x.numerator)//x.denominator) if upper else x.numerator//x.denominator
    whole, part = divmod(abs(n), 1000)
    return ('-' if n < 0 else '')+str(whole)+'.'+str(part).zfill(3)


def interval(pair):
    return '['+signed(Q(pair[0], 1000000000))+', '+signed(Q(pair[1], 1000000000), True)+']'


def analyze():
    result, tables, payloads = first.analyze()
    retained = record.load(OUT/'poa-bridge-analysis.json')
    assert record.encoded(result) == (OUT/'poa-bridge-analysis.json').read_bytes()
    replacements = []; failed = []
    names = [('baseline_net_kWh', 'baseline_net_AC_W'), ('cooling_net_kWh', 'cooling_net_AC_W'), ('paired_gain_kWh', 'paired_gain'),
             ('lambda0_gain_kWh', 'lambda0_paired_gain'), ('lambda1_gain_kWh', 'lambda1_paired_gain')]
    for display, row in zip(result['display'], tables['poa-bridge-years.csv'], strict=True):
        shown = dict(display)
        for key, prefix in names:
            pair = [row[prefix+'_microWh_'+s] for s in ('lo', 'hi')]
            old = list(map(Q, display[key].strip('[]').split(', ')))
            lo, hi = (Q(v, 1000000000) for v in pair)
            if not old[0] <= lo <= hi <= old[1]: failed.append({'site_id': row['site_id'], 'year': row['year'], 'field': key, 'bad_display': display[key]})
            shown[key] = interval(pair); a, b = map(Q, shown[key].strip('[]').split(', '))
            assert a <= lo <= hi <= b and lo-a < Q(1, 1000) and b-hi < Q(1, 1000)
        replacements.append(shown)
    assert failed
    result.update(display=replacements, analysis_version='en01/poa-mean-bridge-analysis/1.0.1', postprocessor_sha256=record.sha(Path(__file__)),
                  original_display_analysis_sha256=record.sha(OUT/'poa-bridge-analysis.json'), original_display_enclosure_failures=len(failed),
                  correction='Signed decimal formatting now applies sign after absolute divmod. Original wrong displays and first analysis retained. Scientific freeze,raw sources,study,audit and exact integer CSVs unchanged;no new GET or model fit.')
    return result, tables, payloads, failed


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--check', action='store_true'); a = p.parse_args(); result, tables, payloads, failed = analyze()
    for name, raw in payloads.items(): assert (OUT/name).read_bytes() == raw
    for q, expected in [('-.00001', '[-0.001, 0.000]'), ('-1.2345', '[-1.235, -1.234]'), ('1.2345', '[1.234, 1.235]')]:
        assert '['+signed(q)+', '+signed(q, True)+']' == expected
    refusal = {'status': 'RETAINED_PRESENTATION_FAILURE', 'original_analysis_sha256': record.sha(OUT/'poa-bridge-analysis.json'),
               'failed_display_enclosures': failed, 'model_bounds_changed': False, 'new_source_GETs': 0, 'successor_analysis': 'poa-bridge-analysis-v1.0.1.json'}
    for name, obj in [('poa-bridge-display-first-refusal.json', refusal), ('poa-bridge-analysis-v1.0.1.json', result)]:
        if a.check: assert (OUT/name).read_bytes() == record.encoded(obj)
        else: record.write(OUT/name, obj)
    print({'status': 'PASS', 'retained_bad_display_enclosures': len(failed), 'outward_display_enclosures_checked': 45, 'display': result['display']})
