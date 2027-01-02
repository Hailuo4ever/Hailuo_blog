# 友链申请指南

欢迎通过提交 Pull Request（PR）将你的站点添加到 [Hailuo4ever 友链页面](https://blog.hailuo4ever.com/friends/)！

## 提交方式（支持直接在 GitHub 网页操作）

1. 点击 [在 `friends/` 目录下新建文件](https://github.com/Hailuo4ever/Hailuo_blog/new/master/friends)（如果尚未 Fork，GitHub 会自动引导你 Fork 本仓库）。
2. 将文件名命名为 `<你的英文或拼音ID>.json`（仅允许英文字母、数字、`-`、`_`，推荐小写，例如 `zhangsan.json`）。
3. 按下方格式填写你的友链信息，然后点击 **Commit changes...** 并提交 **Pull Request**。
4. PR 提交后会自动运行格式校验，校验通过并合并后，网站将自动部署展示你的友链。

## 字段说明

每个 `.json` 文件仅包含以下字段：

| 字段 | 含义 | 是否必填 | 说明 |
| --- | --- | --- | --- |
| `name` | 昵称 | **必填** | 1~60 个字符，不可为空 |
| `url` | 链接 | **必填** | 你的博客或主页链接，必须以 `http://` 或 `https://` 开头 |
| `avatar` | 头像 | 非必填 | 外部图床链接（必须以 `http://` 或 `https://` 开头）；可省略或留空 `""`，留空或加载失败时页面会自动显示默认头像 |

## 文件示例

### 带头像图床链接

```json
{
  "name": "你的昵称",
  "url": "https://example.com/",
  "avatar": "https://img.example.com/avatar.png"
}
```

### 不填头像（省略或留空均可）

```json
{
  "name": "你的昵称",
  "url": "https://example.com/"
}
```

或：

```json
{
  "name": "你的昵称",
  "url": "https://example.com/",
  "avatar": ""
}
```

## 注意事项

- 请为自己单独新建一个 `.json` 文件，不要修改或删除其他人的友链文件。
- 请勿填写重复的站点链接，且不要添加上述三个字段之外的其他字段。
- 如果日后需要更新昵称、链接或头像，直接修改你自己的 `friends/<你的ID>.json` 并提交 PR 即可。
- 如需在本地提前校验格式，可运行：

```bash
pnpm run verify:friends
```
