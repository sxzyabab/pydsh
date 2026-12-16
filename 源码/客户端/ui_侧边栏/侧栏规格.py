'侧栏的份额形状与规格读取，以及描边图标、快捷键面与面板行'
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import button,span,text
from ..ui_基础界面组件 import path,svg
from ..ui_入口 import 客户端版本
from ..ui_布局 import 布局变了
from ..ui_通用设置 import 快捷键变了
from .样式_侧栏根 import 样式模块

__all__=[
    '画描边图标','找快捷行','快捷面','并入','读构建版本','取活动',
    '快捷键项','面板项','侧栏根规格','读侧栏根规格','面板行',
    '新聊路径','左栏路径','侧栏变了','快捷键变了','布局变了',
]

侧栏变了='sidebar/changed'#侧栏面板源广播

新聊路径=(
    'M2.37091 11.2501C1.58745 9.89288 1.32067 8.29835 1.61969 6.76006C1.91872 5.22177 2.76342 3.8433 3.99826 2.87846C5.2331 1.91362 6.77494 1.42737 8.33988 1.50925C9.90482 1.59113 11.3875 2.23562 12.5149 3.32406C13.6425 4.41269 14.3387 5.87206 14.4754 7.4334C14.612 8.99474 14.18 10.5529 13.2587 11.8209C12.3375 13.0888 10.9891 13.9813 9.46194 14.3337C8.18691 14.628 6.85895 14.5294 5.64989 14.0605C5.1712 13.8748 4.76962 13.4932 4.26534 13.3967C3.67413 13.2835 2.95257 13.5598 2.03794 14.3337',
    'M8 5V11',
    'M5 8H11',
)
左栏路径=(
    'M13.5 1.5H2.5C1.94772 1.5 1.5 1.94772 1.5 2.5V13.5C1.5 14.0523 1.94772 14.5 2.5 14.5H13.5C14.0523 14.5 14.5 14.0523 14.5 13.5V2.5C14.5 1.94772 14.0523 1.5 13.5 1.5Z',
    'M5.5 1.5V14.5',
)


def 画描边图标(路径组,尺寸,线宽,类名,模块):
    '返回 currentColor 描边图标。类名留在 svg 上'
    属性={
        'xmlns':'http://www.w3.org/2000/svg',
        'width':str(尺寸),
        'height':str(尺寸),
        'viewBox':'0 0 16 16',
        'fill':'none',
        'strokeWidth':str(线宽),
        'aria-hidden':'true',
    }
    if 类名 is not None and 类名!='':
        属性['class']=类名
    属性['data-dsh-css']=模块 if 模块 is not None and 模块!='' else None
    笔=[path({'d':路径,'stroke':'currentColor'}) for 路径 in 路径组]
    return svg(属性,*笔)


def 找快捷行(行表,标识):
    '目录里这个命令的行。没有则 None'
    for 行 in 行表:
        if 行['id']==标识:
            return 行
    return None


def 快捷面(行):
    '无障碍串和键帽。没有这一行则都空'
    if 行 == None:
        return None,()
    return 行['aria'],tuple(行['keys'])


def 并入(目标,*值列):
    '空的丢掉，列表摊开。槽位可能交回列表'
    for 值 in 值列:
        if 值 is None:
            continue
        if type(值) in (list,tuple):
            并入(目标,*值)
            continue
        目标.append(值)


def 读构建版本():
    '部署给出的客户端版本。没有版本就没有构建标记'
    return 客户端版本()


def 取活动(活动表,标识):
    '在活动表里找这一项的选中态'
    for 项标识,选中 in 活动表:
        if 项标识==标识:
            return 选中
    return False


################################ 份额 ################################

@数据类(frozen=True)
class 快捷键项:
    '一行快捷键。无障碍名缺席时为 None'
    无障碍:str|None=None
    键列:tuple=()


@数据类(frozen=True)
class 面板登记:
    '面板源快照里的一条。顺序只用来排序和比较'
    标识:object
    顺序:object
    标签:object


@数据类(frozen=True)
class 面板项:
    '一条主面板登记。标识与标签都来自槽位选项'
    标识:str=''
    标签:str=''


@数据类(frozen=True)
class 侧栏根规格:
    '一列侧栏的只读形状。渲染只读这里'
    收起:bool=False
    宽度:float=0
    面板表:tuple=()
    活动表:tuple=()
    切换快捷键:快捷键项=快捷键项()
    新建快捷键:快捷键项=快捷键项()
    构建版本:str|None=None
    页面能力:object=None
    渲染槽:object=None
    选面板:object=None
    开关侧栏:object=None
    开新会话:object=None


def 读侧栏根规格(属性):
    '''外部份额只在这里读一次。
    属性不是 dict 时抛 TypeError。
    collapsed 只有 True 才算收起；width 缺席或为 None 时是 0。
    面板源 的快照交出面板登记；每项取标识与标签；交出 None 时没有面板。
    布局 的面板选择给出活动面板标识，与面板 id 相同就算选中。
    快捷键 服务交出目录行，只取 aria 与 keys；行缺席或不是 dict 时没有快捷键。
    页面能力、renderSlot、selectPanel、toggleSidebar、startSession 必需。
    构建版本取自部署给出的客户端版本。
    window 由页面会话的窗口给出，其余键忽略。
    '''
    #类型和必需份额在这一下核对，缺了就抛
    if type(属性) is not dict:
        raise TypeError('侧栏根份额必须是 dict')
    收起=属性.get('collapsed') is True
    宽度=属性.get('width')
    if 宽度 is None:
        宽度=0
    for 名 in ('面板源','布局','快捷键'):
        if 名 not in 属性 or 属性[名] is None:
            raise ValueError('侧栏根缺少 '+名)
    for 名 in ('renderSlot','selectPanel','toggleSidebar','startSession'):
        if 名 not in 属性 or 属性[名] is None:
            raise ValueError('侧栏根缺少 '+名)
    if '页面能力' not in 属性 or 属性['页面能力'] is None:
        raise ValueError('侧栏根缺少 页面能力')
    #面板登记和活动标识收成两张表，快捷键只取切换与新建
    行表=属性['面板源'].读快照()
    面板列=[]
    if 行表 is not None:
        for 行数据 in 行表:
            面板列.append(面板项(
                标识=str(行数据.标识),
                标签=str(行数据.标签),
            ))
    活动标识=属性['布局'].读活动面板标识()
    活动列=[]
    for 面板 in 面板列:
        活动列.append((面板.标识,活动标识==面板.标识))
    快捷行=属性['快捷键'].读目录()
    切换无障碍,切换键=快捷面(找快捷行(快捷行,'sidebar.left.toggle'))
    新建无障碍,新建键=快捷面(找快捷行(快捷行,'session.new'))
    能力=属性['页面能力']
    return 侧栏根规格(
        收起=收起,
        宽度=宽度,
        面板表=tuple(面板列),
        活动表=tuple(活动列),
        切换快捷键=快捷键项(无障碍=切换无障碍,键列=tuple(切换键)),
        新建快捷键=快捷键项(无障碍=新建无障碍,键列=tuple(新建键)),
        构建版本=读构建版本(),
        页面能力=能力,
        渲染槽=属性['renderSlot'],
        选面板=属性['selectPanel'],
        开关侧栏=属性['toggleSidebar'],
        开新会话=属性['startSession'],
    )


################################ 面板行 ################################

@数据类(frozen=True)
class 面板行:
    '全局面板的一行。按钮描述由这一行自己交出'
    标识:str=''
    标签:str=''
    是否宽栏:bool=True
    选中:bool=False
    图标:object=None
    选择:object=None

    def 点击_主面板(自身,事件=None):
        '切到这个主面板'
        自身.选择(自身.标识)

    def 计算按钮(自身):
        '按钮的类名、无障碍与图标槽。宽态才带标题'
        类名='panelRow panelActive' if 自身.选中 else 'panelRow'
        属性={
            'type':'button',
            'class':类名,
            'data-dsh-css':样式模块,
            '被点击时':自身.点击_主面板,
        }
        if 自身.是否宽栏 is not True:
            属性['aria-label']=自身.标签
        if 自身.选中:
            属性['aria-current']='page'
        图形子=[]
        并入(图形子,自身.图标)
        图形槽=span({
            'class':'panelGlyph',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
        },*图形子)
        子=[图形槽]
        if 自身.是否宽栏:
            子.append(span(
                {'class':'panelTitle wide','data-dsh-css':样式模块},
                text(自身.标签),
            ))
        return button(属性,*子)
