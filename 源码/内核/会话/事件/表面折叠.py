'模型可见表面的规范折叠：nodes/contentGeneration/replaceGeneration 是与上游 SessionSurface 对齐的实例字段名，不是英文方法别名'
from __future__ import annotations
lazy from typing import NamedTuple
lazy from ....基础设施.通用工具 import 是否整值数,重载运算符
lazy from ....工具.值 import json值工具
lazy from ..异常 import 表面错误
lazy from .类型 import 会话词表工具
lazy from .信封 import 会话事件
lazy from .已知事件类型 import 已知会话事件类型,消息投影事件类型
lazy from .表面 import 表面查询工具
lazy from .校验 import 事件校验工具

__all__=['表面校验工具','表面视图','表面折叠状态']

class 替换跨度(NamedTuple):
    '一次位置替换在表面上的区间'
    起点下标:int
    终点下标:int
    被遮蔽序号:tuple

class 追加计划(NamedTuple):
    '一条追加事件'
    序号:int

class 替换计划(NamedTuple):
    '一次位置替换'
    序号:int
    起点:int
    终点:int
    起点下标:int
    终点下标:int
    被遮蔽序号:tuple

class 投影计划(NamedTuple):
    '一次插件消息投影'
    投影:dict
    消息:dict

class 待提交计划(NamedTuple):
    '已校验但尚未提交的下一条事件。计划为 None 表示这条事件不改表面'
    事件:会话事件
    期望序号:int
    计划:追加计划|替换计划|投影计划|None

class 事件窗口:
    '按绝对序号寻址的日志窗口。负序号抛，越界取值给 None'
    __slots__=('事件列表','基序号')

    def __init__(自身,事件列表:list,基序号:int=0):
        '记下被观察的日志与它的基序号'
        自身.事件列表=事件列表
        自身.基序号=基序号

    def __len__(自身)->int:
        return len(自身.事件列表)

    def __iter__(自身)->object:
        return iter(自身.事件列表)

    @重载运算符('[]')
    def 取值(自身,序号:int)->会话事件:
        '取绝对序号对应的事件，越界与非法序号都抛'
        if isinstance(序号,bool) or not isinstance(序号,int) or 序号<0:
            raise TypeError('事件序号必须是非负整数')
        下标=序号-自身.基序号
        if 下标<0 or 下标>=len(自身.事件列表):
            raise IndexError(序号)
        return 自身.事件列表[下标]

    @重载运算符('in')
    def 成员检测(自身,序号:object)->bool:
        if isinstance(序号,bool) or not isinstance(序号,int):
            return False
        下标=序号-自身.基序号
        return 0<=下标<len(自身.事件列表)

    def 取(自身,序号:object)->会话事件|None:
        '越界或非法序号给 None，供只做校验的路径使用'
        if 序号 in 自身:
            return 自身[序号]
        return None

class 表面校验工具:
    '事件本地的表面元数据校验。只读事件与日志窗口，不改折叠状态'

    @staticmethod
    def 是位置替换(值:object)->bool:
        '运行时值是否正好是位置替换形态'
        if not isinstance(值,dict) or len(值)!=3:
            return False
        if 'op' not in 值 or 'startSeq' not in 值 or 'endSeq' not in 值:
            return False
        if 值['op']!='replace':
            return False
        return (是否整值数(值['startSeq']) and 值['startSeq']>=0
            and 是否整值数(值['endSeq']) and 值['endSeq']>=0)

    @staticmethod
    def 获取操作(事件:会话事件)->str|dict|None:
        '校验事件本地的表面资格并返回其操作'
        类型=事件.类型
        位置=f'会话事件 {类型!r}'
        if not 表面查询工具.是否可进表面类型(类型):
            #未知可忽略记录保留不透明元数据，不影响历史。
            if 类型 not in 已知会话事件类型 and 事件.可忽略:
                return None
            if 事件.表面操作 is not None:
                raise 表面错误(f'{位置} 不可进表面，不能携带 surfaceOp')
            if 事件.来源 is not None:
                raise 表面错误(f'{位置} 不可进表面，不能携带 sourceEventSeqs')
            return None
        操作=事件.表面操作
        if 操作 is None:
            raise 表面错误(f'{位置} 可进表面，必须带 surfaceOp 标记')
        if 操作=='append':
            return 操作
        if not isinstance(操作,dict) or not 表面校验工具.是位置替换(操作):
            raise 表面错误(f'{位置} 携带了非法 surfaceOp')
        return 操作

    @staticmethod
    def 断言源引用(事件:会话事件,被遮蔽序号:tuple):
        '按先前日志条目与替换区间校验引用的源事件序号'
        原始=事件.来源
        if 事件.类型=='assistant/message' and 原始 is not None:
            raise 表面错误('assistant/message 内嵌其源流水，不能携带 sourceEventSeqs')
        见过的序号=set()
        if 原始 is not None:
            if len(原始)==0:
                raise 表面错误('sourceEventSeqs 不得为空')
            不早源=None
            for 源序号 in 原始:
                if not (是否整值数(源序号) and 源序号>=0):
                    raise 表面错误(f'会话事件 {事件.类型!r} 的 sourceEventSeqs 必须稠密包含非负整数')
                见过的序号.add(源序号)
                if 不早源 is None and 源序号>=事件.序号:
                    不早源=源序号
            if len(见过的序号)!=len(原始):
                raise 表面错误('sourceEventSeqs 不得含重复项')
            if 不早源 is not None:
                raise 表面错误(f'sourceEventSeqs 必须引用更早事件: {不早源} >= 当前 seq {事件.序号}')
        缺少的序号=[]
        for 序号 in 被遮蔽序号:
            if 序号 not in 见过的序号:
                缺少的序号.append(序号)
        if len(缺少的序号)>0:
            缺文=', '.join(str(缺少项) for 缺少项 in 缺少的序号)
            raise 表面错误('表面替换: sourceEventSeqs 必须包含每个被遮蔽的表面节点；缺少 '+缺文)

    @staticmethod
    def 定位区间(节点序号:list,操作:dict)->替换跨度:
        '在给定节点序列里定位一段替换区间，不改折叠状态'
        try:
            起点下标=节点序号.index(操作['startSeq'])
        except ValueError:
            raise 表面错误(f'表面替换: 起点 seq {操作["startSeq"]} 不在表面中')
        try:
            终点下标=节点序号.index(操作['endSeq'])
        except ValueError:
            raise 表面错误(f'表面替换: 终点 seq {操作["endSeq"]} 不在表面中')
        if 起点下标>终点下标:
            raise 表面错误(
                f'表面替换: 起点 seq {操作["startSeq"]}（下标 {起点下标}）'
                f'在终点 seq {操作["endSeq"]}（下标 {终点下标}）之后'
            )
        return 替换跨度(起点下标,终点下标,tuple(节点序号[起点下标:终点下标+1]))

    @staticmethod
    def 断言工具结果改写(事件:会话事件,被遮蔽序号:tuple,窗口:事件窗口):
        '把工具结果替换限制为只改当前一条结果的内容'
        if 事件.类型!='tool/result':
            return
        if len(被遮蔽序号)!=1:
            raise 表面错误('tool/result 表面替换必须恰好改写一个当前节点')
        for 原序号 in 被遮蔽序号:
            原事件=窗口.取(原序号)
            if 原事件 is None or 原事件.类型!='tool/result':
                raise 表面错误('tool/result 表面替换必须对准当前 tool/result')
            原载荷=dict(原事件.数据)
            新载荷=dict(事件.数据)
            原结果=原事件.数据['message']['content'][0]
            新结果=事件.数据['message']['content'][0]
            原消息=dict(原事件.数据['message'])
            原块=dict(原结果)
            原块['content']=None
            原消息['content']=[原块]
            原载荷['message']=原消息
            新消息=dict(事件.数据['message'])
            新块=dict(新结果)
            新块['content']=None
            新消息['content']=[新块]
            新载荷['message']=新消息
            if not json值工具.深相等json(原载荷,新载荷):
                raise 表面错误('tool/result 表面替换只许改 content')

    @staticmethod
    def 断言系统头改写(事件:会话事件,节点序号:list,起点下标:int,被遮蔽序号:tuple,窗口:事件窗口):
        '保护表面节点 0 上的系统提示'
        if 起点下标!=0:
            return
        头序号=节点序号[0]
        头=窗口.取(头序号)
        if 头 is None or 头.类型!='system/message':
            return
        if 事件.类型!='system/message' or len(被遮蔽序号)!=1:
            raise 表面错误('表面替换: 节点 0 持有系统提示，只能由恰好覆盖该节点的 system/message 改写')

    @staticmethod
    def 断言开发者头(事件:会话事件,窗口:事件窗口):
        '把工具追加对到更早的不可变 request/header'
        if 事件.类型!='developer/message':
            return
        事件校验工具.断言数据(事件,f'developer/message seq {事件.序号}')
        数据=事件.数据
        if 'headerSeq' not in 数据:
            return
        头序号=数据['headerSeq']
        头事件=窗口.取(头序号)
        if 头序号>=事件.序号 or 头事件 is None or 头事件.类型!='request/header':
            raise 表面错误('developer/message 的 headerSeq 必须引用更早的 request/header')
        头载荷=头事件.数据
        头=头载荷.get('header') if 会话词表工具.是否普通记录(头载荷) else None
        工具表=头.get('tools') if 会话词表工具.是否普通记录(头) and isinstance(头.get('tools'),list) else []
        内容=数据['message']['content'] if 会话词表工具.是否普通记录(数据.get('message')) and 'content' in 数据['message'] else []
        for 块 in 内容:
            if not 会话词表工具.是否普通记录(块) or 块.get('type')!='tool-addition':
                continue
            名=块.get('toolName')
            定义列表=[工具 for 工具 in 工具表 if 会话词表工具.是否普通记录(工具) and 工具.get('name')==名]
            if len(定义列表)!=1:
                raise 表面错误(f'tool-addition {名!r} 必须在 headerSeq {头序号} 中恰好点名一个工具')
            定义=定义列表[0]
            if not isinstance(定义.get('description'),str) or not 会话词表工具.是否普通记录(定义.get('parameters')):
                raise 表面错误(f'tool-addition {名!r} 需要 headerSeq {头序号} 中的完整工具定义')
            if 'deferLoading' in 定义 and 定义['deferLoading'] is not True:
                raise 表面错误('developer/message 引用的工具 deferLoading 若存在则必须为 true')

    @staticmethod
    def 校验表面元数据(事件:会话事件)->str|dict|None:
        '校验一条事件的表面元数据，不检查其是否属于某日志或表面'
        操作=表面校验工具.获取操作(事件)
        if 操作 is not None and 操作!='append':
            if 操作['startSeq']>=事件.序号 or 操作['endSeq']>=事件.序号:
                raise 表面错误(f'seq {事件.序号} 处的表面替换: startSeq 与 endSeq 必须引用更早事件')
        if 操作 is not None:
            表面校验工具.断言源引用(事件,())
        return 操作

class 表面折叠状态:
    '''一次表面折叠的节点序列、代数与插件投影消息。

    节点序号按模型可见顺序排列；替换代数只数位置替换，内容代数还数插件改写
    '''
    __slots__=('节点序号','替换代数','内容代数','投影消息','已用投影')

    def __init__(自身):
        '从空表面开始'
        自身.节点序号=[]
        自身.替换代数=0
        自身.内容代数=0
        自身.投影消息={}
        自身.已用投影=[]

    def 计划事件(自身,事件:会话事件,期望序号:int,窗口:事件窗口,投影列表:list)->追加计划|替换计划|投影计划|None:
        '在回放边界校验一条事件，并准备其原子折叠变迁。投影列表为插件拥有的纯解释器'
        #序号必须连续，开发者消息先对上它点名的头
        if 事件.序号!=期望序号:
            raise 表面错误(f'会话事件 seq {事件.序号} 不连续；期望 {期望序号}')
        表面操作=表面校验工具.校验表面元数据(事件)
        表面校验工具.断言开发者头(事件,窗口)
        类型=事件.类型
        投影=None
        for 候选 in 投影列表:
            if 候选['type']==类型:
                投影=候选
                break
        #有投影就交给插件。消息事件没有投影则不能折叠
        if 投影 is not None:
            上下文={
                'nodes':自身.节点序号,
                'events':窗口.事件列表,
                'baseSeq':窗口.基序号,
                'messages':dict(自身.投影消息),
            }
            return 投影计划(投影,投影['project'](事件,上下文))
        if 类型 in 消息投影事件类型:
            raise 表面错误(f'会话事件 {类型!r} 需要消息投影；加载其归属插件或提供投影定义')
        if 表面操作 is None:
            return None
        if 表面操作=='append':
            return 追加计划(事件.序号)
        #替换要核对被盖住的源事件，通过后才给出计划
        区间=表面校验工具.定位区间(自身.节点序号,表面操作)
        表面校验工具.断言源引用(事件,区间.被遮蔽序号)
        表面校验工具.断言工具结果改写(事件,区间.被遮蔽序号,窗口)
        表面校验工具.断言系统头改写(事件,自身.节点序号,区间.起点下标,区间.被遮蔽序号,窗口)
        return 替换计划(
            事件.序号,
            表面操作['startSeq'],
            表面操作['endSeq'],
            区间.起点下标,
            区间.终点下标,
            区间.被遮蔽序号,
        )

    def 应用计划(自身,计划:追加计划|替换计划|投影计划|None)->dict|None:
        '提交一条先前已校验的表面变迁'
        match 计划:
            case None:
                return None
            case 追加计划(序号=序号):
                自身.节点序号.append(序号)
                return None
            case 替换计划(序号=序号,起点=起点,终点=终点,起点下标=起点下标,终点下标=终点下标,被遮蔽序号=被遮蔽序号):
                自身.节点序号[起点下标:终点下标+1]=[序号]
                自身.替换代数+=1
                自身.内容代数+=1
                return {
                    'seq':序号,
                    'start':起点,
                    'end':终点,
                    'shadowedSeqs':list(被遮蔽序号),
                }
            case 投影计划(投影=投影,消息=消息):
                for 序号,消息项 in 消息.items():
                    自身.投影消息[序号]=消息项
                自身.已用投影.append(投影)
                自身.内容代数+=1
                return None

    def 应用事件(自身,事件:会话事件,期望序号:int,窗口:事件窗口,投影列表:list)->dict|None:
        '应用一条事件，仅在发生替换时返回替换元数据'
        return 自身.应用计划(自身.计划事件(事件,期望序号,窗口,投影列表))

    def 派生消息(自身,事件:会话事件)->dict|None:
        '把已提交消息投影应用到一条事件'
        return 表面查询工具.事件派生消息(事件,自身.投影消息)

    @staticmethod
    def 折叠(事件列表:list,投影列表:list|None=None)->dict:
        '经规范表面折叠回放一份完整会话日志。投影列表为插件拥有的纯解释器'
        if 投影列表 is None:
            投影列表=[]
        状态=表面折叠状态()
        窗口=事件窗口(事件列表,0)
        替换列表=[]
        下标=0
        for 事件 in 窗口:
            替换=状态.应用事件(事件,下标,窗口,投影列表)
            if 替换 is not None:
                替换列表.append(替换)
            下标+=1
        return {'nodes':list(状态.节点序号),'replacements':替换列表,'projectedMessages':dict(状态.投影消息)}

class 表面视图:
    '增量有序表面视图与追加边界校验器'

    def __init__(自身,日志:list,基序号:int=0,投影列表:list|None=None):
        '连续完整日志或已加载事件窗口。投影列表为活借用的解释器'
        if 投影列表 is None:
            投影列表=[]
        自身._窗口=事件窗口(日志,基序号)
        自身._投影列表=投影列表
        自身._状态=表面折叠状态()
        自身._上次处理序号=基序号-1
        自身._待提交=None

    def 校验下一条(自身,事件:会话事件):
        '校验下一个候选，不改已提交表面'
        自身._刷新()
        期望序号=自身._窗口.基序号+len(自身._窗口)
        自身._待提交=待提交计划(
            事件,期望序号,自身._状态.计划事件(事件,期望序号,自身._窗口,自身._投影列表),
        )

    @property
    def replaceGeneration(自身)->int:
        '已折叠位置替换的单调计数'
        自身._刷新()
        return 自身._状态.替换代数

    @property
    def contentGeneration(自身)->int:
        '已提交替换与插件拥有消息改写的单调计数'
        自身._刷新()
        return 自身._状态.内容代数

    def 派生事件消息(自身,事件:会话事件)->dict|None:
        '把已提交消息投影应用到一条事件'
        自身._刷新()
        return 自身._状态.派生消息(事件)

    @property
    def nodes(自身)->list:
        '模型可见顺序的表面事件序号'
        自身._刷新()
        return 自身._状态.节点序号

    def _刷新(自身):
        '读之前的两件事：先确认用过的投影仍活着，再追上新增事件。顺序不能反'
        自身._断言投影()
        if 自身._上次处理序号<自身._窗口.基序号+len(自身._窗口)-1:
            自身._追上增量()

    def _追上增量(自身):
        '折叠自上次访问以来追加的事件'
        末序号=自身._窗口.基序号+len(自身._窗口)-1
        序号=自身._上次处理序号+1
        while 序号<=末序号:
            事件=自身._窗口[序号]
            待提交=自身._待提交
            if 待提交 is not None and 待提交.事件 is 事件 and 待提交.期望序号==序号:
                自身._状态.应用计划(待提交.计划)
            else:
                自身._状态.应用事件(事件,序号,自身._窗口,自身._投影列表)
            if 待提交 is not None and 待提交.期望序号<=序号:
                自身._待提交=None
            自身._上次处理序号=序号
            序号+=1

    def _断言投影(自身):
        '已用定义被卸下则拒绝继续派生'
        候选=自身._待提交
        待用=None
        if 候选 is not None:
            if 候选.期望序号 in 自身._窗口 and 自身._窗口[候选.期望序号] is 候选.事件:
                待用=候选.计划
        已用=list(自身._状态.已用投影)
        if 待用 is not None and isinstance(待用,投影计划):
            已用.append(待用.投影)
        for 投影 in 已用:
            if not any(项 is 投影 for 项 in 自身._投影列表):
                raise 表面错误(f'消息投影 {投影["type"]!r} 已被卸下或替换；请带它的归属插件重新加载会话')
