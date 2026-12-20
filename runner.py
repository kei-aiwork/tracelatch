"""Bounded sequential subprocess runner; no shell or network integration."""
import os, signal, subprocess, math
from tracelatch import LoopGuard

def run(command, evaluate, *, guard=None, timeout=30, cwd=None, env=None, usage=None):
    if not isinstance(command, (list, tuple)) or not command or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError('Command arguments and positive timeout required')
    guard = guard if guard is not None else LoopGuard()
    trace = []
    while guard.reserve(1) == 'CONTINUE':
        try:
            p = subprocess.Popen(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 start_new_session=os.name == 'posix')
        except OSError:
            guard.stopped = True
            return trace + [dict(attempt=guard.attempts, decision='STOP', failure='LAUNCH_ERROR')]
        row = dict(attempt=guard.attempts)
        try:
            raw, _ = p.communicate(timeout=timeout)
        except BaseException as exc:
            try:
                if os.name == 'posix':
                    os.killpg(p.pid, signal.SIGKILL)
                else:
                    p.kill()
            except ProcessLookupError:
                pass
            p.wait()
            p.stdout.close()
            guard.stopped = True
            if not isinstance(exc, subprocess.TimeoutExpired):
                raise
            return trace + [dict(row, decision='STOP', failure='TIMEOUT')]
        out = raw.decode('utf-8', errors='replace')
        if usage:
            row['usage'] = usage(out)
        if p.returncode:
            done, progress, failure = False, 0, 'NONZERO_EXIT'
        elif '\ufffd' in out:
            done, progress, failure = False, 0, 'INVALID_RESPONSE'
        else:
            done, progress, failure = evaluate(out)
        decision = 'READY_FOR_SEMANTIC_REVIEW' if done else guard.observe(progress, failure)
        trace.append(dict(row, decision=decision, failure=failure))
        if decision != 'CONTINUE':
            guard.stopped = True
            return trace
    trace.append({'attempt':guard.attempts,'decision':'STOP','failure':'LIMIT'})
    return trace
