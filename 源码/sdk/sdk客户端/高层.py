'本文件对应上游 api.ts：在底层客户端之上提供一次运行的区间语义，把文本或内容块路由成提示或原生命令，并收集本轮活动'
from __future__ import annotations
import os,uuid
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from concurrent.futures import Future as 未来
from threading import Lock as 互斥锁
from .客户端 import Harness客户端,是线路对象,查询输入
from .异常 import SDK协议错误,SDK客户端错误
from .类型 import 默认提供方,默认模型,命令回执,运行结果
if 仅类型检查:
    from .客户端 import 通知订阅
    from .类型 import 装备通知

__all__=['DeepSeekHarness','Harness会话','运行活动','校验会话事件','是否收件箱回执','抽出最终回复']
def 通知参数(通知:装备通知)->dict:
    '一条通知的参数；不是线路对象时收成空对象'
    return 通知.参数 if 是线路对象(通知.参数) else {}

def 取可选(配置:dict,配置键:str,缺省:object=None)->object:
    '配置里该键缺席或为 None 时用缺省，其余原样'
    原始值=配置[配置键] if 配置键 in 配置 else None
    return 缺省 if 原始值 is None else 原始值

class DeepSeekHarness:
    '在运行时子进程里跑智能体回合。惰性握手，关闭即终态'
    def __init__(自身,选项:dict|None=None):
        '选项为 dict，字段名沿用上游 DeepSeekHarnessOptions。launch 键是给底层客户端的启动选项'
        配置={} if 选项 is None else 选项
        原始启动=配置['launch'] if 'launch' in 配置 else None
        自身.底层选项=dict(原始启动) if 是线路对象(原始启动) else {}
        进程目录=配置['processCwd'] if 'processCwd' in 配置 else None
        if 进程目录 is not None:
            自身.底层选项['processCwd']=进程目录
        工作目录=配置['cwd'] if 'cwd' in 配置 else 进程目录
        #握手前就绝对化：子进程按本进程目录拉起，线上 cwd 由子进程再解析一次，相对值会被解析两遍
        自身.工作目录=os.path.abspath(工作目录 if 工作目录 is not None else os.getcwd())
        自身.提供方=取可选(配置,'provider',默认提供方)
        自身.模型=取可选(配置,'model',默认模型)
        自身.推理力度=取可选(配置,'reasoningEffort')
        自身.输出上限=取可选(配置,'maxTokens')
        自身.审批请求=取可选(配置,'approvalRequests')
        自身.客户端实例=Harness客户端(自身.底层选项)
        自身.已初始化=False
        自身.握手门=None#进行中的那一次握手，后来者等它
        自身.握手错误=None#上一次握手失败的原因，等出来的调用按它抛出
        自身.锁=互斥锁()
        自身.已关闭=False#终端关闭之后不再换新客户端

    @property
    def 客户端(自身)->Harness客户端:
        '当前拥有运行时子进程的底层客户端。握手失败回收成功后这里会换成新实例'
        return 自身.客户端实例

    def 启动运行时(自身):
        '拉起子进程并只做一次 initialize 握手。并发调用共用同一次握手，失败原因也一并交给这一轮的等待者'
        with 自身.锁:
            if 自身.已初始化:
                return None
            门=自身.握手门
            if 门 is None:
                门=未来()
                自身.握手门=门
                我来跑=True
            else:
                我来跑=False
        if not 我来跑:
            门.result()#等那一次落定
            if not 自身.已初始化:
                raise 自身.握手错误
            return None
        成功=False
        错误=None
        try:
            自身._握手()
            成功=True
        except (SDK客户端错误,OSError) as 捕获:
            错误=捕获
            raise
        finally:
            #握手失败也要放开排队的人，否则后来者会一直等；非本包异常逃出时也要给等待者一个可抛的原因
            错误=错误 if 错误 is not None or 成功 else SDK客户端错误('运行时握手失败')
            with 自身.锁:
                自身.握手门=None
                自身.已初始化=成功
                自身.握手错误=错误
            门.set_result(None)
        return None

    def _握手(自身):
        '一次完整的握手。清理失败时把两段失败都写进消息，调用方需要知道运行时是否真的收掉了'
        参数={'cwd':自身.工作目录,'provider':自身.提供方,'model':自身.模型}
        if 自身.推理力度 is not None:
            参数['reasoningEffort']=自身.推理力度
        if 自身.输出上限 is not None:
            参数['maxTokens']=自身.输出上限
        if 自身.审批请求 is not None:
            参数['approvalRequests']=自身.审批请求
        try:
            自身.客户端实例.初始化(参数)
        except SDK客户端错误 as 错误:
            try:
                自身.客户端实例.关闭()
            except SDK客户端错误 as 回收错误:
                raise SDK客户端错误(f'握手失败：{错误}；回收运行时也失败：{回收错误}') from 错误
            with 自身.锁:
                if not 自身.已关闭:
                    自身.客户端实例=Harness客户端(自身.底层选项)
            raise

    def 打开会话(自身,会话号:str|None=None)->Harness会话:
        '打开一个会话句柄。无线上流量，运行时的会话由第一次提示或目录操作创建'
        return Harness会话(自身,会话号 if 会话号 is not None else 'session-'+uuid.uuid4().hex)

    def 恢复会话(自身,会话号:str,权限模式:object=None)->Harness会话:
        '恢复一个已持久化会话，不排任何输入。配置的主目录里必须有它的历史'
        自身.启动运行时()
        自身.客户端.恢复会话(会话号,权限模式)
        return Harness会话(自身,会话号)

    def 运行提示(自身,输入:object,选项:dict|None=None)->运行结果:
        '在一个新会话或具名会话上跑一条输入，阻塞到本次活动区间结束'
        配置={} if 选项 is None else 选项
        会话号=配置['sessionId'] if 'sessionId' in 配置 else None
        return 自身.打开会话(会话号).运行提示(输入,配置)

    def 关闭(自身):
        '关闭运行时。幂等且终端：关掉的 harness 不再重试失败的握手'
        自身.已关闭=True
        return 自身.客户端实例.关闭()

class Harness会话:
    '一个 SDK 会话：稳定 id 加上所拥有的活动区间'
    def __init__(自身,装备:DeepSeekHarness,标识:str):
        '记下所属与线上会话 id'
        自身.装备=装备#所属 harness
        自身.id=标识#本句柄所跑的会话

    def 取工作目录(自身)->str:
        '读有效工作目录，缺失时由运行时恢复到会话来处'
        自身.装备.启动运行时()
        return 自身.装备.客户端.取工作目录(自身.id)

    def 设工作目录(自身,路径:str)->str:
        '换有效工作目录，不动已在跑的进程；沙盒写边界随它走'
        自身.装备.启动运行时()
        return 自身.装备.客户端.设工作目录(自身.id,路径)

    def 运行提示(自身,输入:object,选项:dict|None=None)->运行结果:
        '排队一条输入并观察到本次区间结束。区间从持久回执起，到本会话下一次空闲或命令完成'
        配置={} if 选项 is None else 选项
        自身.装备.启动运行时()
        客户端=自身.装备.客户端
        观察=配置['onNotification'] if 'onNotification' in 配置 else None
        时区=配置['timeZone'] if 'timeZone' in 配置 else None
        订阅=客户端.订阅会话树(自身.id)
        try:
            回执=查询输入(客户端,自身.id,输入,时区)
            if type(回执) is 命令回执:
                return 自身._等命令(订阅,回执.命令号,观察)
            return 自身._等提示(订阅,回执.消息号,观察)
        finally:
            订阅.关闭()#丢掉队列并放开未完成等待者

    def _等命令(自身,订阅:通知订阅,命令号:str,观察:可调用|None)->运行结果:
        '命令生命周期通知先于命令回包入队，所以完成通知到达后还要把队列里剩下的排空'
        活动=运行活动(自身.id,None,命令号)
        while True:
            通知=订阅.下一条()
            参数=通知参数(通知)
            是完成=通知.方法=='session.query.completed'
            同会话=('sessionId' in 参数) and 参数['sessionId']==自身.id
            if 是完成 and 同会话:
                标识=参数['commandId'] if 'commandId' in 参数 else None
                if not isinstance(标识,str) or 标识=='':
                    raise SDK协议错误('session.query.completed 缺少命令身份')
                if 标识!=命令号:
                    continue
                回复=参数['finalResponse'] if 'finalResponse' in 参数 else None
                结局=参数['finishReason'] if 'finishReason' in 参数 else None
                if not isinstance(回复,str) or not isinstance(结局,str) or 结局=='':
                    raise SDK协议错误('session.query.completed 结果不完整')
                while not 活动.命令已完成:
                    排队通知=订阅.试取下一条()
                    if 排队通知 is None:
                        break
                    活动.记入(排队通知,观察)
                return 活动.结果(回复,结局)
            活动.记入(通知,观察)

    def _等提示(自身,订阅:通知订阅,消息号:str,观察:可调用|None)->运行结果:
        '回执之后本会话的下一次空闲就是区间终点'
        活动=运行活动(自身.id,消息号,None)
        while True:
            通知=订阅.下一条()
            if not 活动.记入(通知,观察):
                continue
            参数=通知参数(通知)
            同会话=('sessionId' in 参数) and 参数['sessionId']==自身.id
            空闲=('status' in 参数) and 参数['status']=='idle'
            if 通知.方法=='session.status' and 同会话 and 空闲:
                return 活动.结果()

class 运行活动:
    '收集一次输入在根会话上的事件与整棵树的通知。回执之前的流量一律丢弃'
    def __init__(自身,会话号:str,消息号:str|None,命令号:str|None):
        '消息号与命令号只给一个，决定认哪条事件为起点'
        自身.会话号=会话号
        自身.消息号=消息号
        自身.命令号=命令号
        自身.已收到=False
        自身.命令已完成=False
        自身.事件列表=[]
        自身.通知列表=[]

    def 记入(自身,通知:装备通知,观察:可调用|None)->bool:
        '只有回执之后的流量计入。返回本次通知是否被收下'
        方法=通知.方法
        if 方法=='session.query.completed':
            return False#它是命令的结算信号，不是会话日志
        参数=通知参数(通知)
        会话号=参数['sessionId'] if 'sessionId' in 参数 else None
        if not 自身.已收到:
            事件=参数['event'] if 'event' in 参数 else None
            if 方法!='session.event' or 会话号!=自身.会话号 or not 自身._匹配回执(事件):
                return False
            自身.已收到=True
        事件=None
        if 方法=='session.event' and 会话号==自身.会话号:
            事件=校验会话事件(参数['event'] if 'event' in 参数 else None)
        自身._记账(事件,通知,观察)
        return True

    def _匹配回执(自身,事件:object)->bool:
        '提示认持久入队回执，命令认 command/run 事件'
        if 自身.消息号 is not None:
            return 是否收件箱回执(事件,自身.消息号)
        if not 是线路对象(事件) or ('type' not in 事件) or 事件['type']!='command/run':
            return False
        数据=事件['data'] if 'data' in 事件 else None
        return 是线路对象(数据) and ('commandId' in 数据) and 数据['commandId']==自身.命令号

    def _记账(自身,事件:dict|None,通知:装备通知,观察:可调用|None):
        '先记命令完成标志，再交给观察者。观察者抛错会中止本次运行，运行时的工作不回滚'
        if 事件 is not None and 事件['type']=='command/done' and 自身.命令号 is not None:
            数据=事件['data'] if 'data' in 事件 else None
            if 是线路对象(数据) and ('commandId' in 数据) and 数据['commandId']==自身.命令号:
                自身.命令已完成=True
        自身.通知列表.append(通知)
        if 观察 is not None:
            观察(通知)
        if 事件 is not None:
            自身.事件列表.append(事件)

    def 结果(自身,回复:str|None=None,结局:str|None=None)->运行结果:
        '命令结算给回复与结局；提示区间取最后一条 turn/end 的结局'
        if 回复 is not None and not 自身.命令已完成:
            raise SDK协议错误('命令完成缺少匹配的生命周期事件')
        if 回复 is None:
            结局=自身._末条回合结局()
            回复=抽出最终回复(自身.事件列表)
        return 运行结果(自身.会话号,回复,结局,tuple(自身.事件列表),tuple(自身.通知列表))

    def _末条回合结局(自身)->str|None:
        '没有回合结束事件时为空，与上游 finishReason 的 null 对应'
        for 事件 in reversed(自身.事件列表):
            if 事件['type']=='turn/end':
                数据=事件['data']
                return 数据['reason']['kind'] if 'reason' in 数据 else None
        return None

def 校验会话事件(原始事件:object)->dict:
    '校验 SDK 读者真正会读的字段，其余变体按信封原样通过。畸形即协议破坏'
    if not 是线路对象(原始事件) or ('type' not in 原始事件) or not isinstance(原始事件['type'],str):
        raise SDK协议错误(f'session.event 没有事件信封：{原始事件}')
    if 原始事件['type']=='assistant/message':
        数据=原始事件['data'] if 'data' in 原始事件 else None
        消息=数据['message'] if 是线路对象(数据) and ('message' in 数据) else None
        内容=消息['content'] if 是线路对象(消息) and ('content' in 消息) else None
        if not isinstance(内容,list):
            raise SDK协议错误(f'assistant/message 事件的 content 畸形：{原始事件}')
        for 内容块 in 内容:
            if not 是线路对象(内容块) or ('type' not in 内容块) or not isinstance(内容块['type'],str):
                raise SDK协议错误(f'assistant/message 事件的 content 畸形：{原始事件}')
    if 原始事件['type']=='turn/end':
        数据=原始事件['data'] if 'data' in 原始事件 else None
        if not 是线路对象(数据):
            raise SDK协议错误(f'turn/end 事件没有 data：{原始事件}')
        _校验回合结局(数据['reason'] if 'reason' in 数据 else None,原始事件)
    return 原始事件

def _校验回合结局(结局:object,信封:object):
    '回合结局必须是带 kind 的信封；中断类还要认得出具体原因'
    if not 是线路对象(结局) or ('kind' not in 结局) or not isinstance(结局['kind'],str):
        raise SDK协议错误(f'turn/end 没有结局信封：{信封}')
    if 结局['kind']!='aborted':
        return
    原因=结局['reason'] if 'reason' in 结局 else None
    if not 是线路对象(原因) or ('kind' not in 原因) or not isinstance(原因['kind'],str):
        raise SDK协议错误(f'turn/end 的中断原因畸形：{信封}')
    种类=原因['kind']
    if 种类=='hook':
        if not isinstance(原因['reason'] if 'reason' in 原因 else None,str):
            raise SDK协议错误(f'turn/end 的钩子中断原因畸形：{信封}')
        return
    if 种类 not in ('user','parent','disposed','legacy'):
        raise SDK协议错误(f'turn/end 的中断种类无法识别：{信封}')

def 是否收件箱回执(原始事件:object,消息号:str)->bool:
    '原始会话事件是否为该消息的持久入队回执'
    if not 是线路对象(原始事件) or ('type' not in 原始事件) or 原始事件['type']!='agent/inbox/spliced':
        return False
    数据=原始事件['data'] if 'data' in 原始事件 else None
    if not 是线路对象(数据):
        return False
    插入=数据['inserted'] if 'inserted' in 数据 else None
    if not isinstance(插入,list):
        return False
    for 消息 in 插入:
        if 是线路对象(消息) and ('id' in 消息) and 消息['id']==消息号:
            return True
    return False

def 抽出最终回复(事件列表:list)->str:
    '区间内最后一条助手消息的文本拼接。文本块以外的块不参与'
    for 事件 in reversed(事件列表):
        if 事件['type']!='assistant/message':
            continue
        数据=事件['data']
        消息=数据['message'] if 是线路对象(数据) and ('message' in 数据) else None
        内容=消息['content'] if 是线路对象(消息) and ('content' in 消息) else None
        if not isinstance(内容,list):
            return ''
        文本列表=[]
        for 内容块 in 内容:
            if 是线路对象(内容块) and ('type' in 内容块) and 内容块['type']=='text':
                文本=内容块['text'] if 'text' in 内容块 else None
                文本列表.append(文本 if isinstance(文本,str) else '')
        return ''.join(文本列表)
    return ''
