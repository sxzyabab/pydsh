'持久化投影缓存。检查点是投影表面切口；前代是更早格式代留下的缓存行'
import threading#脏状态与定时写的锁
from ...工具.线程调度 import 排期
from dataclasses import dataclass as 数据类
from ...依赖.cordis import 服务
from ...模型后端.llm import 结构化克隆#JSON 快照
from ..会话投影 import 会话投影错误#注水失败
from .规格 import 投影缓存域规格
from .异常 import 投影缓存错误

包名='@deepseek-ai/dsh-session-projection-cache'
@数据类
class 投影缓存配置:
    '攒够多少条事件，或隔多久，就把投影检查点写下去'
    每隔事件:int
    间隔毫秒:int

@数据类
class 脏状态:
    '这个会话还没写下去的事件数，以及到点写入的定时器'
    待写:int=0
    定时器:object=None

class 投影缓存配置模式:
    '缺省是 50 条事件或 5 秒'
    def 校验数据(自身,数据=None):
        '缺省当空对象。两项都必须是正整数'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise 投影缓存错误('session-projection-cache：配置必须是对象')
        每隔=数据['writeEveryEvents'] if 'writeEveryEvents' in 数据 and 数据['writeEveryEvents'] is not None else 50
        间隔=数据['writeIntervalMs'] if 'writeIntervalMs' in 数据 and 数据['writeIntervalMs'] is not None else 5000
        for 键名,字段值 in (('writeEveryEvents',每隔),('writeIntervalMs',间隔)):
            if isinstance(字段值,bool) or type(字段值) is not int or 字段值<=0:
                raise 投影缓存错误('session-projection-cache：'+键名+' 必须是正整数')
        return 投影缓存配置(每隔,间隔)

配置模式=投影缓存配置模式()
__all__=['包名','会话投影缓存','投影缓存错误','投影缓存配置']

前代标题键='title'#列表面仅暴露前代标题

def 生成生命周期身份(会话头):
    '会话头单独能见证的生命周期身份'
    身份={'formatVersion':会话头['version'],'createdAt':会话头['createdAt'],'isSeeded':会话头.get('isSeeded',False)}
    if 'cwd' in 会话头:
        身份['cwd']=会话头['cwd']
    return 身份

def 生成检查点身份(会话头,继承事件数=0):
    '投影检查点记录绑定的完整折叠身份'
    切点=0 if 继承事件数 is None else 继承事件数
    if not 会话头.get('isSeeded') and 切点!=0:
        raise 投影缓存错误('未播种的投影缓存身份的继承事件数必须是 0')
    return {**生成生命周期身份(会话头),'inheritedEventCount':切点}

def 生命周期身份匹配(已存,期望):
    '格式无关的生命周期字段是否匹配'
    已存播种=已存['isSeeded'] if 'isSeeded' in 已存 else False
    期望播种=期望['isSeeded'] if 'isSeeded' in 期望 else False
    存储目录=已存['cwd'] if 'cwd' in 已存 else None
    期望目录=期望['cwd'] if 'cwd' in 期望 else None
    return 已存['createdAt']==期望['createdAt'] and 存储目录==期望目录 and 已存播种==期望播种

def 当代生命周期匹配(已存,期望):
    '是否在当代格式代下折叠自同一生命周期'
    return 已存.get('formatVersion')==期望.get('formatVersion') and 生命周期身份匹配(已存,期望)

def 身份匹配(已存,期望):
    '存储身份是否可播种调用方折叠'
    存储继承数=已存['inheritedEventCount'] if 'inheritedEventCount' in 已存 else 0
    return 当代生命周期匹配(已存,期望) and 存储继承数==期望.get('inheritedEventCount',0)

def 前代身份匹配(已存,期望):
    '前代缓存记录是否匹配权威列出的生命周期'
    存储格式代=已存['formatVersion'] if 'formatVersion' in 已存 else None
    期望代=期望.get('formatVersion')
    是前代=存储格式代 is None or (期望代 is not None and 存储格式代<期望代)#没有格式代或比当代更早
    return 是前代 and 生命周期身份匹配(已存,期望)

class 会话投影缓存(服务):
    '节流写后端的投影检查点缓存；读走域内存表'
    def __init__(自身,上下文,配置值):
        '登记服务并在 Service.init 打开域'
        super().__init__(上下文,'sessionProjectionCache')
        if not isinstance(配置值,投影缓存配置):
            配置值=配置模式.校验数据(配置值)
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
        自身._会话缓存表=域.table('sessions')
        自身._安装写路径()

    def _获取缓存表(自身):
        '获取已打开的会话缓存表'
        if 自身._会话缓存表 is None:
            raise 投影缓存错误('会话投影缓存尚未初始化')
        return 自身._会话缓存表

    def _记录于(自身,标识,期望):
        '身份匹配才返回记录'
        记录=自身._获取缓存表().get(标识)
        if 记录 is None:
            return None
        return 记录 if 身份匹配(记录['identity'],期望) else None

    def 缓存快照(自身,会话头,投影键列表=None):
        '从存储行视图化检查点'
        记录=自身._获取缓存表().get(会话头['id'])
        if 记录 is None or not 当代生命周期匹配(记录['identity'],生成生命周期身份(会话头)):
            return None
        return 自身._视图记录(记录,投影键列表)

    def 缓存前代标题(自身,会话头):
        '只读前代检查点的标题作为列表面提示'
        记录=自身._获取缓存表().get(会话头['id'])
        if 记录 is None or not 前代身份匹配(记录['identity'],生成生命周期身份(会话头)):
            return None
        return 自身._视图记录(记录,[前代标题键])

    def _视图记录(自身,记录,投影键列表=None):
        '把选中行收成最低水位块'
        投影值表=自身.ctx.sessionProjections.视图检查点(记录['rows'],投影键列表)
        if len(投影值表)==0:
            return None
        水位=min(记录['rows'][投影键]['seq'] for 投影键 in 投影值表)
        return {'asOfSeq':水位,'values':投影值表}

    def 注水预备(自身,会话,事件列表):
        '为已预备会话安装恢复切面'
        记录=自身._记录于(会话.id,生成检查点身份(会话.header,getattr(会话,'inheritedEventCount',0)))
        if 记录 is None:
            return 自身.ctx.sessionProjections.注水(会话,{},事件列表,0)#空种子
        try:
            return 自身.ctx.sessionProjections.注水(会话,记录['rows'],事件列表,0)
        except (TypeError,KeyError,ValueError,会话投影错误):
            return 自身.ctx.sessionProjections.注水(会话,{},事件列表,0)#畸形缓存回退

    def 写入缓存(自身,会话):
        '获取投影表面切口并写入域；活会话先刷耐久屏障'
        检查点行表=自身.ctx.sessionProjections.检查点(会话)
        自身._标干净(会话)#写前摘掉脏标记与定时器
        if 自身.ctx.sessions.get(会话.id) is 会话:
            自身.ctx.sessions.flush(会话)#耐久屏障，失败直接抛出
        自身._放(会话.id,生成检查点身份(会话.header,getattr(会话,'inheritedEventCount',0)),检查点行表)

    def 冷读回写缓存(自身,会话头,继承事件数,事件列表):
        '从完整日志冷读并回写缓存'
        身份=生成检查点身份(会话头,继承事件数)
        种子=自身._记录于(会话头['id'],身份)
        种子行={} if 种子 is None else 种子['rows']
        恢复结果=自身.ctx.sessionProjections.恢复(种子行,事件列表,0,会话头,继承事件数)
        try:
            自身._放(会话头['id'],身份,恢复结果['checkpoint'])
        except Exception as 错误:
            自身.ctx.日志.警告('会话投影缓存：会话「'+str(会话头['id'])+'」的冷读回写失败（缓存仍是陈旧的）：'+str(错误))#回写失败仍把这份快照交回去
        return 恢复结果['snapshot']

    def _安装写路径(自身):
        '事件攒到条数或间隔再写，回合结束、创建和拆除立刻写'
        def 收到事件(派发对象,会话,事件):
            '回合结束立刻写，否则按条数或间隔攒'
            if 事件['type']=='turn/end':
                自身._软刷(会话,'turn/end')
                return
            会话标识=会话.id
            with 自身._锁:
                状态=自身._脏.get(会话标识)
                if 状态 is None:
                    状态=脏状态()
                    自身._脏[会话标识]=状态
                状态.待写+=1
                if 状态.待写>=自身.配置.每隔事件:
                    自身._软刷(会话,'条数阈值')
                    return
                if 状态.定时器 is None:
                    def 触发():
                        '到点写出检查点'
                        当前会话=自身.ctx.sessions.get(会话标识)
                        if 当前会话 is None:
                            return
                        自身._软刷(当前会话,'interval')
                    状态.定时器=排期(自身.配置.间隔毫秒,触发)
        自身.ctx.监听('session/event',收到事件)

        #创建和拆除必须立刻写；插件拆除时取消还没到点的定时器
        def 收到创建(派发对象,会话):
            '新建会话立刻写检查点'
            自身._软刷(会话,'create')
        自身.ctx.监听('session/created',收到创建)
        def 收到拆除(派发对象,会话):
            '拆除前写一次，再摘掉脏状态'
            自身._软刷(会话,'detach')
            自身._标干净(会话)
            with 自身._锁:
                自身._脏.pop(会话.id,None)
        自身.ctx.监听('session/disposed',收到拆除)
        def 清定时器效果():
            '返回拆除时取消全部定时器的函数'
            def 清定时器():
                '取消每个会话上还没触发的定时器'
                with 自身._锁:
                    for 状态 in 自身._脏.values():
                        if 状态.定时器 is not None:
                            状态.定时器()
                    自身._脏.clear()
            return 清定时器
        自身.ctx.副作用(清定时器效果,'sessionProjectionCache.timers')

    def _软刷(自身,会话,触发):
        '写入失败只警告，不向外抛'
        def 警告写失败(错误):
            '写失败只记警告，缓存保持陈旧'
            自身.ctx.日志.警告('会话投影缓存：会话「'+str(会话.id)+'」的'+触发+'写入失败（缓存仍是陈旧的）：'+str(错误))
        try:
            自身.写入缓存(会话)
        except Exception as 错误:
            警告写失败(错误)

    def _标干净(自身,会话):
        '待写计数归零，并取消尚未触发的定时器'
        with 自身._锁:
            状态=自身._脏.get(会话.id)
            if 状态 is None:
                return
            状态.待写=0
            if 状态.定时器 is not None:
                状态.定时器()
                状态.定时器=None

    def _放(自身,标识,身份,检查点行表):
        '写入一行'
        分离=结构化克隆(检查点行表)#JSON 快照
        if 分离 is None:
            raise TypeError('投影检查点无法无损序列化为 JSON（某个单元状态违反了纯 JSON 约定）')
        自身._获取缓存表()[标识]={'identity':身份,'rows':分离}

会话投影缓存.依赖=['storageDomain','sessionProjections','sessions']
会话投影缓存.Config=配置模式
default=会话投影缓存
