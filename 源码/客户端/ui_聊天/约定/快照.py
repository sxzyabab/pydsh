from __future__ import annotations

__all__=['空聊天快照']


class 空节点仓库:
    '空快照上的节点读取面。查询一律给空'
    @staticmethod
    def get(键名:object=None):
        '还没有节点'
        return None

    @staticmethod
    def bottom(键名:object=None)->bool:
        '还没有贴底'
        return False

    @staticmethod
    def process(键名:object=None):
        '还没有回合过程'
        return None

    @staticmethod
    def turnData(回合:object=None,种类:object=None)->tuple:
        '这一回合还没有节点'
        return ()

    @staticmethod
    def values()->tuple:
        '全部节点。空快照是空元组'
        return ()


class 空位置表:
    '空快照上的位置查询面'
    @staticmethod
    def getTurn(回合:object=None)->tuple:
        '按回合取位置。空快照没有'
        return ()

    @staticmethod
    def getStep(回合:object=None,步:object=None)->tuple:
        '按步骤取位置。空快照没有'
        return ()


class 空导航表:
    '空快照上的导航查询面'
    @staticmethod
    def items()->tuple:
        '导航项。空快照没有'
        return ()


空聊天快照={
    'order':(),
    'nodes':空节点仓库,
    'locations':空位置表,
    'navigation':空导航表,
    'timeline':{'turnOrder':(),'turns':{}},
    'legacy':{
        'nodes':(),
        'turnTimings':{},
        'turnEnds':{},
        'partial':None,
        'runningCalls':(),
    },
}
