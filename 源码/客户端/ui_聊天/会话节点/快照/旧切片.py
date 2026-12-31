from __future__ import annotations
lazy from ...约定.聊天节点 import 聊天节点契约
lazy from ..节点工厂 import 聊天节点工具
lazy from .快照基 import 空列表,快照比较

__all__=['旧切片工具','旧切片构建器']

空贡献={'anchorSeq':0,'nodes':空列表,'partial':None,'running':None}


class 旧切片工具:
    '旧切片上的单条贡献构造与比较'
    @staticmethod
    def 消息序号(项:object)->object:
        '定稿节点按序号排'
        if isinstance(项,dict):
            return 项.get('seq') or 0
        return 0

    @staticmethod
    def 贡献锚(项:object)->object:
        '旧切片按锚排'
        if isinstance(项,dict):
            return 项.get('anchorSeq') or 0
        return 0

    @staticmethod
    def 旧贡献(节点:object)->dict:
        '兼容统计药丸的旧切片。隐藏的非助手行不贡献'
        if not isinstance(节点,dict):
            return 空贡献
        if 节点.get('visibility')!='visible' and 节点.get('kind')!='assistant-step':
            return 空贡献
        种类=节点.get('kind')
        数据=节点.get('data') if isinstance(节点.get('data'),dict) else {}
        #用户到未知通知这几类，整份数据就是一行定稿
        if 种类 in ('user','steering','context','command','compaction','turn-error','turn-max-tokens','unknown'):
            return {'anchorSeq':聊天节点工具.锚序号(节点),'nodes':[数据],'partial':None,'running':None}

        #助手还在跑时只交部分块，定稿后只交终节点
        if 种类=='assistant-step':
            if 数据.get('status')=='running':
                if 节点.get('visibility')!='visible':
                    return 空贡献
                return {
                    'anchorSeq':聊天节点工具.锚序号(节点),
                    'nodes':空列表,
                    'partial':{'turn':数据.get('turn'),'step':数据.get('step'),'blocks':数据.get('blocks')},
                    'running':None,
                }
            终=数据.get('finalNode')
            return {'anchorSeq':聊天节点工具.锚序号(节点),'nodes':空列表 if 终 is None else [终],'partial':None,'running':None}

        #工具还在跑就交运行根，结束了交定稿根
        if 种类=='tool-call':
            根=数据.get('root')
            if 聊天节点契约.是运行中工具(根):
                return {'anchorSeq':聊天节点工具.锚序号(节点),'nodes':空列表,'partial':None,'running':根}
            return {'anchorSeq':聊天节点工具.锚序号(节点),'nodes':[根],'partial':None,'running':None}

        #手动压缩把命令和压缩结果接成两行
        if 种类=='manual-compaction':
            压缩=数据.get('compaction')
            节点列=[数据.get('command')] if 压缩 is None else [数据.get('command'),压缩]
            return {'anchorSeq':聊天节点工具.锚序号(节点),'nodes':节点列,'partial':None,'running':None}

        #模型重试把每次尝试都交出去
        if 种类=='model-retry':
            return {'anchorSeq':聊天节点工具.锚序号(节点),'nodes':数据.get('attempts') or [],'partial':None,'running':None}
        return 空贡献

    @staticmethod
    def 贡献相同(左:object,右:dict)->bool:
        '锚、部分、运行中和节点身份都一样'
        if 左 is None:
            return False
        左部分=左.get('partial') if isinstance(左.get('partial'),dict) else None
        右部分=右.get('partial') if isinstance(右.get('partial'),dict) else None
        return (
            左.get('anchorSeq')==右.get('anchorSeq')
            and (左部分.get('blocks') if 左部分 else None) is (右部分.get('blocks') if 右部分 else None)
            and (左部分.get('turn') if 左部分 else None)==(右部分.get('turn') if 右部分 else None)
            and (左部分.get('step') if 左部分 else None)==(右部分.get('step') if 右部分 else None)
            and 左.get('running') is 右.get('running')
            and 快照比较.引用相同(左.get('nodes') or [],右.get('nodes') or [])
        )

    @staticmethod
    def 更新贡献索引(索引:dict,节点键:object,贡献:dict,在:bool):
        '在就写入，不在就删'
        if 在:
            索引[节点键]=贡献
        elif 节点键 in 索引:
            del 索引[节点键]

    @staticmethod
    def 定稿变了(先前:object,下一:dict)->bool:
        '节点列表或锚变了'
        先前节点=先前.get('nodes') if isinstance(先前,dict) else 空列表
        return (not 快照比较.引用相同(先前节点 or [],下一.get('nodes') or [])) or ((len(先前节点 or [])>0 or len(下一.get('nodes') or [])>0) and (None if 先前 is None else 先前.get('anchorSeq'))!=下一.get('anchorSeq'))

    @staticmethod
    def 运行变了(先前:object,下一:dict)->bool:
        '运行中的根或锚变了'
        先前运行=先前.get('running') if isinstance(先前,dict) else None
        return 先前运行 is not 下一.get('running') or ((先前运行 is not None or 下一.get('running') is not None) and (None if 先前 is None else 先前.get('anchorSeq'))!=下一.get('anchorSeq'))

    @staticmethod
    def 部分变了(先前:object,下一:dict)->bool:
        '部分块或锚变了'
        左=先前.get('partial') if isinstance(先前,dict) and isinstance(先前.get('partial'),dict) else None
        右=下一.get('partial') if isinstance(下一.get('partial'),dict) else None
        左空=左 is None
        右空=右 is None
        return (
            (None if 左空 else 左.get('blocks')) is (None if 右空 else 右.get('blocks'))
            and (None if 左空 else 左.get('turn'))==(None if 右空 else 右.get('turn'))
            and (None if 左空 else 左.get('step'))==(None if 右空 else 右.get('step'))
        ) is False or (((左 is not None) or (右 is not None)) and (None if 先前 is None else 先前.get('anchorSeq'))!=下一.get('anchorSeq'))


class 旧切片构建器:
    '作曲器统计和快照顶层旧字段的增量投影'
    def __init__(自身):
        '空切片'
        自身.贡献={}
        自身.定稿贡献={}
        自身.运行贡献={}
        自身.部分贡献={}
        自身.定稿=空列表
        自身.运行调用=空列表
        自身.部分=None
        自身.时间线=None
        自身.回合时机={}
        自身.回合结束={}

    def replace(自身,节点表:list,时间线:object)->dict:
        '整表重建'
        自身.贡献={}
        自身.定稿贡献={}
        自身.运行贡献={}
        自身.部分贡献={}
        for 节点 in 节点表:
            if not isinstance(节点,dict):
                continue
            贡献=旧切片工具.旧贡献(节点)
            自身.贡献[节点.get('key')]=贡献
            自身.索引(节点.get('key'),贡献)
        自身.重建定稿()
        自身.重建运行()
        自身.重建部分()
        自身.更新时间线(时间线)
        return 自身.快照()

    def apply(自身,更新:list,时间线:object)->dict:
        '只重建变了的那一类'
        定稿脏=False
        运行脏=False
        部分脏=False
        for 节点 in 更新:
            if not isinstance(节点,dict):
                continue
            贡献=旧切片工具.旧贡献(节点)
            先前=自身.贡献.get(节点.get('key'))
            if 旧切片工具.贡献相同(先前,贡献):
                continue
            定稿脏=定稿脏 or 旧切片工具.定稿变了(先前,贡献)
            运行脏=运行脏 or 旧切片工具.运行变了(先前,贡献)
            部分脏=部分脏 or 旧切片工具.部分变了(先前,贡献)
            自身.贡献[节点.get('key')]=贡献
            自身.索引(节点.get('key'),贡献)
        if 定稿脏:
            自身.重建定稿()
        if 运行脏:
            自身.重建运行()
        if 部分脏:
            自身.重建部分()
        自身.更新时间线(时间线)
        return 自身.快照()

    def 索引(自身,节点键:object,贡献:dict):
        '分进定稿、运行和部分三张表'
        旧切片工具.更新贡献索引(自身.定稿贡献,节点键,贡献,len(贡献.get('nodes') or [])>0)
        旧切片工具.更新贡献索引(自身.运行贡献,节点键,贡献,贡献.get('running') is not None)
        旧切片工具.更新贡献索引(自身.部分贡献,节点键,贡献,贡献.get('partial') is not None)

    def 重建定稿(自身):
        '按消息序号拼定稿节点'
        定稿=[]
        for 贡献 in 自身.定稿贡献.values():
            for 节点 in 贡献.get('nodes') or []:
                定稿.append(节点)
        定稿.sort(key=旧切片工具.消息序号)
        if not 快照比较.引用相同(自身.定稿,定稿):
            自身.定稿=定稿

    def 重建运行(自身):
        '按锚拼还在跑的工具根'
        列=list(自身.运行贡献.values())
        列.sort(key=旧切片工具.贡献锚)
        运行=[]
        for 贡献 in 列:
            if 贡献.get('running') is not None:
                运行.append(贡献.get('running'))
        if not 快照比较.引用相同(自身.运行调用,运行):
            自身.运行调用=运行

    def 重建部分(自身):
        '锚最大的那份部分助手'
        列=list(自身.部分贡献.values())
        列.sort(key=旧切片工具.贡献锚)
        部分=None
        for 贡献 in reversed(列):
            if 贡献.get('partial') is not None:
                部分=贡献.get('partial')
                break
        左=自身.部分 if isinstance(自身.部分,dict) else None
        右=部分 if isinstance(部分,dict) else None
        if (None if 左 is None else 左.get('blocks')) is not (None if 右 is None else 右.get('blocks')) or (None if 左 is None else 左.get('turn'))!=(None if 右 is None else 右.get('turn')) or (None if 左 is None else 左.get('step'))!=(None if 右 is None else 右.get('step')):
            自身.部分=部分

    def 更新时间线(自身,时间线:object):
        '回合起止时间'
        if 自身.时间线 is 时间线:
            return
        自身.时间线=时间线
        时机={}
        结束表={}
        回合表=时间线.get('turns') if isinstance(时间线,dict) else {}
        值列=回合表.values() if isinstance(回合表,dict) else []
        for 回合 in 值列:
            if not isinstance(回合,dict):
                continue
            起点=回合.get('start')
            if isinstance(起点,dict):
                一条={'startTime':起点.get('time')}
                结束=回合.get('end')
                if isinstance(结束,dict):
                    一条['endTime']=结束.get('time')
                时机[回合.get('turn')]=一条
            结束=回合.get('end')
            if isinstance(结束,dict):
                结束表[回合.get('turn')]=结束.get('seq')
        自身.回合时机=时机
        自身.回合结束=结束表

    def 快照(自身)->dict:
        '当前旧切片'
        return {
            'nodes':自身.定稿,
            'turnTimings':自身.回合时机,
            'turnEnds':自身.回合结束,
            'partial':自身.部分,
            'runningCalls':自身.运行调用,
        }

