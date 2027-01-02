# 让 ECS 自动更新主页和博客

[博客 master](https://github.com/Hailuo4ever/Hailuo_blog/actions/workflows/build.yml) 和 [主页 main](https://github.com/Hailuo4ever/Hailuo_Profile/actions/workflows/build.yml) 各自构建。GitHub Actions 生成静态 ZIP。ECS 每隔约两分钟主动查一次，只接收对应分支最新提交的成功构建。PR 不发布。无需给 GitHub 服务器密码、私钥或入站端口。

本说明接续已经跑通的 Debian 13 预览环境。保留原先的 Caddy、域名、SSH 和安全组设置。`/website/profile` 同时供根域名和 www 使用，`/website/blog` 是博客，`/website/img` 与 `/website/files` 继续独立上传。脚本不切换公网访问。

## 1. 在 VS Code 里放好脚本

用 `web` 登录现有的远程窗口。选择“文件 → 打开文件夹”，输入 `/home/web/server`。从 Windows 文件资源管理器把博客项目里的整个 `deploy/ecs/autodeploy` 文件夹拖进来。它应和 `check.py`、`release.py` 同级。不要拖到 `/website`。

下文命令均在 **VS Code 远程终端** 运行。逐段执行，有报错就先停下。先核对环境，并在临时目录模拟部署。

```bash
cd ~/server/autodeploy
whoami
ls -l deploy.py github_source.py payload.py hailuo-deploy.{service,timer}
readlink /website/current
python3 -B -m unittest discover -s tests
python3 ../check.py preview
```

应看到 `web`、五个文件、`releases/` 开头的版本号、测试 `OK` 和预览检查通过。记下当前版本号。如果已经切换为正式 HTTPS，把检查命令末尾的 `preview` 改为 `live`。

## 2. 给 ECS 一个只读 GitHub 令牌

在电脑浏览器中[创建 fine-grained token](https://github.com/settings/personal-access-tokens/new)。名称可填 `hailuo-ecs-read`，资源所有者选 `Hailuo4ever`。设置有效期，并在日历里记下到期前的续期时间。

- **Repository access** 选 **Only select repositories**，只勾选 `Hailuo_blog`、`Hailuo_Profile`。
- 在 **Permissions → Add permissions → Repository permissions** 中将 **Actions** 和 **Contents** 均设为 **Read-only**。保留默认的 Metadata 读取权限。无需任何写权限。
- 点击 **Generate token**。先在远程终端运行下面的第一条命令，等出现令牌提示后再粘贴，按回车。输入不会显示。不要把令牌放在命令、截图、聊天、Git 或站点目录里。

```bash
python3 -B deploy.py configure
```

令牌仅写入 `~/.config/hailuo-deploy/token`，权限 `600`。这是明文凭据，请保护好服务器账号。到期前创建新令牌，重新执行 `configure` 和 `plan`，验证后再撤销旧令牌。[令牌管理说明](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens) · [构建包读取权限](https://docs.github.com/en/rest/actions/artifacts#download-an-artifact) · [分支读取权限](https://docs.github.com/en/rest/branches/branches#get-a-branch)

## 3. 先看计划，再手动试一次

```bash
python3 -B deploy.py plan
```

第一次应看到 `blog master` 和 `profile main` 两行待更新、提交号和构建链接。此时没有下载 ZIP，也没有切换版本。若缺少构建包，先看第 6 节。两项都对再执行下列命令。

```bash
python3 -B deploy.py sync
python3 ../check.py preview
python3 -B deploy.py plan
readlink /website/current
```

第一次会分别切换两次。应看到两个站点检查通过、两行“已是当前版本”，以及新的版本号。用原来的端口转发确认主页和博客显示正常。**全部通过再启用定时器**。所有 `deploy.py` 命令都由 `web` 执行，无需 sudo。

## 4. 开启自动更新

在 `~/server/autodeploy` 下运行。这里的 sudo 使用 `web` 的服务器密码。

```bash
sudo install -m 0644 hailuo-deploy.service hailuo-deploy.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now hailuo-deploy.timer
sudo systemctl start hailuo-deploy.service
systemctl list-timers --all hailuo-deploy.timer
sudo journalctl -u hailuo-deploy.service -n 20 --no-pager
```

看到下一次检查的时间和正常日志就完成了。定时器应为 `active (waiting)`。服务每次执行后退出，空闲时为 `inactive (dead)` 属正常现象。关掉 VS Code 后仍会运行，服务器重启后自动恢复。

## 5. 日常发布和备案通过后

1. 照旧用上传工具传好文章引用的图片和文件，再提交 Markdown。只提交准备公开的内容，避免把本机的手动迁移包和配置一起提交。
2. 在各自仓库提交后分别执行 `git push origin master`（博客）或 `git push origin main`（主页）。只改一个仓库就只推那个仓库。等对应 Actions 绿色完成，再等一轮检查。不会自动执行下载包中的脚本，也不在服务器安装 Node.js。
3. 每次只替换有更新的站点，另一个站点沿用原文件。新版本准备好后整体切换 `current`，核对 Caddy 实际返回的三个首页，核对失败就切回。图片、文件只读。若博客缺少清单中的资源，补上传后下一轮重试，主页可以独立更新。
4. **备案期间继续预览**。确认同一正式备案号适用于两个站点后，仍在预览配置下，暂停定时器并等当前发布结束。运行 `python3 -B deploy.py icp`，按提示输入实际完整备案号。再运行 `python3 ../check.py preview`，检查根域、www 和博客的页脚。后续自动更新会继承当前版本的备案号。两站编号不同时先调整脚本。DNS、安全组和 Caddy 正式切换仍单独操作，正式启用后运行 `python3 ../check.py live`，通过后恢复定时器。
5. 每次保留完整版本，**不自动删除旧版本**。定期检查 `df -h /website` 和 `du -sh /website/releases`。可用空间低于 2 GiB 会暂停发布。修改部署脚本后需自己更新 ECS 上的工具副本，修改服务文件则重新执行第 4 节。

## 6. 排错和回滚

- 构建正在运行、失败或包已过期时，继续使用旧站点。包保留 14 天，已经部署的页面不会随包到期消失。需要补包可打开顶部对应工作流，选 **Run workflow** 和对应主分支。已部署到相同提交时不会重复安装。
- 记录异常时先运行 `sudo journalctl -u hailuo-deploy.service -n 40 --no-pager`。401/403 先检查令牌有效期和权限。连接超时请检查 ECS 到 GitHub API 及下载地址的出站网络。网络恢复后会自动重试。
- 要暂停、手动安装旧版或切换备案状态，先执行下面的命令。若服务仍为 `activating`，等它结束再继续。停止定时器不会关闭 Caddy。

```bash
sudo systemctl disable --now hailuo-deploy.timer
systemctl is-active hailuo-deploy.service
readlink /website/current
ls -1 /website/releases
```

如需回滚，在 `~/server/autodeploy` 运行。输入已验证过的旧版本目录名，不带 `releases/`。回滚作用于主页和博客，正式站不能退回无备案号的版本。

```bash
read -rp '要恢复的旧版本目录名：' VERSION
python3 ../release.py switch "$VERSION"
python3 ../check.py preview
```

正式站请用 `live` 检查。先修复 GitHub 上的错误提交并等构建通过，再运行 `sudo systemctl enable --now hailuo-deploy.timer`，否则下一轮可能重新部署有问题的提交。
