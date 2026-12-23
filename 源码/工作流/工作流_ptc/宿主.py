'经共享沙箱 PTC 执行器的工作流子归属与进度'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import threading
from dataclasses import dataclass as 数据类
from urllib.parse import quote as 百分号编码
from ...基础设施.通用工具 import 紧凑json编码
from ...内核.会话 import 会话标识
from ...内核.工具 import 模式校验工具
from ...工具.值 import 快照json值
from ...ptc运行时.ptc运行时 import 运行请求,绑定命名空间

from ..工作流 import 工作流结果,工作流智能体信息,工作流智能体结束信息
from .宾客源码 import 工作流宾客源码
from .领域 import 渲染抛出
from ...子智能体.子智能体 import 子智能体启动请求,子智能体激活规格
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..工作流 import 工作流元数据
__all__=['ptc工作流运行']

@数据类(frozen=True)
class 子启动:
    '宾客 agent() 校验之后、交给子智能体缝之前'
    提示词:str
    模式:object=None
    提供方:str=None
    模型:str=None

@数据类(eq=False)
class 活动子:
    '一次已发布的子。运行是子智能体缝交回的句柄'
    调用标识:int
    运行:object
    拆除:object=None

@数据类(frozen=True)
class 进度事件:
    '校验后的一条进度。智能体类的正文是身份对象，其余是字符串'
    种类:str
    正文:object

宾客网址='data:text/javascript,'+百分号编码(工作流宾客源码,safe="-_.!~*'()")
程序=('const { runWorkflowGuest } = await import('
    +紧凑json编码(宾客网址)
    +'); return await runWorkflowGuest(workflowHost);')

def 对象(绑定值:object)->dict:
    '绑定参数必须是非数组对象'
    if 绑定值 is None or type(绑定值) is not dict:
        raise RuntimeError('工作流绑定必须是对象')
    return 绑定值

def 文本(绑定值:object,名称:str)->str:
    '字段必须是字符串'
    if type(绑定值) is not str:
        raise RuntimeError('工作流的 '+名称+' 必须是字符串')
    return 绑定值

def json值(绑定值:object)->object:
    '快照为无损 JSON，否则拒绝'
    try:
        return 快照json值(绑定值)
    except ValueError:
        raise RuntimeError('工作流绑定的值必须是无损 JSON') from None

def 子请求(绑定值:object)->子启动:
    '从绑定参数抽出子启动请求'
    请求=对象(绑定值)
    提示词=文本(请求['prompt'] if 'prompt' in 请求 else None,'prompt')
    提供方=文本(请求['provider'],'provider') if 'provider' in 请求 and 请求['provider'] is not None else None
    模型=文本(请求['model'],'model') if 'model' in 请求 and 请求['model'] is not None else None
    模式=None
    if 'schema' in 请求 and 请求['schema'] is not None:
        候选=对象(请求['schema'])
        模式校验工具.断言对象根(候选)
        模式=候选
    return 子启动(提示词,模式,提供方,模型)

def 智能体信息(绑定值:object)->工作流智能体信息:
    '从绑定参数抽出智能体身份'
    信息=对象(绑定值)
    序号=信息['seq'] if 'seq' in 信息 else None
    if type(序号) is bool or type(序号) is not int or 序号<1:
        raise RuntimeError('工作流智能体序号必须是正整数')
    阶段=None
    if 'phase' in 信息 and 信息['phase'] is not None:
        阶段=文本(信息['phase'],'agent phase')
    return 工作流智能体信息(
        序号,
        文本(信息['label'] if 'label' in 信息 else None,'agent label'),
        会话标识(文本(信息['childId'] if 'childId' in 信息 else None,'child id')),
        阶段,
    )

def 进度(绑定值:object)->进度事件:
    '校验一条进度事件'
    事件=对象(绑定值)
    种类=事件['type'] if 'type' in 事件 else None
    if 种类=='phase':
        return 进度事件('phase',文本(事件['title'] if 'title' in 事件 else None,'phase'))
    if 种类=='log':
        return 进度事件('log',文本(事件['message'] if 'message' in 事件 else None,'log'))
    if 种类=='agent-start':
        return 进度事件('agent-start',智能体信息(事件['info'] if 'info' in 事件 else None))
    if 种类=='agent-end':
        信息=对象(事件['info'] if 'info' in 事件 else None)
        结局=信息['outcome'] if 'outcome' in 信息 else None
        if 结局 not in ('completed','failed','cancelled'):
            raise RuntimeError('无效的工作流智能体结局')
        身份=智能体信息(信息)
        return 进度事件('agent-end',工作流智能体结束信息(身份.序号,身份.标签,身份.子标识,结局,身份.阶段))
    raise RuntimeError('无效的工作流进度事件')

def 进度批(绑定值:object)->list:
    '校验一批进度事件'
    if type(绑定值) is not list:
        raise RuntimeError('工作流进度必须是事件数组')
    return [进度(进度项) for 进度项 in 绑定值]

def 工作流结果值(绑定值:object)->工作流结果:
    '校验 PTC 完成值为工作流结果'
    结果=对象(绑定值)
    原因=结果['stopReason'] if 'stopReason' in 结果 else None
    if 原因 not in ('completed','error','cancelled'):
        raise RuntimeError('无效的工作流停止原因')
    计数=结果['agentsStarted'] if 'agentsStarted' in 结果 else None
    if type(计数) is bool or type(计数) is not int or 计数<0:
        raise RuntimeError('无效的工作流智能体数量')
    if 'value' not in 结果:
        raise RuntimeError('工作流结果缺少值')
    错误=None
    if 'error' in 结果 and 结果['error'] is not None:
        错误=文本(结果['error'],'error')
    return 工作流结果(结果['value'],原因,计数,错误)

class ptc工作流运行:
    '写下结果前等子启动和拆除。取结果阻塞到脚本那一次'
    def __init__(自身,上下文:上下文,子智能体:object,运行时:object,标识:str,元数据:工作流元数据,父:object,初始化:dict,提供方:str,政策:object,观察器:object):
        '记下捕获的服务句柄，并在后台跑程序'
        自身.ctx=上下文
        自身._子智能体=子智能体
        自身._运行时=运行时
        自身.id=标识
        自身.meta=元数据
        自身._父=父
        自身._初始化=初始化
        自身._提供方=提供方
        自身._政策=政策
        自身._观察器=观察器
        自身._当前目录=上下文.workingDirectory.确保目录(父)
        自身._子表={}
        自身._活智能体={}
        自身._已启动=0
        自身.结果=None#落定前没有结局
        自身.结果门=threading.Event()#脚本线程写下后放开
        def 开跑():
            '跑程序。清理结束后写下结果'
            try:
                自身._跑程序()
            except BaseException as 错误:
                自身._写下结果(工作流结果(None,'error',自身._已启动,渲染抛出(错误)))#跑程序没写下时补一次失败
        threading.Thread(target=开跑, daemon=True).start()

    def _写下结果(自身,结果:工作流结果):
        '脚本结局只写一次，然后放开所有等待方'
        if 自身.结果门.is_set():
            return
        自身.结果=结果#先放值再放开
        自身.结果门.set()

    def 取结果(自身,超时:object=None)->工作流结果|None:
        '阻塞到脚本写下结果，然后返回它。超时则抛出'
        落到=自身.结果门.wait(超时)
        if 落到 is False:
            raise TimeoutError('工作流结果超时')
        return 自身.结果

    def 销毁(自身):
        '等到脚本和子运行停干净。重复调用也等到同一次落定'
        自身.取结果()#子清理在写下结果之前已经做完
        return None#没有可链式的拆除对象

    def _绑定(自身)->dict:
        'PTC 绑定函数。调用线程里直接跑完，失败抛出，成功返回 JSON'
        def 开始(输入:object)->object:
            '返回初始化 JSON'
            return json值(自身._初始化)
        def 启动子(子启动值:object)->dict:
            '启动一个子并返回子引用'
            return 自身._启动子(子请求(子启动值))
        def 子结果绑定(子句柄值:object)->object:
            '等一个子的结果'
            return 自身._子结果(自身._子(子句柄值))
        def 拆除子绑定(子句柄值:object):
            '拆除一个子。拆除结束才返回'
            自身._拆除子(自身._子(子句柄值))
            return None
        def 进度绑定(进度批次:object):
            '分派一批进度'
            for 进度项 in 进度批(进度批次):
                自身._当进度(进度项)
            return None
        return {'begin':开始,'startChild':启动子,'childResult':子结果绑定,'disposeChild':拆除子绑定,'progress':进度绑定}

    def _子(自身,子句柄值:object)->活动子:
        '按 callId 取活动子记录'
        请求=对象(子句柄值)
        调用标识=请求['callId'] if 'callId' in 请求 else None
        if type(调用标识) is bool or type(调用标识) is not int:
            raise RuntimeError('工作流子调用 id 必须是整数')
        if 调用标识 not in 自身._子表:
            raise RuntimeError('工作流子调用不在活动中')
        return 自身._子表[调用标识]

    def _启动子(自身,请求:子启动)->dict:
        '经配置提供方启动一个子。调用线程里阻塞到激活完成'
        自身._已启动+=1
        调用标识=自身._已启动
        选项=None
        if 请求.提供方 is not None or 请求.模型 is not None:
            选项={}
            if 请求.提供方 is not None:
                选项['provider']=请求.提供方
            if 请求.模型 is not None:
                选项['model']=请求.模型
        跑=自身._子智能体.启动激活(子智能体激活规格(
            自身._提供方,
            自身.meta.名称+' child '+str(调用标识),
            子智能体启动请求(
                ({'type':'text','text':请求.提示词},),自身._父,自身._当前目录,
                智能体选项=选项,输出模式=请求.模式,
            ),
            'caller',
        ))
        记录=活动子(调用标识,跑)
        自身._子表[调用标识]=记录
        return {'callId':调用标识,'childId':跑.子标识}

    def _子结果(自身,记录:活动子)->object:
        '返回子终态 JSON。结果门闩由子线程写下，这里阻塞到它放开'
        门闩=记录.运行.结果
        结果=门闩.result()
        投影={'output':list(结果.输出),'stopReason':结果.停止原因}
        if 结果.结构化 is not None:
            投影['structured']=结果.结构化
        return json值(投影)

    def _拆除子(自身,记录:活动子):
        '同一条子的拆除只跑一次。调用方等到拆除结束'
        if 记录.拆除 is not None:
            记录.拆除.wait()
            return
        完成=threading.Event()
        记录.拆除=完成#后来的调用方等这一次
        try:
            记录.运行.拆除()
        except BaseException as 错误:
            自身.ctx.日志.警告('workflow-ptc：子项拆除失败：'+渲染抛出(错误))#失败只记日志
        自身._子表.pop(记录.调用标识,None)
        完成.set()

    def _当进度(自身,事件:进度事件):
        '把一条进度交给观察器'
        种类=事件.种类
        if 种类=='phase':
            自身._观察器.阶段(事件.正文)
            return
        if 种类=='log':
            自身._观察器.日志(事件.正文)
            return
        if 种类=='agent-start':
            自身._活智能体[事件.正文.序号]=事件.正文
            自身._观察器.智能体开始(事件.正文)
            return
        if 种类=='agent-end':
            自身._结束智能体(事件.正文)
            return
        raise ValueError('工作流进度事件类型不认识：'+repr(事件))

    def _结束智能体(自身,信息:工作流智能体结束信息):
        '成对结束。重复则忽略'
        if 信息.序号 not in 自身._活智能体:
            return
        del 自身._活智能体[信息.序号]
        自身._观察器.智能体结束(信息)

    def _跑程序(自身):
        '跑 PTC 程序。脚本返回后等还在跑的子结束，再写下结果'
        结果值=None
        try:
            规格=自身._运行时.解析执行(运行请求(
                程序,
                (绑定命名空间('workflowHost',tuple(自身._绑定().items())),),
                自身._当前目录,None,自身._政策,
            ))
            运行结局=自身._运行时.运行程序(规格)
            if 运行结局.错误 is not None:
                结果值=工作流结果(None,'error',自身._已启动,'workflow execution failed ('+运行结局.错误.种类+'): '+运行结局.错误.消息)
            else:
                结果值=工作流结果值(运行结局.值)
        except BaseException as 错误:
            结果值=工作流结果(None,'error',自身._已启动,渲染抛出(错误))
        finally:
            try:#先等子跑完，再放开等结果的人
                for 记录 in list(自身._子表.values()):
                    记录.运行.结果.result()
                    自身._拆除子(记录)#结束后再收，不在中途拆
                自身._子表.clear()
                for 信息 in list(自身._活智能体.values()):
                    自身._结束智能体(工作流智能体结束信息(信息.序号,信息.标签,信息.子标识,'cancelled',信息.阶段))
            finally:#清理出错也要写下，避免取结果一直等
                自身._写下结果(结果值)
