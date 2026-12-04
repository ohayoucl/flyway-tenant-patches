# flyway-tenant-patches

Qiitaの記事「団体ごとのパッチの当て間違いをFlywayでなくそう」のサンプルです。

全団体に当てる共通のパッチと、団体ごとのパッチをフォルダで分けておき、Flywayで団体ごとのDBに当て分けます。手元のDockerでPostgreSQLを2つ立てて、団体Aと団体Bにそれぞれ違うパッチが当たる様子を試せます。

記事: [団体ごとのパッチの当て間違いをFlywayでなくそう](https://qiita.com/ohayoucl/items/42796641261fb7d04c70)

## 構成

```text
flyway-tenant-patches/
├── flyway.toml                # 団体ごとの接続先と、読むフォルダ
├── flyway.user.toml.example   # ユーザー名とパスワードのひな形（コピーして使う）
├── run.bat                    # 団体と操作を選んで実行する
├── .gitignore                 # flyway.user.toml を除外
├── patches/
│   ├── common/                # 全団体に当てるパッチ
│   ├── dantai_a/              # 団体Aだけに当てるパッチ
│   └── dantai_b/              # 団体Bだけに当てるパッチ
├── compose.yaml               # 試す用。団体A・団体BのDBの代わりのPostgreSQL
├── sample-db/                 # 試す用。パッケージ導入済みの既存DBを再現するSQL
└── .github/
    ├── workflows/
    │   └── check-patches.yml  # パッチとflyway.tomlを検査するCI
    └── scripts/
        └── check_patches.py   # 検査の中身
```

## 必要なもの

- Windows
- Docker Desktop

## 試し方

1. 接続情報のファイルを用意します。

   ```bat
   copy flyway.user.toml.example flyway.user.toml
   ```

2. 団体A・団体BのDBの代わりになるPostgreSQLを立てます。どちらのDBにも、パッケージを導入済みの状態を再現したテーブルが入ります。

   ```bat
   docker compose up -d
   ```

3. `run.bat` を実行し、団体で `1: dantai_a`、操作で `3: baseline` を選びます。既存のDBに履歴テーブルを作り、今の状態を起点として記録します。団体ごとに最初の1回だけ必要です。

4. もう一度 `run.bat` を実行し、`1: info` を選びます。`common` と `dantai_a` のパッチだけが `Pending` として並び、`dantai_b` のパッチは出てきません。

5. `2: migrate` を選ぶと、`Pending` のパッチが当たります。終わったら `info` で `Success` になったことを確かめます。

6. 団体で `2: dantai_b` を選び、3〜5と同じ操作をします。こちらでは `common` と `dantai_b` のパッチが当たります。

## 試してみること

- もう一度 `migrate` を実行すると、当て済みのパッチは飛ばされ、何も当たりません。
- `patches/common` にパッチを1本足して `info` を見ると、どちらの団体でも `Pending` として出てきます。
- 当て済みのパッチを書き換えてから `validate` を実行すると、チェックサムが合わずにエラーになります。試した後は、書き換えたファイルを元に戻してください。
- `validate` は、まだ当てていないパッチがあるときもエラーになります。上でパッチを足した場合は、先に `migrate` してから試してください。

## CIでの検査

`main` にpushしたときと、プルリクエストを出したときに、GitHub Actionsで `patches/` の中のファイルと `flyway.toml` を検査します。どれかに引っかかるとCIが失敗し、プルリクエストの該当ファイルにエラーが表示されます。

- **ファイル名**：`V<年>.<月>.<日>.<連番3桁>__<説明>.sql` の形になっているか（例: `V2026.04.01.001__fix_common_master.sql`）。`v` が小文字、`_` が1つしかない、拡張子が `.sql.txt` になっている、存在しない日付、といった間違いを見つけます。
- **文字コード**：BOMなしのUTF-8になっているか。Shift_JISで保存したパッチは、当てるときにFlywayがエラーで止まるので、その前に見つけます。
- **locationsの書き忘れ**：`patches/` の中に、`flyway.toml` のどの `locations` にも含まれないフォルダやファイルがないか。団体のフォルダを足して `locations` に書き忘れると、そのパッチはどの団体にも当たらず、Flywayもエラーにしないので、ここで止めます。

## 後片付け

```bat
docker compose down
```

DBの中身はコンテナと一緒に消えるので、もう一度 `docker compose up -d` からやり直せます。

## 実際の環境で使うとき

- `flyway.toml` の `url` を、各団体のDBの接続先に書き換えます。サンプルでは、Flywayのコンテナから手元のDBにつなぐために `host.docker.internal` を使っています。
- `compose.yaml` と `sample-db/` は試すためのものなので、使いません。
- `run.bat` の `IMAGE` は、`redgate/flyway:<バージョン>` のようにタグを固定しておくと、Flywayのバージョンが勝手に変わりません。
