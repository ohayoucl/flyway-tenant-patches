-- 団体Aだけに当てるパッチの例。団体Aの設定値を変える
UPDATE m_setting SET setting_value = '14' WHERE setting_key = 'notice_due_days';
