'侧栏会话行：状态点、标题、时间、置顶标记与省略菜单'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span
lazy from ..ui_基础界面组件 import 菜单
lazy from ..ui_基础界面组件 import 材料图标
lazy from ..ui_基础界面组件 import 图标
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_渲染器 import 页面节点工具
lazy from .行基础 import 行基础工具,状态点组,滚动标题
lazy from ..ui_基础界面组件 import 文本度量工具
lazy from .样式_行 import 样式模块,所有样式
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=['会话行']


@数据类(frozen=True)
class 拖规格:
    '会话拖动。活动为假时不接经过与放下，标记是插入线'
    活动:bool
    标记:str|None
    开始拖动:object
    结束拖动:object
    悬停拖动:object
    放下拖动:object


@数据类(frozen=True)
class 会话行规格:
    '会话行的只读形状。空白行没有时间与动作'
    会话号:object
    标题原文:str
    标题:str
    空白:bool
    归档:bool
    置顶:bool
    状态列:tuple
    选中:bool
    可拖:bool
    拖动:拖规格|None
    更新于:object
    现在:object
    打开会话:object
    改名请求:object
    渲染槽:object


class 会话行(组件):
    '32 像素的会话行。标题是子组件，省略菜单面开着的这一轮才声明'
    __样式表__=所有样式
    必需份额=('node','now','onOpen','onRenameRequest','renderSlot')

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '菜单开合留在实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.菜单开=False

    def 规格(自身)->会话行规格:
        '这一轮的规格。子组件与渲染读同一份读法'
        属性=自身.属性
        if type(属性) is not dict:
            raise TypeError('会话行份额必须是 dict')
        节点=属性['node']
        if type(节点) is not dict:
            raise TypeError('会话行的 node 必须是 dict')
        空白=节点.get('blank') is True
        归档=节点.get('archived') is True
        原文=属性.get('drag')
        if type(原文) is not dict:
            拖=None
        else:
            标记=原文.get('marker')
            拖=拖规格(
                活动=原文.get('active') is True,
                标记=None if 标记 is None else str(标记),
                开始拖动=原文.get('start'),
                结束拖动=原文.get('end'),
                悬停拖动=原文.get('hover'),
                放下拖动=原文.get('drop'),
            )
        标题原文=节点.get('title') or ''
        if 节点.get('blank') is True:
            标题='新会话'
        else:
            标题=节点.get('title') or '未命名'
        return 会话行规格(
            会话号=节点['id'],
            标题原文=str(标题原文),
            标题=标题,
            空白=空白,
            归档=归档,
            置顶=节点.get('pinned') is True,
            状态列=行基础工具.会话状态列(节点),
            选中=属性.get('currentId') is not None and 节点['id']==属性['currentId'],
            可拖=拖 is not None and not 空白 and not 归档,
            拖动=拖,
            更新于=节点['updatedAt'],
            现在=属性['now'],
            打开会话=属性['onOpen'],
            改名请求=属性['onRenameRequest'],
            渲染槽=属性['renderSlot'],
        )

    def 子组件(自身):
        '标题与省略菜单。菜单根自带锚钮，收起时由渲染自己画一颗'
        规格=自身.规格()
        yield ('标题',滚动标题,{
            'text':规格.标题,'class':'title','onDoubleClick':自身.双击,
        })
        if 规格.空白 or 自身.菜单开 is not True:
            return
        yield ('菜单',菜单,{
            'open':True,
            'anchor':自身.计算省略钮(规格),
            'items':自身.菜单项(规格),
            'onSelect':自身.收起菜单,
            'onClose':自身.收起菜单,
            'align':'end',
            'side':'bottom',
        })

    def 收起菜单(自身,_标识:object=None):
        '菜单点选或点外之后回到收起'
        if 自身.菜单开 is not True:
            return
        自身.菜单开=False
        自身.刷新()

    def 菜单项(自身,规格:会话行规格)->list:
        '菜单项由槽位交回'
        return 页面节点工具.收集槽产出(规格.渲染槽('sidebar.workspaces.session.menu.item',{
            'sessionId':规格.会话号,'displayTitle':规格.标题原文,
        }))

    def 动作项(自身,规格:会话行规格)->list:
        '行尾动作由槽位交回'
        return 页面节点工具.收集槽产出(规格.渲染槽('sidebar.workspaces.session.row.action',{
            'sessionId':规格.会话号,'displayTitle':规格.标题原文,
        }))

    def 渲染(自身)->元素:
        '前导格、标题、时间或紧凑标签、置顶标记与动作条'
        # 非归档、非空白时放状态点或前导槽
        规格=自身.规格()
        标签=span({'class':'slot','data-dsh-css':样式模块})
        if not 规格.归档 and not 规格.空白:
            if 规格.状态列[0].状态!='idle':
                标签.append(状态点组(规格.状态列))
            else:
                for 节点 in 页面节点工具.收集槽产出(规格.渲染槽(
                        'sidebar.session.row.leading',{'sessionId':规格.会话号})):
                    标签.append(节点)
        # 标题之后是时间或紧凑标签，置顶再加一枚标记
        列=[标签]
        标题坑=自身.取坑('标题')
        列.append(span({'class':'slot','data-dsh-css':样式模块})
            if 标题坑 is None else 标题坑)
        if not 规格.空白:
            紧凑=规格.状态列[0].紧凑标签
            if 紧凑 is not None:
                列.append(span({
                    'class':'time','data-dsh-css':样式模块,'aria-hidden':'true',
                },紧凑))
            else:
                桶=文本度量工具.相对时间(规格.更新于,规格.现在)
                if 桶['unit']=='now':
                    时间文='刚刚'
                else:
                    表={'minutes':'分钟','hours':'小时','days':'天','months':'个月','years':'年'}
                    时间文=f"{桶['n']}{表[桶['unit']]}"
                列.append(span({'class':'time','data-dsh-css':样式模块},时间文))
            if 规格.置顶 and not 规格.归档:
                列.append(span({
                    'class':'pinIndicator','data-dsh-css':样式模块,
                    'role':'img','aria-label':'已置顶','title':'已置顶',
                },材料图标('push_pin',14)))
            # 动作条里是省略钮和槽位动作
            动作子=[]
            菜单坑=自身.取坑('菜单')
            动作子.append(自身.计算省略钮(规格) if 菜单坑 is None else 菜单坑)
            动作子.extend(自身.动作项(规格))
            列.append(span({
                'class':'rowActions','data-dsh-css':样式模块,
                '被点击时':自身.点击_动作按钮,
            },*动作子))
        return div(自身.行属性(规格),*列)

    def 计算省略钮(自身,规格:会话行规格)->元素:
        '省略钮。菜单开着时它是菜单里那一份，收起时画回动作条'
        return button({
            'type':'button','class':'iconButton','data-dsh-css':样式模块,
            'aria-label':f'会话“{规格.标题}”的操作',
            'aria-expanded':'true' if 自身.菜单开 else 'false',
            '被点击时':自身.点击_锚,
        },图标('ellipsis-16',{'size':16}))

    def 行属性(自身,规格:会话行规格)->dict:
        '行的类、键、树项、选中与拖动'
        # 选中、菜单、归档和插入线写进类名
        类列=['sessionRow']
        if 规格.选中:
            类列.append('selected')
        if 自身.菜单开:
            类列.append('menuOpen')
        if 规格.归档:
            类列.append('archived')
        拖=规格.拖动
        if 拖 is not None and 拖.标记=='before':
            类列.append('dropBefore')
        if 拖 is not None and 拖.标记=='after':
            类列.append('dropAfter')
        # 树项、点击和拖动；归档行说明暂时不能看
        表={
            'class':' '.join(类列),
            'data-dsh-css':样式模块,
            'data-row-key':'session:'+str(规格.会话号),
            'role':'treeitem',
            'aria-selected':'true' if 规格.选中 else 'false',
            '被点击时':自身.点击_行,
            '拖动开始时':自身.拖开始,
            '拖动结束时':自身.拖结束,
            '拖过时':自身.经过,
            '被放下时':自身.放下,
        }
        if 规格.归档:
            表['aria-description']='已归档对话暂时无法查看，请取消归档后查看'
        if 规格.可拖:
            表['draggable']='true'
        return 表

    def 点击_行(自身,_事件:JavaScript对象|None=None):
        '打开这一条'
        规格=自身.规格()
        规格.打开会话(规格.会话号)

    def 点击_动作按钮(自身,事件:JavaScript对象):
        '动作条上的点击不打开行'
        事件.stopPropagation()

    def 点击_锚(自身,事件:JavaScript对象):
        '切换菜单'
        事件.stopPropagation()
        值=自身.菜单开 is not True
        if 自身.菜单开==值:
            return
        自身.菜单开=值
        自身.刷新()

    def 双击(自身,事件:JavaScript对象):
        '双击标题打开改名。空白行不响应'
        规格=自身.规格()
        if 规格.空白:
            return
        事件.stopPropagation()
        规格.改名请求(规格.会话号,规格.标题原文)

    def 拖开始(自身,事件:JavaScript对象):
        '开始拖会话'
        规格=自身.规格()
        if 规格.可拖 is not True or 规格.拖动 is None:
            return
        事件.dataTransfer.effectAllowed='move'
        事件.dataTransfer.setData('text/plain',str(规格.会话号))
        if 规格.拖动.开始拖动 is not None:
            规格.拖动.开始拖动()

    def 拖结束(自身,_事件:JavaScript对象|None=None):
        '结束拖会话'
        规格=自身.规格()
        if 规格.拖动 is not None and 规格.拖动.结束拖动 is not None:
            规格.拖动.结束拖动()

    def 经过(自身,事件:JavaScript对象):
        '报告指针在上半还是下半'
        规格=自身.规格()
        if 规格.拖动 is None or 规格.拖动.活动 is not True:
            return
        事件.preventDefault()
        事件.dataTransfer.dropEffect='move'
        if 规格.拖动.悬停拖动 is not None:
            规格.拖动.悬停拖动(行基础工具.行半(事件))

    def 放下(自身,事件:JavaScript对象):
        '提交落点'
        规格=自身.规格()
        if 规格.拖动 is None or 规格.拖动.活动 is not True:
            return
        事件.preventDefault()
        if 规格.拖动.放下拖动 is not None:
            规格.拖动.放下拖动(行基础工具.行半(事件))
