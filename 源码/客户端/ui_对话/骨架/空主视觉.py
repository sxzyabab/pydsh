'英雄壳的纯描述：鱼、标题与工作区选择钮'
from pywebbridge.元素 import button,div,span
from pywebbridge.元素.SVG import svg
from ...ui_基础界面组件 import path
from ...ui_基础界面组件 import 图标下chevron14,图标开文件夹16,图标关文件夹16
from ...ui_基础界面组件 import 鱼路径
from ...ui_基础界面组件 import 组件
from ....工具.工作区路径 import 工作区标题自
from .样式_英雄壳 import 样式模块,所有样式

__all__=[
    '工作区选择钮','读工作区','读工作目录','找工作区','算工作区名',
    '英雄鱼','英雄壳','所有样式',
]

会话变了='session/view-invalidated'#界面会话广播
会话列表变了='session/list-changed'#会话列表适配层广播
工作区列表变了='workspaces/changed'#工作区注册表广播

默认工作区目录='default-workspace'
鱼视口宽=23.16
鱼视口高=17.04
鱼展示宽=34


def 读工作区(注册表):
    '工作区列表。行按注册表实体现收，读不依赖订阅。没有注册表时不画'
    if 注册表 is None:
        return None
    行=[]
    for 实体 in 注册表.列出():
        行.append({
            'workspaceId':实体.id,
            'title':实体.标题,
            'sessionIds':list(实体.会话标识列),
        })
    return {'items':行,'phase':'ready'}


def 读工作目录(列表,会话标识):
    '列表摘要里的 cwd。没有这一行就没有工作目录'
    if 会话标识 is None or type(列表) is not dict:
        return None
    if 'byId' not in 列表 or type(列表['byId']) is not dict:
        return None
    行表=列表['byId']
    if 会话标识 not in 行表:
        return None
    行=行表[会话标识]
    if type(行) is not dict or 'cwd' not in 行:
        return None
    return 行['cwd']


def 找工作区(工作区,会话标识):
    '会话所属的工作区行。没有会话就找不到'
    if 会话标识 is None or type(工作区) is not dict:
        return None
    if 'items' not in 工作区 or type(工作区['items']) is not list:
        return None
    for 项 in 工作区['items']:
        if type(项) is not dict or 'sessionIds' not in 项:
            continue
        名单=项['sessionIds']
        if type(名单) is list and 会话标识 in 名单:
            return 项
    return None


def 算工作区名(会话标识,会话工作区,工作目录,工作区):
    '''选择钮上写的工作区名。
    当前会话的工作区优先；
    列表 ready、没有工作目录或目录为空时没有标题；
    默认工作区目录显示成默认工作区。'''
    存下=None
    if 会话标识 is None:
        存下=None
    elif 会话工作区 is not None:
        存下=None
        if 'title' in 会话工作区:
            存下=会话工作区['title']
    else:
        阶段=None
        if type(工作区) is dict and 'phase' in 工作区:
            阶段=工作区['phase']
        if 阶段=='ready' or 工作目录 is None or 工作目录=='':
            存下=None
        else:
            存下=工作区标题自(工作目录) or 工作目录#只有分隔符时保留原始路径
    if 存下 is None:
        return None
    if 存下==默认工作区目录:
        return '默认工作区'
    return 存下


class 英雄鱼(svg):
    '静止的英雄鱼。悬停游动由样式表的 fishHitbox:hover 规则负责'
    def __init__(自身):
        高=(鱼展示宽*鱼视口高)/鱼视口宽
        super().__init__({
            'class':'fish',
            'data-dsh-css':样式模块,
            'width':str(鱼展示宽),
            'height':str(高),
            'viewBox':'0 0 '+str(鱼视口宽)+' '+str(鱼视口高),
            'fill':'none',
            'aria-hidden':'true',
        },path({'d':鱼路径,'fill':'currentColor'}))


class 英雄壳(div):
    '品牌标、标题与预览徽标。撰写器行由撰写器栈排在壳下。'
    def __init__(自身,品牌):
        super().__init__({
            'class':'root',
            'data-dsh-css':样式模块,
            'data-hero-chrome':'',
        },div({'class':'stack','data-dsh-css':样式模块},
            div({'class':'headline','data-dsh-css':样式模块},
                span({'class':'fishHitbox','data-dsh-css':样式模块},*品牌),
                span({'class':'titleGroup','data-dsh-css':样式模块},
                    span({},'探索未至之境'),
                    span({
                        'class':'previewBadge',
                        'data-dsh-css':样式模块,
                    },'预览版'),
                ),
            ),
            div({'class':'body','data-dsh-css':样式模块}),
        ))


class 工作区选择钮(组件):
    '''文件夹、标题和下箭头。没有标题时显示选择工作区。
    标题由本件自己按工作区注册表与会话列表算，不靠父级把结果递进来。'''
    __样式表__=所有样式
    必需份额=('工作区','会话面','menuOpen','onClick')
    __监听事件__=(会话变了,会话列表变了,工作区列表变了)#标题随会话与工作区列表变

    def 读标题(自身):
        '这一轮该显示的标题。会话与工作区列表变了本件自己重算'
        属性=自身.属性
        会话标识=属性.get('sessionId')
        工作区=读工作区(属性['工作区'])
        列表=属性['会话面'].list.取快照()
        工作目录=读工作目录(列表,会话标识)
        会话工作区=找工作区(工作区,会话标识)
        return 算工作区名(会话标识,会话工作区,工作目录,工作区)

    def 渲染(自身):
        '文件夹、标题与下箭头。有标题用开文件夹'
        标签=自身.读标题()
        文='选择工作区' if 标签 is None else 标签
        图=图标关文件夹16
        if 标签 is not None:
            图=图标开文件夹16
        return button({
            'type':'button',
            'class':'workspace',
            'data-dsh-css':样式模块,
            'aria-label':'选择工作区',
            'aria-haspopup':'menu',
            'aria-expanded':'true' if 自身.属性['menuOpen'] is True else 'false',
            '被点击时':自身.点击选择钮,
        },
            span({'class':'folder','data-dsh-css':样式模块,'aria-hidden':'true'},
                图({'class':'folder','data-dsh-css':样式模块,'size':16})),
            span({'class':'workspaceLabel','data-dsh-css':样式模块},文),
            图标下chevron14({
                'size':12,
                'class':'chevron',
                'data-dsh-css':样式模块,
            }),
        )

    def 点击选择钮(自身,事件=None):
        '切换工作区菜单'
        回调=自身.属性['onClick']
        if callable(回调):
            回调()
