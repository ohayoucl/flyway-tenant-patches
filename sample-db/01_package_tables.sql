-- パッケージを導入した直後の状態を再現する（Flywayを使い始める前の既存DB）
CREATE TABLE m_code (
    code_type varchar(20)  NOT NULL,
    code      varchar(20)  NOT NULL,
    name      varchar(100) NOT NULL,
    PRIMARY KEY (code_type, code)
);

CREATE TABLE m_setting (
    setting_key   varchar(50)  PRIMARY KEY,
    setting_value varchar(200) NOT NULL
);

INSERT INTO m_code (code_type, code, name) VALUES
    ('status', '01', '受付'),
    ('status', '02', '完了');

INSERT INTO m_setting (setting_key, setting_value) VALUES
    ('notice_due_days', '10'),
    ('report_footer',   '');
