  vec2 kq=(p-k4b.xy)*.5;float kw=0.,krg=.86,pud=0.;if(ds<2.&&kq.x>0.&&kq.y>0.&&kq.x<k4b.z-2.&&kq.y<k4b.w-2.){ // 賽道
   ivec2 ki=ivec2(kq);vec2 kf=fract(kq);vec4 k0=texelFetch(k4t,ki,0),k1=texelFetch(k4t,ki+ivec2(1,0),0),k2=texelFetch(k4t,ki+ivec2(0,1),0),k3=texelFetch(k4t,ki+ivec2(1,1),0);
   if(min(min(k0.z,k1.z),min(k2.z,k3.z))>0.){vec4 k=mix(mix(k0,k1,kf.x),mix(k2,k3,kf.x),kf.y);if(max(max(k0.x,k1.x),max(k2.x,k3.x))-min(min(k0.x,k1.x),min(k2.x,k3.x))>99.)k.x=0.;
    float hw=k.z,ao=abs(k.y);kw=smoothstep(hw+aa,hw-aa,ao);float lf=1.-smoothstep(90.,260.,fd);
    vec3 b=tx(4.,p,1.25,.3)*(.60+.16*n2)*(.9+.2*n3)*vec3(.97,.985,1.03);b*=mix(1.,smoothstep(.1,.45,cr)*.35+.7,smoothstep(.45,.75,n1)*.6);b*=1.-.16*smoothstep(.70,.73,ns(vec2(k.x*.07,k.y*.22)+5.));
    float d=k.y-k.w,rq=(abs(d)-.78)/.42,rub=exp(-rq*rq)*(.55+.45*ns(vec2(k.x*.05,3.)));b*=1.-.42*rub;b*=1.-.22*smoothstep(1.4,.1,hw-ao);
    float wear=smoothstep(.2,.5,n4*.55+n3*.55);
    float yl=smoothstep(.08+aa,.08,abs(k.y))*step(fract(k.x/10.),.42)*wear*lf;b=mix(b,vec3(.55,.36,.06),yl*.8);
    float wl=smoothstep(.075+aa,.075,abs(ao-hw+.62))*(.45+.55*wear)*lf;b=mix(b,vec3(.66,.66,.62),wl*.9);
    float sd=sign(k.w),kb=smoothstep(1.7,2.1,abs(k.w))*smoothstep(hw-.62-aa,hw-.62,k.y*sd);if(kb>0.){float st=smoothstep(-.04,.04,sin(k.x*2.6));vec3 kc=mix(vec3(.52,.035,.025),vec3(.72,.71,.68),st)*(.72+.35*n3);b=mix(b,kc*(1.-.35*rub),kb);}
    float ss=k.x-56.;if(ss>-26.&&ss<3.){if(ss>0.&&ss<1.8){vec2 cq=floor(vec2(ss,k.y+20.)/.6);b=mix(b,mix(vec3(.02),vec3(.75),mod(cq.x+cq.y,2.)),.92*wear+.05);}
     for(int i=0;i<4;i++){float gs=-5.-float(i)*5.5,go=(mod(float(i),2.)<.5?-1.:1.)*2.3;vec2 q=vec2(ss-gs,k.y-go);float bx=max(smoothstep(.08+aa,.08,abs(q.x))*step(abs(q.y),1.2),smoothstep(.08+aa,.08,abs(abs(q.y)-1.2))*step(-1.6,q.x)*step(q.x,0.));b=mix(b,vec3(.72),bx*.85);}}
    float s2=k.x-FIN_;if(s2>0.&&s2<2.4){vec2 cq=floor(vec2(s2,k.y+20.)/.6);b=mix(b,mix(vec3(.02),vec3(.75),mod(cq.x+cq.y,2.)),.92*wear+.05);}
    float pn=ns(p*.11+7.)*.55+ns(p*.42)*.3+n4*.06+.16*smoothstep(2.2,.4,hw-ao);pud=wet*smoothstep(.60,.70,pn)*kw;b*=mix(1.,.58,wet*(.75+.25*n1));krg=mix(.84-.22*rub,.36+.14*n4,wet*.85);krg=mix(krg,.035,pud);b*=1.-.55*pud;
    as=mix(as,b,kw);}}
