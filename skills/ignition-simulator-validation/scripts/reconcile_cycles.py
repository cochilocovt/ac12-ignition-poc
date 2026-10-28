"""Offline reconciliation of source acquisition events and persisted cycle rows.

Inputs are snapshots, never live PLCs or gateways. Source JSON requires
baseline_counter, endpoint_counter, block_start_ms, restored_ms and events.
Each event requires counter, previous_counter, run_id, sample_at_ms, quality_code, is_good,
initial_change and missed_events. DB JSON is a row list requiring counter,
run_id, sample_at_ms, quality_code, source_good, row_id; ingested_at_ms is optional.
The epoch is continuous and increments by one. Other counter contracts need a
different reconciliation policy; do not manufacture observations to fit this one.
"""
import argparse
import collections
import json
from pathlib import Path

def reconcile(source, rows, max_capture_delay_ms=5000):
    events = source['events']
    acquired = [e for e in events if e['is_good'] is True and e['quality_code'] == 192 and e['initial_change'] is False]
    expected = {e['counter'] for e in acquired}
    good_rows = [r for r in rows if r['quality_code'] == 192 and r['source_good'] is True]
    actual = {r['counter'] for r in good_rows}
    counts = collections.Counter(r['counter'] for r in rows)
    ids = collections.Counter(r['row_id'] for r in rows)
    source_by_counter = {e['counter']: e for e in acquired}
    deltas = [r['sample_at_ms'] - source_by_counter[r['counter']]['sample_at_ms']
              for r in good_rows if r['counter'] in source_by_counter]
    arrivals = [int(r['ingested_at_ms']) for r in good_rows if r.get('ingested_at_ms') is not None]
    source_runs = {e['run_id'] for e in acquired}
    row_runs = {r['run_id'] for r in rows}
    epoch_counters = set(range(source['baseline_counter'] + 1, source['endpoint_counter'] + 1))
    chain = source['baseline_counter']
    chain_valid = True
    for event in acquired:
        chain_valid &= event['previous_counter'] == chain and event['counter'] == chain + 1
        chain = event['counter']
    source_times = [e['sample_at_ms'] for e in acquired]
    capture_times = [r['sample_at_ms'] for r in sorted(good_rows,key=lambda r:r['counter'])]
    baseline = source.get('baseline')
    baseline_valid = baseline is None or (
        baseline['counter'] == source['baseline_counter']
        and baseline['run_id'] in source_runs
        and baseline['sample_at_ms'] <= source['block_start_ms']
        and baseline['is_good'] is True and baseline['quality_code'] == 192
    )
    report = {
        'baseline_counter': source['baseline_counter'],
        'endpoint_counter': source['endpoint_counter'],
        'counter_increment': source['endpoint_counter'] - source['baseline_counter'],
        'acquired_good_events': len(acquired),
        'acquired_distinct_counters': len(expected),
        'database_rows': len(rows),
        'database_distinct_good_counters': len(actual),
        'missing_counters': sorted(expected - actual),
        'unexpected_counters': sorted(actual - expected),
        'duplicate_counters': {str(k): v for k, v in counts.items() if v > 1},
        'duplicate_row_ids': {k: v for k, v in ids.items() if v > 1},
        'bad_quality_rows': len(rows) - len(good_rows),
        'source_missed_events': sum(bool(e['missed_events']) for e in events),
        'single_matching_run': len(source_runs) == 1 and source_runs == row_runs,
        'row_ids_match_run_and_counter': all(r['row_id'] == str(r['run_id']) + ':' + str(r['counter']) for r in rows),
        'counters_match_declared_epoch': expected == epoch_counters,
        'source_counter_chain_valid': chain_valid and chain == source['endpoint_counter'],
        'baseline_record_matches_epoch': baseline_valid,
        'source_and_capture_times_increase': all(b > a for a,b in zip(source_times,source_times[1:])) and all(b > a for a,b in zip(capture_times,capture_times[1:])),
        'source_events_inside_window': all(source['block_start_ms'] < e['sample_at_ms'] <= source['restored_ms'] for e in acquired),
        'capture_delay_limit_ms': max_capture_delay_ms,
        'sample_times_match_source_window': len(deltas) == len(good_rows) and all(0 <= d <= max_capture_delay_ms for d in deltas),
        'group_minus_source_sample_ms_min': min(deltas) if deltas else None,
        'group_minus_source_sample_ms_max': max(deltas) if deltas else None,
        'last_arrival_after_restore_ms': max(arrivals) - source['restored_ms'] if arrivals else None,
        'sample_times_precede_arrival': all(r['sample_at_ms'] <= int(r['ingested_at_ms']) for r in good_rows if r.get('ingested_at_ms') is not None),
    }
    report['cycle_records_pass'] = (
        len(events) == len(acquired) == len(expected) == report['counter_increment']
        and not report['source_missed_events']
        and report['single_matching_run'] and report['row_ids_match_run_and_counter']
        and report['counters_match_declared_epoch'] and report['source_counter_chain_valid']
        and report['baseline_record_matches_epoch'] and report['source_and_capture_times_increase']
        and report['source_events_inside_window'] and report['sample_times_match_source_window']
        and len(rows) == len(actual) == len(expected)
        and not report['missing_counters'] and not report['unexpected_counters']
        and not report['duplicate_counters'] and not report['duplicate_row_ids']
        and not report['bad_quality_rows'] and report['sample_times_precede_arrival']
    )
    return report

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('rows', type=Path)
    p.add_argument('--output', type=Path)
    p.add_argument('--max-capture-delay-ms', type=int, default=5000,
                   help='Maximum allowed group-capture delay after source observation, default 5000. Choose from the tested scheduling contract.')
    args = p.parse_args()
    if args.max_capture_delay_ms < 0:
        p.error('--max-capture-delay-ms must be nonnegative')
    report = reconcile(json.loads(args.source.read_text(encoding='utf-8-sig')), json.loads(args.rows.read_text(encoding='utf-8-sig')), args.max_capture_delay_ms)
    text = json.dumps(report, indent=2)
    print(text)
    if args.output:
        args.output.write_text(text + '\n', encoding='utf-8')
    raise SystemExit(0 if report['cycle_records_pass'] else 1)
