import numpy as np
def load(fn='sim.bin'):
    b=open(fn,'rb').read(); NT,NS,NP,F=np.frombuffer(b[:16],np.int32); return NT,NS,NP,F,np.frombuffer(b[16:],np.float32).reshape(-1,NP,3)
