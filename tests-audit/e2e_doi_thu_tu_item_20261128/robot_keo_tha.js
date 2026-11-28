// Chạy: streamlit run tests-audit/e2e_doi_thu_tu_item_20261128/mini_app.py --server.port 8612 --server.headless true ; node robot_keo_tha.js
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1100,height:900}});const W=ms=>p.waitForTimeout(ms);
await p.goto('http://localhost:8612/');await W(5000);
await p.getByRole('button',{name:'↕ Kéo thả'}).click();await W(2500);
const f=p.frameLocator('iframe[title="crm_sortable.crm_sortable"]');
async function drag(from,to){const a=await f.locator('.r').nth(from).boundingBox(),c=await f.locator('.r').nth(to).boundingBox();
  await p.mouse.move(a.x+60,a.y+a.height/2);await p.mouse.down();
  for(let i=1;i<=10;i++){await p.mouse.move(a.x+60,a.y+a.height/2+(c.y-a.y)*i/10);await W(30);}
  await p.mouse.up();await W(3500);}
await p.screenshot({path:process.env.OUT+'/1_truoc.png'});
await drag(5,1);   // dòng 6 lên vị trí 2
let t=await p.innerText('body');const ok1=t.includes('ORDER=IT-1,IT-6,IT-2,IT-3,IT-4,IT-5,IT-7,IT-8|NO=1,2,3,4,5,6,7,8');
await p.screenshot({path:process.env.OUT+'/2_sau_6_len_2.png'});
if(!(await f.locator('.r').count())){await p.getByRole('button',{name:'↕ Kéo thả'}).click();await W(2000);}
await drag(7,0);   // dòng cuối lên đầu
t=await p.innerText('body');const ok2=t.includes('ORDER=IT-8,IT-1,IT-6');
await p.screenshot({path:process.env.OUT+'/3_cuoi_len_dau.png'});
console.log(ok1?'PASS':'FAIL','6->2',ok2?'PASS':'FAIL','8->1',t.match(/ORDER=[^\n]*/)?.[0]);process.exitCode=ok1&&ok2?0:1;await b.close();})();
