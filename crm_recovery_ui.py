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
    state_key='recovery_plan_'+key
    with st.popover(button):
        st.caption('Tự lưu bản chụp trước khi xoá. Khôi phục toàn bộ bằng một nút; không khôi phục từng phần.')
        if st.button('Kiểm tra dữ liệu liên quan',key=key+'_preview'):
            try:
                plan=plan_delete(fresh_reader(client),scope,identity,actor=actor)
                st.session_state[state_key]={'plan':plan,'request_id':str(uuid.uuid4()),'identity':identity}
            except Exception as error:
                st.session_state.pop(state_key,None);st.error('Chưa thể xoá: '+str(error))
        saved=st.session_state.get(state_key)
        if saved and saved.get('identity')!=identity:
            st.session_state.pop(state_key,None);saved=None
        if saved:
            plan=saved['plan'];total=sum(plan['counts'].values())+sum(plan['updated_counts'].values())
            st.warning(f'Xoá {label}: {total:,} dòng và các liên kết bên dưới. Sau khi xoá phải làm lại từ đầu, hoặc khôi phục CẢ bản chụp. Không tiếp tục dùng chứng từ / file PO cũ để ghi số liệu.')
            st.dataframe([{'Bảng dữ liệu':t,'Dòng bị xoá':n,'Liên kết cập nhật':plan['updated_counts'].get(t,0)} for t,n in plan['counts'].items()]+[{'Bảng dữ liệu':t,'Dòng bị xoá':0,'Liên kết cập nhật':n} for t,n in plan['updated_counts'].items() if t not in plan['counts']],hide_index=True)
            st.caption('File gốc được giữ làm bằng chứng/backup, không còn là hồ sơ hoạt động của PO đã xoá.')
            confirm=st.checkbox('Tôi hiểu sẽ xoá toàn bộ thông tin liên quan và phải làm lại từ đầu',key=key+'_confirm')
            password=st.text_input('Mật khẩu của bạn',type='password',key=key+'_password')
            if st.button('🗑 Xoá toàn bộ phạm vi trên và lưu backup',key=key+'_delete',disabled=not total,type='primary'):
                if not confirm or not verify(password):st.error('Cần xác nhận và mật khẩu đúng. Chưa xoá dữ liệu.')
                else:
                    try:
                        result=client.rpc('crm_recover_data',dict(p_action='delete',p_actor=actor,p_id=saved['request_id'],p_plan=plan)).execute().data
                        if not result or not result.get('id'):raise ValueError('Chưa nhận được xác nhận; giữ mã thao tác để kiểm tra lại an toàn.')
                        st.session_state['recovery_last_id']=result['id']
                        st.session_state.pop(state_key,None)
                        invalidate();st.success('Đã lưu bản chụp và xoá đầy đủ. Mã backup: '+str(result['id']));st.rerun()
                    except Exception as error:st.error('Chưa hoàn tất: '+str(error))
        with st.expander('↩ Khôi phục từ backup'):render_restore(st,client,actor,verify,invalidate,key,(scope,),list_backups)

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
            invalidate();st.success('Đã khôi phục toàn bộ bản chụp.');st.rerun()
        except Exception as error:st.error('Chưa khôi phục; không ghi đè dữ liệu mới: '+str(error))

def quick_delete(st,client,actor,verify,invalidate,key,scope,label,identity,button='🗑 Xoá PO'):
    """Tick/chọn đơn -> nút nhỏ -> mật khẩu -> xoá liên đới + tự lưu bản chụp (cùng planner/RPC với Reset)."""
    with st.popover(button,help='Xoá '+label+' và toàn bộ dữ liệu liên quan'):
        st.markdown('**Xoá '+label+'?** Xoá cả dữ liệu liên quan (PO NCC, tracking, thanh toán, chứng từ…). Tự lưu bản chụp, khôi phục ở Quản lý PO › 🗑 Đã xoá.')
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

