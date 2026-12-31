'一次性的会话谱系与事件关系追踪辅助'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ....内核.会话 import 表面折叠状态,表面查询工具,会话事件工具
lazy from ....内核.会话 import 表面错误
lazy from ..异常 import 会话表面非法,会话事件不存在,会话不存在,会话谱系非法
lazy from ..读取.语料库 import 语料记录
if 仅类型检查:
    from ....内核.会话 import 会话事件


################################ 事件记录 ################################
@数据类(frozen=True)
class 事件轻量记录:
    '一条事件的检索用轻量记录。type 是事件类型，不是这条记录的种类'
    会话号:str
    序号:int
    类型:str
    时间:object
    表面:str

    def 转字典(自身)->dict:
        '交给别的包时按原键组回'
        return {
            'sessionId':自身.会话号,'seq':自身.序号,'type':自身.类型,
            'time':自身.时间,'surface':自身.表面,
        }


@数据类(frozen=True)
class 事件追踪:
    '一条事件的替换链、被引用源和派生。没有替换者时不写 replacedBy'
    目标:事件轻量记录
    替换链:tuple
    被替换序号:tuple
    来源序号:tuple
    派生序号:tuple
    替换者:object=None
    有替换者:bool=False

    def 转字典(自身)->dict:
        '交给别的包时按原键组回'
        结果={
            'target':自身.目标.转字典(),
            'replacementChain':list(自身.替换链),
            'replacedEventSeqs':list(自身.被替换序号),
            'sourceEventSeqs':list(自身.来源序号),
            'derivedEventSeqs':list(自身.派生序号),
        }
        if 自身.有替换者:#序号 0 也是合法替换者
            结果['replacedBy']=自身.替换者
        return 结果


################################ 谱系 ################################
@数据类(frozen=True)
class 后代节点:
    '谱系树的一个节点。后代在构建完成后是定长的'
    会话:语料记录
    后代:tuple

    def 转字典(自身)->dict:
        '交给别的包时按原键组回'
        return {
            'session':自身.会话.转字典(),
            'descendants':[节点.转字典() for 节点 in 自身.后代],
        }


class 会话谱系:
    '已知祖先与后代。两个变体分别带根语料或未解析父'


@数据类(frozen=True)
class 完整谱系(会话谱系):
    '父链走完的谱系，带最顶端的根语料'
    目标:语料记录
    祖先:tuple
    后代:tuple
    根语料:语料记录

    def 转字典(自身)->dict:
        '交给别的包时按原键组回，完整才有 root'
        return {
            'target':自身.目标.转字典(),
            'ancestors':[记录.转字典() for 记录 in 自身.祖先],
            'descendants':[节点.转字典() for 节点 in 自身.后代],
            'complete':True,
            'root':自身.根语料.转字典(),
        }


@数据类(frozen=True)
class 不完整谱系(会话谱系):
    '父链走出这份语料的谱系，带第一个看不见的父标识'
    目标:语料记录
    祖先:tuple
    后代:tuple
    未解析父:object

    def 转字典(自身)->dict:
        '交给别的包时按原键组回，不完整只给未解析父'
        return {
            'target':自身.目标.转字典(),
            'ancestors':[记录.转字典() for 记录 in 自身.祖先],
            'descendants':[节点.转字典() for 节点 in 自身.后代],
            'complete':False,
            'unresolvedParentId':自身.未解析父,
        }


################################ 日志分析 ################################
@数据类(frozen=True)
class 日志分析:
    '一次面折叠的完整产物：轻量记录、替换关系与当前面顺序'
    记录:tuple
    替换关系:tuple
    当前面:tuple

    @classmethod
    def 分析(类,会话号:str,事件列表:tuple|list)->日志分析:
        '折叠一次面，并把每条事件归到当前面、被遮蔽或只在日志里'
        try:
            折叠=表面折叠状态.折叠(事件列表)
        except 表面错误 as 错误:
            raise 会话表面非法('非法的会话表面：'+str(错误),原因=错误)
        当前序号列表=tuple(折叠['nodes'])
        当前=set(当前序号列表)
        替换关系=[]
        被遮蔽集合=set()
        for 替换 in 折叠['replacements']:
            移除列表=tuple(替换['shadowedSeqs'] if 'shadowedSeqs' in 替换 else [])
            替换关系.append((替换['seq'],移除列表))
            for 被遮蔽 in 移除列表:
                被遮蔽集合.add(被遮蔽)
        记录列表=[]
        for 事件 in 事件列表:
            序号=事件.序号
            面='current' if 序号 in 当前 else ('shadowed' if 序号 in 被遮蔽集合 else 'log-only')
            记录列表.append(事件轻量记录(会话号,序号,事件.类型,事件.时间戳,面))
        return 类(tuple(记录列表),tuple(替换关系),当前序号列表)

    def 替换者(自身,序号:int)->int|None:
        '该序号被哪一条替换事件遮蔽；没被遮蔽时为空'
        for 替换序号,移除列表 in 自身.替换关系:
            if 序号 in 移除列表:
                return 替换序号
        return None

    def 移除列表(自身,序号:int)->tuple:
        '该替换事件自己遮蔽掉的序号'
        for 替换序号,移除列表 in 自身.替换关系:
            if 替换序号==序号:
                return 移除列表
        return ()

    def 当前面事件(自身,事件列表:tuple|list)->list:
        '按当前面顺序取出脱离的表面事件；序号对不上即拒绝'
        结果=[]
        for 序号 in 自身.当前面:
            事件=事件列表[序号] if 序号<len(事件列表) else None
            if 事件 is None or 事件.序号!=序号 or not 表面查询工具.是否表面事件(事件):
                raise 会话表面非法('非法的会话表面：当前节点 '+str(序号)+' 不是表面事件')
            结果.append(会话事件工具.快照会话事件(事件))
        return 结果

    def 追踪事件(自身,事件列表:tuple|list,序号:int)->事件追踪:
        '追踪目标事件的替换链、被替换节点与被引用关系'
        目标=事件列表[序号]
        替换链=[]
        替换=自身.替换者(序号)
        while 替换 is not None:
            替换链.append(替换)
            替换=自身.替换者(替换)
        派生序号列表=[]
        for 事件 in 事件列表:
            if 事件.序号<=序号:
                continue
            if 序号 in 日志分析.事件来源(事件):
                派生序号列表.append(事件.序号)
        替换目标=自身.替换者(序号)
        return 事件追踪(
            自身.记录[序号],tuple(替换链),自身.移除列表(序号),
            tuple(日志分析.事件来源(目标)),tuple(派生序号列表),
            替换目标,替换目标 is not None,
        )

    @staticmethod
    def 事件来源(事件:会话事件)->tuple:
        '取出被引用源序号；非面事件则空'
        来源序号=事件.来源
        return 来源序号 if 来源序号 is not None else ()


################################ 追踪 ################################
class 会话追踪工具:
    '在一条逻辑语料上做事件分类、当前面折叠、事件关系与谱系追踪'

    @staticmethod
    def 事件记录(会话号:str,事件列表:tuple|list)->tuple:
        '用一次规范面折叠给原始事件日志分类'
        return 日志分析.分析(会话号,事件列表).记录

    @staticmethod
    def 当前面事件(会话号:str,事件列表:tuple|list)->list:
        '在校验整份日志后折叠并返回当前模型面'
        return 日志分析.分析(会话号,事件列表).当前面事件(事件列表)

    @staticmethod
    def 追踪事件(会话号:str,事件列表:tuple|list,序号:int)->事件追踪:
        '在一次规范面折叠与整份日志校验之后追踪一个目标'
        目标=事件列表[序号] if 序号<len(事件列表) else None
        if 目标 is None or 目标.序号!=序号:
            raise 会话事件不存在('会话「'+str(会话号)+'」在 seq '+str(序号)+' 没有事件')
        return 日志分析.分析(会话号,事件列表).追踪事件(事件列表,序号)

    @staticmethod
    def 追踪会话(记录列表:list,会话号:str)->会话谱系:
        '追踪一个目标的已知祖先与递归已知后代'
        索引={记录.会话头['id']:记录 for 记录 in 记录列表}
        if 会话号 not in 索引:
            raise 会话不存在('未找到会话「'+str(会话号)+'」')
        目标=索引[会话号]
        祖先列表=[]
        见过会话={会话号}#用来发现父链成环
        未解析父=None
        # 沿父链走到语料边缘；再次遇到已见会话就当成环
        父号=目标.父会话号()
        while 父号 is not None:
            if 父号 in 见过会话:
                raise 会话谱系非法('会话谱系在「'+str(父号)+'」成环')
            见过会话.add(父号)
            if 父号 not in 索引:
                未解析父=父号
                break
            父记录=索引[父号]
            祖先列表.append(父记录)
            父号=父记录.父会话号()
        # 按创建时刻把直接子收成后代树
        子索引={}
        for 记录 in 记录列表:
            父标识=记录.父会话号()
            if 父标识 is None:
                continue
            子索引.setdefault(父标识,[]).append(记录)
        for 子列表 in 子索引.values():
            子列表.sort(key=会话追踪工具.后代排序键)
        后代列表=会话追踪工具.构建后代(子索引,索引,会话号)
        目标副本=目标.克隆()
        祖先副本=tuple(记录.克隆() for 记录 in 祖先列表)
        # 父标识离开这份语料时，结果标明谱系不完整
        if 未解析父 is not None:
            return 不完整谱系(目标副本,祖先副本,后代列表,未解析父)
        谱系根=(祖先列表[-1] if len(祖先列表)>0 else 目标).克隆()
        return 完整谱系(目标副本,祖先副本,后代列表,谱系根)

    @staticmethod
    def 后代排序键(记录:语料记录)->tuple:
        '后代排序：创建时刻再 id'
        会话头=记录.会话头
        return (会话头['createdAt'],会话头['id'])

    @staticmethod
    def 构建后代(子索引:dict,索引:dict,会话号:str)->tuple:
        '按子索引里的时间顺序把直接子收成节点树；自底向上组装，深谱系不走递归'
        前序=[索引[会话号]]
        下标=0
        while 下标<len(前序):
            for 子 in 子索引.get(前序[下标].会话头['id'],[]):
                前序.append(子)
            下标+=1
        节点表={}
        # 逆着前序走，每条记录的子节点此时都已定长
        for 记录 in reversed(前序):
            标识=记录.会话头['id']
            子节点=tuple(节点表[子.会话头['id']] for 子 in 子索引.get(标识,[]))
            节点表[标识]=后代节点(记录.克隆(),子节点)
        return tuple(节点表[子.会话头['id']] for 子 in 子索引.get(会话号,[]))
