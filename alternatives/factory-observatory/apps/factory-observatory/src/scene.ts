import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import type {Episode,Station} from './types';

const STATIONS:Station[]=['infeed','filler','capper','inspection','outfeed'];
const X=[-7,-3.5,0,3.5,7];
type BottlePose={x:number;station:number};
type PlaybackFrame={t:number;bottles:Map<number,BottlePose>};
export class FactoryScene {
  scene=new THREE.Scene(); camera:THREE.PerspectiveCamera; renderer:THREE.WebGLRenderer; controls:OrbitControls;
  root=new THREE.Group(); clock=new THREE.Clock(); bottles:THREE.Group[]=[]; rollers:THREE.Mesh[]=[]; actuator=new THREE.Group(); carousel=new THREE.Group(); beam:THREE.Mesh; lights:THREE.Mesh[]=[]; targets:THREE.Object3D[]=[]; labels:HTMLElement[]=[];
  episode?:Episode; frames:PlaybackFrame[]=[]; time=0; playing=true; speed=1; selected:Station|null=null; onSelect:(station:Station)=>void; movement=0; raf=0; lastTime=0; hover:Station|null=null; resizeObserver:ResizeObserver;
  steel=new THREE.MeshStandardMaterial({color:0x8dabb5,metalness:.83,roughness:.28}); dark=new THREE.MeshStandardMaterial({color:0x213747,metalness:.7,roughness:.35}); shell=new THREE.MeshStandardMaterial({color:0xd2e0df,metalness:.5,roughness:.29}); cyan=new THREE.MeshStandardMaterial({color:0x6fffe1,emissive:0x15b599,emissiveIntensity:1.2}); amber=new THREE.MeshStandardMaterial({color:0xffbe62,emissive:0xcb7a15,emissiveIntensity:.6}); glass=new THREE.MeshPhysicalMaterial({color:0x83d4dc,metalness:0,roughness:.12,transparent:true,opacity:.16,depthWrite:false,side:THREE.DoubleSide});
  constructor(public container:HTMLElement,onSelect:(station:Station)=>void){
    this.onSelect=onSelect;
    this.scene.background=new THREE.Color(0x0d1821);this.scene.fog=new THREE.FogExp2(0x0d1821,.022);
    this.camera=new THREE.PerspectiveCamera(37,1,.1,100);this.camera.position.set(17,14,19);this.camera.lookAt(0,0,0);
    this.renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});this.renderer.setPixelRatio(Math.min(devicePixelRatio,2));this.renderer.shadowMap.enabled=true;this.renderer.shadowMap.type=THREE.PCFSoftShadowMap;this.renderer.toneMapping=THREE.ACESFilmicToneMapping;this.renderer.toneMappingExposure=1.35;this.renderer.outputColorSpace=THREE.SRGBColorSpace;container.append(this.renderer.domElement);
    this.controls=new OrbitControls(this.camera,this.renderer.domElement);this.controls.target.set(0,.9,0);this.controls.enableDamping=true;this.controls.enablePan=false;this.controls.minDistance=16;this.controls.maxDistance=35;this.controls.maxPolarAngle=Math.PI*.46;this.controls.minPolarAngle=.35;this.controls.update();
    this.scene.add(new THREE.HemisphereLight(0xcbefff,0x213140,2.1));
    this.light(0xebf9ff,4.8,[2,13,5],true);this.light(0x3cfbd2,2.5,[-8,7,-7]);this.light(0x8aaaff,2,[9,5,0]);
    this.scene.add(this.root);this.floor();this.conveyor();this.infeed();this.filler();this.capper();this.inspection();this.outfeed();this.infrastructure();
    this.beam=this.box(.035,2.05,1.5,this.cyan,3.5,2.22,0);this.beam.material=new THREE.MeshBasicMaterial({color:0x55ffd7,transparent:true,opacity:.18,side:THREE.DoubleSide,depthWrite:false});
    for(let i=0;i<30;i++){const bottle=this.bottle();bottle.position.set(-9+i*.64,1.33,0);this.root.add(bottle);this.bottles.push(bottle)}
    STATIONS.forEach((s,i)=>{const hit=this.box(2.5,3.7,2.2,new THREE.MeshBasicMaterial({visible:false}),X[i],2,0);hit.userData.station=s;this.targets.push(hit);const label=document.createElement('button');label.className='machine-label';label.innerHTML=`<span class="station-dot"></span>${s.toUpperCase()}<small>${String(i+1).padStart(2,'0')}</small>`;label.onclick=()=>onSelect(s);container.append(label);this.labels.push(label);const l=this.cylinder(.055,.055,.13,this.cyan,X[i]+.9,3.65,-.6);this.lights.push(l)});
    const ray=new THREE.Raycaster(),pointer=new THREE.Vector2();const pick=(e:PointerEvent)=>{const b=container.getBoundingClientRect();pointer.set(((e.clientX-b.left)/b.width)*2-1,-((e.clientY-b.top)/b.height)*2+1);ray.setFromCamera(pointer,this.camera);return ray.intersectObjects(this.targets)[0]?.object.userData.station as Station|undefined};
    let downX=0,downY=0;this.renderer.domElement.addEventListener('pointerdown',e=>{downX=e.clientX;downY=e.clientY});this.renderer.domElement.addEventListener('pointerup',e=>{if(Math.hypot(e.clientX-downX,e.clientY-downY)<5){const station=pick(e);if(station)onSelect(station)}});this.renderer.domElement.addEventListener('pointermove',e=>{this.hover=pick(e)||null;this.renderer.domElement.style.cursor=this.hover?'pointer':'grab'});
    this.resizeObserver=new ResizeObserver(()=>this.resize());this.resizeObserver.observe(container);this.resize();this.animate();
  }
  box(w:number,h:number,d:number,m:THREE.Material,x:number,y:number,z:number,parent:THREE.Group=this.root){const o=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),m);o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=true;parent.add(o);return o}
  cylinder(rt:number,rb:number,h:number,m:THREE.Material,x:number,y:number,z:number,parent:THREE.Group=this.root){const o=new THREE.Mesh(new THREE.CylinderGeometry(rt,rb,h,24),m);o.position.set(x,y,z);o.castShadow=true;o.receiveShadow=true;parent.add(o);return o}
  light(c:number,i:number,p:number[],shadow=false){const light=new THREE.DirectionalLight(c,i);light.position.set(p[0],p[1],p[2]);light.castShadow=shadow;if(shadow){light.shadow.mapSize.set(2048,2048);light.shadow.camera.left=-16;light.shadow.camera.right=16;light.shadow.camera.top=12;light.shadow.camera.bottom=-12;light.shadow.normalBias=.025;light.shadow.bias=-.0003}this.scene.add(light)}
  floor(){this.box(25,.24,11,new THREE.MeshStandardMaterial({color:0x263845,metalness:.3,roughness:.65}),0,-.2,0);this.box(25,.10,11,this.dark,0,-.36,0);const grid=new THREE.GridHelper(25,50,0x3c5361,0x324651);grid.position.y=-.072;this.root.add(grid);
    for(let i=0;i<42;i++){const stripe=this.box(.24,.015,.72,new THREE.MeshStandardMaterial({color:i%2?0x17232b:0xc3923c,roughness:.7}),-10.3+i*.5,-.063,2.65);stripe.rotation.y=-.5;const back=stripe.clone();back.position.z=-2.65;this.root.add(back)}
    for(const z of [-2.1,2.1])this.box(21,.018,.035,this.steel,0,-.055,z);
    for(let i=0;i<4;i++)this.box(.035,.018,4.15,this.steel,-5.2+i*3.5,-.055,0);
  }
  conveyor(){this.box(20,.23,1.5,this.dark,0,1.12,0);this.box(20,.08,1.36,new THREE.MeshStandardMaterial({color:0x526777,metalness:.7,roughness:.4}),0,1.28,0);
    for(let i=0;i<82;i++){const r=this.cylinder(.065,.065,1.22,this.steel,-9.85+i*.24,1.31,0);r.rotation.x=Math.PI/2;this.rollers.push(r)}
    for(const z of [-.79,.79]){this.box(20,.14,.10,this.shell,0,1.13,z);this.box(20,.04,.04,this.steel,0,1.77,z);for(let x=-9.5;x<10;x+=1.6)this.box(.045,.48,.045,this.steel,x,1.52,z)}
    for(let x=-9;x<=9;x+=3){for(const z of [-.58,.58]){this.box(.13,1.0,.13,this.steel,x,.52,z);this.cylinder(.16,.16,.08,this.dark,x,.04,z)}this.box(.13,.12,1.3,this.dark,x,.33,0)}
    for(let x=-9;x<10;x+=3.8){this.box(.45,.4,.4,this.dark,x,1.0,-1.0);const motor=this.cylinder(.17,.17,.55,this.shell,x,1,-1.25);motor.rotation.x=Math.PI/2;for(let j=0;j<5;j++)this.box(.37,.035,.04,this.steel,x,.84+j*.07,-1.5)}
  }
  panel(x:number,z:number){this.box(.55,.66,.11,this.dark,x,2.1,z);this.box(.43,.31,.025,new THREE.MeshStandardMaterial({color:0x123b48,emissive:0x287b83,emissiveIntensity:.7}),x,2.2,z+.07);for(let j=0;j<3;j++)this.box(.27-.06*j,.018,.03,this.cyan,x,2.28-j*.065,z+.09);for(let j=0;j<2;j++){const b=this.cylinder(.035,.035,.035,j?this.amber:this.cyan,x-.13+j*.25,1.9,z+.08);b.rotation.x=Math.PI/2}}
  bolts(x:number,y:number,z:number,w:number,h:number){for(const a of [-1,1])for(const b of [-1,1]){const bolt=this.cylinder(.035,.035,.04,this.steel,x+a*w/2,y+b*h/2,z);bolt.rotation.x=Math.PI/2}}
  infeed(){this.box(2.15,.72,1.7,this.shell,-7,.64,0);this.box(1.9,.45,.025,this.dark,-7,.67,.87);this.bolts(-7,.67,.9,1.7,.3);this.cylinder(.7,.7,.13,this.steel,-8.3,1.35,0);this.panel(-7,1.02);this.box(.08,1.25,.08,this.steel,-7,1.35,.98)}
  frame(x:number,w:number,h:number){for(const a of [-1,1])for(const z of [-1.0,1.0]){this.box(.12,h,.12,this.steel,x+a*w/2,h/2,z);this.box(.25,.06,.25,this.dark,x+a*w/2,.02,z)}for(const z of [-1,1])this.box(w+.1,.16,.16,this.shell,x,h,z);for(const a of [-1,1])this.box(.16,.16,2.1,this.shell,x+a*w/2,h,0)}
  pipe(points:number[][],radius=.04,material:THREE.Material=this.steel){const curve=new THREE.CatmullRomCurve3(points.map(p=>new THREE.Vector3(...p as [number,number,number])));const mesh=new THREE.Mesh(new THREE.TubeGeometry(curve,30,radius,10,false),material);mesh.castShadow=true;this.root.add(mesh);return mesh}
  ring(radius:number,tube:number,material:THREE.Material,x:number,y:number,z:number){const ring=new THREE.Mesh(new THREE.TorusGeometry(radius,tube,12,48),material);ring.rotation.x=Math.PI/2;ring.position.set(x,y,z);ring.castShadow=true;this.root.add(ring);return ring}
  filler(){
    this.frame(-3.5,2.65,3.3);this.box(2.45,.38,.95,this.shell,-3.5,2.87,-.12);this.box(2.3,.15,.04,this.dark,-3.5,2.87,.38);this.box(.82,.06,.05,this.cyan,-3.9,2.88,.41);
    this.box(2.4,1.20,.025,this.glass,-3.5,1.95,1.0);this.box(.025,1.3,1.9,this.glass,-4.82,1.95,0);
    for(let i=0;i<4;i++){const x=-4.35+i*.55;this.cylinder(.12,.09,.60,this.steel,x,2.40,.25);this.cylinder(.04,.028,.43,this.cyan,x,1.92,.25);this.ring(.13,.025,this.dark,x,2.56,.25);this.pipe([[x,2.64,.25],[x,3.1,.35],[x,3.18,-.4]],.035,this.steel)}
    const liquid=new THREE.MeshStandardMaterial({color:0x6db5be,metalness:.35,roughness:.23});
    for(const x of [-4.1,-2.95]){this.cylinder(.42,.42,1.14,this.steel,x,3.7,-.24);this.cylinder(.43,.43,.09,this.dark,x,3.25,-.24);this.cylinder(.3,.42,.25,this.shell,x,4.39,-.24);this.cylinder(.12,.12,.17,this.dark,x,4.57,-.24);this.ring(.43,.035,this.shell,x,3.52,-.24);this.ring(.43,.035,this.shell,x,4.03,-.24);this.box(.09,.64,.045,liquid,x,3.75,.19);this.box(.12,.04,.06,this.cyan,x,3.58,.22);this.pipe([[x,3.1,-.24],[x,2.9,-.68],[x-.2,2.6,-.7]],.065)}
    this.panel(-2.03,.7);this.box(.6,.8,.6,this.shell,-3.5,.55,0);
  }
  capper(){
    this.frame(0,2.2,3.25);this.cylinder(.86,.86,.31,this.dark,0,2.98,0);this.cylinder(.9,.9,.09,this.shell,0,3.17,0);this.ring(.84,.045,this.amber,0,2.83,0);this.cylinder(.18,.18,.7,this.steel,0,2.55,0);
    this.root.add(this.carousel);this.carousel.position.set(0,1.39,0);this.cylinder(.87,.87,.13,this.steel,0,0,0,this.carousel);this.cylinder(.73,.73,.07,this.dark,0,.10,0,this.carousel);
    for(let i=0;i<8;i++){const a=i*Math.PI/4;this.cylinder(.14,.14,.08,this.amber,Math.sin(a)*.68,.14,Math.cos(a)*.68,this.carousel);this.box(.05,.035,.45,this.shell,Math.sin(a)*.35,.18,Math.cos(a)*.35,this.carousel).rotation.y=a}
    this.root.add(this.actuator);this.actuator.position.set(0,2.35,0);this.cylinder(.31,.31,.3,this.dark,0,0,0,this.actuator);for(let i=0;i<4;i++)this.cylinder(.08,.065,.45,this.steel,-.4+i*.27,-.25,0,this.actuator);
    this.cylinder(.62,.43,.5,this.steel,.55,3.55,-.4);this.cylinder(.57,.57,.06,this.amber,.55,3.81,-.4);this.cylinder(.46,.46,.07,this.dark,.55,3.84,-.4);for(let i=0;i<13;i++){const a=i*.9;this.cylinder(.055,.055,.045,this.shell,.55+Math.sin(a)*(.15+i*.018),3.9,-.4+Math.cos(a)*(.15+i*.018))}this.pipe([[.6,3.57,.1],[.95,3.35,.45],[.65,2.8,.65],[.25,2.48,.4]],.08,this.amber);
    this.box(.5,1.3,.5,this.shell,0,.55,0);this.box(2,1.05,.03,this.glass,0,1.9,1);this.box(.03,1.05,1.9,this.glass,1.1,1.9,0);this.panel(1.25,.65);
  }
  inspection(){
    const blue=new THREE.MeshStandardMaterial({color:0x2a4f66,metalness:.6,roughness:.25});
    this.frame(3.5,1.8,3.15);this.box(1.9,.42,1.7,blue,3.5,2.94,0);this.box(1.6,.10,.04,this.cyan,3.5,2.9,.87);
    for(const z of [-.88,.88]){this.box(.28,1.55,.24,blue,3.5,2.03,z);this.box(.045,1.3,.03,this.cyan,3.5,2.03,z+.14);this.box(.33,.09,.28,this.shell,3.5,1.29,z)}
    this.box(.46,.34,.48,this.dark,3.5,2.54,-.5);const housing=this.cylinder(.19,.19,.18,this.steel,3.5,2.36,-.5);const lens=this.cylinder(.13,.13,.13,this.cyan,3.5,2.24,-.5);housing.rotation.x=.3;lens.rotation.x=.3;
    this.box(.45,.35,.12,blue,3.6,2.98,.94);const frontLens=this.cylinder(.10,.10,.09,this.cyan,3.6,2.98,1.04);frontLens.rotation.x=Math.PI/2;this.box(.8,.65,.85,this.dark,4.4,.38,1.5);this.box(.9,.06,.95,this.amber,4.4,.75,1.5);this.box(.67,.08,.7,this.dark,4.4,.79,1.5);this.box(.3,.15,.7,this.steel,3.95,1.15,1);this.panel(4.6,-.25);
  }
  outfeed(){this.box(2.0,.65,1.7,this.shell,7,.68,0);this.box(1.8,.4,.025,this.dark,7,.69,.87);this.bolts(7,.69,.9,1.6,.25);this.frame(7.2,1.5,2.7);this.box(1.7,.2,1.6,this.steel,7.2,2.66,0);this.box(.38,.5,.4,this.dark,7.2,2.35,0);this.box(.18,.5,.18,this.steel,7.2,1.94,0);this.box(2.4,.1,2,this.steel,8.5,1.2,-.8);this.panel(8.3,1.02)}
  infrastructure(){for(let x=-6;x<9;x+=7){this.box(.12,4.7,.12,this.dark,x,2.35,-2.1);this.box(.2,.15,4.3,this.steel,x,4.65,-.2);this.box(2.6,.1,.15,this.cyan,x,4.55,-.2)}this.box(19,.15,.35,this.dark,0,4.5,-2.05);for(let x=-9;x<10;x+=.6)this.box(.025,.06,.42,this.steel,x,4.61,-2.05);this.box(1.05,1.8,.5,this.shell,-5.5,.9,-1.7);this.box(.88,1.5,.03,this.dark,-5.5,.95,-1.43);for(let i=0;i<6;i++)this.box(.6,.035,.025,this.steel,-5.5,.5+i*.1,-1.4);this.cylinder(.06,.06,.1,this.amber,-5.5,1.96,-1.7);for(const x of [-10,10])for(const z of [-3,3]){this.cylinder(.09,.11,.75,this.amber,x,.35,z);this.cylinder(.095,.095,.13,this.dark,x,.4,z)}}
  bottle(){const group=new THREE.Group();const material=new THREE.MeshPhysicalMaterial({color:0x87c8be,metalness:.04,roughness:.13,transparent:true,opacity:.68,clearcoat:1});this.cylinder(.13,.14,.42,material,0,.21,0,group);this.cylinder(.07,.13,.12,material,0,.48,0,group);this.cylinder(.065,.065,.13,material,0,.59,0,group);this.cylinder(.074,.074,.065,this.shell,0,.68,0,group);this.cylinder(.117,.125,.3,new THREE.MeshStandardMaterial({color:0xb69b48,metalness:.2,roughness:.3}),0,.19,0,group);this.cylinder(.142,.142,.12,this.shell,0,.29,0,group);return group}
  setEpisode(e?:Episode){
    this.episode=e;this.time=0;this.movement=0;this.lastTime=0;this.frames=[];
    if(!e)return;
    const queues:number[][]=STATIONS.map(()=>[]);const ticks=new Map<number,Map<Station,Record<string,number|boolean|string>>>();
    for(const event of e.events){if(event.t>e.cutoff_s)continue;if(!ticks.has(event.t))ticks.set(event.t,new Map());ticks.get(event.t)!.set(event.station,event.values)}
    const transfer=(id:number,from:number,to:number)=>{if(!id)return;const index=queues[from].indexOf(id);if(index>=0)queues[from].splice(index,1);if(to<5&&!queues[to].includes(id))queues[to].push(id)};
    for(const [t,v] of ticks){
      transfer(Number(v.get('outfeed')?.bottle_id)||0,4,5);
      transfer(Number(v.get('inspection')?.trigger_id)||0,3,4);
      transfer(Number(v.get('capper')?.bottle_id)||0,2,3);
      transfer(Number(v.get('filler')?.bottle_id)||0,1,2);
      if(v.get('infeed')?.moving===true&&queues[0].length)transfer(queues[0][0],0,1);
      const arrival=Number(v.get('infeed')?.arrival_id)||0;if(arrival&&!queues[0].includes(arrival))queues[0].push(arrival);
      const bottles=new Map<number,BottlePose>();queues.forEach((ids,station)=>ids.forEach((id,slot)=>bottles.set(id,{x:X[station]+.55-slot*.43,station})));this.frames.push({t,bottles});
    }
  }
  resize(){const w=this.container.clientWidth,h=this.container.clientHeight;this.renderer.setSize(w,h);this.camera.aspect=w/h;this.camera.updateProjectionMatrix()}
  resetCamera(){this.camera.position.set(17,14,19);this.controls.target.set(0,.9,0);this.controls.update()}
  animate=()=>{this.raf=requestAnimationFrame(this.animate);const dt=Math.min(this.clock.getDelta(),.05);if(this.playing&&this.episode)this.time=Math.min(this.time+dt*this.speed,this.episode.cutoff_s);const active=!!this.episode&&this.playing&&this.time<this.episode.cutoff_s;const latest=new Map<Station,Record<string,number|boolean|string>>();for(const e of this.episode?.events||[]){if(e.t<=this.time)latest.set(e.station,{...latest.get(e.station),...e.values})}
    const stopped=(s:Station)=>{const v=latest.get(s)||{};return (v.moving===false&&Number(v.queue)>0)||v.running===false||v.blocked===true||v.held===true||v.hold===true||v.conveyor_running===false||v.belt_running===false||v.drive_running===false||v.feed_available===false||v.status==='held'||v.status==='stopped'||v.motor_running===false};
    this.movement=this.time;
    // Interpolate identity-preserving snapshots. Every journey and hold comes from
    // the observable transfer/arrival IDs, never the hidden scenario condition.
    let frameIndex=0;while(frameIndex+1<this.frames.length&&this.frames[frameIndex+1].t<=this.time)frameIndex++;
    const current=this.frames[frameIndex],next=this.frames[Math.min(frameIndex+1,this.frames.length-1)];
    const mix=current&&next&&next.t>current.t?Math.min(1,Math.max(0,(this.time-current.t)/(next.t-current.t))):0;
    const ids=new Set([...(current?.bottles.keys()||[]),...(next?.bottles.keys()||[])]);let slot=0;
    for(const id of ids){if(slot>=this.bottles.length)break;const b=this.bottles[slot++],from=current?.bottles.get(id),to=next?.bottles.get(id);const start=from?.x??-10.1,end=to?.x??10.1;const x=THREE.MathUtils.lerp(start,end,mix);b.visible=!!this.episode;b.position.set(x,1.33,0);b.userData.bottleId=id;b.children[3].visible=x>.55;b.children[4].visible=x>-2.95;}
    for(;slot<this.bottles.length;slot++)this.bottles[slot].visible=false;
    if(active){for(const r of this.rollers){const si=Math.min(4,Math.max(0,Math.floor((r.position.x+8.75)/3.5)));if(latest.get(STATIONS[si])?.moving===true)r.rotation.y+=dt*this.speed*2}if(latest.get('capper')?.moving===true){this.carousel.rotation.y+=dt*this.speed*.9;this.actuator.position.y=2.35+Math.sin(this.time*6)*.18}}
    this.beam.visible=!!this.episode&&latest.get('inspection')?.moving===true;this.beam.position.x=3.5+Math.sin(this.time*4)*.4;const scan=latest.get('inspection')||{};const mismatch=Number(scan.trigger_id)>0&&scan.trigger_id!==scan.frame_id;(this.beam.material as THREE.MeshBasicMaterial).color.set(mismatch?0xffb856:0x55ffd7);
    STATIONS.forEach((s,i)=>{const blocked=stopped(s)||(s==='inspection'&&mismatch);this.lights[i].material=blocked?this.amber:this.cyan;this.labels[i].classList.toggle('selected',s===this.selected);this.labels[i].classList.toggle('held',blocked);const v=new THREE.Vector3(X[i],-.05,1.9).project(this.camera);this.labels[i].style.left=`${(v.x*.5+.5)*this.container.clientWidth}px`;this.labels[i].style.top=`${(-v.y*.5+.5)*this.container.clientHeight}px`});this.controls.update();this.renderer.render(this.scene,this.camera);
  }
}
