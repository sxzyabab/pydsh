from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..助手.事件投影 import 来源读取
lazy from ..节点工厂 import 聊天节点工具
lazy from .快照基 import 空键,快照比较
if 仅类型检查:
    from .快照存储 import 可变节点存储

__all__=[
    '引用标签工具','引用标签投影',
    '技能名工具','斜杠索引项','技能名投影',
]


@数据类(frozen=True)
class 斜杠索引项:
    '技能边界索引的一枚。节点键与锚序号都来自节点'
    节点键:object
    锚序号:object
    种类:str
    技能名:object


class 引用标签工具:
    '召回标签贴回直接消息的几处读写'
    @staticmethod
    def 引用消息序号(节点:object)->object:
        '用户或插话消息的序号'
        数据=节点.get('data') if isinstance(节点,dict) else None
        if isinstance(节点,dict) and 节点.get('kind') in ('user','steering') and isinstance(数据,dict):
            return 数据.get('seq')
        return None

    @staticmethod
    def 随后召回(节点:object)->dict|None:
        '紧跟在消息后面的召回上下文'
        数据=节点.get('data') if isinstance(节点,dict) else None
        if not isinstance(节点,dict) or 节点.get('kind')!='context' or not isinstance(数据,dict):
            return None
        return {'messageSeq':数据.get('seq',0)-1,'labels':来源读取.会话召回标签(数据.get('source'))}

    @staticmethod
    def 带引用标签(节点:object,标签:list)->object:
        '把召回标签写到直接消息上。空标签就拿掉字段'
        if not isinstance(节点,dict) or 节点.get('kind') not in ('user','steering'):
            return 节点
        数据=节点.get('data') if isinstance(节点.get('data'),dict) else {}
        当前=数据.get('referenceLabels') if 'referenceLabels' in 数据 else 空键
        有标签='referenceLabels' in 数据
        if 快照比较.引用相同(当前 if isinstance(当前,list) else [],标签) and 有标签==(len(标签)>0):
            return 节点
        新数据=dict(数据)
        if len(标签)==0:
            if 'referenceLabels' in 新数据:
                del 新数据['referenceLabels']
        else:
            新数据['referenceLabels']=标签
        新节点=dict(节点)
        新节点['data']=新数据
        return 新节点


class 引用标签投影:
    '把紧跟着的召回标签贴到前一条直接消息上'
    def __init__(自身):
        '空索引'
        自身.序号到键={}
        自身.序号到标签={}

    def replace(自身,节点表:list)->list:
        '整表重建'
        自身.序号到键={}
        自身.序号到标签={}
        for 节点 in 节点表:
            序号=引用标签工具.引用消息序号(节点)
            if 序号 is not None:
                自身.序号到键[序号]=节点.get('key')
            召回=引用标签工具.随后召回(节点)
            if 召回 is not None and len(召回['labels'])>0:
                自身.序号到标签[召回['messageSeq']]=召回['labels']
        结果=[]
        for 节点 in 节点表:
            序号=引用标签工具.引用消息序号(节点)
            if 序号 is None:
                结果.append(节点)
            else:
                结果.append(引用标签工具.带引用标签(节点,自身.序号到标签.get(序号,空键)))
        return 结果

    def apply(自身,更新:list,存储:可变节点存储)->list:
        '只重贴受影响的消息'
        #这批更新先按键摊开
        按键={}
        for 节点 in 更新:
            if isinstance(节点,dict):
                按键[节点.get('key')]=节点

        #消息序号和随后召回有变化的，记进受影响集合
        受影响=set()
        for 节点 in 更新:
            序号=引用标签工具.引用消息序号(节点)
            if 序号 is not None:
                自身.序号到键[序号]=节点.get('key')
                受影响.add(序号)
            召回=引用标签工具.随后召回(节点)
            if 召回 is None:
                continue
            当前=自身.序号到标签.get(召回['messageSeq'])
            if len(召回['labels'])==0:
                if 召回['messageSeq'] in 自身.序号到标签:
                    del 自身.序号到标签[召回['messageSeq']]
            else:
                if 当前 is not None and 快照比较.引用相同(当前,召回['labels']):
                    自身.序号到标签[召回['messageSeq']]=当前
                else:
                    自身.序号到标签[召回['messageSeq']]=召回['labels']
            受影响.add(召回['messageSeq'])

        #受影响的序号把召回标签重新贴回对应消息
        for 序号 in 受影响:
            键=自身.序号到键.get(序号)
            if 键 is None:
                continue
            节点=按键.get(键)
            if 节点 is None:
                节点=存储.get(键)
            if 节点 is None:
                continue
            按键[键]=引用标签工具.带引用标签(节点,自身.序号到标签.get(序号,空键))
        return list(按键.values())


class 技能名工具:
    '同一步技能名贴回直接消息的几处读写，以及技能边界索引'
    @staticmethod
    def 带技能名(节点:object,名称表:list)->object:
        '把这一批技能名写到直接消息上'
        if not isinstance(节点,dict) or 节点.get('kind') not in ('user','steering'):
            return 节点
        数据=节点.get('data') if isinstance(节点.get('data'),dict) else {}
        当前=数据.get('skillNames') if 'skillNames' in 数据 else 空键
        有名='skillNames' in 数据
        if 快照比较.引用相同(当前 if isinstance(当前,list) else [],名称表) and 有名==(len(名称表)>0):
            return 节点
        新数据=dict(数据)
        if len(名称表)==0:
            if 'skillNames' in 新数据:
                del 新数据['skillNames']
        else:
            新数据['skillNames']=名称表
        新节点=dict(节点)
        新节点['data']=新数据
        return 新节点

    @staticmethod
    def 斜杠条目(节点:object)->斜杠索引项|None:
        '直接消息、技能注入，或其他种类构成的边界。不注入技能的上下文是透明的'
        if not isinstance(节点,dict):
            return None
        if 节点.get('kind') in ('user','steering'):
            return 斜杠索引项(节点键=节点.get('key'),锚序号=聊天节点工具.锚序号(节点),种类='message',技能名=None)
        if 节点.get('kind')=='context':
            数据=节点.get('data') if isinstance(节点.get('data'),dict) else {}
            名=来源读取.技能调用名(数据.get('source'))
            if 名 is None:
                return None
            return 斜杠索引项(节点键=节点.get('key'),锚序号=聊天节点工具.锚序号(节点),种类='skill',技能名=名)
        return 斜杠索引项(节点键=节点.get('key'),锚序号=聊天节点工具.锚序号(节点),种类='boundary',技能名=None)

    @staticmethod
    def 斜杠相同(左:斜杠索引项,右:斜杠索引项)->bool:
        '序号、种类和技能名一样'
        return 左.锚序号==右.锚序号 and 左.种类==右.种类 and 左.技能名==右.技能名

    @staticmethod
    def 斜杠序号(项:斜杠索引项)->object:
        '技能索引按锚序号排'
        return 项.锚序号 or 0


class 技能名投影:
    '把同一步里加载的技能名贴到该批直接消息上。边界关掉一批，不跨回合'
    def __init__(自身):
        '空索引'
        自身.条目={}
        自身.有序=[]

    def replace(自身,节点表:list)->list:
        '整表重建索引并贴名'
        自身.条目={}
        自身.有序=[]
        for 节点 in 节点表:
            条目=技能名工具.斜杠条目(节点)
            if 条目 is None:
                continue
            自身.条目[条目.节点键]=条目
            自身.有序.append(条目)
        自身.有序.sort(key=技能名工具.斜杠序号)
        名称={}
        下标=0
        while 下标<len(自身.有序):
            if 自身.有序[下标].种类=='boundary':
                下标+=1
                continue
            结束=自身.跑结束(下标)
            自身.分配跑(下标,结束,名称)
            下标=结束+1
        return [技能名工具.带技能名(节点,名称.get(节点.get('key'),空键)) for 节点 in 节点表]

    def apply(自身,更新:list,存储:可变节点存储)->list:
        '只重读分类变了的那几批'
        #分类或锚变了就改索引，并记下要重读的序号
        脏=[]
        for 节点 in 更新:
            if not isinstance(节点,dict):
                continue
            下一=技能名工具.斜杠条目(节点)
            先前=自身.条目.get(节点.get('key'))
            if 先前 is not None:
                if 下一 is not None and 技能名工具.斜杠相同(先前,下一):
                    if 下一.种类=='message':
                        脏.append(下一.锚序号)
                    continue
                自身.移除(先前)
                脏.append(先前.锚序号)
            if 下一 is None:
                continue
            自身.插入(下一)
            脏.append(下一.锚序号)
        if len(脏)==0:
            return 更新

        #每个脏序号只重贴不被边界切开的那一跑
        名称={}
        for 序号 in 脏:
            自身.收集周围(序号,名称)

        #更新里没有的消息从仓库补上，再写新技能名
        按键={}
        for 节点 in 更新:
            if isinstance(节点,dict):
                按键[节点.get('key')]=节点
        for 键,名单 in 名称.items():
            节点=按键.get(键)
            if 节点 is None:
                节点=存储.get(键)
            if 节点 is None:
                continue
            下一=技能名工具.带技能名(节点,名单)
            if 下一 is not 节点 or 键 in 按键:
                按键[键]=下一
        return list(按键.values())

    def 插入(自身,条目:斜杠索引项):
        '按序号插进有序表'
        自身.有序.insert(自身.下界(条目.锚序号),条目)
        自身.条目[条目.节点键]=条目

    def 移除(自身,条目:斜杠索引项):
        '从有序表拿掉'
        if 条目 in 自身.有序:
            自身.有序.remove(条目)
        if 条目.节点键 in 自身.条目:
            del 自身.条目[条目.节点键]

    def 下界(自身,序号:object)->int:
        '第一个序号不小于给定数的下标'
        低=0
        高=len(自身.有序)
        while 低<高:
            中=(低+高)//2
            现=自身.有序[中].锚序号
            if 现 is None:
                现=float('inf')
            if 现<序号:
                低=中+1
            else:
                高=中
        return 低

    def 跑结束(自身,下标:int)->int:
        '不含边界的这一跑的最后下标'
        结束=下标
        while 结束+1<len(自身.有序) and 自身.有序[结束+1].种类!='boundary':
            结束+=1
        return 结束

    def 跑开始(自身,下标:int)->int:
        '不含边界的这一跑的第一下标'
        开始=下标
        while 开始-1>=0 and 自身.有序[开始-1].种类!='boundary':
            开始-=1
        return 开始

    def 分配跑(自身,开始:int,结束:int,名称:dict):
        '这一跑里的技能名贴到每条直接消息'
        名单=[]
        下标=开始
        while 下标<=结束:
            条目=自身.有序[下标]
            if 条目.种类=='skill' and 条目.技能名 is not None and 条目.技能名 not in 名单:
                名单.append(条目.技能名)
            下标+=1
        下标=开始
        while 下标<=结束:
            条目=自身.有序[下标]
            if 条目.种类=='message':
                名称[条目.节点键]=名单
            下标+=1

    def 收集周围(自身,序号:object,名称:dict):
        '重读这个序号两侧、不被边界切开的跑'
        处=自身.下界(序号)
        这里=自身.有序[处] if 处<len(自身.有序) else None
        if 这里 is not None and 这里.锚序号==序号 and 这里.种类!='boundary':
            自身.分配跑(自身.跑开始(处),自身.跑结束(处),名称)
            return
        if 处-1>=0 and 自身.有序[处-1].种类!='boundary':
            自身.分配跑(自身.跑开始(处-1),处-1,名称)
        右=处+1 if 这里 is not None and 这里.锚序号==序号 else 处
        if 右<len(自身.有序) and 自身.有序[右].种类!='boundary':
            自身.分配跑(右,自身.跑结束(右),名称)

