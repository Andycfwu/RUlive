"""Single-host observer. Never serve this process or its state directory over HTTP."""
from http.client import HTTPConnection, HTTPException
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

SERVICES = ('edge', 'redis', 'api', 'web', 'worker')
ROOT = Path('/var/lib/rulive-watch')
PUBLIC = ROOT / 'public'


def docker(*args, timeout=5):
    result = subprocess.run(['docker', *args], capture_output=True, text=True, timeout=timeout)
    return result.stdout if not result.returncode else ''


def write(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, separators=(',', ':'), allow_nan=False))
    temp.replace(path)


def inspect(ids):
    # Pin the exact release. Never adopt a replacement or a demo by name.
    if set(ids) != set(SERVICES) or len(set(ids.values())) != len(SERVICES) or not all(
            re.fullmatch('[a-f0-9]{64}', v) for v in ids.values()):
        raise ValueError('invalid release')
    fmt = '{{.Id}} {{.State.Status}} {{.State.Health.Status}} {{.RestartCount}}'
    result = docker('inspect', '-f', fmt, *ids.values())
    rows = {parts[0]: parts[1:] for parts in map(str.split, result.splitlines())}
    states = {}
    for key, cid in ids.items():
        status, health, restarts = rows.get(cid, ('unknown', 'unknown', '0'))
        states[key] = dict(status=health if status == 'running' else status,
                           restarts=int(restarts))
    # Restarting the gateway can strand healthy siblings in its old namespace.
    # Compare actual namespaces, even when every internal liveness probe passes.
    namespace = {}
    for key, cid in ids.items():
        if states[key]['status'] == 'healthy':
            namespace[key] = docker('exec', cid, 'readlink', '/proc/self/ns/net').strip()
    for key, value in namespace.items():
        if not value:
            states[key]['status'] = 'unknown'
        elif namespace.get('edge') and value != namespace['edge']:
            states[key]['status'] = 'disconnected'
    return states


def plan(states, blocked, attempts, now):
    # Docker requires three failed liveness probes. Feed readiness alone never
    # restarts a process. Recover the shared network namespace first.
    if blocked and states['worker']['status'] in ('unhealthy', 'healthy', 'starting', 'disconnected', 'unknown'):
        return 'worker', 'stop'
    for service in SERVICES:
        status = states[service]['status']
        if status in ('exited', 'unhealthy', 'disconnected') and not (blocked and service == 'worker'):
            recent = [t for t in attempts.get(service, []) if t > now - 900]
            if len(recent) < 3 and (not recent or now - recent[-1] >= 60):
                return service, 'start' if status == 'exited' else 'restart'
        if service == 'edge' and status != 'healthy':
            break
    return None


def diagnostics(ids, states):
    for service in ('worker', 'api'):
        if states[service]['status'] not in ('healthy', 'disconnected'):
            continue
        # monitor exits 1 on partial failure but still emits useful diagnostics.
        result = subprocess.run(['docker', 'exec', ids[service], 'node', 'scripts/monitor.mjs'],
                                capture_output=True, text=True, timeout=6)
        if result.stdout:
            return json.loads(result.stdout)
    return {}


def latency():
    # One loopback read through Nginx, Next and the shared snapshot cache.
    conn = HTTPConnection('127.0.0.1', 4189, timeout=3)
    start = time.monotonic()
    try:
        conn.request('GET', '/api/vehicles')
        response = conn.getresponse()
        if response.status == 200:
            response.read()
            return round(1000 * (time.monotonic() - start), 1)
    except (OSError, HTTPException):
        return None
    finally:
        conn.close()


def host():
    disk = shutil.disk_usage('/')
    result = {'disk': round(100 * disk.used / disk.total)}
    if Path('/proc/stat').exists():
        mem = {line.split(':')[0]: int(line.split()[1])
               for line in Path('/proc/meminfo').read_text().splitlines()}
        result['ram'] = round(100 * (1 - mem['MemAvailable'] / mem['MemTotal']))
        result['uptime'] = int(float(Path('/proc/uptime').read_text().split()[0]))
    return result


def cpu():
    if not Path('/proc/stat').exists():
        return 0, 0
    ticks = list(map(int, Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
    return sum(ticks), ticks[3] + ticks[4]


def denied(report):
    worker = report.get('worker') or {}
    return any(worker[k]['error'] in ('TripShot HTTP 401', 'TripShot HTTP 403')
               for k in ('buses', 'arrivals') if worker.get(k))


def event(state, now, message):
    print(message, flush=True)
    state['events'] = [[now, message], *state.get('events', [])[:19]]


def sample(ids, state, previous):
    now = int(time.time())
    states = inspect(ids)
    report = diagnostics(ids, states)
    worker, api = report.get('worker') or {}, report.get('api') or {}
    blocked = ROOT / 'denied'
    if denied(report):
        blocked.touch()
    problems = [k + ' ' + v['status'] for k, v in states.items() if v['status'] != 'healthy']
    if blocked.exists():
        problems.append('Provider denied access. Collection locked.')
    if not report.get('ok'):
        problems.extend(report.get('problems') or ['Diagnostics unavailable'])
    feeds = {}
    for key in ('buses', 'arrivals'):
        feed = worker.get(key) or {}
        feeds[key] = {k: feed.get(k) for k in ('timestamp', 'count', 'failures', 'error')}
        if feed.get('error'):
            problems.append(key + ' · ' + feed['error'])
    attempts = state.setdefault('attempts', {})
    action = plan(states, blocked.exists(), attempts, now)
    if action:
        service, verb = action
        if verb != 'stop':
            attempts[service] = [*attempts.get(service, [])[-2:], now]
            write(ROOT / 'state.json', state)
        args = [verb] if verb == 'start' else [verb, '-t', '6']
        ok = docker(*args, ids[service], timeout=15)
        event(state, now, f"{service} {verb} " + ('requested' if ok else 'failed'))
    stats = host()
    stats['latency'] = latency()
    if stats['latency'] is None:
        problems.append('Vehicle API unavailable')
    total, idle = cpu()
    if previous and total > previous[0]:
        stats['cpu'] = round(100 * (1 - (idle - previous[1]) / (total - previous[0])))
    redis = docker('exec', ids['redis'], 'redis-cli', '-p', '6391', 'INFO', 'memory')
    match = re.search(r'^used_memory:(\d+)', redis, re.M)
    if match:
        stats['redis'] = round(int(match[1]) / 1048576, 2)
    for metric in ('disk', 'ram'):
        if stats.get(metric, 0) >= 90:
            problems.append(metric + ' usage at least 90%')
    if problems != state.get('problems'):
        event(state, now, ' · '.join(problems) or 'All checks healthy')
        state['problems'] = problems
    # Only store aggregate infrastructure health. No bus positions, trips or riders.
    history = [row for row in state.get('history', []) if now - 3600 < row[0] < now]
    history.append([now, int(not problems), stats.get('cpu'), stats.get('ram')])
    state['history'] = history[-241:]
    write(ROOT / 'state.json', state)
    write(PUBLIC / 'health.json', dict(time=now, services=states, host=stats,
          feeds=feeds, streams=api.get('clients'), problems=problems,
          events=state['events'], history=state['history']))
    return total, idle


if __name__ == '__main__':
    ids = json.loads((ROOT / 'release.json').read_text())
    path = ROOT / 'state.json'
    state = json.loads(path.read_text()) if path.exists() else {}
    previous = None
    while True:
        start = time.monotonic()
        try:
            previous = sample(ids, state, previous)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print('Sample failed:', type(error).__name__, file=sys.stderr, flush=True)
        time.sleep(max(1, 15 - (time.monotonic() - start)))
