'上下文重放、起始索引与依赖者传播'
from ...异常 import 对话错误
from .组装上下文 import 上下文快照,末项,插入下标,起始序号,要求状态

__all__=['重放']

class 重放:
    '按起始匹配重算状态，并传播到依赖者'
    def 重放上下文(自身,上下文集):
        '先校正起始，再按起始序号重放'
        自身.刷新起始(上下文集)
        有序=sorted(上下文集,key=lambda 项:项['startSeq'] if 项['startSeq'] is not None else float('inf'))
        for 上下文 in 有序:
            if 上下文['start'] is None:
                上下文['state']=None
                自身.替换依赖(上下文,{})
                上下文['revision']+=1
                自身.已修订.add(上下文)
                自身.标脏(上下文)
                continue
            自身.重放一个(上下文)

    def 刷新起始(自身,上下文集):
        '起始匹配变了就从种类索引里重插'
        变更=set()
        按种类起始={}
        for 上下文 in 上下文集:
            起始=None
            for 匹配 in 上下文['matches']:
                if 匹配['role']=='start':
                    起始=匹配
                    break
            if 起始 is 上下文['start']:
                continue
            上下文['start']=起始
            上下文['startSeq']=None if 起始 is None else 起始['event']['seq']
            变更.add(上下文)
            列=按种类起始.get(上下文['kind'])
            if 列 is None:
                列=[]
                按种类起始[上下文['kind']]=列
            if 起始 is not None:
                列.append(上下文)
        for 种类,起始列 in 按种类起始.items():
            已有=自身.按种类.get(种类,[])
            自身.按种类[种类]=[项 for 项 in 已有 if 项 not in 变更]
            自身.索引多个已开始(种类,起始列)

    def 重放一个(自身,上下文):
        '从起始匹配重算状态，再按顺序 update'
        起始=上下文['start']
        if 起始 is None:
            上下文['state']=None
            return
        if 上下文['matches'][0] is not 起始:
            raise 对话错误('conversation Context '+上下文['key']+' received an update before its start Match')
        依赖={}
        读者=自身.读者于(起始['event']['seq'],依赖)
        上下文['state']=None
        上下文['state']=要求状态(上下文['definition'],'start',上下文['definition']['start'](上下文快照(上下文),起始,读者))
        自身.替换依赖(上下文,依赖)
        下标=1
        while 下标<len(上下文['matches']):
            匹配=上下文['matches'][下标]
            上下文['state']=要求状态(上下文['definition'],'update',上下文['definition']['update'](上下文快照(上下文),匹配))
            下标+=1
        上下文['revision']+=1
        自身.已修订.add(上下文)
        自身.标脏(上下文)

    def 重放已修订依赖者(自身):
        '修订过的上下文，其依赖者整棵重放'
        if len(自身.依赖者)==0:
            return False
        待定=list(自身.已修订)
        受影响=set()
        下标=0
        while 下标<len(待定):
            依赖=待定[下标]
            for 依赖者 in 自身.依赖者.get(依赖['key'],[]):
                if 依赖者 in 受影响:
                    continue
                受影响.add(依赖者)
                待定.append(依赖者)
            下标+=1
        if len(受影响)>0:
            自身.重放上下文(受影响)
        return len(受影响)>0

    def 读者于(自身,序号之前,依赖):
        'start 用来读前一个同种类上下文'
        def 先前(种类):
            '记下依赖，状态还没有就没有前一个'
            前一个=自身.先前上下文(种类,序号之前)
            依赖[种类]={
                'kind':种类,
                'key':None if 前一个 is None else 前一个['key'],
                'revision':None if 前一个 is None else 前一个['revision'],
                'windowGap':前一个 is None and 自身.还有更多,
            }
            if 前一个 is None or 前一个['state'] is None:
                return None
            序号=起始序号(前一个)
            if 序号 is None:
                return None
            return {
                'key':前一个['key'],
                'kind':前一个['kind'],
                'id':前一个['id'],
                'startSeq':序号,
                'state':前一个['state'],
                'matches':前一个['matches'],
            }
        return {'previous':先前}

    def 先前上下文(自身,种类,序号之前):
        '这个序号之前、已经有状态的最近上下文'
        候选=自身.按种类.get(种类,[])
        下标=插入下标(候选,序号之前)-1
        while 下标>=0:
            项=候选[下标]
            if 项['state'] is not None:
                return 项
            下标-=1
        return None

    def 索引已开始(自身,上下文):
        '新发现的起始按序号插进前驱索引'
        序号=上下文['startSeq']
        if 序号 is None:
            return
        候选=自身.按种类.get(上下文['kind'])
        if 候选 is None:
            候选=[]
        先前=末项(候选)
        if 先前 is None or 先前['startSeq']<序号:
            候选.append(上下文)
        else:
            候选.insert(插入下标(候选,序号),上下文)
        自身.按种类[上下文['kind']]=候选

    def 索引多个已开始(自身,种类,新增):
        '一批起始按序号并进种类索引'
        if len(新增)==0:
            return
        排序=sorted(新增,key=lambda 项:项['startSeq'])
        已有=自身.按种类.get(种类,[])
        合并=[]
        前=0
        加=0
        while 前<len(已有) or 加<len(排序):
            左=已有[前] if 前<len(已有) else None
            右=排序[加] if 加<len(排序) else None
            if 右 is None or (左 is not None and 左['startSeq']<右['startSeq']):
                合并.append(左)
                前+=1
            else:
                合并.append(右)
                加+=1
        自身.按种类[种类]=合并

    def 重放依赖(自身):
        '依赖的前一个上下文变了就重放'
        重放过=False
        有序=sorted(
            [项 for 项 in 自身.上下文.values() if 起始序号(项) is not None],
            key=lambda 项:起始序号(项),
        )
        for 上下文 in 有序:
            if 上下文['state'] is None or len(上下文['dependencies'])==0:
                continue
            之前=起始序号(上下文)
            if 之前 is None:
                continue
            变了=False
            for 依赖 in 上下文['dependencies'].values():
                当前=自身.先前上下文(依赖['kind'],之前)
                窗缺口=当前 is None and 自身.还有更多
                当前键=None if 当前 is None else 当前['key']
                当前修订=None if 当前 is None else 当前['revision']
                if 当前键!=依赖.get('key') or 当前修订!=依赖.get('revision') or 窗缺口!=依赖.get('windowGap'):
                    变了=True
                    break
            if 变了:
                自身.重放一个(上下文)
                重放过=True
        return 重放过
