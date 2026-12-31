'在线 Agent 注册表：条目、工厂槽、发起方执行上下文与生命周期'
from __future__ import annotations
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from contextvars import ContextVar
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 服务
lazy from ...依赖.cordis import 纤程状态
lazy from ...依赖.工具 import 获取内部数据,套上调用方上下文
lazy from ..作用域 import 作用域载体
lazy from .状态词 import 启动
lazy from .归档准入 import 归档准入工具
lazy from .模型选择 import 模型选择工具
lazy from .异常 import 智能体错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=(
    '无工厂诊断','无发起方诊断','发起方已拆除诊断',
    '发起运行','智能体注册表',
)

无工厂诊断='没有登记智能体工厂（请加载 agent-loop 插件）'#插件名不译
无发起方诊断='没有正在活动的发起智能体'
发起方已拆除诊断='智能体发起方作用域已拆除'

发起方=ContextVar('智能体发起方',default=None)
发起运行链=ContextVar('智能体发起运行',default=None)

@数据类(eq=False)
class 智能体条目:
    '一个精确注册表条目的全部可变生命周期状态'
    身份:object#会话 id
    智能体:object
    所有者:object
    载体:object
    已宣布:bool=False
    正在宣布:bool=False
    请求脱离:bool=False

@数据类(frozen=True)
class 工厂槽:
    '已登记的创建工厂。槽里只有这一份目标'
    目标:object

@数据类(frozen=True)
class 智能体事件载荷:
    'agent/created 与 agent/disposed 的载荷。来源或信号缺席时组回的字典不含对应键'
    智能体:object
    来源:object=None
    写来源:bool=False
    信号:object=None
    写信号:bool=False

    def 转字典(自身)->dict:
        '交给事件总线前按原键组回'
        结果={'agent':自身.智能体}
        if 自身.写来源:
            结果['source']=自身.来源
        if 自身.写信号:
            结果['signal']=自身.信号
        return 结果

@数据类(eq=False)
class 发起运行:
    '一个被跟踪的边界外加其继承嵌套链'
    父运行:object
    活动:bool=True

class 智能体注册表(服务):
    '跟踪在线 Agent，并携带发起方。投影出现后登记模型选择'
    def __init__(自身,ctx:上下文):
        '登记 agents 服务、Typert 查找与发起方生命周期'
        super().__init__(ctx,'agents')
        自身.存储={}
        自身.工厂=None
        自身.发起状态='active'
        自身.活动发起运行=0
        自身._计数锁=threading.Lock()
        def 状态监听(纤程对象:object,*剩余:object):
            '本服务生命周期祖先正在卸载则关闭新发起边界'
            if 纤程对象.状态==纤程状态.卸载中 and 自身.有生命周期祖先(纤程对象):
                自身.关闭发起方()
        ctx.监听('internal/status',状态监听)
        def 发起方生命周期():
            '先拆除发起方，再拒绝新边界'
            yield 自身.拆除发起方
            def 关闭():
                '再拒绝新边界'
                自身.关闭发起方()
            yield 关闭
        ctx.副作用(发起方生命周期,'agents.initiatorLifecycle()')
        def 查找(会话身份:object)->object:
            '按会话标识取在线智能体'
            return 自身.获取(会话身份)
        归档准入工具.安装回合归档准入(ctx,查找)
        def 挂模型选择投影(投影上下文:上下文,*位置参数:object):
            '会话投影出现后登记模型选择列。界面只读这一列'
            模型选择工具.安装模型选择投影(投影上下文)
        ctx.依赖启动(['sessionProjections'],挂模型选择投影)#有投影注册表才挂
    def 当前发起方(自身)->object|None:
        '读继承的执行上下文所发起的 Agent'
        自身.断言发起方可读()
        return 发起方.get()
    def 要求发起方(自身)->object:
        '读发起 Agent，没有活动发起边界时失败'
        智能体=自身.当前发起方()
        if 智能体 is None:
            raise 智能体错误(无发起方诊断)
        return 智能体
    def 带发起方(自身,智能体:object,操作:可调用)->object:
        '以一个精确 Agent 作为其进程本地发起方运行一项操作'
        return 自身.带着发起方执行(智能体,操作)
    def 无发起方(自身,操作:可调用)->object:
        '在隐藏任何继承发起 Agent 的边界内运行一项操作'
        return 自身.带着发起方执行(None,操作)
    def 设工厂(自身,工厂:object)->object:
        '登记 Agent 创建工厂；已有工厂则抛错'
        def 设工厂体():
            '挂上 effect 并在拆除时清空槽'
            if 自身.工厂 is not None:
                raise 智能体错误('已经登记过智能体工厂')
            自身.工厂=工厂槽(工厂)
            def 清空():
                '拆除时清空'
                自身.工厂=None
            return 清空
        return 自身.ctx.副作用(设工厂体,'agents.setFactory()')
    def 要求工厂(自身)->工厂槽:
        '返回活动创建工厂'
        if 自身.工厂 is None:
            raise 智能体错误(无工厂诊断)
        return 自身.工厂
    def 创建(自身,选项:object)->object:
        '经已登记工厂创建并发表新 Agent'
        所有者上下文=自身.ctx
        目标=自身.要求工厂().目标
        接收器=套上调用方上下文(所有者上下文,目标)
        方法=目标.创建智能体
        函数=getattr(方法,'__func__',方法)#副作用要绑到调用方，取未绑定函数
        return 函数(接收器,所有者上下文,选项)
    def 恢复(自身,选项:object)->object:
        '经已登记工厂加载已持久化会话并在其上恢复 Agent'
        所有者上下文=自身.ctx
        目标=自身.要求工厂().目标
        接收器=套上调用方上下文(所有者上下文,目标)
        方法=目标.恢复
        函数=getattr(方法,'__func__',方法)
        return 函数(接收器,所有者上下文,选项)
    def 登记(自身,智能体:object)->object:
        '登记一个在线 Agent。同 id 已登记则抛'
        def 登记体():
            '先进入再宣布'
            yield 自身.进入(智能体,None)#register 这条路径没有父，是运行时根
            自身.宣布(智能体,启动)
        return 自身.ctx.副作用(登记体,'agents.register()')
    def 进入(自身,智能体:object,所有者:object)->可调用:
        '插入已构造 Agent 但不宣布它'
        身份=智能体.id
        if 身份!=智能体.session.id:
            raise 智能体错误(f'智能体标识 "{身份}" 与会话标识 "{智能体.session.id}" 不一致')
        载体=作用域载体.为目标构建(智能体,智能体)#以自身为键
        if 身份 in 自身.存储:
            raise 智能体错误(f'智能体 "{身份}" 已经登记')
        条目=智能体条目(身份,智能体,所有者,载体)
        自身.存储[身份]=条目
        仍有效=True
        def 脱离():
            '幂等脱离'
            nonlocal 仍有效
            if not 仍有效:
                return
            仍有效=False
            if 条目.正在宣布:
                条目.请求脱离=True#宣布中不能拆，等宣布结束
                return
            自身.脱离已进入(条目)
        return 脱离
    def 脱离已进入(自身,条目:智能体条目):
        '移除一个精确已进入 Agent，并在已宣布时发出其配对拆除'
        条目.请求脱离=False
        if 自身.存储.get(条目.身份) is not 条目:
            return
        del 自身.存储[条目.身份]
        if not 条目.已宣布:
            return
        自身.发出已拆除(条目)
    def 发出已拆除(自身,条目:智能体条目):
        '经条目的稳定载体发出配对拆除边'
        参数=[条目.载体,'agent/disposed',智能体事件载荷(条目.智能体).转字典()]
        事件总线=获取内部数据(自身.ctx,'属性链')['事件']#不经壳，直接走事件总线
        for 回调 in 获取内部数据(事件总线,'解析监听器')(事件总线,'emit',参数):
            try:
                回调(*参数)
            except Exception as 错误:
                自身.ctx.日志.警告(f'智能体 "{条目.身份}": agent/disposed 监听器抛错：{错误}')
    def 宣布(自身,智能体:object,来源:object,信号:object=None):
        '宣布先前用进入插入的 Agent。监听器失败否决发表'
        条目=自身.存储.get(智能体.id)
        if 条目 is None or 条目.智能体 is not 智能体:
            raise 智能体错误(f'智能体 "{智能体.id}" 不在此注册表的在线实例里')
        if 条目.已宣布 or 条目.正在宣布:
            raise 智能体错误(f'智能体 "{条目.身份}" 已经宣布过')
        条目.正在宣布=True
        条目.已宣布=True
        载荷=智能体事件载荷(
            条目.智能体,来源,True,信号,信号 is not None,
        )#仅创建路径会带信号
        参数=[条目.载体,'agent/created',载荷.转字典()]
        try:
            事件总线=获取内部数据(自身.ctx,'属性链')['事件']#serial 失败会否决发表
            for 回调 in 获取内部数据(事件总线,'解析监听器')(事件总线,'serial',参数):
                回调(*参数)
        finally:
            条目.正在宣布=False
            if 条目.请求脱离:
                自身.脱离已进入(条目)
    def 获取(自身,身份:object)->object|None:
        '查找在线 Agent'
        条目=自身.存储.get(身份)
        if 条目 is None:
            return None
        return 条目.智能体
    def 是否被拥有(自身,身份:object,所有者:object)->bool:
        '测试一个在线 Agent 是否经某个精确父 Agent 的作用域上下文创建'
        条目=自身.存储.get(身份)
        if 条目 is None:
            return False
        return 条目.所有者 is 所有者
    def 列出(自身)->list:
        '全部在线 Agent，按登记顺序'
        return [条目.智能体 for 条目 in 自身.存储.values()]
    def 诸根(自身)->list:
        '全部在线顶层 Agent，按登记顺序'
        return [条目.智能体 for 条目 in 自身.存储.values() if 条目.所有者 is None]
    def 关闭发起方(自身):
        '在继承续跑排空时拒绝新的发起边界'
        if 自身.发起状态=='active':
            自身.发起状态='closing'
    def 停用发起存储(自身):
        '标为已拆除；之后当前上下文不再交出任何发起方'
        if 自身.发起状态=='disposed':
            return
        自身.发起状态='disposed'
    def 拆除发起方(自身):
        '关掉发起边界。没有活动运行就当场停用，否则等最后一次释放'
        if 自身.发起状态=='disposed':
            return
        自身.关闭发起方()
        自身.释放重入发起运行()#排除启动这次拆除的那条链
        if 自身.活动发起运行==0:
            自身.停用发起存储()
    def 带着发起方执行(自身,智能体:object,操作:可调用)->object:
        '建立一个被跟踪的发起或清除边界'
        # 已拆除时拒绝新边界
        if 自身.发起状态!='active':
            raise 智能体错误(发起方已拆除诊断)
        运行=发起运行(发起运行链.get())
        自身._计数锁.acquire()
        自身.活动发起运行+=1
        自身._计数锁.release()
        令牌方=发起方.set(智能体)#None 表示清除继承的发起方
        令牌行=发起运行链.set(运行)
        # 调用期间挂上边界，结束时恢复外层上下文
        try:
            结果=操作()
        except Exception:
            自身.释放发起运行(运行)
            raise
        finally:
            发起运行链.reset(令牌行)
            发起方.reset(令牌方)
        自身.释放发起运行(运行)
        return 结果
    def 有生命周期祖先(自身,候选:object)->bool:
        '一个正在卸载的纤程是否拥有本服务的生命周期'
        纤程对象=自身.ctx.纤程
        while True:
            if 纤程对象 is 候选:
                return True
            父=纤程对象.父上下文.纤程
            if 父 is 纤程对象:
                return False
            纤程对象=父
    def 断言发起方可读(自身):
        '已拆除则抛'
        if 自身.发起状态=='disposed':
            raise 智能体错误(发起方已拆除诊断)
    def 释放重入发起运行(自身):
        '把启动本拆除的边界链从其自身排空中排除'
        运行=发起运行链.get()
        while 运行 is not None:
            自身.释放发起运行(运行)
            运行=运行.父运行
    def 释放发起运行(自身,运行:发起运行):
        '释放一次运行'
        自身._计数锁.acquire()
        try:
            if not 运行.活动:
                return
            运行.活动=False
            自身.活动发起运行-=1
            if 自身.活动发起运行!=0:
                return
            if 自身.发起状态=='closing':#归零且正在关闭时才停用存储
                自身.停用发起存储()
        finally:
            自身._计数锁.release()

default=智能体注册表#Cordis 默认导出槽
