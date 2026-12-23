'按对象身份索引节点、分组、回合和步骤，以及它们的数据读取'
from __future__ import annotations

class 聊天对象索引:
    '每一份已发布的对象只登记一次，不留住被换掉的发布'
    def __init__(自身,绑定:object):
        '绑定是这个会话已有的对话读取'
        自身.绑定=绑定
        自身.身份={}#对象身份到引用
        自身.已索引=set()#已经扫过的发布身份

    def 引用(自身,原值:object)->dict|None:
        '按原对象身份查找。换代后的旧身份只要还被拿着就能找到'
        自身.刷新()
        if 原值 is None or isinstance(原值,(str,int,float,bool)):
            return None
        return 自身.身份.get(id(原值))

    def 对话(自身)->object:
        '当前聊天快照。还没激活时没有'
        快照=自身.绑定.读快照()
        视图=快照.视图面
        return 视图.get('chat')

    def 登记(自身,原值:object,引用:dict):
        '只登记对象，并且同一身份不覆盖'
        if 原值 is None or isinstance(原值,(str,int,float,bool)):
            return
        标识=id(原值)
        if 标识 not in 自身.身份:
            自身.身份[标识]=引用

    def 位置(自身,原值:object,步骤号:object=None):
        '登记回合或步骤，以及它们的 data'
        回合体=原值.get('turn') if isinstance(原值,dict) else None
        回合号=回合体.get('turn') if isinstance(回合体,dict) else 原值.get('turn') if isinstance(原值,dict) else None
        if 步骤号 is None:
            身份文本=str(回合号)
            种类='turn'
        else:
            身份文本=str(回合号)+'/'+str(步骤号)
            种类='step'
        def 读取()->object:
            '再读当前时间线上的这一份'
            聊天=自身.对话()
            时间线=聊天.get('timeline') if isinstance(聊天,dict) else None
            回合表=时间线.get('turns') if isinstance(时间线,dict) else {}
            当前=回合表.get(回合号) if isinstance(回合表,dict) else None
            if 步骤号 is None:
                return 当前
            步骤=当前.get('steps') if isinstance(当前,dict) else None
            if not isinstance(步骤,list):
                return None
            for 一项 in 步骤:
                if isinstance(一项,dict) and 一项.get('step')==步骤号:
                    return 一项
            return None
        聊天=自身.对话()
        位置表=聊天.get('locations') if isinstance(聊天,dict) else None
        首节点=None
        if 位置表 is not None:
            if 步骤号 is None:
                键列表=位置表.getTurn(回合号)
            else:
                键列表=位置表.getStep(回合号,步骤号)
            if isinstance(键列表,(list,tuple)) and len(键列表)>0:
                首节点=键列表[0]
        坐标={'turn':回合号}
        if 首节点 is not None:
            坐标['nodeKey']=首节点
        自身.登记(原值,{'id':种类+':'+身份文本,'kind':种类,'identity':身份文本,'target':坐标,'read':读取})
        数据=原值.get('data') if isinstance(原值,dict) else None
        数据种类='turnData' if 步骤号 is None else 'stepData'
        def 读数据()->object:
            '再读当前 data'
            当前=读取()
            if not isinstance(当前,dict):
                return None
            return 当前.get('data')
        自身.登记(数据,{'id':种类+'-data:'+身份文本,'kind':数据种类,'identity':身份文本,'target':坐标,'read':读数据})

    def 刷新(自身):
        '节点数组、时间线和分组快照各只索引一次'
        聊天=自身.对话()
        if not isinstance(聊天,dict):
            return

        #同一份节点数组只索引一次
        节点仓=聊天.get('nodes')
        节点=() if 节点仓 is None else 节点仓.values()
        节点标识=id(节点)
        if 节点标识 not in 自身.已索引:
            自身.已索引.add(节点标识)
            for 一项 in 节点:
                条目键=一项.get('key')
                位置=一项.get('location') if isinstance(一项.get('location'),dict) else {}
                回合=None
                if 位置.get('kind') in ('turn','step') and isinstance(位置.get('turn'),dict):
                    回合=位置['turn'].get('turn')
                坐标={'nodeKey':条目键}
                if 回合 is not None:
                    坐标['turn']=回合
                def 读节点(节点键:object=条目键)->object:
                    '再读这个键的当前节点'
                    当前=自身.对话()
                    节点仓库=None if not isinstance(当前,dict) else 当前.get('nodes')
                    if 节点仓库 is None:
                        return None
                    return 节点仓库.get(节点键)
                自身.登记(一项,{'id':'node:'+str(条目键),'kind':'node','identity':条目键,'target':dict(坐标),'read':读节点})
                def 读数据(节点键:object=条目键)->object:
                    '再读这个节点的 data'
                    当前聊天=自身.对话()
                    节点仓库=None if not isinstance(当前聊天,dict) else 当前聊天.get('nodes')
                    当前=None if 节点仓库 is None else 节点仓库.get(节点键)
                    if not isinstance(当前,dict):
                        return None
                    return 当前.get('data')
                自身.登记(一项.get('data'),{'id':'node-data:'+str(条目键),'kind':'nodeData','identity':条目键,'target':dict(坐标),'read':读数据})

        #同一份时间线只走一遍回合和步骤
        时间线=聊天.get('timeline')
        if 时间线 is not None and id(时间线) not in 自身.已索引:
            自身.已索引.add(id(时间线))
            回合表=时间线.get('turns') if isinstance(时间线,dict) else {}
            if isinstance(回合表,dict):
                for 回合值 in 回合表.values():
                    if not isinstance(回合值,dict):
                        continue
                    自身.位置(回合值)
                    for 步骤 in 回合值.get('steps') or []:
                        if isinstance(步骤,dict):
                            自身.位置(步骤,步骤.get('step'))

        #每一份分组快照只登记一次，成员引用另算
        快照=自身.绑定.读快照()
        视图=快照.视图面
        分组=视图.grouped('chat')
        for 条目 in (分组.entries if 分组 is not None else ()):
            if not isinstance(条目,dict) or 条目.get('kind')!='group':
                continue
            分组键=条目.get('key')
            组快照=分组.组(分组键)
            if not isinstance(组快照,dict) or id(组快照) in 自身.已索引:
                continue
            自身.已索引.add(id(组快照))
            坐标={'groupKey':分组键}
            def 读组(组键:object=分组键)->object:
                '再读这一组'
                当前快照=自身.绑定.读快照()
                当前视图=当前快照.视图面
                当前分组=当前视图.grouped('chat')
                if 当前分组 is None:
                    return None
                return 当前分组.组(组键)
            自身.登记(组快照,{'id':'group:'+str(分组键),'kind':'group','identity':分组键,'target':坐标,'read':读组})
            def 读组数据(组键:object=分组键)->object:
                '再读分组 data'
                当前快照=自身.绑定.读快照()
                当前视图=当前快照.视图面
                当前分组=当前视图.grouped('chat')
                当前=None if 当前分组 is None else 当前分组.组(组键)
                if not isinstance(当前,dict):
                    return None
                return 当前.get('data')
            自身.登记(组快照.get('data'),{'id':'group-data:'+str(分组键),'kind':'groupData','identity':分组键,'target':坐标,'read':读组数据})
            for 成员 in 组快照.get('members') or []:
                if not isinstance(成员,dict):
                    continue
                节点键=成员.get('key')
                成员坐标={'nodeKey':节点键}
                if 成员.get('groupPart') is not None:
                    成员坐标['groupPart']=成员.get('groupPart')
                def 读成员(成员键:object=节点键)->object:
                    '再读成员节点'
                    当前=自身.对话()
                    节点仓库=None if not isinstance(当前,dict) else 当前.get('nodes')
                    if 节点仓库 is None:
                        return None
                    return 节点仓库.get(成员键)
                自身.登记(成员,{'id':'node:'+str(节点键),'kind':'node','identity':节点键,'target':成员坐标,'read':读成员})
