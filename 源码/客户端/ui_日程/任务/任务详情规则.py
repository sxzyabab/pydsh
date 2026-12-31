'''任务详情的规则形状、校验与运行时间表单'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,h2,h3,header,label,p,section,span,time
lazy from ...ui_基础界面组件 import 胶囊标记
lazy from ...ui_基础界面组件 import 受控输入规格,受控输入
lazy from ...ui_基础界面组件 import 具名图标
lazy from ..装配.日历图标 import 日历图标
lazy from ..选择器.日期选择 import 日期面板
lazy from ..选择器.时钟选择 import 时钟面板
lazy from ....工具.时间 import 重复规则,时间错误
lazy from ..日程.日程格式 import 日程格式工具,日程记录,运行两段
lazy from ..样式_任务管理页 import 样式模块
lazy from .任务菜单 import 任务菜单,菜单项
lazy from .任务定时 import 定时解析
lazy from .任务时刻 import 时刻草稿,时刻文本工具
lazy from .任务管理图标 import 时钟图标

__all__=[
    '任务详情规则页','规则草稿','保存请求','重复选项','工作日','全部星期','标题上限','本地失败',
    '重复说明','星期名称','是工作日规则','规则种类',
]

重复选项=('weekly','weekdays','daily','every-hour','every-minute','every-second','once','cron','rrule')
工作日=(1,2,3,4,5)
全部星期=(1,2,3,4,5,6,7)
标题上限=120
本地失败=(
    '请输入不超过 120 个字符的任务名称',
    '请输入任务内容',
    '请输入至少 1 分钟的间隔',
    '请输入 5 字段的 cron 表达式，例如 0 9 * * 1-5',
    '请输入有效的日期和时间，或检查时间字段',
)
重复说明表=frozendict({
    'weekly':'每周',
    'weekdays':'周一至周五',
    'daily':'每天',
    'every-hour':'每 N 小时',
    'every-minute':'每 N 分钟',
    'every-second':'每 N 秒',
    'cron':'自定义',
    'rrule':'重复规则',
    'once':'仅一次',
})
种类表={'at':'once','after':'once','every':'every','daily':'daily','weekly':'weekly','cron':'cron','rrule':'rrule'}


def 重复说明(种类:str)->str:
    '重复菜单上的中文'
    return 重复说明表[种类]


def 星期名称(日:int)->str:
    '星期按钮上的一个字'
    return '一二三四五六日'[日-1]


def 会话提示(状态:str)->str:
    '原会话那一行'
    if 状态=='loading':
        return '正在加载原会话信息'
    if 状态=='archived':
        return '原会话已归档'
    return '原会话当前不可用'


def 是工作日规则(星期:tuple|list)->bool:
    '正好周一到周五'
    return tuple(星期)==工作日


def 规则种类(记录:日程记录)->str:
    '每周且正好工作日时显示周一至周五'
    if 记录.种类=='weekly' and 是工作日规则(记录.星期):
        return 'weekdays'
    return 种类表[记录.种类]


@数据类(frozen=True)
class 规则草稿:
    '''规则页这一轮的可编辑值。标题与正文是原文，时刻是草稿对象，星期是 ISO 星期号元组。
    存下的一份与显示的一份都长这个形状，两者比较键相同就算没有改动。'''
    标题:str
    正文:str
    种类:str
    时刻:时刻草稿
    星期:tuple

    @classmethod
    def 从记录(类,记录:日程记录)->规则草稿:
        '从存下的记录种出可编辑值'
        return 类(
            标题=记录.标题,
            正文=记录.正文,
            种类=规则种类(记录),
            时刻=时刻草稿.从记录(记录),
            星期=记录.星期,
        )

    def 比较键(自身)->tuple:
        '名字和指令按去掉空白后比较，其余字段逐字比较'
        return (
            自身.标题.strip(),自身.正文.strip(),自身.种类,自身.时刻.日期,
            自身.时刻.时刻,自身.时刻.时区,自身.时刻.秒数,自身.时刻.表达式,
            自身.时刻.重复规则,自身.星期,
        )

    def 时刻键(自身)->tuple:
        '只看时刻的键。种类或任一时刻字段变了才要重交时刻'
        return (
            自身.种类,自身.时刻.日期,自身.时刻.时刻,自身.时刻.时区,
            自身.时刻.秒数,自身.时刻.表达式,自身.时刻.重复规则,自身.星期,
        )

    def 换标题(自身,标题:str)->规则草稿:
        '改名字'
        return 规则草稿(
            标题=标题,正文=自身.正文,种类=自身.种类,时刻=自身.时刻,星期=自身.星期,
        )

    def 换正文(自身,正文:str)->规则草稿:
        '改指令'
        return 规则草稿(
            标题=自身.标题,正文=正文,种类=自身.种类,时刻=自身.时刻,星期=自身.星期,
        )

    def 换种类(自身,种类:str)->规则草稿:
        '换重复种类。每天一档换成工作日时补齐星期'
        if 种类=='weekdays':
            return 规则草稿(
                标题=自身.标题,正文=自身.正文,种类=种类,
                时刻=自身.时刻,星期=工作日,
            )
        return 规则草稿(
            标题=自身.标题,正文=自身.正文,种类=种类,时刻=自身.时刻,星期=自身.星期,
        )

    def 换时刻(自身,时刻:时刻草稿)->规则草稿:
        '改时刻草稿'
        return 规则草稿(
            标题=自身.标题,正文=自身.正文,种类=自身.种类,时刻=时刻,星期=自身.星期,
        )

    def 换星期(自身,星期:tuple|list)->规则草稿:
        '改每周的日子'
        return 规则草稿(
            标题=自身.标题,正文=自身.正文,种类=自身.种类,时刻=自身.时刻,星期=tuple(星期),
        )

    def 错误(自身)->str|None:
        '本地先挡住不合规则的草稿。合格返回 None'
        标题=自身.标题.strip()
        if len(标题)==0 or len(标题)>标题上限:
            return '请输入不超过 120 个字符的任务名称'
        if len(自身.正文.strip())==0:
            return '请输入任务内容'
        if 自身.种类=='every':
            秒=自身.时刻.秒数
            if isinstance(秒,str) and 秒.isdigit() and int(秒)>=60:
                return None
            return '请输入至少 1 分钟的间隔'
        if 自身.种类=='cron':
            if 定时解析.从文本(自身.时刻.表达式) is None:
                return '请输入 5 字段的 cron 表达式，例如 0 9 * * 1-5'
            return None
        if 自身.种类=='rrule':
            try:
                重复规则.解析(自身.时刻.重复规则.strip(),拒绝无效集合位置=True)
            except 时间错误:
                return '请输入有效的重复规则：一行 DTSTART，一行 RRULE'
            return None
        日期=自身.时刻.日期
        if 自身.种类=='once' and not re.match(r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$',日期 or '',re.ASCII):
            return '请输入有效的日期和时间，或检查时间字段'
        if not re.match(r'^[0-9]{2}:[0-9]{2}(:[0-9]{2}(\.[0-9]{1,3})?)?$',自身.时刻.时刻 or '',re.ASCII):
            return '请输入有效的日期和时间，或检查时间字段'
        return None

    def 成变更(自身)->dict:
        '拼出要提交的时刻载荷。工作日一档固定提交周一到周五'
        星期=工作日 if 自身.种类=='weekdays' else 自身.星期
        return 自身.时刻.成变更(自身.种类,星期)


@数据类(frozen=True)
class 保存请求:
    '''一次保存要交给宿主的改动。
    标题、正文与时刻为 None 表示这一项没改；
    期望更新于 是打开编辑器时看到的修订，用来发现并发修改。'''
    标识:str
    期望更新于:str|None
    标题:str|None=None
    正文:str|None=None
    时刻:dict|None=None


class 任务详情规则页:
    '规则页的描述：名字、下次运行、内容和运行时间。任务数据与草稿由 任务详情 提供'

    def 画规则(自身,任务:日程记录,显示:规则草稿,忙:bool,两段:运行两段|None,系统时区:str|None)->list:
        '名字、下次运行、内容和运行时间。返回这一组块，由调用方摊进滚动区'
        #已结束只读名字和内容，否则两个受控框
        块列=[]
        if 任务.状态=='inactive':
            块列.append(header({'class':'detailHeader','data-dsh-css':样式模块},
                h2({'class':'readonlyName','data-dsh-css':样式模块},显示.标题)))
        else:
            块列.append(header({'class':'detailHeader','data-dsh-css':样式模块},
                自身.受控框(受控输入规格(
                    文本=显示.标题,
                    类名='editName',
                    禁用=忙,
                    无障碍名='自动化任务名称',
                    附加属性={'data-dsh-css':样式模块},
                ),自身.改标题)))
        #进行中写下次运行，否则写已结束
        if 任务.状态=='active':
            段=p({},'下次运行'+' ',
                time({'dateTime':任务.计划于},两段.绝对),
                ' ',
                span({'class':'nextRunRelative','data-dsh-css':样式模块},两段.相对),
            )
        else:
            段=p({},'已结束')
        块列.append(div({'class':'nextRun','data-dsh-css':样式模块},段))
        if 任务.状态=='inactive':
            块列.append(p({'class':'readonlyPrompt','data-dsh-css':样式模块},显示.正文))
        else:
            块列.append(自身.受控框(受控输入规格(
                文本=显示.正文,
                多行=True,
                行数=4,
                类名='instruction',
                禁用=忙,
                无障碍名='自动化任务内容',
                附加属性={'data-dsh-css':样式模块},
            ),自身.改指令))
        #运行时间卡收重复表单；句子在本地失败表里时改成当前草稿的错
        卡子=[h3({},'运行时间')]
        for 块 in 自身.画重复(任务,显示,忙,系统时区):
            卡子.append(块)
        错=自身.失败
        if 错 in 本地失败:
            错=显示.错误()
        if 错 is not None and 显示.种类!='every':
            卡子.append(p({
                'class':'ruleHint ruleHintError',
                'data-dsh-css':样式模块,
                'role':'alert',
            },错))
        块列.append(section({
            'class':'ruleCard',
            'data-dsh-css':样式模块,
            'aria-label':'运行时间',
        },*卡子))
        return 块列

    def 受控框(自身,规格:受控输入规格,改文:可调用)->受控输入:
        '一个受控输入。值每轮由规格写进描述，节点随整棵替换'
        return 受控输入(规格,受控输入.交给变更文本(改文))

    def 画重复(自身,任务:日程记录,显示:规则草稿,忙:bool,系统时区:str|None)->list:
        '重复菜单，以及按种类出现的日期、时间和时区'
        #间隔用固定句；种类和记录不一致时用说明，否则用频率
        禁用=忙 or 任务.状态=='inactive'
        种类=显示.种类
        if 种类=='every':
            右文='每 N 小时'
        elif 种类=='cron' or 种类=='rrule' or 规则种类(任务)!=种类:
            右文=重复说明(种类)
        else:
            右文=任务.频率文本(系统时区)
        锚=规则锚('重复',右文,禁用,自身.点击_重复按钮,具名图标.下chevron14({}))
        项列=[]
        for 值 in 重复选项:
            项列.append(菜单项(标识=值,标签=重复说明(值),禁用=禁用))
        结果=[任务菜单(锚,自身.重复开,项列,选中=种类,onSelect=自身.选重复,对齐='end')]
        #按种类接间隔、日期、时刻、星期、cron 或时区
        if 种类=='every':
            秒=显示.时刻.秒数
            框=自身.受控框(受控输入规格(
                文本='' if 秒=='' else str(int(秒)/3600 if str(秒).isdigit() else ''),
                类型='number',
                类名='ruleInput',
                禁用=禁用,
                附加属性={'min':'1','data-dsh-css':样式模块},
            ),自身.改间隔)
            结果.append(div(
                {'class':'ruleRow','data-dsh-css':样式模块},
                label({'class':'ruleLabel','data-dsh-css':样式模块},'重复间隔'),
                框,
                span({'class':'ruleIntervalUnit','data-dsh-css':样式模块},'小时'),
            ))
        if 种类=='once':
            结果.append(自身.画日期触发(显示,禁用))
            if 自身.日期开:
                结果.append(日期面板(显示.时刻.日期,自身.日期锚名,自身.日期视图,
                    自身.改日期视图,自身.选日期))
        if 种类!='cron' and 种类!='every' and 种类!='rrule':
            结果.append(自身.画时间触发(显示,禁用))
            if 自身.时间开:
                结果.append(时钟面板(显示.时刻.时刻,自身.时钟锚名,自身.时钟光标,
                    种类!='cron',自身.改时钟光标,自身.选时间))
        if 种类=='weekly' or 种类=='weekdays':
            结果.append(自身.画星期(显示,禁用))
        if 种类=='cron':
            结果.append(自身.受控框(受控输入规格(
                文本=显示.时刻.表达式,
                类名='ruleInput',
                禁用=禁用,
                附加属性={'data-dsh-css':样式模块},
            ),自身.改表达式))
            解析=定时解析.从文本(显示.时刻.表达式)
            提示文='请输入 5 字段的 cron 表达式，例如 0 9 * * 1-5' if 解析 is None else 解析.预览()
            结果.append(p({'class':'ruleHint','data-dsh-css':样式模块},提示文))
        if 种类=='rrule':
            结果.append(自身.受控框(受控输入规格(
                文本=显示.时刻.重复规则,
                多行=True,
                行数=4,
                类名='ruleInput',
                禁用=禁用,
                无障碍名='重复规则',
                附加属性={'data-dsh-css':样式模块},
            ),自身.改重复规则))
            结果.append(p({'class':'ruleHint','data-dsh-css':样式模块},
                '一行 DTSTART，换行后一行 RRULE'))
        if 种类!='every' and 种类!='rrule':
            结果.append(自身.画时区(显示,禁用,系统时区))
        return 结果

    def 画日期触发(自身,显示:规则草稿,禁用:bool)->button:
        '日期按钮。锚名写在自己的样式上，打开时面板按它定位'
        钮属性={
            'type':'button',
            'class':'ruleInput pickerTrigger',
            'data-dsh-css':样式模块,
            'aria-label':'日期',
            'aria-expanded':'true' if 自身.日期开 else 'false',
            '被点击时':自身.点击_日期按钮,
        }
        if 禁用:
            钮属性['disabled']=''
        return button(钮属性,
            span({},时刻文本工具.斜杠日期(显示.时刻.日期)),
            日历图标('pickerIcon'),
            样式={'锚点名称':自身.日期锚名})

    def 画时间触发(自身,显示:规则草稿,禁用:bool)->button:
        '时间按钮。锚名写在自己的样式上，打开时面板按它定位'
        钮属性={
            'type':'button',
            'class':'ruleInput pickerTrigger',
            'data-dsh-css':样式模块,
            'aria-label':'时间',
            'aria-expanded':'true' if 自身.时间开 else 'false',
            '被点击时':自身.点击_时间按钮,
        }
        if 禁用:
            钮属性['disabled']=''
        return button(钮属性,
            span({},时刻文本工具.秒精度(显示.时刻.时刻)),
            时钟图标(14,'pickerIcon'),
            样式={'锚点名称':自身.时钟锚名})

    def 画星期(自身,显示:规则草稿,禁用:bool)->div:
        '周一到周日的胶囊'
        行子=[]
        for 日 in 全部星期:
            选中=日 in 显示.星期
            胶囊属性={'aria-pressed':'true' if 选中 else 'false'}
            if 禁用:
                胶囊属性['aria-disabled']='true'
            行子.append(胶囊标记(
                星期名称(日),
                选中=选中,点击回调=None if 禁用 else 自身.绑星期(日),
                额外属性=胶囊属性,
            ))
        return div({'class':'ruleWeekdays','data-dsh-css':样式模块},*行子)

    def 画时区(自身,显示:规则草稿,禁用:bool,系统时区:str|None)->任务菜单:
        '时区菜单。本机时区排第一'
        系统=系统时区 or 'UTC'
        当前=显示.时刻.时区 or 系统
        锚=规则锚('时区',日程格式工具.时区名(当前,系统),禁用,自身.点击_时区按钮)
        项列=[]
        if 自身.时区开:
            for 区 in 日程格式工具.时区选项(当前,系统):
                名=日程格式工具.时区名(区,系统)
                if 自身.时区查询 and 自身.时区查询.lower() not in (区+' '+名).lower():
                    continue
                项列.append(菜单项(标识=区,标签=名,禁用=禁用))
            if len(项列)==0:
                项列.append(菜单项(标识='__empty',标签='没有匹配的时区',禁用=True))
        搜索=受控输入(受控输入规格(
            文本=自身.时区查询,
            类名='zoneSearch',
            占位='搜索 UTC 偏移、IANA 标识或城市',
            无障碍名='搜索 UTC 偏移、IANA 标识或城市',
            附加属性={'data-dsh-css':样式模块},
        ),受控输入.交给变更文本(自身.改时区查询))
        return 任务菜单(锚,自身.时区开,项列,列表类名='zoneMenu',头=搜索,
            选中=显示.时刻.时区,onSelect=自身.选时区,对齐='end')

    def 改标题(自身,文本:str):
        '改名字草稿'
        自身.改显示(自身.显示.换标题(文本))

    def 改指令(自身,文本:str):
        '改指令草稿'
        自身.改显示(自身.显示.换正文(文本))

    def 改间隔(自身,文本:str):
        '按小时写回秒。空串就是还没填'
        if 文本=='':
            自身.改显示(自身.显示.换时刻(自身.显示.时刻.换秒数('')))
            return
        秒数=int(round(float(文本)*3600))
        自身.改显示(自身.显示.换时刻(自身.显示.时刻.换秒数(str(秒数))))

    def 改表达式(自身,文本:str):
        '改 cron 原文'
        自身.改显示(自身.显示.换时刻(自身.显示.时刻.换表达式(文本)))

    def 改重复规则(自身,文本:str):
        '改 rrule 原文'
        自身.改显示(自身.显示.换时刻(自身.显示.时刻.换重复规则(文本)))

    def 改时区查询(自身,文本:str):
        '按偏移、标识或城市过滤。菜单只在这一轮按新词重铺'
        自身.时区查询=文本
        自身.刷新()

    def 绑星期(自身,日:int)->可调用:
        '每一天配一个只认自己日号的回调'
        def 点击_星期项(事件:object|None=None):
            '至少留一天'
            当前=list(自身.显示.星期)
            if 日 in 当前 and len(当前)==1:
                return
            if 日 in 当前:
                当前=[项 for 项 in 当前 if 项!=日]
            else:
                当前=sorted(当前+[日])
            自身.改星期(当前)
        return 点击_星期项

    def 点击_重复按钮(自身,事件:object|None=None):
        '展开或收起重复菜单'
        自身.重复开=not 自身.重复开
        自身.刷新()

    def 点击_时区按钮(自身,事件:object|None=None):
        '展开或收起时区菜单'
        自身.时区开=not 自身.时区开
        自身.刷新()


class 规则锚(button):
    '重复与时区两个下拉锚。标签在前，当前值在后'
    def __init__(自身,标签:str,当前文:str,禁用:bool,点开:可调用,图标:object|None=None):
        子=[
            span({'class':'ruleLabel','data-dsh-css':样式模块},标签),
            span({'class':'ruleCurrent','data-dsh-css':样式模块},当前文),
        ]
        if 图标 is not None:
            子.append(图标)
        属性={'type':'button','class':'ruleValue','data-dsh-css':样式模块,
            '被点击时':点开}
        if 禁用:
            属性['disabled']=''
        super().__init__(属性,*子)
