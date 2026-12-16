'任务详情的规则形状、校验与运行时间表单'
import json
import re
from pywebbridge.元素 import button,div,h2,h3,header,label,p,section,span,time
from ...ui_基础界面组件 import 胶囊标记
from ...ui_基础界面组件 import 受控输入规格,受控输入,交给变更文本
from ...ui_基础界面组件 import 图标下chevron14
from ..装配.日历图标 import 日历图标
from ..选择器.日期选择 import 日期面板
from ..选择器.时钟选择 import 时钟面板
from ..日程.日程格式 import 格式化日程频率,时区名,时区选项
from ..样式_任务管理页 import 样式模块
from .任务菜单 import 任务菜单
from .任务定时 import 解析定时表达式,定时预览
from .任务时刻 import 斜杠日期,秒精度,时刻草稿
from .任务管理图标 import 画时钟描述

__all__=[
    '任务详情规则页','重复选项','间隔秒','工作日','全部星期','标题上限','本地失败',
    '重复说明','星期名称','规则覆盖','会话提示','是工作日规则','规则种类',
    '规则值','比较键','草稿错误','补秒','规则变更',
]

class _规则锚(button):
    '重复与时区两个下拉锚。标签在前，当前值在后'
    def __init__(自身,标签,当前文,禁用,点开,图标=None):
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
重复选项=('weekly','weekdays','daily','every-hour','every-minute','every-second','once','cron')
间隔秒={'second':1,'minute':60,'hour':3600}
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

def 重复说明(种类):
    '重复菜单上的中文'
    if 种类=='weekly':
        return '每周'
    if 种类=='weekdays':
        return '周一至周五'
    if 种类=='daily':
        return '每天'
    if 种类=='every-hour':
        return '每 N 小时'
    if 种类=='every-minute':
        return '每 N 分钟'
    if 种类=='every-second':
        return '每 N 秒'
    if 种类=='cron':
        return '自定义'
    return '仅一次'

def 星期名称(日):
    '星期按钮上的一个字'
    if 日==1:
        return '一'
    if 日==2:
        return '二'
    if 日==3:
        return '三'
    if 日==4:
        return '四'
    if 日==5:
        return '五'
    if 日==6:
        return '六'
    return '日'

def 规则覆盖(键):
    '保存失败时换成页面上的短句'
    if 键=='编辑期间任务已变化，草稿已保留。请在刷新后取消并重新打开编辑器，以修改最新规则':
        return '任务在保存前已发生变化。当前显示已保存的规则，请重试'
    if 键=='此任务当前不可用，草稿已保留。请取消以关闭编辑器':
        return '此任务当前不可用'
    if 键=='无法确认时间修改是否已保存。草稿已保留，请在重试前检查任务':
        return '无法确认规则是否已更新。当前显示已保存的规则'
    return 键

def 会话提示(状态):
    '原会话那一行'
    if 状态=='loading':
        return '正在加载原会话信息'
    if 状态=='archived':
        return '原会话已归档'
    return '原会话当前不可用'

def 是工作日规则(星期):
    '正好周一到周五'
    if len(星期)!=len(工作日):
        return False
    for 日 in 工作日:
        if 日 not in 星期:
            return False
    return True

def 规则种类(记录):
    '每周且正好工作日时显示周一至周五'
    if 记录.get('kind')=='weekly' and 是工作日规则(记录.get('weekdays') or []):
        return 'weekdays'
    表={'at':'once','after':'once','every':'every','daily':'daily','weekly':'weekly','cron':'cron'}
    return 表[记录['kind']]

def 规则值(记录):
    '从存下的记录种出可编辑值'
    return {
        'title':记录.get('title') or '',
        'prompt':记录.get('prompt') or '',
        'kind':规则种类(记录),
        'draft':时刻草稿(记录),
        'weekdays':list(记录.get('weekdays') or []),
    }

def 比较键(显示):
    '名字和指令按去掉空白后比较'
    草稿=显示['draft']
    return json.dumps([
        显示['title'].strip(),显示['prompt'].strip(),显示['kind'],
        草稿['date'],草稿['time'],草稿['timeZone'],草稿['seconds'],草稿['expression'],显示['weekdays'],
    ],ensure_ascii=False,separators=(',',':'))

def 草稿错误(显示):
    '本地先挡住不合规则的草稿'
    标题=显示['title'].strip()
    if len(标题)==0 or len(标题)>标题上限:
        return '请输入不超过 120 个字符的任务名称'
    if len(显示['prompt'].strip())==0:
        return '请输入任务内容'
    if 显示['kind']=='every':
        秒=显示['draft']['seconds']
        if isinstance(秒,str) and 秒.isdigit() and int(秒)>=60:
            return None
        return '请输入至少 1 分钟的间隔'
    if 显示['kind']=='cron':
        if 解析定时表达式(显示['draft']['expression']) is None:
            return '请输入 5 字段的 cron 表达式，例如 0 9 * * 1-5'
        return None
    日期=显示['draft']['date']
    if 显示['kind']=='once' and not re.match(r'^\d{4}-\d{2}-\d{2}$',日期 or ''):
        return '请输入有效的日期和时间，或检查时间字段'
    if not re.match(r'^\d{2}:\d{2}(:\d{2}(\.\d{1,3})?)?$',显示['draft']['time'] or ''):
        return '请输入有效的日期和时间，或检查时间字段'
    return None

def 补秒(时间):
    '只填了时分就补上秒'
    if isinstance(时间,str) and len(时间)==5:
        return 时间+':00'
    return 时间

def 规则变更(草稿,种类,星期):
    '按当前选择拼出要提交的时刻'
    if 种类=='once':
        return {'kind':'at','at':{'date':草稿['date'],'time':补秒(草稿['time']),'time_zone':草稿['timeZone'].strip()}}
    if 种类=='every':
        return {'kind':'every','every_seconds':int(草稿['seconds'])}
    if 种类=='daily':
        return {'kind':'daily','daily':{'time':补秒(草稿['time']),'time_zone':草稿['timeZone'].strip()}}
    if 种类=='cron':
        return {'kind':'cron','cron':{'expression':草稿['expression'].strip(),'time_zone':草稿['timeZone'].strip()}}
    日=list(工作日) if 种类=='weekdays' else list(星期)
    return {'kind':'weekly','weekly':{'time':补秒(草稿['time']),'time_zone':草稿['timeZone'].strip(),'weekdays':日}}


class 任务详情规则页:
    '规则页的描述：名字、下次运行、内容和运行时间。任务数据与草稿由 任务详情 提供'

    def 画规则(自身,任务,显示,忙,两段,系统时区):
        '名字、下次运行、内容和运行时间。返回这一组块，由调用方摊进滚动区'
        #已结束只读名字和内容，否则两个受控框
        块列=[]
        if 任务.get('status')=='inactive':
            块列.append(header({'class':'detailHeader','data-dsh-css':样式模块},
                h2({'class':'readonlyName','data-dsh-css':样式模块},显示['title'])))
        else:
            块列.append(header({'class':'detailHeader','data-dsh-css':样式模块},
                自身.受控框(受控输入规格(
                    文本=显示['title'],
                    类名='editName',
                    禁用=忙,
                    无障碍名='自动化任务名称',
                    附加属性={'data-dsh-css':样式模块},
                ),自身.改标题)))
        #进行中写下次运行，否则写已结束
        if 任务.get('status')=='active':
            段=p({},'下次运行'+' ',
                time({'dateTime':任务.get('scheduledAt') or ''},两段.绝对),
                ' ',
                span({'class':'nextRunRelative','data-dsh-css':样式模块},两段.相对),
            )
        else:
            段=p({},'已结束')
        块列.append(div({'class':'nextRun','data-dsh-css':样式模块},段))
        if 任务.get('status')=='inactive':
            块列.append(p({'class':'readonlyPrompt','data-dsh-css':样式模块},显示['prompt']))
        else:
            块列.append(自身.受控框(受控输入规格(
                文本=显示['prompt'],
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
            错=草稿错误(显示)
        if 错 is not None and 显示['kind']!='every':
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

    def 受控框(自身,规格,改文):
        '一个受控输入。值每轮由规格写进描述，节点随整棵替换'
        return 受控输入(规格,交给变更文本(改文))

    def 画重复(自身,任务,显示,忙,系统时区):
        '重复菜单，以及按种类出现的日期、时间和时区'
        #间隔用固定句；种类和记录不一致时用说明，否则用频率
        禁用=忙 or 任务.get('status')=='inactive'
        种类=显示['kind']
        if 种类=='every':
            右文='每 N 小时'
        elif 种类=='cron' or 规则种类(任务)!=种类:
            右文=重复说明(种类)
        else:
            右文=格式化日程频率(任务,系统时区)
        锚=_规则锚('重复',右文,禁用,自身.点击_重复按钮,图标下chevron14({}))
        项列=[]
        for 值 in 重复选项:
            项列.append({'id':值,'label':重复说明(值),'disabled':禁用})
        结果=[任务菜单(锚,自身.重复开,项列,选中=种类,onSelect=自身.选重复,对齐='end')]
        #按种类接间隔、日期、时刻、星期、cron 或时区
        if 种类=='every':
            秒=显示['draft']['seconds']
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
                结果.append(日期面板(显示['draft']['date'],自身.日期锚名,自身.日期视图,
                    自身.改日期视图,自身.选日期))
        if 种类!='cron' and 种类!='every':
            结果.append(自身.画时间触发(显示,禁用))
            if 自身.时间开:
                结果.append(时钟面板(显示['draft']['time'],自身.时钟锚名,自身.时钟光标,
                    种类!='cron',自身.改时钟光标,自身.选时间))
        if 种类=='weekly' or 种类=='weekdays':
            结果.append(自身.画星期(显示,禁用))
        if 种类=='cron':
            结果.append(自身.受控框(受控输入规格(
                文本=显示['draft']['expression'],
                类名='ruleInput',
                禁用=禁用,
                附加属性={'data-dsh-css':样式模块},
            ),自身.改表达式))
            解析=解析定时表达式(显示['draft']['expression'])
            提示文='请输入 5 字段的 cron 表达式，例如 0 9 * * 1-5' if 解析 is None else 定时预览(解析)
            结果.append(p({'class':'ruleHint','data-dsh-css':样式模块},提示文))
        if 种类!='every':
            结果.append(自身.画时区(显示,禁用,系统时区))
        return 结果

    def 画日期触发(自身,显示,禁用):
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
            span({},斜杠日期(显示['draft']['date'])),
            日历图标('pickerIcon'),
            样式={'锚点名称':自身.日期锚名})

    def 画时间触发(自身,显示,禁用):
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
            span({},秒精度(显示['draft']['time'])),
            画时钟描述(14,'pickerIcon'),
            样式={'锚点名称':自身.时钟锚名})

    def 画星期(自身,显示,禁用):
        '周一到周日的胶囊'
        行子=[]
        for 日 in 全部星期:
            选中=日 in 显示['weekdays']
            胶囊属性={'aria-pressed':'true' if 选中 else 'false'}
            if 禁用:
                胶囊属性['aria-disabled']='true'
            行子.append(胶囊标记(
                星期名称(日),
                选中=选中,点击回调=None if 禁用 else 自身.绑星期(日),
                额外属性=胶囊属性,
            ))
        return div({'class':'ruleWeekdays','data-dsh-css':样式模块},*行子)

    def 画时区(自身,显示,禁用,系统时区):
        '时区菜单。本机时区排第一'
        系统=系统时区 or 'UTC'
        锚=_规则锚('时区',时区名(显示['draft']['timeZone'] or 系统,系统),禁用,自身.点击_时区按钮)
        项列=[]
        if 自身.时区开:
            for 区 in 时区选项(显示['draft']['timeZone'] or 系统,系统):
                名=时区名(区,系统)
                if 自身.时区查询 and 自身.时区查询.lower() not in (区+' '+名).lower():
                    continue
                项列.append({'id':区,'label':名,'disabled':禁用})
            if len(项列)==0:
                项列.append({'id':'__empty','label':'没有匹配的时区','disabled':True})
        搜索=受控输入(受控输入规格(
            文本=自身.时区查询,
            类名='zoneSearch',
            占位='搜索 UTC 偏移、IANA 标识或城市',
            无障碍名='搜索 UTC 偏移、IANA 标识或城市',
            附加属性={'data-dsh-css':样式模块},
        ),交给变更文本(自身.改时区查询))
        return 任务菜单(锚,自身.时区开,项列,列表类名='zoneMenu',头=搜索,
            选中=显示['draft']['timeZone'],onSelect=自身.选时区,对齐='end')

    def 改标题(自身,文本):
        '改名字草稿'
        自身.改内容({'title':文本})

    def 改指令(自身,文本):
        '改指令草稿'
        自身.改内容({'prompt':文本})

    def 改间隔(自身,文本):
        '按小时写回秒。空串就是还没填'
        if 文本=='':
            自身.改草稿({'seconds':''})
            return
        秒数=int(round(float(文本)*3600))
        自身.改草稿({'seconds':str(秒数)})

    def 改表达式(自身,文本):
        '改 cron 原文'
        自身.改草稿({'expression':文本})

    def 改时区查询(自身,文本):
        '按偏移、标识或城市过滤。菜单只在这一轮按新词重铺'
        自身.时区查询=文本
        自身.刷新()

    def 绑星期(自身,日):
        '每一天配一个只认自己日号的回调'
        def 点击_星期项(事件=None):
            '至少留一天'
            当前=list(自身.编辑['shown']['weekdays'])
            if 日 in 当前 and len(当前)==1:
                return
            if 日 in 当前:
                当前=[项 for 项 in 当前 if 项!=日]
            else:
                当前=sorted(当前+[日])
            自身.改星期(当前)
        return 点击_星期项

    def 点击_重复按钮(自身,事件=None):
        '展开或收起重复菜单'
        自身.重复开=not 自身.重复开
        自身.刷新()

    def 点击_时区按钮(自身,事件=None):
        '展开或收起时区菜单'
        自身.时区开=not 自身.时区开
        自身.刷新()
