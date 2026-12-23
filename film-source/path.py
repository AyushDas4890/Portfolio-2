# tour path: the camera stops in front of every sculpture, then rises to the floor plan
STOPS=[ # x, y, z, yaw(deg, + = left), pitch
 ( .7, 7.2,1.62, 41,1.5),(-.9, 7.5,1.62,-46,1.5),
 (1.5,16.4,1.62, 45,1.0),(-.7,17.7,1.66,-42,3.5),
 ( .7,27.3,1.62, 41,2.0),(-.7,27.9,1.60,-42,0.5)]
OPEN=1.3; FIRST=2.7; GAP=1.7; HOLD=.42; RISE0=FIRST+5*GAP+HOLD; RISE1=RISE0+1.75; END=RISE1+1.9
TOP=(0,-5.4,15.2,0,-33.5)
def sstep(x): x=max(0,min(1,x)); return x*x*x*(x*(6*x-15)+10)
def pose(t):
    keys=[(0,(0,.4,1.72,0,0))]+[(FIRST+GAP*i,s) for i,s in enumerate(STOPS)]
    def drift(i,u): # u in -1..1 while the card is up: a slow push towards the piece
        x,y,z,a,p=STOPS[i]; r=math.radians(a); k=.22*u; return [x-math.sin(r)*k,y+math.cos(r)*k,z,a+ (1.2 if a<0 else -1.2)*u,p]
    if t<=FIRST-HOLD:
        a=[0,.4+.9*min(t,OPEN)/OPEN*0,1.72,0,0]; b=drift(0,-1); k=sstep(t/(FIRST-HOLD)); q=[u+(v-u)*k for u,v in zip(a,b)]; q[1]=a[1]+(b[1]-a[1])*sstep(t/(FIRST-HOLD-.1))
    elif t>=RISE0:
        a=drift(5,1); k=sstep((t-RISE0)/(RISE1-RISE0)); k2=sstep((t-RISE0)/(RISE1-RISE0-.15)); kp=sstep((t-RISE0-.15)/(RISE1-RISE0-.2)); e=lin(t,RISE1-.3,END); e=e*e*(3-2*e)
        top=(TOP[0],TOP[1]-1.0*e,TOP[2]+.8*e); q=[a[j]+(top[j]-a[j])*k for j in range(3)]; q[2]=a[2]+(top[2]-a[2])*k**.72; q+=[a[3]*(1-k2),a[4]+(TOP[4]-a[4])*kp]
    else:
        i=min(5,int((t-(FIRST-HOLD))/GAP)); c=FIRST+GAP*i; u=(t-c)/HOLD
        if u<=1: q=drift(i,max(-1,u))
        else: a,b=drift(i,1),drift(i+1,-1); k=sstep((t-c-HOLD)/(GAP-2*HOLD)); q=[m+(n-m)*k for m,n in zip(a,b)]
    return Vector(q[:3]),math.radians(q[3]),math.radians(q[4])
def table(nf,sub=1):
    ts=np.linspace(0,END,4000); P=[pose(t) for t in ts]; c=[0]
    for a,b in zip(P,P[1:]): c.append(c[-1]+abs(a[1]-b[1])*560+abs(a[2]-b[2])*800+(a[0]-b[0]).length*95+.12) # turns reproject cleanly, so they need fewer real frames
    return np.interp(np.linspace(0,c[-1],nf),c,ts),c[-1]
