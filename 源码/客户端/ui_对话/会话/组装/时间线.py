'回合和步骤边界的时间线重算'
from __future__ import annotations
lazy from ...异常 import 对话错误
lazy from ...组件共用 import 组件身份工具

__all__=['会话位置','时间线重建']

会话位置={'kind':'session'}


class 时间线位置工具:
    '''位置记录的纯操作。
    位置是跨包载荷：视图定义与界面都按 kind、turn、step、location 这几个键读，
    所以这里只做判断与比较，不换形态。'''

    @staticmethod
    def 载荷坐标(事件:dict)->dict:
        '事件数据里显式的回合和步骤。turn 为 null 表示会话级'
        数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
        if 数据.get('turn') is None and 'turn' in 数据:
            return {'session':True,'location':None}
        回合值=数据.get('turn')
        步值=数据.get('step')
        回合=(回合值 if isinstance(回合值,int) and not isinstance(回合值,bool) and 回合值>=0
            else None)
        步=(步值 if isinstance(步值,int) and not isinstance(步值,bool) and 步值>=0
            else None)
        if 回合 is None:
            if 步 is None:
                return {'location':None}
            return {'step':步,'location':None}
        if 步 is None:
            return {'turn':回合,'location':None}
        return {'turn':回合,'step':步,'location':None}

    @staticmethod
    def 同步骤(左:dict|None,右:dict)->bool:
        '起止、状态和数据存储都没变'
        return 左 is not None and 左.get('start') is 右.get('start') and 左.get('end') is 右.get('end') and 左.get('status')==右.get('status') and 左.get('data') is 右.get('data')

    @staticmethod
    def 同回合(左:dict|None,右:dict)->bool:
        '起止、状态、数据存储和步骤列表都没变'
        return 左 is not None and 左.get('start') is 右.get('start') and 左.get('end') is 右.get('end') and 左.get('status')==右.get('status') and 左.get('data') is 右.get('data') and 组件身份工具.同引用(左.get('steps') or [],右.get('steps') or [])

    @staticmethod
    def 同位置(左:dict|None,右:dict|None)->bool:
        '两种位置指向同一回合或同一步'
        if 左 is None or 右 is None or 左.get('kind')!=右.get('kind'):
            return 左 is 右
        if 左['kind'] in ('session','unresolved'):
            return True
        if 右['kind'] in ('session','unresolved'):
            return False
        if 左['kind']=='turn' or 右['kind']=='turn':
            return 左['kind']=='turn' and 右['kind']=='turn' and 左['turn']==右['turn']
        return 左.get('turn')==右.get('turn') and 左.get('step')==右.get('step')

    @staticmethod
    def 稿序键(稿:dict)->object:
        '按第一次出现的序号排稿'
        return 稿['firstSeq']


class 时间线重建:
    '按整窗重算时间线，并维护事件序号到位置的索引'
    def 重建(自身,条目列:list)->set:
        '按整窗重算时间线，返回位置变了的序号'
        #整窗扫事件前先放下旧坐标，回合稿按第一次出现的序号建
        先前坐标=自身.坐标
        回合草稿={}
        坐标表={}
        当前回合=None
        当前步骤=None
        def 回合稿(回合:object,序号:object)->dict:
            '没有就建，有则收紧第一序号'
            稿=回合草稿.get(回合)
            if 稿 is None:
                稿={'turn':回合,'firstSeq':序号,'steps':{},'start':None,'end':None}
                回合草稿[回合]=稿
            elif 序号<稿['firstSeq']:
                稿['firstSeq']=序号
            return 稿
        def 步骤稿(回合:object,步:object,序号:object)->dict:
            '挂在所属回合下'
            主人=回合稿(回合,序号)
            稿=主人['steps'].get(步)
            if 稿 is None:
                稿={'turn':回合,'step':步,'firstSeq':序号,'start':None,'end':None}
                主人['steps'][步]=稿
            elif 序号<稿['firstSeq']:
                稿['firstSeq']=序号
            return 稿
        for 条目 in 条目列:
            事件=条目['event']
            显式=时间线位置工具.载荷坐标(事件)
            if 事件['type']=='turn/start':
                当前回合=事件['data']['turn']
                当前步骤=None
            if 事件['type']=='step/start':
                当前回合=事件['data']['turn']
                当前步骤=事件['data']['step']
            if not 显式.get('session') and 显式.get('turn') is not None:
                if 当前回合!=显式['turn']:
                    当前步骤=None
                当前回合=显式['turn']
                if 显式.get('step') is not None:
                    当前步骤=显式['step']
            if 显式.get('session'):
                回合=None
            else:
                回合=显式['turn'] if 显式.get('turn') is not None else 当前回合
            if 显式.get('session') or 事件['type'] in ('turn/start','turn/end'):
                步=None
            else:
                步=显式['step'] if 显式.get('step') is not None else (当前步骤 if 回合==当前回合 else None)
            坐标={'location':None}
            if 回合 is not None:
                坐标['turn']=回合
            if 回合 is not None and 步 is not None:
                坐标['step']=步
            坐标表[事件['seq']]=坐标
            if 回合 is not None:
                回合稿(回合,事件['seq'])
            if 回合 is not None and 步 is not None:
                步骤稿(回合,步,事件['seq'])
            if 事件['type']=='turn/start':
                回合稿(事件['data']['turn'],事件['seq'])['start']=事件
            elif 事件['type']=='turn/end':
                回合稿(事件['data']['turn'],事件['seq'])['end']=事件
            elif 事件['type']=='step/start':
                步骤稿(事件['data']['turn'],事件['data']['step'],事件['seq'])['start']=事件
            elif 事件['type']=='step/end':
                步骤稿(事件['data']['turn'],事件['data']['step'],事件['seq'])['end']=事件
            if 事件['type']=='step/end' and 当前回合==事件['data']['turn'] and 当前步骤==事件['data']['step']:
                当前步骤=None
            if 事件['type']=='turn/end' and 当前回合==事件['data']['turn']:
                当前回合=None
                当前步骤=None
        #稿收成下一份回合，没变的步骤和回合留着原来的身份
        先前回合=自身.时间线['turns']
        下一回合={}
        有序=sorted(回合草稿.values(),key=时间线位置工具.稿序键)
        for 稿 in 有序:
            先前=先前回合.get(稿['turn'])
            先前步骤={}
            if 先前 is not None:
                for 步 in 先前['steps']:
                    先前步骤[步['step']]=步
            步骤=[]
            for 候选 in sorted(稿['steps'].values(),key=时间线位置工具.稿序键):
                if 候选['end'] is not None:
                    状态='closed'
                elif 候选['start'] is None:
                    状态='unknown'
                else:
                    状态='open'
                值={
                    'turn':候选['turn'],
                    'step':候选['step'],
                    'start':候选['start'],
                    'end':候选['end'],
                    'status':状态,
                    'data':自身.步骤数据面(候选['turn'],候选['step']),
                }
                旧=先前步骤.get(候选['step'])
                步骤.append(旧 if 时间线位置工具.同步骤(旧,值) else 值)
            if 稿['end'] is not None:
                状态='closed'
            elif 稿['start'] is None:
                状态='unknown'
            else:
                状态='open'
            值={
                'turn':稿['turn'],
                'start':稿['start'],
                'end':稿['end'],
                'status':状态,
                'steps':步骤,
                'data':自身.回合数据面(稿['turn']),
            }
            旧=先前回合.get(稿['turn'])
            下一回合[稿['turn']]=旧 if 时间线位置工具.同回合(旧,值) else 值
        #序和表都没变就不换时间线对象，再回填位置
        下一序=[稿['turn'] for 稿 in 有序]
        if list(自身.时间线['turnOrder'])==下一序:#列表相等就是同序同值
            回合序=自身.时间线['turnOrder']
        else:
            回合序=下一序
        同表=len(先前回合)==len(下一回合)
        if 同表:
            for 回合,值 in 下一回合.items():
                if 先前回合.get(回合) is not 值:
                    同表=False
                    break
        回合键=set(先前回合.keys())
        回合键.update(下一回合.keys())
        for 回合 in 回合键:
            if 先前回合.get(回合) is not 下一回合.get(回合):
                自身.变更回合.add(回合)
        if not (同表 and 回合序 is 自身.时间线['turnOrder']):
            自身.时间线={'turnOrder':回合序,'turns':下一回合}
        自身.回合步骤.clear()
        for 号码,回合 in 自身.时间线['turns'].items():
            自身.回合步骤[号码]={步['step']:步 for 步 in 回合['steps']}
        自身.坐标=坐标表
        自身.回合序号={}
        for 条目 in 条目列:
            事件=条目['event']
            坐标=自身.坐标[事件['seq']]
            if 坐标.get('turn') is not None:
                自身.索引回合序号(坐标['turn'],事件['seq'])
            坐标['location']=自身.解析(事件['seq'])
        自身.当前回合=当前回合
        自身.当前步骤=当前步骤
        变更=set()
        for 条目 in 条目列:
            事件=条目['event']
            旧=None if 先前坐标.get(事件['seq']) is None else 先前坐标[事件['seq']].get('location')
            新=自身.坐标[事件['seq']].get('location')
            if not 时间线位置工具.同位置(旧,新):
                变更.add(事件['seq'])
        return 变更

    def 追加边界(自身,事件:dict)->set:
        '追加一条回合或步骤边界，只重访所属回合'
        #只接受回合或步骤边界，并按显式坐标收紧当前回合
        if 事件['type'] not in ('turn/start','turn/end','step/start','step/end'):
            raise 对话错误('conversation Location boundary expected, received '+事件['type'])
        显式=时间线位置工具.载荷坐标(事件)
        if 事件['type']=='turn/start':
            自身.当前回合=事件['data']['turn']
            自身.当前步骤=None
        elif 事件['type']=='step/start':
            自身.当前回合=事件['data']['turn']
            自身.当前步骤=事件['data']['step']
        if 显式.get('turn') is not None:
            if 自身.当前回合!=显式['turn']:
                自身.当前步骤=None
            自身.当前回合=显式['turn']
            if 显式.get('step') is not None:
                自身.当前步骤=显式['step']
        回合号=显式['turn'] if 显式.get('turn') is not None else 自身.当前回合
        if 回合号 is None:
            raise 对话错误('conversation boundary '+事件['type']+' has no turn')
        if 事件['type'] in ('turn/start','turn/end'):
            步骤号=None
        else:
            步骤号=显式['step'] if 显式.get('step') is not None else (自身.当前步骤 if 回合号==自身.当前回合 else None)
        旧坐标=自身.坐标.get(事件['seq'])
        坐标={'turn':回合号,'location':None if 旧坐标 is None else 旧坐标.get('location')}
        if 步骤号 is not None:
            坐标['step']=步骤号
        自身.坐标[事件['seq']]=坐标
        自身.索引回合序号(回合号,事件['seq'])
        #步骤边界先改这一步，再带上步骤列表做回合候选
        先前回合=自身.时间线['turns'].get(回合号)
        步骤=list(先前回合['steps']) if 先前回合 is not None else []
        if 事件['type'] in ('step/start','step/end'):
            号码=事件['data']['step']
            索引步骤=自身.回合步骤.get(回合号)
            if 索引步骤 is None:
                索引步骤={}
            先前步骤=索引步骤.get(号码)
            候选={
                'turn':回合号,
                'step':号码,
                'start':事件 if 事件['type']=='step/start' else (None if 先前步骤 is None else 先前步骤.get('start')),
                'end':事件 if 事件['type']=='step/end' else (None if 先前步骤 is None else 先前步骤.get('end')),
                'status':'closed' if 事件['type']=='step/end' or (先前步骤 is not None and 先前步骤.get('end') is not None) else 'open',
                'data':自身.步骤数据面(回合号,号码),
            }
            下一步=先前步骤 if 时间线位置工具.同步骤(先前步骤,候选) else 候选
            索引步骤[号码]=下一步
            自身.回合步骤[回合号]=索引步骤
            下标=-1
            游=0
            while 游<len(步骤):
                if 步骤[游]['step']==号码:
                    下标=游
                    break
                游+=1
            if 下标<0:
                步骤=步骤+[下一步]
            else:
                步骤=[下一步 if 处==下标 else 项 for 处,项 in enumerate(步骤)]
        候选={
            'turn':回合号,
            'start':事件 if 事件['type']=='turn/start' else (None if 先前回合 is None else 先前回合.get('start')),
            'end':事件 if 事件['type']=='turn/end' else (None if 先前回合 is None else 先前回合.get('end')),
            'status':'closed' if 事件['type']=='turn/end' or (先前回合 is not None and 先前回合.get('end') is not None) else ('open' if 事件['type']=='turn/start' or (先前回合 is not None and 先前回合.get('start') is not None) else 'unknown'),
            'steps':步骤,
            'data':自身.回合数据面(回合号),
        }
        #写回时间线后重解析这个回合，结束边界时清掉当前
        回合=先前回合 if 时间线位置工具.同回合(先前回合,候选) else 候选
        回合表=dict(自身.时间线['turns'])
        回合表[回合号]=回合
        if 先前回合 is None:
            回合序=list(自身.时间线['turnOrder'])+[回合号]
        else:
            回合序=自身.时间线['turnOrder']
        自身.时间线={'turnOrder':回合序,'turns':回合表}
        if 回合 is not 先前回合:
            自身.变更回合.add(回合号)
        变更=set()
        for 序号 in 自身.回合序号.get(回合号,set()):
            坐标=自身.坐标[序号]
            先前=坐标.get('location')
            下一=自身.解析(序号)
            坐标['location']=下一
            if not 时间线位置工具.同位置(先前,下一):
                变更.add(序号)
        if 事件['type']=='step/end' and 自身.当前回合==事件['data']['turn'] and 自身.当前步骤==事件['data']['step']:
            自身.当前步骤=None
        if 事件['type']=='turn/end' and 自身.当前回合==事件['data']['turn']:
            自身.当前回合=None
            自身.当前步骤=None
        return 变更

    def 追加非边界(自身,事件:dict):
        '追加一条非边界尾事件'
        显式=时间线位置工具.载荷坐标(事件)
        if 显式.get('session'):
            自身.坐标[事件['seq']]={'location':会话位置}
            return
        if 显式.get('turn') is not None:
            if 自身.当前回合!=显式['turn']:
                自身.当前步骤=None
            自身.当前回合=显式['turn']
            if 显式.get('step') is not None:
                自身.当前步骤=显式['step']
        回合=显式['turn'] if 显式.get('turn') is not None else 自身.当前回合
        步=显式['step'] if 显式.get('step') is not None else (自身.当前步骤 if 回合==自身.当前回合 else None)
        if 显式.get('turn') is not None and 显式.get('step') is not None:
            坐标=dict(显式)
        else:
            坐标={'location':None}
            if 回合 is not None:
                坐标['turn']=回合
            if 回合 is not None and 步 is not None:
                坐标['step']=步
        自身.坐标[事件['seq']]=坐标
        if 回合 is not None:
            自身.索引回合序号(回合,事件['seq'])
        坐标['location']=自身.解析(事件['seq'])

    def 移除助手瞬时(自身,事件列:list):
        '去掉瞬时助手事件，不重建时间线'
        for 事件 in 事件列:
            坐标=自身.坐标.get(事件['seq'])
            回合=None if 坐标 is None else 坐标.get('turn')
            if 回合 is not None:
                序号集=自身.回合序号.get(回合)
                if 序号集 is not None:
                    序号集.discard(事件['seq'])
                    if len(序号集)==0:
                        del 自身.回合序号[回合]
            if 事件['seq'] in 自身.坐标:
                del 自身.坐标[事件['seq']]

    def 插入助手结算(自身,事件:dict):
        '把耐久助手结算插到已经可见的尾巴之前'
        坐标={'turn':事件['data']['turn'],'step':事件['data']['step'],'location':None}
        自身.坐标[事件['seq']]=坐标
        自身.索引回合序号(事件['data']['turn'],事件['seq'])
        坐标['location']=自身.解析(事件['seq'])

    def 索引回合序号(自身,回合:object,序号:object):
        '这个回合拥有的事件序号'
        当前=自身.回合序号.get(回合)
        if 当前 is None:
            当前=set()
            自身.回合序号[回合]=当前
        当前.add(序号)
