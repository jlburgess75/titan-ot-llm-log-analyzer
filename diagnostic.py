"""Offline Modbus telemetry diagnostic engine. No device or network access."""
import argparse
import json
from datetime import datetime
from collections import defaultdict, Counter
from pathlib import Path


def timestamp(s):
    t = datetime.fromisoformat(s.replace('Z', '+00:00'))
    if t.tzinfo is None:
        raise ValueError('timestamp must include timezone')
    return t


def validate(e):
    for k in ('id', 'bus', 'device', 'actor', 'phase', 'status'):
        if not isinstance(e[k], str) or not e[k].strip():
            raise ValueError(f'invalid {k}')
    timestamp(e['ts'])
    for k, low, high in [('unit',1,247), ('reg',0,65535), ('value',0,65535)]:
        if type(e[k]) is not int or not low <= e[k] <= high:
            raise ValueError(f'invalid {k}')
    if e['phase'] not in ('baseline','write','verify') or type(e['fc']) is not int or e['fc'] != (6 if e['phase']=='write' else 3):
        raise ValueError('invalid phase/function code')
    if e['status'] not in ('ok','error','unknown'):
        raise ValueError('invalid status')


def key(e):
    return tuple(e[k] for k in ('bus','device','unit','reg'))


def authorization(w, approvals):
    # Exact, externally supplied approval record; no actor authentication implied.
    matches = [a for a in approvals if all(a.get(k)==w[k] for k in ('bus','device','unit','reg','actor','value')) and timestamp(a['start']) <= timestamp(w['ts']) <= timestamp(a['end'])]
    decisions = {a['decision'] for a in matches}
    result = {'allow':'approval_record_matched','deny':'denial_record_matched'}.get(next(iter(decisions)), 'unknown') if len(decisions)==1 else 'unknown'
    return result, sorted(a['id'] for a in matches)


def diagnose(events, approvals=(), window=30):
    if type(window) is not int or window <= 0:
        raise ValueError('window must be positive integer seconds')
    ids=set()
    groups=defaultdict(list)
    for e in events:
        validate(e)
        if e['id'] in ids:
            raise ValueError('duplicate event id: '+e['id'])
        ids.add(e['id']); groups[key(e)].append(e)
    approval_ids=set()
    for a in approvals:
        validate(dict(a, ts=a['start'], phase='write', fc=6, status='ok'))
        if a['id'] in approval_ids or a['decision'] not in ('allow','deny') or timestamp(a['end']) < timestamp(a['start']):
            raise ValueError('invalid approval record')
        approval_ids.add(a['id'])
    results=[]
    for _, group in sorted(groups.items()):
        group.sort(key=lambda e:(timestamp(e['ts']), e['id']))
        times = [timestamp(e['ts']) for e in group]
        time_counts = Counter(times)
        for i,w in enumerate(group):
            if w['phase']!='write': continue
            t=times[i]
            # Do not cross intervening writes or reuse stale evidence.
            before=[]; after=[]
            for j in range(i-1,-1,-1):
                e=group[j]
                if e['phase']=='write': break
                if (t-times[j]).total_seconds()>window: break
                if e['phase']=='baseline': before.append(e); break
            for j in range(i+1,len(group)):
                e=group[j]
                if e['phase']=='write': break
                if (times[j]-t).total_seconds()>window: break
                if e['phase']=='verify': after.append(e); break
            b=before[0] if before else None; v=after[0] if after else None
            tied=time_counts[t]>1 or any(time_counts[timestamp(e['ts'])]>1 for e in (b,v) if e is not None)
            if tied: outcome='ambiguous_order'
            elif w['status']!='ok': outcome='write_not_acknowledged'
            elif not v or v['status']!='ok': outcome='verification_missing_or_failed'
            elif v['value']!=w['value']: outcome='readback_mismatch'
            elif not b or b['status']!='ok': outcome='target_observed_baseline_unknown'
            elif b['value']==w['value']: outcome='target_already_present'
            else: outcome='change_verified_in_telemetry'
            auth, aid=authorization(w, approvals)
            results.append({'write_id':w['id'], 'timestamp':w['ts'], 'asset':dict(zip(('bus','device','unit','reg'),key(w))), 'actor_claim':w['actor'], 'requested_value':w['value'], 'baseline_value':b['value'] if b and b['status']=='ok' else None, 'readback_value':v['value'] if v and v['status']=='ok' else None, 'write_status':w['status'], 'diagnosis':outcome, 'register_5_alert':w['reg']==5, 'authorization':auth, 'approval_ids':aid, 'evidence_ids':[e['id'] for e in (b,w,v) if e], 'limitations':['Telemetry is not independently authenticated; correlation does not prove causation or actor identity.']})
    return {'schema_version':'1.0','window_seconds':window,'input_event_count':len(events),'findings':sorted(results,key=lambda r:(timestamp(r['timestamp']),r['write_id']))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('events',type=Path); p.add_argument('--approvals',type=Path); p.add_argument('--output',type=Path); p.add_argument('--window',type=int,default=30)
    a=p.parse_args()
    try:
        events=[json.loads(line) for line in a.events.read_text(encoding='utf-8').splitlines() if line.strip()]
        approvals=json.loads(a.approvals.read_text(encoding='utf-8')) if a.approvals else []
        if not isinstance(approvals,list): raise ValueError('approvals must be a JSON array')
        output=json.dumps(diagnose(events,approvals,a.window),indent=2,allow_nan=False)+'\n'
        if a.output: a.output.write_text(output,encoding='utf-8')
        else: print(output,end='')
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        p.exit(2,f'Input error: {exc}\n')

if __name__=='__main__': main()
