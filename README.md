# Slack議事録自動生成Bot

Slackで `/meeting` と入力すると、OpenAI APIが議事録を整形し、Google Docsに自動保存してURLをSlackに返します。

---

## ディレクトリ構成

```
slack_minutes_bot/
├── app.py              # Flaskアプリ本体・ルート定義
├── slack_handler.py    # Slack署名検証
├── openai_handler.py   # OpenAI APIで議事録生成
├── gdocs_handler.py    # Google Docsへの保存
├── credentials.json    # ★自分で配置（Google サービスアカウントキー）
├── .env                # ★自分で作成（APIキーなど）
├── .env.example        # .envのテンプレート
├── requirements.txt    # 依存ライブラリ
└── README.md
```

---

## Step 1: Pythonセットアップ

```bash
# プロジェクトフォルダに移動
cd slack_minutes_bot

# 仮想環境を作成・有効化
python3 -m venv venv
source venv/bin/activate  # Windowsは: venv\Scripts\activate

# ライブラリをインストール
pip install -r requirements.txt
```

---

## Step 2: OpenAI APIキーの取得

1. https://platform.openai.com/api-keys にアクセス
2. 「Create new secret key」をクリック
3. 表示されたキー（`sk-...`）をコピーして保管

---

## Step 3: Google Docs APIの設定

### 3-1. Google Cloud Projectを作る

1. https://console.cloud.google.com/ にアクセス
2. 上部の「プロジェクトを選択」→「新しいプロジェクト」
3. プロジェクト名を入力して「作成」

### 3-2. Google Docs / Drive APIを有効化

1. 左メニュー「APIとサービス」→「ライブラリ」
2. 「Google Docs API」を検索して「有効にする」
3. 同様に「Google Drive API」も有効にする

### 3-3. サービスアカウントを作成

1. 左メニュー「APIとサービス」→「認証情報」
2. 「認証情報を作成」→「サービスアカウント」
3. サービスアカウント名を入力して「作成して続行」
4. ロールは「基本」→「編集者」を選択して「完了」

### 3-4. JSONキーをダウンロード

1. 作成したサービスアカウントをクリック
2. 「キー」タブ→「鍵を追加」→「新しい鍵を作成」
3. 「JSON」を選択して「作成」
4. ダウンロードされたファイルを **`credentials.json`** にリネームして、このフォルダに置く

### 3-5.（任意）議事録保存先フォルダを作る

1. Google Driveで保存したいフォルダを作成
2. フォルダを開いたときのURL `https://drive.google.com/drive/folders/XXXXXXX` の `XXXXXXX` をコピー
3. フォルダを右クリック→「共有」→サービスアカウントのメールアドレス（`xxxxx@xxxx.iam.gserviceaccount.com`）を「編集者」として追加

---

## Step 4: 環境変数の設定

```bash
# .env.example をコピーして .env を作成
cp .env.example .env
```

`.env` をテキストエディタで開いて編集：

```
SLACK_SIGNING_SECRET=（後で設定）
OPENAI_API_KEY=sk-...（Step2で取得したキー）
GOOGLE_DRIVE_FOLDER_ID=（任意、Step3-5のフォルダID）
```

---

## Step 5: Slack Appの作成

### 5-1. Slack Appを作る

1. https://api.slack.com/apps にアクセス
2. 「Create New App」→「From scratch」
3. アプリ名（例: `議事録Bot`）とワークスペースを選択して「Create App」

### 5-2. Signing Secretをコピー

1. 左メニュー「Basic Information」
2. 「App Credentials」欄の「Signing Secret」をコピー
3. `.env` の `SLACK_SIGNING_SECRET=` に貼り付け

### 5-3. Slash Commandを作成

1. 左メニュー「Slash Commands」→「Create New Command」
2. 以下を入力：
   - Command: `/meeting`
   - Request URL: `https://（ngrokのURL）/slack/meeting`（後で設定）
   - Short Description: `会議メモから議事録を自動生成`
3. 「Save」

### 5-4. Botをワークスペースにインストール

1. 左メニュー「OAuth & Permissions」
2. 「Scopes」→「Bot Token Scopes」に以下を追加：
   - `chat:write`
   - `commands`
3. ページ上部「Install to Workspace」→「許可する」

---

## Step 6: ngrokでローカルを公開

### ngrokのインストール（初回のみ）

```bash
# Mac (Homebrew)
brew install ngrok

# または https://ngrok.com/download からダウンロード
```

### ngrokを起動

```bash
# 別のターミナルで実行
ngrok http 5000
```

表示される `https://xxxx-xxx-xxx.ngrok-free.app` をコピー。

### Slack AppのRequest URLを更新

Slack AppのSlash Commands設定で、Request URLを：
```
https://xxxx-xxx-xxx.ngrok-free.app/slack/meeting
```
に変更して保存。

---

## Step 7: Botを起動

```bash
# 仮想環境が有効な状態で
python app.py
```

`Running on http://127.0.0.1:5000` と表示されれば起動成功。

---

## 使い方

Slackで `/meeting` コマンドを使う：

```
/meeting A社との打ち合わせ
・見積もりを来週月曜までに送付する
・デザインはBさんが担当
・次回は2週間後に開催
```

しばらくすると、Slackにこんな返信が来ます：

```
✅ 議事録を作成しました！
📄 Google Docsで開く

タイトル: A社との打ち合わせ
決定事項:
  ・見積もりを来週月曜までに送付
  ・デザインはBさんが担当
ToDo:
  ・見積もり作成（期限: 来週月曜）
  ・次回会議の日程調整（2週間後）
```

---

## よくあるエラー

| エラー | 原因 | 対処 |
|--------|------|------|
| `credentials.json not found` | ファイルが置かれていない | Step 3-4を確認 |
| `Invalid signature` | Signing Secretが間違い | .envを確認 |
| `openai.AuthenticationError` | OpenAI APIキーが無効 | .envを確認 |
| ngrokのURLが変わった | ngrok再起動 | SlackのRequest URLを更新 |

---

## 注意事項

- `credentials.json` と `.env` は絶対にGitHubにアップしない（.gitignoreに含まれています）
- ngrokの無料プランはURLが毎回変わるため、再起動のたびにSlackのRequest URLを更新する必要があります
- OpenAI APIは使用量に応じて課金されます（gpt-4o-miniは安価）
