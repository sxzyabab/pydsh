'持久化投影缓存。检查点是投影表面切口；前代是更早格式代留下的缓存行'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from collections.abc import Callable as 可调用
import threading#脏状态与定时写的锁
from dataclasses import dataclass as 数据类
from ...工具.线程调度 import 线程调度器
from ...模型后端.llm import 调用配置工具#落盘前分离副本
from ...依赖.cordis import 服务
from ..会话投影 import 会话投影错误#注水失败
from . import (
    异常,
    规格,
)
from .规格 import 投影缓存域规格
from .异常 import 投影缓存错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

包名='@deepseek-ai/dsh-session-projection-cache'

__all__=['会话投影缓存','投影缓存错误','投影缓存配置']

################################ 配置 ################################
@数据类(frozen=True)
class 投影缓存配置:
    '攒够多少条事件，或隔多久，就把投影检查点写下去'
    每隔事件:int
    间隔毫秒:int

    @classmethod
    def 校验数据(类,数据:dict|None=None)->投影缓存配置:
        '缺省当空对象；两项都必须是正整数，显式 null 同样当缺省'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise 投影缓存错误('session-projection-cache：配置必须是对象')
        每隔=数据['writeEveryEvents'] if 'writeEveryEvents' in 数据 else None
        间隔=数据['writeIntervalMs'] if 'writeIntervalMs' in 数据 else None
        if 每隔 is None:
            每隔=50
        if 间隔 is None:
            间隔=5000
        for 键名,字段值 in (('writeEveryEvents',每隔),('writeIntervalMs',间隔)):
            if isinstance(字段值,bool) or type(字段值) is not int or 字段值<=0:
                raise 投影缓存错误('session-projection-cache：'+键名+' 必须是正整数')
        return 类(每隔,间隔)

################################ 折叠身份 ################################
@数据类(frozen=True)
class 生命周期身份:
    '会话头单独能见证的身份：格式代、创建时刻、工作目录与是否播种'
    格式代:int|None
    创建时刻:int
    工作目录:str|None
    已播种:bool

    @classmethod
    def 从会话头(类,会话头:dict)->生命周期身份:
        '按权威会话头投影；工作目录与播种标记在前代会话头里可能缺席，按未播种读'
        return 类(
            会话头['version'],
            会话头['createdAt'],
            会话头['cwd'] if 'cwd' in 会话头 else None,
            会话头['isSeeded'] if 'isSeeded' in 会话头 else False,
        )

    @classmethod
    def 从已存(类,身份记录:dict)->生命周期身份:
        '按落盘身份读回；前代记录可能缺格式代、工作目录与播种标记'
        格式代=身份记录['formatVersion'] if 'formatVersion' in 身份记录 else None
        工作目录=身份记录['cwd'] if 'cwd' in 身份记录 else None
        已播种=身份记录['isSeeded'] if 'isSeeded' in 身份记录 else False
        return 类(格式代,身份记录['createdAt'],工作目录,已播种)

    def 是否同生命周期(自身,期望:生命周期身份)->bool:
        '格式无关的生命周期字段是否匹配'
        return (自身.创建时刻==期望.创建时刻 and 自身.工作目录==期望.工作目录
                and 自身.已播种==期望.已播种)

    def 是否当代(自身,期望:生命周期身份)->bool:
        '是否在当代格式代下折叠自同一生命周期'
        return 自身.格式代==期望.格式代 and 自身.是否同生命周期(期望)

    def 是否前代(自身,期望:生命周期身份)->bool:
        '前代记录是否匹配权威生命周期：没有格式代，或比当代更早'
        是前代=自身.格式代 is None or (期望.格式代 is not None and 自身.格式代<期望.格式代)
        return 是前代 and 自身.是否同生命周期(期望)

    def 转字典(自身)->dict:
        '写进缓存记录的驼峰键；工作目录缺席时不写这个键'
        结果={'formatVersion':自身.格式代,'createdAt':自身.创建时刻,'isSeeded':自身.已播种}
        if 自身.工作目录 is not None:
            结果['cwd']=自身.工作目录
        return 结果


@数据类(frozen=True)
class 检查点身份:
    '检查点记录绑定的完整折叠身份：生命周期加精确的继承切口'
    生命周期:生命周期身份
    继承事件数:int

    @classmethod
    def 从会话头与切口(类,会话头:dict,继承事件数:int|None)->检查点身份:
        '未播种会话的继承切口只能是 0；切口缺席按 0'
        生命周期=生命周期身份.从会话头(会话头)
        切点=0 if 继承事件数 is None else 继承事件数
        if not 生命周期.已播种 and 切点!=0:
            raise 投影缓存错误('未播种的投影缓存身份的继承事件数必须是 0')
        return 类(生命周期,切点)

    @classmethod
    def 从已存(类,身份记录:dict)->检查点身份:
        '按落盘身份读回；缺继承切口的前代记录按 0'
        return 类(
            生命周期身份.从已存(身份记录),
            身份记录['inheritedEventCount'] if 'inheritedEventCount' in 身份记录 else 0,
        )

    def 是否可播种(自身,期望:检查点身份)->bool:
        '存储身份是否可播种调用方折叠：当代、同一生命周期、同一继承切口'
        return 自身.生命周期.是否当代(期望.生命周期) and 自身.继承事件数==期望.继承事件数

    def 转字典(自身)->dict:
        '写进缓存记录的驼峰键'
        结果=自身.生命周期.转字典()
        结果['inheritedEventCount']=自身.继承事件数
        return 结果

################################ 写回记账 ################################
class 脏状态:
    '这个会话还没写下去的事件数，以及到点写入的定时器'
    def __init__(自身):
        '干净起步：没有待写事件，也没有定时器'
        自身.待写=0
        自身.定时器=None

    def 记一条(自身):
        '一条已提交事件计入待写'
        自身.待写+=1

    def 归零(自身):
        '待写清零，并取消还没触发的定时器'
        自身.待写=0
        if 自身.定时器 is not None:
            自身.定时器()
            自身.定时器=None

################################ 服务 ################################
class 会话投影缓存(服务):
    '节流写后端的投影检查点缓存；读走域内存表'
    依赖=['storageDomain','sessionProjections','sessions']
    Config=投影缓存配置.校验数据#框架槽：加载器按可调用校验器调用，交出已校验的投影缓存配置

    def __init__(自身,上下文:上下文,配置值:投影缓存配置|dict|None):
        '登记服务；存储域在依赖就绪后打开。直接构造时按 Config 的规则校验一次'
        super().__init__(上下文,'sessionProjectionCache')
        if not isinstance(配置值,投影缓存配置):
            配置值=投影缓存配置.校验数据(配置值)
        自身.配置=配置值
        自身._会话缓存表=None
        自身._脏={}#会话 id→脏状态
        自身._锁=threading.Lock()
        自身.__dict__[服务.初始化]=自身._初始化#登记 init

    def _初始化(自身):
        '打开存储域并安装写路径'
        域=自身.ctx.storageDomain.open(投影缓存域规格)
        def 关闭域():
            '关闭域'
            域.close()
        yield 关闭域#effect
        自身._会话缓存表=域.sessions
        自身._安装写路径()

    def _获取缓存表(自身)->object:
        '获取已打开的会话缓存表'
        if 自身._会话缓存表 is None:
            raise 投影缓存错误('会话投影缓存尚未初始化')
        return 自身._会话缓存表

    def _匹配记录行(自身,标识:object,身份:检查点身份)->dict|None:
        '身份匹配才交出这份记录的行；记录缺席或身份不符为 None'
        表=自身._获取缓存表()
        记录=表[标识] if 标识 in 表 else None
        if 记录 is None:
            return None
        if not 检查点身份.从已存(记录['identity']).是否可播种(身份):
            return None
        return 记录['rows']

    def 缓存快照(自身,会话头:dict,投影键列表:list|None=None)->dict|None:
        '从存储行视图化当代检查点'
        表=自身._获取缓存表()
        标识=会话头['id']
        记录=表[标识] if 标识 in 表 else None
        if 记录 is None:
            return None
        已存身份=生命周期身份.从已存(记录['identity'])
        if not 已存身份.是否当代(生命周期身份.从会话头(会话头)):
            return None
        return 自身._视图记录(记录,投影键列表)

    def 缓存前代标题(自身,会话头:dict)->dict|None:
        '只读前代检查点的标题作为列表面提示；列表面只暴露 title 这一行'
        表=自身._获取缓存表()
        标识=会话头['id']
        记录=表[标识] if 标识 in 表 else None
        if 记录 is None:
            return None
        已存身份=生命周期身份.从已存(记录['identity'])
        if not 已存身份.是否前代(生命周期身份.从会话头(会话头)):
            return None
        return 自身._视图记录(记录,['title'])

    def _视图记录(自身,记录:dict,投影键列表:list|None=None)->dict|None:
        '把选中行收成最低水位块'
        投影值表=自身.ctx.sessionProjections.视图检查点(记录['rows'],投影键列表)
        if len(投影值表)==0:
            return None
        水位=min(记录['rows'][投影键]['seq'] for 投影键 in 投影值表)
        return {'asOfSeq':水位,'values':投影值表}

    def 注水预备(自身,会话:会话,事件列表:list)->dict:
        '为已预备会话安装恢复切面；缓存畸形时退回空种子'
        行表=自身._匹配记录行(
            会话.id,检查点身份.从会话头与切口(会话.header,会话.inheritedEventCount))
        if 行表 is None:
            return 自身.ctx.sessionProjections.注水(会话,{},事件列表,0)#空种子
        try:
            return 自身.ctx.sessionProjections.注水(会话,行表,事件列表,0)
        except (TypeError,KeyError,ValueError,会话投影错误):
            return 自身.ctx.sessionProjections.注水(会话,{},事件列表,0)#畸形缓存回退

    def 写入缓存(自身,会话:会话):
        '获取投影表面切口并写入域；活会话先刷耐久屏障'
        检查点行表=自身.ctx.sessionProjections.检查点(会话)
        自身._标干净(会话)#写前摘掉脏标记与定时器
        if 自身.ctx.sessions.获取(会话.id) is 会话:
            自身.ctx.sessions.flush(会话)#耐久屏障，失败直接抛出
        身份=检查点身份.从会话头与切口(会话.header,会话.inheritedEventCount)
        自身._放(会话.id,身份,检查点行表)

    def 冷读回写缓存(自身,会话头:dict,继承事件数:int,事件列表:list)->dict:
        '从完整日志冷读并回写缓存'
        身份=检查点身份.从会话头与切口(会话头,继承事件数)
        种子行=自身._匹配记录行(会话头['id'],身份)
        if 种子行 is None:
            种子行={}
        恢复结果=自身.ctx.sessionProjections.恢复(种子行,事件列表,0,会话头,继承事件数)
        try:
            自身._放(会话头['id'],身份,恢复结果['checkpoint'])
        except Exception as 错误:#回写失败仍把这份快照交回去
            自身.ctx.日志.警告(f'会话投影缓存：会话「{会话头["id"]}」的冷读回写失败（缓存仍是陈旧的）：{错误}')
        return 恢复结果['snapshot']

    def _安装写路径(自身):
        '事件攒到条数或间隔再写，回合结束、创建和拆除立刻写'
        自身.ctx.监听('session/event',自身._收到事件)
        自身.ctx.监听('session/created',自身._收到创建)
        自身.ctx.监听('session/disposed',自身._收到拆除)

        def 交出清定时器()->可调用:
            '副作用体在登记时就会跑，所以这里只交出拆除器，清动作留到插件拆除'
            return 自身._清定时器
        自身.ctx.副作用(交出清定时器,'sessionProjectionCache.timers')

    def _收到事件(自身,派发对象:object,会话:会话,事件:会话事件):
        '回合结束立刻写，否则按条数或间隔攒'
        if 事件.类型=='turn/end':
            自身._软刷(会话,'turn/end')
            return
        会话标识=会话.id
        with 自身._锁:
            状态=自身._脏[会话标识] if 会话标识 in 自身._脏 else None
            if 状态 is None:
                状态=脏状态()
                自身._脏[会话标识]=状态
            状态.记一条()
            到达条数=状态.待写>=自身.配置.每隔事件
            if not 到达条数 and 状态.定时器 is None:
                def 到点写():
                    '按间隔触发的一次写；会话已不在线就什么都不做'
                    当前会话=自身.ctx.sessions.获取(会话标识)
                    if 当前会话 is None:
                        return
                    自身._软刷(当前会话,'间隔')
                状态.定时器=线程调度器.排期(自身.配置.间隔毫秒,到点写)
        if 到达条数:
            自身._软刷(会话,'条数阈值')#写入会再取同一把锁，必须在锁外

    def _收到创建(自身,派发对象:object,会话:会话):
        '新建会话立刻写检查点'
        自身._软刷(会话,'创建')

    def _收到拆除(自身,派发对象:object,会话:会话):
        '拆除前写一次，再摘掉脏状态'
        自身._软刷(会话,'拆除')
        自身._标干净(会话)
        with 自身._锁:
            自身._脏.pop(会话.id,None)

    def _清定时器(自身):
        '取消每个会话上还没触发的定时器，并丢掉脏状态'
        with 自身._锁:
            for 状态 in 自身._脏.values():
                if 状态.定时器 is not None:
                    状态.定时器()
            自身._脏.clear()

    def _软刷(自身,会话:会话,触发:str):
        '写入失败只警告，不向外抛：写失败只让缓存保持陈旧'
        try:
            自身.写入缓存(会话)
        except Exception as 错误:#事件路径不能被缓存写打断
            自身.ctx.日志.警告(f'会话投影缓存：会话「{会话.id}」的{触发}写入失败（缓存仍是陈旧的）：{错误}')

    def _标干净(自身,会话:会话):
        '待写计数归零，并取消尚未触发的定时器'
        with 自身._锁:
            状态=自身._脏[会话.id] if 会话.id in 自身._脏 else None
            if 状态 is None:
                return
            状态.归零()

    def _放(自身,标识:object,身份:检查点身份,检查点行表:dict):
        '写入一行；行先脱离成独立副本，再按缓存记录的驼峰键组回'
        分离=调用配置工具.结构化克隆(检查点行表)#分离副本：缓存表不与投影状态共享引用
        自身._获取缓存表()[标识]={'identity':身份.转字典(),'rows':分离}

default=会话投影缓存
