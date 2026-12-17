"""报价反馈试验。进入脚本目录后 python -B delay.py 只重算原模型 base、joint。
新版由上层程序调用 run(cases)，每项是 (case, year, evaluate, initial_z, direct_z)。
evaluate 接受一组对数报价，返回 23 项当年对数残差。直接解只在最终核对时读取。
"""
import csv
from collections import deque
from pathlib import Path
from model import SCALE, path, np

OUT = Path(__file__).resolve().parent / 'results'
TOL, LIMIT = 1e-9, 4000
GAIN = .6 * SCALE


def norm(x):
    return float(np.max(np.abs(x)))


def trial(item, method, delay):
    case, year, evaluate, initial, direct = item
    z = np.array(initial, dtype=float, copy=True)
    calls = rejected = steps = 0
    lag = delay + 1
    peak = 0.

    def send(point):
        nonlocal calls
        calls += 1
        return calls, point, np.asarray(evaluate(point), dtype=float)

    # Each packet is an immutable quote. The stale pipeline starts by repeating
    # the opening quote; the first response becomes available at tick 1+delay.
    queue = deque()
    if method == 'stale':
        for _ in range(delay):
            queue.append(send(z))
    packet = send(z)
    history = []
    while True:
        if method == 'stale':
            queue.append(packet)
            version, quote, F = queue.popleft()
        else:
            version, quote, F = packet
            assert version == calls and np.array_equal(z, quote)
        err = norm(F)
        peak = max(peak, err)
        if not np.isfinite(err) or err > 5 or norm(z) > 6:
            stop = 'guard'
            break
        if err < TOL:
            # Even the old procedure may adopt a tested quote; never certify
            # an untested latest quote on the strength of an earlier reply.
            z = quote
            stop = 'ok'
            break
        if steps >= LIMIT:
            stop = 'limit'
            break
        residual = GAIN * F
        plain = z + residual
        accepted = None
        if method == 'aa':
            history = (history + [(z, residual)])[-9:]
            if len(history) >= 2:
                points, displacements = zip(*history)
                dz = np.diff(points, axis=0).T
                dr = np.diff(displacements, axis=0).T
                coef = np.linalg.lstsq(dr, residual, rcond=1e-10)[0]
                candidate = plain - (dz + dr) @ coef
                if norm(candidate - z) < .65:
                    check = send(candidate)
                    if norm(check[2]) < 1.15 * err:
                        accepted = check  # reuse this version's complete reply
                    else:
                        rejected += 1
        packet = accepted if accepted is not None else send(plain)
        z = packet[1]
        steps += 1
    # Drain all packets, including discarded ones. Then independently re-query
    # the selected point once without using the reference solution to adjust it.
    work_ticks = calls + delay if method == 'stale' else calls * lag
    final = norm(send(z)[2])
    diff = norm(z - direct)
    success = stop == 'ok' and final < TOL and diff < 1e-6
    if stop == 'ok' and not success:
        stop = 'mismatch'
    return dict(case=case, year=year, method=method, delay=delay, status=stop,
                success=int(success), updates=steps, evals=calls, rejected=rejected,
                ticks=work_ticks + lag, residual=final, max_log_diff=diff, peak=peak)


def write(name, rows):
    with (OUT / (name + '.csv')).open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def run(cases, *, reference=False):
    cases = list(cases)
    if not cases:
        raise ValueError('empty cases')
    rows, summary = [], []
    for method, delay in [('stale', 1), ('sync', 1), ('aa', 1), ('aa', 2)]:
        with np.errstate(all='ignore'):
            part = [trial(item, method, delay) for item in cases]
        rows.extend(part)
        for name in ['ALL', *dict.fromkeys(x['case'] for x in part)]:
            sub = [x for x in part if name == 'ALL' or x['case'] == name]
            passed = [x for x in sub if x['success']]
            s = dict(case=name, method=method, delay=delay, n=len(sub),
                     successes=len(passed), success_rate=len(passed)/len(sub))
            for k in ['updates', 'evals', 'ticks']:
                s[k + '_all_total'] = sum(x[k] for x in sub)
                s[k + '_ok_median'] = np.median([x[k] for x in passed]) if passed else ''
                s[k + '_ok_max'] = max((x[k] for x in passed), default='')
            for k in ['residual', 'max_log_diff']:
                s[k + '_ok_max'] = max((x[k] for x in passed), default='')
            summary.append(s)
    prefix = 'delay_reference' if reference else 'delay'
    OUT.mkdir(exist_ok=True)
    write(prefix, rows)
    write(prefix + '_summary', summary)
    return rows


if __name__ == '__main__':
    tests = []

    def collect(row, details, st, nxt, evaluate):
        if row['year'] >= 2026:
            tests.append((row['case'], row['year'], evaluate, st['z'].copy(), nxt['z'].copy()))

    for scenario in ['base', 'joint']:
        path(scenario, hook=collect)
    run(tests, reference=True)
