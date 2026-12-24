import warnings, time; warnings.filterwarnings("ignore")
from evaluate import *
from switch import setup_events
t0=time.time(); ev=setup_events(idx); ev.to_pickle("../data/setup_events.pkl")
print("events",len(ev),"secs",round(time.time()-t0))
print(ev.groupby("kind").R.describe().round(3))
dd=f["dd252"].values<=-0.05
for nm,m in [("all",np.ones(n,bool)),("dd5",dd)]:
    e=ev[m[ev.t.values]]; print(nm, "meanR %.3f stop %.2f n %d"%(e.R.mean(), e.stopped.mean(), len(e)))
