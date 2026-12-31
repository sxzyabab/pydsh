'一条标准输入上的 MCP 连接，对着一只跑计算机操作程序的智能体'
from __future__ import annotations
lazy import json,threading,uuid
lazy from collections.abc import Callable as 可调用
lazy from queue import Queue as 队列类
lazy from threading import Event as 事件,Lock as 锁,Thread as 线程
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from uuid import uuid4 as 生成标识
lazy from ...启动.命令行 import 内部流
lazy from .异常 import 计算机操作协议错误
lazy from .同意 import 创建同意应答
lazy from .投影 import 截图投递,投影工具结果
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.工具 import 工具定义

__all__=['服务器选项','创建服务器']

服务器名='dsh_cua'
服务器版本='0.2.2-rc.3'#上游 package.json 的 version，本树不迁 package.json
程序工具名='cua_run_code'
指引段落名='computer-use:dsh-cua'
升级字段=('sandbox_permissions','justification')
支持的协议版本=(
    '2024-11-05',
    '2025-03-26',
    '2025-06-18',
    '2025-11-25',
)
程序工具标题='计算机操作程序'
程序工具注解={
    'readOnlyHint':False,
    'destructiveHint':True,
    'idempotentHint':False,
    'openWorldHint':True,
}
参考工具={
    'name':'cua_get_api_reference',
    'title':'计算机操作 API 参考',
    'description':'返回每段 cua_run_code 程序都必须遵守的完整 `cua` API 参考：方法、签名和操作规则。'
        +'在一次对话的第一段 cua_run_code 程序之前调用它；参考不在上下文里，或程序因为未知的 `cua` 方法失败时，再调用一次。'
        +'它只读取：桌面和程序环境都不会改变。',
    'inputSchema':{'type':'object','properties':{}},
    'annotations':{
        'readOnlyHint':True,
        'destructiveHint':False,
        'idempotentHint':True,
        'openWorldHint':False,
    },
}
重置工具={
    'name':'cua_reset',
    'title':'重置计算机操作程序状态',
    'description':'丢弃这条连接的程序环境：先前 cua_run_code 调用留下的每个变量、导入，以及应用程序或窗口对象。'
        +'正在运行的 cua_run_code 程序会被取消。已授予的应用程序访问和桌面应用程序本身不受影响；'
        +'下一次 cua_run_code 调用从新环境开始。环境已不可用，或保留的状态不能带进下一个任务时使用它。',
    'inputSchema':{'type':'object','properties':{}},
    'annotations':{
        'readOnlyHint':False,
        'destructiveHint':False,
        'idempotentHint':True,
        'openWorldHint':False,
    },
}
使用说明=('DeepSeek Harness 计算机操作：观察并操作这台机器上的桌面应用程序。'
    +'每次对话都先调用 cua_get_api_reference：它返回完整的 cua API 参考，不看它就写的程序会猜错 API。'
    +'然后调用 cua_run_code，传入使用全局 cua 对象的 TypeScript 程序；程序状态在这条连接的各次调用之间保留。'
    +'某次调用在继续之前可能向用户征求应用程序或指针同意。调用 cua_reset 可丢弃程序状态。')
无提供方=('此宿主上没有计算机操作：cua-mcp 配置没有活动的 CUA 提供方。'
    +'macOS 和原生 Windows 有提供方；在那些宿主上，服务器的 stderr 会写明提供方为什么没有启动。')

def 文本结果(文本:str)->dict:
    '一条成功的 MCP 文本结果'
    return {'content':[{'type':'text','text':文本}]}

def 失败结果(文本:str)->dict:
    '一条失败的 MCP 文本结果。协议本身仍然成功'
    return {'content':[{'type':'text','text':文本}],'isError':True}

def 投影程序工具(定义:工具定义)->dict:
    '从登记里去掉沙箱升级字段。表示不成 JSON 的登记让这次列出失败'
    参数模式=定义.参数模式
    if not isinstance(参数模式,dict):
        raise 计算机操作协议错误(
            '工具 '+定义.名称+' 的登记不是 MCP 工具：parameters 不是对象')
    输入模式={}
    for 键,值 in 参数模式.items():
        if 键!='properties' and 键!='required':
            输入模式[键]=值
    if 'properties' in 参数模式 and isinstance(参数模式['properties'],dict):
        留下={}
        for 字段名,字段模式 in 参数模式['properties'].items():
            if 字段名 not in 升级字段:
                留下[字段名]=字段模式
        输入模式['properties']=留下
    if 'required' in 参数模式 and isinstance(参数模式['required'],list):
        留下必填=[]
        for 字段名 in 参数模式['required']:
            if 字段名 not in 升级字段:
                留下必填.append(字段名)
        输入模式['required']=留下必填
    工具={
        'name':定义.名称,
        'description':定义.说明,
        'inputSchema':输入模式,
        'title':程序工具标题,
        'annotations':程序工具注解,
    }
    try:
        json.dumps(工具,ensure_ascii=False)
    except (TypeError,ValueError) as 错误:
        raise 计算机操作协议错误(
            '工具 '+定义.名称+' 的登记不是 MCP 工具：'+str(错误)) from 错误
    return 工具

class 服务器选项:
    '一次连接的同意模式和已经准备好的工作目录'
    def __init__(自身,同意:str,工作目录:str):
        '同意是 allow 或 elicit'
        自身.同意=同意
        自身.工作目录=工作目录

class 协议服务器:
    '还没接上标准输入的协议端、它的智能体，以及停下两者的方法'
    def __init__(自身,上下文:上下文,智能体:object,句柄:object):
        '先记下智能体。应答注销和截图投递在登记完成后再挂上'
        自身.上下文=上下文
        自身.智能体=智能体
        自身.句柄=句柄
        自身.注销=None
        自身.投递=None
        自身.已停=False
        自身.已初始化=False
        自身.客户端能力={}
        自身.写出锁=锁()
        自身.程序队列=队列类()
        自身.读线程=None
        自身.程序线程=None
        自身.征询等待={}
        自身.下一请求号=1
        自身.已取消=set()
        自身.取消锁=锁()
        自身.当前取消=None
        自身.当前调用=None
        自身.调用次数=0
        自身.重置锁=锁()
        自身.重置中=None

    def 支持征询(自身)->bool:
        '客户端在 initialize 里给出 elicitation 能力才算能问人'
        return 'elicitation' in 自身.客户端能力

    def 连接(自身):
        '开始读标准输入。程序调用单独一条线程，避免征询的回答进不来'
        自身.读线程=线程(target=自身.读循环,daemon=True)
        自身.程序线程=线程(target=自身.程序循环,daemon=True)
        自身.读线程.start()
        自身.程序线程.start()

    def 停止(自身):
        '放开读线程，等在途程序和重置结束，注销应答，再拆除智能体'
        if 自身.已停:
            return
        自身.已停=True
        自身.取消征询()
        try:
            内部流['stdin'].close()#放开堵在 readline 上的读线程
        finally:
            try:
                if 自身.读线程 is not None:
                    自身.读线程.join()
                if 自身.程序线程 is not None:
                    自身.程序队列.put(None)
                    自身.程序线程.join()
                自身.等重置结束()
            finally:
                try:
                    if 自身.注销 is not None:
                        自身.注销()
                finally:
                    自身.句柄.拆除()

    def 读循环(自身):
        '一行一条 JSON-RPC。空读表示客户端关掉了标准输入'
        def 请求退出(码:int):
            '退出可能同步拆掉插件。放在别的线程，拆除才等得上这条读线程'
            def 发出():
                '读线程离开这次读取之后再请求退出'
                退出=自身.上下文.获取服务('appExit',False)
                if 退出 is not None and not 自身.已停:
                    退出(码)
            线程(target=发出,daemon=True).start()
        while not 自身.已停:
            try:
                行=内部流['stdin'].readline()
            except Exception as 错误:
                if not 自身.已停:
                    内部流['stderr'].write('dsh: MCP 连接中断：'+type(错误).__name__+'\n')
                    内部流['stderr'].flush()
                    请求退出(1)
                return
            if 行=='':
                if not 自身.已停:
                    请求退出(0)
                return
            文本=行.strip('\r\n')
            if 文本=='':
                continue
            自身.处理行(文本)

    def 处理行(自身,文本:str):
        '请求给应答，没有方法的报文是对我们征询的回答，通知不回包'
        try:
            报文=json.loads(文本)
        except json.JSONDecodeError:
            自身.回复错误(None,-32700,'Parse error')
            return
        if not isinstance(报文,dict) or 'jsonrpc' not in 报文 or 报文['jsonrpc']!='2.0':
            标识=报文['id'] if isinstance(报文,dict) and 'id' in 报文 else None
            自身.回复错误(标识,-32600,'Invalid Request')
            return
        if 'method' not in 报文:
            自身.交付响应(报文)
            return
        if 'id' not in 报文:
            自身.处理通知(报文)
            return
        try:
            自身.处理请求(报文)
        except Exception as 错误:
            自身.回复错误(报文['id'],-32603,str(错误))

    def 处理通知(自身,报文:dict):
        '取消通知记下请求号，并放开正在等的征询'
        if 报文['method']!='notifications/cancelled':
            return
        参数=报文['params'] if 'params' in 报文 else {}
        if not isinstance(参数,dict):
            return
        if 'requestId' in 参数:
            请求号=参数['requestId']
        elif 'id' in 参数:
            请求号=参数['id']
        else:
            return
        with 自身.取消锁:
            自身.已取消.add(请求号)
        等待=自身.征询等待.get(请求号)
        if 等待 is not None:
            等待['取消']=True
            等待['完成'].set()
        if 请求号==自身.当前调用:
            当前=自身.当前取消
            if 当前 is not None:
                当前.set()

    def 处理请求(自身,报文:dict):
        'initialize 之后才接受工具。未知方法按协议返回找不到'
        方法=报文['method']
        标识=报文['id']
        参数=报文['params'] if 'params' in 报文 else {}
        if 方法=='initialize':
            自身.应答初始化(标识,参数)
            return
        if not 自身.已初始化:
            自身.回复错误(标识,-32600,'服务器尚未完成 initialize')
            return
        if 方法=='ping':
            自身.回复(标识,{})
            return
        if 方法=='tools/list':
            自身.回复(标识,{'tools':自身.列出工具()})
            return
        if 方法=='tools/call':
            自身.调用工具(标识,参数)
            return
        自身.回复错误(标识,-32601,'Method not found')

    def 应答初始化(自身,标识:object,参数:object):
        '协商协议版本，并记下客户端能力。征询只认 2025 这一代服务端请求'
        请求版本=''
        if isinstance(参数,dict) and 'protocolVersion' in 参数:
            请求版本=参数['protocolVersion']
        if 请求版本 in 支持的协议版本:
            版本=请求版本
        else:
            版本='2025-06-18'
        能力={}
        if isinstance(参数,dict) and 'capabilities' in 参数 and isinstance(参数['capabilities'],dict):
            能力=参数['capabilities']
        自身.客户端能力=能力
        自身.已初始化=True
        自身.回复(标识,{
            'protocolVersion':版本,
            'capabilities':{'tools':{'listChanged':False}},
            'serverInfo':{'name':服务器名,'version':服务器版本},
            'instructions':使用说明,
        })

    def 列出工具(自身)->list:
        '每次列出都重读 cua_run_code。没有这份登记就不把它放进清单'
        工具=[参考工具]
        定义=自身.上下文.tools.获取(程序工具名,自身.智能体)
        if 定义 is not None:
            工具.append(投影程序工具(定义))
        工具.append(重置工具)
        return 工具

    def 调用工具(自身,标识:object,参数:object):
        '参考和重置不进程序队列。只有清单里的程序工具才会执行'
        if not isinstance(参数,dict) or 'name' not in 参数:
            自身.回复错误(标识,-32602,'Invalid params')
            return
        名称=参数['name']
        实参=参数['arguments'] if 'arguments' in 参数 else {}
        if not isinstance(实参,dict):
            自身.回复错误(标识,-32602,'Invalid params')
            return
        if 名称==参考工具['name']:
            自身.回复(标识,自身.接口参考())
            return
        if 名称==重置工具['name']:
            def 跑重置():
                '重置绕过程序队列，避免被还在跑的程序堵住'
                try:
                    自身.回复(标识,自身.重置环境())
                except Exception as 错误:
                    自身.回复错误(标识,-32603,str(错误))
            线程(target=跑重置,daemon=True).start()
            return
        定义=自身.上下文.tools.获取(程序工具名,自身.智能体)
        if 名称!=程序工具名 or 定义 is None:
            自身.回复(标识,失败结果('未知工具 '+json.dumps(名称,ensure_ascii=False)))
            return
        自身.程序队列.put({'id':标识,'arguments':实参})

    def 程序循环(自身):
        '程序调用按到达顺序一次一个。队列里的空条目表示停止'
        while True:
            条目=自身.程序队列.get()
            if 条目 is None:
                return
            if 自身.已停 or 自身.是否取消(条目['id']):
                if not 自身.已停:
                    自身.回复错误(条目['id'],-32603,'请求已取消')
                continue
            try:
                结果=自身.跑程序(条目['arguments'],条目['id'])
            except Exception as 错误:
                if 自身.是否取消(条目['id']):
                    自身.回复错误(条目['id'],-32603,'请求已取消')
                else:
                    自身.回复错误(条目['id'],-32603,str(错误))
                continue
            if 自身.是否取消(条目['id']):
                自身.回复错误(条目['id'],-32603,'请求已取消')
            else:
                自身.回复(条目['id'],结果)

    def 跑程序(自身,实参:dict,标识:object)->dict:
        '拒绝沙箱升级字段，等重置结束，再作为该智能体的维护活动执行'
        # 沙箱升级字段不能从这次调用进来
        命中=[]
        for 字段名 in 升级字段:
            if 字段名 in 实参:
                命中.append(字段名)
        if len(命中)>0:
            return 失败结果(
                '不能通过 cua-mcp 升级程序沙箱：请去掉 '
                +' 和 '.join(命中)
                +'。启动时的 DSH_PERMISSION_MODE 决定程序进程的文件沙箱。')
        # 作为该智能体的维护活动执行，拆除会等到这次结束
        自身.等重置结束()
        if 自身.已停 or 自身.是否取消(标识):
            raise 计算机操作协议错误('请求已取消')
        自身.调用次数=自身.调用次数+1
        次数=自身.调用次数
        取消=事件()
        自身.当前调用=标识
        自身.当前取消=取消
        def 维护()->object:
            '这次调用是智能体的维护活动，拆除会等到它结束'
            def 执行()->object:
                '参数原样交给执行器，发起方是本连接的智能体'
                return 自身.上下文.tools.执行({
                    'callId':'cua-mcp-'+str(次数),
                    'name':程序工具名,
                    'arguments':实参,
                    'agent':自身.智能体,
                })
            return 自身.上下文.agents.带发起方(自身.智能体,执行)
        try:
            结局=自身.智能体.执行维护(维护)
        finally:
            自身.当前调用=None
            自身.当前取消=None
        if 结局 is None:
            raise 计算机操作协议错误('工具执行器没有给出 cua_run_code 的结果')
        # 额外上下文跟在工具结果后面一起投影
        推迟=[]
        if 'additionalContexts' in 结局 and 结局['additionalContexts'] is not None:
            推迟=结局['additionalContexts']
        return 投影工具结果(结局,推迟,自身.投递)

    def 接口参考(自身)->dict:
        '读本智能体的计算机操作指引。这段文字不保留连接状态'
        组装=自身.上下文.systemPrompt.组装({'scope':自身.智能体})
        指引=None
        for 段落 in 组装['sections']:
            if 段落['name']==指引段落名:
                指引=段落['text']
                break
        if 指引 is None:
            return 失败结果(无提供方)
        return 文本结果('## cua API 参考\n\n'+指引)

    def 重置环境(自身)->dict:
        '并发重置共用同一次释放。没有程序服务就告诉调用方计算机操作不可用'
        程序=自身.上下文.获取服务('cuaPrograms')
        if 程序 is None:
            return 失败结果(无提供方)
        # 已经有人在重置就等那一次，不另起
        with 自身.重置锁:
            if 自身.重置中 is not None:
                等待=自身.重置中
                开始=False
            else:
                等待={'完成':事件(),'结果':None,'错误':None}
                自身.重置中=等待
                开始=True
        # 释放程序环境；失败也写成调用方看得到的结果，然后等到智能体空闲
        if not 开始:
            等待['完成'].wait()
            if 等待['错误'] is not None:
                raise 等待['错误']
            return 等待['结果']
        try:
            try:
                程序.释放(自身.智能体)
                等待['结果']=文本结果(
                    '程序环境已清空：先前调用留下的变量、导入以及应用程序和窗口对象都没了。'
                    +'此前授予的应用程序访问仍然有效；请再用 cua.getApp 选择应用程序。')
            except Exception as 错误:
                等待['结果']=失败结果(
                    '程序环境重置失败：'+str(错误)
                    +'。在运行下一段程序之前，请再次调用 cua_reset。')
            自身.智能体.等到空闲()
            return 等待['结果']
        except Exception as 错误:
            等待['错误']=错误
            raise
        finally:
            with 自身.重置锁:
                自身.重置中=None
            等待['完成'].set()

    def 等重置结束(自身):
        '程序在重置进行时先等它结束，再开始下一次执行'
        while True:
            with 自身.重置锁:
                等待=自身.重置中
            if 等待 is None:
                return
            等待['完成'].wait()
            if 等待['错误'] is not None:
                raise 等待['错误']

    def 征询(自身,消息:str,标签:list,取消:object)->dict:
        '向客户端发出 elicitation/create，直到它回答或这次调用被取消'
        # 发出 elicitation/create，回答和取消都记在这张等待表上
        if 自身.已停:
            raise 计算机操作协议错误('连接已经关闭')
        if isinstance(取消,事件) and 取消.is_set():
            raise 计算机操作协议错误('征询已取消')
        标识=自身.下一请求号
        自身.下一请求号=自身.下一请求号+1
        完成=事件()
        等待={'完成':完成,'报文':None,'取消':False}
        自身.征询等待[标识]=等待
        自身.写出({
            'jsonrpc':'2.0',
            'id':标识,
            'method':'elicitation/create',
            'params':{
                'mode':'form',
                'message':消息,
                'requestedSchema':{
                    'type':'object',
                    'properties':{
                        'decision':{
                            'type':'string',
                            'title':'决定',
                            'enum':list(标签),
                        },
                    },
                    'required':['decision'],
                },
            },
        })
        # 每 0.2 秒看一次连接或这次调用有没有被取消
        while not 完成.wait(0.2):
            调用取消=自身.当前取消
            已取消调用=调用取消 is not None and 调用取消.is_set()
            外部取消=isinstance(取消,事件) and 取消.is_set()
            if 自身.已停 or 已取消调用 or 外部取消:
                等待['取消']=True
                完成.set()
                break
        # 取消、协议错误和缺结果都是失败；成功只返回 result
        自身.征询等待.pop(标识,None)
        if 等待['取消'] is True and 等待['报文'] is None:
            raise 计算机操作协议错误('征询已取消')
        报文=等待['报文']
        if 报文 is None:
            raise 计算机操作协议错误('征询没有得到回答')
        if 'error' in 报文 and 报文['error'] is not None:
            错误体=报文['error']
            if isinstance(错误体,dict) and 'message' in 错误体:
                raise 计算机操作协议错误(错误体['message'])
            raise 计算机操作协议错误('征询失败')
        if 'result' not in 报文:
            raise 计算机操作协议错误('征询没有得到回答')
        return 报文['result']

    def 是否取消(自身,标识:object)->bool:
        '读线程写入、程序线程读取的取消集合'
        with 自身.取消锁:
            return 标识 in 自身.已取消

    def 取消征询(自身):
        '寿命结束时放开还在等客户端的征询'
        for 等待 in list(自身.征询等待.values()):
            等待['取消']=True
            等待['完成'].set()
        当前=自身.当前取消
        if 当前 is not None:
            当前.set()

    def 交付响应(自身,报文:dict):
        '把客户端对我们请求的回答交给对应的征询'
        if 'id' not in 报文:
            return
        等待=自身.征询等待.get(报文['id'])
        if 等待 is None:
            return
        等待['报文']=报文
        等待['完成'].set()

    def 回复(自身,标识:object,结果:dict):
        '写一条成功的 JSON-RPC 应答'
        自身.写出({'jsonrpc':'2.0','id':标识,'result':结果})

    def 回复错误(自身,标识:object,码:int,消息:str):
        '写一条 JSON-RPC 错误。执行器没能落定的调用走这里，而不是 isError'
        自身.写出({
            'jsonrpc':'2.0',
            'id':标识,
            'error':{'code':码,'message':消息},
        })

    def 写出(自身,报文:dict):
        '标准输出只写协议。一行一条，写完就刷出'
        行=json.dumps(报文,ensure_ascii=False,separators=(',',':'))+'\n'
        with 自身.写出锁:
            内部流['stdout'].write(行)
            内部流['stdout'].flush()

def 创建服务器(上下文:上下文,选项:服务器选项)->协议服务器:
    '先创建智能体并挂上默认预设。返回的服务器还没有开始读标准输入'
    标识='cua-mcp-'+str(生成标识())
    def 设置(智能体上下文:上下文,智能体:object):
        '挂上默认预设。不返回提交口，挂载结果没有提交方法'
        上下文.agentPresets.挂载(智能体上下文)
    句柄=上下文.agents.创建({
        'sessionId':标识,
        'meta':{
            'cwd':选项.工作目录,
            'agentPreset':上下文.agentPresets.默认标识,
        },
        'setup':设置,
    })
    智能体=句柄.智能体
    def 属于(候选:object)->bool:
        '只有这一只智能体的提问由本连接回答'
        return 候选 is 智能体
    服务器=协议服务器(上下文,智能体,句柄)
    try:
        服务器.注销=上下文.监听(
            'user-questions/request',
            创建同意应答(选项.同意,属于,服务器))
        def 截图目标(图像:dict)->object:
            '提供方公布了 cuaPrograms 时，投递程序看到的请求版本'
            程序=上下文.获取服务('cuaPrograms')
            if 程序 is None:
                return None
            return 程序.截图请求目标(图像)
        服务器.投递=截图投递(上下文.attachments,截图目标)
    except Exception:
        try:
            if 服务器.注销 is not None:
                服务器.注销()
        finally:
            句柄.拆除()
        raise
    return 服务器
