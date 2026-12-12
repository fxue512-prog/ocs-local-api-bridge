# OCS Codex中转站桥接器

这是一个运行在本机的OCS题库服务，会把OCS发来的题目转交给兼容OpenAI Responses API或Chat Completions API的中转站，再把答案返回给OCS。项目不提供API Key、模型额度或题库服务；每位使用者都需要自行准备可用的中转站账号和模型。

本项目通过OCS的题库配置接口与OCS配合使用，不属于OCSJS官方项目。

## 相关项目与文档

- [OCSJS项目源码](https://github.com/ocsjs/ocsjs)
- [OCS自动答题与题库配置教程](https://docs.ocsjs.com/docs/work)

请先按照OCSJS项目的说明安装并运行OCS，再配置本桥接器生成的题库JSON。

## 下载与启动

1. 在本项目的GitHub页面点击绿色的“Code”按钮，选择“Download ZIP”，下载并解压到本机文件夹。也可以安装Git后运行以下命令：

   ```powershell
   git clone https://github.com/fxue512-prog/ocs-local-api-bridge.git
   ```

   命令会在当前目录下创建`ocs-local-api-bridge`文件夹。

2. 安装Python3.10或更新版本。项目使用Python标准库，无需额外安装依赖。
3. 双击解压目录中的`start.bat`。服务启动后会打开`http://127.0.0.1:8765`配置页面；也可以在项目目录运行`py -3 app.py`。
4. 在配置页面填写中转站API地址和你自己的API Key，点击“读取模型”选择模型，再点击“测试连接”。默认API地址为`https://api.daitu.cc/v1`，也可以改成其他兼容服务。
5. 复制页面下方生成的OCS配置，打开OCS的“通用→全局设置→题库配置”，粘贴并保存，然后刷新课程页面。

桥接器必须保持运行，OCS才能访问本机题库。停止服务时，在启动窗口按`Ctrl+C`。

## 可选中转站（作者邀请链接）

作者本人使用Daitu中转站。如果你也想试用，可以通过[邀请注册链接](https://daitu.cc/register?aff=Y6DEH95KAEWM)注册，或填写邀请码`Y6DEH95KAEWM`。这是作者的邀请链接；如果你通过此链接注册，作者可能获得邀请返利。使用该中转站完全自愿，你也可以选择任何兼容的服务商；注册前请自行查看其价格、服务条款和数据政策。

## 配置说明

- API地址通常填写到`/v1`；也可以填写完整的`/v1/responses`或`/v1/chat/completions`地址。
- Responses API和Chat Completions使用各自对应的接口协议，请按中转站支持情况选择。
- 推理强度可以留空使用服务默认值；如果中转站或模型不支持该参数，请选择默认值。
- 远程API地址必须使用HTTPS。HTTP仅允许连接本机回环地址。
- 请求体限制为10MB；如果题目图片超过限制，请先压缩图片。

## `config.json`和API Key

GitHub仓库不包含`config.json`。首次启动时，程序会在本机自动创建该文件，并生成本机OCS授权码。每位使用者再通过浏览器配置页面填写自己的API Key和模型；密钥只保存在各自电脑的`config.json`中。

仓库中的`config.example.json`只是一个不含密钥的配置示例，不需要手动改名或复制。不要把自己的`config.json`、API Key或包含本机授权码的OCS配置发到GitHub、Issue或讨论区。API Key不会随项目下载，也不会由项目作者提供。

## 隐私与安全

- 服务只监听本机地址`127.0.0.1`，不会向局域网或公网开放。
- 每道题的题干、选项及可能包含的图片会发送到你自行配置的中转站。请根据中转站的数据政策和计费规则使用。
- OCS配置中含有本机授权码，只粘贴到自己的OCS设置中。不要公开分享该配置。
- 不要把API Key写入代码或提交到GitHub；公开仓库和私有仓库都不适合存放密钥。

## 常见问题

**页面提示未找到Python**：安装Python3.10或更新版本，并确认安装时启用了Python启动器`py`或将Python加入PATH。

**OCS无法连接本地题库**：确认桥接器仍在运行，OCS配置是从当前运行的桥接器页面重新复制的，并且访问地址为`127.0.0.1`。修改端口后需要重新复制OCS配置。

**读取模型或测试连接失败**：确认API地址、API Key和模型属于同一个中转站，并检查该Key是否有模型列表和对应接口的调用权限。
