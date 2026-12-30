// 用来源自己的渲染函数生成结构，和 GT 逐个元素对比。node check_structure.js source.html gt.html
const fs=require('fs'),vm=require('vm');
const s=fs.readFileSync(process.argv[2],'utf8'),g=fs.readFileSync(process.argv[3],'utf8');
const a=s.indexOf('var __vue_render__'),b=s.indexOf('__vue_render__._withStripped');
const flat=c=>c==null?[]:Array.isArray(c)?c.flatMap(flat):[c];
const el=(t,d,c)=>{if(Array.isArray(d)||d===undefined&&0){c=d;d={}};d=d||{};return{t,cls:d.staticClass||'',attrs:d.attrs||{},style:d.style||{},c:flat(c)}};
const me={_l:(n,f)=>(Array.isArray(n)?n:Array.from({length:n},(_,i)=>i+1)).map(f),$data:{speed:.5},stars:Array.from({length:200},()=>({style:{}})),$createElement:el};
me._self={_c:el};
const ctx={};vm.createContext(ctx);vm.runInContext(s.slice(a,b)+';this.R=__vue_render__;this.S=__vue_staticRenderFns__;',ctx);
me._m=i=>ctx.S[i].call(me);
const src=ctx.R.call(me);
const out=[];(function w(n,p){out.push(p+n.t+(n.cls?'.'+n.cls:'')+' '+Object.entries(n.attrs).map(([k,v])=>k+'='+v).sort().join(' ')+(n.style.opacity!==undefined?' opacity='+(+n.style.opacity.toFixed(4)):n.style.transform?' '+n.style.transform:''));n.c.forEach(x=>w(x,p+' '))})(src,'');
// GT 解析（结构简单，标签都成对）
const got=[];let dep=0,lines=0;
for(const m of g.slice(g.indexOf('<body>')+6,g.indexOf('</body>')).matchAll(/<(\/?)([\w]+)([^>]*)>/g)){
 if(m[1]){dep--;continue}
 const at={};for(const k of m[3].matchAll(/([\w-]+)(?:="([^"]*)")?/g))at[k[1]]=k[2]??'';
 const cls=at.class||'',st=at.style||'';delete at.class;delete at.style;
 if(cls==='line'){lines++;dep++;continue}
 const op=st.match(/opacity: ([\d.]+)/),tr=cls==='needle'&&st.match(/transform: (.*)/);
 if(m[2]==='input'){delete at.disabled;delete at.value}
 got.push(' '.repeat(dep)+m[2]+(cls?'.'+cls:'')+' '+Object.entries(at).map(([k,v])=>k+'='+v).sort().join(' ')+(op?' opacity='+ +op[1]:tr?' '+tr[1]:''));
 if(m[2]!=='input')dep++;
}
let bad=0;for(let i=0;i<Math.max(out.length,got.length);i++)if(out[i]!==got[i]){if(bad++<8)console.log('DIFF',i,'|',out[i],'|',got[i])}
console.log('来源元素',out.length,'GT 元素（不含流星）',got.length,'流星',lines,'不同',bad,'标签配平',dep===0);
