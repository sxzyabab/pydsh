'web-app 插件：公告网址服务、网址行与浏览器交接'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json,sys
lazy from ...宿主.web服务器 import 绑定地址工具
lazy from ...基础设施.通用工具 import 获取内部数据,设置内部数据
lazy from ...启动.app启动 import 审计启动条目
lazy from ...工具.启动环境 import 启动环境工具
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from .异常 import 网页错误
lazy from .公开网址 import 网址
lazy from .浏览器 import 浏览器工具
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['网页应用插件','网页地址环境键','网页应用','网页应用配置']

网页地址环境键='DSH_WEB_URL'
_已宣告键='web应用.已宣告根'#根上的宣告标记，布尔，不指回就绪上下文


class 网页应用配置(BaseModel):
    'web-app 这一行的部署设置。缺席的布尔用真，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    打开浏览器:bool=Field(True,alias='openBrowser',description='是否交接到默认浏览器')
    打印网址:bool=Field(True,alias='printUrl',description='是否把网址打到标准错误')
    登记界面网址:bool=Field(True,alias='surfaceContext',description='是否把网址登记进外壳环境')
    公开网址:str|None=Field(None,alias='publicUrl',description='浏览器实际访问到的根，省略按监听器源')

    @field_validator('公开网址')
    @classmethod
    def 核对公开网址(类,待验:str|None)->str|None:
        '给出时收成带尾斜杠的根'
        if 待验 is None:
            return None
        return 网址.解析(待验).根网址

    def 应用根网址(自身,监听器源:str)->str:
        '公告根：配了公开网址就用它，否则用监听器源'
        return 监听器源 if 自身.公开网址 is None else 自身.公开网址


class 网页应用:
    '本进程提供的网页界面。getAdvertisedUrl 是服务契约上的名字，消费方按它调用'
    def __init__(自身,插件:网页应用插件):
        '记下公告根的来源'
        自身.插件=插件

    def getAdvertisedUrl(自身)->str:
        '配置的 publicUrl，否则监听器源'
        return 自身.插件.应用根网址()


class 网页应用插件:
    '挂载网页运行时：bash 运行时变量、网址行，以及默认浏览器交接'
    依赖=['webServer']
    Config=网页应用配置

    def __init__(自身,上下文:上下文,配置值:网页应用配置):
        '记下上下文与已校验的设置。是否交出浏览器在初始化时按设置与启动环境定下'
        自身.上下文=上下文
        自身.设置=配置值
        自身.交出浏览器=False

    def 初始化(自身):
        '挂载时校验绑定地址，登记公告网址，树就绪后再打印或打开'
        上下文=自身.上下文
        设置=自身.设置
        绑定主机=上下文.webServer.主机
        if 设置.公开网址 is None and 绑定地址工具.绑定网址主机(绑定主机) is None:#区号写不进网址
            消息='web-app: 绑定地址 '+json.dumps(绑定主机)+' 带有接口区号，网址写不进去；请传入 --public-url，填浏览器实际访问到的根'
            raise 网页错误(消息)
        #非回环明文 HTTP 只警告，绑定继续
        if 上下文.webServer.协议=='http:' and not 绑定地址工具.是回环主机(绑定主机):
            sys.stderr.write('dsh web: 正在 '+绑定主机+' 上以明文 HTTP 监听；请把该端口限制在受信任的代理或网络\n')
        #绑定网址属于这台主机。SSH 下操作者走本地转发，本进程推不出来
        自身.交出浏览器=设置.打开浏览器 and not 启动环境工具.经ssh拉起(启动环境工具.取启动环境(上下文))
        上下文.提供服务('webApp',网页应用(自身))
        #surfaceContext 为真时，等 shellEnv 写入 DSH_WEB_URL
        if 设置.登记界面网址:
            上下文.依赖启动(['shellEnv'],自身._登记环境)
        #要打印或打开浏览器时，等这棵加载器树落定
        if 设置.打印网址 or 自身.交出浏览器:
            上下文.依赖启动(['加载器'],自身._登记宣告)

    def 应用根网址(自身)->str:
        '公告根：规范 publicUrl，否则监听器自己的源'
        return 自身.设置.应用根网址(自身.上下文.webServer.获取源())

    def _登记环境(自身,运行时上下文:上下文,接线配置:object=None):
        '在 shellEnv 上登记 DSH_WEB_URL，按次解析成当前公告根'
        def 解析环境(执行:object=None)->dict:
            '按当前公告根提供 DSH_WEB_URL'
            return {网页地址环境键:自身.应用根网址()}#只返回已声明的键
        运行时上下文.shellEnv.登记(
            'web-runtime',
            {
                网页地址环境键:{
                    'description':'对外公布的、正在提供本会话的 DeepSeek Harness Web 界面网址。',#模型可见描述，不翻译字面量
                },
            },
            解析环境,#按次解析
        )

    def _登记宣告(自身,就绪上下文:上下文,接线配置:object=None):
        '同一棵加载器树落定后公布网址。页面和宿主在一个进程里，不再等浏览器连接'
        def 忽略警告(警告行:object=None):
            '审计的可选失败不印到标准错误；必需条目失败由审计自己抛'
            return
        加载器=就绪上下文.获取服务('加载器',False)
        if 加载器 is None:#手搭的树已经完整
            自身._宣告(就绪上下文)
            return
        #引导失败由加载器与启动审计报出；这里只决定不发就绪
        try:
            加载器.等待()
            审计启动条目(就绪上下文.根,'dsh web',忽略警告)#必需条目失败则抛
            if 就绪上下文.获取服务('webServer',False) is not None:
                自身._宣告(就绪上下文)
        except Exception:
            return

    def _宣告(自身,就绪上下文:上下文):
        '同一根只宣告一次。打印本树的网址，并按配置打开浏览器'
        if 获取内部数据(就绪上下文.根,_已宣告键,False) is True:
            return
        网页地址=自身.应用根网址()
        设置内部数据(就绪上下文.根,_已宣告键,True)#先记下，避免重复打开
        if 自身.设置.打印网址:
            print('dsh web: '+网页地址)#监督方认这一行
        if 自身.交出浏览器:
            print('dsh web: 正在打开默认浏览器；传入 --no-open 可关闭')
            #打开失败仍保留已打印的就绪行
            try:
                浏览器工具.打开(网页地址)
            except (网页错误,OSError) as 错误:
                sys.stderr.write('web-app: 无法打开默认浏览器，因为 '+str(错误)+'；请使用启动时打印的 dsh web 网址\n')


default=网页应用插件#框架槽
