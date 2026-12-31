'按会话窗口增量投影原始行，助手流的子行不丢增量'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .....模型后端.llm import 助手流工具#耐久流拆回带时增量
if 仅类型检查:
    from .....依赖.cordis import 上下文
lazy from ..表格模型 import 检查器记录源
lazy from .分组 import 会话日志分组
lazy from .流 import 助手日志流

日志模型变了='inspector/log-changed'#本模型结构变化时广播

class 会话日志模型:
    '会话自己的日志投影。构造时就订事件窗，变化用广播通知'
    def __init__(自身,上下文:上下文,事件窗:object,寿命:上下文):
        '先收下当前窗口，再订后续追加。寿命是会话作用域，用来拆订阅'
        自身.上下文=上下文
        自身.事件窗=事件窗
        自身.事实名=日志模型变了
        自身.行列表=[]
        自身.记录={}
        自身.记录源={}
        自身.根列表=[]
        自身.尝试={}
        自身.分组=会话日志分组()
        自身.已结算根={}
        自身.流缓存={}
        自身.修订=-1
        自身.断开=None
        自身.接受中=False#收下过程中不逐条广播
        def 源变了():
            '事件窗变了就收下'
            自身.接受(自身.事件窗.读快照())
        自身.断开=自身.事件窗.订(源变了)
        自身.接受(自身.事件窗.读快照())
        def 拆():
            '会话作用域结束时退掉事件窗'
            自身.拆除()
        寿命.副作用(拆,'session-inspector: log model')#跟着会话走

    def 读快照(自身)->list:
        '当前表格顺序。单元格内容在各自的记录源里'
        return 自身.行列表

    def 变了(自身,键:str|None=None):
        '一次写入广播一次。键给记录源过滤用'
        自身.上下文.广播(日志模型变了,自身,键)

    def 聊天锚(自身,行键:str)->dict|None:
        '选中行对应的原始事件。子行再带上那一块增量'
        自身.接受(自身.事件窗.读快照())
        根账=None
        for 候选 in 自身.根列表:
            根键=候选['row']['key']
            if 根键==行键 or (候选['stream'] is not None and 行键.startswith(根键+'/chunk:')):
                根账=候选
                break
        if 根账 is None:
            return None
        记录=自身.记录.get(行键)
        if 记录 is None:
            return None
        定位锚={'event':根账['entry']['event']}
        if 根账['row']['key']!=行键:
            定位锚['chunk']=记录['value']
        return 定位锚

    def 选取(自身,目标:dict)->str|None:
        '在已加载日志里找被点中的对话对象，不造新记录'
        当前窗=自身.事件窗.读快照()
        自身.接受(当前窗)
        条目列表=当前窗.entries

        def 同一步(条目:dict)->bool:
            '回合必须相同。点了步骤时步骤也要相同'
            数据=条目['event'].get('data') if isinstance(条目.get('event'),dict) else None
            if not isinstance(数据,dict) or 目标.get('turn') is None:
                return False
            if 数据.get('turn')!=目标.get('turn'):
                return False
            if 目标.get('step') is None:
                return True
            return 数据.get('step')==目标.get('step')

        #调用、序号、助手、步骤、回合，最后才是同一步的任意行
        调用=None
        if 目标.get('callId') is not None:
            for 条目 in 条目列表:
                事件=条目.get('event') or {}
                数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
                if 事件.get('type')=='tool/call' and 数据.get('callId')==目标.get('callId'):
                    调用=条目
                    break
        锚条目=None
        if 目标.get('anchorSeq') is not None:
            for 条目 in 条目列表:
                if (条目.get('event') or {}).get('seq')==目标.get('anchorSeq'):
                    锚条目=条目
                    break
        助手=None
        if 目标.get('nodeKind')=='assistant-step':
            下标=len(条目列表)-1
            while 下标>=0:
                条目=条目列表[下标]
                事件=条目.get('event') or {}
                if 同一步(条目) and (事件.get('type') in ('assistant/message','assistant/attempt') or 条目.get('type')=='transient'):
                    助手=条目
                    break
                下标=下标-1
        步骤=None
        if 目标.get('step') is not None:
            for 条目 in 条目列表:
                事件=条目.get('event') or {}
                if 事件.get('type')=='step/start' and 同一步(条目):
                    步骤=条目
                    break
        回合=None
        if 目标.get('turn') is not None:
            for 条目 in 条目列表:
                事件=条目.get('event') or {}
                数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
                if 事件.get('type')=='turn/start' and 数据.get('turn')==目标.get('turn'):
                    回合=条目
                    break
        兜底=None
        for 条目 in 条目列表:
            if 同一步(条目):
                兜底=条目
                break
        条目=调用 or 锚条目 or 助手 or 步骤 or 回合 or 兜底
        if 条目 is None:
            return None
        if 条目.get('type')=='transient':
            行键='attempt:'+str(条目['event']['data']['attemptId'])
        else:
            序号=条目['event']['seq']
            行键=自身.已结算根.get(序号)
            if 行键 is None:
                行键='event:'+str(序号)

        #推理部位改选块开始那一子行
        if 目标.get('groupPart')=='reasoning':
            for 记录行 in 自身.行列表:
                if 记录行.get('parent')!=行键:
                    continue
                记录=自身.记录.get(记录行['key'])
                增量值=None if 记录 is None else 记录.get('value')
                if isinstance(增量值,dict) and 增量值.get('type')=='block-start' and 增量值.get('blockType')=='reasoning':
                    return 记录行['key']
        return 行键

    def 订(自身,监听:可调用)->object:
        '行记录源按本模型的变化通知。订阅挂在模型自己的广播上'
        def 变化(模型:object,键:str|None=None):
            '只收本模型的广播'
            if 模型 is 自身:
                监听()
        return 自身.上下文.监听(日志模型变了,变化)

    def 拆除(自身):
        '会话作用域结束，退掉事件窗'
        if 自身.断开 is not None:
            自身.断开()
        自身.断开=None

    def 行记录(自身,行键:str)->检查器记录源:
        '行键的记录源。第一次要看时造一个，读值和事件都绑在这一行'
        if 行键 not in 自身.记录:
            自身.记录[行键]=None
        源=自身.记录源.get(行键)
        if 源 is None:
            def 读值()->object:
                '这一行的当前记录'
                return 自身.记录.get(行键)
            def 订源(监听:可调用)->object:
                '这一行变了才通知'
                return 自身.订记录(行键,监听)
            源=检查器记录源(读值,订源)
            自身.记录源[行键]=源
        return 源

    def 订记录(自身,行键:str,监听:可调用)->object:
        '按行键过滤同一模型的事件'
        def 变化(模型:object,键:str|None=None):
            if 模型 is not 自身:
                return
            if 键 is None or 键==行键:
                监听()
        return 自身.上下文.监听(日志模型变了,变化)

    def 放入(自身,行键:str,记录:dict):
        '值的身份没变就不替换快照'
        自身.行记录(行键)
        当前=自身.记录.get(行键)
        if 当前 is None or 当前.get('value') is not 记录['value']:
            自身.记录[行键]=记录
            if 自身.接受中 is False:#整窗还在收时等一次广播
                自身.变了(行键)

    def 接受(自身,当前窗:object):
        '修订没变就跳过。连续追加只加新条目，否则整窗重放'
        if 当前窗.revision==自身.修订:
            return
        自身.接受中=True
        变更=当前窗.change

        #活动行落成耐久后，序号仍指向原来的尝试行
        if 变更.get('kind')=='settle-assistant' and 变更.get('entry') is not None:
            尝试键='attempt:'+str(变更.get('attemptId'))
            if 尝试键 in 自身.尝试:
                自身.已结算根[变更['entry']['event']['seq']]=尝试键
        追加=当前窗.revision==自身.修订+1 and 变更.get('kind')=='append'

        #只有紧挨着的追加才沿用已有行
        if not 追加:
            自身.根列表.clear()
            自身.尝试.clear()
            自身.分组=会话日志分组()
        if 追加:
            下一=list(自身.行列表)
            条目列表=变更.get('entries') or []
        else:
            下一=[]
            条目列表=当前窗.entries
        for 条目 in 条目列表:
            自身.加条目(条目,下一)
        自身.修订=当前窗.revision
        if not 追加:
            自身.修剪(下一)
        自身.行列表=下一
        自身.接受中=False
        自身.变了()

    def 修剪(自身,行列表:list):
        '窗口里不再有的行清掉记录，结算映射也只留还在的根'
        留下=set(记录行['key'] for 记录行 in 行列表)
        for 序号,行键 in list(自身.已结算根.items()):
            if 行键 not in 留下:
                del 自身.已结算根[序号]
        for 行键 in list(自身.记录):
            if 行键 not in 留下:
                del 自身.记录[行键]
                自身.记录源.pop(行键,None)

    def 加根(自身,行键:str,条目:dict,行列表:list,助手流:助手日志流|None=None)->dict:
        '在分组里放一根，并记下它在行列表里的位置'
        记录行=自身.分组.追加({'key':行键,'depth':0},条目['event'])
        根账={'row':记录行,'entry':条目,'stream':助手流,'ordinal':len(自身.根列表),'offset':len(行列表)}
        自身.根列表.append(根账)
        行列表.append(记录行)
        return 根账

    def 加条目(自身,条目:dict,行列表:list):
        '活动尝试合成一行，耐久助手再展开子增量'
        #还在活动时，行键用尝试号，增量挂在这一行下面
        if 条目.get('type')=='transient':
            事件=条目['event']
            数据=事件['data']
            尝试键='attempt:'+str(数据['attemptId'])
            尝试=自身.尝试.get(尝试键)
            if 尝试 is None:
                尝试=自身.加根(尝试键,条目,行列表,助手日志流(尝试键))
                自身.尝试[尝试键]=尝试
            块数=自身.加块(尝试,行列表,事件['time'],数据['chunk'],str(数据['turn'])+'/'+str(数据['step']))
            自身.放入(尝试键,{
                'type':'assistant/live',
                'identity':数据['attemptId'],
                'location':str(数据['turn'])+'/'+str(数据['step']),
                'time':事件['time'],
                'value':{'attemptId':数据['attemptId'],'turn':数据['turn'],'step':数据['step'],'chunks':块数},
            })
            return

        #落成后再写根记录。助手正文按缓存展开，别的事件只有根
        事件=条目['event']
        行键=自身.已结算根.get(事件['seq'])
        if 行键 is None:
            行键='event:'+str(事件['seq'])
        数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
        if 'turn' in 数据:
            位置=str(数据['turn'])
            if 'step' in 数据:
                位置=位置+'/'+str(数据['step'])
        else:
            位置=''
        自身.放入(行键,{'type':事件.get('type'),'identity':str(事件.get('seq')),'time':事件.get('time'),'location':位置,'value':事件})
        if 事件.get('type') in ('assistant/message','assistant/attempt'):
            层次=助手日志流(行键)
            根账=自身.加根(行键,条目,行列表,层次)
            紧凑流=数据.get('stream')
            增量=None if 紧凑流 is None else 自身.流缓存.get(id(紧凑流))
            if 增量 is None:
                增量=助手流工具.展开助手流(紧凑流 or [])
                if 紧凑流 is not None:
                    自身.流缓存[id(紧凑流)]=增量
            for 一项 in 增量:
                自身.加块(根账,行列表,一项['time'],一项['chunk'],位置)
        else:
            自身.加根(行键,条目,行列表)

    def 加块(自身,根账:dict,行列表:list,时间:object,增量块:dict,位置:str)->int:
        '把一块插到助手根下面，并后移后面的根'
        助手流=根账['stream']
        结果=助手流 << 增量块
        记录行=dict(结果['row'])
        记录行['depth']=记录行['depth']+根账['row']['depth']
        行列表.insert(根账['offset']+1+结果['position'],记录行)
        if 'header' in 结果:
            头行=dict(结果['header']['row'])
            头行['depth']=头行['depth']+根账['row']['depth']
            行列表[根账['offset']+1+结果['header']['position']]=头行
        序号=根账['ordinal']+1
        while 序号<len(自身.根列表):
            自身.根列表[序号]['offset']=自身.根列表[序号]['offset']+1
            序号=序号+1
        自身.放入(结果['key'],{'type':增量块.get('type'),'identity':str(结果['index']),'time':时间,'location':位置,'value':增量块})
        if 'collapsed' in 结果:
            键=结果['collapsed']['key']
            先前=自身.记录.get(键)
            if 先前 is not None and 先前.get('collapsedSummary')!=结果['collapsed']['summary']:
                下一=dict(先前)
                下一['collapsedSummary']=结果['collapsed']['summary']
                自身.记录[键]=下一
                if 自身.接受中 is False:#整窗还在收时等一次广播
                    自身.变了(键)
        return len(助手流)
