"""Renders film frames with the original C renderer, without grain or text, for comparison with web/compare.html.
python reference.py <built src dir> <out dir> <scene> <time> [<time> ...]"""
import sys,os,time
SRC,OUT=map(os.path.abspath,sys.argv[1:3]); n=sys.argv[3]; os.chdir(SRC); sys.path.insert(0,SRC)
import eng,film
eng.init(); film.W,film.H=1920,1080; film.Lay.comp=lambda s,im,*a:im; fin=film.finish; film.finish=lambda x,seed=0:fin(x,seed,0.)
s=film.S(n)
for t in sys.argv[4:]:
    a=time.time(); im=s.frame(float(t),1e9 if 0 else [q[2]-q[1] for q in film.SC if q[0]==n][0]); print(n,t,round(time.time()-a,2),'s'); eng.save(f'{OUT}/{n}_{t}_c.png',im)
