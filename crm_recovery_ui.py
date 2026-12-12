"""Password-protected UI for the common recovery planner and atomic RPC."""
import uuid
from crm_recovery import TABLES,plan_delete

def fresh_reader(client):
    def read(table):
        rows=[];offset=0
        while True:
            query=client.table(table).select('*')
            fields={'crm_po_registry':('po_uid',),'crm_po_aliases':('customer_key','alias_po'),
                    'crm_quote_archives':('customer','quote_no'),'crm_repair_jobs':('job_key',),
                    'crm_quotations_log':('history_id','item_code','specs','id','winrate_row_id')}.get(table,('id',))
            for field in fields:query=query.order(field)
            page=query.range(offset,offset+999).execute().data
            if page is None:raise ValueError('Không đọc được '+table)
            rows.extend(page)
            if len(page)<1000:return rows
            offset+=1000
    return read

def render_box(st,client,actor,verify,invalidate,key,scope,label,identity=None,button='⚠️ Reset tab này',list_backups=None):
    with st.popover(button):
        st.caption('Tự lưu bản chụp trước khi xoá. Khôi phục toàn bộ bằng một nút; không khôi phục từng phần.')
        _plan_delete_flow(st,client,actor,verify,invalidate,key,scope,label,identity)
        with st.expander('↩ Khôi phục từ backup'):render_restore(st,client,actor,verify,invalidate,key,(scope,),list_backups)

def _plan_delete_flow(st,client,actor,verify,invalidate,key,scope,label,identity=None,pw_label='Mật khẩu của bạn'):
    """Kiểm tra → bảng dòng bị xoá → tick hiểu + mật khẩu → RPC xoá kèm bản chụp. Dùng chung Reset tab / Reset data."""
    state_key='recovery_plan_'+key
    if st.button('Kiểm tra dữ liệu liên quan',key=key+'_preview'):
        try:
            plan=plan_delete(fresh_reader(client),scope,identity,actor=actor)
            st.session_state[state_key]={'plan':plan,'request_id':str(uuid.uuid4()),'identity':identity}
        except Exception as error:
            st.session_state.pop(state_key,None);st.error('Chưa thể xoá: '+str(error))
    saved=st.session_state.get(state_key)
    if saved and saved.get('identity')!=identity:
        st.session_state.pop(state_key,None);saved=None
    if not saved:return
    plan=saved['plan'];total=sum(plan['counts'].values())+sum(plan['updated_counts'].values())
    st.warning(f'Xoá {label}: {total:,} dòng và các liên kết bên dưới. Sau khi xoá phải làm lại từ đầu, hoặc khôi phục CẢ bản chụp. Không tiếp tục dùng chứng từ / file PO cũ để ghi số liệu.')
    st.dataframe([{'Bảng dữ liệu':t,'Dòng bị xoá':n,'Liên kết cập nhật':plan['updated_counts'].get(t,0)} for t,n in plan['counts'].items()]+[{'Bảng dữ liệu':t,'Dòng bị xoá':0,'Liên kết cập nhật':n} for t,n in plan['updated_counts'].items() if t not in plan['counts']],hide_index=True)
    st.caption('File gốc được giữ làm bằng chứng/backup, không còn là hồ sơ hoạt động của PO đã xoá.')
    confirm=st.checkbox('Tôi hiểu sẽ xoá toàn bộ thông tin liên quan và phải làm lại từ đầu',key=key+'_confirm')
    password=st.text_input(pw_label,type='password',key=key+'_password')
    if st.button('🗑 Xoá toàn bộ phạm vi trên và lưu backup',key=key+'_delete',disabled=not total,type='primary'):
        if not confirm or not verify(password):st.error('Cần xác nhận và mật khẩu đúng. Chưa xoá dữ liệu.');return
        try:
            result=client.rpc('crm_recover_data',dict(p_action='delete',p_actor=actor,p_id=saved['request_id'],p_plan=plan)).execute().data
            if not result or not result.get('id'):raise ValueError('Chưa nhận được xác nhận; giữ mã thao tác để kiểm tra lại an toàn.')
            st.session_state['recovery_last_id']=result['id']
            st.session_state.pop(state_key,None)
            invalidate();st.session_state['_quick_delete_msg']='Đã lưu bản chụp và xoá đầy đủ. Mã backup: '+str(result['id']);st.rerun()   # báo sau rerun (invalidate xoá session)
        except Exception as error:st.error('Chưa hoàn tất: '+str(error))

def render_reset_center(st,client,actor,verify,verify_master,invalidate,tabs,current=None,list_backups=None,master_ready=True):
    """17/11 anh Alex: 1 nút Reset data dùng chung. Chọn tab → mật khẩu của bạn; Reset all → mật khẩu tối thượng (Secrets).
    tabs: {nhãn tab: scope}. Luôn tự lưu bản chụp; tài khoản / phân quyền / cài đặt không bao giờ bị xoá."""
    with st.popover('🗑 Reset data',help='Xoá dữ liệu theo tab, tự lưu bản chụp để khôi phục'):
        mode=st.segmented_control('Phạm vi',['Chọn tab','Reset all'],default='Chọn tab',key='rc_mode') or 'Chọn tab'
        if mode=='Reset all':
            master=st.checkbox('Xoá cả Master data (khách, NCC, mã hàng, giá cũ, MISA, template)',key='rc_master')
            picked=[t for t,sc in tabs.items() if sc!='master' or master]
            st.caption('Xoá sạch: '+', '.join(picked)+'. Tài khoản, phân quyền, cài đặt giữ nguyên.')
            if not master_ready:
                st.warning('Chưa có mật khẩu tối thượng. Thêm reset_all_password vào Streamlit Secrets rồi tải lại app.');picked=[]
            check,pw_label=verify_master,'Mật khẩu tối thượng'
        else:
            picked=st.multiselect('Tab cần reset',list(tabs),default=[current] if current in tabs else None,key='rc_tabs_'+str(current),placeholder='Chọn 1 hoặc nhiều tab')
            check,pw_label=verify,'Mật khẩu của bạn'
        scopes=sorted({tabs[t] for t in picked})
        if scopes:
            scope,identity=(scopes[0],None) if len(scopes)==1 and mode!='Reset all' else ('multi',{'scopes':scopes,'all':mode=='Reset all'})
            _plan_delete_flow(st,client,actor,check,invalidate,'rc_'+'_'.join(scopes)+('_all' if mode=='Reset all' else ''),scope,', '.join(picked),identity,pw_label)
        with st.expander('↩ Khôi phục từ backup'):render_restore(st,client,actor,verify,invalidate,'rc',tuple(sorted(set(tabs.values())))+('multi',),list_backups)

def list_backups_raw(client,scopes):
    return client.table('crm_data_backups').select('id,created_at,actor,scope,restored_at,identity:plan->identity').is_('restored_at','null').in_('scope',list(scopes)).order('created_at',desc=True).limit(100).execute().data or []

def render_restore(st,client,actor,verify,invalidate,key,scopes,list_backups=None):
    # list_backups: bản đọc có cache (popover/expander chạy MỖI lần bấm -> không đọc thẳng DB mỗi lần, 14/11)
    try:
        backups=list_backups(scopes) if list_backups else list_backups_raw(client,scopes)
    except Exception:
        st.caption('Chưa có bản chụp hoặc chức năng khôi phục chưa được cài đặt.');return
    if not backups:st.caption('Chưa có bản chụp chưa khôi phục.');return
    options={b['id']:str(b['created_at'])+' · '+b['actor']+' · '+b['id'] for b in backups}
    selected=st.selectbox('Bản chụp',list(options),format_func=options.get,key=key+'_restore_id')
    password=st.text_input('Mật khẩu để khôi phục',type='password',key=key+'_restore_password')
    if st.button('↩ Khôi phục toàn bộ bản chụp',key=key+'_restore'):
        if not verify(password):st.error('Mật khẩu chưa đúng.');return
        try:
            result=client.rpc('crm_recover_data',dict(p_action='restore',p_actor=actor,p_id=selected)).execute().data
            if not result or not result.get('restored'):raise ValueError('Chưa nhận được xác nhận khôi phục.')
            invalidate();st.session_state['_quick_delete_msg']='Đã khôi phục toàn bộ bản chụp.';st.rerun()
        except Exception as error:st.error('Chưa khôi phục; không ghi đè dữ liệu mới: '+str(error))

def quick_delete(st,client,actor,verify,invalidate,key,scope,label,identity,button='🗑 Xoá PO',note=None,box=None,compact=False):
    """Tick/chọn đơn -> nút nhỏ -> mật khẩu -> xoá liên đới + tự lưu bản chụp (cùng planner/RPC với Reset).
    note: nội dung xác nhận riêng (mặc định = câu của PO). box: vẽ trong khung có sẵn (vd popover ⋯) thay vì tạo popover mới."""
    with (box if box is not None else st.popover(button,help='Xoá '+label+' và toàn bộ dữ liệu liên quan')):
        if compact:
            st.markdown('**Xoá '+label+'?**')
            password=st.text_input('Mật khẩu của bạn',type='password',key=key+'_qpw',
                                   placeholder='Mật khẩu của bạn',label_visibility='collapsed',help=note)
        else:
            st.markdown('**Xoá '+label+'?** '+(note or 'Xoá cả dữ liệu liên quan (PO NCC, tracking, thanh toán, chứng từ…). Tự lưu bản chụp, khôi phục ở Quản lý PO › 🗑 Đã xoá.'))
            password=st.text_input('Mật khẩu của bạn',type='password',key=key+'_qpw')
        if st.button('🗑 Xoá',key=key+'_qdel',type='primary'):
            if not verify(password):st.error('Sai mật khẩu – chưa xoá.');return
            try:
                plan=plan_delete(fresh_reader(client),scope,identity,actor=actor)
                result=client.rpc('crm_recover_data',dict(p_action='delete',p_actor=actor,p_id=str(uuid.uuid4()),p_plan=plan)).execute().data
                if not result or not result.get('id'):raise ValueError('Chưa nhận được xác nhận; kiểm tra lại trước khi xoá lần nữa.')
                n=sum(plan['counts'].values());invalidate()   # invalidate xoá session -> đặt thông báo SAU
                st.session_state['recovery_last_id']=result['id']
                st.session_state['_quick_delete_msg']=f'✅ Đã xoá {label} ({n:,} dòng liên quan). Mã backup: {result["id"]}'
                st.rerun()
            except Exception as error:st.error('Chưa xoá: '+str(error))

def render_po_delete(st,client,actor,verify,invalidate,key,read):
    return  # 14/11: bỏ khung xoá cứng; xoá = chọn PO -> 🗑 Xoá PO (quick_delete) ngay tại PO đang chọn
    with st.expander('🗑 Xoá PO khách / PO NCC và toàn bộ dữ liệu liên quan'):
        kind=st.radio('Loại đơn',['PO khách','PO NCC'],key=key+'_kind',horizontal=True)
        supplier=kind=='PO NCC';table='db_supplier_orders' if supplier else 'db_customer_orders'
        fields=('customer','customer_po','supplier','po_number') if supplier else ('customer','po_number')
        unique={tuple(str(r.get(f) or '').strip() for f in fields):{f:str(r.get(f) or '').strip() for f in fields} for r in read(table)}
        options=sorted(unique)
        chosen=st.multiselect('Chọn đơn (chọn đủ nhóm nếu có chứng từ dùng chung)',options,format_func=lambda values:' · '.join(values),key=key+'_orders')
        render_box(st,client,actor,verify,invalidate,key+'_action','supplier_po' if supplier else 'customer_po',kind,
                   {'orders':[unique[x] for x in chosen]},button='🗑 Xoá đơn đã chọn…' if chosen else '↩ Khôi phục PO đã xoá…')

