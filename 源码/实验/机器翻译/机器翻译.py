'匿名文本翻译服务：端点校验、配置模式与在途翻译的拆除'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from threading import Event as 完成事件,Lock as 互斥锁,get_ident as 获取线程标识
from urllib.parse import urlsplit as 拆网址,urlunsplit as 拼网址
from ...依赖.cordis import 服务
from ...依赖.schemastery import 无数据
from ...依赖.工具 import 未传参
from ...工具.超时 import 定时器延迟上限毫秒
from .异常 import 翻译错误
from .提供方 import 匿名翻译线路
from .存储 import 翻译存储
from .深求 import 深求提供方
from .类型 import (
    翻译配置,
    翻译身份,
    翻译请求,
    翻译工具,
    谷歌翻译规格,
    必应翻译规格,
    深求账号翻译规格,
    深求官方翻译规格,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['机器翻译','配置模式','配置']


class 配置模式:
    '机器翻译路由与上限'
    提供方表=('google','bing','deepseek-account','deepseek-official')
    默谷歌端点='https://translate.googleapis.com/translate_a/single'
    默必应端点='https://edge.microsoft.com/translate/translatetext'
    端点消息='翻译端点必须是不带凭据、不带片段的 HTTP(S) 地址'

    @classmethod
    def 规范化端点(类,地址文本:str)->str:
        '只接受不带用户信息、不带片段的 http 或 https 地址；返回小写主机、补根路径的地址'
        if not isinstance(地址文本,str) or len(地址文本)==0:
            raise ValueError(类.端点消息)
        拆开=拆网址(地址文本)
        if 拆开.scheme not in ('http','https') or not 拆开.hostname or 拆开.username or 拆开.password or 拆开.fragment!='':
            raise ValueError(类.端点消息)
        主机=拆开.hostname.lower()
        if ':' in 主机:
            主机='['+主机+']'
        if 拆开.port is not None:
            默认端口=(拆开.scheme=='http' and 拆开.port==80) or (拆开.scheme=='https' and 拆开.port==443)
            if not 默认端口:
                主机=主机+':'+str(拆开.port)
        路径=拆开.path if len(拆开.path)>0 else '/'
        return 拼网址((拆开.scheme,主机,路径,拆开.query,''))

    @staticmethod
    def 获取整数(配置值:dict,字段名:str,默认:int,最小:int,最大:int|None=None)->int:
        '缺省用默认；布尔和小数都拒绝'
        if 字段名 not in 配置值 or 配置值[字段名] is None:
            配置整数=默认
        else:
            配置整数=配置值[字段名]
        if isinstance(配置整数,bool) or not isinstance(配置整数,int) or 配置整数<最小 or (最大 is not None and 配置整数>最大):
            raise ValueError(f'翻译配置 {字段名} 超出允许范围')
        return 配置整数

    @classmethod
    def 规范化配置(类,配置值:object)->翻译配置:
        '补默认值并检查端点；已规范化的配置原样交出'
        if isinstance(配置值,翻译配置):
            return 配置值
        if not isinstance(配置值,dict):
            raise ValueError('翻译配置必须是对象')
        if 'provider' not in 配置值 or 配置值['provider'] is None:
            提供方='bing'
        else:
            提供方=配置值['provider']
        if 提供方 not in 类.提供方表:
            raise ValueError('翻译提供方必须是 google、bing、deepseek-account 或 deepseek-official')
        谷歌=类.默谷歌端点 if 'googleEndpoint' not in 配置值 or 配置值['googleEndpoint'] is None else 配置值['googleEndpoint']
        必应=类.默必应端点 if 'bingEndpoint' not in 配置值 or 配置值['bingEndpoint'] is None else 配置值['bingEndpoint']
        return 翻译配置(提供方=提供方,谷歌端点=类.规范化端点(谷歌),必应端点=类.规范化端点(必应),
            超时毫秒=类.获取整数(配置值,'timeoutMs',10000,1,定时器延迟上限毫秒),
            最大文本字符=类.获取整数(配置值,'maxTextChars',4000,2),
            最大响应字节=类.获取整数(配置值,'maxResponseBytes',1024*1024,1),
            深求超时毫秒=类.获取整数(配置值,'deepseekTimeoutMs',60000,1,定时器延迟上限毫秒),
            深求最大输出令牌=类.获取整数(配置值,'deepseekMaxOutputTokens',8192,1))

    def 校验数据(自身,数据:object=未传参)->翻译配置:
        '缺省配置展开成规范化配置对象'
        if 数据 is 未传参 or 数据 is 无数据 or 数据 is None:
            数据={}
        return 自身.规范化配置(数据)


配置=配置模式()


class 机器翻译(服务):
    '显式路由，卸干净之后才退出'
    依赖=[]
    Config=配置

    def __init__(自身,上下文:上下文,配置值:object=None):
        '登记 translator，卸载时等待在途翻译结束'
        super().__init__(上下文,'translator')
        自身.上下文=上下文
        自身.配置=配置模式.规范化配置({} if 配置值 is None else 配置值)
        自身.存储=翻译存储(上下文)
        自身.深求=深求提供方(上下文,自身.配置)
        自身.匿名=匿名翻译线路(自身.配置)
        自身.在途=[]
        自身.在途锁=互斥锁()

        def 登记寿命()->可调用:
            '交出卸载时等待其他线程的拆除器'
            def 等待在途翻译():
                '等待正在跑的翻译结束，不等待正在跑拆除器的那条线程'
                本线程=获取线程标识()
                with 自身.在途锁:
                    待等=list(自身.在途)
                for 在途门,线程 in 待等:
                    if 线程!=本线程:
                        在途门.wait()
            return 等待在途翻译

        上下文.副作用(登记寿命)

    @property
    def 最大文本字符(自身)->int:
        '单次请求接受的 UTF-16 码元上限'
        return 自身.配置.最大文本字符

    def 可用提供方(自身)->list:
        '不发推理；匿名选择后面跟着目前合格的付费路由'
        def 工作()->list:
            '在服务在途表里做发现'
            return 自身.深求.列出可用付费提供方()

        return 自身.执行并跟踪(工作)

    def 解析(自身,请求:dict)->object:
        '只补提供方和源语言，不发送文本。请求是线协议字典，返回只读规格'
        请求对象=翻译请求.解析(请求)
        自身.断言文本上限(请求对象.文本)
        return 请求对象.解析规格(自身.配置)

    def 翻译(自身,规格对象:object)->str:
        '按已解析规格翻译；带会话时先落耐久再返回'
        自身.断言文本上限(规格对象.文本)
        匿名=isinstance(规格对象,(谷歌翻译规格,必应翻译规格))
        付费=isinstance(规格对象,(深求账号翻译规格,深求官方翻译规格))
        if not 匿名 and not 付费:
            raise ValueError('机器翻译规格无法识别')
        if 匿名:
            配方=自身.匿名.生成配方(规格对象)
        else:
            配方=自身.深求.生成配方()
        身份=翻译身份.从规格(规格对象,配方)

        def 在会话(标识:str)->str:
            '未命中缓存才真正调用提供方'
            def 操作(日志:object)->str:
                '付费走原生模型，匿名端点先记请求再翻译'
                if 匿名:
                    序号=日志.记录请求(身份)
                    文本=自身.匿名.翻译文本(规格对象)
                    日志.记录结果(序号,文本)
                    return 文本
                return 自身.深求.翻译(规格对象,日志,身份)

            return 自身.存储.运行翻译(标识,身份,操作)

        def 工作()->str:
            '无会话的匿名请求直接发出；付费始终进会话'
            if 匿名:
                if 规格对象.会话标识 is None:
                    return 自身.匿名.翻译文本(规格对象)
                return 在会话(规格对象.会话标识)
            return 在会话(规格对象.会话标识)

        return 自身.执行并跟踪(工作)

    def 执行并跟踪(自身,工作:可调用)->object:
        '记下这条线程，卸载时可以等它结束'
        完成门=完成事件()
        记录=(完成门,获取线程标识())
        with 自身.在途锁:
            自身.在途.append(记录)
        try:
            return 工作()
        finally:
            with 自身.在途锁:
                if 记录 in 自身.在途:
                    自身.在途.remove(记录)
            完成门.set()

    def 断言文本上限(自身,文本:str):
        '超过配置的 UTF-16 码元数就拒绝'
        上限=自身.配置.最大文本字符
        if 翻译工具.码元数(文本)>上限:
            raise 翻译错误(f'翻译文本超过 {上限} 个 UTF-16 码元')

default=机器翻译
