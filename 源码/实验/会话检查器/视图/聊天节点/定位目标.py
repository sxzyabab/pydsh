'从已加载的对话节点排出精确目标和附近目标'
from __future__ import annotations
lazy import json#坐标去重用稳定文本

class 聊天定位目标工具:
    '对话节点坐标与最近落点'
    @staticmethod
    def 最近节点(节点列表:list,序号:object)->dict|None:
        '锚序号距离最近的节点。距离相同保留先出现的'
        最好=None
        for 节点 in 节点列表:
            if 最好 is None or abs(节点.get('anchorSeq')-序号)<abs(最好.get('anchorSeq')-序号):
                最好=节点
        return 最好

    @staticmethod
    def 节点坐标(节点:dict)->dict:
        '只留下节点自己的序号和回合、步骤'
        位置=节点.get('location') if isinstance(节点.get('location'),dict) else {}
        坐标={'nodeKey':节点.get('key'),'anchorSeq':节点.get('anchorSeq')}
        if 位置.get('kind') in ('turn','step') and isinstance(位置.get('turn'),dict):
            坐标['turn']=位置['turn'].get('turn')
        if 位置.get('kind')=='step' and isinstance(位置.get('step'),dict):
            坐标['step']=位置['step'].get('step')
        return 坐标

    @staticmethod
    def 坐标键(目标:dict)->str:
        '用固定字段顺序区分两份坐标'
        return json.dumps([
            目标.get('anchorSeq'),目标.get('callId'),目标.get('rootCallId'),目标.get('nodeKey'),目标.get('nodeKind'),
            目标.get('groupKey'),目标.get('groupPart'),目标.get('turn'),目标.get('step'),
        ],ensure_ascii=False,separators=(',',':'))

def 解析聊天定位目标(目标:dict,节点列表:list)->list:
    '先保留主身份或就近落点，再按步骤、回合、会话给可见邻居排序'
    节点=list(节点列表)
    可见=[]
    for 一项 in 节点:
        if 一项.get('visibility')=='visible':
            可见.append(一项)
    明确=None
    if 目标.get('nodeKey') is not None:
        for 一项 in 节点:
            if 一项.get('key')==目标.get('nodeKey'):
                明确=一项
                break
    位置=None if 明确 is None else 聊天定位目标工具.节点坐标(明确)
    #请求里写过的序号、回合和步骤优先于节点自己的位置
    参考序号=目标.get('anchorSeq') if 目标.get('anchorSeq') is not None else (None if 位置 is None else 位置.get('anchorSeq'))
    回合=目标.get('turn') if 目标.get('turn') is not None else (None if 位置 is None else 位置.get('turn'))
    步骤号=目标.get('step') if 目标.get('step') is not None else (None if 位置 is None else 位置.get('step'))
    if 位置 is None:
        #没有点名节点时，按工具、精确序号、种类，再按最近落点补
        回合内=可见
        if 目标.get('turn') is not None:
            回合内=[]
            for 一项 in 可见:
                项位置=一项.get('location') if isinstance(一项.get('location'),dict) else {}
                项回合=项位置.get('turn') if isinstance(项位置.get('turn'),dict) else {}
                if 项位置.get('kind') in ('turn','step') and 项回合.get('turn')==目标.get('turn'):
                    回合内.append(一项)
        步骤内=回合内
        if 目标.get('step') is not None:
            步骤内=[]
            for 一项 in 回合内:
                项位置=一项.get('location') if isinstance(一项.get('location'),dict) else {}
                项步=项位置.get('step') if isinstance(项位置.get('step'),dict) else {}
                if 项位置.get('kind')=='step' and 项步.get('step')==目标.get('step'):
                    步骤内.append(一项)
        根调用=目标.get('rootCallId') if 目标.get('rootCallId') is not None else 目标.get('callId')
        工具=None
        if 根调用 is not None:
            for 一项 in 可见:
                数据=一项.get('data') if isinstance(一项.get('data'),dict) else {}
                根调用体=数据.get('root') if isinstance(数据.get('root'),dict) else {}
                if 一项.get('kind')=='tool-call' and 根调用体.get('callId')==根调用:
                    工具=一项
                    break
        精确=None
        if 目标.get('anchorSeq') is not None:
            for 一项 in 步骤内:
                if 一项.get('anchorSeq')==目标.get('anchorSeq'):
                    精确=一项
                    break
        种类=None
        if 目标.get('nodeKind') is not None:
            for 一项 in 步骤内:
                if 一项.get('kind')==目标.get('nodeKind'):
                    种类=一项
                    break
        落点=工具 or 精确 or 种类
        if 落点 is None and 目标.get('anchorSeq') is not None:
            落点=聊天定位目标工具.最近节点(步骤内,目标.get('anchorSeq'))
        if 落点 is None and 目标.get('anchorSeq') is not None:
            落点=聊天定位目标工具.最近节点(回合内,目标.get('anchorSeq'))
        if 落点 is None:
            主目标=dict(目标)
        else:
            主目标=dict(目标)
            主目标['nodeKey']=落点.get('key')
            落位置=落点.get('location') if isinstance(落点.get('location'),dict) else {}
            落回合=落位置.get('turn') if isinstance(落位置.get('turn'),dict) else {}
            if 目标.get('turn') is None and 落位置.get('kind') in ('turn','step'):
                主目标['turn']=落回合.get('turn')
    else:
        #点名节点保留请求坐标，缺的用节点位置补
        主目标=dict(目标)
        if 主目标.get('anchorSeq') is None and 位置.get('anchorSeq') is not None:
            主目标['anchorSeq']=位置.get('anchorSeq')
        if 回合 is not None:
            主目标['turn']=回合
        if 步骤号 is not None:
            主目标['step']=步骤号
    if 参考序号 is None:
        return [主目标]
    def 等级(坐标:dict)->int:
        '同一步骤优先，其次同一回合，再是会话里的其他节点'
        同回合=回合 is None or 坐标.get('turn')==回合#没有回合限制时也算同一级
        if 同回合 and 步骤号 is not None and 坐标.get('step')==步骤号:
            return 0
        if 同回合 and 回合 is not None:
            return 1
        return 2
    邻居=[聊天定位目标工具.节点坐标(一项) for 一项 in 可见]
    def 排序键(坐标:dict)->tuple:
        '先按步骤、回合、会话分级，再按序号距离'
        return (等级(坐标),abs((坐标.get('anchorSeq') or 0)-参考序号))
    邻居.sort(key=排序键)
    候选=[主目标]
    见过=set([聊天定位目标工具.坐标键(主目标)])
    for 坐标 in 邻居:
        坐标文本=聊天定位目标工具.坐标键(坐标)
        if 坐标文本 in 见过:
            continue
        见过.add(坐标文本)
        候选.append(坐标)
    return 候选
