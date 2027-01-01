from .phase_follow import follow,build as phase_build
from .phase import split,build as base_build
check=["Dynamik","Kontra","Lage",*follow]
def build(path,name):
    return (phase_build if name in follow else base_build)(path,name)

if __name__=="__main__":
    split.main({"maerz":("2025-03-03","2025-03-28",False)},check,build,"PerfectPhase","phase_check.json")
