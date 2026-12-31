'作曲座位上的提问卡片：逐题回答与作曲入口'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,section
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 样式_Markdown文本
lazy from ..ui_基础界面组件 import 按钮所有样式 as 按钮样式
lazy from .约定.槽位 import 已移除卡片,计划审阅于
lazy from .计划审阅面板 import 计划审阅面板
lazy from .样式_计划审阅面板 import 样式模块 as 计划样式模块
lazy from .样式_提问撰写器 import 样式模块,所有样式 as 提问样式
lazy from .提问共用 import 草稿项,存储进度,读存储进度,解析推荐标签,提问流渲染

__all__=['提问撰写器','提问流','所有样式']

所有样式=(*提问样式,*按钮样式,*样式_Markdown文本.所有样式)

#组件订阅的事实名。发布方分别是提问草稿存储与待答提问
提问草稿变了='user-questions/changed'#提问草稿存储广播
提问卡片变了='user-questions/card-changed'#待答提问广播

class 提问流(提问流渲染,组件):
    '逐题回答。草稿在会话存储里，倒计时在卡片上'
    __样式表__=所有样式
    必需份额=('matched','存储')
    __监听事件__=(提问草稿变了,提问卡片变了)

    def __init__(自身,属性:dict):
        '本地开关都从空开始。草稿与题号在每次渲染前按存储重读'
        super().__init__(属性)
        自身.待答=属性['matched']
        自身.键=None
        自身.快照=已移除卡片
        自身.问题列表=()
        自身.问题=None
        自身.下标=0
        自身.草稿=()
        自身.进度=None
        自身.审阅中=False
        自身.可提交=False
        自身.锁定=False
        自身.忙碌=None
        自身.错误=None
        自身.收起=False
        自身.发送经由=None
        自身.等待处置=None
        自身.已恢复等待=False
        自身.已清草稿=False
        自身.已修剪=False
        自身.已按等待=False

    def 渲染(自身)->object:
        '每轮先按份额重读外部状态与本地效果，再整张卡片重算一遍'
        自身.读入()
        自身.同步效果()
        属性={
            'class':'card cardMinimized' if 自身.收起 else 'card',
            'data-dsh-css':样式模块,
            'aria-labelledby':自身.标题标识(),
        }
        子=[自身.计算头()]
        if not 自身.收起:
            子.append(自身.计算体())
            子.append(自身.计算脚())
        return section(属性,*子)

    def 标题标识(自身)->str:
        '标题的无障碍标识。请求键加题号，换题就换标识'
        return 'question-'+自身.待答.key+'-'+str(自身.下标)

    def 读入(自身):
        '只读字段：问题、卡片快照、存储里的草稿与题号'
        自身.同步键()
        待=自身.属性['matched']
        自身.待答=待
        自身.问题列表=待.questions
        自身.审阅中=待.review is not None
        自身.快照=待.读快照()
        自身.进度=自身.读进度()
        自身.下标=0
        if 自身.进度 is not None:
            自身.下标=自身.进度.题号
        if 自身.下标>=len(自身.问题列表):
            自身.下标=0
        if 自身.审阅中 or 自身.进度 is None:
            自身.草稿=自身.初始草稿()
        else:
            自身.草稿=自身.进度.草稿
        自身.恢复等待()
        自身.问题=自身.问题列表[自身.下标]
        自身.可提交=自身.快照.通道!='none'
        自身.锁定=自身.忙碌 is not None or 自身.审阅中

    def 同步键(自身):
        '换了一张卡就把一次性开关与本地反馈清掉，草稿交给存储决定'
        键=自身.属性['matched'].key
        if 键==自身.键:
            return
        自身.键=键
        自身.忙碌=None
        自身.错误=None
        自身.收起=False
        自身.发送经由=None
        自身.等待处置=None
        自身.已恢复等待=False
        自身.已清草稿=False
        自身.已修剪=False
        自身.已按等待=False

    def 读进度(自身)->存储进度|None:
        '取出这一条进度。只接受还对得上这批题的草稿'
        存储=自身.属性['存储']
        键=自身.属性['matched'].key
        def 选取(状态:object)->object:
            '取出这一条的进度'
            表=状态.进度表
            if 键 not in 表:
                return None
            return 表[键]
        return 读存储进度(选取(存储.读快照()),len(自身.问题列表))

    def 初始草稿(自身)->tuple:
        '只读卡用记录。活卡片把首项推荐当作还没提交的草稿'
        待=自身.待答
        记录={}
        if 待.review is not None:
            for 答案 in 待.review:
                记录[答案.编号]=答案
        结果=[]
        for 问题 in 自身.问题列表:
            答案=None
            if 问题.编号 in 记录:
                答案=记录[问题.编号]
            选择=[]
            自定义=''
            跳过=False
            if 答案 is not None:
                选择=list(答案.选择)
                自定义=答案.自定义
                跳过=len(答案.选择)==0 and 答案.自定义==''
            elif len(问题.选项)>0:
                首个=问题.选项[0]
                if 解析推荐标签(首个.标签).推荐:
                    选择=[首个.标签]
            结果.append(草稿项(
                选择=tuple(选择),自定义=自定义,跳过=跳过))
        return tuple(结果)

    def 恢复等待(自身):
        '存储里的等待优先。草稿已经和初始不同就当成正在编辑'
        if 自身.已恢复等待:
            return
        自身.已恢复等待=True
        if 自身.审阅中 or 自身.进度 is None:
            return
        if 自身.进度.等待 is not None:
            自身.等待处置=自身.进度.等待
            return
        初始=自身.初始草稿()
        序=0
        for 项 in 自身.进度.草稿:
            原=初始[序]
            if 项.选择!=原.选择 or 项.自定义!='' or 项.跳过:
                自身.等待处置='editing'
                return
            序=序+1

    def 同步效果(自身):
        '瀑布送出后若工作已继续就请用户再交一次；关闭、修剪与恢复等待各做一次'
        快照=自身.快照
        if 自身.发送经由=='waterfall' and 快照.状态=='continued':
            自身.发送经由=None
            自身.忙碌=None
            自身.错误='回答未送达，工作已继续，请再提交一次。'
        if 快照.已关 and not 自身.已清草稿:
            自身.已清草稿=True
            自身.属性['存储'].清除(自身.待答.key)
        if not 自身.已修剪:
            自身.已修剪=True
            自身.属性['存储'].修剪(自身.待答.活键())
        if not 自身.已按等待:
            自身.已按等待=True
            if 自身.等待处置=='waiting':
                自身.待答.慢慢答()
            if 自身.等待处置=='editing':
                自身.待答.开始编辑()

    def 替换进度(自身,下标:int,草稿列:tuple):
        '写回这一条的题号、草稿和等待'
        项表=[]
        for 项 in 草稿列:
            项表.append(项.作存储项())
        进度={'index':下标,'drafts':项表}
        if 自身.等待处置 is not None:
            进度['wait']=自身.等待处置
        自身.属性['存储'].替换(自身.属性['matched'].key,进度)

    def 已答(自身,问题项:草稿项)->bool:
        '选了或写了非空白自定义就算答了'
        return len(问题项.选择)>0 or 问题项.自定义.strip()!=''

    def 确保编辑(自身):
        '第一次改动就停掉前台倒计时'
        if 自身.等待处置 is not None:
            return
        自身.等待处置='editing'
        自身.待答.开始编辑()

    def 改草稿(自身,更新:可调用,下一标:int|None=None):
        '改当前题并清掉错误。单选可以顺便翻到下一题'
        自身.确保编辑()
        if 下一标 is None:
            下一标=自身.下标
        新=[]
        序=0
        for 项 in 自身.草稿:
            if 序==自身.下标:
                新.append(更新(项))
            else:
                新.append(项)
            序=序+1
        自身.替换进度(下一标,tuple(新))
        自身.错误=None

    def 选择(自身,标签:str):
        '多选切换这一项。单选替换选择，不是最后一题就翻页'
        多选=自身.问题.多选
        最后=自身.下标>=len(自身.问题列表)-1
        def 更新(当前:草稿项)->草稿项:
            '写出这一题的新草稿'
            if 多选:
                if 标签 in 当前.选择:
                    选=tuple([项 for 项 in 当前.选择 if 项!=标签])
                else:
                    选=tuple(list(当前.选择)+[标签])
                return 草稿项(选择=选,自定义=当前.自定义,跳过=False)
            return 草稿项(选择=(标签,),自定义='',跳过=False)
        下一=自身.下标
        if not 多选 and not 最后:
            下一=自身.下标+1
        自身.改草稿(更新,下一)

    def 点击_选项(自身,标签:str)->可调用:
        '点这一项的回调。标签按值记在闭包里，事件参数丢掉'
        def 点击_选项(事件:object=None):
            '选中这一项'
            自身.选择(标签)
        return 点击_选项

    def 点击_慢慢答按钮(自身,事件:object=None):
        '停掉倒计时，并把这个选择存进草稿'
        自身.等待处置='waiting'
        自身.待答.慢慢答()
        自身.替换进度(自身.下标,自身.草稿)
        自身.刷新()

    def 收起流(自身,事件:object=None):
        '能从工具调用打开的只离开座位。否则取消整组'
        待=自身.待答
        if 待.dismissal=='hide':
            待.收起()
            return
        if not 自身.可提交:
            自身.错误='当前无法提交，请稍候再试。'
            自身.刷新()
            return
        自身.忙碌='cancel'
        自身.错误=None
        自身.发送经由='waterfall'
        自身.刷新()
        try:
            待.收起()
        except Exception as 原因:
            自身.发送经由=None
            自身.忙碌=None
            自身.错误=str(原因)
            自身.刷新()

    def 提交草稿(自身,草稿列:tuple):
        '每题都要答完或跳过。瀑布送出后先保持忙碌，远程送出后再收起'
        缺=-1
        序=0
        for 项 in 草稿列:
            if not (自身.已答(项) or 项.跳过):
                缺=序
                break
            序=序+1
        if 缺>=0:
            自身.替换进度(缺,草稿列)
            自身.错误='请先完成这道问题。'
            自身.刷新()
            return
        if not 自身.可提交:
            自身.错误='当前无法提交，请稍候再试。'
            自身.刷新()
            return
        答案=[]
        序=0
        for 问题 in 自身.问题列表:
            值=草稿列[序]
            if 值.跳过:
                答案.append({'id':问题.编号,'selected':[]})
            else:
                自定义=值.自定义.strip()
                条={'id':问题.编号,'selected':[]}
                if 自定义=='' or 问题.多选:
                    条['selected']=list(值.选择)
                if 自定义!='':
                    条['custom']=自定义
                答案.append(条)
            序=序+1
        自身.忙碌='answer'
        自身.错误=None
        通道=自身.待答.读快照().通道
        自身.发送经由='waterfall' if 通道=='waterfall' else None
        自身.刷新()
        try:
            自身.待答.作答({'answers':答案})
        except Exception as 原因:
            自身.发送经由=None
            自身.忙碌=None
            自身.错误=str(原因)
            自身.刷新()
            return
        if 通道!='rpc':
            return
        自身.发送经由=None
        自身.忙碌=None
        自身.错误=None
        try:
            自身.待答.收起()
        except Exception:
            #答案已经送出，只是面板没关上；把这句话留在反馈行
            自身.错误='回答已发送；面板未能关闭。'
        自身.刷新()

    def 继续(自身,事件:object=None):
        '这一题有答案才翻页。最后一题则送出整批'
        if not 自身.已答(自身.草稿[自身.下标]):
            自身.错误='请选择一个选项或填写自定义答案。'
            自身.刷新()
            return
        if 自身.下标<len(自身.问题列表)-1:
            自身.替换进度(自身.下标+1,自身.草稿)
            自身.错误=None
            return
        自身.提交草稿(自身.草稿)

    def 改自定义(自身,事件:object):
        '多选保留已选。单选的自定义答案替换选择'
        值=事件.target.value
        多选=自身.问题.多选
        def 更新(当前:草稿项)->草稿项:
            '写上自定义并取消跳过'
            if 多选:
                选=tuple(当前.选择)
            else:
                选=()
            return 草稿项(选择=选,自定义=值,跳过=False)
        自身.改草稿(更新)

    def 自定义按键(自身,事件:object):
        '回车继续。换行和输入法组合留给文本框'
        组合=事件.isComposing is True or 事件.keyCode==229
        if 事件.key!='Enter' or 事件.shiftKey or 组合:
            return
        事件.preventDefault()
        自身.继续()

    def 选项按键(自身,事件:object):
        '选项上的回车直接送出当前草稿'
        if 事件.key!='Enter':
            return
        事件.preventDefault()
        自身.提交草稿(自身.草稿)

    def 跳过(自身,事件:object=None):
        '这一题记成跳过。最后一题就送出'
        自身.确保编辑()
        新=[]
        序=0
        for 项 in 自身.草稿:
            if 序==自身.下标:
                新.append(草稿项(选择=(),自定义='',跳过=True))
            else:
                新.append(项)
            序=序+1
        能翻=自身.下标<len(自身.问题列表)-1
        下一=自身.下标
        if 能翻:
            下一=自身.下标+1
        自身.替换进度(下一,tuple(新))
        自身.错误=None
        if 能翻:
            自身.刷新()
            return
        自身.提交草稿(tuple(新))

    def 上一题(自身,事件:object=None):
        '只翻页，不改答案'
        自身.替换进度(自身.下标-1,自身.草稿)
        自身.错误=None
        自身.刷新()

    def 下一题(自身,事件:object=None):
        '只翻页，不改答案'
        自身.替换进度(自身.下标+1,自身.草稿)
        自身.错误=None
        自身.刷新()

    def 切换收起(自身,事件:object=None):
        '收到标题条，或再展开'
        自身.收起=not 自身.收起
        自身.刷新()

class 提问撰写器(组件):
    '作曲链上的提问入口。计划审阅和逐题回答互不抢同一条请求'
    __样式表__=()
    必需份额=('matched','存储')

    def __init__(自身,属性:dict):
        '只记这一轮的份额。呈现由 选呈现 算'
        super().__init__(属性)

    def 选呈现(自身)->tuple:
        '按问题意图选呈现。两条呈现都按请求键复用同一个子实例'
        待=自身.属性['matched']
        if 计划审阅于(待.questions) is None:
            return 提问流,待
        return 计划审阅面板,待

    def 子组件(自身)->tuple:
        '一轮只呈现一个子视图。类变了渲染器会拆掉旧的再建新的'
        类,待=自身.选呈现()
        份额={'matched':待}
        if 类 is 提问流:
            份额['存储']=自身.属性['存储']
        else:
            份额['renderSlot']=自身.属性['renderSlot']
        return (('视图',类,份额),)

    def 渲染(自身)->object:
        '外框里只放子视图的坑。样式模块与请求键跟着呈现换'
        类,待=自身.选呈现()
        模块=样式模块
        if 类 is 计划审阅面板:
            模块=计划样式模块
        return div({
            'class':'frame',
            'data-dsh-css':模块,
            'data-question-key':待.key,
        },自身.取坑('视图'))
