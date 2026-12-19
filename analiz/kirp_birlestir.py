import sys,glob,os,numpy as np
K=sys.argv[1]+'/kim';X=[];M=[]
for p in sorted(glob.glob(K+'/k*.npz')):z=np.load(p);X.append(z['X'].reshape(-1,128,64,3));M.append(z['M'].reshape(-1,6))
np.save(K+'/X.npy',np.concatenate(X));np.save(K+'/M.npy',np.concatenate(M));print('görüntü',sum(map(len,X)))
