'当前会话页眉上的提醒入口。一条时直接打开，多条才展开'
from dataclasses import dataclass as 数据类
from collections.abc import Callable as 可调用
from pywebbridge.元素 import button,div,li,span,time,ul
from ...ui_基础界面组件 import 摆位规格,摆位样式,新锚名
from ...ui_基础界面组件 import 图标垃圾桶16
from ...ui_基础界面组件 import path,svg
from ...ui_基础界面组件 import 组件
from ..日程.日程格式 import 任务名,格式化日程频率,下次运行两段,排序日程记录
from ....工具.时间 import 解析瞬间
from ..选择器.相对时钟 import 现在毫秒
from ....工具.线程调度 import 排期
from ..选择器.目录源 import 目录变了
from ...ui_侧边栏_右侧 import 页签变了
from ..样式_日程目录动作 import 样式模块,所有样式 as 日程目录样式表

__all__=[
    '日程目录动作','日程行','日程目录快照','日程目录规格',
    '读日程目录快照','读日程目录规格','所有样式',
]

所有样式=日程目录样式表
会话视图变了='session/view-invalidated'#界面会话广播
秒毫秒=1000
时钟路径=(
    'M8 14C11.3137 14 14 11.3137 14 8C14 4.68629 11.3137 2 8 2C4.68629 2 2 4.68629 2 8C2 11.3137 4.68629 14 8 14Z',
    'M8 4.31V8.46L11 10.08',
)


@数据类(frozen=True)
class 日程行:
    '菜单里的一行提醒'
    标识:str
    标题:str
    频率:str
    计划于:str
    绝对:str
    相对:str
    逾期:bool
    删除中:bool


@数据类(frozen=True)
class 日程目录快照:
    '缺席时打开态与状态为 None，记录与删除中为空元组'
    打开态:object
    记录表:tuple
    状态:object
    删除中:tuple


@数据类(frozen=True)
class 日程目录规格:
    '这一轮的三个动作与两个源。动作缺席时不响应'
    会话面:object
    目录源:object
    打开详情:可调用|None=None
    删除:可调用|None=None
    重试:可调用|None=None


def 读日程目录快照(打开态,目录快照):
    '两个外部快照只在这里读一次'
    if 目录快照 == None:
        目录={}
    elif type(目录快照) is dict:
        目录=目录快照
    else:
        raise TypeError('日程目录快照必须是 dict')
    记录原文=目录.get('records')
    if 记录原文 is None:
        记录原文=()
    if type(记录原文) not in (list,tuple):
        raise TypeError('日程目录的 records 必须是 list 或 tuple')
    状态=目录.get('status')
    删除原文=目录.get('deleting')
    if 删除原文 is None:
        删除原文=()
    if type(删除原文) not in (list,tuple):
        raise TypeError('日程目录的 deleting 必须是 list 或 tuple')
    return 日程目录快照(
        打开态=打开态,
        记录表=tuple(记录原文),
        状态=状态,
        删除中=tuple(删除原文),
    )


def 读日程目录规格(属性):
    '份额只在这里读一次。两个源缺席时抛 KeyError，宿主必须给'
    if type(属性) is not dict:
        raise TypeError('日程目录动作份额必须是 dict')
    return 日程目录规格(
        会话面=属性['会话面'],
        目录源=属性['目录源'],
        打开详情=属性.get('openTaskDetail'),
        删除=属性.get('onDelete'),
        重试=属性.get('onRetry'),
    )


class 日程目录动作(组件):
    '打开时每秒刷新相对时间。只有一条时直接进详情，多条才展开'
    __样式表__=日程目录样式表
    必需份额=('目录源','会话面')
    __监听事件__=(会话视图变了,页签变了,目录变了)#会话视图、签或目录变了就刷新

    def __init__(自身,属性=None,**关键字参数):
        '只存本地开关、时钟与锚名'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.打开=False
        自身.当前毫秒=0
        自身.定时器=None
        自身.唯一记录标识=None
        自身.状态=None
        自身.锚名=新锚名('日程目录')

    def 渲染(自身):
        '按快照重铺入口与菜单。没有可显示内容时整颗收起'
        #会话未开或除出错外没有记录时收起，并清掉打开态
        规格=读日程目录规格(自身.属性)
        绑定=规格.会话面.binding(自身.属性['sessionId'])
        会话快照=None if 绑定 is None else 绑定.session.读快照()
        打开态=None if 会话快照 is None else 会话快照.openState
        快照=读日程目录快照(打开态,规格.目录源.读快照())
        记录表=快照.记录表
        状态=快照.状态
        if 快照.打开态!='open' or (len(记录表)==0 and 状态!='error'):
            自身.打开=False
            自身.唯一记录标识=None
            自身.状态=None
            return span({'style':'display:contents'})
        #就绪且只有一条时记下标识，供按钮直接打开
        if 自身.当前毫秒==0:
            自身.当前毫秒=现在毫秒()
        已知=len(记录表)
        名字='提醒' if 已知==0 else str(已知)+' 个提醒'
        唯一记录标识=None
        if 状态=='ready' and 已知==1:
            唯一记录标识=记录表[0]['id']
        自身.唯一记录标识=唯一记录标识
        自身.状态=状态
        可展开=唯一记录标识 is None or 自身.打开
        触发属性={
            'type':'button',
            'class':'trigger',
            'data-dsh-css':样式模块,
            'aria-label':名字,
            '被点击时':自身.点击_触发按钮,
        }
        if 可展开:
            触发属性['aria-expanded']='true' if 自身.打开 else 'false'
        钟路=[]
        for 数据 in 时钟路径:
            钟路.append(path({'d':数据,'stroke':'currentColor'}))
        钟=svg({
            'width':'16',
            'height':'16',
            'viewBox':'0 0 16 16',
            'fill':'none',
            'aria-hidden':'true',
            'stroke-width':'1',
        },*钟路)
        子=[button(触发属性,钟,样式={'锚点名称':自身.锚名})]
        #菜单开着才把列表接在按钮后面
        if 自身.打开:
            子.append(自身.计算菜单(快照))
        return div({'class':'root','data-dsh-css':样式模块},*子)

    def 计算菜单(自身,快照):
        '一列提醒。位置由触发钮上的锚名给出，加载、失败和每条记录都在这里成描述'
        #加载与失败各占一行，失败行上带重试
        记录表=快照.记录表
        项列=[]
        if 自身.状态=='loading':
            项列.append(li({
                'class':'row',
                'data-dsh-css':样式模块,
                'role':'status',
            },'正在加载提醒…'))
        if 自身.状态=='error':
            项列.append(li({
                'class':'row',
                'data-dsh-css':样式模块,
            },
                span({'role':'alert'},'无法加载提醒。'),
                button({
                    'type':'button',
                    '被点击时':自身.点击_重读按钮,
                },'重试'),
            ))
        #逾期靠前排成行，再按触发钮的锚名摆菜单
        行表=[]
        for 一条 in 排序日程记录(记录表,自身.当前毫秒):
            两段=下次运行两段(一条['scheduledAt'],自身.当前毫秒)
            计划毫秒=解析瞬间(一条['scheduledAt'])
            逾期=计划毫秒 is not None and 计划毫秒<=自身.当前毫秒
            行表.append(日程行(
                标识=一条['id'],
                标题=任务名(一条),
                频率=格式化日程频率(一条,提醒目录=True),
                计划于=一条['scheduledAt'],
                绝对=两段.绝对,
                相对=两段.相对,
                逾期=逾期,
                删除中=一条['id'] in 快照.删除中,
            ))
        for 当前行 in 行表:
            项列.append(自身.计算行(当前行))
        return ul({
            'class':'menu',
            'data-dsh-css':样式模块,
            'aria-label':'活动提醒',
        },*项列,样式=摆位样式(摆位规格(间隙=5,边距=16),自身.锚名))

    def 计算行(自身,当前行):
        '一条提醒。打开的标题按钮与删除按钮各带自己的回调'
        #打开先关菜单再进详情，删除把这一条的标识交给业主

        def 点击_打开按钮(事件=None,标识=当前行.标识):
            '关掉菜单再打开详情'
            自身.打开=False
            自身.清定时()
            规格=读日程目录规格(自身.属性)
            if 规格.打开详情 is not None:
                规格.打开详情(标识)
            自身.刷新()

        def 点击_删除按钮(事件=None,标识=当前行.标识):
            '删除这一条'
            规格=读日程目录规格(自身.属性)
            if 规格.删除 is not None:
                规格.删除(标识)

        #删除进行中时禁用按钮，逾期改用逾期样式
        删属性={
            'type':'button',
            'class':'deleteButton',
            'data-dsh-css':样式模块,
            'aria-label':'删除提醒：'+当前行.标题,
            'title':'正在删除…' if 当前行.删除中 else '删除',
            '被点击时':点击_删除按钮,
        }
        if 当前行.删除中:
            删属性['disabled']=True
        行类='row rowTask rowOverdue' if 当前行.逾期 else 'row rowTask'
        明类='metadata metadataOverdue' if 当前行.逾期 else 'metadata'
        近类='nextRun metadataOverdue' if 当前行.逾期 else 'nextRun'
        return li({
            'class':行类,
            'data-dsh-css':样式模块,
        },
            span({'class':'body','data-dsh-css':样式模块},
                button({
                    'type':'button',
                    'class':'openButton',
                    'data-dsh-css':样式模块,
                    'aria-label':'打开提醒详情：'+当前行.标题,
                    '被点击时':点击_打开按钮,
                },span({'class':'title','data-dsh-css':样式模块},
                    当前行.标题)),
                span({'class':明类,'data-dsh-css':样式模块},当前行.频率),
                span({'class':近类,'data-dsh-css':样式模块},
                    '下次运行'+' ',
                    time({'dateTime':当前行.计划于},当前行.绝对),
                    span({
                        'class':'nextRunRelative',
                        'data-dsh-css':样式模块,
                    },当前行.相对),
                ),
            ),
            button(删属性,图标垃圾桶16({'size':14})),
        )

    def 点击_触发按钮(自身,事件=None):
        '刷新时钟。单条直接进详情'
        自身.当前毫秒=现在毫秒()
        if 自身.唯一记录标识 is not None and not 自身.打开:
            规格=读日程目录规格(自身.属性)
            if 规格.打开详情 is not None:
                规格.打开详情(自身.唯一记录标识)
            return
        自身.打开=not 自身.打开
        if 自身.打开:
            自身.开始定时()
        else:
            自身.清定时()
        自身.刷新()

    def 点击_重读按钮(自身,事件=None):
        '再读目录'
        规格=读日程目录规格(自身.属性)
        if 规格.重试 is not None:
            规格.重试()

    def 开始定时(自身):
        '打开期间每秒把相对时间往前推一格。走进程内定时堆，不用页面定时器'
        自身.清定时()
        自身.定时器=排期(秒毫秒,自身.每秒到点)

    def 每秒到点(自身):
        '采样一次相对时钟并刷新，再排下一拍'
        自身.当前毫秒=现在毫秒()
        自身.刷新()
        if 自身.打开:
            自身.定时器=排期(秒毫秒,自身.每秒到点)
        else:
            自身.定时器=None

    def 清定时(自身):
        '停掉每秒刷新'
        if 自身.定时器 is None:
            return
        自身.定时器()
        自身.定时器=None

    def 拆除(自身):
        '卸下时清定时'
        自身.清定时()
        super().拆除()
