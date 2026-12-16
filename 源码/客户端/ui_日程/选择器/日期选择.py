'单次日期的月历面板。视图与草稿由业主持有，这里只按它们交出描述'
import re
from dataclasses import dataclass as 数据类
from calendar import monthrange
from datetime import date as 日期类型
from pywebbridge.元素 import button,div,span
from ...ui_基础界面组件 import 图标左chevron14,图标右chevron14
from .选择器弹出 import 选择器面板
from ..样式_日期选择 import 样式模块,所有样式

__all__=['日期面板','日期视图','月天数','组iso','所有样式']


@数据类(frozen=True)
class 日期点:
    '月历上的年份、月份（从 0 计）和日号'
    年份:int
    月份:int
    日号:int


日期表达式=re.compile(r'^(\d{4})-(\d{2})-(\d{2})$')
星期字='一二三四五六日'
步长={'ArrowLeft':-1,'ArrowRight':1,'ArrowUp':-7,'ArrowDown':7}

def 日期视图(日期):
    '打开时落在草稿那一天。打不开就用今天'
    匹配=日期表达式.match(日期 or '')
    if 匹配 is None:
        今天=日期类型.today()
        return 日期点(年份=今天.year,月份=今天.month-1,日号=今天.day)
    return 日期点(年份=int(匹配.group(1)),月份=int(匹配.group(2))-1,日号=int(匹配.group(3)))

def 补位(值):
    '两位'
    文=str(值)
    if len(文)<2:
        return '0'+文
    return 文

def 月天数(年份,月份):
    '这个月有几天'
    return monthrange(年份,月份+1)[1]

def 组iso(年份,月份,日号):
    'YYYY-MM-DD'
    return str(年份)+'-'+补位(月份+1)+'-'+补位(日号)

def 日期面板(值,锚名,视图,改视图,选日期):
    '月标题与日期格子，位置由业主写在触发钮上的锚名给出'
    视图值=视图
    今天=日期类型.today()
    今日=组iso(今天.year,今天.month-1,今天.day)
    标题=f'{视图值.年份}年{视图值.月份+1}月'
    头=div({'class':'head','data-dsh-css':样式模块},
        button({
            'type':'button',
            'class':'nav',
            'data-dsh-css':样式模块,
            'aria-label':'上个月',
            '被点击时':绑换月(视图,改视图,-1),
        },图标左chevron14({})),
        span({
            'class':'title',
            'data-dsh-css':样式模块,
            'aria-live':'polite',
        },标题),
        button({
            'type':'button',
            'class':'nav',
            'data-dsh-css':样式模块,
            'aria-label':'下个月',
            '被点击时':绑换月(视图,改视图,1),
        },图标右chevron14({})),
    )
    return 选择器面板(锚名,'日期','calendar',样式模块,头,
        日期格(视图值,值,今日,标题,改视图,选日期))

class 日期格(div):
    '星期头与日期格'

    def __init__(自身,视图值,值,今日,标题,改视图,选日期):
        '构造时按当前月视图铺星期头和日期格'
        # 星期头单独成第一行
        周头子=[]
        for 字 in 星期字:
            周头子.append(div({
                'role':'columnheader',
                'class':'weekday',
                'data-dsh-css':样式模块,
            },字))
        格子=[div({'class':'week','data-dsh-css':样式模块,'role':'row'},*周头子)]
        # 从当月1日的周几起，把每天铺进整周格子
        偏移=日期类型(视图值.年份,视图值.月份+1,1).weekday()
        总=月天数(视图值.年份,视图值.月份)
        格数=((偏移+总+6)//7)*7
        序=0
        周子=[]
        while 序<格数:
            if 序%7==0 and 序>0:
                格子.append(div({'class':'week','data-dsh-css':样式模块,'role':'row'},*周子))
                周子=[]
            日号=序-偏移+1
            if 日号<1 or 日号>总:
                周子.append(div({
                    'role':'gridcell',
                    'aria-hidden':'true',
                    'class':'blank',
                    'data-dsh-css':样式模块,
                }))
            else:
                文本=组iso(视图值.年份,视图值.月份,日号)
                单元属性={
                    'role':'gridcell',
                    'class':'cell selected' if 文本==值 else 'cell',
                    'data-dsh-css':样式模块,
                    'aria-selected':'true' if 文本==值 else 'false',
                    'tabIndex':0 if 日号==视图值.日号 else -1,
                    '被点击时':绑选日(视图值,选日期,日号),
                    '键按下时':绑键(视图值,改视图,选日期,日号),
                }
                if 文本==今日:
                    单元属性['aria-current']='date'
                周子.append(div(单元属性,str(日号)))
            序=序+1
        if len(周子)>0:
            格子.append(div({'class':'week','data-dsh-css':样式模块,'role':'row'},*周子))
        # 网格带着月份标题交给父类
        super().__init__({
            'class':'grid',
            'data-dsh-css':样式模块,
            'role':'grid',
            'aria-label':标题,
        },*格子)

def 绑换月(视图,改视图,方向):
    '上一月与下一月各配一个只认自己方向的回调。日子夹在该月长度里'
    def 点击_换月(事件=None):
        '翻一个月'
        总月=视图.年份*12+视图.月份+方向
        年份=总月//12
        月份=总月%12
        改视图(日期点(年份=年份,月份=月份,日号=min(视图.日号,月天数(年份,月份))))
    return 点击_换月

def 绑选日(视图,选日期,日号):
    '每一格配一个只认自己日期的点击回调'
    def 点击_日期项(事件=None):
        '选中这一天'
        选日期(组iso(视图.年份,视图.月份,日号))
    return 点击_日期项

def 绑键(视图,改视图,选日期,日号):
    '每一格配一个只认自己日期的按键回调。回车选中，方向键在月内移动'
    def 键(事件):
        '这一格的键盘处理'
        if 事件.key=='Enter' or 事件.key==' ':
            事件.preventDefault()
            选日期(组iso(视图.年份,视图.月份,日号))
            return
        步=步长.get(事件.key,0)
        if 步==0:
            return
        事件.preventDefault()
        末=月天数(视图.年份,视图.月份)
        下一=min(max(日号+步,1),末)
        改视图(日期点(年份=视图.年份,月份=视图.月份,日号=下一))
    return 键
