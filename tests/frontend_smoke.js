// Optional Node.js smoke test: validates real API-backed rendering without a browser.
// It intentionally uses a tiny DOM stub, so it does not replace browser layout testing.
// Run with a temporary local server: node tests/frontend_smoke.js http://127.0.0.1:8000
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const base=process.argv[2]||'http://127.0.0.1:8000';
let cookie='';
const elements={};
function el(id){return elements[id]||=( {id,innerHTML:'',textContent:'',className:'',dataset:{},disabled:false,listeners:{},addEventListener(type,handler){this.listeners[type]=handler},scrollIntoView(){}} );}
const context=vm.createContext({
 console,document:{getElementById:el},window:{scrollTo(){}},setTimeout:()=>0,clearTimeout(){},confirm:()=>true,
 fetch:async(url,opts={})=>{
  const r=await fetch(base+url,{...opts,headers:{...(opts.headers||{}),...(cookie?{Cookie:cookie}:{})}});
  const c=r.headers.get('set-cookie');if(c)cookie=c.split(';')[0];return r;
 }
});
const run=expr=>vm.runInContext(expr,context);
(async()=>{
 run(fs.readFileSync(path.join(__dirname,'../static/app.js'),'utf-8'));
 for(let i=0;i<80&&!el('app').innerHTML.includes('Welcome back');i++)await new Promise(r=>setTimeout(r,25));
 assert.match(el('app').innerHTML,/Welcome back/);
 await run("(async()=>{const r=await api('demo',{});await initialize(r.user);})()");
 assert.match(el('content').innerHTML,/Hello, Demo!/);
 await run('sample()');assert.match(el('content').innerHTML,/Aarav Kulkarni/);
 const button={textContent:'Analyze resume',dataset:{},disabled:false};
 await el('app').listeners.submit({preventDefault(){},target:{id:'analysis-form',querySelector(){return button}}});
 assert.match(el('content').innerHTML,/Analysis results/);
 assert.match(el('content').innerHTML,/Skills to learn \(3\)/);
 assert.match(el('content').innerHTML,/Download PDF report/);
 await run("switchView('interview')");
 assert.match(el('content').innerHTML,/How would you make a webpage responsive/);
 el('app').listeners.input({target:{id:'answer',value:'I would use media queries, flexbox, grid and the viewport tag.'}});
 await el('app').listeners.submit({preventDefault(){},target:{id:'answer-form',querySelector(){return button}}});
 assert.match(el('content').innerHTML,/Practice feedback/);
 await run("switchView('history')");assert.match(el('content').innerHTML,/1 saved analyses/);assert.match(el('content').innerHTML,/1 saved answers/);
 await run("switchView('dashboard')");assert.match(el('content').innerHTML,/Frontend Developer/);
 console.log('Frontend logic smoke test passed: sign-in, sample, analysis, interview, history and dashboard rendered using live API responses.');
})().catch(e=>{console.error(e);process.exitCode=1;});
