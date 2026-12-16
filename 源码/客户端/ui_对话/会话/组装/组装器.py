'按连续事件窗增量组装业务上下文，并物化已登记视图快照'
from .位置索引 import 会话位置索引
from .组装上下文 import 上下文重放,是位置边界,最大发布
from .组装重放 import 重放
from .组装视图 import 视图物化

__all__=['会话节点组装器']

无组={'entries':lambda: [],'forTarget':lambda 目标:None}

class 会话节点组装器(上下文重放,重放,视图物化):
    '一份会话拥有的增量引擎。视图快照从这里读'
    def __init__(自身,事件定义,视图定义,组定义=None):
        '记下三份注册表，并按当前视图定义重置构建器'
        自身.事件定义=事件定义
        自身.视图定义=视图定义
        自身.组定义=无组 if 组定义 is None else 组定义
        自身.上下文={}
        自身.按种类={}
        自身.按序号={}
        自身.按目标={}
        自身.输入={}
        自身.位置=会话位置索引()
        自身.脏=set()
        自身.按目标脏={}
        自身.已修订=set()
        自身.依赖者={}
        自身.视图={}
        自身.组={}
        自身.活动目标=set()
        自身.命中定义=[]
        自身.命中结果=[]
        自身.还有更多=False
        自身.待替换=True
        自身.时间线脏=True
        自身.重置视图构建器()

    def openTurn(自身):
        '最新回合已加载且仍开着时返回回合号'
        快照=自身.位置.快照()
        顺序=快照['turnOrder']
        最新=None if len(顺序)==0 else 顺序[-1]
        回合=None if 最新 is None else 快照['turns'].get(最新)
        if 回合 is not None and 回合.get('status')=='open' and 回合.get('start') is not None:
            return 回合['turn']
        return None

    def replaceWindow(自身,条目列,还有更多):
        '整窗替换后立即发布'
        自身.上下文.clear()
        自身.按种类.clear()
        自身.按序号.clear()
        自身.按目标.clear()
        自身.输入.clear()
        自身.脏.clear()
        自身.按目标脏.clear()
        自身.已修订.clear()
        自身.依赖者.clear()
        自身.还有更多=还有更多
        排序=sorted(条目列,key=lambda 项:项['event']['seq'])
        for 条目 in 排序:
            自身.输入[条目['event']['seq']]=条目
        自身.位置.重建(排序)
        自身.时间线脏=True
        for 条目 in 排序:
            自身.匹配输入(条目)
        自身.重放依赖()
        自身.已修订.clear()
        for 上下文 in 自身.上下文.values():
            自身.标脏(上下文)
        自身.待替换=True
        return 'immediate'

    def append(自身,记录):
        '追加一条尾事件，不扫描已有上下文'
        事件=记录['event']
        if 事件['seq'] in 自身.输入:
            return 'none'
        if len(自身.已修订)>0:
            自身.已修订.clear()
        自身.输入[事件['seq']]=记录
        发布='none'
        if 事件['type']!='assistant/live-chunk' and 是位置边界(事件['type']):
            先前=自身.位置.快照()
            变更=自身.位置.追加边界(事件)
            if 自身.位置.快照() is not 先前:
                自身.时间线脏=True
                发布='immediate'
            自身.重放上下文(自身.刷新匹配位置(变更))
            if len(变更)>0:
                发布='immediate'
        else:
            自身.位置.追加非边界(事件)
        发布=最大发布(发布,自身.匹配输入(记录))
        if 自身.重放已修订依赖者():
            发布='immediate'
        if len(自身.已修订)>0:
            自身.已修订.clear()
        return 发布

    def settleAssistant(自身,尝试标识,条目=None):
        '退役一次助手尝试的瞬时匹配，再套上可选的耐久结算'
        自身.已修订.clear()
        退役=[]
        for 候选 in 自身.输入.values():
            if 候选.get('type')=='transient' and 候选['event']['data']['attemptId']==尝试标识:
                退役.append(候选)
        退役序号=set(项['event']['seq'] for 项 in 退役)
        受影响=set()
        for 序号 in 退役序号:
            del 自身.输入[序号]
            for 上下文 in 自身.按序号.get(序号,[]):
                受影响.add(上下文)
            if 序号 in 自身.按序号:
                del 自身.按序号[序号]
        for 上下文 in 受影响:
            上下文['matches']=[匹配 for 匹配 in 上下文['matches'] if 匹配['event']['seq'] not in 退役序号]
        自身.位置.移除助手瞬时([项['event'] for 项 in 退役])
        发布='none' if len(退役)==0 else 'immediate'
        if 条目 is not None and 条目['event']['seq'] not in 自身.输入:
            自身.输入[条目['event']['seq']]=条目
            自身.位置.插入助手结算(条目['event'])
            待定={}
            发布=最大发布(发布,自身.收集输入(条目,待定))
            自身.应用待定匹配(待定,受影响)
        自身.重放上下文(受影响)
        if 自身.重放已修订依赖者():
            发布='immediate'
        自身.已修订.clear()
        return 发布

    def prepend(自身,条目列,还有更多):
        '向前补一页，保留已有上下文和视图身份'
        自身.已修订.clear()
        发布='none'
        先前还有=自身.还有更多
        新鲜=sorted([项 for 项 in 条目列 if 项['event']['seq'] not in 自身.输入],key=lambda 项:项['event']['seq'])
        for 条目 in 新鲜:
            自身.输入[条目['event']['seq']]=条目
        自身.还有更多=还有更多
        先前时间线=自身.位置.快照()
        变更位置=自身.位置.重建(自身.排序输入())
        if 自身.位置.快照() is not 先前时间线:
            自身.时间线脏=True
        受影响=自身.刷新匹配位置(变更位置)
        待定={}
        for 条目 in 新鲜:
            发布=最大发布(发布,自身.收集输入(条目,待定))
        自身.应用待定匹配(待定,受影响)
        自身.重放上下文(受影响)
        if (len(自身.已修订)>0 or 先前还有!=还有更多) and 自身.重放依赖():
            发布='immediate'
        if len(变更位置)>0:
            发布='immediate'
        自身.已修订.clear()
        return 发布

    def rebuildRegistry(自身):
        '注册表变了就按当前窗重建'
        自身.重置视图构建器()
        return 自身.replaceWindow(自身.排序输入(),自身.还有更多)

    def 排序输入(自身):
        '按事件序号排好的已加载输入'
        return sorted(自身.输入.values(),key=lambda 项:项['event']['seq'])

    def 重置视图构建器(自身):
        '视图定义变了就丢掉对不上的组，并标记整表替换'
        定义列=自身.视图定义.entries()
        目标集=set(项['target'] for 项 in 定义列)
        for 目标,组 in list(自身.组.items()):
            if 目标 not in 目标集 or 自身.组定义.forTarget(目标) is not 组['definition']:
                组['store'].清空()
                del 自身.组[目标]
        自身.视图.clear()
        for 定义 in 定义列:
            def 是否活动(快照,定义=定义):
                '拥有者自己的活动判断'
                判断=定义.get('isActive')
                if 判断 is None:
                    return False
                return 判断(快照)
            视图={
                'target':定义['target'],
                'definition':定义,
                'groupDefinition':自身.组定义.forTarget(定义['target']),
                'isActive':None if 定义.get('isActive') is None else 是否活动,
                'builder':None,
                'snapshot':None,
            }
            自身.视图[定义['target']]=视图
        自身.待替换=True
