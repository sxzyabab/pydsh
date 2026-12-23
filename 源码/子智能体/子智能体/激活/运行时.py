from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from ....依赖.cordis import 服务
from ....工具.时间 import 规范化客户端时区#浏览器时区
from ....内核.作用域 import 作用域载体
from ....内核.工具 import 模式校验工具
from ....类型化远程调用.协议 import 远程错误 as 线远程错误
from ..异常 import (
    子智能体配置非法,子智能体能力不足,子智能体无权,子智能体提供方重复,
    子智能体无提供方,子智能体续跑不可用,子智能体描述符错误,
)
from ..派生.深度 import 委托深度工具
from .生命周期 import 生命周期发出器, 激活观察者
from .管理器 import 激活宿主,子智能体管理器
from ..控制面.内部 import 投递子智能体提示键
from ..控制面.列举子体 import 列举子体,列举后代
from ..控制面.投影 import 子智能体计时投影定义,子智能体身份投影定义#sessionProjections 单元
from ..描述符.名录 import 子智能体名录投影定义
from ..描述符.归档准入 import 安装子智能体归档准入
from ..控制面.控制 import 校验控制请求,拒绝提示
from ..类型.类型 import 子智能体激活规格
from ..类型.控制类型 import 子智能体提示请求,子智能体提示回执
from ..类型.类型 import 子智能体启动请求,可续运行创建请求,子智能体激活回执
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=(
    '子智能体运行时',
)

class 提供方能力工具:
    '按方法存在与否判断提供方广告了哪些入口'
    @staticmethod
    def 有启动(提供方:object)->bool:
        '提供方是否实现外部启动'
        return callable(getattr(提供方,'启动',None))

    @staticmethod
    def 有准备可续运行(提供方:object)->bool:
        '提供方是否实现本地准备可续运行'
        return callable(getattr(提供方,'准备可续运行',None))

class 子智能体运行时(服务):
    '具名提供方注册表。每次子执行都经激活管理器建立'
    配置模式={'maxDepth':1,'maxActiveSubagents':8}

    def __init__(自身,ctx:上下文,配置:dict|None=None):
        '用 Cordis 上下文安装子智能体服务。配置可含 maxDepth 与 maxActiveSubagents'
        super().__init__(ctx,'subagents')
        #缺省深度与活子上限先落进配置
        配置={} if 配置 is None else dict(配置)
        if 'maxDepth' not in 配置:
            配置['maxDepth']=1
        if 'maxActiveSubagents' not in 配置:
            配置['maxActiveSubagents']=8
        上限=配置['maxActiveSubagents']
        if isinstance(上限,bool) or not isinstance(上限,int) or 上限<1:
            raise 子智能体配置非法('maxActiveSubagents 必须是大于等于 1 的整数')
        委托深度工具.断言子智能体最大深度(配置['maxDepth'])
        自身._配置=配置
        自身._提供方表={}
        自身._续运行=None
        #agents 注入后再挂生命周期与管理器
        def 获取委托父载体(父智能体:object)->作用域载体:
            '按委托父解析作用域载体'
            return 作用域载体.为目标构建(自身,父智能体)
        自身._发出生命周期=生命周期发出器(自身.ctx,获取委托父载体)
        def 挂管理器(子上下文:上下文):
            'agents 可用时挂激活管理器；纤维拆除只解绑本实例'
            def 启动外部宿主(提供方名:str,请求:子智能体启动请求)->object:
                '外部提供方启动'
                return 自身._期望提供方(提供方名).启动(请求)
            def 准备可续运行宿主(提供方名:str,请求:可续运行创建请求)->object:
                '本地提供方分离创建'
                return 自身._准备可续运行(提供方名,请求)
            def 观察激活宿主(提供方:str,子标识:str,父智能体:object)->激活观察者:
                '驻留纪元观察'
                return 自身._观察激活(提供方,子标识,父智能体)
            def 最大活跃()->int:
                '读活子上限'
                return 自身._配置['maxActiveSubagents']
            管理器=子智能体管理器(子上下文,激活宿主(
                启动外部宿主,准备可续运行宿主,观察激活宿主,
            ),最大活跃)
            自身._续运行=管理器
            def 解绑工厂()->可调用:
                '返回仅解绑本实例的 disposer'
                def 解绑():
                    '仍是本实例才清空槽'
                    if 自身._续运行 is 管理器:
                        自身._续运行=None
                return 解绑
            子上下文.副作用(解绑工厂,'subagents.managerBinding()')
        ctx.依赖启动(['agents'],挂管理器)
        #投影和归档准入等各自的依赖
        def 挂投影(投影上下文:上下文):
            '登记目录、计时与身份三个投影单元'
            投影上下文.sessionProjections.登记(子智能体名录投影定义)
            投影上下文.sessionProjections.登记(子智能体计时投影定义)
            投影上下文.sessionProjections.登记(子智能体身份投影定义)
        ctx.依赖启动(['sessionProjections'],挂投影)
        def 挂归档(智能体上下文:上下文):
            '归档准入知道哪些活子从一条会话派生'
            安装子智能体归档准入(智能体上下文)
        ctx.依赖启动(['agents'],挂归档)

    def 解析最大深度(自身,已配置:object=None)->int|None:
        '按当前配置解析委托工具的深度策略'
        if 已配置=='provider-managed':
            return None
        if 已配置 is not None:
            return 已配置
        深度=自身._配置['maxDepth']
        委托深度工具.断言子智能体最大深度(深度)
        return 深度

    def 启动激活(自身,规格:子智能体激活规格)->子智能体激活回执:
        '建立一次受管理的本地或外部子执行。规格是激活规格对象'
        激活规格=规格
        提供方=自身._期望提供方(激活规格.提供方)
        if 激活规格.子标识 is not None and not 提供方能力工具.有准备可续运行(提供方):
            raise 子智能体能力不足('预留子体 id 需要本地后端')
        请求=激活规格.请求
        委托深度工具.断言子智能体最大深度(请求.最大深度)
        自身._断言能力(提供方,请求)
        管理器=自身._要求续运行()
        智能体表=自身.ctx.获取服务('agents',False)
        父智能体=请求.父智能体
        if 智能体表 is None or 智能体表.获取(父智能体.id) is not 父智能体:
            raise 子智能体无权('创建子智能体需要那个仍在活动的精确父智能体')
        if 请求.输出模式 is not None:
            模式校验工具.断言对象根(请求.输出模式)
        if 提供方能力工具.有准备可续运行(提供方):
            return 管理器.启动本地(激活规格)
        return 管理器.启动外部(激活规格)

    def 等待子体(自身,父智能体:object)->bool:
        '加入进行中的后代，不取消它们。没有管理器时为 False'
        if 自身._续运行 is None:
            return False
        return 自身._续运行.等待子体(父智能体)

    def 发送消息(自身,发送方:object,目标标识:str,内容:object,选项:dict)->object:
        '把模型撰写的消息转到发送方的直接父或直接可续运行子'
        return 自身._要求续运行().发送消息(发送方,目标标识,内容,选项)

    def 排空可续运行子体(自身,父智能体:object,子标识列表:list):
        '释放一个精确活父之下选中的驻留直接子'
        管理器=自身._续运行
        if 管理器 is None:
            return
        return 管理器.排空子体(父智能体,子标识列表)

    def 投递提示(自身,父智能体:object,子标识:str,内容:object,来源:dict,投递:str)->str:
        '把一条宿主协议消息投到直接可续运行子'
        if 投递=='steer':
            return 自身._要求续运行().转向提示(父智能体,子标识,内容,来源)
        return 自身._要求续运行().排队提示(父智能体,子标识,内容,来源)

    def 提示(自身,请求:dict,信号:object)->dict:
        '经精确活直接父向可续运行子投递一条浏览器撰写的消息，返回 messageId。失败由拒绝提示译成线远程错误。参数校验失败仍同步抛出'
        #先校验载荷，再确认父会话仍是精确活智能体
        校验控制请求('subagent.prompt',请求)
        提示请求=子智能体提示请求.从原始(请求)
        父会话标识=提示请求.父会话标识
        子会话标识=提示请求.子会话标识
        客户端时区=提示请求.客户端时区
        投递=提示请求.投递
        规范时区=None if 客户端时区 is None else 规范化客户端时区(客户端时区)
        if 客户端时区 is not None and 规范时区 is None:
            raise 线远程错误(
                'subagent/invalid-time-zone',
                'clientTimeZone 必须是 UTC 或合法的 IANA 区域/地点名',
                {},
            )
        智能体表=自身.ctx.获取服务('agents',False)
        父智能体=None if 智能体表 is None else 智能体表.获取(父会话标识)
        if 父智能体 is None:
            raise 线远程错误(
                'subagent/parent-unavailable',
                'parent session "'+str(父会话标识)+'" is not live',
                {},
            )
        来源={'kind':'user','rpcId':提示请求.请求标识}
        if 规范时区 is not None:
            来源['clientTimeZone']=规范时区
        #纯文本原样投递；含附件时先经附件存储准入
        try:
            内容块=提示请求.内容
            if all(文本块['type']=='text' for 文本块 in 内容块):
                内容=[{'type':'text','text':文本块['text']} for 文本块 in 内容块]
            else:
                附件存储=自身.ctx.获取服务('attachments',False)
                if 附件存储 is None:
                    raise 子智能体描述符错误('子智能体图片提示需要附件存储')
                内容=附件存储.准入提示内容(内容块)
            消息标识=自身.投递提示(父智能体,子会话标识,内容,来源,投递)
        except Exception as 错误:
            拒绝提示(错误,信号)
        return 子智能体提示回执(消息标识).转字典()

    def 排空可续运行后代(自身,父列表:list):
        '关闭精确活父之下的准入，停掉可见后代 Activation，全部拆除后返回'
        管理器=自身._续运行
        if 管理器 is None:
            return
        return 管理器.排空后代(父列表)

    def 列出子体(自身,父会话标识:str,信号:object=None)->list:
        '枚举父的直接有会话子智能体，不加载或恢复 Agent'
        return 列举子体(自身.ctx,父会话标识,信号)

    def 列出后代(自身,根会话标识:str,信号:object=None)->list:
        '从一份活优先语料以稳定前序枚举根的完整有会话子智能体树'
        return 列举后代(自身.ctx,根会话标识,信号)

    def 登记提供方(自身,提供方:object)->object:
        '按名登记一个提供方。没有启动也没有准备可续运行的提供方在登记前拒绝'
        提供方名=提供方.名称
        if not 提供方能力工具.有启动(提供方) and not 提供方能力工具.有准备可续运行(提供方):
            raise 子智能体能力不足(
                'subagent provider "'+str(提供方名)+'" must implement 启动 or 准备可续运行',
            )
        def 效果()->可调用:
            '登记并返回拆除器；重复名大声失败'
            if 提供方名 in 自身._提供方表:
                raise 子智能体提供方重复('a subagent provider named "'+提供方名+'" is already registered')
            自身._提供方表[提供方名]=提供方
            def 回滚():
                '移出注册表并发布 provider-removed'
                自身._提供方表.pop(提供方名,None)
                自身._发出生命周期.发出('subagent/provider-removed',提供方名)
            自身.ctx.广播('subagent/provider-added',提供方)
            return 回滚
        return 自身.ctx.副作用(效果,'subagents.registerProvider()')

    def 取提供方(自身,提供方名:str)->object|None:
        '按名查找提供方。缺席时为 None'
        return 自身._提供方表.get(提供方名)

    def 列出(自身)->list:
        '按插入顺序列出已登记提供方名'
        return list(自身._提供方表.keys())

    def _准备可续运行(自身,提供方名:str,请求:可续运行创建请求)->object:
        '解析一个提供方的分离可续运行创建贡献'
        return 自身._期望提供方(提供方名).准备可续运行(请求)

    def _期望提供方(自身,提供方名:str)->object:
        '查找供派发用的提供方，否则大声失败'
        if 提供方名 not in 自身._提供方表:
            raise 子智能体无提供方('没有为 "'+提供方名+'" 注册子智能体提供方')
        return 自身._提供方表[提供方名]

    def _要求续运行(自身)->子智能体管理器:
        '解析激活管理器，否则大声失败'
        if 自身._续运行 is None:
            raise 子智能体续跑不可用('可续跑子智能体需要智能体服务')
        return 自身._续运行

    def _观察激活(自身,提供方:str,子标识:str,父智能体:object)->激活观察者:
        '为一次激活的驻留纪元建造生命周期观察者'
        return 激活观察者.新建(自身._发出生命周期,提供方,子标识,父智能体)

    def _断言能力(自身,提供方:object,请求:子智能体启动请求):
        '拒绝提供方缺少的第一个被请求能力'
        能力=提供方.能力
        提供方名=提供方.名称
        需要=[
            (请求.智能体选项 is not None,能力.智能体选项,'agentOptions'),
            (请求.输出模式 is not None,能力.输出模式,'outputSchema'),
            (请求.最大深度 is not None,能力.深度上限,'depthLimit'),
            (请求.工具过滤 is not None,能力.工具过滤,'toolFilter'),
            (请求.人设 is not None,能力.人设,'persona'),
        ]
        for 是否需要,已有,能力名 in 需要:
            if 是否需要 and 已有 is not True:
                raise 子智能体能力不足(
                    '子智能体提供方 "'+提供方名+'" 不支持 "'+能力名+'" 能力',
                )

子智能体运行时.依赖=['workingDirectory']
子智能体运行时.可选依赖=['agents','attachments']#注册表与附件存储都按名找，缺了各自降级
setattr(子智能体运行时,投递子智能体提示键,子智能体运行时.投递提示)#宿主投递槽，不进 __all__
default=子智能体运行时
