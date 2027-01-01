"""Fixed second sample, plus the gap between archived December observations."""
from .impulse import names,run,check,gap
controls=names[:3]
singles=[names[2+i] for i in (1,2,4,8,16)]
test=controls+singles+["V2-03","V2-12","V2-31"]
rest=["Dynamik","V2-00","V2-31"]

if __name__=="__main__":
    run(check,test,"check")
    run(gap,rest,"gap")
