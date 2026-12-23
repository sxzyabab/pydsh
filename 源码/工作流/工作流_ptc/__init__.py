'经共享沙箱 Node PTC 执行器的工作流编排'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import copy,os,re,uuid,threading
from dataclasses import dataclass as 数据类
from ..工作流 import 工作流引擎
from ..工作流 import 工作流运行身份,工作流结果信息
from ..工作流 import 工作流脚本解析错误,工作流参数非法,工作流提供方缺失
from ...沙盒.沙盒策略 import 政策解析请求
from . import 宿主,元数据,类型,领域
from .宿主 import ptc工作流运行
from .元数据 import 校验元数据,元数据到宾客
from .类型 import 工作者上限,上限到宾客
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..工作流 import 工作流启动请求,工作流结果,工作流智能体信息,工作流智能体结束信息

__all__=[
    'ptc工作流引擎','ptc工作流配置','校验元数据',
    '工作者上限','上限到宾客',
]

@数据类(frozen=True)
class ptc工作流配置:
    '子提供方，以及一次运行的并发、总数、每批条目和同步超时'
    提供方:str
    最大并发:int
    总数上限:int
    每次最大条目:int
    同步超时毫秒:int

class ptc工作流配置模式:
    '缺省是 spawn、并发按核数、总数 1000、每批 4096、同步 5000 毫秒'
    def 校验数据(自身,数据:dict|None=None)->ptc工作流配置:
        '缺省当空对象。数字必须是整数，并发允许 0'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise TypeError('workflow-ptc：配置必须是对象')
        提供方=数据['provider'] if 'provider' in 数据 and 数据['provider'] is not None else 'spawn'
        并发=数据['maxConcurrentAgents'] if 'maxConcurrentAgents' in 数据 and 数据['maxConcurrentAgents'] is not None else 0
        总数=数据['maxTotalAgents'] if 'maxTotalAgents' in 数据 and 数据['maxTotalAgents'] is not None else 1000
        条目=数据['maxItemsPerCall'] if 'maxItemsPerCall' in 数据 and 数据['maxItemsPerCall'] is not None else 4096
        超时=数据['syncTimeoutMs'] if 'syncTimeoutMs' in 数据 and 数据['syncTimeoutMs'] is not None else 5000
        if type(提供方) is not str or len(提供方)==0 or 提供方!=提供方.strip():
            raise TypeError('workflow-ptc：provider 必须是非空的规范化字符串')
        if type(并发) is bool or type(并发) is not int or 并发<0:
            raise TypeError('workflow-ptc：maxConcurrentAgents 必须是非负整数')
        if type(总数) is bool or type(总数) is not int or 总数<1:
            raise TypeError('workflow-ptc：maxTotalAgents 必须是正整数')
        if type(条目) is bool or type(条目) is not int or 条目<1:
            raise TypeError('workflow-ptc：maxItemsPerCall 必须是正整数')
        if type(超时) is bool or type(超时) is not int or 超时<1:
            raise TypeError('workflow-ptc：syncTimeoutMs 必须是正整数')
        return ptc工作流配置(提供方,并发,总数,条目,超时)

配置=ptc工作流配置模式()

元数据语句=re.compile(r'^\s*export\s+const\s+meta\b',re.ASCII)#Claude Code 风格 meta 头

def 断言正文可解析(正文:str):
    """发布工作流运行前只拦 meta 头。
    不做 JS 语法解析
    """
    if 元数据语句.search(正文) is not None:
        raise 工作流脚本解析错误('工作流的 meta 走请求字段 `meta`，不是脚本：请从正文里去掉 `export const meta = {...}` 语句')

def 解析子提供方(上下文:上下文,已配置:str,覆盖:str|None)->str:
    '解析一次运行的子提供方路由'
    提供方=已配置 if 覆盖 is None else 覆盖
    if len(提供方)==0 or 提供方!=提供方.strip():
        raise 工作流参数非法('workflow 的 subagentProvider 必须是非空的规范化字符串')
    if 上下文.subagents.取提供方(提供方) is None:
        raise 工作流提供方缺失('没有为 "'+提供方+'" 登记子智能体提供方')
    return 提供方

def 解析最大总智能体(请求值:object,天花板:int)->int:
    '相对引擎部署天花板解析一次运行的总子上限'
    if 请求值 is None:
        return 天花板
    if type(请求值) is bool or type(请求值) is not int or 请求值<1:
        raise 工作流参数非法('workflow 的 maxTotalAgents 必须是正整数')
    if 请求值>天花板:
        raise 工作流参数非法('workflow 的 maxTotalAgents '+str(请求值)+' 超过引擎上限 '+str(天花板))
    return 请求值

def 可用并行度()->int:#availableParallelism
    '可用 CPU 并行度，至少 1'
    核=os.cpu_count()
    if 核 is None or 核<1:
        return 1
    return 核

class ptc工作流引擎(工作流引擎):
    'start() 预先校验脚本（元数据 + 宿主侧正文检查）并返回工作流运行。脚本失败写进结果，取结果不因此抛出'
    依赖=['subagents','ptcRuntime','sandboxPolicy','workingDirectory']
    Config=ptc工作流配置模式()

    def __init__(自身,上下文:上下文,配置:ptc工作流配置):
        '加载时拒绝非 TypeScript 的 PTC 提供方'
        super().__init__(上下文)
        if 上下文.ptcRuntime.语言()!='typescript':
            raise RuntimeError('workflow-ptc 需要 Node TypeScript PTC 运行时')
        自身.配置=配置#加载器已经校验过

    def 启动(自身,请求:工作流启动请求)->ptc工作流运行:
        """在沙箱 Node 进程中校验并执行工作流脚本。
        不能开始的请求同步抛工作流错误；一旦返回运行，失败写进结果的停止原因，由取结果交回
        """
        #元数据、正文、提供方和总上限都在返回运行之前抛
        元数据=校验元数据(请求.元数据)
        断言正文可解析(请求.脚本)
        子提供方=解析子提供方(自身.ctx,自身.配置.提供方,请求.子提供方)
        总上限=解析最大总智能体(请求.最大总智能体,自身.配置.总数上限)
        标识=str(uuid.uuid4())
        信息=工作流运行身份(标识,元数据)
        #并发为 0 时按核数收成 1 到 16，再交给宾客
        if 自身.配置.最大并发==0:
            并发=min(16,max(1,可用并行度()-2))
        else:
            并发=自身.配置.最大并发
        上限=工作者上限(并发,总上限,自身.配置.每次最大条目,自身.配置.同步超时毫秒)
        初始化={'meta':元数据到宾客(元数据),'body':请求.脚本,'limits':上限到宾客(上限)}
        if 请求.参数 is not None:
            初始化['args']=copy.deepcopy(请求.参数)
        #观察器把进度收成事件；start 之后另开线程等结束
        运行上下文=自身.ctx#捕获服务，卸载后仍可用
        class 观察器:
            '把执行进度投影成 workflow/* 事件'
            def 阶段(自身,标题:object):
                '发出 workflow/phase'
                引擎.发出工作流事件('workflow/phase',信息,标题)
            def 日志(自身,消息:object):
                '发出 workflow/log'
                引擎.发出工作流事件('workflow/log',信息,消息)
            def 智能体开始(自身,智能体:工作流智能体信息):
                '发出 workflow/agent-start'
                引擎.发出工作流事件('workflow/agent-start',信息,智能体)
            def 智能体结束(自身,智能体:工作流智能体结束信息):
                '发出 workflow/agent-end'
                引擎.发出工作流事件('workflow/agent-end',信息,智能体)
        引擎=自身#观察器闭包用
        运行=ptc工作流运行(
            运行上下文,
            运行上下文.subagents,
            运行上下文.ptcRuntime,
            标识,
            元数据,
            请求.父智能体,
            初始化,
            子提供方,
            运行上下文.sandboxPolicy.解析(政策解析请求(请求.父智能体.session)),
            观察器(),
        )
        自身.发出工作流事件('workflow/start',信息)
        def 发结束(已结算:工作流结果):
            'workflow/end 只带结局，不含脚本返回值'
            自身.发出工作流事件('workflow/end',信息,工作流结果信息(已结算.停止原因,已结算.已启动智能体数,已结算.错误))
        def 等结束():
            '结果写下后发结束。取结果交回工作流结果'
            try:
                发结束(运行.取结果())
            except Exception as 错误:
                自身.ctx.日志.警告('workflow: result rejected: '+str(错误))
        threading.Thread(target=等结束, daemon=True).start()
        return 运行

default=ptc工作流引擎#Cordis 默认导出
