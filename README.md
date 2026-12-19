# 抖音批量下载与画幅转换（GitHub 自动构建版）

## 自动构建 EXE
1. 在 GitHub 新建一个 **Public 或 Private** 仓库，例如 `DouyinBatchStudio`。
2. 将本项目所有文件上传到仓库根目录（确保 `.github/workflows/build-windows.yml` 也上传）。
3. 打开仓库的 **Actions** 页面，选择 **Build Windows EXE**，点击 **Run workflow**。
4. 构建成功后进入该次运行页面底部的 **Artifacts**，下载 `DouyinBatchStudio-Windows`，解压后运行 `DouyinBatchStudio.exe`。
5. 如要生成 Releases 页面下载包，可创建并推送形如 `v0.1.0` 的 tag；工作流会自动发布 ZIP。

## 功能
- 粘贴多条抖音分享文案/URL，自动提取 URL 并去重。
- 并发数 1–8，默认 3。
- 竖屏（高大于宽）中心裁剪为 16:9；横屏或方形中心裁剪为 4:3。
- MP4 输出，H.264 + AAC。

## 注意
yt-dlp 的抖音解析能力会随平台变化，不能保证每条短链都能解析或获取无水印原片。仅处理你有权下载的公开内容；本程序不绕过登录、付费或访问控制。首次构建需联网下载 FFmpeg 组件。构建包会包含 FFmpeg 可执行文件。
