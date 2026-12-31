from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['合成序号偏移','聊天合成序号偏移','聊天节点工具']


@数据类(frozen=True)
class 合成序号偏移:
    '聊天合成节点的序号偏移。负数落在原序号之前，正数落在之后'
    中断助手:float=-0.9
    中断后继:float=-0.8
    过程控制:float=-0.1
    最大令牌通知:float=0.05
    定稿后继:float=0.1


聊天合成序号偏移=合成序号偏移()


class 聊天节点工具:
    '聊天节点的构造与位置读取。位置由引擎给出的稳定键决定'
    @staticmethod
    def 上下文位置(上下文:object)->dict:
        '这份上下文目前加载到的最好位置。没有就 unresolved'
        起点=上下文.get('start') if isinstance(上下文,dict) else None
        if isinstance(起点,dict) and isinstance(起点.get('location'),dict):
            return 起点['location']
        匹配=上下文.get('matches') if isinstance(上下文,dict) else None
        if isinstance(匹配,list) and len(匹配)>0 and isinstance(匹配[0],dict):
            位置=匹配[0].get('location')
            if isinstance(位置,dict):
                return 位置
        return {'kind':'unresolved'}

    @staticmethod
    def 位置坐标(位置:object)->dict:
        '位置落到的回合和步骤。会话级和 unresolved 没有坐标'
        if not isinstance(位置,dict):
            return {}
        if 位置.get('kind')=='step':
            回合=位置.get('turn') if isinstance(位置.get('turn'),dict) else {}
            步=位置.get('step') if isinstance(位置.get('step'),dict) else {}
            return {'turn':回合.get('turn'),'step':步.get('step')}
        if 位置.get('kind')=='turn':
            回合=位置.get('turn') if isinstance(位置.get('turn'),dict) else {}
            return {'turn':回合.get('turn')}
        return {}

    @staticmethod
    def 构造(上下文:object,种类:str,锚序号:object,数据:object,选项:dict|None=None)->dict:
        '用引擎持有的稳定键做成最终聊天节点'
        if 选项 is None:
            选项={}
        位置=选项['location'] if 'location' in 选项 else 聊天节点工具.上下文位置(上下文)
        可见=选项['visibility'] if 'visibility' in 选项 else 'visible'
        节点={
            'key':上下文.get('key'),
            'kind':种类,
            'id':上下文.get('id'),
            'target':'chat',
            'anchorSeq':锚序号,
            'location':位置,
            'visibility':可见,
            'data':数据,
        }
        if 'groupTree' in 选项:
            节点['groupTree']=选项['groupTree']
        return 节点

    @staticmethod
    def 坐标(值:object)->int|None:
        '非负整数才是坐标，否则 None'
        if isinstance(值,bool) or not isinstance(值,int) or 值<0:
            return None
        return 值

    @staticmethod
    def 回合末步(上下文:object)->object:
        '所属回合最后一步。不在回合或步骤上就是 0'
        处=聊天节点工具.上下文位置(上下文)
        回合=处.get('turn') if 处.get('kind') in ('turn','step') else None
        if not isinstance(回合,dict):
            return 0
        步表=回合.get('steps') if isinstance(回合.get('steps'),list) else []
        if len(步表)==0 or not isinstance(步表[-1],dict):
            return 0
        return 步表[-1].get('step') if 步表[-1].get('step') is not None else 0

    @staticmethod
    def 锚序号(节点:object)->int|float:
        '排序用的锚。节点不是记录或锚不是数字时按 0'
        序号=节点.get('anchorSeq') if isinstance(节点,dict) else 0
        if isinstance(序号,bool) or not isinstance(序号,(int,float)):
            return 0
        return 序号
