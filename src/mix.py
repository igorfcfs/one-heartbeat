# narration (Blyth MCP, ElevenLabs v3) over the synthesized score, with gentle ducking
import numpy as np,os
from scipy.io import wavfile
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000; r,s=wavfile.read('score.wav'); s=s/32768; n=len(s); vo=np.zeros(n); f=lambda *a:butter(*a,fs=SR,output='sos')
for i,t in enumerate((1.4,7.2,14.5,25.35,35.7),1):
    if not os.path.exists(f'vo/{i}.wav'): continue
    _,x=wavfile.read(f'vo/{i}.wav'); x=sosfilt(f(2,75,'high'),x/32768); e=np.sqrt(np.convolve(x**2,np.ones(2400)/2400,'same'))+1e-4; x=x*(.12/np.maximum(e,.03))**.45; x*=.13/np.sqrt((x[e>.02]**2).mean()); k=int(t*SR); vo[k:k+len(x)]+=x[:n-k]
env=np.sqrt(np.convolve(vo**2,np.ones(4800)/4800,'same')); g=np.clip(env/.05,0,1); g=np.convolve(g,np.hanning(24000)/np.hanning(24000).sum(),'same'); duck=1-.50*np.clip(g,0,1)
rg=np.random.default_rng(1); L=int(1.6*SR); ir=np.stack([sosfilt(f(1,3200,'low'),rg.standard_normal(L))*np.exp(-np.arange(L)/SR*4.2) for _ in(0,1)],1); ir/=np.sqrt((ir**2).sum(0)); wet=np.stack([fftconvolve(vo,ir[:,c])[:n] for c in(0,1)],1)
o=s*.85*duck[:,None]+vo[:,None]*1.35+wet*.10; o=np.tanh(o*1.05)/np.tanh(1.05)*.92; o*=min(1,.89/np.abs(o).max()); wavfile.write('mix.wav',SR,(o*32767).astype(np.int16))
a=env>.03; a.any() and print('voice vs music dB',round(20*np.log10((vo[a]*1.35).std()/(s[a]*.85*duck[a][:,None]).std()),1))
