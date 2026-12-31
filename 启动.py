'''正式嵌入入口：一行拿到一棵能跑的 harness，并可选地起 web 面。

这里不解析命令行。命令行的旗标在 `__main__.py`，web 子命令的旗标在
`组合包.web应用.启动`，两者都把已解析的结果装成 `启动参数` 再交给这里。
所以本模块可以被子进程、测试、别的 harness 直接调用，不需要碰 sys.argv。

调试模式把包内的 `测试支持.插件调试ui` 挂到主 web 的同一个端口上（`/__debug__`），
不另起端口、不另开浏览器标签。它不是插件，不在这棵树上。建树失败时用同一份端点
降级成唯一监听者，人仍然能在原端口看到失败原因。
'''
import os
from dataclasses import dataclass as 数据类,field as 字段

__all__=['启动参数','harness']


@数据类
class 启动参数:
    '一次 web 启动的可调项。字段与 dsh web 的旗标一一对应'
    主机:str='127.0.0.1'
    端口:int=8080
    打开页面:bool=True
    调试:bool=False
    公开网址:str|None=None
    传输安全:dict|None=None
    主目录:str|None=None
    工作根:str|None=None
    额外条目:list=字段(default_factory=list)


class harness:
    '''一棵 harness：建树、起 web 面、停。

    启动是阻塞的，与 `dsh web` 一致：调用方在主线程上等它，靠中断或 `停` 退出。
    调试模式下只先建现场（不占端口）；等建树定局、主线程即将等监听时才起调试页，
    所以那一页不跟建树争 GIL。建树失败时同样在停住之前才起，人来得及看日志。'''
    def __init__(自身,参数=None,收集=None,就绪后=None):
        '只记参数与两个可选回调，不建树'
        自身.参数=参数 if 参数 is not None else 启动参数()
        自身.收集=收集#启动条目收集器，原样交给装上条目
        自身.就绪后=就绪后#页面监听已接请求后的回调，收 (网页, 上下文)
        自身.现场=None#调试模式才有
        自身.降级服务器=None#建树失败时唯一的监听者，调试模式才有
        自身.降级端口=None#降级服务的端口
        自身.上下文=None#建好的树
        自身.网页=None#这棵树的 webServer

    ################################ 对外 ################################

    def 启动(自身):
        '建树并起 web 面，阻塞到网页退出'
        现场=None
        if 自身.参数.调试 is True:
            from .源码.测试支持.插件调试ui import 准备
            现场=准备()#只建现场，不占端口不起线程
            自身.现场=现场
        print('dsh web: 建树中',flush=True)#卡住时这一行就是现场：后面的细节在 cordis 频道里
        try:
            自身._建树()
        except Exception as 错误:
            if 现场 is None:
                raise
            现场.记失败(错误)#调试页存完整栈，含文件与行号
            #控制台只报类型名：消息里可能带绝对路径，按规矩不往 print 里放。
            #要看完整栈就去调试页，那一页是这条路存在的理由
            print('dsh web: 启动失败 '+type(错误).__name__,flush=True)
            #树坏了就不把它的上下文交给现场：读日志要走反射与事件链，
            #而那棵树正坏在半路。诊断页不能依赖它要诊断的东西
            网页=None if 自身.上下文 is None else 自身.上下文.获取服务('webServer',False)
            if 网页 is not None and 网页.服务器 is not None and 网页.线程 is None:
                #真实监听器已经把端口绑住了，调试中间件建树前就装在它上面。
                #再绑一次会与它抢同一个端口：Windows 允许重复绑定，
                #连接落进那个永不 accept 的旧套接字，页面就一直转圈
                from .源码.测试支持.插件调试ui.页面服务 import 路径首页 as 调试首页
                网页.开始接受()
                自身.网页=网页
                print('dsh web: 完整栈在 '+网页.getOrigin()+调试首页
                    +'\n看完按 Ctrl+C 退出',flush=True)
                try:
                    网页.线程.join()#主线程上等，与正常路径一致
                except KeyboardInterrupt:
                    pass
                return#树坏在半路，不拆它：拆除要遍历半建成的纤程与订阅，挂住就拿不回端口
            自身._起降级服务()#真的没有监听器，才另起一个
            print('dsh web: 完整栈在 '+自身.读调试地址()
                +'\n看完按 Ctrl+C 退出',flush=True)
            降级=自身.降级服务器
            try:
                降级.serve_forever()#主线程上跑：线程里的 serve_forever 卡住时没有任何人知道
            except KeyboardInterrupt:
                pass
            finally:
                降级.server_close()#只把端口还给下一次启动
            return#失败已经报过（控制台一行加调试页完整栈），不往上抛：
                  #上抛会让外层再起一个兜底页，跟这里抢同一个端口
        自身._起网页()
        if 现场 is not None:
            现场.接上上下文(自身.上下文)#树起来了，调试端点此后从这里读日志
        try:
            自身.网页.线程.join()#serve_forever 跑在服务线程上，主线程等它
        finally:
            自身.停()

    def 停(自身):
        '停降级服务再拆树。重复调用是空操作'
        降级=自身.降级服务器
        自身.降级服务器=None
        自身.降级端口=None
        if 降级 is not None:
            try:
                降级.shutdown()#serve_forever 正在等它
                降级.server_close()#放掉端口
            except Exception:#拆除路径不能抛，否则整棵纤程树拆不掉
                pass
        上下文=自身.上下文
        自身.上下文=None
        自身.网页=None
        if 上下文 is not None:
            上下文.纤程.拆除()

    def 读地址(自身):
        '主页面网址。还没起来时是 None'
        return None if 自身.网页 is None else 自身.网页.getOrigin()

    def 读调试地址(自身):
        '调试端点网址。没开调试模式时是 None'
        if 自身.现场 is None:
            return None
        from .源码.测试支持.插件调试ui.页面服务 import 路径首页
        if 自身.降级端口 is not None:
            return 'http://'+自身.参数.主机+':'+str(自身.降级端口)+路径首页
        return None if 自身.网页 is None else 自身.网页.getOrigin()+路径首页

    ################################ 内部 ################################

    def _起降级服务(自身):
        '树里没有 webServer。用同一个端点在同一端口上临时服务'
        from .源码.测试支持.插件调试ui import 起降级服务
        自身.降级服务器,自身.降级端口=起降级服务(
            自身.现场,自身.参数.主机,自身.参数.端口)

    def _建树(自身):
        '按参数建根上下文并装两层条目'
        from .源码.工具.主目录路径 import 主目录路径工具
        from .源码.组合包.嵌入式.入口 import 建根上下文
        from .源码.组合包.嵌入式.装配 import 装上条目
        from .源码.组合包.web应用 import 网页条目表
        from .源码.启动.app启动.装配.诊断 import 必需启动条目标识
        参数=自身.参数
        主目录=参数.主目录 if 参数.主目录 is not None else 主目录路径工具.解析主目录()
        工作根=参数.工作根 if 参数.工作根 is not None else os.getcwd()
        监听配置={'host':参数.主机,'port':参数.端口}
        if 参数.传输安全 is not None:
            监听配置['tls']=参数.传输安全
        if 自身.现场 is not None:#调试模式下把 __debug__ 挂在同一个端口上
            from .源码.测试支持.插件调试ui import 调试中间件工厂
            监听配置['中间件']=调试中间件工厂(自身.现场)
        网页应用配置={
            'openBrowser':参数.打开页面,
            'publicUrl':参数.公开网址,
            'surfaceContext':True,
            'printUrl':False,#网址行由本模块打印，避免两行重复
        }
        上下文=建根上下文(主目录)
        自身.上下文=上下文#先记下：装条目中途失败时，调试页还要能读这棵树上的日志
        条目=自身.参数.额外条目+网页条目表.宿主(主目录,工作根,监听配置,网页应用配置)
        装上条目(上下文,条目,'网页宿主插件',必需启动条目标识|{'webserver'},自身.收集)
        装上条目(上下文,网页条目表.界面(),'网页界面插件',
            {'ui-renderer','ui-layout','ui-session'},自身.收集)

    def _起网页(自身):
        '登记页面与图标，开始接请求'
        from .源码.组合包.web应用 import 大肥鱼图标_黑,页面装配器
        from .源码.宿主.web服务器 import 桥接响应
        上下文=自身.上下文
        网页=上下文.webServer#树上唯一的监听者
        网页.登记页面('/',页面装配器.造首页(上下文))

        def 图标签名(请求):
            '站点图标。用桥上统一的应答形状，不走 Flask 对象'
            return 桥接响应(大肥鱼图标_黑,200,{'Content-Type':'image/svg+xml'})

        网页.register({'kind':'exact','path':'/favicon.ico','fetch':图标签名})
        网页.开始接受()#路由都挂完了才接请求
        自身.网页=网页
        print('dsh web: '+网页.getOrigin())#监督方认这一行
        if 自身.就绪后 is not None:
            自身.就绪后(网页,上下文)
