-- 団体Bだけに当てるパッチの例。団体Bの設定値を変える
UPDATE m_setting SET setting_value = '団体B 担当課' WHERE setting_key = 'report_footer';
