# Drives monitor.main() through two simulated mornings; API, ntfy and clock mocked, no network.
import sys, os, json, types, datetime, tempfile, unittest.mock as m
sys.modules.setdefault("requests", types.ModuleType("requests")); sys.modules["requests"].get = None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import monitor
tmp = tempfile.mkdtemp(); monitor.PLANS_FILE = os.path.join(tmp,"p.json"); monitor.ALERTS_FILE = os.path.join(tmp,"a.json")
json.dump([{"id": "old"}], open(monitor.PLANS_FILE, "w"))  # old list-format file must not crash
D = datetime.datetime; clock = [D(2026,12,7,6,0,17)]; sent = []
class FakeDT(D):
    @classmethod
    def now(cls): return clock[0]
def sleep(s):
    clock[0] += datetime.timedelta(seconds=s)
    if clock[0] > D(2026,12,8,8,30): raise SystemExit
def get(url, timeout, params, headers):
    assert "Ocp-Apim-Subscription-Key" in headers
    assert params["dateTime"][:16] == clock[0].strftime("%Y-%m-%dT06:30") and params["dateTime"][-6] in "+-"  # window start, with offset
    day = clock[0].day
    trip = lambda num, t, transfers, canc: {"transfers": transfers, "status": "CANCELLED" if canc else "NORMAL", "legs": [{
        "origin": {"plannedDateTime": f"2026-12-{day:02d}T{t}:00+0100"}, "product": {"number": num, "categoryCode": "IC"}, "cancelled": False}]}
    late = clock[0].time() >= datetime.time(6, 40)
    r = m.Mock(); r.json.return_value = {"trips": [
        trip("2218", "07:05", 0, late and day == 7),  # direct, cancelled on day 1 only
        trip("2235", "07:10", 1, late),               # needs a transfer: ignored
        trip("2240", "08:13", 0, late),               # after the window: ignored
    ]}
    return r
with m.patch.object(monitor.datetime,"datetime",FakeDT), m.patch.object(monitor.time,"sleep",sleep), \
     m.patch.object(monitor.requests,"get",get), m.patch.object(monitor,"send_notification",lambda t,msg: sent.append((clock[0].strftime("%d %H:%M"), t, msg))):
    try: monitor.main()
    except SystemExit: pass
for s in sent: print(s)
assert [t for _, t, _ in sent] == ["Train Plan: Goes", "Train Cancellation", "Train Plan: Goes"], sent
assert sent[0][0] == "07 06:00" and sent[2][0] == "08 06:00", sent  # report at REPORT_TIME, not window start
assert "2235" not in sent[0][2] and "2240" not in sent[0][2] and "IC 2218" in sent[0][2]
print("OK")
