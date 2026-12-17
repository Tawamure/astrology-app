# 占星術アプリ

Pythonのデスクトップ占星術アプリです。プロジェクトフォルダで次を実行してください。

```powershell
python main.py
```

初回起動時に誕生月と誕生日を入力します。誕生日は年を指定せず、2月29日も有効です。誕生日と判定した星座は`data/settings.json`に保存されます。誕生日はメイン画面の歯車アイコンから変更できます。

星座の日付範囲は`data/zodiac_ranges.json`で管理します。メッセージは`data/messages.txt`に空行なしで366件置き、各行40〜60文字を目安に編集できます。占い結果は`data/history.json`に記録され、同じ日・同じ星座では保存済みのメッセージを再表示します。履歴の表示は古い記録から新しい記録への昇順です。履歴は当日から1年より古い記録を除いて保存します。

## Web版（GitHub Pages）

公開URL: <https://tawamure.github.io/astrology-app/>

Web版は`docs/`から配信します。初回アクセス時に誕生月と誕生日を入力してください。年の入力は不要で、2月29日も指定できます。保存後は今日の運勢が表示され、歯車アイコンから誕生日を変更できます。

誕生日と履歴は各自のブラウザの`localStorage`の中だけに保存され、サーバーには送信されません。ブラウザや端末を変えた場合、保存内容は引き継がれません。運勢は月ごとには出し分けず、今日のメッセージを表示します。同じ日の運勢は履歴に保存され、再読み込み後も同じ内容が表示されます。

`data/settings.json`と`data/history.json`はデスクトップ版のローカルデータで、Git追跡対象外です。ファイル自体は各自のPCに残してください。

Web版の公開データは`docs/data/messages.txt`と`docs/data/zodiac_ranges.json`です。内容を変更した場合は、デスクトップ版の`data/`にある同名ファイルと両方を更新してください。設定・履歴ファイルや`messages-combinatorial.txt`を`docs/`に置かないでください。

### ローカルで確認する

プロジェクトのルートで次を実行し、`http://localhost:8000`を開きます。`file://`で直接開くと公開データを読み込めません。

```powershell
python -m http.server 8000 --directory docs
```

### GitHub Pagesで公開する

1. GitHubに空のリポジトリを作成します。既存のリモートがない場合は、ローカルで次を実行します。

   ```powershell
   git remote add origin https://github.com/<OWNER>/<REPOSITORY>.git
   ```

2. 変更をコミットして`main`ブランチへpushします。

   ```powershell
   git push -u origin main
   ```

   `data/settings.json`と`data/history.json`はローカル専用です。`.gitignore`で除外されていることを確認し、Gitに追加しないでください。
3. GitHub上の **Settings → Pages → Build and deployment** で **Deploy from a branch** を選びます。Branchに`main`、フォルダに`/docs`を指定して **Save** します。
4. Pagesの設定画面に表示されるURLを開き、誕生日入力、今日の占い、再読み込み後の履歴、歯車からの誕生日変更を確認します。
