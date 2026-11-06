-- Tab Dự án ghi crm_projects.project_docs / project_image (link thư mục / ảnh trên Drive). Trước đây chưa có migration nào tạo 2 cột này;
-- db_insert chặn ghi khi thiếu cột, nên DB nào thiếu thì tạo dự án mới sẽ lỗi. Chạy lại không sao.
-- Staging (06/11): ĐÃ CÓ cả 2 cột (kiểm qua REST schema) -> file này chỉ để DB khác (main / DB mới) đồng bộ.
alter table if exists crm_projects add column if not exists project_docs text;
alter table if exists crm_projects add column if not exists project_image text;
notify pgrst, 'reload schema';
