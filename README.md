# Offline Page Check · HTML 离线检查器

把 HTML 下载到电脑后才发现字体、样式或图片依赖网络？这个命令行工具检查常见的静态资源引用，不联网、不执行页面脚本，也不安装依赖。

## 使用

需要 Python 3.9 或更新版本。解压后打开终端：

    python offline_page_check.py path/to/index.html

默认把 HTML 所在文件夹当作项目目录。若 HTML 在项目的子目录，可以显式指定：

    python offline_page_check.py site/pages/index.html --root site

检查常见的 HTML 和 SVG 资源属性、内联 CSS、样式表的 url() 和 @import。输出会区分外网资源、缺失文件、站点根路径、项目目录之外的路径和其他不可移植 URL。普通超链接不会被当作加载依赖。

退出码：0 表示未发现静态问题，1 表示有问题，2 表示文件无法读取或参数错误。

## 运行测试

    python -m unittest -v

## 范围

这是静态检查，不是浏览器测试。它不会分析 JavaScript 的动态请求、srcset、iframe 内部页面、CSS 转义或完整 CSS 语法。交付前仍建议断网后在真实浏览器里打开并试用关键功能。

## 许可

本示例以 MIT 许可提供，见 LICENSE。
