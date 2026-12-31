'Web 应用的命令行解析：把 web 子命令的旗标收成启动载荷，建树交给 启动.harness'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json,re
lazy from ...启动.命令行 import 命令
lazy from ...宿主.web服务器 import 是通配主机
lazy from ...工具.值 import 解析数据类,字段
lazy from .公开网址 import 网址
lazy from .异常 import 网页错误

__all__=['网页启动工具','网页启动载荷','传输安全材料']

@解析数据类(错误=网页错误)
class 传输安全材料:
    '证书链与私钥路径'
    证书文件:str=字段(键名='certFile')
    私钥文件:str=字段(键名='keyFile')


@解析数据类(错误=网页错误)
class 网页启动载荷:
    '命令行收成的 web 启动项。受信主机按旗标顺序保留'
    打开浏览器:bool=字段(键名='openBrowser')
    受信主机:tuple[str,...]=字段(键名='trustedHosts')
    调试:bool=字段(键名='debug')
    主机:str|None=字段(键名='host',默认值=None)
    端口:int|None=字段(键名='port',最小值=0,默认值=None)
    公开网址:str|None=字段(键名='publicUrl',默认值=None)
    传输安全:传输安全材料|None=字段(键名='tls',默认值=None)

    @classmethod
    def 从原始(类,选项:dict)->网页启动载荷:
        '''把命令解析出的选项收成启动载荷。选项缺席的键按旗标默认值处理。

        校验失败抛 网页错误，消息不带 error: 前缀；前缀由命令行出口补上。'''
        #绑定地址：通配地址会把远程代码执行暴露到网络，必须在建树前拒绝
        主机=选项['host'] if 'host' in 选项 else None
        if 主机 is not None and 是通配主机(主机):
            raise 网页错误('--host '+主机+' 是未指定（通配）地址，不支持：绑定全部接口会把远程代码执行暴露到网络；请改为绑定一个具体的 IPv4 或 IPv6 地址')
        #端口先按原文查数字，再转 int；非数字不能进 int()
        端口=选项['port'] if 'port' in 选项 else None
        if 端口 is not None and re.fullmatch(r'[0-9]+',str(端口)) is None:
            raise 网页错误('--port 必须是数字，实际为 '+json.dumps(端口))
        #TLS 两半必须成对出现
        证书=选项['tlsCert'] if 'tlsCert' in 选项 else None
        密钥=选项['tlsKey'] if 'tlsKey' in 选项 else None
        传输=None
        if 证书 is not None and 密钥 is not None:
            传输={'certFile':证书,'keyFile':密钥}
        elif 证书 is not None or 密钥 is not None:
            raise 网页错误('--tls-cert 与 --tls-key 必须同时提供')
        #公开网址这里只校验；web-app 的配置模式再归一化一次并保存
        公开=None
        if 'publicUrl' in 选项 and 选项['publicUrl'] is not None:
            网址.解析(选项['publicUrl'],'--public-url')
            公开=选项['publicUrl']#原文留给 web-app 配置再归一化
        开浏览器=True#--no-open 才关掉
        if 'noOpen' in 选项 and 选项['noOpen'] is True:
            开浏览器=False
        受信=选项['trustedHost'] if 'trustedHost' in 选项 else []
        调试=选项['debug'] is True if 'debug' in 选项 else False
        端口值=None if 端口 is None else int(端口)
        return 类.解析({
            'openBrowser':开浏览器,'trustedHosts':list(受信),'debug':调试,
            'host':主机,'port':端口值,'publicUrl':公开,'tls':传输,
        })


class 网页启动工具:
    'web 子命令的旗标表与解析。配置档路径与 dsh web 共用这一份校验与默认值'
    @staticmethod
    def 命令行()->命令:
        '把 Web 调用解析成选项。无效旗标、未配对的 TLS 是用法错误；--help 直接退出'
        return (命令()
            .设置程序名('dsh --profile web')
            .设置描述('提供 DeepSeek Harness 浏览器界面。')
            .设置帮助选项('-h, --help','显示此帮助')
            .添加选项('--host <host>','绑定地址：本机接口的一个具体 IPv4 或 IPv6 字面量；通配地址会被拒绝')
            .添加选项('--no-open','不在默认浏览器中打开网页界面')
            .添加选项('--port <port>','监听端口；传 0 由操作系统选空闲端口')
            .添加选项('--public-url <url>','在打印、打开、运行时上下文和 DSH_WEB_URL 里公告这个 HTTP(S) 根；不授予信任')
            .添加选项('--trusted-host <authority...>','/api 浏览器信任围栏额外接受的权威（主机或主机:端口；可重复）')
            .添加选项('--tls-cert <file>','PEM 服务器证书链；需要同时提供 --tls-key')
            .添加选项('--tls-key <file>','无加密的 PEM 私钥；需要同时提供 --tls-cert')
            .添加选项('--debug','同时起插件调试界面：独立端口，树没起来或界面崩了也能打开，看到每个插件卡在哪')
            .追加帮助文本('after','''
示例:
  dsh --profile web                          按组合后的主机与端口提供服务
  dsh --profile web --no-open                提供服务但不打开浏览器
  dsh --profile web --port 8080              使用另一端口
  dsh --profile web --debug                  同时起插件调试界面，启动失败时留住现场
  dsh --profile web --host 10.0.0.7          绑定一个本机接口地址
  dsh --profile web --public-url https://app.example/ui/ --trusted-host app.example
                                             公告剥前缀的 HTTPS 代理入口，并接纳该权威
  dsh --profile web --tls-cert ./server-chain.pem --tls-key ./server-key.pem
                                             用已有证书和密钥提供 HTTPS
''')
        )

    @staticmethod
    def 读取载荷(程序:命令)->网页启动载荷:
        '从已解析的命令读取 web 启动载荷。用法错误交给程序报告并按命令行策略退出'
        try:
            return 网页启动载荷.从原始(程序.读取选项())
        except 网页错误 as 错误:
            程序.报告错误('error: '+str(错误))

    @classmethod
    def 启动网页(类,令牌:list,收集:可调用|None=None,就绪后:可调用|None=None):
        '''解析 web 子命令，交给 harness 起树与页面。

        本方法只做旗标解析，建树与监听全在 `启动.harness`，所以嵌入方不必经过命令行。'''
        程序=类.命令行()
        程序.解析参数(令牌)
        载荷=类.读取载荷(程序)
        from ....启动 import harness,启动参数
        参数=启动参数(
            主机='127.0.0.1' if 载荷.主机 is None else 载荷.主机,
            端口=8080 if 载荷.端口 is None else 载荷.端口,
            打开页面=载荷.打开浏览器,
            调试=载荷.调试,
            公开网址=载荷.公开网址,
            传输安全=None if 载荷.传输安全 is None else 载荷.传输安全.转字典(),
        )
        harness(参数,收集,就绪后).启动()
