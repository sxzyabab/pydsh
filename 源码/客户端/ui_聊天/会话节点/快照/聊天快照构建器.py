from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..节点工厂 import 聊天节点工具
lazy from .快照基 import 空键,空回合,空列表,快照比较
lazy from .快照存储 import 可变节点存储,位置索引,导航索引
lazy from .快照排序 import 快照排序
lazy from .快照投影 import 引用标签投影,技能名投影
lazy from .旧切片 import 旧切片构建器
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['快照排序','技能名投影','聊天快照构建器','聊天视图定义']


class 聊天快照工具:
    '聊天快照构建用到的两处小换算'
    @staticmethod
    def 位置身份(位置:object)->str:
        '种类和坐标拼成比较串'
        坐标=聊天节点工具.位置坐标(位置)
        return str(位置.get('kind') if isinstance(位置,dict) else '')+':'+str(坐标.get('turn') or '')+':'+str(坐标.get('step') or '')

    @staticmethod
    def 节点回合集(节点表:list)->set:
        '这些节点落到的回合'
        回合=set()
        for 节点 in 节点表:
            if isinstance(节点,dict):
                号=聊天节点工具.位置坐标(节点.get('location')).get('turn')
                if 号 is not None:
                    回合.add(号)
        return 回合

    @staticmethod
    def 视图活动(快照:object)->bool:
        '有不是命令的节点时，聊天目标算活动'
        顺序=快照.get('order') if isinstance(快照,dict) else []
        节点=快照.get('nodes') if isinstance(快照,dict) else None
        for 键 in 顺序 or []:
            当前=节点.get(键) if hasattr(节点,'get') else None
            if isinstance(当前,dict) and 当前.get('kind')!='command':
                return True
        return False


class 聊天快照构建器:
    '增量按键发布。贴底按交换分段，并带旧切片、引用和技能'
    def __init__(自身):
        '空快照。分组输入先是整表替换'
        自身.存储=可变节点存储()
        自身.位置=位置索引()
        自身.导航=导航索引()
        自身.旧=旧切片构建器()
        自身.引用=引用标签投影()
        自身.技能=技能名投影()
        自身.顺序=空键
        自身.时间线=None
        自身.empty=自身.快照({'turnOrder':空回合,'turns':{}})
        自身.最近分组={
            'kind':'replace',
            'order':自身.顺序,
            'readNode':自身.读组节点,
            'readTurn':自身.读组回合,
            'readPosition':自身.读组位置,
            'timeline':自身.empty['timeline'],
        }

    def 读组节点(自身,键名:object)->object:
        '分组读取节点'
        return 自身.存储.get(键名)

    def 读组回合(自身,回合:object)->list:
        '这一回合的节点键'
        return 自身.位置.getTurn(回合)

    def 读组位置(自身,键名:object)->dict|None:
        '这个键的前后位置'
        return 自身.位置.getPosition(键名)

    def get(自身,键名:object,默认:object=None)->object:
        '组装器按上游构建器协议取 replace、apply、groupInput'
        if 键名 in ('replace','apply','groupInput','empty'):
            return getattr(自身,键名)
        return 默认

    def __getitem__(自身,键名:object)->object:
        '组装器按键调用构建器方法'
        方法=自身.get(键名)
        if 方法 is None:
            raise KeyError(键名)
        return 方法

    def 快照(自身,时间线:object,旧:object=None)->dict:
        '当前顺序、节点仓库、位置、导航、时间线和旧切片'
        if 旧 is None:
            旧=自身.旧.replace(空列表,时间线)
        return {
            'order':自身.顺序,
            'nodes':自身.存储,
            'locations':自身.位置,
            'navigation':自身.导航,
            'timeline':时间线,
            'legacy':旧,
        }

    def replace(自身,输入:object)->dict:
        '整表替换。先贴引用标签和技能名，再排可见顺序'
        节点表=输入.get('nodes') if isinstance(输入,dict) else []
        节点表=自身.技能.replace(自身.引用.replace(节点表 or []))
        自身.存储.replace(节点表)
        自身.顺序=[节点.get('key') for 节点 in 快照排序.有序可见聊天节点(自身.存储.values())]
        自身.位置.rebuild(自身.顺序,自身.存储)
        自身.存储.replaceProcesses(自身.顺序,自身.位置)
        时间线=输入.get('timeline') if isinstance(输入,dict) else {'turnOrder':[],'turns':{}}
        自身.存储.settleBottom(时间线.get('turnOrder') if isinstance(时间线,dict) else [])
        自身.导航.rebuild(时间线,自身.位置,自身.存储)
        自身.时间线=时间线
        自身.最近分组={
            'kind':'replace',
            'order':自身.顺序,
            'readNode':自身.读组节点,
            'readTurn':自身.读组回合,
            'readPosition':自身.读组位置,
            'timeline':时间线,
        }
        return 自身.快照(时间线,自身.旧.replace(节点表,时间线))

    def apply(自身,输入:object)->dict:
        '增量盖节点。结构变了才重排，内容变了只碰受影响的回合'
        #先把引用标签和技能名贴到这批更新上
        更新=输入.get('upserts') if isinstance(输入,dict) else []
        更新=自身.技能.apply(自身.引用.apply(更新 or [],自身.存储),自身.存储)

        #逐个区分结构变化和纯内容，并记下过程要重算的回合
        过程回合=set()
        结构=False
        仅内容=[]
        变化=[]
        for 节点 in 更新:
            if not isinstance(节点,dict):
                continue
            先前=自身.存储.get(节点.get('key'))
            if 先前 is not 节点:
                变化.append({'previous':先前,'current':节点})
            节点结构=(
                先前 is None
                or 先前.get('kind')!=节点.get('kind')
                or 先前.get('anchorSeq')!=节点.get('anchorSeq')
                or 先前.get('visibility')!=节点.get('visibility')
                or 先前.get('groupTree')!=节点.get('groupTree')
                or 聊天快照工具.位置身份(先前.get('location'))!=聊天快照工具.位置身份(节点.get('location'))
            )
            结构=结构 or 节点结构
            if not 节点结构:
                仅内容.append(节点)
            if 快照排序.过程输入变了(先前,节点,节点结构):
                先前回合=None if 先前 is None else 聊天节点工具.位置坐标(先前.get('location')).get('turn')
                后回合=聊天节点工具.位置坐标(节点.get('location')).get('turn')
                if 先前回合 is not None:
                    过程回合.add(先前回合)
                if 后回合 is not None:
                    过程回合.add(后回合)

        #结构变了才重排顺序和位置，内容变化只换列表身份
        自身.存储.upsert(更新)
        变序=[]
        if 结构:
            下一=[节点.get('key') for 节点 in 快照排序.有序可见聊天节点(自身.存储.values())]
            if not 快照比较.引用相同(自身.顺序,下一):
                自身.顺序=下一
            变序=自身.位置.rebuild(自身.顺序,自身.存储)
        自身.位置.touch(仅内容)
        自身.存储.updateProcesses(过程回合,自身.位置)

        #时间线或结构动了就整表重导导航，否则只碰内容变了的回合
        时间线=输入.get('timeline') if isinstance(输入,dict) else {'turnOrder':[],'turns':{}}
        自身.存储.settleBottom(时间线.get('turnOrder') if isinstance(时间线,dict) else [])
        if 结构 or 时间线 is not 自身.时间线:
            自身.导航.rebuild(时间线,自身.位置,自身.存储)
        else:
            自身.导航.touch(聊天快照工具.节点回合集(仅内容),自身.位置,自身.存储)
        自身.时间线=时间线
        自身.最近分组={
            'kind':'apply',
            'changes':变化,
            'order':自身.顺序,
            'readNode':自身.读组节点,
            'readTurn':自身.读组回合,
            'readPosition':自身.读组位置,
            'timeline':时间线,
            'changedTurns':输入.get('changedTurns') if isinstance(输入,dict) and 输入.get('changedTurns') is not None else 空回合,
            'changedTurnOrders':变序,
        }
        return 自身.快照(时间线,自身.旧.apply(更新,时间线))

    def groupInput(自身)->dict:
        '上一批替换或增量，给过程组读'
        return 自身.最近分组

    @staticmethod
    def 创建()->聊天快照构建器:
        '一份聊天视图一个构建器'
        return 聊天快照构建器()

    @staticmethod
    def 登记聊天会话视图(上下文:上下文):
        '把聊天目标构建器登记进会话视图'
        上下文.uiConversation.views.register(聊天视图定义)

聊天视图定义={
    'target':'chat',
    'create':聊天快照构建器.创建,
    'isActive':聊天快照工具.视图活动,
}
