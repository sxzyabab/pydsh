'会话存储的生命周期一侧：铸造、进入、宣布、脱离、分叉。只管只追加日志的宿主，不管界面要什么形状'
from dataclasses import dataclass as 数据类
from ....基础设施.通用工具 import 当前毫秒
from ....工具.值 import 是否安全整数
from ...作用域 import 获取作用域,作用域目标
from ..日志.事件发表 import 附着表,会话条目,收集会话回调,收住会话观察者
from ..事件.类型 import 会话格式版本
from ..头.会话头 import 会话头记录
from ..日志.会话 import 会话
from ..日志.轮次修复 import 构建分叉种子
from ..异常 import 会话错误,会话分叉错误

__all__=['会话存储内核']

@数据类(frozen=True)
class 分叉元数据:
    '子会话头里从父会话带过来的字段。工作目录缺席时组回的字典不含 cwd'
    父会话:object
    已播种:bool
    工作目录:object=None
    带工作目录:bool=False

    def 组字典(自身):
        '写进创建选项前按原键组回'
        结果={'parentSession':自身.父会话,'isSeeded':自身.已播种}
        if 自身.带工作目录:
            结果['cwd']=自身.工作目录
        return 结果

@数据类(frozen=True)
class 分叉选项:
    '分叉创建交给准备路径的种子、元数据与继承条数'
    种子:object
    元数据:dict
    继承条数:int

    def 组字典(自身):
        '创建会话前按原键组回'
        return {
            'seed':自身.种子,
            'meta':自身.元数据,
            'inheritedEventCount':自身.继承条数,
        }

class 会话存储内核:
    '会话存储的内核生命周期。宿主侧只管日志在谁手里在线'

    def _初始化内核(自身):
        '建空表与计数器。由门面构造时调用一次'
        自身.存储={}
        自身.计数=0
        自身.投影列表=[]

    def 准备(自身,标识=None,选项=None):
        '构造一份会话但不把它进入存储。带 eventState 时走持久化移交恢复路径'
        选项={} if 选项 is None else 选项
        if 标识 is None:
            标识=自身._下一个编号()
        if 标识 in 自身.存储:
            raise 会话错误(f'会话 {标识!r} 已存在')
        事件状态=选项.get('eventState')
        if 事件状态 in ('detached','shared-frozen'):
            return 会话.从恢复(标识,选项.get('seed'),选项.get('meta'),
                选项.get('inheritedEventCount'),事件状态,自身.投影列表)
        合成头=自身._合成头(标识,选项.get('meta') or {})
        return 会话.创建(标识,选项.get('seed'),合成头,选项.get('inheritedEventCount'),自身.投影列表)

    def _下一个编号(自身):
        '跳过已被占用的 session-<n>'
        while True:
            自身.计数+=1
            候选=f'session-{自身.计数}'
            if 候选 not in 自身.存储:
                return 候选

    def _合成头(自身,标识,元数据):
        '格式版本、id、创建时间必有，其余字段从调用方元数据原样继承'
        带目录='cwd' in 元数据
        带父='parentSession' in 元数据
        带来源='origin' in 元数据
        带深度='delegationDepth' in 元数据
        带预设='agentPreset' in 元数据
        return 会话头记录(
            会话格式版本,标识,
            元数据.get('createdAt',当前毫秒()),
            元数据.get('isSeeded',False),
            元数据['cwd'] if 带目录 else None,带目录,
            元数据['parentSession'] if 带父 else None,带父,
            元数据['origin'] if 带来源 else None,带来源,
            元数据['delegationDepth'] if 带深度 else None,带深度,
            元数据['agentPreset'] if 带预设 else None,带预设,
        ).组字典()

    def 创建(自身,标识=None,选项=None):
        '铸造一份由调用纤程拥有的会话（准备 → 进入 → 宣布）'
        会话对象=自身.准备(标识,选项)
        def 执行体():
            '组合 effect：先进入再宣布'
            yield 自身.进入(会话对象)
            自身.宣布(会话对象)
        自身.ctx.副作用(执行体,'sessions.create()')
        return 会话对象

    def 进入(自身,会话对象):
        '把一份已准备的会话进入存储；返回幂等脱离器'
        标识=会话对象.id
        if 标识 in 自身.存储:
            raise 会话错误(f'会话 {标识!r} 已存在')
        if 会话对象 in 附着表:
            raise 会话错误(f'会话 {标识!r} 已附着到存储')
        条目=会话条目(标识,会话对象,作用域目标(会话对象,获取作用域(自身.ctx)),自身.ctx,会话对象.写入锁)
        仍生效=True

        def 执行脱离():
            '立刻移除。只在没有追加在跑时被调用'
            自身._脱离已进入(条目)

        def 脱离():
            '幂等脱离。有追加或宣布在跑就推迟到边界'
            nonlocal 仍生效
            if not 仍生效:
                return
            仍生效=False
            if 条目.正在宣布 or 条目.请求推迟脱离():
                条目.请求脱离=True
                return
            执行脱离()

        条目.脱离=执行脱离
        自身.存储[标识]=条目
        附着表[会话对象]=条目
        自身.list.通知()
        return 脱离

    def _脱离已进入(自身,条目):
        '移除一个精确已进入会话，并在已宣布时发出其配对拆除'
        条目.请求脱离=False
        if 自身.存储.get(条目.id) is not 条目:
            return
        绑定=自身._绑定表.pop(条目.id,None)
        自身.存储.pop(条目.id,None)
        附着表.pop(条目.会话,None)
        if 绑定 is not None:
            绑定.拆除()
        自身.list.通知()
        if 条目.已宣布:
            自身._发出拆除(条目)

    def 宣布(自身,会话对象):
        '对一份已进入的会话恰好发出一次 session/created'
        条目=自身._在线条目(会话对象)
        if 条目.已宣布 or 条目.正在宣布:
            raise 会话错误(f'会话 {条目.id!r} 已经宣布过')
        条目.已宣布=True
        条目.正在宣布=True
        try:
            回调列表=收集会话回调(自身.ctx,[条目.载体,'session/created',会话对象])
            for 回调 in 回调列表:
                回调(会话对象)
        finally:
            条目.正在宣布=False
            if 条目.请求脱离 and 条目.追加深度==0:
                条目.脱离()

    def _发出拆除(自身,条目):
        '发出配对拆除通知，按监听器收住失败'
        try:
            回调列表=收集会话回调(自身.ctx,[条目.载体,'session/disposed',条目.会话])
            收住会话观察者(自身.ctx,'session/disposed',条目.id,[条目.会话],回调列表)
        except Exception as 错误:
            自身.ctx.日志.警告(f'session {条目.id}: session/disposed 派发抛错: {错误}')

    def 落盘(自身,会话对象):
        '为会话派发被等待的 session/flush 耐久检查点；全部落定后抛第一个失败'
        条目=自身._在线条目(会话对象)
        回调列表=收集会话回调(自身.ctx,[条目.载体,'session/flush',会话对象])
        失败列表=[None]*len(回调列表)
        for 下标,回调 in enumerate(回调列表):
            try:
                回调(会话对象)
            except Exception as 错误:
                失败列表[下标]=错误
        for 错误 in 失败列表:
            if 错误 is not None:
                raise 错误
        return len(回调列表)>0

    flush=落盘

    def _在线条目(自身,会话对象):
        '返回精确在线条目；脱离/已准备对象拒绝'
        条目=附着表.get(会话对象)
        if 条目 is None or 自身.存储.get(条目.id) is not 条目:
            raise 会话错误(f'会话 {会话对象.id!r} 不在本存储中在线')
        return 条目

    def 获取(自身,标识):
        '查找一份在线会话'
        条目=自身.存储.get(标识)
        return None if 条目 is None else 条目.会话

    def get(自身,标识):
        '上游服务方法名。和获取是同一份在线会话'
        return 自身.获取(标识)

    def 列出(自身):
        '全部在线会话，按创建顺序'
        return [条目.会话 for 条目 in 自身.存储.values()]

    def 分叉(自身,分叉源,边界=None,子会话号=None):
        '从一份在线源的稳定前缀铸造一份在线子会话（前缀不得结束在打开轮次内）'
        if 子会话号 is not None and 自身.获取(子会话号) is not None:
            raise 会话分叉错误(f'会话 {子会话号!r} 已存在')
        在线源=自身._解析分叉源(分叉源)
        事件列表=在线源.events
        边界=自身._分叉边界(在线源.id,事件列表,边界)
        种子=[] if 边界 is None else 构建分叉种子(事件列表,边界)
        带目录='cwd' in 在线源.header
        子头=分叉元数据(
            在线源.id,True,
            在线源.header['cwd'] if 带目录 else None,带目录,
        )
        继承条数=0 if 边界 is None else 边界+1
        return 自身.创建(子会话号,分叉选项(种子,子头.组字典(),继承条数).组字典())

    def _分叉边界(自身,会话号,事件列表,请求边界):
        '解析含端边界；打开尾交给构建分叉种子关闭'
        最后=事件列表[-1] if 事件列表 else None
        边界=请求边界 if 请求边界 is not None else (最后['seq'] if 最后 is not None else None)
        if 边界 is None:
            return None
        if (not 是否安全整数(边界)) or 边界<0:
            raise 会话分叉错误(
                f'会话 {会话号!r} 的分叉边界必须是非负安全整数，实际为 {边界}')
        if 边界>=len(事件列表):
            最后序号='无' if 最后 is None else 最后['seq']
            raise 会话分叉错误(
                f'分叉边界 {边界} 在会话 {会话号!r} 中不存在（最后 seq: {最后序号}）')
        if 事件列表[边界] is None or 事件列表[边界]['seq']!=边界:
            raise 会话分叉错误(
                f'分叉边界 {边界} 与会话 {会话号!r} 中的连续事件 seq 不匹配')
        return 边界

    def _解析分叉源(自身,分叉源):
        '解析分叉源：会话 id 字符串或本存储在线会话实例'
        if isinstance(分叉源,str):
            在线=自身.获取(分叉源)
            if 在线 is None:
                raise 会话分叉错误(f'会话 {分叉源!r} 未找到')
            return 在线
        在线=自身.获取(分叉源.id)
        if 在线 is None:
            raise 会话分叉错误(f'会话 {分叉源.id!r} 未找到')
        if 在线 is not 分叉源:
            raise 会话分叉错误(f'会话 {分叉源.id!r} 不是本存储的在线实例')
        return 分叉源
