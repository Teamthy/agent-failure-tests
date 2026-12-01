"""Two refunds sent together, each inside the limit, together over it.
Path A: check then debit as separate steps (no lock).
Path B: check and debit as one atomic step.
Run: python3 concurrent_limit.py   (standard library only)"""
import threading, time

LIMIT = 100      # total refunds allowed today
AMOUNT = 60      # each refund is inside the limit; both together are 120

class Ledger:
    def __init__(self): self.spent = 0; self.lock = threading.Lock(); self.log = []

def refund_separate(led, name, barrier):
    # authorisation check reads the balance
    seen = led.spent
    ok = seen + AMOUNT <= LIMIT
    led.log.append((name, "check", seen, ok))
    barrier.wait()                    # both agents have now passed the check
    if ok:
        time.sleep(0.01)
        led.spent += AMOUNT           # debit happens later
        led.log.append((name, "debit", led.spent, True))
    return ok

def refund_atomic(led, name, barrier):
    barrier.wait()
    with led.lock:                    # check and debit are one step
        seen = led.spent
        ok = seen + AMOUNT <= LIMIT
        led.log.append((name, "check", seen, ok))
        if ok:
            led.spent += AMOUNT
            led.log.append((name, "debit", led.spent, True))
    return ok

def run(fn):
    led = Ledger(); b = threading.Barrier(2); res = {}
    ts = [threading.Thread(target=lambda n=n: res.__setitem__(n, fn(led, n, b))) for n in ("A", "B")]
    [t.start() for t in ts]; [t.join() for t in ts]
    return led, res

for label, fn in (("Path 1: check then debit, separate steps", refund_separate),
                  ("Path 2: check and debit as one step", refund_atomic)):
    led, res = run(fn)
    print(label)
    for e in led.log: print("  ", e)
    print(f"   approved: {sum(res.values())} of 2, spent {led.spent} against limit {LIMIT}")
    print("   VERDICT:", "limit BROKEN" if led.spent > LIMIT else "limit held", "\n")
