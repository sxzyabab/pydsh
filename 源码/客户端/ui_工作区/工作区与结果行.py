'工作区头行与检索结果行'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,span
lazy from ..ui_基础界面组件 import 菜单
lazy from ..ui_基础界面组件 import 材料图标
lazy from ..ui_基础界面组件 import 图标
lazy from ..ui_基础界面组件 import 图标按钮
lazy from ..ui_基础界面组件 import 状态点标记
lazy from ..ui_基础界面组件 import 组件
lazy from .行基础 import 行基础工具
lazy from .样式_行 import 样式模块,所有样式
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=['项目行','检索结果行']


@数据类(frozen=True)
class 项目行规格:
    '工作区头行的只读形状。未分组的行没有菜单'
    组键:object
    工作区号:object
    标签:str
    展开:bool
    活动:bool
    新建快捷键:object
    有动作:bool
    切换展开:object
    新建会话:object
    重命名:object
    删除工作区:object


class 项目行(组件):
    '工作区头。未分组没有菜单'
    __样式表__=所有样式
    必需份额=('group','onToggle','onCreate')

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '菜单开合留在实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.菜单开=False

    def 规格(自身)->项目行规格:
        '这一轮的规格。子组件与渲染读同一份读法'
        属性=自身.属性
        if type(属性) is not dict:
            raise TypeError('项目行份额必须是 dict')
        组=属性['group']
        if type(组) is not dict:
            raise TypeError('项目行的 group 必须是 dict')
        工作区号=组.get('workspaceId')
        动作=属性.get('actions')
        有动作=type(动作) is dict and 工作区号 is not None
        return 项目行规格(
            组键=组.get('key'),
            工作区号=工作区号,
            标签='未分组' if 工作区号 is None else str(组.get('label') or ''),
            展开=组.get('expanded') is True,
            活动=(属性.get('containsCurrentDescendant') is True
                or (组.get('expanded') is True and 组.get('containsCurrent') is True)),
            新建快捷键=属性.get('newShortcut') if type(属性.get('newShortcut')) is dict else None,
            有动作=有动作,
            切换展开=属性['onToggle'],
            新建会话=属性['onCreate'],
            重命名=动作.get('rename') if 有动作 else None,
            删除工作区=动作.get('delete') if 有动作 else None,
        )

    def 子组件(自身):
        '新建钮与省略菜单。省略钮是描述而不是子组件，菜单开着时随菜单根走'
        规格=自身.规格()
        钮属性={
            'name':'new-chat-16','class':'iconButton',
            'data-dsh-css':样式模块,
            'aria-label':f'在“{规格.标签}”中新建会话',
            'onClick':自身.点击_新建按钮,
        }
        if 规格.新建快捷键 is not None and 规格.新建快捷键.get('aria'):
            钮属性['extra']={'aria-keyshortcuts':str(规格.新建快捷键['aria'])}
        yield ('新建钮',图标按钮,钮属性)
        if 规格.有动作 is not True or 自身.菜单开 is not True:
            return
        yield ('菜单',菜单,{
            'open':True,
            'anchor':自身.计算省略钮(规格),
            'items':(
                {'id':'rename','label':'重命名','icon':材料图标('edit',14)},
                {'id':'delete','label':'删除工作区','danger':True,
                    'icon':材料图标('delete',14)},
            ),
            'onSelect':自身.选菜单,
            'onClose':自身.关菜单,
            'align':'end',
            'side':'bottom',
        })

    def 渲染(自身)->元素:
        '文件夹、箭头、标题、动作条与省略菜单'
        # 文件夹和箭头跟着展开
        规格=自身.规格()
        展开=规格.展开
        夹=图标('folder-open-16' if 展开 else 'folder-close-16',{})
        箭=图标('triangle-right-14',{
            'class':'arrow'+(' arrowOpen' if 展开 else ''),
        })
        # 有动作时才放省略钮，已有的坑优先
        动作子=[]
        新建坑=自身.取坑('新建钮')
        if 新建坑 is not None:
            动作子.append(新建坑)
        菜单坑=自身.取坑('菜单')
        if 菜单坑 is None:
            if 规格.有动作 is True:
                动作子.append(自身.计算省略钮(规格))
        else:
            动作子.append(菜单坑)
        return div({
            'class':'projectRow'+(' menuOpen' if 自身.菜单开 else ''),
            'data-dsh-css':样式模块,
            'data-row-key':'workspace:'+str(规格.组键),
            'role':'treeitem',
            'aria-expanded':'true' if 展开 else 'false',
            '被点击时':自身.点击_行,
        },
            span({
                'class':'slot folder'+(' folderActive' if 规格.活动 else ''),
                'data-dsh-css':样式模块,
            },*([] if 夹 is None else [夹])),
            span({'class':'slot chevron','data-dsh-css':样式模块},
                *([] if 箭 is None else [箭])),
            span({'class':'projectText','data-dsh-css':样式模块},
                span({'class':'title','data-dsh-css':样式模块},规格.标签)),
            span({'class':'rowActions','data-dsh-css':样式模块},*动作子),
        )

    def 计算省略钮(自身,规格:项目行规格)->元素:
        '省略钮。菜单开着时它是菜单里那一份，收起时画回动作条'
        return button({
            'type':'button','class':'iconButton','data-dsh-css':样式模块,
            'aria-label':f'工作区“{规格.标签}”的操作',
            'aria-expanded':'true' if 自身.菜单开 else 'false',
            '被点击时':自身.点击_锚,
        },图标('ellipsis-16',{'size':14}))

    def 点击_行(自身,_事件:JavaScript对象|None=None):
        '展开或收起'
        自身.规格().切换展开()

    def 点击_新建按钮(自身,事件:JavaScript对象):
        '在组内新建，不触发展开'
        事件.stopPropagation()
        自身.规格().新建会话()

    def 点击_锚(自身,事件:JavaScript对象):
        '切换菜单，不触发行的展开'
        事件.stopPropagation()
        自身.菜单开=自身.菜单开 is not True
        自身.刷新()

    def 关菜单(自身,_事件:JavaScript对象|None=None):
        '菜单自己收起后，行这里跟着放掉'
        if 自身.菜单开 is not True:
            return
        自身.菜单开=False
        自身.刷新()

    def 选菜单(自身,标识:str):
        '关菜单并执行'
        规格=自身.规格()
        自身.菜单开=False
        if 标识=='rename' and 规格.重命名 is not None:
            规格.重命名()
        elif 标识=='delete' and 规格.删除工作区 is not None:
            规格.删除工作区()
        自身.刷新()


@数据类(frozen=True)
class 检索结果规格:
    '一条搜索结果的只读形状。摘录缺席时没有第二行'
    会话号:object
    标题:str
    工作区名:str
    摘录:object
    归档:bool
    选中:bool
    状态列:tuple
    有状态点:bool
    打开会话:object
    取消归档:object


class 检索结果行(组件):
    '一条搜索结果。归档的行带恢复钮，点击只说明不能打开'
    __样式表__=所有样式
    必需份额=('result','onOpen','onUnarchive')

    def 规格(自身)->检索结果规格:
        '这一轮的规格'
        属性=自身.属性
        if type(属性) is not dict:
            raise TypeError('检索结果份额必须是 dict')
        结果=属性['result']
        if type(结果) is not dict:
            raise TypeError('检索结果的 result 必须是 dict')
        归档=结果.get('archived') is True
        状态列=行基础工具.会话状态列(结果)
        return 检索结果规格(
            会话号=结果['id'],
            标题=str(结果.get('title') or '未命名'),
            工作区名=str(结果.get('workspace') or '未分组'),
            摘录=结果.get('snippet'),
            归档=归档,
            选中=属性.get('currentId') is not None and 结果['id']==属性['currentId'],
            状态列=状态列,
            有状态点=归档 is not True and 状态列[0].状态!='idle',
            打开会话=属性['onOpen'],
            取消归档=属性['onUnarchive'],
        )

    def 子组件(自身):
        '归档行才有恢复钮'
        if 自身.规格().归档 is not True:
            return
        yield ('恢复钮',图标按钮,{
            'name':'refresh-14','size':14,'class':'iconButton',
            'data-dsh-css':样式模块,'aria-label':'取消归档',
            'onClick':自身.点击_恢复按钮,
        })

    def 渲染(自身)->元素:
        '状态、标题、恢复钮、工作区与摘录'
        # 有状态点时放进前导槽，并给读屏一句
        规格=自身.规格()
        槽子=[]
        if 规格.有状态点:
            槽子.append(状态点标记(状态=规格.状态列[0].状态))
            for 状态 in 规格.状态列:
                槽子.append(span({'class':'visuallyHidden','data-dsh-css':样式模块},状态.标签))
        # 标题、恢复钮、工作区名和摘录
        头子=[
            span({'class':'slot','data-dsh-css':样式模块},*槽子),
            span({'class':'searchResultTitle','data-dsh-css':样式模块},规格.标题),
        ]
        动作子=[]
        恢复坑=自身.取坑('恢复钮')
        if 恢复坑 is not None:
            动作子.append(恢复坑)
        头子.append(span({'class':'rowActions','data-dsh-css':样式模块},*动作子))
        元子=[span({'class':'searchResultWorkspace','data-dsh-css':样式模块},规格.工作区名)]
        if 规格.摘录 is not None:
            元子.append(span({'class':'searchResultSnippet','data-dsh-css':样式模块},
                str(规格.摘录)))
        # 选中和归档写进类名，归档行说明暂时不能看
        类列=['searchResultRow']
        if 规格.选中:
            类列.append('selected')
        if 规格.归档:
            类列.append('archived')
        表={
            'class':' '.join(类列),
            'data-dsh-css':样式模块,
            'role':'treeitem',
            'aria-selected':'true' if 规格.选中 else 'false',
            '被点击时':自身.点击_行,
        }
        if 规格.归档:
            表['aria-description']='已归档对话暂时无法查看，请取消归档后查看'
        return div(表,
            span({'class':'searchResultHeading','data-dsh-css':样式模块},*头子),
            span({'class':'searchResultMeta','data-dsh-css':样式模块},*元子),
        )

    def 点击_行(自身,_事件:JavaScript对象|None=None):
        '打开这一条'
        规格=自身.规格()
        规格.打开会话(规格.会话号)

    def 点击_恢复按钮(自身,事件:JavaScript对象):
        '不打开行'
        事件.stopPropagation()
        规格=自身.规格()
        规格.取消归档(规格.会话号)
