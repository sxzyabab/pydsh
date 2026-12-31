from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...约定.聊天可见性 import 聊天可见性
lazy from ..节点工厂 import 聊天节点工具
lazy from ..工具与命令.组树段 import 组树段
lazy from ..回合.回合导航 import 回合导航工具
lazy from ..回合.回合过程呈现 import 聊天回合过程投影
lazy from .快照基 import 空键,空列表,空项,快照索引

__all__=['回合种类节点','可变节点存储','位置项','位置索引','导航索引']


@数据类(frozen=True)
class 位置项:
    '一个节点在可见顺序上的前后与回合。前邻稳定键和后邻稳定键是邻接节点的稳定键'
    回合:object
    前邻稳定键:object
    后邻稳定键:object


class 回合种类节点:
    '按写入建索引。有人读的时候才排出顺序'
    def __init__(自身):
        '空集合'
        自身.节点={}
        自身.当前=空列表
        自身.脏=False

    def set(自身,节点:dict):
        '写入或替换。数据和锚都没变就不标脏'
        先前=自身.节点.get(节点.get('key'))
        自身.节点[节点.get('key')]=节点
        if 先前 is not None and 先前.get('data') is 节点.get('data') and 先前.get('anchorSeq')==节点.get('anchorSeq'):
            return
        自身.脏=True

    def delete(自身,键名:object):
        '拿掉这个键'
        if 键名 in 自身.节点:
            del 自身.节点[键名]
        自身.脏=True

    def 读(自身)->list:
        '脏了就按锚重排，交出数据列表'
        if 自身.脏:
            列=list(自身.节点.values())
            列.sort(key=聊天节点工具.锚序号)
            自身.当前=[项.get('data') for 项 in 列]
            自身.脏=False
        return 自身.当前


class 可变节点存储:
    '聊天节点仓库。节点、贴底与回合种类都在这一份数据里'
    def __init__(自身):
        '空仓库。贴底按 exchange 分段'
        自身.按键={}
        自身.过程=聊天回合过程投影()
        自身.交换=组树段('exchange')
        自身.回合种类={}
        自身.值缓存=空列表
        自身.值脏=False

    def get(自身,键名:object)->object:
        '按稳定键取节点'
        return 自身.按键.get(键名)

    def bottom(自身,键名:object)->bool:
        '这个键是否落在最新交换里'
        节点=自身.get(键名)
        if not isinstance(节点,dict) or not 聊天可见性.是可见(节点):
            return False
        return 自身.交换.在最新段(
            聊天节点工具.位置坐标(节点.get('location')).get('turn'))

    def settleBottom(自身,回合序:object):
        '结算最新交换。贴底结果按当下交换现算，这里只推进分段'
        自身.交换.结算(回合序 or [])

    def turnData(自身,回合:object,种类:object)->list:
        '这一回合、这一类节点数据。计划尾用它取 submitted-plan'
        return 自身.回合种类表(回合,种类).读()

    def 回合种类表(自身,回合:object,种类:object)->回合种类节点:
        '懒建这一回合的种类表'
        种类表=快照索引.缓存源(自身.回合种类,回合,dict)
        return 快照索引.缓存源(种类表,种类,回合种类节点)

    def 更新回合种类(自身,先前:object,其后:object):
        '节点换回合或换种类时挪集合'
        之前=None if 先前 is None else 聊天节点工具.位置坐标(先前.get('location')).get('turn')
        之后=None if 其后 is None else 聊天节点工具.位置坐标(其后.get('location')).get('turn')
        if 先前 is not None and 之前 is not None and (之前!=之后 or 先前.get('kind')!=(其后.get('kind') if 其后 is not None else None)):
            集合=自身.回合种类表(之前,先前.get('kind'))
            集合.delete(先前.get('key'))
        if 其后 is not None and 之后 is not None:
            集合=自身.回合种类表(之后,其后.get('kind'))
            集合.set(其后)

    def process(自身,键名:object)->object:
        '这个节点所属回合的过程呈现'
        return 自身.过程.get(自身.get(键名))

    def values(自身)->list:
        '当前全部节点'
        if 自身.值脏:
            自身.值缓存=list(自身.按键.values())
            自身.值脏=False
        return 自身.值缓存

    def replace(自身,节点表:object):
        '整表替换，并跟踪贴底分段和回合种类'
        先前=dict(自身.按键)
        自身.按键={}
        for 节点 in 节点表 or []:
            if not isinstance(节点,dict):
                continue
            键=节点.get('key')
            自身.按键[键]=节点
            if 先前.get(键) is not 节点:
                自身.更新回合种类(先前.get(键),节点)
                自身.交换.跟踪(先前.get(键),节点)
            if 键 in 先前:
                del 先前[键]
        for 键,旧 in 先前.items():
            自身.更新回合种类(旧,None)
            自身.交换.跟踪(旧,None)
        自身.值缓存=list(自身.按键.values())
        自身.值脏=False

    def upsert(自身,节点表:object):
        '按键盖上。身份没变就跳过'
        变了=False
        for 节点 in 节点表 or []:
            if not isinstance(节点,dict):
                continue
            键=节点.get('key')
            if 自身.按键.get(键) is 节点:
                continue
            自身.更新回合种类(自身.按键.get(键),节点)
            自身.交换.跟踪(自身.按键.get(键),节点)
            自身.按键[键]=节点
            变了=True
        if 变了:
            自身.值脏=True

    def replaceProcesses(自身,顺序:list,位置:位置索引):
        '整表重算过程呈现'
        自身.过程.replace(顺序,位置,自身)

    def updateProcesses(自身,回合集:set,位置:位置索引):
        '只重算给出的回合'
        自身.过程.update(回合集,位置,自身)


class 位置索引:
    '可见顺序上的回合、步骤和前后位置'
    def __init__(自身):
        '空索引'
        自身.回合={}
        自身.步骤={}
        自身.位置={}

    def getTurn(自身,回合:object)->list:
        '这个回合的节点键'
        return 自身.回合.get(回合,空键)

    def getStep(自身,回合:object,步:object)->list:
        '这一步的节点键'
        return 自身.步骤.get(快照索引.步骤键(回合,步),空键)

    def getPosition(自身,键名:object)->dict|None:
        '分组用的前后键和回合。过程组读的是外部 dict 协议'
        项=自身.位置.get(键名)
        if 项 is None:
            return None
        return {'turn':项.回合,'previous':项.前邻稳定键,'next':项.后邻稳定键}

    def rebuild(自身,顺序:list,存储:可变节点存储)->list:
        '按当前顺序重建。返回位置变了的回合'
        #按当前顺序重算前后邻，变了的回合先记下来
        回合表={}
        步骤表={}
        位置表={}
        变了=set()
        下标=0
        for 键 in 顺序:
            节点=存储.get(键)
            位置节点=节点.get('location') if isinstance(节点,dict) else None
            if not isinstance(位置节点,dict):
                下标+=1
                continue
            坐标=聊天节点工具.位置坐标(位置节点)
            先前=自身.位置.get(键)
            前=顺序[下标-1] if 下标>0 else None
            后=顺序[下标+1] if 下标+1<len(顺序) else None
            项=位置项(回合=坐标.get('turn'),前邻稳定键=前,后邻稳定键=后)
            未变=先前 is not None and 先前.回合==项.回合 and 先前.前邻稳定键==项.前邻稳定键 and 先前.后邻稳定键==项.后邻稳定键
            位置表[键]=先前 if 未变 else 项
            if not 未变:
                if 先前 is not None and 先前.回合 is not None:
                    变了.add(先前.回合)
                if 项.回合 is not None:
                    变了.add(项.回合)
            if 坐标.get('turn') is not None:
                #这一键落入的回合和步骤，顺手收进键列
                回合键=回合表.get(坐标['turn'])
                if 回合键 is None:
                    回合键=[]
                    回合表[坐标['turn']]=回合键
                回合键.append(键)
                if 坐标.get('step') is not None:
                    步键=快照索引.步骤键(坐标['turn'],坐标['step'])
                    步列=步骤表.get(步键)
                    if 步列 is None:
                        步列=[]
                        步骤表[步键]=步列
                    步列.append(键)
            下标+=1

        #顺序里已经没有的键，旧回合也算变了
        for 键,位置 in 自身.位置.items():
            if 键 not in 位置表 and 位置.回合 is not None:
                变了.add(位置.回合)

        #位置换上这份新表。键列成员没变就留着旧列表
        自身.位置=位置表
        自身.回合=快照索引.更新索引(自身.回合,回合表)
        自身.步骤=快照索引.更新索引(自身.步骤,步骤表)
        return list(变了)

    def touch(自身,节点表:list):
        '内容变了但没挪位置时，换一份列表身份让聚合读者失效'
        回合集=set()
        步骤集=set()
        for 节点 in 节点表:
            if not isinstance(节点,dict):
                continue
            坐标=聊天节点工具.位置坐标(节点.get('location'))
            回合=坐标.get('turn')
            if 回合 is None:
                continue
            键列=自身.回合.get(回合)
            if 键列 is None or 节点.get('key') not in 键列:
                continue
            回合集.add(回合)
            if 坐标.get('step') is not None:
                步骤集.add(快照索引.步骤键(回合,坐标['step']))
        for 回合 in 回合集:
            键列=自身.回合.get(回合)
            if 键列 is not None:
                自身.回合[回合]=list(键列)
        for 步 in 步骤集:
            键列=自身.步骤.get(步)
            if 键列 is not None:
                自身.步骤[步]=list(键列)


class 导航索引:
    '已加载回合的轨道。内容没变就留着旧项'
    def __init__(自身):
        '空轨道'
        自身.当前=空项
        自身.按回合={}

    def items(自身)->list:
        '当前轨道项'
        return 自身.当前

    def rebuild(自身,时间线:object,位置:位置索引,节点:可变节点存储):
        '结构动了才整表重导'
        下一=[]
        按回合={}
        顺序=时间线.get('turnOrder') if isinstance(时间线,dict) else []
        for 回合 in 顺序 or []:
            导出=回合导航工具.回合导航项(回合,位置,节点)
            if 导出 is None:
                continue
            先前=自身.按回合.get(回合)
            项=先前 if 先前 is not None and 回合导航工具.回合导航项相同(先前,导出) else 导出
            下一.append(项)
            按回合[回合]=项
        自身.按回合=按回合
        未变=len(下一)==len(自身.当前)
        if 未变:
            下标=0
            for 项 in 下一:
                if 项 is not 自身.当前[下标]:
                    未变=False
                    break
                下标+=1
        if not 未变:
            自身.当前=下一

    def touch(自身,回合集:set,位置:位置索引,节点:可变节点存储):
        '只重导内容变了的回合'
        if len(回合集)==0:
            return
        下一=[]
        变了=False
        下标=0
        for 项 in 自身.当前:
            if 项.get('turn') not in 回合集:
                下一.append(项)
            else:
                导出=回合导航工具.回合导航项(项.get('turn'),位置,节点)
                if 导出 is None or 回合导航工具.回合导航项相同(项,导出):
                    下一.append(项)
                else:
                    自身.按回合[项.get('turn')]=导出
                    下一.append(导出)
            if 下一[-1] is not 自身.当前[下标]:
                变了=True
            下标+=1
        if 变了:
            自身.当前=下一
