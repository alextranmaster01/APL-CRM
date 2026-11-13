const http=require('node:http'),crypto=require('node:crypto'),{spawn}=require('node:child_process'),assert=require('node:assert/strict');
(async()=>{
 let partner='CUS-A',reads=[];
 const db=http.createServer((req,res)=>{const u=new URL(req.url,'http://localhost');const table=u.pathname.split('/').pop();reads.push(table);res.setHeader('Content-Type','application/json');res.end(JSON.stringify(table==='crm_payments'?[{id:1,partner,amount:1234,po_no:'PO-1',invoice_no:'HD1',payment_status:'Đợi thanh toán',eta_payment:'20/11/2026'}]:[]));});
 await new Promise(r=>db.listen(0,'127.0.0.1',r));
 const child=spawn(process.execPath,['node_modules/next/dist/bin/next','start','-p','3108'],{cwd:'web',env:{...process.env,MOCK:'0',SUPABASE_URL:'http://127.0.0.1:'+db.address().port,SUPABASE_KEY:'mock',SESSION_SECRET:'perf-test-only'},windowsHide:true,stdio:['ignore','pipe','pipe']});
 let output='';child.stdout.on('data',b=>output+=b);child.stderr.on('data',b=>output+=b);
 try{
  let ready=false;for(let i=0;i<50;i++){await new Promise(r=>setTimeout(r,300));try{const r=await fetch('http://127.0.0.1:3108/login');if(r.ok){ready=true;break;}}catch{}}
  assert.ok(ready,output);
  for(const name of ['A','B']){
   partner='CUS-'+name;reads=[];
   const body=Buffer.from(JSON.stringify({username:'audit-'+name,full_name:'audit-'+name,role:'Giám đốc',exp:Date.now()+60000})).toString('base64url');const sig=crypto.createHmac('sha256','perf-test-only').update(body).digest('base64url');
   const r=await fetch('http://127.0.0.1:3108/invoices?t=pay',{headers:{cookie:'apl_s='+body+'.'+sig}});const html=await r.text();
   assert.equal(r.status,200,output);assert.ok(html.includes(partner));if(name==='B')assert.ok(!html.includes('CUS-A'));
   assert.equal(reads.filter(t=>t==='crm_payments').length,1,JSON.stringify(reads));
   console.log('User '+name+': HTTP 200; crm_payments đọc đúng 1 lần; dữ liệu riêng request.');
  }
 }finally{child.kill();await new Promise(r=>db.close(r));}
})().catch(e=>{console.error(e);process.exit(1)});
