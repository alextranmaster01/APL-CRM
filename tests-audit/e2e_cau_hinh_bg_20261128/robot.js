// 28/11 robot: bấm "Sửa thông tin & Công thức" 6 lần + gõ End user/Buyer phải 0 lần chạy lại; Apply chi phí / Apply Unit ra đúng.
// Chạy: TZ=ICT-7 streamlit run tests-audit/e2e_giao_dien_moi/serve.py --server.port 8601 --server.headless true ; node tests-audit/e2e_cau_hinh_bg_20261128/robot.js (PORT=8602 để đo bản cũ)
const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1440,height:1000}});
const W=ms=>p.waitForTimeout(ms);
const busy=async()=>!!(await p.locator('[data-testid="stStatusWidget"]').count());
const idle=async()=>{for(let i=0;i<240;i++){await W(100);if(!(await busy()))return;}};
const R=async()=>((await p.innerText('body')).match(/[0-9]+ hạng mục/)||[''])[0];
async function timed(name,fn){await idle();await W(500);const t=Date.now();await fn();let saw=false;for(let i=0;i<30;i++){await W(50);if(await busy()){saw=true;break;}}await idle();console.log(name,await R(),saw?((Date.now()-t)/1000).toFixed(2)+'s rerun':'no rerun');}
await p.goto('http://localhost:'+(process.env.PORT||8601)+'/?s=tok-audit_gd');await W(9000);await idle();
await p.goto('http://localhost:'+(process.env.PORT||8601)+'/?s=tok-audit_gd&p=B%C3%A1o%20gi%C3%A1');await W(6000);await p.screenshot({path:'/tmp/a.png'});await W(3000);await idle();
await p.getByRole('button',{name:'Tạo mới báo giá'}).click();await W(3000);await idle();
await p.getByRole('button',{name:'🆕 Báo giá hàng mới'}).click();await W(4000);await idle();
await p.mouse.dblclick(410,337);await W(700);await p.keyboard.type('A1');await p.keyboard.press('Enter');await W(4000);await idle();
const tg=p.getByRole('button',{name:/Sửa thông tin/});console.log('installed',await p.evaluate(()=>!!window.__aplQuoteSettingsToggle));await W(3000);console.log('installed',await p.evaluate(()=>!!window.__aplQuoteSettingsToggle));
for(let i=0;i<3;i++){await timed('toggle open',()=>tg.click());await timed('toggle close',()=>tg.click());}
await tg.click();await idle();
const eu=p.getByLabel('End user %');
for(let i=0;i<3;i++){await timed('type End user',async()=>{await eu.fill(String(i+1));await eu.press('Tab');});}
await timed('type Buyer',async()=>{const x=p.getByLabel('Buyer %');await x.fill('2');await x.press('Tab');});
await p.screenshot({path:'/tmp/t0.png'});
await timed('Apply chi phi',()=>p.getByRole('button',{name:/Apply chi phí/}).click());
console.log('vals',await eu.inputValue(),await p.getByLabel('Buyer %').inputValue());
await timed('click outside',()=>p.mouse.click(700,900));
console.log('panel visible',await p.locator('.st-key-q_editor_full_settings').isVisible());
await tg.click();await W(500);
console.log('rows',((await p.innerText('body')).match(/[0-9]+ hạng mục/)||[''])[0]);const un=p.getByLabel('🧮 Giá bán (mọi dòng)');await un.fill('1000000');
await timed('Apply Unit',()=>p.getByRole('button',{name:'Apply Unit'}).click());
await p.screenshot({path:'/tmp/t1.png'});let body=await p.innerText('body');console.log('tong', (body.match(/Tổng [0-9,]+ VND/)||[''])[0]);
const tx=p.getByLabel('Thuế NK %');await tx.fill('7');
await timed('Apply chi phi 2',()=>p.getByRole('button',{name:/Apply chi phí/}).click());
body=await p.innerText('body');console.log('summary', (body.match(/Thuế NK [0-9.]+%/)||[''])[0]);
await p.screenshot({path:'/tmp/t2.png'});
await eu.fill('9');await timed('toggle Remark (rerun ngoài form)',()=>p.getByText('Remark',{exact:true}).click());console.log('End user sau rerun ngoài form =',await eu.inputValue());
await p.screenshot({path:'/tmp/t.png'});
await b.close();})();
