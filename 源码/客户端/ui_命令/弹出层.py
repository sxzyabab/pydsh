from dataclasses import dataclass as 数据类
from ..ui_基础界面组件 import 按名排序
from .选项组 import 分组选项

__all__=['过滤选项','弹出状态','弹出存储','弹出选定控制器','弹出变了']

弹出变了='commands/popup/changed'#弹出存储换值后广播

关闭态={
    'open':False,
    'command':None,
    'status':'pending',
    'options':(),
    'search':'',
    'searchLabels':None,
    'searchMode':'substring',
    'active':0,
    'submitting':False,
    'confirming':None,
    'acknowledged':False,
    'error':None,
}


@数据类
class 弹出状态:
    '当前弹出壳的整份状态'
    当前:dict


class 弹出存储:
    '一场会话弹出壳状态的唯一所有者。变化用 context 广播'
    事件名=弹出变了

    def __init__(自身,上下文):
        '播种关闭态'
        自身.上下文=上下文
        自身.状态=弹出状态(dict(关闭态))

    def 读快照(自身):
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态.当前

    def 设(自身,下一):
        '换一份状态'
        自身.状态.当前=下一
        自身.上下文.广播(自身.事件名)

    def 改(自身,函数):
        '在原状态上改，再广播'
        函数(自身.状态.当前)
        自身.上下文.广播(自身.事件名)


def 错误文本(错误):
    '失败条上的一行。异常取消息，其余转成字符串'
    if isinstance(错误,BaseException):
        return str(错误)
    return str(错误)

def 过滤选项(选项表,搜索,模式='substring'):
    '空搜索保留分组顺序。子串匹配标签和说明；fuzzy-label 在每组内按名称排序'
    查询=搜索.strip().lower()
    组表=分组选项(选项表)
    有组=False
    for 组 in 组表:
        if 组['group'] is not None:
            有组=True
            break
    if 有组:
        有序=[]
        for 组 in 组表:
            有序.extend(组['rows'])
    else:
        有序=list(选项表)
    if 查询=='':
        return 有序
    #fuzzy-label 按组内名称排序。其余模式先对标签，对不上再看说明
    if 模式=='fuzzy-label':
        结果=[]
        for 组 in 组表:
            包装=[]
            for 行 in 组['rows']:
                包装.append({'name':行['label'],'option':行})
            for 行 in 按名排序(包装,查询):
                结果.append(行['option'])
        return 结果
    留下=[]
    for 行 in 有序:
        命中=查询 in 行['label'].lower()
        if 命中 is False:
            明细=行.get('detail')
            if 明细 is not None:
                命中=查询 in 明细.lower()
        if 命中:
            留下.append(行)
    return 留下

class 弹出选定控制器:
    '一场会话的弹出壳。晚到的拉取和结算对不上当前绑定时什么都不写'
    def __init__(自身,依赖):
        '记下消费令牌和还焦，并播种关闭态'
        自身.依赖=依赖
        自身.存储=弹出存储(依赖['ctx'])
        自身.绑定=None

    def open(自身,命令,规格,上下文,片段):
        '打开壳，并按这次规格拉一次选项'
        取文字=规格.get('searchLabels')
        if callable(取文字):
            搜索文字=取文字()
        else:
            搜索文字=None
        绑定={
            'command':命令,
            'spec':规格,
            'context':上下文,
            'segment':片段,
        }
        自身.绑定=绑定
        下一=dict(关闭态)
        下一['open']=True
        下一['command']=命令
        下一['searchLabels']=搜索文字
        if 'searchMode' in 规格 and 规格['searchMode'] is not None:
            下一['searchMode']=规格['searchMode']
        自身.存储.设(下一)
        自身._装载(绑定)

    def _装载(自身,绑定):
        '同一次打开只拉一次。绑定已经换过就丢掉结果'
        try:
            选项=绑定['spec']['options'](绑定['context'],None)
        except Exception as 错误:
            if 自身.绑定 is not 绑定:
                return
            自身.依赖['ctx'].日志.警告('ui-commands: 弹出选项读取失败 command='+str(绑定['command']),错误)
            当前=dict(自身.存储.读快照())
            当前['status']='failed'
            当前['options']=[]
            当前['active']=0
            当前['error']=错误文本(错误)
            自身.存储.设(当前)
            return
        if 自身.绑定 is not 绑定:
            return
        #选项里已标 active 的那一行成为高亮，没有就停在第一行
        当前=dict(自身.存储.读快照())
        行表=过滤选项(选项,当前['search'],当前['searchMode'])
        下标=0
        活跃=0
        找到=False
        for 行 in 行表:
            if 行.get('active') is True:
                活跃=下标
                找到=True
                break
            下标+=1
        if 找到 is False:
            活跃=0
        当前['status']='ready'
        当前['options']=选项
        当前['active']=活跃
        当前['error']=None
        自身.存储.设(当前)

    def retry(自身):
        '失败后再拉一次。搜索文字保留'
        绑定=自身.绑定
        态=自身.存储.读快照()
        if 绑定 is None or 态['open'] is not True or 态['status']!='failed':
            return
        下一=dict(态)
        下一['status']='pending'
        下一['error']=None
        自身.存储.设(下一)
        自身._装载(绑定)

    def setSearch(自身,搜索):
        '只改本地过滤文字，并把高亮放回过滤结果的第一行'
        态=自身.存储.读快照()
        if 态['open'] is not True or 态['submitting'] is True or 态['confirming'] is not None or 搜索==态['search']:
            return
        下一=dict(态)
        下一['search']=搜索
        下一['active']=0
        自身.存储.设(下一)

    def move(自身,方向):
        '在过滤后的行之间循环移动高亮'
        态=自身.存储.读快照()
        if 态['open'] is not True or 态['status']!='ready' or 态['submitting'] is True or 态['confirming'] is not None:
            return
        行表=过滤选项(态['options'],态['search'],态['searchMode'])
        if len(行表)==0:
            return
        下一=dict(态)
        下一['active']=(态['active']+方向+len(行表))%len(行表)
        自身.存储.设(下一)

    def highlight(自身,下标):
        '指针悬停直接指定高亮'
        态=自身.存储.读快照()
        if 态['open'] is not True or 态['status']!='ready' or 态['submitting'] is True or 态['confirming'] is not None:
            return
        行数=len(过滤选项(态['options'],态['search'],态['searchMode']))
        if 下标<0 or 下标>=行数 or 下标==态['active']:
            return
        下一=dict(态)
        下一['active']=下标
        自身.存储.设(下一)

    def select(自身,下标):
        '有风险确认就先停在确认，否则结算这一行'
        绑定=自身.绑定
        态=自身.存储.读快照()
        if 绑定 is None or 态['open'] is not True or 态['status']!='ready' or 态['submitting'] is True or 态['confirming'] is not None:
            return
        行表=过滤选项(态['options'],态['search'],态['searchMode'])
        if 下标<0 or 下标>=len(行表):
            return
        选项=行表[下标]
        if 'confirmation' in 选项 and 选项['confirmation'] is not None:
            下一=dict(态)
            下一['confirming']=选项
            下一['acknowledged']=False
            下一['error']=None
            自身.存储.设(下一)
            return
        自身._结算(绑定,选项)

    def acknowledge(自身,已认):
        '记下风险勾选'
        态=自身.存储.读快照()
        if 态['open'] is not True or 态['submitting'] is True or 态['confirming'] is None or 态['acknowledged'] is 已认:
            return
        下一=dict(态)
        下一['acknowledged']=已认
        自身.存储.设(下一)

    def cancelConfirmation(自身):
        '取消风险门，回到仍开着的选项列表'
        态=自身.存储.读快照()
        if 态['open'] is not True or 态['submitting'] is True or 态['confirming'] is None:
            return
        下一=dict(态)
        下一['confirming']=None
        下一['acknowledged']=False
        自身.存储.设(下一)

    def confirm(自身):
        '勾选之后才结算被拦住的那一行'
        绑定=自身.绑定
        态=自身.存储.读快照()
        if 绑定 is None or 态['open'] is not True or 态['submitting'] is True or 态['confirming'] is None or 态['acknowledged'] is not True:
            return
        自身._结算(绑定,态['confirming'])

    def _结算(自身,绑定,选项):
        '业务选中成功后消费草稿并关闭。失败留在卡片上'
        态=自身.存储.读快照()
        if 自身.绑定 is not 绑定 or 态['open'] is not True or 态['submitting'] is True:
            return
        下一=dict(态)
        下一['submitting']=True
        下一['confirming']=None
        下一['acknowledged']=False
        下一['error']=None
        自身.存储.设(下一)
        try:
            绑定['spec']['onSelect'](选项,绑定['context'])
        except Exception as 错误:
            自身.依赖['ctx'].日志.警告('ui-commands: 弹出选中回调失败 command='+str(绑定['command']),错误)
            if 自身.绑定 is not 绑定:
                return
            当前=dict(自身.存储.读快照())
            当前['submitting']=False
            当前['error']=错误文本(错误)
            自身.存储.设(当前)
            return
        if 自身.绑定 is not 绑定:
            return
        自身.依赖['consume'](绑定['segment'])
        自身.绑定=None
        自身.存储.设(dict(关闭态))
        自身.依赖['focusComposer']()

    def dismiss(自身,选项=None):
        '关掉壳。Escape 可以再把焦点还给编写器'
        if 自身.绑定 is None:
            return
        自身.绑定=None
        自身.存储.设(dict(关闭态))
        if isinstance(选项,dict) and 选项.get('focusComposer') is True:
            自身.依赖['focusComposer']()

    def dispose(自身):
        '会话拆除：清掉状态，不移动焦点'
        自身.绑定=None
        自身.存储.设(dict(关闭态))
