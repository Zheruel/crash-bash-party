// Victory-only costume pieces use the same baked facet lighting as the playable figures.
import * as THREE from 'three';

type Point = [number, number, number];
type Ring = [number, number, number, number?, number?]; // height, half width, depth, z and x offset
const vector = (p: Point) => new THREE.Vector3(...p);
const lamp = new THREE.Vector3(-.35, .8, .55).normalize();
const material = new THREE.MeshBasicMaterial({vertexColors:true, side:THREE.DoubleSide});
const cache = new Map<string, THREE.BufferGeometry>();

class Sculpt {
  positions: number[] = [];
  colors: number[] = [];

  triangle(color: number, a: Point, b: Point, c: Point) {
    const norm = vector(b).sub(vector(a)).cross(vector(c).sub(vector(a))).normalize();
    const tint = new THREE.Color(color).multiplyScalar(.68 + .34 * Math.max(0, norm.dot(lamp)) + .09 * norm.y);
    this.positions.push(...a,...b,...c);
    for (let i=0; i<3; i++) this.colors.push(tint.r,tint.g,tint.b);
  }

  rings(color: number, rows: Ring[], sides = 12) {
    const loops = rows.map(([y,w,d,z=0,x=0]) => Array.from({length:sides}, (_,i):Point => {
      const angle = i*2*Math.PI/sides;
      return [x+w*Math.sin(angle), y, z+d*Math.cos(angle)];
    }));
    for (let j=1; j<loops.length; j++) for (let i=0; i<sides; i++) {
      const a=loops[j-1], b=loops[j], k=(i+1)%sides;
      this.triangle(color,a[i],a[k],b[k]);
      this.triangle(color,a[i],b[k],b[i]);
    }
    for (let i=1; i<sides-1; i++) {
      this.triangle(color,loops[0][0],loops[0][i+1],loops[0][i]);
      const last=loops[loops.length-1];
      this.triangle(color,last[0],last[i],last[i+1]);
    }
  }

  stone(color: number, p: Point, rx: number, ry: number, rz: number, sides=10) {
    this.rings(color,[-.98,-.64,0,.64,.98].map(h=>
      [p[1]+ry*h, rx*Math.sqrt(1-h*h), rz*Math.sqrt(1-h*h), p[2],p[0]]),sides);
  }

  tube(color: number, a: Point, b: Point, r0: number, r1=r0, sides=8) {
    const from=vector(a), to=vector(b), normal=to.clone().sub(from).normalize();
    const u=new THREE.Vector3(0,0,1);
    if (Math.abs(u.dot(normal))>.9) u.set(1,0,0);
    u.cross(normal).normalize();
    const v=normal.clone().cross(u);
    const ring=(p:THREE.Vector3,r:number)=>Array.from({length:sides},(_,i)=>
      p.clone().addScaledVector(u,r*Math.cos(i*2*Math.PI/sides))
        .addScaledVector(v,r*Math.sin(i*2*Math.PI/sides)).toArray() as Point);
    const low=ring(from,r0), high=ring(to,r1);
    for (let i=0;i<sides;i++) {
      const k=(i+1)%sides;
      this.triangle(color,low[i],low[k],high[k]); this.triangle(color,low[i],high[k],high[i]);
      this.triangle(color,b,high[i],high[k]); this.triangle(color,a,low[k],low[i]);
    }
  }

  geometry() {
    const mesh = new THREE.BufferGeometry();
    mesh.setAttribute('position',new THREE.Float32BufferAttribute(this.positions,3));
    mesh.setAttribute('color',new THREE.Float32BufferAttribute(this.colors,3));
    return mesh;
  }
}

function piece(key:string, make:()=>Sculpt) {
  if (!cache.has(key)) cache.set(key,make().geometry());
  return new THREE.Mesh(cache.get(key)!,material);
}

function companion(side: number, seated: boolean) {
  const suit=side===1, skin=suit?0xb36e48:0xf0a071;
  const fabric=suit?0xf6e3c3:0x973361, shine=suit?0xffedd7:0xcc5781, metal=0xf3c15e;
  const s=new Sculpt();
  // An ivory trouser suit and a one-shoulder plum dress, each with its own shoes and hairstyle.
  for (const leg of [-1,1]) {
    const outside=leg===side, x=leg*.084;
    const knee:Point=[x+(outside?side*.032:0),seated?.52:.36,seated?.23:(outside?.080:.008)];
    const ankle:Point=[x+(outside?side*.07:-side*.012),seated?.21:.082,seated?.28:(outside?.065:-.030)];
    const hip:Point=[x,.76,0];
    s.tube(suit?fabric:skin,hip,knee,suit?.091:.081,suit?.077:.05);
    s.tube(suit?fabric:skin,knee,ankle,suit?.077:.052,suit?.087:.029);
    const [ax,ay,az]=ankle;
    s.rings(suit?0x694939:0x3d2039,[[ay-.073,.040,.077,az+.061,ax],[ay-.048,.045,.10,az+.050,ax],
      [ay-.014,.035,.059,az+.020,ax],[ay+.014,.031,.040,az,ax]],8);
    s.tube(metal,[ax,ay-.075,az-.023],[ax,ay-.014,az-.023],.012,.018);
    if(!suit)s.tube(0x713352,[ax,ay+.016,az],[ax,ay+.037,az],.034);
  }
  if (!suit) {
    const hem=seated?.56:.46, front=seated?.15:0;
    s.rings(fabric,[[hem,.192,seated?.182:.123,front],[hem+.036,.192,seated?.183:.129,front],[.73,.202,.132,.017],[.82,.187,.13,0],[.92,.129,.094,0]]);
    s.rings(shine,[[hem,.195,seated?.185:.127,front],[hem+.012,.195,seated?.185:.128,front]]);
  }
  s.rings(suit?fabric:skin,[[.74,.181,.124,0],[.84,.18,.119,0],[.92,.128,.088,0],[1.04,.153,.114,.007],
    [1.108,.18,.118,.008],[1.16,.199,.088,0],[1.20,.163,.073,0],[1.212,.078,.065,0]]);
  if (suit) {
    for (const sign of [-1,1]) {
      const chest:Point=[0,1.113,.142];
      const collar:Point=[sign*.101,1.194,.098];
      s.triangle(0x422c39,collar,[0,1.191,.101],chest);
      s.triangle(0x422c39,collar,chest,[sign*.058,1.105,.138]);
      s.triangle(0x422c39,[sign*.058,1.105,.138],chest,[0,.967,.144]);
    }
    for(const dir of [-1,1]){
      s.triangle(shine,[dir*.105,1.20,.093],[dir*.132,1.124,.103],[0,.967,.144]);
      s.triangle(0xd2ab80,[dir*.132,1.124,.103],[dir*.117,1.071,.120],[0,.967,.144]);
    }
    for (const y of [.945,.90]) s.stone(metal,[.016,y,.103],.012,.012,.008,6);
    s.rings(fabric,[[.733,.196,.137,0],[.77,.191,.136,0],[.858,.156,.113,0],[.925,.132,.094,0]]);
  } else {
    s.rings(fabric,[[.84,.174,.121,0],[.93,.134,.100,0],[1.025,.153,.12,.007],
      [1.092,.18,.127,.008],[1.117,.175,.119,.006]]);
    s.triangle(fabric,[-.17,1.10,.071],[.147,1.212,.045],[.166,1.11,.079]);
    s.triangle(shine,[-.14,1.093,.096],[.147,1.212,.046],[.083,1.128,.106]);
    s.rings(shine,[[.884,.151,.106,0],[.906,.144,.105,0]]);
    s.stone(metal,[.094,.90,.083],.023,.018,.012,7);
  }

  for (const arm of [-1,1]) {
    const outer=arm===side, shoulder:Point=[arm*.173,1.158,0];
    const elbow:Point=outer?[arm*.293,.976,.017]:[arm*.206,1.006,.070];
    // Inside hand rests on the winner's lapel, outside hand rests on her own hip.
    const hand:Point=outer?[arm*.145,.887,.100]:[arm*.375,1.123,.180];
    const sleeve=suit?fabric:skin;
    s.stone(sleeve,shoulder,.068,.065,.064);
    s.tube(sleeve,shoulder,elbow,.060,.046);
    s.stone(sleeve,elbow,.046,.046,.044);
    s.tube(suit?fabric:0x52253e,elbow,hand,.046,.029);
    s.stone(skin,hand,.042,.035,.026);
    s.stone(metal,[hand[0]+arm*.026,hand[1]-.008,hand[2]-.006],.014,.014,.014);
  }

  s.rings(skin,[[1.163,.074,.063,-.005],[1.229,.052,.054,-.007],[1.285,.049,.056,.001]]);
  s.rings(metal,[[1.212,.067,.062,-.003],[1.221,.062,.061,-.003]]);
  s.stone(metal,[0,1.197,.067],.014,.023,.009);
  for (const dir of [-1,1]) {
    const x=suit?.099:.126;
    s.tube(metal,[dir*x,1.365,.008],[dir*x,1.318,.012],.006);
    s.stone(suit?metal:0xffd2cf,[dir*x,1.313,.013],.012,.022,.012,6);
  }
  return s;
}

function cigar() {
  const s=new Sculpt(), mouth=vector([.047,.104,.160]), tip=vector([.172,.101,.385]);
  const p=(t:number)=>mouth.clone().lerp(tip,t).toArray() as Point;
  for(const [a,b,r0,r1,color] of [
    [0,.12,.016,.022,0x513025],[.12,.90,.022,.024,0x885036],[.37,.62,.023,.024,0xd9af57],
    [.42,.57,.024,.025,0x9e242e],[.48,.52,.025,.025,0xf4d981],[.89,.96,.024,.023,0x9b7b68],
    [.96,1,.023,.020,0xff7430],[1,1.008,.019,.016,0xffba56],
  ]) s.tube(color,p(a),p(b),r0,r1,10);
  return s;
}

export const hasJensenVictory = (model:number) => model>=9801 && model<=9813;
export const guestPortraits = 9814;

export function jensenVictory(model:number, rig:THREE.Object3D, portraits?:THREE.Object3D) {
  if (!hasJensenVictory(model)) return;
  const jacket=rig.getObjectByName('Jacket'), head=rig.getObjectByName('Head');
  if (!jacket || !head) return;
  const seated=![9801,9802,9808,9809,9810,9812].includes(model);
  const figures=[-1,1].map(side=>{
    const woman=piece('companion'+side+seated,()=>companion(side,seated));
    const portrait=portraits?.getObjectByName(side===1?'ChampagnePortrait':'PlumPortrait')?.clone();
    if (portrait) {
      portrait.position.set(0,1.253,.003);
      portrait.scale.x=side===1?.94:1.13;
      woman.add(portrait);
      jacket.add(woman);
    }
    woman.name=side===1?'ChampagneSuit':'PlumGown';
    woman.visible=false;
    woman.scale.setScalar(0); // Actor bounds include hidden meshes when positioning nameplates.
    return woman;
  });
  const havana=piece('cigar',cigar);
  havana.name='VictoryCigar';
  head.add(havana);
  havana.visible=false;
  havana.scale.setScalar(0);
  const ember=new THREE.Object3D(), scale=new THREE.Object3D();
  ember.name='CigarEmber'; ember.position.set(.172,.101,.385);
  scale.name='CigarSmokeScale'; scale.position.set(-.125,.003,-.225);
  ember.add(scale); havana.add(ember);

  return (visible:boolean,frame=0)=>{
    havana.visible=visible;
    havana.scale.setScalar(visible?1:0);
    for (let i=0;i<figures.length;i++) {
      const side=i*2-1, w=figures[i];
      w.visible=visible;
      w.scale.setScalar(visible?1:0);
      if (!visible) continue;
      const sway=Math.sin(frame*Math.PI*2/48+i*.7);
      w.position.set(side*(.521+.009*sway),-.693,.052);
      w.rotation.set(-.012,side*(-.23+.026*sway),side*(.055+.012*sway));
    }
  };
}
