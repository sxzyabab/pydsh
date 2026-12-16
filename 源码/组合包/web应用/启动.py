'Web 应用的命令行解析：把 web 子命令的旗标收成 启动参数，建树交给 启动.harness'
import json,re
from dataclasses import dataclass as 数据类
from ...启动.命令行 import 命令
from ...宿主.web服务器 import 是通配主机
from .公开网址 import 解析公开网址

__all__=['网页命令行','读启动载荷','启动网页','传输安全材料','网页启动载荷']


@数据类(frozen=True)
class 传输安全材料:
    '证书链与私钥路径'
    证书文件:str
    私钥文件:str

    def 成字典(自身):
        '交给监听配置前按原键组回'
        return {'certFile':自身.证书文件,'keyFile':自身.私钥文件}

@数据类(frozen=True)
class 网页启动载荷:
    '命令行收成的 web 启动项'
    打开浏览器:bool
    受信主机:list
    调试:bool
    主机:object=None
    端口:object=None
    公开网址:object=None
    传输安全:object=None

    def 成字典(自身):
        '按原键组回；缺席字段不写入'
        结果={'openBrowser':自身.打开浏览器,
            'trustedHosts':list(自身.受信主机),
            'debug':自身.调试,}
        if 自身.主机 is not None:
            结果['host']=自身.主机
        if 自身.端口 is not None:
            结果['port']=自身.端口
        if 自身.公开网址 is not None:
            结果['publicUrl']=自身.公开网址
        if 自身.传输安全 is not None:
            结果['tls']=自身.传输安全.成字典()
        return 结果

def 网页命令行():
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


def 读启动载荷(程序):
    '从已解析的命令读取 web 启动载荷。配置档路径与 dsh web 共用这一份校验与默认值'
    选项=程序.读取选项()
    主机=选项['host'] if 'host' in 选项 else None
    if 主机 is not None and 是通配主机(主机):
        消息='error: --host '+主机+' 是未指定（通配）地址，不支持：绑定全部接口会把远程代码执行暴露到网络；请改为绑定一个具体的 IPv4 或 IPv6 地址'
        程序.报告错误(消息)
    端口=选项['port'] if 'port' in 选项 else None
    if 端口 is not None and re.fullmatch(r'[0-9]+',str(端口)) is None:
        程序.报告错误('error: --port 必须是数字，实际为 '+json.dumps(端口))
    证书=选项['tlsCert'] if 'tlsCert' in 选项 else None
    密钥=选项['tlsKey'] if 'tlsKey' in 选项 else None
    传输=None
    if 证书 is not None and 密钥 is not None:
        传输=传输安全材料(证书,密钥)
    elif 证书 is not None or 密钥 is not None:
        程序.报告错误('error: --tls-cert 与 --tls-key 必须同时提供')
    if 'publicUrl' in 选项 and 选项['publicUrl'] is not None:
        try:#这里只校验；服务里仍保存原文
            解析公开网址(选项['publicUrl'],'--public-url')
        except Exception as 错误:
            程序.报告错误('error: '+str(错误))
    开浏览器=True#--no-open 才关掉
    if 'noOpen' in 选项 and 选项['noOpen'] is True:
        开浏览器=False
    受信=选项['trustedHost'] if 'trustedHost' in 选项 else []
    调试=选项['debug'] is True if 'debug' in 选项 else False
    公开=None
    if 'publicUrl' in 选项 and 选项['publicUrl'] is not None:
        公开=选项['publicUrl']#原文留给 web-app 配置再归一化
    端口值=None if 端口 is None else int(端口)
    return 网页启动载荷(开浏览器,list(受信),调试,主机,端口值,公开,传输)


def 启动网页(令牌,收集=None,就绪后=None):
    '''解析 web 子命令，交给 harness 起树与页面。

    本函数只做旗标解析，建树与监听全在 `启动.harness`，所以嵌入方不必经过命令行。'''
    程序=网页命令行()
    程序.解析参数(令牌)
    载荷=读启动载荷(程序)
    from ....启动 import harness,启动参数
    参数=启动参数(
        主机='127.0.0.1' if 载荷.主机 is None else 载荷.主机,
        端口=8080 if 载荷.端口 is None else 载荷.端口,
        打开页面=载荷.打开浏览器,
        调试=载荷.调试,
        公开网址=载荷.公开网址,
        传输安全=None if 载荷.传输安全 is None else 载荷.传输安全.成字典(),
    )
    harness(参数,收集,就绪后).启动()
