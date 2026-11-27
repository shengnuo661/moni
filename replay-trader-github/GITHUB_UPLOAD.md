# GitHub 上传指南（面向新手）

下面两种方式任选其一。推荐先用「方式一：网页上传」，不用装任何软件。

---

## 上传前准备

1. 注册 GitHub 账号：https://github.com/signup
2. 确认要上传的文件夹是：`replay-trader-github`
   - 里面应有 8 个文件：`index.html`、`server.py`、`start.bat`、`fetch_real.py`、`lightweight-charts.standalone.production.js`、`aapl_sample.csv`、`README.md`、本指南
   - 不要包含 `server_console.log` 等日志文件

---

## 方式一：网页直接上传（最简单，推荐）

1. 登录 GitHub，点右上角 **`+`** → **New repository**
2. 填写仓库信息：
   - **Repository name**：填 `replay-trader`（只能用英文、数字、横线）
   - **Description**（可选）：`本地K线回放练习终端`
   - 选 **Public**（别人可见）或 **Private**（仅自己可见）
   - **不要**勾选 `Add a README file`（我们已有 README）
   - 点 **Create repository**
3. 在新页面点 **uploading an existing file**（或 `Add file` → `Upload files`）
4. 把 `replay-trader-github` 文件夹里**所有文件**选中，拖进上传区域
5. 页面底部 **Commit message** 填 `first commit`，点 **Commit changes**
6. 完成后仓库首页会列出所有文件，README 会自动显示在下方

---

## 方式二：Git 命令行上传（适合以后频繁更新）

### 1. 安装 Git

下载安装：https://git-scm.com/download/win （一路下一步即可）

### 2. 打开命令行

进入 `replay-trader-github` 文件夹，在地址栏输入 `cmd` 回车，打开命令行窗口。

### 3. 依次执行以下命令

```bash
git init
git add .
git commit -m "first commit"
git branch -M main
git remote add origin https://github.com/你的用户名/replay-trader.git
git push -u origin main
```

> 把 `你的用户名` 换成你自己的 GitHub 用户名，`replay-trader` 换成你建的仓库名。

第一次 push 会弹出 GitHub 登录窗口，用浏览器授权即可。

### 4. 以后更新代码

```bash
git add .
git commit -m "update"
git push
```

---

## 上传后：在其他电脑使用

1. 打开仓库页面，点绿色 **`<> Code`** 按钮 → **Download ZIP**
2. 解压到一个文件夹（路径不要含中文或空格更保险）
3. 按 `README.md` 里的步骤：装 Python（勾选 Add to PATH）→ 双击 `start.bat`
4. 浏览器打开 `http://localhost:8000`，按 `Ctrl+F5` 强刷

---

## 常见问题

**Q：网页上传时文件太多能一次拖吗？**
A：可以，全选拖进去即可。单个文件超过 100MB GitHub 会警告，本包最大文件约 160KB，没问题。

**Q：push 时提示 `remote origin already exists`**
A：说明之前加过远程地址，执行 `git remote set-url origin https://github.com/你的用户名/replay-trader.git` 再 push。

**Q：push 提示鉴权失败**
A：GitHub 已不支持账号密码直接 push。方式二首次 push 会弹浏览器授权，按提示完成；或用方式一网页上传，完全绕开这个问题。

**Q：不想公开代码**
A：建仓库时选 **Private**，只有你自己（或你邀请的人）能看。

---

## 附：给文件夹打包成 ZIP（可选）

如果只想直接发给别人而不走 GitHub：

在 `replay-trader-github` 文件夹的**上一级**目录，右键文件夹 → 发送到 → 压缩(zipped)文件夹，生成 `replay-trader-github.zip`，对方解压后用同样方式运行。
