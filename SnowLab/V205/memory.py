"""Research-only persistent experience journal. No order execution."""
import sqlite3
import math
from datetime import datetime

def timestamp(value):
    t = datetime.fromisoformat(value.replace("Z","+00:00"))
    if t.utcoffset() is None:
        raise ValueError("Timezone required")
    return t.timestamp()

class Memory:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("""CREATE TABLE IF NOT EXISTS experience(
            id TEXT PRIMARY KEY, decision REAL NOT NULL, module TEXT NOT NULL,
            side TEXT NOT NULL, taken INTEGER NOT NULL CHECK(taken IN (0,1)),
            context TEXT NOT NULL, available REAL, net_r REAL,
            mfe_r REAL, mae_r REAL)""")
        self.db.commit()

    def observe(self, uid, time, module, side, taken, context):
        if side not in ("long","short") or taken not in (0,1):
            raise ValueError("Invalid signal")
        with self.db:
            self.db.execute("INSERT INTO experience(id,decision,module,side,taken,context) VALUES(?,?,?,?,?,?)",
                            (uid,timestamp(time),module,side,taken,context))

    def resolve(self, uid, available, net_r, mfe_r, mae_r):
        if not math.isfinite(net_r) or (mfe_r is None) != (mae_r is None) or (mfe_r is not None and (not all(math.isfinite(x) for x in (mfe_r,mae_r)) or mfe_r<0 or mae_r<0)):
            raise ValueError("Invalid outcome")
        end = timestamp(available)
        with self.db:
            cur = self.db.execute("""UPDATE experience SET available=?,net_r=?,mfe_r=?,mae_r=?
                WHERE id=? AND available IS NULL AND decision<?""",
                (end,net_r,mfe_r,mae_r,uid,end))
            if cur.rowcount != 1:
                raise ValueError("Unknown, resolved or noncausal outcome")

    def audit(self, as_of):
        """Taken and simulated missed candidates remain separate.
        Flags are descriptive, not proof of an execution error."""
        rows = self.db.execute("""SELECT module,side,taken,COUNT(*),AVG(net_r),
            SUM(CASE WHEN net_r>0 THEN 1 ELSE 0 END),
            SUM(CASE WHEN net_r<=0 AND mfe_r>=1 THEN 1 ELSE 0 END)
            FROM experience WHERE available<? GROUP BY module,side,taken""",
            (timestamp(as_of),))
        keys = ("module","side","taken","count","mean_r","winners","reversal_candidates")
        return [dict(zip(keys,row)) for row in rows]

    def close(self):
        self.db.close()
