'一次性的会话谱系与事件关系追踪辅助'
from dataclasses import dataclass as 数据类
from ....内核.会话 import 折叠表面,是否表面事件,快照会话事件
from ....内核.会话 import 表面错误
from ....模型后端.llm import 结构化克隆
from ..异常 import 会话表面非法,会话事件不存在,会话不存在,会话谱系非法
from ..读取.语料库 import 语料记录

@数据类(frozen=True)
class 事件轻量记录:
    '一条事件的检索用轻量记录。type 是事件类型，不是这条记录的种类'
    会话号:str
    序号:int
    类型:str
    时间:object
    表面:str

    def 成字典(自身):
        '交给别的包时按原键组回'
        return {
            'sessionId':自身.会话号,'seq':自身.序号,'type':自身.类型,
            'time':自身.时间,'surface':自身.表面,
        }

@数据类(frozen=True)
class 事件追踪:
    '一条事件的替换链、被引用源和派生。没有替换者时不写 replacedBy'
    目标:事件轻量记录
    替换链:list
    被替换序号:list
    来源序号:list
    派生序号:list
    替换者:object=None
    有替换者:bool=False

    def 成字典(自身):
        '交给别的包时按原键组回'
        结果={
            'target':自身.目标.成字典(),
            'replacementChain':自身.替换链,
            'replacedEventSeqs':自身.被替换序号,
            'sourceEventSeqs':自身.来源序号,
            'derivedEventSeqs':自身.派生序号,
        }
        if 自身.有替换者:#序号 0 也是合法替换者
            结果['replacedBy']=自身.替换者
        return 结果

@数据类(frozen=True)
class 后代节点:
    '谱系树的一个节点。后代列表在构建时原地追加'
    会话:语料记录
    后代:list

    def 成字典(自身):
        '交给别的包时按原键组回'
        return {
            'session':自身.会话.成字典(),
            'descendants':[节点.成字典() for 节点 in 自身.后代],
        }

@数据类(frozen=True)
class 展开帧:
    '构建后代树时的一帧。后代与节点列表是可变的，帧本身不换'
    会话号:str
    后代:list
    节点:list

@数据类(frozen=True)
class 会话谱系:
    '已知祖先与后代。不完整时带未解析父，完整时带根语料'
    目标:语料记录
    祖先:list
    后代:list
    完整:bool
    根语料:object=None
    未解析父:object=None

    def 成字典(自身):
        '交给别的包时按原键组回'
        结果={
            'target':自身.目标.成字典(),
            'ancestors':[记录.成字典() for 记录 in 自身.祖先],
            'descendants':[节点.成字典() for 节点 in 自身.后代],
            'complete':自身.完整,
        }
        if 自身.完整:#完整才有根
            结果['root']=自身.根语料.成字典()
        else:#父链走出语料
            结果['unresolvedParentId']=自身.未解析父
        return 结果

def 事件记录(会话号,事件列表):
    '用一次规范面折叠给原始事件日志分类'
    return 分析事件日志(会话号,事件列表).记录

def 当前面事件(会话号,事件列表):
    '在校验整份日志后折叠并返回当前模型面'
    分析=分析事件日志(会话号,事件列表)
    结果=[]
    for 序号 in 分析.当前面:
        事件=事件列表[序号] if 序号<len(事件列表) else None
        if 事件 is None or 事件['seq']!=序号 or not 是否表面事件(事件):
            raise 会话表面非法('非法的会话表面：当前节点 '+str(序号)+' 不是表面事件')
        结果.append(快照会话事件(事件))
    return 结果

def 追踪事件(会话号,事件列表,序号):
    '在一次规范面折叠与整份日志校验之后追踪一个目标'
    目标=事件列表[序号] if 序号<len(事件列表) else None
    if 目标 is None or 目标['seq']!=序号:
        raise 会话事件不存在('会话「'+str(会话号)+'」在 seq '+str(序号)+' 没有事件')
    分析=分析事件日志(会话号,事件列表)
    替换链=[]
    替换=分析.被谁替换.get(序号)
    while 替换 is not None:
        替换链.append(替换)
        替换=分析.被谁替换.get(替换)
    派生序号列表=[]
    for 事件 in 事件列表:
        if 事件['seq']<=序号:
            continue
        if 序号 in 事件来源(事件):
            派生序号列表.append(事件['seq'])
    有替换者=序号 in 分析.被谁替换
    return 事件追踪(
        分析.记录[序号],替换链,分析.替换移除.get(序号,[]),
        事件来源(目标),派生序号列表,
        分析.被谁替换[序号] if 有替换者 else None,有替换者,
    )

def 追踪会话(记录列表,会话号):
    '追踪一个目标的已知祖先与递归已知后代'
    索引={记录.会话头['id']:记录 for 记录 in 记录列表}
    if 会话号 not in 索引:
        raise 会话不存在('未找到会话「'+str(会话号)+'」')
    目标=索引[会话号]
    祖先列表=[]
    见过会话={会话号}#用来发现父链成环
    未解析父=None
    # 沿父链走到语料边缘；再次遇到已见会话就当成环
    父号=父会话号(目标)
    while 父号 is not None:
        if 父号 in 见过会话:
            raise 会话谱系非法('会话谱系在「'+str(父号)+'」成环')
        见过会话.add(父号)
        if 父号 not in 索引:
            未解析父=父号
            break
        父记录=索引[父号]
        祖先列表.append(父记录)
        父号=父会话号(父记录)
    # 按创建时刻把直接子收成后代树
    子索引={}
    for 记录 in 记录列表:
        父标识=父会话号(记录)
        if 父标识 is None:
            continue
        子索引.setdefault(父标识,[]).append(记录)
    for 子列表 in 子索引.values():
        子列表.sort(key=后代排序键)
    后代列表=构建后代(子索引,会话号)
    目标副本=克隆记录(目标)
    祖先副本=[克隆记录(记录) for 记录 in 祖先列表]
    # 父标识离开这份语料时，结果标明谱系不完整
    if 未解析父 is not None:
        return 会话谱系(目标副本,祖先副本,后代列表,False,None,未解析父)
    谱系根=克隆记录(祖先列表[-1] if len(祖先列表)>0 else 目标)
    return 会话谱系(目标副本,祖先副本,后代列表,True,谱系根)

def 父会话号(记录):
    '记录头里的父会话 id；无父为 None'
    会话头=记录.会话头
    return 会话头['parentSession'] if 'parentSession' in 会话头 else None

def 后代排序键(记录):
    '后代排序：创建时刻再 id'
    会话头=记录.会话头
    return (会话头['createdAt'],会话头['id'])

def 分析事件日志(会话号,事件列表):
    '一次日志分析：轻量记录、遮蔽关系与当前面序号'
    try:
        折叠=折叠表面(事件列表)
    except 表面错误 as 错误:
        raise 会话表面非法('非法的会话表面：'+str(错误),原因=错误)
    当前序号列表=list(折叠['nodes'])
    当前=set(当前序号列表)
    被谁替换={}
    替换移除={}
    for 替换 in 折叠['replacements']:
        移除列表=替换['shadowedSeqs'] if 'shadowedSeqs' in 替换 else []
        替换移除[替换['seq']]=移除列表
        for 被遮蔽 in 移除列表:
            被谁替换[被遮蔽]=替换['seq']
    记录列表=[]
    for 事件 in 事件列表:
        序号=事件['seq']
        面='current' if 序号 in 当前 else ('shadowed' if 序号 in 被谁替换 else 'log-only')
        记录列表.append(事件轻量记录(会话号,序号,事件['type'],事件['time'],面))
    return 日志分析(记录列表,被谁替换,替换移除,当前序号列表)

def 事件来源(事件):
    '取出被引用源序号；非面事件则空'
    来源序号=事件['sourceEventSeqs'] if 'sourceEventSeqs' in 事件 else []
    return 来源序号 if isinstance(来源序号,list) else []

def 构建后代(子索引,会话号):
    '迭代构建后代树，保持时间顺序'
    后代列表=[]
    栈=[展开帧(会话号,后代列表,子索引.get(会话号,[]))]
    while len(栈)>0:
        帧=栈.pop()
        节点列表=[]
        for 子 in 帧.节点:
            节点=后代节点(克隆记录(子),[])
            节点列表.append(节点)
            帧.后代.append(节点)
        for 节点 in reversed(节点列表):
            标识=节点.会话.会话头['id']
            栈.append(展开帧(标识,节点.后代,子索引.get(标识,[])))
    return 后代列表

def 克隆记录(记录):
    '克隆会话记录的头'
    return 语料记录(结构化克隆(记录.会话头),记录.是否活会话,记录.已持久)

@数据类(frozen=True)
class 日志分析:
    '一次面折叠的完整产物：轻量记录、遮蔽关系与当前面顺序'
    记录:list
    被谁替换:dict
    替换移除:dict
    当前面:list
