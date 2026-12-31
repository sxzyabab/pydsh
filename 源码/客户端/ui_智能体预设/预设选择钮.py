'新会话画面上的预设选择按钮：按钮、菜单与一次介绍'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,span
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.线程调度 import 线程调度器#介绍定时走进程内定时堆
lazy from ..ui_基础界面组件 import 描边图标集,具名图标
lazy from ..ui_基础界面组件 import 组件
lazy from . import 预设名册
lazy from .选择状态 import 选择快照变了
lazy from .样式_预设选择钮 import 样式模块,所有样式
if 仅类型检查:
    from .名册状态 import 名册快照
    from .选择状态 import 选择快照

__all__=[
    '样式模块标识','样式模块','所有样式','介绍文字延迟毫秒','介绍字符错开毫秒',
    '介绍文字揭开毫秒','介绍字符淡入毫秒',
    '预设选择钮工具','预设选择按钮',
    '会话列表变了','名册快照变了',
]

样式模块标识='预设选择钮样式'

会话列表变了='session/list-changed'#会话列表源换值后广播
名册快照变了='agent-preset/roster-changed'#名册存储换值后广播

介绍文字延迟毫秒=150#图标先入场
介绍字符错开毫秒=40#短名的字间距
介绍文字揭开毫秒=200#长名也在这个窗口里播完
介绍字符淡入毫秒=400#每个字淡入


class 预设选择钮工具:
    '选择钮这一轮要用的介绍错开、主视图判定与展示名'

    @staticmethod
    def 取介绍错开毫秒(字数:int)->int|float:
        '短名按每字上限，长名压进同一个揭开窗口'
        if 字数<=1:
            return 0
        return min(介绍字符错开毫秒,介绍文字揭开毫秒/(字数-1))

    @staticmethod
    def 是主视图(会话表:object,会话标识:object)->bool:
        '没有会话时也算主视图；有会话时按列表行里的留存计数判，没有信息按零算'
        if 会话标识 is None:
            return True
        行=会话表['byId'].get(会话标识) if isinstance(会话表,dict) else None
        if not isinstance(行,dict):
            return False
        保留=行.get('retainedBy')
        if not isinstance(保留,dict):
            return False
        主视图次数=保留.get('mainView')
        if 主视图次数 is None:
            return False
        return 主视图次数>0

    @staticmethod
    def 取可用预设(名册快照:名册快照)->list:
        '健康且在编码工具关闭时仍可见的条目'
        结果=[]
        for 预设条目 in 名册快照.预设条目:
            if 预设名册.预设名册工具.是健康预设(预设条目) is not True:
                continue
            if 名册快照.编码工具开启 is not True and 预设名册.预设名册工具.是编码工具预设(预设条目):
                continue
            结果.append(预设条目)
        return 结果

    @staticmethod
    def 取显示标识(选择快照:选择快照,名册快照:名册快照)->str:
        '暂存优先，其次会话记录的预设，最后名册默认'
        if 选择快照.暂存标识!='':
            return 选择快照.暂存标识
        if 选择快照.主视图预设标识!='':
            return 选择快照.主视图预设标识
        默认条目=预设名册.预设名册工具.取默认条目(名册快照.预设条目)
        if 默认条目 is None:
            return ''
        return 默认条目.标识

    @staticmethod
    def 取显示名称(名册快照:名册快照,标识:str)->str:
        '名册里这一份的展示名；不在册上就用标识'
        预设条目=预设名册.预设名册工具.取预设条目(名册快照,标识)
        if 预设条目 is None:
            return 标识
        return 预设名册.预设名册工具.取预设展示(预设条目).名称


################################ 界面件 ################################

class 介绍文字(span):
    '逐字挂延迟的外壳。动画名与时长留在样式表，结束信号只由 安排介绍定时 负责'
    def __init__(自身,名称:str):
        字符列=list(名称)
        错开毫秒=预设选择钮工具.取介绍错开毫秒(len(字符列))
        片段列=[]
        序号=0
        for 字符 in 字符列:
            延迟=str(介绍文字延迟毫秒+序号*错开毫秒)+'ms'
            #逐字的延迟由字数算出，是运行时值，进不了样式表
            片段列.append(span({'class':'introChar','data-dsh-css':样式模块},字符,
                样式={'animation-delay':延迟}))
            序号=序号+1
        super().__init__({'class':'introText','data-dsh-css':样式模块,
            'aria-hidden':'true'},*片段列)


class 选择按钮(button):
    '图标、名字与下折箭头。介绍中换成逐字揭示'
    def __init__(自身,名称:str,介绍中:bool,展开:bool,点击:可调用):
        图标=具名图标.智能体预设16({'class':'seatIcon introIcon' if 介绍中 else 'seatIcon'})
        图标.属性['data-dsh-css']=样式模块
        子节点列=[图标]
        if 介绍中:
            子节点列.append(介绍文字(名称))
        else:
            子节点列.append(span({'class':'seatLabel','data-dsh-css':样式模块},名称))
        箭头=描边图标集.下箭头({'class':'chevron'})
        箭头.属性['data-dsh-css']=样式模块
        子节点列.append(箭头)
        super().__init__({
            'type':'button','class':'seat','data-dsh-css':样式模块,
            'aria-haspopup':'menu',
            'aria-expanded':'true' if 展开 else 'false',
            'title':'选择新任务使用的 Agent 预设',
            '被点击时':点击,
        },*子节点列)


class 选择条目(button):
    '一个菜单项：名称与说明各一行。选中项挂 aria-current'
    def __init__(自身,预设条目:object,是否已选:bool,点击:可调用):
        展示=预设名册.预设名册工具.取预设展示(预设条目)
        super().__init__({
            'type':'button','role':'menuitem','class':'item','data-dsh-css':样式模块,
            'aria-current':'true' if 是否已选 is True else 'false',
            '被点击时':点击,
        },
            span({'class':'itemName','data-dsh-css':样式模块},展示.名称),
            span({'class':'itemDesc','data-dsh-css':样式模块},
                '暂无描述。' if 展示.说明 is None else 展示.说明))


class 选择菜单(div):
    '一份预设一个菜单项'
    def __init__(自身,可用预设:list,显示标识:str,条目点击:可调用):
        super().__init__({
            'class':'menu','data-dsh-css':样式模块,'role':'menu',
            'aria-label':'可选预设',
        },*[选择条目(预设条目,预设条目.标识==显示标识,条目点击(预设条目.标识))
            for 预设条目 in 可用预设])


class 拒绝条(span):
    '一行拒绝说明，旁边一颗收起的按钮'
    def __init__(自身,名称:str,说明:str,关闭:可调用):
        关闭按钮=button({
            'type':'button','class':'refusalClose','data-dsh-css':样式模块,
            'aria-label':'收起','被点击时':关闭,
        },描边图标集.关闭描边({'size':12}))
        super().__init__({'class':'refusal','data-dsh-css':样式模块,'role':'status'},
            span({},'无法切换到「'+名称+'」：'+说明),
            关闭按钮,
        )


################################ 组件 ################################

class 预设选择按钮(组件):
    '新会话画面上的预设选择按钮。部署没有名册时不画'
    需要页面能力=True#介绍定时要走页级定时
    必需份额=(
        '选择存储','名册存储','会话面',
        '选定预设','确认介绍','清除拒绝',
    )
    __样式表__=所有样式
    __监听事件__=(会话列表变了,选择快照变了,名册快照变了)

    def __init__(自身,属性:dict):
        '菜单开局是合上的，手上没有介绍定时器'
        super().__init__(属性)
        自身.菜单开着=False
        自身.介绍定时器=None

    def 取选择快照(自身)->选择快照:
        '这一轮的选择快照。整份读出，切片在 Python 侧算'
        return 自身.属性['选择存储'].读快照()

    def 取名册快照(自身)->名册快照:
        '这一轮的名册快照'
        return 自身.属性['名册存储'].读快照()

    def 读会话表(自身)->object:
        '这一轮的会话列表快照'
        return 自身.属性['会话面'].list.取快照()

    def 要画(自身)->bool:
        '这一轮画不画选择钮'
        名册快照=自身.取名册快照()
        if 名册快照.状态!='就绪':
            return False
        if 预设选择钮工具.是主视图(自身.读会话表(),自身.属性.get('会话标识')) is not True:
            return False
        return len(预设选择钮工具.取可用预设(名册快照))>0

    def 渲染(自身)->object:
        '一颗按钮，必要时加菜单与拒绝条'
        名册快照=自身.取名册快照()
        选择快照=自身.取选择快照()
        自身.安排介绍定时()
        if 名册快照.状态!='就绪':
            return span({'style':'display:contents'})
        if 预设选择钮工具.是主视图(自身.读会话表(),自身.属性.get('会话标识')) is not True:
            return span({'style':'display:contents'})
        可用预设=预设选择钮工具.取可用预设(名册快照)
        if len(可用预设)==0:
            return span({'style':'display:contents'})
        显示标识=预设选择钮工具.取显示标识(选择快照,名册快照)
        名称=预设选择钮工具.取显示名称(名册快照,显示标识)
        子节点列=[选择按钮(名称,选择快照.介绍中 is True,自身.菜单开着 is True,自身.点击选择按钮)]
        if 自身.菜单开着 is True:
            子节点列.append(选择菜单(可用预设,显示标识,自身.点击条目))
        if 选择快照.拒绝说明!='':
            拒绝名称=预设选择钮工具.取显示名称(名册快照,选择快照.拒绝预设)
            子节点列.append(拒绝条(拒绝名称,选择快照.拒绝说明,自身.点击关闭按钮))
        return div({'class':'pickerRoot','data-dsh-css':样式模块},*子节点列)

    def 点击选择按钮(自身,_事件:object=None):
        '开关菜单。没有可用预设时不响应'
        if len(预设选择钮工具.取可用预设(自身.取名册快照()))==0:
            return
        自身.菜单开着=自身.菜单开着 is not True
        自身.刷新()

    def 点击条目(自身,标识:str)->可调用:
        '合上菜单并选定这一份。返回按位的点击回调'
        def 被点击(_事件:object=None):
            '点菜单里的一份'
            自身.菜单开着=False
            自身.属性['选定预设'](标识)
            自身.刷新()
        return 被点击

    def 点击关闭按钮(自身,_事件:object=None):
        '收起拒绝条。刷新由清除拒绝写入后的订阅带出'
        自身.属性['清除拒绝']()

    def 确认介绍到时(自身):
        '定时到点。先清掉手上的定时器；快照里已经不在介绍就返回'
        自身.介绍定时器=None
        if 自身.取选择快照().介绍中 is not True:
            return
        自身.属性['确认介绍']()

    def 安排介绍定时(自身):
        '先清上一次。选择钮这一轮画出来且介绍中时，按显示名称的字数要一次超时'
        自身.清介绍定时()
        选择快照=自身.取选择快照()
        if 选择快照.介绍中 is not True:
            return
        名册快照=自身.取名册快照()
        if 名册快照.状态!='就绪':
            return
        if 预设选择钮工具.是主视图(自身.读会话表(),自身.属性.get('会话标识')) is not True:
            return
        if len(预设选择钮工具.取可用预设(名册快照))==0:
            return
        名称=预设选择钮工具.取显示名称(名册快照,预设选择钮工具.取显示标识(选择快照,名册快照))
        字数=len(名称)
        #收尾时刻与样式表里的四个时长常量一致，定时器不读动画事件
        总毫秒=介绍文字延迟毫秒+(字数-1)*预设选择钮工具.取介绍错开毫秒(字数)+介绍字符淡入毫秒
        自身.介绍定时器=线程调度器.排期(
            总毫秒 if 总毫秒>1 else 1,自身.确认介绍到时)

    def 清介绍定时(自身):
        '有定时就撤销，再清掉定时。晚到的回调自己会看快照'
        定时器=自身.介绍定时器
        if 定时器 is None:
            return
        自身.介绍定时器=None
        定时器()

    def 拆除(自身):
        '先清介绍定时，再交基类。顺序不能反：基类那一步会把根置空'
        自身.清介绍定时()
        super().拆除()
