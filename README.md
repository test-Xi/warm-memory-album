# Warm Memory Album

这是一个纯静态纪念相册网站，只使用 HTML、CSS 和 JavaScript。部署到 GitHub Pages 或 Cloudflare Pages 后，对方只需要打开公网链接就能访问，不需要本地电脑一直开着。

## 部署提醒

可以部署到：

- GitHub Pages
- Cloudflare Pages
- 其他静态文件托管服务

公开部署后，默认是“有链接就能看”。上传前请确认照片和视频适合公开分享，并确认相关人物愿意被上传。

请不要上传这些目录：

- `photos-original/`
- `source/`
- `.tmp/`

这些目录默认会被 `.gitignore` 忽略。

## 网站资源目录

网站正式使用的资源目录是：

- `photos/`：网站用 WebP 图片。
- `videos/`：网站用 MP4 视频。
- `music/`：可选背景音乐目录，文件名可以使用 `bgm.mp3`。

## 修改重要节点描述

首页“后来想起还会笑的瞬间”分区的数据在 `media.js` 的 `storyMoments` 数组里。

后续主要编辑这些字段：

- `title`
- `tag`
- `subtitle`
- `text`

不要随便修改：

- `type`
- `src`
- 数组括号
- 逗号和引号

更详细的编辑说明见 `EDIT_STORY_MOMENTS.md`。

## 隐私提醒

不要在页面文案里写真实姓名、地址、学校、手机号等隐私信息。不建议把原始大文件 `photos-original` 上传到 GitHub。
