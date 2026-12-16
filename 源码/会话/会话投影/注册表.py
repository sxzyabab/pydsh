from ...基础设施.通用工具 import 获取内部数据,设置内部数据
from ...依赖.cordis import 服务
from ...模型后端.llm import 结构化克隆#深拷贝检查点行
from .异常 import 会话投影错误

def 调用投影初态(初态,会话头,继承事件数):
    '上游始终传入会话头和继承条数。JS 会丢掉函数没声明的实参，这里按 co_argcount 对齐'
    代码=getattr(初态,'__code__',None)#普通函数才有
    if 代码 is None:
        return 初态(会话头,继承事件数)
    个数=代码.co_argcount#声明的位置参数个数，含默认值
    if 代码.co_flags&0x04 or 个数>=2:#*位置参数或至少两个形参
        return 初态(会话头,继承事件数)
    if 个数==1:
        return 初态(会话头)
    return 初态()#空初态不读元数据

class 会话投影注册表(服务):
    '订阅 session/event，急切折叠每个登记单元'
    def __init__(自身,上下文):
        '创建并安装注册表'
        super().__init__(上下文,'sessionProjections')
        自身._登记={}
        自身._监听=set()
        上下文.监听('session/created',自身._收到创建)
        上下文.监听('session/event',自身._收到事件)

    def _收到创建(自身,派发对象,会话):
        '新会话 seq=0 时为每个已登记单元播种初始状态'
        if 会话.seq!=0:#只处理空日志创建
            return
        单元表=获取内部数据(会话,'会话投影.单元',None)
        for 登记 in 自身._登记.values():
            令牌=登记['令牌']
            if 单元表 is not None and 令牌 in 单元表:
                continue
            单元={'state':调用投影初态(登记['def']['init'],会话.header,会话.inheritedEventCount),'observedSeq':-1}
            if 单元表 is None:
                单元表={}
                设置内部数据(会话,'会话投影.单元',单元表)
            单元表[令牌]=单元

    def _收到事件(自身,派发对象,会话,事件):
        '每个提交事件驱动全部单元'
        自身._驱动(会话,事件)

    def 登记(自身,定义):
        '登记一个域投影单元；返回拆除器'
        单元键=定义['key']
        状态版本=定义['stateVersion']
        #stateVersion 只接受非负安全整数，布尔值不算
        if isinstance(状态版本,bool):#布尔不是整数
            raise 会话投影错误('会话投影 '+repr(单元键)+' 的 stateVersion 必须是非负整数，实际为 '+str(状态版本))
        if isinstance(状态版本,int):
            合法=abs(状态版本)<=9007199254740991#外来安全范围
        elif isinstance(状态版本,float) and 状态版本.is_integer():
            合法=abs(状态版本)<=9007199254740991#外来安全范围
        else:
            合法=False
        if (not 合法) or 状态版本<0:
            raise 会话投影错误('会话投影 '+repr(单元键)+' 的 stateVersion 必须是非负整数，实际为 '+str(状态版本))
        wire=定义['wire'] if 'wire' in 定义 else None
        擦除={
            'key':单元键,
            'stateSchema':定义['stateSchema'] if 'stateSchema' in 定义 else None,
            'init':定义['init'],
            'apply':定义['apply'],
            'wire':None if wire is None else {'viewSchema':wire['viewSchema'] if 'viewSchema' in wire else None,'view':wire['view']},
            'stateVersion':状态版本,
        }
        #同一键共享登记；版本不一致就拒绝，引用归零才删键
        def 效果体():
            '登记或增加引用；拆除时减引用'
            if 单元键 not in 自身._登记:
                自身._登记[单元键]={'def':擦除,'令牌':object(),'refs':1}
            else:
                既有登记=自身._登记[单元键]
                if 既有登记['def']['stateVersion']!=状态版本:
                    raise 会话投影错误('会话投影键 '+repr(单元键)+' 已按 stateVersion '+str(既有登记['def']['stateVersion'])+' 登记；拒绝与 stateVersion '+str(状态版本)+' 共享')
                既有登记['refs']+=1
            def 拆除():
                '最后一个引用离开时删除键'
                if 单元键 not in 自身._登记:
                    return
                当前登记=自身._登记[单元键]
                当前登记['refs']-=1
                if 当前登记['refs']==0:
                    del 自身._登记[单元键]
            return 拆除
        拆除=自身.ctx.副作用(效果体,'sessionProjections.register()')
        def 调用拆除():
            '调用 effect 拆除器'
            拆除()
        return 调用拆除

    def 变更时(自身,监听器):
        '订阅变更馈送；返回拆除器'
        def 效果体():
            '加入并拆除时移除监听器'
            自身._监听.add(监听器)
            def 拆除():
                '移除监听器'
                自身._监听.discard(监听器)
            return 拆除
        拆除=自身.ctx.副作用(效果体,'sessionProjections.onChanged()')
        def 调用拆除():
            '调用 effect 拆除器'
            拆除()
        return 调用拆除

    def 状态(自身,会话,键):
        '读取一个单元在会话游标处的主机状态'
        if 键 not in 自身._登记:
            return None
        登记=自身._登记[键]
        自身._物化单元(会话)
        return 自身._单元(登记,会话)['state']

    def 快照(自身,会话,投影键列表=None):
        '读取每个已登记客户端可见单元在当前水位的一致切面'
        投影值表={}
        选中=None if 投影键列表 is None else set(投影键列表)
        自身._物化单元(会话)
        for 登记 in 自身._登记.values():
            if 登记['def']['wire'] is None:#仅主机
                continue
            单元键=登记['def']['key']
            if 选中 is not None and 单元键 not in 选中:
                continue
            单元=自身._单元(登记,会话)
            投影值表[单元键]=自身._视图单元(登记,单元)
        return {'asOfSeq':会话.seq-1,'values':投影值表}

    def 缓存快照(自身,会话,投影键列表=None):
        '只读已物化客户端可见单元，不折叠历史'
        投影值表={}
        水位=None
        选中=None if 投影键列表 is None else set(投影键列表)
        单元表=获取内部数据(会话,'会话投影.单元',None)
        if 单元表 is None:
            return None
        for 登记 in 自身._登记.values():
            if 登记['def']['wire'] is None:#仅主机
                continue
            单元键=登记['def']['key']
            if 选中 is not None and 单元键 not in 选中:
                continue
            令牌=登记['令牌']
            if 令牌 not in 单元表:
                continue
            单元=单元表[令牌]
            投影值表[单元键]=自身._视图单元(登记,单元)
            水位=单元['observedSeq'] if 水位 is None else min(水位,单元['observedSeq'])
        if 水位 is None:
            return None
        return {'asOfSeq':水位,'values':投影值表}

    def 检查点(自身,会话):
        '每个已登记单元在当前水位的可持久化行'
        检查点行表={}
        for 登记 in 自身._登记.values():
            单元=自身._单元(登记,会话)
            检查点行表[登记['def']['key']]={'ver':登记['def']['stateVersion'],'seq':单元['observedSeq'],'val':结构化克隆(单元['state'])}#分离克隆
        return 检查点行表

    def 恢复地板(自身,检查点):
        '返回 persistence readFrom 应使用的 seq（比可用水位低 1）'
        地板=None
        for 登记 in 自身._登记.values():
            单元键=登记['def']['key']
            行=检查点[单元键] if 单元键 in 检查点 else None
            需要=0 if 行 is None or 行['ver']!=登记['def']['stateVersion'] else max(行['seq']+1,0)
            地板=需要 if 地板 is None else min(地板,需要)
        if 地板 is None:
            return None
        return max(地板-1,0)

    def 视图检查点(自身,检查点,投影键列表=None):
        '从持久化行直接视图化 wire 值'
        投影值表={}
        选中=None if 投影键列表 is None else set(投影键列表)
        for 登记 in 自身._登记.values():
            定义=登记['def']
            if 定义['wire'] is None:#仅主机
                continue
            单元键=定义['key']
            if 选中 is not None and 单元键 not in 选中:
                continue
            if 单元键 not in 检查点:
                continue
            行=检查点[单元键]
            if 行['ver']!=定义['stateVersion']:
                continue
            状态=行['val']
            校验=定义['stateSchema']
            if 校验 is not None:
                try:
                    状态=校验(状态)
                except (TypeError,ValueError,KeyError):#畸形
                    continue
            投影值表[单元键]=定义['wire']['view'](状态)
        return 投影值表

    def 恢复(自身,检查点,事件列表,基础序号,会话头,继承事件数=0):
        '从检查点与日志后缀恢复快照并刷新检查点'
        结束序号=事件列表[-1]['seq'] if len(事件列表)>0 else 基础序号-1
        投影值表={}
        刷新={}
        for 登记 in 自身._登记.values():
            定义=登记['def']
            行=检查点[定义['key']] if 定义['key'] in 检查点 else None
            可用=(行 is not None and 行['ver']==定义['stateVersion'] and 行['seq']>=基础序号-1 and 行['seq']<=结束序号)
            if (not 可用) and 基础序号>0:#中缀恢复不可行
                raise 会话投影错误('会话投影 '+repr(定义['key'])+' 无法从 seq '+str(基础序号)+' 恢复：检查点行缺失、版本不匹配或超出所给日志末端；请从 seq 0 重读')
            状态=行['val'] if 可用 else 调用投影初态(定义['init'],会话头,继承事件数)
            校验=定义['stateSchema']
            if 可用 and 校验 is not None:
                状态=校验(状态)
            起点=行['seq'] if 可用 else 基础序号-1
            起始索引=起点-基础序号+1
            for 索引 in range(起始索引,len(事件列表)):
                事件=事件列表[索引]
                期望=基础序号+索引
                if 事件 is None or 事件['seq']!=期望:
                    raise 会话投影错误('会话投影 '+repr(定义['key'])+' 无法跨过缺失的 seq '+str(期望)+' 恢复')
                状态=定义['apply'](状态,事件)
            if 定义['wire'] is not None:
                投影值表[定义['key']]=定义['wire']['view'](状态)
            刷新[定义['key']]={'ver':定义['stateVersion'],'seq':结束序号,'val':状态}
        return {'snapshot':{'asOfSeq':结束序号,'values':投影值表},'checkpoint':刷新}

    def 注水(自身,会话,检查点,事件列表,基础序号):
        '把恢复状态装进会话单元缓存'
        #每个单元都已停在日志末端时，直接交出已有视图
        结束序号=事件列表[-1]['seq'] if len(事件列表)>0 else 基础序号-1
        单元表=获取内部数据(会话,'会话投影.单元',None)
        完整=True
        for 登记 in 自身._登记.values():
            令牌=登记['令牌']
            if 单元表 is None or 令牌 not in 单元表:
                完整=False
                break
            当前=单元表[令牌]
            if 当前['observedSeq']!=结束序号:
                完整=False
                break
        if 完整:
            投影值表={}
            for 登记 in 自身._登记.values():
                if 登记['def']['wire'] is None:#仅主机
                    continue
                单元=单元表[登记['令牌']]
                投影值表[登记['def']['key']]=自身._视图单元(登记,单元)
            return {'asOfSeq':结束序号,'values':投影值表}

        #没齐则冷恢复；已经看到更新水位的单元不回退
        恢复结果=自身.恢复(检查点,事件列表,基础序号,会话.header,会话.inheritedEventCount)
        for 登记 in 自身._登记.values():
            单元键=登记['def']['key']
            if 单元键 not in 恢复结果['checkpoint']:
                continue
            行=恢复结果['checkpoint'][单元键]
            令牌=登记['令牌']
            if 单元表 is not None and 令牌 in 单元表:
                当前=单元表[令牌]
                if 当前['observedSeq']>行['seq']:
                    continue
            if 单元表 is None:
                单元表={}
                设置内部数据(会话,'会话投影.单元',单元表)
            单元表[令牌]={'state':行['val'],'observedSeq':行['seq']}
        return 恢复结果['snapshot']

    def _物化单元(自身,会话):
        '把每个登记单元物化到会话当前游标'
        for 登记 in 自身._登记.values():
            自身._单元(登记,会话)

    def _构建单元(自身,定义,会话头,继承事件数,事件列表):
        '从 init 折叠事件前缀'
        状态=调用投影初态(定义['init'],会话头,继承事件数)
        for 事件 in 事件列表:
            状态=定义['apply'](状态,事件)
        末序号=事件列表[-1]['seq'] if len(事件列表)>0 else -1
        return {'state':状态,'observedSeq':末序号,'views':[None,None]}

    def _单元(自身,登记,会话):
        '读取或懒构建单元并推进到会话游标'
        单元表=获取内部数据(会话,'会话投影.单元',None)
        令牌=登记['令牌']
        if 单元表 is not None and 令牌 in 单元表:
            单元=单元表[令牌]
            自身._推进单元(登记['def'],单元,会话.events,会话.seq-1)
        else:
            单元=自身._构建单元(登记['def'],会话.header,会话.inheritedEventCount,会话.events)
            if 单元表 is None:
                单元表={}
            单元表[令牌]=单元
            设置内部数据(会话,'会话投影.单元',单元表)
        return 单元

    def _推进单元(自身,定义,单元,事件列表,直到序号):
        '把已有单元推进到连续前缀末端'
        if 单元['observedSeq']>=直到序号:
            return
        for 序号 in range(单元['observedSeq']+1,直到序号+1):
            事件=事件列表[序号] if 序号<len(事件列表) else None
            if 事件 is None or 事件['seq']!=序号:
                raise 会话投影错误('会话投影 '+repr(定义['key'])+' 无法跨过缺失的 seq '+str(序号)+' 推进')
            下一=定义['apply'](单元['state'],事件)
            if 下一 is not 单元['state']:#状态引用变了
                视图=单元['views'] if 'views' in 单元 else [None,None]#最近两次视图
                单元['views']=视图
                视图[0]=视图[1]
                视图[1]=None#新视图待算
            单元['state']=下一
            单元['observedSeq']=序号

    def _驱动(自身,会话,事件):
        '把一次提交事件过全部登记单元'
        #没见过这条 seq 的单元，先补到事件前一条
        单元表=获取内部数据(会话,'会话投影.单元',None)
        for 登记 in 自身._登记.values():
            令牌=登记['令牌']
            单元=单元表[令牌] if 单元表 is not None and 令牌 in 单元表 else None
            if 单元 is not None and 单元['observedSeq']>=事件['seq']:
                continue
            if 单元 is None:
                前缀=会话.events[:事件['seq']]
                单元=自身._构建单元(登记['def'],会话.header,会话.inheritedEventCount,前缀)
                if 单元表 is None:
                    单元表={}
                单元表[令牌]=单元
                设置内部数据(会话,'会话投影.单元',单元表)
            else:
                自身._推进单元(登记['def'],单元,会话.events,事件['seq']-1)
            先前=单元['state']
            下一=登记['def']['apply'](先前,事件)
            变更=下一 is not 先前
            单元['state']=下一
            单元['observedSeq']=事件['seq']

            #状态换了对象才滑动视图；有人听才算 wire 并通知
            if 变更:
                视图=单元['views'] if 'views' in 单元 else [None,None]#最近两次视图
                单元['views']=视图
                视图[0]=视图[1]
                wire=登记['def']['wire']
                if wire is not None and len(自身._监听)>0:
                    视图[1]=wire['view'](下一)
                    if 视图[0] is not 视图[1]:#视图引用也变了才发布
                        视图值=视图[1]
                        视图校验=wire['viewSchema'] if 'viewSchema' in wire else None
                        if 视图校验 is not None:
                            视图值=视图校验(视图值)
                        for 监听器 in 自身._监听:
                            监听器(会话,登记['def']['key'],视图值,事件['seq'])
                elif wire is not None:
                    视图[1]=None

    def _视图单元(自身,登记,单元):
        '返回 schema 校验后的 wire 视图'
        wire=登记['def']['wire']
        if wire is None:
            raise 会话投影错误('会话投影 '+repr(登记['def']['key'])+' 没有 wire 视图')
        状态=单元['state']
        校验=登记['def']['stateSchema']
        if 校验 is not None:
            状态=校验(状态)
        视图=wire['view'](状态)
        视图校验=wire['viewSchema'] if 'viewSchema' in wire else None
        if 视图校验 is not None:
            return 视图校验(视图)
        return 视图
