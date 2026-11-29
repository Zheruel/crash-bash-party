// Victory-only costume pieces use the same baked facet lighting as the playable figures.
import * as THREE from 'three';

type Point = [number, number, number];
type Ring = [number, number, number, number?, number?]; // height, half width, depth, z and x offset
const vector = (p: Point) => new THREE.Vector3(...p);
const lamp = new THREE.Vector3(-.45, .74, .62).normalize();
const rim = new THREE.Vector3(.75, .36, -.5).normalize();
const material = new THREE.MeshBasicMaterial({vertexColors:true, side:THREE.DoubleSide});
const cache = new Map<string, THREE.BufferGeometry>();

class Sculpt {
  positions: number[] = [];
  colors: number[] = [];

  triangle(color: number, a: Point, b: Point, c: Point) {
    const tint = new THREE.Color(color);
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

  // A continuous elliptical surface with an anatomical profile around each bend.
  limb(color:number, knots:[Point,number,number][], sides=12) {
    const loops=knots.map(([point,rx,rz],i)=>{
      const axis=vector(knots[Math.min(i+1,knots.length-1)][0]).sub(vector(knots[Math.max(i-1,0)][0])).normalize();
      const forward=new THREE.Vector3(0,0,1);
      if(Math.abs(forward.dot(axis))>.95)forward.set(0,1,0);
      const across=axis.clone().cross(forward).normalize();
      forward.copy(across).cross(axis);
      return Array.from({length:sides},(_,j)=> {
        const a=j*2*Math.PI/sides;
        return vector(point).addScaledVector(across,rx*Math.sin(a)).addScaledVector(forward,rz*Math.cos(a)).toArray() as Point;
      });
    });
    for(let i=1;i<loops.length;i++)for(let j=0;j<sides;j++){
      const lo=loops[i-1],hi=loops[i],k=(j+1)%sides;
      this.triangle(color,lo[j],lo[k],hi[k]); this.triangle(color,lo[j],hi[k],hi[j]);
    }
    for(let j=1;j<sides-1;j++){
      this.triangle(color,loops[0][0],loops[0][j+1],loops[0][j]);
      const last=loops[loops.length-1]; this.triangle(color,last[0],last[j],last[j+1]);
    }
  }

  geometry() {
    const mesh = new THREE.BufferGeometry();
    mesh.setAttribute('position',new THREE.Float32BufferAttribute(this.positions,3));
    mesh.computeVertexNormals();
    const normals=mesh.getAttribute('normal'), joins=new Map<string,THREE.Vector3[]>(), keys:string[]=[];
    for(let i=0;i<normals.count;i++){
      const key=this.positions.slice(i*3,i*3+3).map(x=>Math.round(x*100000)).join(',');
      const normal=new THREE.Vector3().fromBufferAttribute(normals,i);
      if(!joins.has(key)) joins.set(key,[]);
      joins.get(key)!.push(normal); keys.push(key);
    }
    const normal=new THREE.Vector3(), smooth=new THREE.Vector3();
    for(let i=0;i<normals.count;i++){
      normal.fromBufferAttribute(normals,i); smooth.set(0,0,0);
      for(const other of joins.get(keys[i])!) if(normal.dot(other)>.55)smooth.add(other);
      smooth.normalize();
      const light=.30+.69*Math.max(0,smooth.dot(lamp))+.20*Math.max(0,smooth.dot(rim));
      this.colors[3*i]*=light*1.028; this.colors[3*i+1]*=light; this.colors[3*i+2]*=.03+light*.97;
    }
    mesh.setAttribute('color',new THREE.Float32BufferAttribute(this.colors,3));
    return mesh;
  }
}

function piece(key:string, make:()=>Sculpt) {
  if (!cache.has(key)) cache.set(key,make().geometry());
  return new THREE.Mesh(cache.get(key)!,material);
}

const rose=0x9f375e, roseLight=0xc7597a, coral=0xf08378, slacks=0x343442, gold=0xe7b364;
const skinOf=(right:boolean)=> right ? 0xecb399 : 0xf4bc9a;
const mixPoint=(a:Point,b:Point,t:number):Point=>a.map((v,i)=>v+(b[i]-v)*t) as Point;

function cloth(s:Sculpt, color:number, rows:Ring[], folds:number, sides=32) {
  // Grain, panel highlights and irregular drape follow the garment around the figure.
  const base=new THREE.Color(color);
  const loops=rows.map(([y,w,d,z=0,x=0],i)=>Array.from({length:sides},(_,j):Point=>{
    const a=j*2*Math.PI/sides;
    const fold=folds*(Math.sin(7*a+y*5)+.32*Math.sin(12*a-y*3)+.22*Math.sin(20*a+i*.37));
    return [x+(w+fold)*Math.sin(a),y+.003*Math.sin(2*a+i*.27),z+(d+fold)*Math.cos(a)];
  }));
  for(let i=1;i<rows.length;i++)for(let j=0;j<sides;j++){
    const a=j*2*Math.PI/sides, k=(j+1)%sides;
    const satin=Math.max(0,Math.cos(a+.63+.17*Math.sin(rows[i][0]*13)))**9;
    const dye=base.clone().multiplyScalar(.88+.23*satin+.035*Math.sin(j*2+i)*satin).getHex();
    const low=loops[i-1],high=loops[i];
    s.triangle(dye,low[j],low[k],high[k]);s.triangle(dye,low[j],high[k],high[j]);
  }
  const last=loops[loops.length-1];
  for(let i=1;i<sides-1;i++)s.triangle(color,last[0],last[i],last[i+1]);
}

function fingers(s:Sculpt, wrist:Point, fingertips:Point, across:Point, color:number) {
  const origin=vector(wrist), aim=vector(fingertips).sub(origin).normalize();
  const lateral=vector(across).addScaledVector(aim,-aim.dot(vector(across))).normalize();
  const palm=lateral.clone().cross(aim).normalize();
  const p=(x:number,y:number,z:number):Point=>origin.clone().addScaledVector(lateral,x)
    .addScaledVector(aim,y).addScaledVector(palm,z).toArray() as Point;
  const handScale=.81;
  const knot=(x:number,y:number,z:number):Point=>p(x*handScale,y*handScale,z*handScale);
  s.limb(color,[[knot(0,-.007,0),.027,.019],[knot(0,.027,0),.036,.019],
    [knot(.001,.058,-.001),.036,.015],[knot(.002,.065,-.003),.030,.012]],10);
  for(let j=0;j<4;j++){
    const x=(j-1.5)*.019, length=[.047,.055,.050,.041][j];
    s.limb(color,[[knot(x,.057,0),.009,.010],[knot(x*1.06,.071,-.002),.0085,.009],
      [knot(x*1.15,.069+length*.64,-.006),.007,.0075],[knot(x*1.19,.069+length,-.014),.0048,.006]],7);
  }
  s.limb(color,[[knot(-.025,.019,0),.014,.013],[knot(-.043,.037,-.006),.012,.010],
    [knot(-.054,.062,-.013),.007,.008],[knot(-.055,.073,-.017),.004,.006]],8);
}

function lowerBody(right:boolean,seated:boolean) {
  const s=new Sculpt(), skin=skinOf(right), waist=right?.026:-.032;
  for(const leg of [-1,1]){
    const outer=right?leg===1:leg===-1;
    const hip:Point=[waist+leg*.083,.735,0];
    let knee:Point, ankle:Point;
    if(seated){
      knee=[waist+leg*(outer?.127:.079),outer?.63:.57,outer?.273:.228];
      ankle=[waist+leg*(outer?.163:.066),outer?.245:.204,outer?.254:.35];
    }else if(right){
      knee=outer?[.098,.373,-.009]:[-.026,.336,.113];
      ankle=outer?[.106,.079,-.047]:[.035,.079,.142];
    }else{
      knee=outer?[-.113,.374,-.014]:[.057,.352,.087];
      ankle=outer?[-.119,.081,-.055]:[.113,.081,.154];
    }
    const thigh=mixPoint(hip,knee,.39),calf=mixPoint(knee,ankle,.36);
    if(right){
      s.limb(slacks,[[hip,.097,.101],[thigh,.105,.105],[knee,.078,.084],[calf,.081,.077],
        [mixPoint(knee,ankle,.85),.078,.073],[ankle,.089,.080]],16);
      const crease=(p:Point,d:number):Point=>[p[0],p[1],p[2]+d];
      s.tube(0x4b4b55,crease(thigh,.101),crease(knee,.082),.0025,.002);
      s.tube(0x41404b,crease(knee,.082),crease(ankle,.079),.002,.0025);
    }else if(seated){
      const belowHem=mixPoint(knee,ankle,(knee[1]-.537)/(knee[1]-ankle[1]));
      s.limb(skin,[[belowHem,.052,.055],[calf,.057,.060],
        [mixPoint(knee,ankle,.73),.039,.041],[ankle,.029,.032]],16);
    }else{
      s.limb(skin,[[hip,.090,.098],[thigh,.088,.091],[mixPoint(hip,knee,.8),.060,.062],
        [knee,.054,.055],[mixPoint(knee,ankle,.17),.048,.053],[calf,.060,.061],
        [mixPoint(knee,ankle,.72),.040,.042],[ankle,.029,.032]],16);
    }
    const [x,y,z]=ankle, shoe=right?0x24212c:0x71344a;
    s.rings(shoe,[[y-.072,.037,.097,z+.059,x],[y-.057,.044,.105,z+.056,x],
      [y-.036,.042,.084,z+.04,x],[y-.012,.031,.041,z+.003,x],[y+.009,.027,.032,z-.005,x]],12);
    s.tube(shoe,[x,y-.073,z-.029],[x,y-.027,z-.023],.011,.020);
    if(!right){
      s.rings(0x9a6462,[[y+.011,.031,.033,z,x],[y+.022,.032,.035,z,x]],12);
      s.stone(gold,[x+leg*.031,y+.016,z+.006],.006,.009,.005);
    }
  }
  if(right){
    cloth(s,slacks,[[.69,.188,.122,0,.026],[.744,.187,.125,0,.028],[.797,.172,.119,.001,.022],
      [.847,.15,.107,0,.013],[.887,.133,.097,0,.007]],.0015);
    cloth(s,0x282630,[[.842,.153,.110,0,.013],[.87,.142,.104,0,.010]],.0008);
    s.stone(0xba946c,[.012,.858,.108],.022,.010,.004,8);
  }else{
    const low=seated?.52:.454;
    cloth(s,rose,[[low,.184,seated?.177:.129,seated?.142:.028,-.017],[low+.022,.188,seated?.178:.13,seated?.14:.027,-.018],
      [.60,.190,seated?.164:.132,seated?.111:.023,-.025],[.70,.207,.150,seated?.055:.014,-.037],
      [.77,.204,.144,.011,-.034],[.832,.178,.123,.006,-.019],[.902,.139,.101,.004,-.004]],.0053);
  }
  return s;
}

function upperBody(right:boolean) {
  const s=new Sculpt(), skin=skinOf(right), lean=right?-.049:.059;
  const shoulder=(side:number):Point=>[lean+side*.146,1.156+(side===(right?1:-1)?-.014:.018),right?-.007:.014];
  // Shoulder line, waist and collar are offset from the pelvis: feet can stay planted while the upper body leans in.
  const chest:Ring[]=[[.795,.184,.126,.006,right?.025:-.029],[.845,.162,.112,.005,right?.013:-.014],
    [.891,.134,.098,.007,0],[.939,.130,.098,.009,lean*.16],[.99,.137,.106,.003,lean*.48],[1.052,.154,.125,.014,lean*.62],
    [1.092,.166,.126,.014,lean*.72],[1.13,.173,.104,.007,lean*.8],
    [1.156,.177,.089,.003,lean*.88],[1.178,.151,.078,0,lean*.94],
    [1.201,.088,.063,0,lean],[1.211,.066,.056,-.004,lean]];
  s.rings(skin,chest.filter(row=>row[0]>=.99),32);
  if(!right){
    for(let i=0;i<5;i++){
      const y=.857+i*.023;
      s.limb(i%2?roseLight:0xab4469,[[[-.138+i*.004,y+.012,.058],.002,.002],
        [[-.071,y+.009,.106],.0034,.003],[[.033,y+.027,.118],.003,.0025],
        [[.10,y+.054,.081],.0015,.002]],7);
    }
  }
  // Fit the actual edge to the underlying ribcage. The skin remains visible inside the neckline and armholes.
  const sides=40, shell:Point[][]=[];
  for(let row=0;row<=20;row++){
    const loop:Point[]=[];
    for(let j=0;j<sides;j++){
      const angle=j*2*Math.PI/sides, sn=Math.sin(angle), cs=Math.cos(angle);
      const straps=Math.exp(-((Math.abs(sn)-.72)**2)/.046);
      const top=right ? 1.126+.072*straps+.037*Math.max(0,-cs) : 1.128+.065*Math.exp(-((sn+.74)**2)/.21)-.014*sn;
      const bottom=right?.864:.813,y=bottom+(Math.min(1.201,top)-bottom)*row/20;
      const i=chest.findIndex((r,k)=>k>0&&r[0]>=y), lo=chest[i-1], hi=chest[i];
      const t=(y-lo[0])/(hi[0]-lo[0]);
      const r=(n:number)=>(lo[n]??0)*(1-t)+(hi[n]??0)*t;
      const fold=(.002+.002*(1-row/20))*Math.cos(7*angle+y*8);
      loop.push([r(4)+(r(1)+.007+fold)*sn,y,r(3)+(r(2)+.010+fold)*cs]);
    }
    shell.push(loop);
  }
  for(let row=1;row<shell.length;row++)for(let j=0;j<sides;j++){
    const k=(j+1)%sides,l=shell[row-1],h=shell[row];
    s.triangle(right?coral:rose,l[j],l[k],h[k]);s.triangle(right?coral:rose,l[j],h[k],h[j]);
    if(row===20)s.tube(right?0xe98175:roseLight,h[j],h[k],.0034,.0034,6);
  }
  for(const dir of [-1,1]){
    const outer=dir===(right?1:-1);
    const sh=shoulder(dir);
    let elbow:Point,wrist:Point,tip:Point,across:Point;
    if(!outer) {
      // Relaxed arm around his back, leaving the front of both jackets unobstructed.
      elbow=right?[-.26,1.00,-.116]:[.242,.992,-.097];
      wrist=right?[-.424,.968,-.108]:[.411,.915,-.111];
      tip=right?[-.50,.979,-.09]:[.49,.919,-.098];
      across=[0,1,0];
    }else if(right){
      // The right companion touches the hand draped over her shoulder.
      elbow=[.244,.977,.083]; wrist=[.180,1.074,.101]; tip=[.111,1.127,.080];
      across=[.40,.83,-.27];
    }else{
      // Her outside arm falls against the dress; the wrist turns toward her thigh.
      elbow=[-.192,.952,.033]; wrist=[-.188,.786,.090]; tip=[-.159,.696,.099];
      across=[.84,.08,-.53];
    }
    s.limb(skin,[[sh,.060,.063],[mixPoint(sh,elbow,.22),.059,.060],[mixPoint(sh,elbow,.50),.051,.054],
      [mixPoint(sh,elbow,.79),.040,.043],[elbow,.037,.037],[mixPoint(elbow,wrist,.23),.040,.039],
      [mixPoint(elbow,wrist,.63),.032,.033],[wrist,.025,.024]],14);
    fingers(s,wrist,tip,across,skin);
    if(outer){
      const b=mixPoint(elbow,wrist,.90),e=mixPoint(elbow,wrist,.96);
      s.limb(gold,[[b,.028,.027],[e,.027,.026]],12);
    }
  }
  s.rings(skin,[[1.168,.075,.064,-.004,lean],[1.206,.057,.052,-.006,lean],
    [1.249,.048,.05,.002,lean],[1.286,.048,.052,.005,lean]],16);
  s.rings(gold,[[1.204,.062,.059,0,lean],[1.209,.061,.058,0,lean]],16);
  s.stone(gold,[lean,1.192,.068],.009,.017,.004);
  return s;
}

function ponytail() {
  const s=new Sculpt();
  for(let j=0;j<7;j++){
    const a=(j-3)/3;
    s.limb(j%2?0x39291f:0x493329,[[[-.05+a*.040,1.355,-.087],.027,.030],
      [[-.045+a*.056,1.303,-.094],.030,.030],[[-.036+a*.049,1.235,-.095],.027,.029],
      [[-.015+a*.04,1.177,-.100],.022,.023],[[.007+a*.025,1.124+Math.abs(a)*.022,-.087],.012,.016],
      [[.011+a*.021,1.103+Math.abs(a)*.025,-.082],.002,.003]],9);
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
    const right=side===1, lower=piece('legs'+side+seated,()=>lowerBody(right,seated));
    const upper=piece('torso'+side,()=>upperBody(right)), pivot=new THREE.Group();
    pivot.position.y=.817; upper.position.y=-.817;
    lower.add(pivot); pivot.add(upper);
    const portrait=portraits?.getObjectByName(right?'ChampagnePortrait':'PlumPortrait')?.clone();
    if (portrait) {
      portrait.position.set(right?-.049:.059,1.253,.005);
      portrait.scale.x=right?.94:1.07;
      upper.add(portrait);
      if(right)upper.add(piece('ponytail',ponytail));
      jacket.add(lower);
    }
    lower.name=right?'ChampagneSuit':'PlumGown';
    lower.visible=false;
    lower.scale.setScalar(0);
    return {lower,pivot,portrait};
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
      const right=i===1, {lower,pivot,portrait}=figures[i];
      lower.visible=visible;
      lower.scale.setScalar(visible?1:0);
      if (!visible) continue;
      const sway=Math.sin(frame*Math.PI*2/48+i*1.8);
      lower.position.set(right?.531:-.519,-.695,right?.007:.048);
      lower.rotation.y=right?-.30:.21;
      pivot.rotation.set(-.018+.009*sway, right?-.042:.029,(right?.039:-.037)+.008*sway);
      if(portrait)portrait.rotation.set(right?.019:-.018,(right?.128:-.098)+.018*sway,right?.100:-.095);

    }
  };
}
