// 27/11 robot: gõ Item code, Giá vốn, AP (Enter), Giá bán '=ap' (CHƯA Enter) rồi bấm REVIEW -> phải ra 1,500,000.
// Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_giao_dien_moi/serve.py --server.port 8601 --server.headless true (cần ~/.streamlit/secrets.toml giả)
//       AUTHWAIT=60000 node tests-audit/e2e_bao_gia_ap_20261127/robot.js   (AUTHWAIT=0: không chờ; 60000: quá 60s kiểm đăng nhập)
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1440,height:1000}});
const W=ms=>p.waitForTimeout(ms);const idle=async()=>{for(let i=0;i<60;i++){await W(250);if(!(await p.locator('[data-testid="stStatusWidget"]').count()))return;}};const fs=require('fs');const log=m=>fs.appendFileSync('/tmp/robot_bao_gia.log',(Date.now()/1000).toFixed(1)+' JS '+m+'\n');
await p.goto('http://localhost:8601/?s=tok-audit_gd');await W(9000);
await p.getByRole('button',{name:'Báo giá',exact:true}).first().click();await W(5000);
await p.getByRole('button',{name:'Tạo mới báo giá'}).click();await W(5000);
await p.getByRole('button',{name:'🆕 Báo giá hàng mới'}).click();await W(6000);
await idle();await p.mouse.dblclick(410,337);await W(700);await p.keyboard.type('A1');await p.keyboard.press('Enter');await W(8000);
const AUTH=+process.env.AUTHWAIT||0; if(AUTH) await W(AUTH);
async function edit(k,v,enter,delay){await idle();log('edit '+k+' '+v);await p.mouse.click(330,337);await W(300);
  for(let i=0;i<k;i++){await p.keyboard.press('ArrowRight');await W(60);}
  await p.keyboard.press('Enter');await W(300);await p.keyboard.type(v,{delay:delay||0});if(enter)await p.keyboard.press('Enter');}
await edit(9,'1000000',1);await W(8000);await p.screenshot({path:'/tmp/v1.png'});
await edit(10,'1500000',1);await W(300);await p.screenshot({path:'/tmp/v2.png'});await W(+process.env.GAP||1000);
await edit(11,'=ap',0,400);
await p.screenshot({path:'/tmp/u1.png'});
log('click review');await p.getByRole('button',{name:/REVIEW BÁO GIÁ/}).click();await W(8000);
await p.screenshot({path:'/tmp/u2.png',fullPage:true});
const t=await p.innerText('body');const ok=/TỔNG CỘNG: 1,500,000/.test(t);console.log(ok?'PASS':'FAIL', t.slice(t.indexOf('TỔNG CỘNG'),t.indexOf('TỔNG CỘNG')+40));process.exitCode=ok?0:1;
await b.close();})();
