// node fila.js  — feed.js, depois.js e legenda.js de verdade; Douyin e PC simulados
const fs=require('fs'),vm=require('vm'),A=require('assert'),J=__dirname+'/../app-tv/js';
let now=1e6,rec,vistos,pronto,est,falas,prox=0,passo,posts,log,avisos,pc=true,t0,tocando;const ls={},caixa={};
const item=n=>({aweme_id:String(n),desc:'t',create_time:1,author:{nickname:'a',sec_uid:'s'},statistics:{},video:{duration:(durs[n-10000]||20)*1000,width:720,height:1280,play_addr:{uri:'v0200fg12345',url_list:['https://x/y']},cover:{url_list:['c']}}});let durs={},medios=null,pedMed=0;
const c={console,LEGENDA_PC:'http://pc',JSON,Math,Date:class extends Date{static now(){return now}},setTimeout:()=>0,clearTimeout(){},setInterval:f=>{passo=f},Promise,localStorage:{getItem:k=>k in ls?ls[k]:null,setItem:(k,v)=>{ls[k]=v},removeItem:k=>{delete ls[k]}},Log:{report:(k,m)=>log.push(k+' '+m)},Diag:{priv:x=>x,upload(){}},Account:{loggedIn:()=>true},
Bridge:{post:()=>{pedMed++;if(!medios)return Promise.reject(new Error('超时'));const l=medios.splice(0,20).map(([n,d])=>{const x=item(n);x.video.duration=d*1000;return x});return Promise.resolve({status_code:0,has_more:1,aweme_list:l})},get:()=>{const l=Array.from({length:10},()=>item(10000+prox++));return Promise.resolve({status_code:0,has_more:1,aweme_list:l,data:l.map(aweme=>({aweme}))})}},document:{getElementById:i=>i==='legenda'?caixa:null,querySelector:()=>null},Player:{state:()=>({id:tocando,shown:true,t:1})},
XMLHttpRequest:function(){this.open=(m,u)=>this.u=u;this.send=b=>{if(!pc)return this.onerror();this.status=200;if(this.u.endsWith('/fila')){posts++;const j=JSON.parse(b),v=j.videos.map(x=>x.id);this.responseText=JSON.stringify({prontos:v.filter(i=>pronto.has(i)),guardados:Object.fromEntries(j.guardados.filter(x=>est[x.id]).map(x=>[x.id,est[x.id]])),recusados:v.filter(i=>rec.has(i)&&vistos.has(i))});v.forEach(i=>vistos.add(i))}else this.responseText=JSON.stringify(falas?{estado:'pronto',fonte:'audio',final:true,falas}:{estado:'fila'});this.onload()}}};
vm.createContext(c);const carga=(f,n)=>vm.runInContext(fs.readFileSync(J+'/'+f,'utf8')+`;this.${n}=${n}`,c);const esp=()=>new Promise(r=>setImmediate(r));
async function caso(nome,o={}){const ids=l=>new Set((l||[]).map(x=>String(10000+x)));rec=ids(o.grandes);pronto=ids(o.prontos);durs={};(o.longos||[]).forEach(x=>durs[x]=300);est={};falas=null;vistos=new Set();prox=0;log=[];avisos=[];posts=0;pc=o.pc!==false;medios=o.medios||null;pedMed=0;if(o.prontosIds)o.prontosIds.forEach(x=>pronto.add(String(x)));for(const k in ls)delete ls[k];
 carga('dublar.js','Dublar');carga('feed.js','Feed');carga('depois.js','Depois');carga('legenda.js','Legenda');const f=c.Feed.create(o.kind||'recommend');c.Depois.ligar(()=>f,(m,it)=>avisos.push(m+' '+it.id));const v=[];
 for(let i=0;i<(o.n||14);i++){const it=await f.next();await esp();await esp();now+=10;const t=f.kind==='recommend'?c.Depois.retomar(it.id):0;tocando=it.id;v.push(+it.id-10000);if(t)t0=[+it.id-10000,t];
  c.Legenda.trocar(it,n=>f.peek(n),m=>avisos.push(m),o.pagina?null:f.puxar,o.pagina?null:f.remover);
  if(o.em)o.em(i,it,f);if(!o.rapido)for(let k=0;k<10;k++){now+=800;const p=f.peekNext();passo();A.equal(f.peekNext().id,p.id,'mexeu no próximo já carregado')}
  if(o.guardar===i)c.Depois.guardar(it,7,!!o.ja);await esp()}
 console.log(nome.padEnd(24),v.join(' '),'| pedidos',posts);if(!o.repete)A.equal(new Set(v).size,v.length);return v}
(async()=>{const tudo=[...Array(14).keys()];let v;
 A.deepEqual(await caso('normal'),tudo);
 v=await caso('grandes 5 8 9 10',{grandes:[5,8,9,10]});for(const x of [5,8,9,10])A.ok(!v.includes(x));A.equal(log.filter(x=>/tirado/.test(x)).length,4);
 v=await caso('grandes 0 1 2',{grandes:[0,1,2]});A.equal(v[0],0);A.ok(!v.includes(2));
 v=await caso('passando rápido',{grandes:[5,8],rapido:true});A.ok(!v.includes(5)&&!v.includes(8));
 v=await caso('muitos grandes',{grandes:[...Array(40).keys()].slice(3)});A.equal(v.length,14);
 v=await caso('grande guardado',{grandes:[2],guardar:2,ja:true,repete:true});A.equal(v.filter(x=>x===2).length,v[2]===2?2:0);
 A.deepEqual(await caso('grande em Seguindo',{grandes:[5],kind:'follow'}),tudo);A.deepEqual(await caso('grande em perfil',{grandes:[5],pagina:true}),tudo);
 A.deepEqual(await caso('PC desligado',{grandes:[5],longos:[6],pc:false}),tudo);
 v=await caso('longo sem legenda',{longos:[4]});A.ok(v.indexOf(4)>4);A.deepEqual(await caso('longo já pronto',{longos:[4],prontos:[4]}),tudo);
 t0=null;v=await caso('botão Depois',{guardar:2,repete:true,em:i=>{if(i===5)est['10002']='pronta'}});A.equal(v.filter(x=>x===2).length,2);A.deepEqual(t0,[2,7]);A.equal(avisos.filter(x=>/^Legenda pronta 10002/.test(x)).length,1);
 const D=c.Depois;A.deepEqual(D.lista().map(g=>[g.it.id,g.estado,g.voltou]),[['10002','pronta',true]],'sumiu da lista só por ter passado');A.equal(D.pendentes().length,0);carga('depois.js','Depois');A.equal(c.Depois.lista().length,1,'não ficou gravado');c.Depois.assistido('10002');A.equal(c.Depois.lista().length,0);
 v=await caso('Depois já pronta',{guardar:2,ja:true,repete:true});A.equal(v.filter(x=>x===2).length,2);A.equal(c.Depois.lista()[0].estado,'pronta');
 v=await caso('Depois sem resposta',{guardar:2,repete:true,n:14});A.equal(v.filter(x=>x===2).length,1);A.equal(c.Depois.pendentes().length,1);
 est['10002']='pronta';avisos=[];c.Legenda.trocar({id:'room1',live:true},()=>null,()=>{});now+=20000;passo();A.equal(avisos.length,1,'numa live não avisou');
 const M=()=>Array.from({length:40},(_,i)=>[20000+i,[20,90,150,700][i%4]]);const bom=x=>x>=10000&&[90,150].includes([20,90,150,700][(x-10000)%4]);const todos=Array.from({length:40},(_,i)=>20000+i);
 v=await caso('mistura de médios',{medios:M(),prontosIds:todos,n:24});let med=v.filter(x=>x>=10000);A.ok(med.length>=3&&med.every(bom));A.ok(v.every((x,i)=>i<2||v.slice(i-2,i+1).some(y=>y<10000)),'três médios seguidos');
 v=await caso('médios sem legenda ainda',{medios:M(),n:24});A.ok(v.filter(x=>x>=10000).length>=2&&v.filter(x=>x>=10000).every(bom));
 A.equal((await caso('Destaques fora do ar',{n:24})).filter(x=>x>=10000).length,0);A.ok(pedMed<=4,'insistiu '+pedMed);
 v=await caso('Douyin já manda médios',{medios:M(),longos:[2,5,8,11,14,17,20,23],prontos:[2,5,8,11,14,17,20,23],prontosIds:todos,n:20});A.equal(v.filter(x=>x>=10000).length,0);
 A.deepEqual(await caso('Seguindo não mistura',{kind:'follow',medios:M()}),tudo);A.equal(pedMed,0);
 await caso('legenda aparece',{n:1,em:()=>{falas=[[0,2,'Oi']]}});A.equal(caixa.textContent,'Oi');A.equal(caixa.className,'show');
 console.log('fila ok')})().catch(e=>{console.error(e);process.exit(1)});
