'会话作用域：当前会话、统一状态与待处理交互。数据都在服务字段上，读是方法，变是广播'
from .异常 import 会话错误#重复键在发布时抛
from ...依赖.cordis import 服务

__all__=['会话界面插件','会话界面','渲染会话区域']

状态变了='ui-session/status-changed'
待处理变了='ui-session/pending-changed'


class 待处理交互域:
    '按键保存待处理交互，并用优先级函数做跨域比较'
    def __init__(自身,优先级,已变更):
        '记下优先级函数与变更通知'
        自身.优先级=优先级#越大越优先，相等时后写的胜出
        自身.已变更=已变更#变更后重投影
        自身.值表={}#键到交互与委托

    def 值快照(自身):
        '当前域的交互值，不含委托'
        结果=[]
        for 条目 in 自身.值表.values():
            结果.append(条目['interaction'])
        return 结果

    def 发布(自身,交互,委托):
        '发布一条交互。同一个键不能发第二次'
        键=交互.key
        if 键 in 自身.值表:
            raise 会话错误(f"ui-session: duplicate pending interaction key '{键}'")
        自身.值表[键]={'interaction':交互,'delegate':委托}
        自身.已变更()
        活跃={'值':True}#撤销只生效一次
        def 撤销():
            '撤销这一次发布。重复调用忽略'
            if not 活跃['值']:
                return
            活跃['值']=False
            if 键 not in 自身.值表:
                return
            del 自身.值表[键]
            自身.已变更()
        return 撤销

    def 释放(自身):
        '清空可见值，并返回仍要结算的委托'
        委托列表=[]
        for 条目 in 自身.值表.values():
            委托列表.append(条目['delegate'])
        自身.值表.clear()
        return 委托列表


class 会话界面(服务):
    '会话作用域的当前会话、统一状态与待处理交互。服务名 uiSession'
    def __init__(自身,上下文,会话面):
        '登记 uiSession，开始投影主视图与状态'
        super().__init__(上下文,'uiSession')
        自身.会话面=会话面
        自身.待处理域=[]
        自身.待处理快照={}
        自身.运行态={}
        自身.完成未读=set()#主视图外尚未确认的停止
        自身.状态快照={}
        自身.主视图标识=None
        自身.活跃=True
        def 投影寿命():
            '列表或远程运行态一变，就重选主视图并协调状态'
            def 列表变化():
                '列表变了：重选主视图并协调状态'
                自身.发布主视图()
                自身.协调状态()
            def 保留变化(*_忽略):
                '保留计数变了：重选主视图'
                自身.发布主视图()
            def 远程运行态(会话标识,运行中):
                '远程事件 api-session/status 到来时记下运行态'
                自身.观察运行态(会话标识,运行中)
            退订列表=自身.会话面.list.订(列表变化)
            退订保留=自身.ctx.监听('session/retain-changed',保留变化)
            退订远程=自身.ctx.监听('api-session/status',远程运行态)
            自身.发布主视图()#订阅之前的当前列表也要投影一次
            自身.协调状态()#订阅之前的运行态也要对齐一次
            def 拆卸():
                '停订阅并标记停用'
                自身.活跃=False#之后发布主视图直接返回
                退订列表()
                退订保留()
                退订远程()
            return 拆卸#交给纤程
        自身.ctx.副作用(投影寿命,'ui-session: Session binding projection')

    def 读待处理(自身,会话标识):
        '这一会话胜出的待处理交互。没有时是 None'
        return 自身.待处理快照.get(会话标识)

    def 读全部待处理(自身):
        '每个会话胜出的待处理交互整表。状态汇总按会话标识读它'
        return 自身.待处理快照

    def 读状态(自身,会话标识):
        '这一会话的运行态、待处理与未读'
        return 自身.状态快照.get(会话标识)

    def 读主视图标识(自身):
        '当前主视图会话。没有时是 None'
        return 自身.主视图标识

    def 登记待处理交互(自身,优先级):
        '登记一个待处理域，返回该域的发布函数'
        def 域已变更():
            '域里的交互变了，重算胜出项'
            自身.发布待处理交互()
        域=待处理交互域(优先级,域已变更)
        def 域寿命():
            '挂上域。拆卸时先清可见值，再调用各委托'
            自身.待处理域.append(域)
            自身.发布待处理交互()#登记当时就投影一次
            def 拆卸():
                '先从投影里去掉，再逐个调用委托。委托失败不挡住其余'
                委托列表=域.释放()
                自身.待处理域.remove(域)
                自身.发布待处理交互()
                for 委托 in 委托列表:
                    try:
                        委托()
                    except Exception:#对应 allSettled，失败留下但不抛
                        pass
            return 拆卸#交给纤程
        自身.ctx.副作用(域寿命,'uiSession.registerPendingInteraction()')
        def 发布到域(交互,委托):
            '把一条交互交给这个域'
            return 域.发布(交互,委托)
        return 发布到域

    def 发布主视图(自身):
        '当前绑定仍被主视图持有就留着，否则改到第一个主视图会话'
        if not 自身.活跃:#拆卸之后不再改当前
            return
        按标识=自身.会话面.list.取快照()['byId']
        下一标识=None
        for 会话标识 in 按标识:
            行=按标识[会话标识]
            主=行['retainedBy'].get('mainView')#来源 mainView 的保留计数
            if 主 is not None and 主>0:
                下一标识=会话标识
                break
        if 下一标识 is 自身.主视图标识:
            return#没换就不广播
        自身.主视图标识=下一标识
        自身.ctx.广播('ui-session/main-view-changed')

    def 发布待处理交互(自身):
        '每个会话留优先级最高的那一条。相等时后登记的域胜出'
        胜出表={}
        for 域 in 自身.待处理域:
            for 交互 in 域.值快照():
                优先级=域.优先级(交互)
                先前=胜出表[交互.sessionId] if 交互.sessionId in 胜出表 else None
                if 先前 is None or 优先级>=先前['precedence']:
                    胜出表[交互.sessionId]={'interaction':交互,'precedence':优先级}
        投影={}
        for 会话标识,值 in 胜出表.items():
            投影[会话标识]=值['interaction']
        相同=True
        if len(自身.待处理快照)!=len(投影):
            相同=False
        else:#条数相同再按对象身份比
            for 会话标识,交互 in 自身.待处理快照.items():
                if 投影.get(会话标识) is not 交互:
                    相同=False
                    break
        if 相同:
            return#不刷新状态
        自身.待处理快照=投影
        自身.ctx.广播(待处理变了)
        自身.发布状态()

    def 观察运行态(自身,会话标识,运行中):
        '记下运行态。主视图外从运行变为停止时记完成未读'
        先前=自身.运行态[会话标识] if 会话标识 in 自身.运行态 else None
        基线前=自身.会话面.list.取快照()['phase']=='pending'#列表基线还没到
        自身.运行态[会话标识]=运行中
        if 运行中:
            自身.完成未读.discard(会话标识)
        elif (先前 is True or (先前 is None and 基线前)) and not 自身.是主视图(会话标识):#基线未到时没有旧值也当成从运行变为停止
            自身.完成未读.add(会话标识)
        自身.发布状态()

    def 协调状态(自身):
        '按列表对齐运行态。不在 ids 里的目录行不建立运行态'
        列表=自身.会话面.list.取快照()
        在场=set(列表['byId'].keys())#byId 里有，但不一定在 ids
        for 标识 in 列表['ids']:
            行=列表['byId'][标识]
            先前=自身.运行态[标识] if 标识 in 自身.运行态 else None
            if 先前 is None:#还没有基线，只记下，不记未读
                自身.运行态[标识]=行['running']
            elif 先前!=行['running']:
                自身.观察运行态(标识,行['running'])
        for 标识 in 在场:
            if 自身.是主视图(标识):
                自身.完成未读.discard(标识)#主视图确认掉未读
        if 列表['phase']=='ready':#基线到了才删不在列表里的
            for 标识 in list(自身.运行态.keys()):#复制后再删，避免边遍历边改
                if 标识 in 在场:
                    continue
                del 自身.运行态[标识]
                自身.完成未读.discard(标识)
        自身.发布状态()

    def 是主视图(自身,会话标识):
        '这一行的主视图保留计数大于 0'
        按标识=自身.会话面.list.取快照()['byId']
        行=按标识[会话标识] if 会话标识 in 按标识 else None
        if 行 is None:
            return False
        主=行['retainedBy'].get('mainView')#来源 mainView 的保留计数
        if 主 is None:
            主=0
        return 主>0

    def 发布状态(自身):
        '把列表、运行态、待处理和未读合成一张表。内容相同则不通知'
        列表=自身.会话面.list.取快照()
        #四路来源里出现过的会话按这个顺序各留一行，后面合成状态表
        标识序={}
        for 标识 in 列表['byId'].keys():
            标识序[标识]=None
        for 标识 in 自身.运行态.keys():
            标识序[标识]=None
        for 标识 in 自身.待处理快照.keys():
            标识序[标识]=None
        for 标识 in 自身.完成未读:
            标识序[标识]=None
        下一={}
        for 标识 in 标识序:
            下一[标识]={
                'running':自身.运行态[标识] if 标识 in 自身.运行态 else None,
                'pendingInteraction':自身.待处理快照[标识] if 标识 in 自身.待处理快照 else None,
                'completionUnread':标识 in 自身.完成未读,
            }
        相同=True
        if len(自身.状态快照)!=len(下一):
            相同=False
        else:
            for 标识,状态 in 自身.状态快照.items():
                候选=下一.get(标识)
                if (候选 is None
                    or 候选['running']!=状态['running']
                    or 候选['pendingInteraction'] is not 状态['pendingInteraction']
                    or 候选['completionUnread']!=状态['completionUnread']):#有字段不同
                    相同=False
                    break
        if 相同:
            return#不通知
        自身.状态快照=下一
        自身.ctx.广播(状态变了)


def 渲染会话区域(会话标识,属性):
    '没有会话标识时调用空分支，有时返回调用方给的子树'
    if 会话标识 is None:
        空=None
        if 'empty' in 属性:
            空=属性['empty']
        if 空 is None:
            return None
        结果=空()
        if 结果 is None:
            return None
        return 结果
    return 属性['children']


class 会话界面插件:
    '安装会话作用域服务'
    依赖=['sessions','slots']#宿主服务名 sessions 与 slots

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        会话界面(上下文,上下文.sessions)#构造并登记 uiSession，拆除随本纤程副作用

default=会话界面插件
