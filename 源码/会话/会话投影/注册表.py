from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy from ...基础设施.通用工具 import 获取内部数据,设置内部数据,是否整值数
lazy from ...依赖.cordis import 服务
lazy from ...模型后端.llm import 调用配置工具#落盘前分离克隆
lazy from .异常 import 会话投影错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话,会话事件

################################ 登记声明 ################################
class 投影定义:
    '一个投影单元的全部声明；回调由域包提供，本类只承载引用不做值包装'
    def __init__(自身,键:str,状态版本:int,状态校验:可调用|None,初态:可调用,应用:可调用,生成视图:可调用|None=None,校验视图:可调用|None=None):
        '收下一份单元声明。状态版本必须是非负整数'
        if not 是否整值数(状态版本) or 状态版本<0:
            raise 会话投影错误(f'会话投影 {键!r} 的 stateVersion 必须是非负整数，实际为 {状态版本}')
        自身.键=键
        自身.状态版本=状态版本
        自身.状态校验=状态校验#持久化状态校验，None 表示不校验
        自身.初态=初态#(会话头,继承事件数)→状态
        自身.应用=应用#(状态,一条事件)→状态
        自身.生成视图=生成视图#状态→wire 原值，None 表示仅主机
        自身.校验视图=校验视图#wire 原值校验，None 表示不校验

    def 生成初态(自身,会话头:dict,继承事件数:int)->object:
        '按初态回调的形参个数决定传几项；JS 会丢掉函数没声明的实参'
        代码=getattr(自身.初态,'__code__',None)#普通函数才有
        if 代码 is None:
            return 自身.初态(会话头,继承事件数)
        个数=代码.co_argcount#声明的位置参数个数，含默认值
        if 代码.co_flags&0x04 or 个数>=2:#*位置参数或至少两个形参
            return 自身.初态(会话头,继承事件数)
        if 个数==1:
            return 自身.初态(会话头)
        return 自身.初态()#空初态不读元数据

    def 生成原值(自身,状态:object)->object:
        '算一条 wire 原值；发布前比较引用就靠它'
        return 自身.生成视图(状态)

    def 校验原值(自身,原值:object)->object:
        '出口校验；没有校验器就原样放行'
        return 原值 if 自身.校验视图 is None else 自身.校验视图(原值)

class 注册句柄:
    '一条投影登记或变更订阅的拆除句柄；可调用，旧调用方仍能当拆除器直接用'
    def __init__(自身,拆除:可调用):
        '收下纤程给的拆除器'
        自身._拆除=拆除

    def 拆除(自身):
        '拆除这条登记；纤程的拆除器本身重复调用是空操作'
        自身._拆除()

    def __call__(自身):
        '旧调用方把登记结果当拆除器直接调用'
        自身.拆除()

class 登记项:
    '一个投影键上的共享登记；引用数归零即从表里删掉'
    def __init__(自身,定义:投影定义):
        '建立一条引用数为 1 的登记'
        自身.定义=定义
        自身.令牌=object()#单元表的键，按对象身份区分不同登记代
        自身.引用数=1

    def 增加引用(自身):
        '多一个持有者共享同一登记'
        自身.引用数+=1

    def 释放引用(自身)->bool:
        '少一个持有者；返回引用是否已归零'
        自身.引用数-=1
        return 自身.引用数==0

################################ 折叠单元 ################################
class 投影单元:
    '一个登记单元在一个会话上的折叠状态与最近两次 wire 原值'
    def __init__(自身,状态:object,已见序号:int):
        '以已折好的状态与水位建立单元'
        自身.状态=状态
        自身.已见序号=已见序号
        自身.上一原值=None#上一次算出的 wire 原值，用来抑制重复发布
        自身.当前原值=None#本次状态的原值，还没算或已发布

    @classmethod
    def 从初态(类,定义:投影定义,会话头:dict,继承事件数:int)->投影单元:
        '空日志的单元：初态与 -1 水位'
        return 类(定义.生成初态(会话头,继承事件数),-1)

    @classmethod
    def 折叠前缀(类,定义:投影定义,会话头:dict,继承事件数:int,事件列表:object)->投影单元:
        '从初态折进事件前缀'
        单元=类.从初态(定义,会话头,继承事件数)
        for 事件 in 事件列表:
            单元.应用(定义,事件)
        return 单元

    def 应用(自身,定义:投影定义,事件:会话事件)->bool:
        '折进一条事件；状态引用变了就滑动原值缓冲并返回真'
        下一=定义.应用(自身.状态,事件)
        变更=下一 is not 自身.状态#无关事件必须原样交回引用
        if 变更:
            自身.上一原值=自身.当前原值
            自身.当前原值=None#新状态的原值待算
        自身.状态=下一
        自身.已见序号=事件.序号
        return 变更

    def 推进(自身,定义:投影定义,事件列表:object,直到序号:int):
        '把单元推进到连续前缀末端；缺事件即抛'
        if 自身.已见序号>=直到序号:
            return
        for 序号 in range(自身.已见序号+1,直到序号+1):
            事件=事件列表[序号] if 序号<len(事件列表) else None
            if 事件 is None or 事件.序号!=序号:
                raise 会话投影错误(f'会话投影 {定义.键!r} 无法跨过缺失的 seq {序号} 推进')
            自身.应用(定义,事件)

    def 计算视图(自身,定义:投影定义)->object:
        '状态先过状态校验，再算并校验 wire 值'
        状态=自身.状态
        if 定义.状态校验 is not None:
            状态=定义.状态校验(状态)
        return 定义.校验原值(定义.生成原值(状态))

################################ 会话单元表 ################################
class 单元表:
    '一个会话上按登记令牌存放的折叠单元'
    def __init__(自身):
        '空表'
        自身._单元={}

    @staticmethod
    def 已有表(会话:会话)->单元表|None:
        '只读会话上已经建好的单元表，没有则为 None'
        return 获取内部数据(会话,'会话投影.单元',None)

    @staticmethod
    def 会话表(会话:会话)->单元表:
        '取会话上的单元表，没有就建一个'
        表=获取内部数据(会话,'会话投影.单元',None)
        if 表 is None:
            表=单元表()
            设置内部数据(会话,'会话投影.单元',表)
        return 表

    def 取(自身,令牌:object)->投影单元|None:
        '该令牌的单元，没有则为 None'
        return 自身._单元.get(令牌)

    def 放(自身,令牌:object,单元:投影单元):
        '写入一个令牌的单元'
        自身._单元[令牌]=单元

################################ 服务 ################################
class 会话投影注册表(服务):
    '订阅 session/event，急切折叠每个登记单元'
    def __init__(自身,上下文:上下文):
        '创建并安装注册表'
        super().__init__(上下文,'sessionProjections')
        自身._登记表={}
        自身._监听=set()
        上下文.监听('session/created',自身._收到创建)
        上下文.监听('session/event',自身._收到事件)

    def _收到创建(自身,派发对象:object,会话:会话):
        '新会话 seq=0 时为每个已登记单元播种初始状态'
        if 会话.seq!=0:#只处理空日志创建
            return
        单元存储表=单元表.已有表(会话)
        for 登记 in 自身._登记表.values():
            if 单元存储表 is not None and 单元存储表.取(登记.令牌) is not None:
                continue
            单元=投影单元.从初态(登记.定义,会话.header,会话.inheritedEventCount)
            单元存储表=单元表.会话表(会话)#缺单元才建表
            单元存储表.放(登记.令牌,单元)

    def _收到事件(自身,派发对象:object,会话:会话,事件:会话事件):
        '每个提交事件驱动全部单元'
        自身._驱动(会话,事件)

    def 登记(自身,定义:投影定义)->注册句柄:
        '登记一个域投影单元；返回拆除句柄'
        if type(定义) is not 投影定义:
            raise 会话投影错误('会话投影登记需要投影定义')
        投影=定义
        #同一键共享登记；版本不一致就拒绝，引用归零才删键
        def 效果体()->可调用:
            '登记或增加引用；拆除时减引用'
            既有=自身._登记表.get(投影.键)
            if 既有 is None:
                自身._登记表[投影.键]=登记项(投影)
            else:
                if 既有.定义.状态版本!=投影.状态版本:
                    版本=既有.定义.状态版本
                    新版本=投影.状态版本
                    提示=f'会话投影键 {投影.键!r} 已按 stateVersion {版本} 登记'
                    raise 会话投影错误(提示+f'；拒绝与 stateVersion {新版本} 共享')
                既有.增加引用()
            def 拆除():
                '最后一个引用离开时删除键'
                当前=自身._登记表.get(投影.键)
                if 当前 is None:
                    return
                if 当前.释放引用():
                    del 自身._登记表[投影.键]
            return 拆除
        return 注册句柄(自身.ctx.副作用(效果体,'sessionProjections.register()'))

    def 变更时(自身,监听器:可调用)->注册句柄:
        '订阅变更馈送；返回拆除句柄'
        def 效果体()->可调用:
            '加入并拆除时移除监听器'
            自身._监听.add(监听器)
            def 拆除():
                '移除监听器'
                自身._监听.discard(监听器)
            return 拆除
        return 注册句柄(自身.ctx.副作用(效果体,'sessionProjections.onChanged()'))

    def 状态(自身,会话:会话,键:str)->object:
        '读取一个单元在会话游标处的主机状态'
        登记=自身._登记表.get(键)
        if 登记 is None:
            return None
        自身._物化单元(会话)
        return 自身._单元(登记,会话).状态

    def 快照(自身,会话:会话,投影键列表:list|None=None)->dict:
        '读取每个已登记客户端可见单元在当前水位的一致切面'
        选中=自身._选中键集(投影键列表)
        投影值表={}
        自身._物化单元(会话)
        for 登记 in 自身._登记表.values():
            定义=登记.定义
            if 定义.生成视图 is None:#仅主机
                continue
            if 选中 is not None and 定义.键 not in 选中:
                continue
            投影值表[定义.键]=自身._单元(登记,会话).计算视图(定义)
        return {'asOfSeq':会话.seq-1,'values':投影值表}

    def 缓存快照(自身,会话:会话,投影键列表:list|None=None)->dict|None:
        '只读已物化客户端可见单元，不折叠历史'
        选中=自身._选中键集(投影键列表)
        单元存储表=单元表.已有表(会话)
        if 单元存储表 is None:
            return None
        投影值表={}
        水位=None
        for 登记 in 自身._登记表.values():
            定义=登记.定义
            if 定义.生成视图 is None:#仅主机
                continue
            if 选中 is not None and 定义.键 not in 选中:
                continue
            单元=单元存储表.取(登记.令牌)
            if 单元 is None:
                continue
            投影值表[定义.键]=单元.计算视图(定义)
            水位=单元.已见序号 if 水位 is None else min(水位,单元.已见序号)
        if 水位 is None:
            return None
        return {'asOfSeq':水位,'values':投影值表}

    def 检查点(自身,会话:会话)->dict:
        '每个已登记单元在当前水位的可持久化行'
        检查点行表={}
        for 登记 in 自身._登记表.values():
            单元=自身._单元(登记,会话)
            定义=登记.定义
            检查点行={'ver':定义.状态版本,'seq':单元.已见序号,'val':调用配置工具.结构化克隆(单元.状态)}#分离克隆
            检查点行表[定义.键]=检查点行
        return 检查点行表

    def 恢复地板(自身,检查点:dict)->int|None:
        '返回 persistence readFrom 应使用的 seq（比可用水位低 1）'
        地板=None
        for 登记 in 自身._登记表.values():
            定义=登记.定义
            行=检查点[定义.键] if 定义.键 in 检查点 else None
            需要=0 if 行 is None or 行['ver']!=定义.状态版本 else max(行['seq']+1,0)
            地板=需要 if 地板 is None else min(地板,需要)
        if 地板 is None:
            return None
        return max(地板-1,0)

    def 视图检查点(自身,检查点:dict,投影键列表:list|None=None)->dict:
        '从持久化行直接视图化 wire 值'
        选中=自身._选中键集(投影键列表)
        投影值表={}
        for 登记 in 自身._登记表.values():
            定义=登记.定义
            if 定义.生成视图 is None:#仅主机
                continue
            if 选中 is not None and 定义.键 not in 选中:
                continue
            if 定义.键 not in 检查点:
                continue
            行=检查点[定义.键]
            if 行['ver']!=定义.状态版本:
                continue
            状态=行['val']
            if 定义.状态校验 is not None:
                try:
                    状态=定义.状态校验(状态)
                except (TypeError,ValueError,KeyError):#畸形行跳过
                    continue
            投影值表[定义.键]=定义.生成原值(状态)
        return 投影值表

    def 恢复(自身,检查点:dict,事件列表:list,基础序号:int,会话头:dict,继承事件数:int=0)->dict:
        '从检查点与日志后缀恢复快照并刷新检查点'
        结束序号=事件列表[-1].序号 if len(事件列表)>0 else 基础序号-1
        投影值表={}
        刷新={}
        for 登记 in 自身._登记表.values():
            定义=登记.定义
            行=检查点[定义.键] if 定义.键 in 检查点 else None
            可用=(行 is not None and 行['ver']==定义.状态版本
                  and 行['seq']>=基础序号-1 and 行['seq']<=结束序号)
            if (not 可用) and 基础序号>0:#中缀恢复不可行
                提示=f'会话投影 {定义.键!r} 无法从 seq {基础序号} 恢复'
                raise 会话投影错误(提示+'：检查点行缺失、版本不匹配或超出所给日志末端；请从 seq 0 重读')
            状态=行['val'] if 可用 else 定义.生成初态(会话头,继承事件数)
            if 可用 and 定义.状态校验 is not None:
                状态=定义.状态校验(状态)
            起点=行['seq'] if 可用 else 基础序号-1
            起始索引=起点-基础序号+1
            for 索引 in range(起始索引,len(事件列表)):
                事件=事件列表[索引]
                期望=基础序号+索引
                if 事件 is None or 事件.序号!=期望:
                    raise 会话投影错误(f'会话投影 {定义.键!r} 无法跨过缺失的 seq {期望} 恢复')
                状态=定义.应用(状态,事件)
            if 定义.生成视图 is not None:
                投影值表[定义.键]=定义.生成原值(状态)
            刷新[定义.键]={'ver':定义.状态版本,'seq':结束序号,'val':状态}
        return {'snapshot':{'asOfSeq':结束序号,'values':投影值表},'checkpoint':刷新}

    def 注水(自身,会话:会话,检查点:dict,事件列表:list,基础序号:int)->dict:
        '把恢复状态装进会话单元缓存'
        #每个单元都已停在日志末端时，直接交出已有视图
        结束序号=事件列表[-1].序号 if len(事件列表)>0 else 基础序号-1
        已有表=单元表.已有表(会话)
        完整=True
        for 登记 in 自身._登记表.values():
            if 已有表 is None:
                完整=False
                break
            单元=已有表.取(登记.令牌)
            if 单元 is None or 单元.已见序号!=结束序号:
                完整=False
                break
        if 完整:
            投影值表={}
            for 登记 in 自身._登记表.values():
                定义=登记.定义
                if 定义.生成视图 is None:#仅主机
                    continue
                投影值表[定义.键]=已有表.取(登记.令牌).计算视图(定义)
            return {'asOfSeq':结束序号,'values':投影值表}

        #没齐则冷恢复；已经看到更新水位的单元不回退
        恢复结果=自身.恢复(检查点,事件列表,基础序号,会话.header,会话.inheritedEventCount)
        for 登记 in 自身._登记表.values():
            定义=登记.定义
            if 定义.键 not in 恢复结果['checkpoint']:
                continue
            行=恢复结果['checkpoint'][定义.键]
            当前=已有表.取(登记.令牌) if 已有表 is not None else None
            if 当前 is not None and 当前.已见序号>行['seq']:
                continue
            单元表.会话表(会话).放(登记.令牌,投影单元(行['val'],行['seq']))
        return 恢复结果['snapshot']

    def _物化单元(自身,会话:会话):
        '把每个登记单元物化到会话当前游标'
        for 登记 in 自身._登记表.values():
            自身._单元(登记,会话)

    def _单元(自身,登记:登记项,会话:会话)->投影单元:
        '读取或懒构建单元并推进到会话游标'
        单元存储表=单元表.会话表(会话)
        单元=单元存储表.取(登记.令牌)
        if 单元 is None:
            单元=投影单元.折叠前缀(登记.定义,会话.header,会话.inheritedEventCount,会话.events)
            单元存储表.放(登记.令牌,单元)
        else:
            单元.推进(登记.定义,会话.events,会话.seq-1)
        return 单元

    def _驱动(自身,会话:会话,事件:会话事件):
        '把一次提交事件过全部登记单元'
        #没见过这条 seq 的单元，先补到事件前一条
        单元存储表=单元表.已有表(会话)
        for 登记 in 自身._登记表.values():
            定义=登记.定义
            单元=None if 单元存储表 is None else 单元存储表.取(登记.令牌)
            if 单元 is not None and 单元.已见序号>=事件.序号:
                continue
            if 单元 is None:
                前缀=会话.events[:事件.序号]
                单元=投影单元.折叠前缀(定义,会话.header,会话.inheritedEventCount,前缀)
                单元存储表=单元表.会话表(会话)
                单元存储表.放(登记.令牌,单元)
            else:
                单元.推进(定义,会话.events,事件.序号-1)
            if not 单元.应用(定义,事件):
                continue
            #状态换了对象才算 wire；没人听就不算，槽位照旧留空
            if 定义.生成视图 is None or len(自身._监听)==0:
                continue
            单元.当前原值=定义.生成原值(单元.状态)
            if 单元.上一原值 is 单元.当前原值:#原值引用没变就不发布
                continue
            视图值=定义.校验原值(单元.当前原值)
            for 监听器 in 自身._监听:
                监听器(会话,定义.键,视图值,事件.序号)

    @staticmethod
    def _选中键集(投影键列表:list|None)->set|None:
        '把调用方的键选择收成集合；None 表示全部'
        return None if 投影键列表 is None else set(投影键列表)
