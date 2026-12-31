'一条已初始化的语言服务器进程。瞬时打开指查询前 didOpen、查询后 didClose'
from __future__ import annotations
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..语言服务器 import (
    语言服务器已拆除,语言服务器内部错误,语言服务器不支持,
    语言服务器定位结果,语言服务器悬停结果,
    语言服务器协议错误,语言服务器悬停,语言服务器定位,
)
lazy from .连接 import 语言服务器连接
lazy from .翻译 import 范围工具,畸形响应工具,标记字符串工具
if 仅类型检查:
    from ..语言服务器 import 语言服务器提供方查询,语言服务器位置
    from .宿主 import 宿主源

生命周期空操作方法=set([#这些服务器请求用空结果确认，不做动态注册
    'window/workDoneProgress/create',
    'client/registerCapability',
    'client/unregisterCapability',
])

客户端能力={
    'general':{'positionEncodings':['utf-16']},
    'workspace':{'workspaceFolders':True,'configuration':True},
    'textDocument':{
        'synchronization':{'dynamicRegistration':False},#不接受动态注册
        'hover':{'contentFormat':['markdown','plaintext']},
        'definition':{'linkSupport':True},#结果可以是 LocationLink
        'implementation':{'linkSupport':True},
        'references':{},
    },
}


@数据类(frozen=True)
class 实例规格:
    '拉起一台语言服务器进程所需的全部参数'
    命令:str
    参数:tuple
    工作目录:str
    工作区网址:str
    环境:object
    配置:object
    初始化选项:object
    最大消息字节:int
    最大标准错误字节:int
    关闭超时毫秒:int
    终止宽限毫秒:int


class 语言服务器实例:
    '一个已初始化的服务器进程。查询串行；拆除只拒绝新查询，等进程自己退出'
    def __init__(自身,规格:实例规格,拉起器:可调用,写入器:可调用|None=None):
        '记下拉起、initialize 与拆除参数，并开始握手'
        自身.规格=规格
        自身.连接=语言服务器连接(规格,拉起器,自身.回答服务器请求,写入器)
        自身.能力=None
        自身.队列锁=threading.Lock()
        自身.已拆除=False
        自身.拆除任务=None#进行中的拆除门闩，后来的调用方共用
        自身.进程已关=False
        自身.锁=threading.Lock()
        自身.握手错误=None#握手失败时每一条查询都抛出它
        try:
            自身.初始化()
        except Exception as 错误:#握手失败留给查询，不在构造时拆进程
            自身.握手错误=错误
        def 标记进程已关():
            '进程关闭后同步置位'
            自身.连接.关闭完成.wait()
            自身.进程已关=True
        threading.Thread(target=标记进程已关,daemon=True).start()#不堵住构造

    @property
    def 已死(自身)->bool:
        '进程已关闭或实例已拆除时为真'
        return 自身.进程已关 or 自身.已拆除 or 自身.连接.已失败

    def 是传输失败(自身,错误:object)->bool:
        '测试捕获到的查询错误是否来自本实例的传输'
        return 自身.连接.失败于(错误)

    def 查询(自身,请求:语言服务器提供方查询,源:宿主源)->object:
        '经串行锁跑一次查询，返回归一后的结果'
        with 自身.队列锁:
            return 自身.执行查询(请求,源)

    def 初始化(自身):
        '发送 initialize / initialized。握手完成后返回'
        初始化结果=自身.连接.请求('initialize',{
            #子进程可能在另一个 PID 命名空间。把宿主 PID 交出去，服务器会监视一个无关进程
            'processId':None,
            'rootUri':自身.规格.工作区网址,
            'workspaceFolders':[{'uri':自身.规格.工作区网址,'name':'workspace'}],
            'capabilities':客户端能力,
            'initializationOptions':自身.规格.初始化选项,
        })
        自身.能力=初始化结果['capabilities'] if isinstance(初始化结果,dict) and 'capabilities' in 初始化结果 else None
        编码=自身.能力['positionEncoding'] if 自身.能力 is not None and 'positionEncoding' in 自身.能力 else None
        if 编码 is None or 编码=='utf-16':
            pass
        else:
            raise 语言服务器协议错误(f'服务器协商了不支持的位置编码「{编码}」；本宿主要求 utf-16')
        自身.连接.通知('initialized',{})

    def 执行查询(自身,请求:语言服务器提供方查询,源:宿主源)->object:
        '执行瞬时打开生命周期，返回归一结果'
        if 自身.握手错误 is not None:
            raise 自身.握手错误
        if 自身.已拆除:
            raise 语言服务器已拆除('语言服务器实例已拆除')
        if 自身.能力 is None:
            raise 语言服务器内部错误('语言服务器实例尚未初始化')
        操作=请求.操作
        if 操作=='goToDefinition':
            能力标记=自身.能力['definitionProvider'] if 'definitionProvider' in 自身.能力 else None
        elif 操作=='findReferences':
            能力标记=自身.能力['referencesProvider'] if 'referencesProvider' in 自身.能力 else None
        elif 操作=='goToImplementation':
            能力标记=自身.能力['implementationProvider'] if 'implementationProvider' in 自身.能力 else None
        elif 操作=='hover':
            能力标记=自身.能力['hoverProvider'] if 'hoverProvider' in 自身.能力 else None
        else:
            raise ValueError(f'语言服务器请求方法不认识：{操作!r}')
        if 能力标记 is None:
            支持=False
        elif isinstance(能力标记,bool):
            支持=能力标记
        else:
            支持=True
        if 支持 is False:
            raise 语言服务器不支持(f'服务器不支持 {操作}')
        同步=自身.能力['textDocumentSync'] if 'textDocumentSync' in 自身.能力 else None
        if 同步 is None:
            瞬时打开=False
        elif isinstance(同步,bool):#布尔不是遗留枚举
            瞬时打开=False
        elif isinstance(同步,(int,float)):
            瞬时打开=同步==1 or 同步==2
        elif 'openClose' not in 同步:
            瞬时打开=False
        else:
            瞬时打开=同步['openClose'] is True
        if 瞬时打开 is False:
            raise 语言服务器不支持('服务器不支持本宿主所需的瞬时 textDocument/didOpen')
        网址=源.文件网址
        已打开=False
        #先 didOpen，请求结束后 didClose。关闭失败不盖住查询结果
        try:
            自身.连接.通知('textDocument/didOpen',{
                'textDocument':{
                    'uri':网址,
                    'languageId':请求.语言标识,
                    'version':1,
                    'text':源.文本,
                },
            })
            已打开=True
            载荷=自身.发送请求(操作,网址,请求.位置)
            return 自身.归一(操作,载荷)
        finally:
            if 已打开 and not 自身.已死:
                try:
                    自身.连接.通知('textDocument/didClose',{'textDocument':{'uri':网址}})
                except Exception as 关闭错误:#不是这条连接已经记下的传输失败才往外抛
                    if 自身.是传输失败(关闭错误) is False:
                        raise 关闭错误

    def 发送请求(自身,操作:str,网址:str,位置:语言服务器位置)->object:
        '发送语义请求并等到线协议载荷'
        参数={
            'textDocument':{'uri':网址},
            'position':{'line':位置.行,'character':位置.字符},
        }
        if 操作=='findReferences':#引用始终包含声明
            参数['context']={'includeDeclaration':True}
        if 操作=='goToDefinition':
            方法='textDocument/definition'
        elif 操作=='findReferences':
            方法='textDocument/references'
        elif 操作=='goToImplementation':
            方法='textDocument/implementation'
        elif 操作=='hover':
            方法='textDocument/hover'
        else:
            raise ValueError(f'语言服务器请求方法不认识：{操作!r}')
        return 自身.连接.请求(方法,参数)

    def 归一(自身,操作:str,载荷:object)->object:
        '归一封闭结果联合'
        if 操作=='hover':
            if 载荷 is None:
                悬停=None
            else:
                if isinstance(载荷,dict) is False:#字符串不是 Hover 信封
                    raise 畸形响应工具.生成畸形响应('语言服务器悬停结果不是对象')
                if 'contents' not in 载荷:
                    raise 畸形响应工具.生成畸形响应('语言服务器悬停结果没有 contents')
                内容=载荷['contents']
                if 内容 is None:
                    raise 畸形响应工具.生成畸形响应('语言服务器悬停结果没有 contents')
                if isinstance(内容,str):
                    渲染=内容
                elif isinstance(内容,list):
                    片段=[]
                    for 内容项 in 内容:
                        if isinstance(内容项,str):
                            是标记=True
                        elif isinstance(内容项,dict) is False:
                            是标记=False
                        elif 'language' not in 内容项 or 'value' not in 内容项:
                            是标记=False
                        else:
                            是标记=isinstance(内容项['language'],str) and isinstance(内容项['value'],str)
                        if 是标记:
                            片段.append(标记字符串工具.渲染带标记字符串(内容项))
                        else:
                            raise 畸形响应工具.生成畸形响应('语言服务器悬停 contents 含有畸形的 MarkedString')
                    渲染='\n\n'.join(片段)
                elif isinstance(内容,dict) is False:
                    raise 畸形响应工具.生成畸形响应('语言服务器悬停 contents 不是 MarkupContent、MarkedString 或数组')
                else:
                    种类=内容['kind'] if 'kind' in 内容 else None
                    if 种类=='markdown' or 种类=='plaintext':
                        if 'value' not in 内容 or isinstance(内容['value'],str) is False:
                            raise 畸形响应工具.生成畸形响应('语言服务器悬停 MarkupContent 的 value 不是字符串')
                        渲染=内容['value']
                    elif 'language' in 内容 and 'value' in 内容 and isinstance(内容['language'],str) and isinstance(内容['value'],str):
                        渲染=标记字符串工具.渲染带标记字符串({'language':内容['language'],'value':内容['value']})
                    else:
                        raise 畸形响应工具.生成畸形响应('语言服务器悬停 contents 不是 MarkupContent、MarkedString 或数组')
                if 渲染=='':
                    悬停=None
                elif 'range' not in 载荷:
                    悬停=语言服务器悬停(渲染)
                else:
                    范围=载荷['range']
                    if 范围 is None:#显式 null 的 range 视为畸形
                        raise 畸形响应工具.生成畸形响应('语言服务器悬停结果含有畸形的 range')
                    if 范围工具.是范围(范围) is False:
                        raise 畸形响应工具.生成畸形响应('语言服务器悬停结果含有畸形的 range')
                    悬停=语言服务器悬停(渲染,范围工具.转换范围(范围))
            return 语言服务器悬停结果(悬停)
        if 载荷 is None:
            位置列表=()
        else:
            元素列表=载荷 if isinstance(载荷,list) else [载荷]
            收下=[]
            for 元素 in 元素列表:
                if isinstance(元素,dict) is False:
                    raise 畸形响应工具.生成畸形响应('语言服务器导航结果含有非对象条目')
                if 'targetUri' in 元素 and 'targetSelectionRange' in 元素:
                    是链接=isinstance(元素['targetUri'],str) and 范围工具.是范围(元素['targetSelectionRange'])
                else:
                    是链接=False
                if 是链接:
                    收下.append(语言服务器定位(元素['targetUri'],范围工具.转换范围(元素['targetSelectionRange'])))
                else:
                    if 'uri' in 元素 and 'range' in 元素:
                        是定位=isinstance(元素['uri'],str) and 范围工具.是范围(元素['range'])
                    else:
                        是定位=False
                    if 是定位:
                        收下.append(语言服务器定位(元素['uri'],范围工具.转换范围(元素['range'])))
                    else:
                        raise 畸形响应工具.生成畸形响应('语言服务器导航结果既不是 Location 也不是 LocationLink')
            位置列表=tuple(收下)
        return 语言服务器定位结果(位置列表,自身.规格.工作区网址)

    def 回答服务器请求(自身,方法:str,参数:object)->object:
        '按方法分派服务器请求；这些回答不需要等待，直接返回结果或抛出'
        if 方法=='workspace/configuration':
            条目=参数['items'] if 参数 is not None and 'items' in 参数 else None
            配置项列表=条目 if isinstance(条目,list) else []
            return [自身.规格.配置 for 配置项 in 配置项列表]#每一项都回同一份静态配置
        if 方法 in 生命周期空操作方法:
            return None
        if 方法=='workspace/applyEdit':
            raise 语言服务器不支持('本宿主不允许 workspace/applyEdit')
        raise 语言服务器不支持(f'不支持的服务器请求: {方法}')

    def 拆除(自身):
        '拒绝新查询。已经在跑的查询不在这里打断。只等进程自己退出'
        return 自身.启动拆除()

    def 启动拆除(自身):
        '只发布一次拆除，并让每一个调用方等待同一条静止边界'
        需要启动=False
        with 自身.锁:
            自身.已拆除=True
            if 自身.拆除任务 is None:
                自身.拆除任务={'完成':threading.Event(),'错误':None}
                需要启动=True
        if 需要启动:#锁外启动，免得同步回调重入时死锁
            try:
                自身.执行拆除()
            except Exception as 错误:
                自身.拆除任务['错误']=错误
            自身.拆除任务['完成'].set()
        自身.拆除任务['完成'].wait()
        if 自身.拆除任务['错误'] is not None:
            错误=自身.拆除任务['错误']
            if isinstance(错误,Exception):
                raise 错误
            raise RuntimeError(str(错误))

    def 执行拆除(自身):
        '不发 shutdown，也不发信号。等进程树自己静止'
        自身.连接.等待进程树退出()
