import type { MeshStandardMaterial, Texture } from 'three';
import type { Building } from './types';
import { neighbourhood, type WindowSurroundings } from './window-reflection.ts';

// huicui_front.hotel_lobby uses the north edge of the model, not the
// centre of the mapped footprint. Keep this in the building's local frame.
export function northLobby(building: Building | undefined, grain: Texture) {
  const a = building?.architecture;
  if (!a?.bounds || !building) return;
  const [x, n] = a.origin,
    c = Math.cos(a.angle),
    s = Math.sin(a.angle);
  return {
    grain,
    axis: [c, -s, s, c],
    origin: [
      x - s * a.bounds[3],
      n + c * a.bounds[3],
      building.elevation + 0.58,
    ],
  };
}

// A short reflected ray against the two shafts, the underside of the
// canopy and the sliding entrance. Broad falloffs stand in for the lobe
// of honed stone. Only the horizontal landing needs these intersections.
const reflection = `
  uniform mat2 lobbyAxis;
  uniform vec3 lobbyOrigin;
  uniform sampler2D lobbyGrain;
  float pillar(vec2 p, vec3 r, float x, float z) {
    vec2 offset = vec2(x,-1.79) - p;
    float t = dot(offset,r.xy)/max(.0001,dot(r.xy,r.xy));
    float height = z+t*r.z;
    float spread = .045 + .045*max(0.,t);
    float radius = .532 + .11*(1.-smoothstep(.17,.34,height));
    float dist = length(offset-r.xy*t);
    return (1.-smoothstep(radius-spread,radius+spread,dist))
           * smoothstep(0.,.31,t)*smoothstep(-.05,.12,height) * (1.-smoothstep(4.65,5.12,height));
  }
  vec3 lobbyImage(vec2 p, vec3 r) {
    vec2 roof = p + r.xy*(4.99/max(.001,r.z));
    vec2 edge = smoothstep(vec2(5.3,2.92),vec2(6.18,3.89),abs(roof+vec2(0.,.795)));
    vec3 sceneTone = mix(vec3(1.48,1.51,1.58),vec3(.51,.57,.6),1.-max(edge.x,edge.y));
    float t = (-4.04-p.y)/min(-.001,r.y);
    float u = abs(p.x+t*r.x);
    float h = t*r.z;
    float entry = (1.-smoothstep(4.6,5.4,h))*smoothstep(0.,.3,t)*smoothstep(.0,.08,-r.y);
    float opening = 1.-smoothstep(.63,1.25,u);
    float glass = 1.-smoothstep(3.6,4.05,u);
    vec3 backdrop = mix(vec3(.25,.33,.26), vec3(.37,.42,.44),glass);
    backdrop += vec3(1.57,1.01,.42)*opening;
    sceneTone = mix(sceneTone,backdrop,entry);
    float columns = max(pillar(p,r,-4.32,0.),pillar(p,r,4.32,0.));
    return mix(sceneTone,vec3(2.14,1.84,1.36),columns);
  }
`;

const finish = `
  vec3 floorWorld = cameraPosition - (vec4(vViewPosition,0.)*viewMatrix).xyz;
  vec2 localFloor = lobbyAxis * (vec2(floorWorld.x, -floorWorld.z)-lobbyOrigin.xy);
  float landing = (1.-smoothstep(.013,.052,abs(floorWorld.y-lobbyOrigin.z)))
                * smoothstep(-4.14,-3.86,localFloor.y) * (1.-smoothstep(3.8,4.,localFloor.y))
                * (1.-smoothstep(10.4,17.9,abs(localFloor.x)))
                * (1.-smoothstep(26.,69.,length(vViewPosition)));
  if (landing > .001) {
    vec3 sight = normalize(vViewPosition);
    vec3 dir = inverseTransformDirection(reflect(-sight,normal),viewMatrix);
    vec3 ray = vec3(lobbyAxis*vec2(dir.x,-dir.z),dir.y);
    float sheen = 1.-clamp(dot(sight,normal),0.,1.);
    float fresnel = .094+.229*sheen*sheen;
    vec3 image = lobbyImage(localFloor,ray);
    float contact = length(vec2(abs(localFloor.x)-4.32,localFloor.y+1.79));
    float ao = .71+.29*smoothstep(.63,1.26,contact);
    float grit = texture2D(lobbyGrain, localFloor*.31).g-.5;
    float cloud = texture2D(lobbyGrain,localFloor*.019).b-.5;
    vec3 mineral = vec3(1.53,1.33,1.12)*(1.+.19*grit+.15*cloud);
    vec3 film = mix(vec3(1.),mineral*ao*mix(vec3(1.),image,fresnel),landing);
    reflectedLight.indirectDiffuse *= film;
    reflectedLight.directDiffuse *= film;
    reflectedLight.indirectSpecular *= mix(vec3(1.),image,landing*.76);
    totalEmissiveRadiance *= mix(vec3(1.),image,landing*fresnel);
  }
`;

export function finishLanding(
  material: MeshStandardMaterial,
  lobby: ReturnType<typeof northLobby>,
) {
  if (!lobby || material.name !== 'huiGranite') return;
  const before = material.onBeforeCompile.bind(material);
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, renderer) => {
    before(shader, renderer);
    shader.uniforms.lobbyAxis = { value: lobby.axis };
    shader.uniforms.lobbyOrigin = { value: lobby.origin };
    shader.uniforms.lobbyGrain = { value: lobby.grain };
    shader.fragmentShader =
      reflection +
      shader.fragmentShader.replace(
        '#include <lights_fragment_end>',
        '#include <lights_fragment_end>\n' + finish,
      );
  };
  material.customProgramCacheKey = () => key + '-lobby-floor';
  material.needsUpdate = true;
}

// The north display panels and the moving leaves have a continuous view
// across the lawn. Sample the same switched tree/building mask as other
// windows, out to the distant sports hall on the far side of the lawn.
const glance = `
  uniform float lobbyNight;
  vec3 northView(vec3 world, vec3 r, vec3 p, vec3 d) {
    vec3 sky = texture2D(paneSky,equirectUv(r)).rgb;
    vec2 cover = max(facadeCover(world+18.*r),facadeCover(world+32.*r));
    cover = max(cover,facadeCover(world+64.*r));
    cover = max(cover,facadeCover(world+85.*r));
    cover = max(cover,facadeCover(world+128.*r));
    cover = max(cover,facadeCover(world+176.*r));
    cover = max(cover,facadeCover(world+230.*r));
    vec2 line = smoothstep(vec2(.012),vec2(.27,.18),cover*paneLayers);
    vec3 outside = mix(vec3(.16,.154,.141),sky*.73,smoothstep(-.02,.068,d.z));
    vec2 ground = p.xy + d.xy*(p.z+.88)/max(.0001,-d.z);
    float field = (1.-smoothstep(46.,55.,abs(ground.x)))*smoothstep(15.,19.,ground.y)
                * (1.-smoothstep(163.,174.,ground.y)) * (1.-step(0.,d.z));
    float paving = smoothstep(12.,12.5,ground.y)*(1.-smoothstep(16.1,16.5,ground.y));
    outside *= 1.-paving*.38;
    float turf = texture2D(lobbyGrain,ground*.009).g;
    outside = mix(outside,vec3(.122,.158,.072)*(.82+.36*turf),field);
    vec3 grain = texture2D(lobbyGrain,vec2(p.x,p.z)*.14+d.xz*3.4).rgb;
    float horizon = (1.-smoothstep(.012,.06,abs(d.z-.006))) * clamp(paneLayers.x*2.,0.,1.);
    outside = mix(outside,vec3(.106,.137,.128)*(.69+.62*grain.g),max(.79*horizon,line.x));
    outside = mix(outside,vec3(.023,.058,.017)+vec3(.11,.16,.08)*grain.r,line.y*(.61+.39*grain.r));
    float tc = (4.99-p.z)/max(.001,d.z);
    vec2 cap = p.xy + d.xy*tc;
    vec2 crease = smoothstep(vec2(5.69,3.34),vec2(5.8,3.46),abs(cap+vec2(0.,.795)));
    float roof = (1.-max(crease.x,crease.y))*step(.0,d.z)*step(.0,tc);
    outside = mix(outside,vec3(.117,.129,.136),roof);
    float col = max(pillar(p.xy,d,-4.32,p.z),pillar(p.xy,d,4.32,p.z));
    return mix(outside,vec3(.57,.47,.33),col);
  }
`;

export function finishLobbyGlass(
  material: MeshStandardMaterial,
  sky: Texture,
  context: WindowSurroundings,
  lobby: NonNullable<WindowSurroundings['lobby']>,
  night: { value: number },
) {
  const leaf = material.name === 'huiDoorGlass';
  const before = material.onBeforeCompile.bind(material);
  const key = material.customProgramCacheKey();
  material.onBeforeCompile = (shader, renderer) => {
    before(shader, renderer);
    shader.uniforms.lobbyAxis = { value: lobby.axis };
    shader.uniforms.lobbyOrigin = { value: lobby.origin };
    shader.uniforms.lobbyGrain = { value: lobby.grain };
    shader.uniforms.lobbyNight = night;
    shader.uniforms.paneCover = { value: context.mask };
    shader.uniforms.paneBounds = { value: context.bounds };
    shader.uniforms.paneLayers = context.contact;
    shader.uniforms.paneSky = { value: sky };
    shader.fragmentShader =
      neighbourhood +
      reflection +
      shader.fragmentShader
        .replace('#include <common>', '#include <common>\n' + glance)
        .replace(
          '#include <opaque_fragment>',
          `
      vec3 world = cameraPosition - (vec4(vViewPosition,0.)*viewMatrix).xyz;
      vec3 q = vec3(lobbyAxis * (vec2(world.x,-world.z)-lobbyOrigin.xy),world.y-lobbyOrigin.z);
      if (abs(q.x)<10.71 && q.y>-4.17 && q.y<-3.6 && q.z<7.48 && length(vViewPosition)<110.) {
        vec3 eye = normalize(vViewPosition);
        vec3 r = inverseTransformDirection(reflect(-eye,normal),viewMatrix);
        vec3 ray = vec3(lobbyAxis*vec2(r.x,-r.z),r.y);
        float fresnel = pow(1.-clamp(dot(eye,normal),0.,1.),3.);
        float day = (1.-lobbyNight)*(1.-smoothstep(44.,110.,length(vViewPosition)));
        vec3 glint = northView(world,r,q,ray);
        float strength = ${leaf ? '.42' : '.156'}+.27*fresnel;
        outgoingLight = mix(outgoingLight,glint*vec3(.92,.94,.865)*strength,day*.76);
        ${leaf ? 'diffuseColor.a = mix(diffuseColor.a,.377+.21*fresnel,day);' : ''}
      }
      #include <opaque_fragment>`,
        );
  };
  material.customProgramCacheKey = () =>
    key + (leaf ? '-lobby-leaf' : '-lobby-mirror');
  material.needsUpdate = true;
}
