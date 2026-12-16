'web-app 插件：公告网址服务、网址行与浏览器交接'
import json,sys
from ...宿主.web服务器 import 绑定网址主机,是回环主机
from ...基础设施.通用工具 import 获取内部数据,设置内部数据
from ...启动.app启动 import 审计启动条目
from ...工具.启动环境 import 取启动环境,经ssh拉起
from .异常 import 网页错误
from .公开网址 import 解析公开网址
from .浏览器 import 内部

__all__=['web应用插件','网页地址环境键','网页应用','配置模式','配置']

网页地址环境键='DSH_WEB_URL'
_已宣告键='web应用.已宣告根'#根上的宣告标记，布尔，不指回就绪上下文


class 网页应用:
    '本进程提供的网页界面'
    def __init__(自身,公告网址函数):
        '记下公告根函数'
        自身._公告网址函数=公告网址函数

    def getAdvertisedUrl(自身):
        '配置的 publicUrl，否则监听器源'
        return 自身._公告网址函数()


class 配置模式:
    '组合后的部署设置，加上每次调用的命令行值'
    def 校验数据(自身,数据=None):
        '布尔缺席或空值用真。publicUrl 有字符串才收成带尾斜杠的 href；空值保持未设置'
        if not isinstance(数据,dict):
            raise 网页错误('web-app: 配置必须是对象')
        def 读取布尔(字段名):
            '缺席或空值用真；显式假保留'
            if 字段名 not in 数据 or 数据[字段名] is None:
                return True
            字段值=数据[字段名]
            if not isinstance(字段值,bool):
                raise 网页错误('web-app: '+字段名+' 必须是布尔')
            return 字段值
        结果={
            'openBrowser':读取布尔('openBrowser'),
            'printUrl':读取布尔('printUrl'),
            'surfaceContext':读取布尔('surfaceContext'),
        }
        if 'publicUrl' in 数据:
            原文=数据['publicUrl']
            if 原文 is None:#跳过字符串变换
                结果['publicUrl']=None
            elif not isinstance(原文,str):
                raise 网页错误('web-app: publicUrl 必须是字符串')
            else:
                结果['publicUrl']=解析公开网址(原文).href
        for 字段名 in 数据:#保留模式没声明的键
            if 字段名 not in 结果:
                结果[字段名]=数据[字段名]
        return 结果


配置=配置模式()#供纤程校验


class web应用插件:
    '挂载网页运行时：bash 运行时变量、网址行，以及默认浏览器交接'
    依赖=['webServer']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '挂载时校验绑定地址，登记公告网址，树就绪后再打印或打开'
        上下文=自身.上下文
        配置值=自身.配置值
        #模式已校验字符串；缺席或显式空值都表示未设置，后面按监听器源公告
        公开地址=配置值['publicUrl'] if 'publicUrl' in 配置值 else None
        绑定主机=上下文.webServer.host
        if 公开地址 is None and 绑定网址主机(绑定主机) is None:#区号写不进网址
            消息='web-app: 绑定地址 '+json.dumps(绑定主机)+' 带有接口区号，网址写不进去；请传入 --public-url，填浏览器实际访问到的根'
            raise 网页错误(消息)
        #非回环明文 HTTP 只警告，绑定继续
        if 上下文.webServer.protocol=='http:' and not 是回环主机(绑定主机):
            sys.stderr.write('dsh web: 正在 '+绑定主机+' 上以明文 HTTP 监听；请把该端口限制在受信任的代理或网络\n')
        #绑定网址属于这台主机。SSH 下操作者走本地转发，本进程推不出来
        交出浏览器=配置值['openBrowser'] and not 经ssh拉起(取启动环境(上下文))
        def 应用根网址():
            '公告根：规范 publicUrl，否则监听器自己的源'
            if 公开地址 is not None:
                return 公开地址
            return 上下文.webServer.getOrigin()
        上下文.提供服务('webApp',网页应用(应用根网址))
        #surfaceContext 为真时，等 shellEnv 写入 DSH_WEB_URL
        if 配置值['surfaceContext']:
            def 环境接线(运行时上下文,接线配置=None):
                '登记 DSH_WEB_URL'
                def 解析环境(执行=None):
                    '按当前公告根提供 DSH_WEB_URL'
                    地址=应用根网址()
                    return {网页地址环境键:地址}#只返回已声明的键
                运行时上下文.shellEnv.登记({
                    'name':'web-runtime',
                    'variables':{
                        网页地址环境键:{
                            'description':'对外公布的、正在提供本会话的 DeepSeek Harness Web 界面网址。',#模型可见描述，不翻译字面量
                        },
                    },
                    'resolve':解析环境,#按次解析
                })
            上下文.依赖启动(['shellEnv'],环境接线)
        #要打印或打开浏览器时，等这棵加载器树落定
        if 配置值['printUrl'] or 交出浏览器:
            def 就绪接线(就绪上下文,接线配置=None):
                '同一棵加载器树落定后公布网址。页面和宿主在一个进程里，不再等浏览器连接'
                def 宣告就绪():
                    '同一根只宣告一次。打印本树的网址，并按配置打开浏览器'
                    if 获取内部数据(就绪上下文.根,_已宣告键,False) is True:
                        return
                    网页地址=应用根网址()
                    设置内部数据(就绪上下文.根,_已宣告键,True)#先记下，避免重复打开
                    if 配置值['printUrl']:
                        print('dsh web: '+网页地址)#监督方认这一行
                    if 交出浏览器:
                        print('dsh web: 正在打开默认浏览器；传入 --no-open 可关闭')
                        #打开失败仍保留已打印的就绪行
                        try:
                            内部.打开浏览器(网页地址)
                        except Exception as 错误:
                            if len(错误.args)>0:
                                原因=str(错误.args[0])
                            else:
                                原因=str(错误)
                            sys.stderr.write('web-app: 无法打开默认浏览器，因为 '+原因+'；请使用启动时打印的 dsh web 网址\n')
                加载器=就绪上下文.获取服务('加载器',False)
                if 加载器 is None:#手搭的树已经完整
                    宣告就绪()
                    return
                def 吞警告(行=None):
                    '审计可选失败不印到标准错误'
                    return
                #引导报失败；这里不发布就绪
                try:
                    加载器.等待()
                    审计启动条目(就绪上下文.根,'dsh web',吞警告)#必需条目失败则抛
                    if 就绪上下文.获取服务('webServer',False) is not None:
                        宣告就绪()
                except Exception:
                    return
            上下文.依赖启动(['加载器'],就绪接线)

default=web应用插件#框架槽
