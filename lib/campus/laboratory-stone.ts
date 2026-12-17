// Positions are in the laboratory's east/north frame, in metres. Trace only
// the broad forms seen in the honed stone: portico shafts, display boards,
// door recesses and the openings at each end. No second scene draw.
export const hallReflection = `
  float labColumn(vec2 p,vec3 ray,float row) {
    vec2 dir=ray.xy;
    float t=(row-p.y)/max(.0001,abs(dir.y))*sign(dir.y);
    float x=p.x+t*dir.x;
    float u=clamp(floor((abs(x)-15.76)/7.88+.5),0.,3.)*7.88+15.76;
    vec2 delta=vec2(sign(x)*u,row)-p;
    float path=dot(delta,dir)/max(.0001,dot(dir,dir));
    float h=ray.z*path;
    float r=length(delta-dir*path);
    float blur=min(.89,.11+.041*max(h,0.));
    return (1.-smoothstep(.845-blur,.845+blur,r))*
      smoothstep(.0,.3,path)*(1.-smoothstep(17.6,18.9,h));
  }
  vec3 labImage(vec2 p, vec3 ray, float night) {
    // The ceiling is interrupted by a long slot along each colonnade.
    vec2 upper=p+ray.xy*(19.55/max(.001,ray.z));
    float ceiling=1.-smoothstep(18.8,20.,abs(upper.y));
    vec3 green=mix(vec3(.56,.72,.59),vec3(2.22,2.36,2.63),
                   smoothstep(.052,.285,ray.z));
    vec3 tone=mix(green,vec3(.57,.58,.56),ceiling);
    float t=(12.85-sign(ray.x)*p.x)/max(.0001,abs(ray.x));
    float y=abs(p.y+t*ray.y);
    float h=ray.z*t;
    float wall=(1.-smoothstep(18.84,19.27,y))*
               (1.-smoothstep(18.62,19.68,h))*smoothstep(.0,.1,t);
    float door=(1.-smoothstep(2.62,3.04,y))*(1.-smoothstep(3.31,3.91,h));
    float screen=(1.-smoothstep(3.73,4.37,abs(y-10.65)))*
      smoothstep(1.29,1.77,h)*(1.-smoothstep(4.72,5.34,h));
    vec3 face=mix(vec3(1.13,1.08,1.01),vec3(.18,.22,.24),max(door,screen));
    face=mix(face,vec3(1.67,1.47,1.19),door*night);
    face*=.76+.24*smoothstep(.28,.52,h);
    tone=mix(tone,face,wall);
    float shafts=max(labColumn(p,ray,22.36),labColumn(p,ray,-22.36));
    return mix(tone,vec3(1.84,1.65,1.47),shafts*(1.-wall));
  }
`;

export const finishHall = `
  {
    vec3 pos=cameraPosition-(vec4(vViewPosition,0.)*viewMatrix).xyz;
    vec2 p=coursePosition.xy-courseDatum.xy;
    float shaft=clamp(floor((abs(p.x)-15.76)/7.88+.5),0.,3.)*7.88+15.76;
    float contact=length(abs(p)-vec2(shaft,22.36));
    float level=courseFace.y*(1.-smoothstep(.012,.069,abs(pos.y-5.48)));
    if (level>.001) {
      vec3 fromEye=normalize(pos-cameraPosition);
      vec3 ray=vec3(fromEye.x,-fromEye.z,abs(fromEye.y));
      float f=1.-ray.z;
      float sheen=.081+.334*f*f;
      vec3 reflected=labImage(p,ray,smoothstep(.003,.11,totalEmissiveRadiance.r));
      float ao=.68+.32*smoothstep(.86,1.45,contact);
      float edge=abs(abs(p.x)-12.85);
      ao*=.71+.29*smoothstep(.05,.79,max(edge,abs(p.y)-19.));
      vec3 film=mix(vec3(1.),ao*mix(vec3(1.),reflected,sheen),level);
      reflectedLight.directDiffuse *= film;
      reflectedLight.indirectDiffuse *= film;
      reflectedLight.indirectSpecular *= mix(vec3(1.),reflected,.77*level);
      totalEmissiveRadiance *= mix(vec3(1.),reflected,level*sheen);
    }
  }
`;
